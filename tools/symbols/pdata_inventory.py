"""Reconcile the PE exception directory (.pdata) against the IDB function list (P0-3).

Why this is not `native_image.py --mapped`: the *on-disk* ACU.exe is packed (its
`.text`/`.pdata` sections have raw_size 0), so the PE exception directory has no
file bytes to read. Its section table, however, survives: `.pdata` is
3,163,956 bytes at RVA 0x527f000. The dump in ``local/dump/ACU_dump.raw`` is the
*unpacked* runtime image (125,980,672 bytes = image_size, RVA == file offset), so
the unwind array can be read there directly.

Each entry is the Win64 RUNTIME_FUNCTION triple::

    u32 begin_rva; u32 end_rva; u32 unwind_info_rva;

The UNWIND_INFO at ``unwind_info_rva`` begins with one byte: version in bits 0-2,
flags in bits 3-7. ``UNW_FLAG_CHAININFO`` (0x4) marks a *fragment* that chains to
a parent function -- that is the binary's own fragment flag, independent of any
heuristic, and it is used here rather than a containment guess.

Deliverables (both sides decomposed, so neither number is quoted alone)::

    pdata_entries(263,663) = matched_starts + chain_fragments + pdata_only
    idb_functions(215,247) = matched_starts + thunk + leaf_no_unwind + unexplained

Usage
-----
    py -3 tools/symbols/pdata_inventory.py --image local/dump/ACU_dump.raw ^
        --functions local/symbols/functions.jsonl --out local/symbols/pdata.jsonl
"""

import argparse
import bisect
import json
import os
import struct
from collections import Counter

PDATA_RVA = 0x527F000
PDATA_SIZE = 3163956          # .pdata virtual_size from the exe section table
TEXT_LO, TEXT_HI = 0x1000, 0x2E6A02F
RDATA_LO, RDATA_HI = 0x2E6A000, 0x39C0000
IMAGE_SIZE = 0x7825000
UNW_FLAG_CHAININFO = 0x4


def parse(image_path):
    data = open(image_path, "rb").read()
    if len(data) != IMAGE_SIZE:
        print("WARNING: image is %d bytes, expected %d" % (len(data), IMAGE_SIZE))
    entries = []
    for i in range(PDATA_SIZE // 12):
        off = PDATA_RVA + i * 12
        b, e, u = struct.unpack_from("<3I", data, off)
        if b == 0 and e == 0 and u == 0:
            continue
        flags = data[u] >> 3 if 0 <= u < len(data) else 0
        en = {"i": i, "begin": b, "end": e, "unwind": u, "flags": flags,
              "chain": bool(flags & UNW_FLAG_CHAININFO), "parent": None,
              "sp": data[u + 1] if 0 <= u < len(data) - 3 else 0,
              "cc": data[u + 2] if 0 <= u < len(data) - 3 else 0}
        if en["chain"] and 0 <= u < len(data) - 4:
            # UNWIND_INFO: 4-byte header, then CountOfCodes 2-byte codes padded to
            # 4-byte alignment, then the chained RUNTIME_FUNCTION triple.
            count = data[u + 2]
            poff = u + 4 + 2 * count + (2 if count & 1 else 0)
            if poff + 12 <= len(data):
                pb, pe, pu = struct.unpack_from("<3I", data, poff)
                if pb < pe and pb < IMAGE_SIZE and pe <= IMAGE_SIZE:
                    psp = data[pu + 1] if 0 <= pu < len(data) - 3 else 0
                    pcc = data[pu + 2] if 0 <= pu < len(data) - 3 else 0
                    en["parent"] = (pb, pe, pu, psp, pcc)
        entries.append(en)
    return entries


def reconcile(entries, funcs):
    """funcs: list of dicts from functions.jsonl (needs rva, end, thunk, callees, mnem0, size)."""
    by_start = {f["rva"]: f for f in funcs}
    starts = sorted(by_start)
    iv = sorted((f["rva"], f["end"]) for f in funcs)

    def container(addr):
        j = bisect.bisect_right(starts, addr) - 1
        while j >= 0:
            r, e = iv[j]
            if r <= addr < e:
                return r
            if addr - r > 0x40000:
                break
            j -= 1
        return None

    bad = []
    matched_plain, matched_chain = [], []
    only_chain, only_plain = [], []
    for en in entries:
        b, e, u = en["begin"], en["end"], en["unwind"]
        if not (b < e) or not (TEXT_LO <= b < TEXT_HI) or not (RDATA_LO <= u < RDATA_HI):
            bad.append(en)
            continue
        if b in by_start:
            (matched_chain if en["chain"] else matched_plain).append(en)
        else:
            (only_chain if en["chain"] else only_plain).append(en)

    covered = {en["begin"] for en in matched_plain} | {en["begin"] for en in matched_chain}
    idb_no_unwind = [f for f in funcs if f["rva"] not in covered]

    # Does an address fall inside any IDB function? "Begin is not a function
    # start" and "begin is claimed by no function at all" are very different
    # claims, and only the second one is evidence of a missing function.
    def idb_container(addr):
        j = bisect.bisect_right(starts, addr) - 1
        while j >= 0:
            r, e = iv[j]
            if r <= addr < e:
                return r
            if addr - r > 0x40000:
                break
            j -= 1
        return None

    plain_inside = [en for en in only_plain if idb_container(en["begin"]) is not None]
    plain_outside = [en for en in only_plain if idb_container(en["begin"]) is None]
    chain_inside = [en for en in only_chain if idb_container(en["begin"]) is not None]
    chain_outside = [en for en in only_chain if idb_container(en["begin"]) is None]

    # A chained entry names its parent function. If the parent start is outside
    # every IDB function too, the whole function is missing, not just a fragment.
    parents_parsed = sum(1 for en in only_chain if en.get("parent"))
    parent_outside = {}
    for en in only_chain:
        p = en.get("parent")
        if p and idb_container(p[0]) is None:
            parent_outside.setdefault(p[0], p)

    # Every function start the IDB lacks, with the .pdata end as its bound.
    # A real function start has SizeOfProlog > 0 or unwind codes (baseline: only
    # 13 of 159,859 IDB-confirmed starts have both 0). A parent chained from a
    # record with neither is a split region, not a function start.
    missing = {}
    for en in plain_outside:
        missing.setdefault(en["begin"], {"end": en["end"], "sp": en["sp"], "cc": en["cc"],
                                         "chain": False})
    for begin, p in parent_outside.items():
        # A chained parent with no prologue and no unwind codes is a split
        # region, not a function start (baseline: 13/159,859 real starts).
        if p[3] or p[4]:
            missing.setdefault(begin, {"end": p[1], "sp": p[3], "cc": p[4], "chain": True})
    missing_outside_parents_only = len(missing) - len(plain_outside)

    # Sorted pdata ranges, to test whether an IDB start sits inside a real
    # function (a boundary disagreement rather than a missing unwind record).
    pbegins = sorted(en["begin"] for en in entries if en["begin"] < en["end"])
    pranges = sorted((en["begin"], en["end"]) for en in entries if en["begin"] < en["end"])

    def in_pdata_range(addr):
        j = bisect.bisect_right(pbegins, addr) - 1
        return j >= 0 and pranges[j][0] <= addr < pranges[j][1]

    def frame_prologue(first_hex):
        """True when the first instruction allocates a frame / saves a register."""
        b = bytes.fromhex(first_hex or "")
        i = 0
        while i < len(b) and 0x40 <= b[i] <= 0x4F:
            i += 1
        if i >= len(b):
            return False
        op = b[i]
        if 0x50 <= op <= 0x57:                        # push reg
            return True
        if op == 0x83 and i + 2 < len(b) and b[i + 1] == 0xEC:   # sub rsp, imm8
            return True
        if op == 0x81 and i + 2 < len(b) and b[i + 1] == 0xEC:   # sub rsp, imm32
            return True
        if op == 0x89 and i + 3 < len(b) and b[i + 1] == 0x5C and b[i + 2] == 0x24:
            return True                                # mov [rsp+x], rbx
        if op == 0x8B and i + 3 < len(b) and b[i + 1] == 0x44 and b[i + 2] == 0x24:
            return True
        return False

    thunk, in_range, frameless, anomaly = [], [], [], []
    for f in idb_no_unwind:
        if f.get("thunk") or (f["size"] <= 8 and f.get("mnem0") in ("jmp", "jmpq")):
            thunk.append(f)
        elif in_pdata_range(f["rva"]):
            in_range.append(f)
        elif not frame_prologue(f.get("first", "")):
            frameless.append(f)
        else:
            anomaly.append(f)

    # For pdata-only non-chain entries with no owning IDB function: do they at
    # least look like code starts?
    prologue = {0x48, 0x40, 0x4C, 0x53, 0x55, 0x56, 0x57, 0x41, 0x44}
    looks_like_code = 0
    image = open(ARGS.image, "rb").read()
    for en in plain_outside:
        if en["begin"] < len(image) and image[en["begin"]] in prologue:
            looks_like_code += 1

    return {
        "pdata_entries": len(entries),
        "pdata_invalid": len(bad),
        "pdata_chain_fragments_matched": len(matched_chain),
        "pdata_starts_matched": len(matched_plain),
        "pdata_only_chain": len(only_chain),
        "pdata_only_plain": len(only_plain),
        "pdata_only_plain_looks_like_code": looks_like_code,
        "pdata_only_plain_inside_idb_function": len(plain_inside),
        "pdata_only_plain_outside_any_idb_function": len(plain_outside),
        "pdata_only_chain_inside_idb_function": len(chain_inside),
        "pdata_only_chain_outside_any_idb_function": len(chain_outside),
        "chain_entries_with_parsed_parent": parents_parsed,
        "missing_parent_starts_outside_idb": len(parent_outside),
        "missing_function_starts_total": len(missing),
        "missing_starts_not_from_plain_entries": missing_outside_parents_only,
        "idb_functions": len(funcs),
        "idb_matched": len(matched_plain) + len(matched_chain),
        "idb_no_unwind": len(idb_no_unwind),
        "idb_no_unwind_thunk": len(thunk),
        "idb_no_unwind_inside_pdata_range": len(in_range),
        "idb_no_unwind_frameless": len(frameless),
        "idb_no_unwind_frame_anomaly": len(anomaly),
        "sum_pdata": len(matched_chain) + len(matched_plain) + len(only_chain) + len(only_plain) + len(bad),
        "sum_idb": len(matched_plain) + len(matched_chain) + len(thunk) + len(in_range) + len(frameless) + len(anomaly),
        "unwind_flag_histogram": {str(k): v for k, v in Counter(e["flags"] for e in entries).most_common()},
        "_only_plain": only_plain,
        "_anomaly": anomaly,
        "_in_range": in_range,
        "_frameless": frameless,
        "_thunk": thunk,
        "_bad": bad,
        "_missing": missing,
    }


ARGS = None


def main():
    global ARGS
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", default=r"local\dump\ACU_dump.raw")
    ap.add_argument("--functions", default=r"local\symbols\functions.jsonl")
    ap.add_argument("--out", default=r"local\symbols\pdata.jsonl")
    ap.add_argument("--summary", default=r"local\symbols\pdata-summary.json")
    ARGS = ap.parse_args()

    entries = parse(ARGS.image)
    print("parsed %d non-zero unwind entries (of %d declared)"
          % (len(entries), PDATA_SIZE // 12))

    funcs = []
    if os.path.exists(ARGS.functions):
        with open(ARGS.functions, encoding="utf-8") as fh:
            for line in fh:
                row = json.loads(line)
                funcs.append({"rva": int(row["rva"], 16), "end": int(row["end"], 16),
                              "size": row["size"], "thunk": row["thunk"],
                              "callees": row["callees"], "mnem0": row["mnem0"],
                              "first": row.get("first", "")})
        print("loaded %d IDB functions from %s" % (len(funcs), ARGS.functions))
    else:
        print("functions file not found; writing pdata only")

    os.makedirs(os.path.dirname(ARGS.out) or ".", exist_ok=True)
    with open(ARGS.out, "w", encoding="utf-8", newline="\n") as fh:
        for en in entries:
            fh.write(json.dumps({"begin": "%08x" % en["begin"], "end": "%08x" % en["end"],
                                 "unwind": "%08x" % en["unwind"], "chain": en["chain"]}) + "\n")

    if not funcs:
        return
    res = reconcile(entries, funcs)
    summary = {k: v for k, v in res.items() if not k.startswith("_")}
    batch_path = r"local\symbols\define-batch.jsonl"
    with open(batch_path, "w", encoding="utf-8", newline="\n") as fh:
        for begin, v in sorted(res["_missing"].items()):
            fh.write(json.dumps({"addr": "0x%x" % begin, "end": "0x%x" % v["end"],
                                 "chain_parent": v["chain"], "size_of_prolog": v["sp"],
                                 "count_of_codes": v["cc"]}) + "\n")
    summary["define_batch"] = batch_path
    summary["define_batch_rows"] = len(res["_missing"])
    summary["pdata_declared_entries"] = PDATA_SIZE // 12
    summary["image"] = os.path.abspath(ARGS.image)
    summary["functions_source"] = os.path.abspath(ARGS.functions)
    with open(ARGS.summary, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, sort_keys=True)
    print(json.dumps(summary, indent=2, sort_keys=True))

    print("\npdata-only (non-chain) samples:", ["%08x" % e["begin"] for e in res["_only_plain"][:8]])
    print("idb-no-unwind frame-anomaly samples:", ["%08x" % f["rva"] for f in res["_anomaly"][:8]])
    print("idb-no-unwind inside-pdata-range samples:", ["%08x" % f["rva"] for f in res["_in_range"][:5]])
    print("idb-no-unwind thunk samples:", ["%08x" % f["rva"] for f in res["_thunk"][:5]])
    print("idb-no-unwind frameless samples:", ["%08x" % f["rva"] for f in res["_frameless"][:5]])


if __name__ == "__main__":
    main()
