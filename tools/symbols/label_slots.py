"""Give every function-pointer-table member a structural slot label (ACU-RE-0048).

A slot name is derived, not invented: it states the table (by RVA) and the byte
offset of the slot that points at the function. It makes no claim about the
class, so it is recorded with `confidence='hypothesis'` and the unmistakable
prefix `acu_fpt_`. The registry keeps `canonical` (IDA's `sub_*`) untouched, and
one DELETE removes the whole layer if it ever misleads:

    update function set name=NULL where name like 'acu_fpt_%'

Only functions that are (a) unnamed and (b) already bucketed `fptr_table_member`
are relabelled; nothing else is touched.

Usage
-----
    py -3 tools/symbols/label_slots.py [--apply]
"""

import argparse
import json
import sqlite3
from collections import Counter

VTABLES = r"local\symbols\vtables.jsonl"
DB = r"local\symbols\acu_symbols.sqlite"
PREFIX = "acu_fpt_"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vtables", default=VTABLES)
    ap.add_argument("--db", default=DB)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    # lowest (table, slot) per target, and how many slots reference it
    first, count = {}, Counter()
    with open(args.vtables, encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            t = int(r["target"], 16)
            count[t] += 1
            key = (int(r["vtable"], 16), int(r["slot"]))
            if t not in first or key < first[t]:
                first[t] = key

    con = sqlite3.connect(args.db)
    con.execute("PRAGMA journal_mode=WAL")
    rows = con.execute(
        "select rva from function where name is null and bucket='fptr_table_member'").fetchall()
    planned = []
    for (rva,) in rows:
        key = first.get(rva)
        if not key:
            continue
        table, off = key
        planned.append((
            "%s%08x::virtual_0x%02x" % (PREFIX, table, off),
            "structural slot label: table RVA %08x slot +0x%02x points at this function "
            "(%d slots reference it). No class claim; see ACU-RE-0047/0048" % (table, off, count[rva]),
            rva))
    print(json.dumps({"candidates": len(rows), "planned": len(planned)}, indent=2))

    if args.apply and planned:
        con.executemany(
            "update function set name=?, confidence='hypothesis', role='virtual', "
            "evidence=? where rva=? and name is null", planned)
        con.commit()
        named = con.execute("select count(*) from function where name is not null").fetchone()[0]
        structural = con.execute(
            "select count(*) from function where name like 'acu_fpt_%'").fetchone()[0]
        unnamed = con.execute("select count(*) from function where name is null").fetchone()[0]
        print("named total:", named, "| of which structural:", structural, "| unnamed:", unnamed)
        for b, n in con.execute("select bucket, count(*) from function group by bucket order by 2 desc"):
            print("   %-24s %d" % (b, n))
    con.close()


if __name__ == "__main__":
    main()
