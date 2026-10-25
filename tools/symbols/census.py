"""Whole-binary census export for ACU (P0-2, P0-5, P0-6).

This is an **IDAPython** script: it runs inside IDA, not under CPython.
It writes JSONL artefacts that are the evidence base for the function/string
census and for the cheap bucket classifier (docs/HANDOFF-FULL-RE.md §6.1, §7.4).

Run (headless, on a *copy* of the IDB -- one writer discipline, §3.5):

    $env:ACU_CENSUS_OUT = "E:\\acu-census\\out"
    & "C:\\Program Files\\IDA Professional 9.3\\idat.exe" -A `
        -S"<repo>\\tools\\symbols\\census.py" -L"E:\\acu-census\\census.log" `
        "E:\\acu-census\\ACU_census.i64"

Outputs in ``ACU_CENSUS_OUT``:

  meta.json            counts and identity of the database actually opened
  functions.jsonl      one row per function (start address), with cheap features
  calls.jsonl          unique (from,to) code-reference edges between functions
  import_stubs.jsonl   structural IAT stubs (FF 25 / jmp qword ptr [rip+d])
  strings.jsonl        every string in IDA's string list, with xref + host
  globals.jsonl        every named non-function location
  progress.txt         phase log (tail it to watch a long run)

Design notes
------------
* The dumped image has **no PE header**, so IDA reports 0 imports and 0
  entry points. ``import_stub`` is therefore detected structurally: a function
  whose whole body is ``jmp qword ptr [rip+disp32]`` (``FF 25 xx xx xx xx``).
  Each stub's slot address and the pointer value stored in the slot are
  recorded, which is the only import evidence this dump can carry.
* Addresses are written as 8-digit lowercase hex RVAs without ``0x`` because
  the IDB image base is 0 and every consumer joins on RVA.
* Nothing here writes to the database: no rename, no type, no comment.
"""

import json
import os
import time

import ida_auto
import ida_bytes
import ida_entry
import ida_funcs
import ida_gdl
import ida_nalt
import ida_segment
import ida_strlist
import ida_ua
import idautils

OUT = os.environ.get("ACU_CENSUS_OUT") or r"E:\acu-census\out"
PROGRESS = os.path.join(OUT, "progress.txt")
# Smoke runs: process only the first N functions (0 = all). Never import this
# into a published artefact; meta.json records the limit that was in force.
LIMIT = int(os.environ.get("ACU_CENSUS_LIMIT") or "0")

# The dump is a relocated runtime image: internal pointers are 0x140000000-based
# even though the IDB image base is 0. Anything outside this window, reached
# through an indirect call/jmp, is a foreign (DLL) target -- the only import
# evidence a headerless dump can carry.
IMG_LO = 0x140000000
IMG_HI = 0x140000000 + 0x7825000

# IDA 9.x moved is_strlit; keep both spellings working.
_is_strlit = getattr(ida_nalt, "is_strlit", None) or getattr(ida_bytes, "is_strlit")


def hx(ea):
    return "%08x" % (ea & 0xFFFFFFFFFFFFFFFF) if ea is not None else None


def log(msg):
    line = "%s %s\n" % (time.strftime("%H:%M:%S"), msg)
    with open(PROGRESS, "a", encoding="utf-8") as fh:
        fh.write(line)


def write_jsonl(name, rows):
    path = os.path.join(OUT, name)
    n = 0
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False, sort_keys=True))
            fh.write("\n")
            n += 1
    log("wrote %s rows=%d" % (name, n))
    return n


def main():
    started = time.time()
    os.makedirs(OUT, exist_ok=True)
    log("start auto_wait")
    ida_auto.auto_wait()
    log("auto_wait done")

    qty = ida_funcs.get_func_qty()
    seg = ida_segment.get_first_seg()
    seg_start, seg_end = seg.start_ea, seg.end_ea

    meta = {
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "input_path": ida_nalt.get_input_file_path(),
        "imagebase": hx(ida_nalt.get_imagebase()),
        "segment": {"name": ida_segment.get_segm_name(seg), "start": hx(seg_start), "end": hx(seg_end)},
        "func_qty_get_func_qty": qty,
        "func_qty_iterated": 0,
        "func_with_thunk_flag": 0,
        "func_with_tail_flag": 0,
        "func_with_lib_flag": 0,
        "entry_qty": ida_entry.get_entry_qty(),
        "import_module_qty": ida_nalt.get_import_module_qty(),
        "string_qty": ida_strlist.get_strlist_qty(),
        "census_limit": LIMIT,
        "ida_version": getattr(__import__("ida_pro"), "get_kernel_version", lambda: "unknown")(),
    }
    log("func_qty=%d strings=%d" % (qty, meta["string_qty"]))

    # ---------------- pass 1: function table + structural stub detection ----
    funcs = []          # list of (start, end, flags)
    starts = set()
    stubs = {}
    for i in range(qty):
        f = ida_funcs.getn_func(i)
        if f is None:
            continue
        starts.add(f.start_ea)
        funcs.append((f.start_ea, f.end_ea, f.flags))
    meta["func_qty_iterated"] = len(funcs)
    if LIMIT:
        funcs = funcs[:LIMIT]
        meta["func_qty_processed"] = len(funcs)
    log("pass1 function table: %d (processed %d)" % (meta["func_qty_iterated"], len(funcs)))

    for start, end, flags in funcs:
        if flags & ida_funcs.FUNC_THUNK:
            meta["func_with_thunk_flag"] += 1
        if flags & ida_funcs.FUNC_TAIL:
            meta["func_with_tail_flag"] += 1
        if flags & getattr(ida_funcs, "FUNC_LIB", 0):
            meta["func_with_lib_flag"] += 1
        # Structural IAT stub: FF 25 <disp32> at the entry, no other body.
        size = end - start
        if 6 <= size <= 16:
            raw = ida_bytes.get_bytes(start, size)
            if raw and raw[0] == 0xFF and raw[1] == 0x25:
                disp = int.from_bytes(raw[2:6], "little", signed=True)
                slot = (start + 6 + disp) & 0xFFFFFFFFFFFFFFFF
                try:
                    value = ida_bytes.get_qword(slot)
                except Exception:
                    value = None
                stubs[start] = {
                    "rva": start,
                    "size": size,
                    "slot": slot,
                    "value": value,
                    "name": ida_funcs.get_func_name(start),
                }
    log("pass1 done: import stubs=%d" % len(stubs))

    # ---------------- pass 2: per-function features -------------------------
    fn_rows = []
    edge_rows = []
    caller_count = {}
    iat_slots = {}
    mnem = ida_ua.print_insn_mnem

    for n, (start, end, flags) in enumerate(funcs):
        name = ida_funcs.get_func_name(start)
        n_insns = 0
        callees = set()
        str_refs = set()
        ext_calls = set()
        foreign = set()
        try:
            fobj = ida_funcs.get_func(start)
            blocks = len(list(ida_gdl.FlowChart(fobj))) if fobj is not None else 0
        except Exception:
            blocks = 0
        for head in idautils.FuncItems(start):
            n_insns += 1
            for tgt in idautils.CodeRefsFrom(head, 0):
                if tgt == head:
                    continue
                callees.add(tgt)
                if tgt in stubs:
                    ext_calls.add(tgt)
            m = mnem(head)
            for tgt in idautils.DataRefsFrom(head):
                try:
                    if _is_strlit(ida_bytes.get_full_flags(tgt)):
                        str_refs.add(tgt)
                except Exception:
                    pass
            if m.startswith("call") or m.startswith("jmp"):
                # x64 has no jmp stubs: an import is an indirect call/jmp through
                # a slot holding a pointer outside this module. IDA creates no
                # xref to the slot in a headerless dump, so decode it from bytes:
                # skip REX prefixes, require FF /2 or FF /4 (ModRM 00 r 101 =
                # RIP+disp32), and resolve disp against the instruction end.
                raw = ida_bytes.get_bytes(head, 8) or b""
                i = 0
                while i < len(raw) and 0x40 <= raw[i] <= 0x4F:
                    i += 1
                if i + 6 <= len(raw) and raw[i] == 0xFF and raw[i + 1] in (0x15, 0x25):
                    disp = int.from_bytes(raw[i + 2:i + 6], "little", signed=True)
                    slot = head + ida_bytes.get_item_size(head) + disp
                    if 0 <= slot < IMG_HI - IMG_LO:
                        v = ida_bytes.get_qword(slot)
                        if v and not (IMG_LO <= v < IMG_HI):
                            foreign.add((slot, v))
        for tgt in callees:
            caller_count[tgt] = caller_count.get(tgt, 0) + 1
            if tgt in starts:
                edge_rows.append({"from": hx(start), "to": hx(tgt)})

        first = ida_bytes.get_bytes(start, 16) or b""
        jump_target = None
        if first[:1] == b"\xe9" and len(first) >= 5:
            rel = int.from_bytes(first[1:5], "little", signed=True)
            jump_target = hx((start + 5 + rel) & 0xFFFFFFFFFFFFFFFF)
        elif first[:2] == b"\xff\x25":
            jump_target = hx(stubs[start]["slot"]) if start in stubs else None

        fn_rows.append({
            "rva": hx(start),
            "end": hx(end),
            "size": end - start,
            "flags": int(flags),
            "thunk": bool(flags & ida_funcs.FUNC_THUNK),
            "tail": bool(flags & ida_funcs.FUNC_TAIL),
            "lib": bool(flags & getattr(ida_funcs, "FUNC_LIB", 0)),
            "seg": ida_segment.get_segm_name(ida_segment.getseg(start)),
            "name": name,
            "callees": len(callees),
            "strings": len(str_refs),
            "ext_calls": len(ext_calls),
            "import_calls": len(foreign),
            "data_refs_in": len(list(idautils.DataRefsTo(start))),
            "blocks": blocks,
            "insns": n_insns,
            "first": first.hex(),
            "mnem0": mnem(start),
            "import_stub": start in stubs,
            "jump_target": jump_target,
        })
        for slot, value in foreign:
            iat_slots.setdefault(slot, set()).add(value)
        if n and n % 20000 == 0:
            log("pass2 %d/%d" % (n, len(funcs)))

    log("pass2 done: rows=%d edges=%d" % (len(fn_rows), len(edge_rows)))

    # n_callers is only known after every edge has been seen.
    for row in fn_rows:
        row["callers"] = caller_count.get(int(row["rva"], 16), 0)

    # ---------------- strings ----------------------------------------------
    str_rows = []
    # NOTE: idautils.Strings rebuilds the list (build_strlist) on construction and
    # yields 90,144 rows under the DB's restored options, while the saved list
    # reports 90,641. P0-5 publishes the rebuild definition (reproducible from a
    # fixed image + options); the saved-list figure is recorded in meta.
    saved_qty = ida_strlist.get_strlist_qty()
    strings_enum = idautils.Strings()
    # Pinned options: C + UTF-16, min length 5, 7-bit only. This reproduces the
    # IDB's saved 90,641 exactly; IDA's default setup (C only) yields 90,144.
    strings_enum.setup(strtypes=[ida_nalt.STRTYPE_C, ida_nalt.STRTYPE_C_16],
                       minlen=5, only_7bit=True)
    strings_iter = list(strings_enum)
    s_qty = len(strings_iter)
    if LIMIT:
        strings_iter = strings_iter[:2000]  # smoke run only
    meta["strings_saved_qty_at_open"] = saved_qty
    meta["strings_after_rebuild"] = s_qty
    meta["strings_options"] = {"strtypes": ["STRTYPE_C", "STRTYPE_C_16"], "minlen": 5, "only_7bit": True}
    for i, item in enumerate(strings_iter):
        ea = item.ea
        strtype = int(item.strtype)
        length = int(item.length)
        raw = None
        try:
            raw = ida_bytes.get_strlit_contents(ea, length, strtype)
        except Exception:
            raw = None
        text = None
        if raw is not None:
            try:
                text = raw.decode("utf-8", "backslashreplace")
            except Exception:
                text = repr(raw)
        xrefs = list(idautils.XrefsTo(ea, 0))
        host = None
        for x in xrefs:
            f = ida_funcs.get_func(x.frm)
            if f is not None:
                host = hx(f.start_ea)
                break
        str_rows.append({
            "rva": hx(ea),
            "len": length,
            "strtype": strtype,
            "n_xrefs": len(xrefs),
            "host": host,
            "text": text,
        })
        if i and i % 30000 == 0:
            log("strings %d/%d" % (i, s_qty))

    # ---------------- globals ---------------------------------------------
    glob_rows = []
    for ea, name in idautils.Names():
        if ea in starts:
            continue
        if not ida_bytes.is_data(ida_bytes.get_full_flags(ea)):
            continue
        glob_rows.append({
            "rva": hx(ea),
            "name": name,
            "size": ida_bytes.get_item_size(ea),
            "data_refs": len(list(idautils.DataRefsTo(ea))),
            "code_refs": len(list(idautils.CodeRefsTo(ea, 0))),
        })

    meta["func_qty_end"] = ida_funcs.get_func_qty()
    meta["counts"] = {
        "functions": len(fn_rows),
        "call_edges": len(edge_rows),
        "import_stubs": len(stubs),
        "iat_slots_foreign": len(iat_slots),
        "functions_with_foreign_calls": sum(1 for r in fn_rows if r["import_calls"]),
        "strings": len(str_rows),
        "strings_with_xref": sum(1 for r in str_rows if r["n_xrefs"] > 0),
        "globals": len(glob_rows),
        "seconds": round(time.time() - started, 1),
    }

    write_jsonl("functions.jsonl", fn_rows)
    write_jsonl("calls.jsonl", edge_rows)
    write_jsonl("import_stubs.jsonl", [
        {"rva": hx(s["rva"]), "size": s["size"], "slot": hx(s["slot"]),
         "value": hx(s["value"]) if s["value"] else None, "name": s["name"]}
        for s in stubs.values()
    ])
    write_jsonl("iat_slots.jsonl", [
        {"slot": hx(slot), "values": sorted(hx(v) for v in vals), "n_values": len(vals)}
        for slot, vals in sorted(iat_slots.items())
    ])
    write_jsonl("strings.jsonl", str_rows)
    write_jsonl("globals.jsonl", glob_rows)
    with open(os.path.join(OUT, "meta.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=2, sort_keys=True)
    log("DONE %s" % json.dumps(meta["counts"]))


main()
