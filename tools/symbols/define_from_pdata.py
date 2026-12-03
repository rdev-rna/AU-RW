"""Define the `.pdata`-derived missing functions in the IDB (P0-3 follow-up).

Reads ``local/symbols/define-batch.jsonl`` (emitted by ``pdata_inventory.py``)
and defines each ``{addr, end}`` pair with explicit bounds, so IDA never infers
a bound that swallows data.

The batch was filtered before emission:
  * plain non-chain `.pdata` entries whose start no IDB function covers (1,983);
  * chained parents outside the IDB that have SizeOfProlog > 0 or unwind codes
    (581). A chained parent with neither is a split region, not a function.

Run headless on the IDB itself while no MCP session holds it open (single-writer
discipline, HANDOFF §3.5):

    $env:ACU_DEFINE_BATCH = "C:\\...\\local\\symbols\\define-batch.jsonl"
    & idat.exe -A -S"<repo>\\tools\\symbols\\define_from_pdata.py" -L"log" "<repo>\\local\\dump\\ACU_dump_raw.i64"
"""

import json
import os
import time

import ida_auto
import ida_bytes
import ida_funcs

BATCH = os.environ.get("ACU_DEFINE_BATCH") or r"C:\Users\Administrator\AU-RW\local\symbols\define-batch.jsonl"
SUMMARY = os.environ.get("ACU_DEFINE_SUMMARY") or os.path.join(os.path.dirname(BATCH), "define-summary.json")


def main():
    t0 = time.time()
    ida_auto.auto_wait()
    qty_before = ida_funcs.get_func_qty()

    rows = [json.loads(line) for line in open(BATCH, encoding="utf-8")]
    ok = skipped = failed = 0
    failures = []
    for i, row in enumerate(rows):
        start = int(row["addr"], 16)
        end = int(row["end"], 16)
        if end <= start:
            failed += 1
            failures.append((row["addr"], "end <= start"))
            continue
        existing = ida_funcs.get_func(start)
        if existing is not None and existing.start_ea == start:
            skipped += 1
            continue
        if existing is not None and existing.start_ea < start:
            # Inside a function that starts earlier: not a start, do not split it.
            skipped += 1
            failures.append((row["addr"], "inside function %08x" % existing.start_ea))
            continue
        if ida_funcs.add_func(start, end):
            ok += 1
        else:
            failed += 1
            if len(failures) < 50:
                failures.append((row["addr"], "add_func returned false"))
        if i and i % 500 == 0:
            print("defined %d/%d (ok=%d skip=%d fail=%d)" % (i, len(rows), ok, skipped, failed))

    qty_after = ida_funcs.get_func_qty()
    summary = {
        "batch": BATCH,
        "rows": len(rows),
        "defined": ok,
        "skipped": skipped,
        "failed": failed,
        "func_qty_before": qty_before,
        "func_qty_after": qty_after,
        "delta": qty_after - qty_before,
        "seconds": round(time.time() - t0, 1),
        "failures_sample": failures[:50],
    }
    with open(SUMMARY, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
    print("DEFINE_DONE " + json.dumps({k: summary[k] for k in
                                       ("rows", "defined", "skipped", "failed",
                                        "func_qty_before", "func_qty_after", "delta")}))


main()
