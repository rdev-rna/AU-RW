"""Full shader inventory for the technique registry (W7).

Consumes `local/symbols/gfx-registrations-all.jsonl` (every registration-shaped
call in `acu_gfx_register_shader_techniques`, grouped by callee) and the runtime
image, then emits `docs/references/acu-shaders.csv` with one row per
registration: callee, technique name, stage, blob size, pointer, content id and
a `shared_with` count for byte-identical programs.

The six registration callees each serve one D3D stage, which is measured (from
the SHEX/SHDR version token), not assumed.

Usage
-----
    py -3 tools/symbols/shader_inventory.py
"""

import hashlib
import json
import struct
import sys
from collections import Counter, OrderedDict

IMAGE = r"local\dump\ACU_dump.raw"
REGS = r"local\symbols\gfx-registrations-all.jsonl"
OUT = r"docs\references\acu-shaders.csv"

STAGES = {0: "pixel", 1: "vertex", 2: "geometry", 3: "hull", 4: "domain", 5: "compute"}


def stage_of(d, rva):
    total, n = struct.unpack_from("<II", d, rva + 24)
    if not (32 <= total <= 1 << 22) or rva + total > len(d) or n > 64:
        return None, total
    offs = struct.unpack_from("<%dI" % n, d, rva + 32)
    for off in offs:
        if d[rva + off:rva + off + 4] in (b"SHEX", b"SHDR"):
            tok = struct.unpack_from("<I", d, rva + off + 8)[0]
            return STAGES.get((tok >> 16) & 0xFFFF, "type%d" % ((tok >> 16) & 0xFFFF)), total
    return None, total


def main():
    d = open(IMAGE, "rb").read()
    rows = [json.loads(l) for l in open(REGS, encoding="utf-8")]
    out, groups = [], {}
    for r in rows:
        ptr = r["ptr"]
        if ptr.startswith("unk_"):
            rva = int(ptr.split("_")[1], 16)
            kind = "dxbc" if d[rva:rva + 4] == b"DXBC" else "data"
        else:
            rva, kind = None, "code"
        stage, total = (None, None)
        cid = ""
        if kind == "dxbc":
            stage, total = stage_of(d, rva)
            cid = hashlib.sha256(d[rva:rva + total]).hexdigest()[:16]
            groups.setdefault(cid, []).append(r["name"])
        out.append([r["callee"], r["name"], stage or kind, r["size"], ptr or "", cid])

    counts = Counter((r[0], r[2]) for r in out)
    with open(OUT, "w", encoding="utf-8", newline="") as fh:
        import csv
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["callee", "technique", "stage", "size", "pointer", "content_sha16"])
        for r in out:
            w.writerow(r)

    stage_hist = Counter(r[2] for r in out)
    dxbc = sum(1 for r in out if r[2] in STAGES.values())
    distinct = len(groups)
    shared = sum(len(v) - 1 for v in groups.values())
    print(json.dumps({
        "registrations": len(out),
        "dxbc": dxbc,
        "non_dxbc": len(out) - dxbc,
        "distinct_dxbc_programs": distinct,
        "duplicate_registrations": shared,
        "stage_histogram": dict(stage_hist),
        "by_callee": {"%s/%s" % k: v for k, v in counts.most_common(12)},
        "total_dxbc_bytes": sum(r[3] for r in out if r[2] in STAGES.values()),
        "out": OUT,
    }, indent=2))


if __name__ == "__main__":
    main()
