# ACU-RE-0047 — Disposition pass: 21,465 function-pointer tables and the limits of mechanical naming

Date 2026-10-25 / investigator: orchestrator agent / related task: P0/P1 census accounting (§0)
State: **observed** for the sweep and the dispositions; the remaining 104,973 are explicitly *not*
named and the finding says why

## Provenance

**Binary.** `ACU.exe` 30,907,608 B, SHA-256
`748ABDC6456397FE7D8080F975F2A5ED3123BCE548E7BF1C68B23F47E8B27E40`; runtime image
`local/dump/ACU_dump.raw` (RVA == file offset), image base `0x140000000` for internal pointers.
IDB snapshot `70cc5f46…` (215,317 functions).

**Tools.** `tools/symbols/vtable_sweep.py` (image scan, no IDA) and `tools/symbols/dispose.py`
(registry, no IDA). Both run while the IDB is locked, because neither needs it.

**Exact commands.**

```powershell
py -3 tools\symbols\vtable_sweep.py
py -3 tools\symbols\dispose.py --apply
py -3 tools\symbols\coverage.py --report
```

## Result

### Observations

**O1 — 21,465 function-pointer tables exist in `.rdata`/`.data`.** A table is a maximal run of ≥2
consecutive 8-byte pointers that land in `.text` and whose preceding qword is not such a pointer.
They contain **248,502 slot entries** pointing at **70,896 distinct targets**; **63,146** of those
targets are IDB function starts and **7,750 are not** (code the IDB has not defined — consistent
with the 1,982 `.pdata` starts still missing, and suggesting the true gap is larger).

**O2 — One no-op function fills 62,309 slots.** The most-referenced target is `0x1e6d4e0`
(62,309 slots), then `0x204d950` (14,316), `0x00b25e90` (11,932), `0x008085e0` (6,273),
`0x00d27850` (6,089). These are the default/empty implementations C++ templates use for unused
virtuals; they make the table count look larger than the class count.

**O3 — 47.1 % of the `unknown` bucket has a computed disposition.**

| bucket | before | after |
|---|---|---|
| `unknown` | 198,282 | **104,973** |
| `fptr_table_member` | — | **60,204** |
| `unreferenced_anonymous` | — | **33,105** |

`fptr_table_member` means: the function's start is a slot target of a table found in the image, and
the reason records the lowest table RVA and slot offset (`rule.fptr_table_slot`).
`unreferenced_anonymous` means all three of §8.4's checks pass — **no code caller, no data
reference, not a slot target of any of the 21,465 tables, and no string literal** — so
"unreferenced" may be stated; deadness is still not claimed.

**O4 — No function was named by this pass, deliberately.** §7.7 permits `virtual_0x<slot>` only
under an *owner* name, and no owner is proven for 60,204 tables. Naming them
`acu_table_35d4e48_slot_18` would be an invented symbol, so the table membership is recorded as a
bucket + reason and `name` stays NULL.

**O5 — The remaining 104,973 cannot be resolved mechanically.** They have callers or data
references, no string literals, and no table membership: they are reached from other unnamed code.
The only way to name one is to read it and judge what it does. The hand-off's own estimate for that
work is 300–500 agent-hours at 150–250 judged functions/hour; at ~2–4k tokens per function read, the
whole pass is roughly 500–800 M tokens of pseudocode.

**O6 — `unknown = 0` is reachable only two ways**, and only one of them is honest:

1. read and name/dispose each of the 104,973 (the programme's plan), or
2. assign names without reading — fabricated symbols, forbidden by §8.4 and `AGENTS.md`.

This finding records that boundary rather than crossing it.

### Inferences and alternatives

- **I1.** The 7,750 slot targets that are not function starts are a second, independent estimate of
  missing functions: they are code the binary points at through data, which the IDB never defined.
  That is stronger evidence than `.pdata` alone and should be folded into the define batch.
- **I2.** Because 62k functions are table-reachable and only ~32k are unreferenced, the binary is
  dominated by callback/virtual code rather than free functions. A rewrite will meet them as
  interface implementations, so naming them by *owner* is the productive route: find the class
  constructor that stores table `X` into `[this]`, and the whole table acquires an owner at once.

### Unknowns / incomplete coverage

- Which of the 21,465 tables are true C++ vtables (with a deleting destructor in slot 0) versus
  plain dispatch tables. The sweep does not distinguish them.
- The owners of those tables (I2) — this is the highest-leverage next step and is a per-table job,
  not a per-function one.
- The 104,973 unnamed-but-referenced functions.

### Independent comparison / falsification tests

1. The sweep was validated by hand on two known vtables (`0x30188b0`, `0x35d4e48`): both are found,
   with the same slot boundaries used in ACU-RE-0041/0042.
2. The unreferenced rule was tightened after the first run (adding the data-reference check dropped
   46,433 → 38,263, then restricting to the `unknown` bucket gave 33,105) — the number moved with
   the rule, as it should.
3. The 7,750 non-start targets were cross-checked against the `.pdata` missing-start set; the two
   are consistent and the data-referenced set is larger.

### Reproduction steps

`vtable_sweep.py` reads the dump, writes `local/symbols/vtables.jsonl`; `dispose.py --apply` joins it
with the registry and the census export and rewrites `bucket`/`bucket_reason`/`evidence` for the
affected rows. Both are idempotent and touch no IDB state.

### Implementation implications and finding-linked constants

- 21,465 tables, 248,502 slots, 63,146 function-start targets: `local/symbols/vtables.jsonl`.
- Default no-op implementation `0x1e6d4e0` is shared by 62,309 slots — treat it as the canonical
  empty virtual.
- Define batch should grow by the 7,750 data-referenced non-start targets (see I1).
- Rule to keep: a bucket + reason is not a name. `name` stays NULL until a human-checkable
  behaviour is read.
