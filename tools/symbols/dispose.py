"""Dispose of unnamed functions with evidence, without inventing names (§0, §7.4).

Two dispositions are defensible from computed facts alone:

  fptr_table_member            the function's start is a slot target of a
                           function-pointer table found in .rdata/.data. The
                           reason records the lowest table+slot that references
                           it, so a reader can go and look. §7.7 reserves the
                           slot name form, but naming needs an *owner*; without
                           one the function stays unnamed and the bucket carries
                           the structure.

  unreferenced_anonymous   no code caller, no data reference, not a slot target,
                           and no string literal -- the three checks §8.4
                           requires before "unused" may even be stated. It is
                           recorded as unreferenced, not dead.

Everything else stays `unknown`: it is reached from unnamed code and can only be
resolved by reading it. This tool never sets `name`.

Usage
-----
    py -3 tools/symbols/dispose.py [--apply]
"""

import argparse
import json
import sqlite3
from collections import Counter, defaultdict

VTABLES = r"local\symbols\vtables.jsonl"
DB = r"local\symbols\acu_symbols.sqlite"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vtables", default=VTABLES)
    ap.add_argument("--functions", default=r"local\symbols\functions.jsonl")
    ap.add_argument("--db", default=DB)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    # data-reference counts live in the census export, not in the registry
    drefs = {}
    with open(args.functions, encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            drefs[int(r["rva"], 16)] = r.get("data_refs_in") or 0

    # lowest (vtable, slot) per target
    first = {}
    slot_count = Counter()
    with open(args.vtables, encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            t = int(r["target"], 16)
            slot_count[t] += 1
            key = (int(r["vtable"], 16), int(r["slot"]))
            if t not in first or key < first[t]:
                first[t] = key

    con = sqlite3.connect(args.db)
    con.execute("PRAGMA journal_mode=WAL")
    rows = con.execute(
        "select rva, n_callers, flags, n_strings, name from function "
        "where name is null and (bucket='unknown' or bucket is null)").fetchall()
    print("unnamed unknown functions:", len(rows))

    # data-reference count is not a stored column; the vtable sweep already gives
    # the only data-reference class that matters here (slot targets).
    fptr_table_member, unreferenced, left = [], [], 0
    for rva, callers, flags, nstr, _ in rows:
        if rva in first:
            fptr_table_member.append((rva, first[rva], slot_count[rva]))
        elif (callers or 0) == 0 and (drefs.get(rva, 0)) == 0 and (nstr or 0) == 0:
            unreferenced.append(rva)
        else:
            left += 1

    print(json.dumps({
        "unnamed": len(rows),
        "fptr_table_member": len(fptr_table_member),
        "unreferenced_anonymous": len(unreferenced),
        "unknown_remaining": left,
        "share_disposed": round(100.0 * (len(fptr_table_member) + len(unreferenced)) / max(1, len(rows)), 1),
    }, indent=2))

    if args.apply:
        con.executemany(
            "update function set bucket='fptr_table_member', bucket_reason=?, confidence='observed', "
            "role='virtual', evidence=? where rva=?",
            [("rule.vtable_slot", "slot target of function-pointer table %08x at +0x%02x "
              "(of %d slots referencing it); found by tools/symbols/vtable_sweep.py over the "
              "runtime image, image-base 0x140000000" % (t, off, n), rva)
             for rva, (t, off), n in fptr_table_member])
        con.executemany(
            "update function set bucket='unreferenced_anonymous', bucket_reason=?, "
            "confidence='observed', evidence=? where rva=?",
            [("rule.unreferenced_anonymous",
              "no code caller, no data reference, not a slot target of any of the 21,465 "
              "function-pointer tables, and no string literal (three checks, ACU-RE-0047)",
              rva)
             for rva in unreferenced])
        con.commit()
        hist = con.execute("select bucket, count(*) from function group by bucket order by 2 desc").fetchall()
        print("bucket histogram after dispose:")
        for b, n in hist:
            print("  %-24s %d" % (b, n))
        null_bucket = con.execute("select count(*) from function where bucket is null").fetchone()[0]
        unnamed = con.execute("select count(*) from function where name is null").fetchone()[0]
        print("bucket NULL:", null_bucket, "| unnamed:", unnamed)
    con.close()


if __name__ == "__main__":
    main()
