"""Extract per-function literal tables from strings.jsonl (no IDA needed).

`acu_gfx_register_shader_techniques` (0x22f8420) registers 799 techniques; each
technique name is a literal whose host function is that RVA, so the table can be
extracted from the census string export. Output order is string-RVA order (the
order the literals appear in .rdata), which is NOT verified to be registration
order -- the function chains entries explicitly.

Usage
-----
    py -3 tools/symbols/extract_literals.py --host 0x22f8420 --out local/symbols/gfx-techniques.jsonl
    py -3 tools/symbols/extract_literals.py --host 0x18975c0 --prefix Exit_ --out ...
"""

import argparse
import json


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--strings", default=r"local\symbols\strings.jsonl")
    ap.add_argument("--host", required=True, help="host function RVA, e.g. 0x22f8420")
    ap.add_argument("--prefix", default=None, help="only keep literals starting with this")
    ap.add_argument("--min-len", type=int, default=3)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    host = int(args.host, 16)

    rows = []
    with open(args.strings, encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            if not r.get("host") or int(r["host"], 16) != host:
                continue
            text = r.get("text")
            if text is None or len(text) < args.min_len:
                continue
            if args.prefix and not text.startswith(args.prefix):
                continue
            rows.append({"index": len(rows), "rva": r["rva"], "name": text,
                         "n_xrefs": r["n_xrefs"]})

    with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
        for r in rows:
            fh.write(json.dumps(r, sort_keys=True) + "\n")

    print("host %08x: %d literals -> %s" % (host, len(rows), args.out))
    if rows:
        print("  first:", [r["name"] for r in rows[:3]])
        print("  last :", [r["name"] for r in rows[-3:]])
        lens = sorted(len(r["name"]) for r in rows)
        print("  name length min/median/max: %d / %d / %d"
              % (lens[0], lens[len(lens) // 2], lens[-1]))
        dup = len(rows) - len({r["name"] for r in rows})
        print("  duplicate names:", dup)


if __name__ == "__main__":
    main()
