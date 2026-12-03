"""Apply hand-judged name proposals to the registry, then emit the IDA batch (§7.6).

The registry is the source of truth; IDA is a mirror. Proposals are a JSONL of
``{rva, name, confidence, role, evidence, subsystem}`` rows produced by an
investigation (never typed straight into IDA). This tool:

  1. validates every proposal against the census function table (a proposal for
     an address that is not a function start is rejected, not silently applied);
  2. upserts ``function.name/confidence/role/evidence/subsystem``;
  3. moves any previous name into ``symbol.alias`` so ``canonical`` history is
     never destroyed (AGENTS.md: preserve original names);
  4. emits the IDA rename batch.

Usage
-----
    py -3 tools/symbols/apply_names.py --proposals local/symbols/name-proposals.jsonl [--dry-run]
"""

import argparse
import json
import os
import sqlite3

FUNCS = r"local\symbols\functions.jsonl"
DB = r"local\symbols\acu_symbols.sqlite"
BATCH = r"local\symbols\rename-batch.txt"
ALLOWED = {"hypothesis", "observed", "corroborated", "verified", "implemented"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--proposals", default=r"local\symbols\name-proposals.jsonl")
    ap.add_argument("--functions", default=FUNCS)
    ap.add_argument("--db", default=DB)
    ap.add_argument("--batch", default=BATCH)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    rows = [json.loads(l) for l in open(args.proposals, encoding="utf-8") if l.strip()]
    wanted = {int(r["rva"], 16) for r in rows}
    starts, names = {}, {}
    with open(args.functions, encoding="utf-8") as fh:
        for line in fh:
            row = json.loads(line)
            rva = int(row["rva"], 16)
            if rva in wanted:
                starts[rva] = row
                names[rva] = row.get("name")

    ok, rejected = [], []
    for r in rows:
        rva = int(r["rva"], 16)
        if r.get("confidence") not in ALLOWED:
            rejected.append((r["rva"], "bad confidence %r" % r.get("confidence")))
            continue
        if not r.get("evidence"):
            rejected.append((r["rva"], "no evidence"))
            continue
        if rva not in starts:
            rejected.append((r["rva"], "not an IDB function start"))
            continue
        ok.append(r)

    print("proposals %d, applicable %d, rejected %d" % (len(rows), len(ok), len(rejected)))
    for r in ok:
        print("  %s  %-44s %-12s %s" % (r["rva"], r["name"], r["confidence"], r.get("subsystem", "-")))
    for rva, why in rejected:
        print("  REJECT %s: %s" % (rva, why))

    if not args.dry_run and ok:
        con = sqlite3.connect(args.db)
        con.execute("PRAGMA journal_mode=WAL")
        for r in ok:
            rva = int(r["rva"], 16)
            prev = names.get(rva)
            if prev and prev != r["name"]:
                con.execute(
                    "INSERT INTO symbol (kind, rva, name, alias, confidence, evidence, finding_id) "
                    "VALUES ('alias',?,?,?,?,?,?)",
                    (rva, prev, r["name"], "observed",
                     "previous name before %s" % r["name"], r.get("finding", "")))
            con.execute(
                "UPDATE function SET name=?, confidence=?, role=?, evidence=?, subsystem=? WHERE rva=?",
                (r["name"], r["confidence"], r.get("role"), r["evidence"],
                 r.get("subsystem"), rva))
        con.commit()
        n = con.execute("select count(*) from function where name is not null").fetchone()[0]
        con.close()
        print("registry updated; %d functions now named" % n)

    os.makedirs(os.path.dirname(args.batch) or ".", exist_ok=True)
    with open(args.batch, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("# rename batch from local/symbols/name-proposals.jsonl\n")
        for r in ok:
            fh.write("%s %s\n" % (r["rva"], r.get("ida_name", r["name"])))
    print("batch -> %s (%d entries)" % (args.batch, len(ok)))


if __name__ == "__main__":
    main()
