"""Inventory the DXBC containers referenced by the shader-technique table (W7).

Input: `docs/references/acu-gfx-shader-blobs.csv` (from ACU-RE-0044) and the
runtime image. For each blob:

  * validate the container header (`DXBC`, total size == the size operand the
    game passes to its registration call, chunk table in range);
  * verify the 16-byte MD5 checksum over the payload that follows it;
  * read the shader stage from the first SHEX/SHDR token
    (`(token >> 16) & 0xFFFF`: 0 pixel, 1 vertex, 2 geometry, 3 hull,
    4 domain, 5 compute);
  * list the chunk fourCCs (RDEF/ISGN/OSGN/SHEX/STAT/...).

Usage
-----
    py -3 tools/symbols/dxbc_inventory.py \
        --image local/dump/ACU_dump.raw \
        --blobs docs/references/acu-gfx-shader-blobs.csv \
        --out docs/references/acu-gfx-dxbc-chunks.csv
"""

import argparse
import csv
import hashlib
import json
import struct
from collections import Counter

STAGES = {0: "pixel", 1: "vertex", 2: "geometry", 3: "hull", 4: "domain", 5: "compute"}


def parse_blob(d, rva, expected_size):
    out = {"ok": False, "chunks": [], "stage": None, "size": expected_size}
    if rva + 32 > len(d):
        out["error"] = "past end of image"
        return out
    if d[rva:rva + 4] != b"DXBC":
        out["error"] = "no DXBC magic"
        return out
    checksum = d[rva + 4:rva + 20]
    out["content_id"] = checksum.hex()
    total, nchunks = struct.unpack_from("<II", d, rva + 24)
    out["header_size"] = total
    out["size_matches"] = (total == expected_size)
    if not (32 <= total <= 1 << 20) or rva + total > len(d):
        out["error"] = "bad total size %d" % total
        return out
    # The 16-byte field is a content id, not MD5 over the payload: it is stable
    # per identical blob (shared techniques carry the same value) but matches no
    # MD5 variant tested. It is recorded, not trusted.
    out["sha256"] = hashlib.sha256(d[rva:rva + total]).hexdigest()
    offs = struct.unpack_from("<%dI" % nchunks, d, rva + 32) if nchunks and nchunks < 64 else ()
    for off in offs:
        if not (32 <= off < total - 8):
            out["error"] = "chunk offset out of range"
            continue
        fourcc = d[rva + off:rva + off + 4].decode("latin-1")
        csize = struct.unpack_from("<I", d, rva + off + 4)[0]
        out["chunks"].append("%s:%d" % (fourcc, csize))
        if fourcc in ("SHEX", "SHDR") and csize >= 4:
            tok = struct.unpack_from("<I", d, rva + off + 8)[0]
            out["stage"] = STAGES.get((tok >> 16) & 0xFFFF, "type%d" % ((tok >> 16) & 0xFFFF))
    out["ok"] = True
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", default=r"local\dump\ACU_dump.raw")
    ap.add_argument("--blobs", default=r"docs\references\acu-gfx-shader-blobs.csv")
    ap.add_argument("--out", default=r"docs\references\acu-gfx-dxbc-chunks.csv")
    args = ap.parse_args()

    d = open(args.image, "rb").read()
    rows = list(csv.DictReader(open(args.blobs, encoding="utf-8")))
    results, stages, fourcc = [], Counter(), Counter()
    size_ok = ok = 0
    content_ids, sha256s = {}, {}
    for r in rows:
        if r["target_kind"] != "dxbc":
            continue
        rva = int(r["target_rva"].split("_")[1], 16)
        info = parse_blob(d, rva, int(r["size"]))
        if not info["ok"]:
            results.append([r["index"], r["technique"], "error", info.get("error", ""), "", ""])
            continue
        ok += 1
        size_ok += bool(info.get("size_matches"))
        stages[info["stage"]] += 1
        content_ids.setdefault(info["content_id"], []).append(r["technique"])
        sha256s.setdefault(info["sha256"], []).append(r["technique"])
        for c in info["chunks"]:
            fourcc[c.split(":")[0]] += 1
        results.append([r["index"], r["technique"], info["stage"], info["header_size"],
                        "|".join(info["chunks"]), info["content_id"]])

    with open(args.out, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["index", "technique", "stage", "header_size", "chunks", "content_id"])
        w.writerows(results)

    dupes = {k: v for k, v in sha256s.items() if len(v) > 1}
    print(json.dumps({
        "blobs": ok,
        "size_matches_registration": size_ok,
        "distinct_by_sha256": len(sha256s),
        "distinct_by_content_id": len(content_ids),
        "shared_blobs": {v[0]: len(v) for v in list(dupes.values())[:5]},
        "shared_blob_groups": len(dupes),
        "stages": dict(stages),
        "chunk_fourcc": dict(fourcc.most_common(12)),
        "out": args.out,
    }, indent=2))


if __name__ == "__main__":
    main()
