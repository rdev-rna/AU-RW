"""Name thunks by their target (factual, mechanical).

A thunk's whole body is a jump to another address, so `acu_thunk_to_<rva>` states
exactly what the function is and collapses jump chains for later reading. This is
the IDA `j_sub_X` convention with a stable prefix.

Usage
-----
    py -3 tools/symbols/label_thunks.py [--apply]
"""

import argparse
import json
import sqlite3

FUNCS = r"local\symbols\functions.jsonl"
DB = r"local\symbols\acu_symbols.sqlite"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--functions", default=FUNCS)
    ap.add_argument("--db", default=DB)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    targets = {}
    with open(args.functions, encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            if r.get("jump_target"):
                targets[int(r["rva"], 16)] = int(r["jump_target"], 16)

    con = sqlite3.connect(args.db)
    con.execute("PRAGMA journal_mode=WAL")
    rows = con.execute("select rva from function where name is null and bucket='thunk'").fetchall()
    planned = []
    for (rva,) in rows:
        tgt = targets.get(rva)
        if tgt is None:
            continue
        planned.append(("acu_thunk_to_%08x" % tgt,
                        "thunk: body is a single jump to RVA %08x (census jump_target)" % tgt,
                        rva))
    print(json.dumps({"thunk_rows_unnamed": len(rows), "with_target": len(planned)}, indent=2))

    if args.apply and planned:
        con.executemany(
            "update function set name=?, confidence='observed', role='thunk', evidence=? "
            "where rva=? and name is null", planned)
        con.commit()
        named = con.execute("select count(*) from function where name is not null").fetchone()[0]
        unnamed = con.execute("select count(*) from function where name is null").fetchone()[0]
        print("named:", named, "unnamed:", unnamed)
    con.close()


if __name__ == "__main__":
    main()
