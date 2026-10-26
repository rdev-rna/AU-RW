# Session journal — census, symbol recovery and the naming programme (2026-10-25/26)

Branch `acu-137-whole-map` (issue #138). Purpose of this note: what was done, what was decided, what
was got wrong, and where the work resumes. The forward plan is
[HANDOFF-NAMING.md](../HANDOFF-NAMING.md); the numbers live in [COVERAGE.md](../COVERAGE.md) §0.

## Goal of the session

Execute `docs/HANDOFF-FULL-RE.md` §12 steps 1–4 (census), then continue into P1 (symbol recovery)
and report. The session ran well past step 4 into the naming programme.

## What was produced

**Eleven findings, ACU-RE-0040 … 0050**, all with binary SHA-256, image base, RVAs and exact
commands:

| id | subject |
|---|---|
| 0040 | whole-binary census (functions, strings, type ids, imports, `.pdata` reconciliation) |
| 0041 | PE export surface — 12 named symbols, `scimitar_engine_win64_f.exe`, importer list |
| 0042 | renderer facade implementation, engine frame loop, vtable/RTTI traps |
| 0043 | string-anchored naming batch 1 (shader registry, anim switch, net encoder, libcurl) |
| 0044 | enumerable tables: 901 DXBC shaders, three dense animation state enums |
| 0045 | shader interface: 145 cbuffers, 519 resources — the material schema |
| 0046 | naming batch 2: frame-graph root, trigger validation, net decoder, settings, UI, audio |
| 0047 | disposition pass: 21,465 function-pointer tables, 47.1 % of the unknown bucket |
| 0048 | 60,204 structural slot labels and the mechanical ceiling |
| 0049 | naming batch 3: four movement-context dispatchers, view task graph, OpenSSL/libcurl/SQLite |
| 0050 | naming batch 4: the twelve frame-graph declarators complete, exit-state pop routine |

**Tooling** (all in `tools/symbols/`, committed): `census.py` (IDAPython export),
`pdata_inventory.py`, `type_ids.py`, `pe_surface.py`, `names_exports.py`, `apply_names.py`,
`db.py`, `ingest.py`, `classify.py`, `coverage.py`, `vtable_sweep.py`, `dispose.py`,
`label_slots.py`, `label_thunks.py`, `define_from_pdata.py`, `extract_function_table.py`,
`extract_literals.py`, `dxbc_inventory.py`, `dxbc_reflection.py`, `shader_inventory.py`, plus
`tools/test_symbols.py` (10 tests; suite total 209, green).

**Data artefacts**: `local/symbols/*.jsonl` (functions, calls, strings, globals, imports, pdata,
vtables), the registry `local/symbols/acu_symbols.sqlite`, and seven committed CSVs in
`docs/references/` (shader blobs, technique names, three animation state enums, DXBC chunk lists,
full shader table, shader bindings, cbuffers).

## Decisions taken

1. **Census is a snapshot, not a property.** IDA adds functions between saves (215,244 → 215,358
   over the session). `COVERAGE.md` §0 keys every number to a DB SHA-256; re-exports from one DB
   are byte-identical, so a difference always means the DB moved.
2. **`.pdata` is the authority for function starts**, not the IDB. 1,982 starts are missing from
   the IDB and 7,750 data-referenced targets are not function starts either.
3. **Structural labels are not names.** Slot labels (`acu_fpt_…`) and thunk labels
   (`acu_thunk_to_…`) are recorded with `hypothesis`/`observed` confidence and an exact locator,
   and are reversible with one SQL statement. Semantic names require reading.
4. **Registry first, IDA second** (§7.6): every name goes into SQLite with evidence, is applied
   through `apply_names.py` after a dry run, then emitted as a rename batch.
5. **No fabricated names.** Three naming layers are deliberately separated: semantic (65),
   structural (60,208), thunk (6,266).

## Mistakes made and corrected in-session

- Claimed `vf-8` was an RTTI/COL pointer for `0x30188b0`; it is a `.text` code pointer. Corrected
  in ACU-RE-0041 and in the registry evidence (ACU-RE-0042 O5).
- Read an "80-slot vtable"; vtables are packed back-to-back with no terminator. Retracted, recorded
  as a trap (ACU-RE-0042 O4).
- DXBC chunk-offset table read at `+28` instead of `+32`; caught by hand before any count shipped.
- `classify.py --force` silently overwrote the downstream disposition buckets (60,207 rows). Fixed:
  the classifier now refuses to touch `fptr_table_member` / `unreferenced_anonymous`, and prints the
  authoritative DB histogram after `--apply`.
- Patch scripts wrote LF into CRLF files, producing 1,800-line diffs; the correct pattern is
  `git -c core.autocrlf=false add` after restoring CRLF.
- `py -3` with PowerShell redirection produces UTF-16 files; read them with the right encoding.

## State at hand-off

```
functions 215,358   named 66,539 (30.9 %)   unnamed 148,819
  semantic 65 · structural 60,208 · thunk 6,266
  unknown 105,012 · unreferenced 33,102 · game 7,792
  not_a_function 2,823 · library 138 · import_stub 3
strings 90,641 (21,197 xref'd) · type ids 484 · globals 91,977
.pdata 263,663 (1,982 starts still missing from the IDB)
```

`coverage --check` PASS; `--report` INCOMPLETE (unknown ≠ 0); 209 tests green.

## Blocked, with the exact reason

The 2,563-row `.pdata` define batch cannot be applied while the MCP server process holds the IDB
open (loose `.id0/.id1` stay locked, so headless `idat` cannot open the file). `define_from_pdata.py`
is the one-command path once the database is free and no session holds it.

## Where it resumes

`docs/HANDOFF-NAMING.md` — the per-function naming programme, its loop, its budgets, its quality
bar, and the definition of done.
