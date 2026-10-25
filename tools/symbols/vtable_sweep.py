"""Enumerate vtables in the runtime image and count how many functions they name.

A vtable is a run of >=2 consecutive qwords that point into .text. The run starts
where the *preceding* qword is not a code pointer (or is the start of the
section). This is the same rule used by hand for 0x30188b0 and 0x35d4e48.

Output is a summary plus a JSONL of (vtable_rva, slot_offset, target_rva).

Usage
-----
    py -3 tools/symbols/vtable_sweep.py
"""

import json
import struct
from collections import Counter

IMAGE = r"local\dump\ACU_dump.raw"
FUNCS = r"local\symbols\functions.jsonl"
OUT = r"local\symbols\vtables.jsonl"

BASE = 0x140000000
TEXT_LO, TEXT_HI = 0x1000, 0x2E6A02F
RDATA_LO, RDATA_HI = 0x2E6A000, 0x527F000     # .rdata + .data (vtables live in both)
MIN_RUN = 2


def main():
    d = open(IMAGE, "rb").read()
    starts = set()
    with open(FUNCS, encoding="utf-8") as fh:
        for line in fh:
            starts.add(int(json.loads(line)["rva"], 16))

    def is_code(v):
        return BASE + TEXT_LO <= v < BASE + TEXT_HI

    rows = []
    n_vt = 0
    for base in range(RDATA_LO, RDATA_HI - 8, 8):
        v = struct.unpack_from("<Q", d, base)[0]
        if not is_code(v):
            continue
        prev = struct.unpack_from("<Q", d, base - 8)[0] if base - 8 >= 0 else 0
        if is_code(prev):
            continue                      # interior of a run already handled
        # walk the run
        slots = []
        p = base
        while p + 8 <= RDATA_HI:
            t = struct.unpack_from("<Q", d, p)[0]
            if not is_code(t):
                break
            slots.append((p - base, t - BASE))
            p += 8
        if len(slots) < MIN_RUN:
            continue
        n_vt += 1
        for off, tgt in slots:
            rows.append({"vtable": "%08x" % base, "slot": off, "target": "%08x" % tgt})

    with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")

    targets = Counter(r["target"] for r in rows)
    named_targets = {int(t, 16) for t in targets}
    in_idb = named_targets & starts
    print(json.dumps({
        "vtables": n_vt,
        "slot_entries": len(rows),
        "distinct_targets": len(named_targets),
        "targets_that_are_function_starts": len(in_idb),
        "targets_not_function_starts": len(named_targets) - len(in_idb),
        "most_shared": [["%08x" % int(t, 16), c] for t, c in targets.most_common(5)],
        "out": OUT,
    }, indent=2))


if __name__ == "__main__":
    main()
