# ACU-RE-0048 — Structural slot labels: 60,204 functions named by table position, and the mechanical ceiling

Date 2026-10-26 / investigator: orchestrator agent / related task: P1 naming at scale
State: **observed** for the labels; the ceiling arithmetic is explicit and the remaining
155,081 unnamed functions are stated as such

## Provenance

**Binary.** `ACU.exe` 30,907,608 B, SHA-256
`748ABDC6456397FE7D8080F975F2A5ED3123BCE548E7BF1C68B23F47E8B27E40`; runtime image
`local/dump/ACU_dump.raw`. Registry snapshot 2026-10-26, 215,317 function rows.

**Tool.** `tools/symbols/label_slots.py` (registry only; no IDA, so it runs while the IDB is
locked).

**Exact commands.**

```powershell
py -3 tools\symbols\vtable_sweep.py          # 21,465 tables -> local/symbols/vtables.jsonl
py -3 tools\symbols\dispose.py --apply       # buckets + reasons
py -3 tools\symbols\label_slots.py --apply   # this finding: structural names
```

## Result

### Observations

**O1 — 60,204 functions are named `<table>::virtual_0x<slot>`.** Each name is
`acu_fpt_<table-rva>::virtual_0x<slot-offset>`, taken from the *lowest* slot that references the
function. The name asserts exactly two facts — which table, which slot — and no class claim.
Confidence is `hypothesis`; `canonical` still holds IDA's `sub_*`.

**O2 — Named coverage after the pass.**

| class | count | share |
|---|---|---|
| named, semantic (ACU-RE-0041/42/43/46) | **32** | 0.01 % |
| named, structural slot label | **60,204** | 28.0 % |
| **named total** | **60,236** | **28.0 %** |
| unnamed | **155,081** | 72.0 % |

**O3 — The unnamed 155,081 decompose by the evidence they *lack*.**

| bucket | count | why no mechanical name exists |
|---|---|---|
| `unknown` | 104,973 | reached only from other unnamed code; no literal, no table, no distinctive callee |
| `unreferenced_anonymous` | 33,105 | no caller, no data reference, no table slot, no string — nothing to derive from |
| `game` (string-anchored) | 7,794 | they *do* have literals, so they are the best remaining targets — but naming one means deciding what it does, per function |
| `thunk` | 6,279 | already dispositioned as thunks; a `thunk_to_<target>` label adds little |
| `not_a_function` | 2,823 | misdecoded data; naming would be wrong |
| `library:*` / `import_stub` | 139 | library identity needs signatures or a live probe |

**O4 — The mechanical ceiling is ~28 %, and it is now reached.** Every remaining bucket either has
no derivation at all (O3 rows 1–2), is already correctly dispositioned (rows 4–6), or requires a
per-function judgement (row 3). There is no further bulk transformation that produces a defensible
name.

**O5 — What the rest costs.** The 7,794 string-anchored functions are the only tractable large
group: at ~1 decompile each and 150–250 judged per hour, that is **30–50 agent-hours**. The 104,973
unknowns are ~2–4 k tokens each to read and judge: **500+ agent-hours**, which matches the hand-off's
300–500 h estimate for the whole function/symbol pass.

### Inferences and alternatives

- **I1.** A structural label is strictly better than `sub_*` for a rewrite: it tells you the
  function is an interface implementation and which slot it fills, so a renderer or AI system can
  be rebuilt from the interface shape before any class name is known.
- **I2.** The 32 semantic names are worth more than the 60,204 labels for understanding, but the
  labels dominate for *completeness* accounting.
- **I3.** Owner-first naming remains the cheapest route to *semantic* names for the 60,204: find the
  constructor that stamps each table and read its literals/callees. One class name upgrades a whole
  table.

### Unknowns / incomplete coverage

- 104,973 functions with no derivation; 7,794 string-anchored functions not yet judged.
- Whether every one of the 21,465 tables is a C++ vtable (some are dispatch tables).
- The 33,105 unreferenced functions may be dead code, inlined leftovers or reachable only by
  construction-time registration; all three checks pass, but deadness is not claimed.

### Independent comparison / falsification tests

1. Every label was derived from `vtables.jsonl`, which was itself validated by hand on two known
   vtables (`0x30188b0`, `0x35d4e48`).
2. The label layer is fully reversible with one statement:
   `update function set name=NULL where name like 'acu_fpt_%'`.
3. The count of labelled rows equals the count of `fptr_table_member` rows (60,204 = 60,204), so no
   function received two labels and none was missed.

### Reproduction steps

`vtable_sweep.py` → `dispose.py --apply` → `label_slots.py --apply`. All three are idempotent and
touch no IDB state; applying the labels to IDA is a separate, batched `rename` step (§7.6).

### Implementation implications and finding-linked constants

- 60,204 labels of the form `acu_fpt_<table>::virtual_0x<off>`; the table RVA is the join key back
  to `local/symbols/vtables.jsonl`.
- Do not treat these as class names. They are slot coordinates.
- The naming programme's remaining work is 155,081 functions: 7,794 tractable (30–50 h), 104,973
  read-bound (500+ h), 33,105 unreferenced, 6,279 thunks, 2,823 non-functions.
