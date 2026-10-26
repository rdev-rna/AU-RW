# Session journal — census, symbol recovery and the naming programme (2026-10-25/26)

Branch `acu-137-whole-map` (issue #138). Purpose of this note: what was done, what was decided, what
was got wrong, and where the work resumes. The forward plan is
[HANDOFF-NAMING.md](../HANDOFF-NAMING.md); the numbers live in [COVERAGE.md](../COVERAGE.md) §0.

## Goal of the session

Execute `docs/HANDOFF-FULL-RE.md` §12 steps 1–4 (census), then continue into P1 (symbol recovery)
and report. The session ran well past step 4 into the naming programme.

## What was produced

**Twelve findings, ACU-RE-0040 … 0051**, all with binary SHA-256, image base, RVAs and exact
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
| 0051 | naming batch 5: exit-state dispatch family complete, ride-action dispatcher, AI socket CRC32 hash tables, net message-slot binders |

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

---

## Naming batch 5 (2026-10-26)

**Targets.** 17 functions across W1, W10, W11, W12, W13, W14, all picked by string-literal
anchoring: the two net message-slot binders, three exit-state dispatchers (lockpick, haystack,
ride-action), the two AI socket hash-table initialisers, and nine
formatters/classifiers/serialisers/predicates.

**Results.** Registry confidence `GROUP BY` after ingest: 13 `observed`, 3 `corroborated`,
1 `hypothesis`.

| RVA | name | confidence | W | size | callers |
|---|---|---|---|---|---|
| `0x4a4580` | `acu_net_bind_fight_message_slots` | corroborated | W14 | 20502 | 0 |
| `0x6f9320` | `acu_combat_evaluate_attack_property_nodes` | hypothesis | W12 | 16318 | 2 |
| `0x7029a0` | `acu_combat_action_type_to_name` | observed | W12 | 484 | 1 |
| `0x8d8510` | `acu_input_button_binding_token_lookup` | observed | W11 | 544 | 2 |
| `0xa51bc0` | `acu_net_bind_guard_state_message_slots` | corroborated | W14 | 10331 | 0 |
| `0xf122a0` | `acu_inventory_classify_item_kind` | observed | W13 | 1843 | 1 |
| `0xf3ae40` | `acu_mission_validate_oom_flags` | observed | W12 | 586 | 1 |
| `0x1372db0` | `acu_ride_action_exit_state_dispatch` | corroborated | W10 | 548 | 52 |
| `0x168cf20` | `acu_lockpick_exit_state_dispatch` | observed | W10 | 912 | 42 |
| `0x17246c0` | `acu_haystack_exit_state_dispatch` | observed | W10 | 862 | 24 |
| `0x25108a0` | `acu_serialize_describe_actor_state` | observed | W1 | 599 | 1 |
| `0x2510c40` | `acu_inventory_write_loadout_fields` | observed | W1 | 908 | 1 |
| `0x2526ee0` | `acu_net_format_session_states` | observed | W14 | 915 | 0 |
| `0x2771f80` | `acu_debug_format_watch_value` | observed | W1 | 2815 | 11 |
| `0x2887740` | `acu_net_errno_format_message` | observed | W14 | 759 | 2 |
| `0x2da6e20` | `acu_anim_build_ai_pos_hash_table` | observed | W10 | 459 | 0 |
| `0x2da6ff0` | `acu_anim_build_ai_rot_hash_table` | observed | W10 | 459 | 0 |

**What was rejected, and why.** One name only carries `hypothesis`,
`acu_combat_evaluate_attack_property_nodes` (`0x6f9320`), because its topology is observed but its
semantics are not: 27 combat-property literals and a callee `0x6f5450` with the same 12-argument
double-valued shape. No row was disposed as `not_a_function`; the two 10-20 KB, 0-caller,
78/34-string net binders are **code**, so size plus caller count is not sufficient evidence for a
blob.

**Two verification corrections.**

1. **25 slots, not 23.** The AI socket arrays are 25 dwords each
   (`0x51B3280..0x51B32E0`, `0x51B32F0..0x51B3350`) for `AI_Pos_00..24` / `AI_Rot_00..24`; the
   first pass undercounted the stores. Three dwords at `0x51B32E4..0x51B32EF` between the arrays
   are written by neither function — unaccounted, not padding.
2. **`pop_ledge` is shared.** `0x163a9b0` (named `acu_anim_exit_state_pop_ledge` in batch 4) is the
   pop target of the **lockpick** dispatcher for all 31 cases; it has 11 callers and is 95 B
   (ACU-RE-0050 measured the same 95-byte body for the four pop entry points). It is not a
   ledge-private body; ACU-RE-0050's four suffixes are context associations, not ownership. Whether
   all six dispatchers share it is unresolved (see open items). Note that the 42-caller figure
   belongs to the lockpick *dispatcher* `0x168cf20`, not to the pop.

**Machinery lessons.**

- `apply_names.py` writes `local/symbols/rename-batch.txt` at one fixed default path, so each batch
  clobbers the previous list. Pass an explicit per-batch `--batch` path.
- Three rows are registry-only names (`ida_name` still `sub_*`: `0x4a4580`, `0xa51bc0`,
  `0x6f9320`); the post-ingest re-apply is what keeps the registry authoritative.
- Parallel readers opened extra IDA sessions. One shared session per batch is the convention.
- `label_thunks` still reports 14 unnamed thunk rows with 0 resolvable targets (pre-existing).

**Open items.**

- Is `0x163a9b0` shared by all six exit-state dispatchers, or only by lockpick + ledge?
- The haystack dispatcher's pop callee identity (29 cases, 24 callers) — not asserted.
- Invocation path of the AI socket initialisers (0 callers; IDA warns "write access to const
  memory" for both target ranges).
- `dispose.py`'s `unreferenced_anonymous` (33,102 rows) may contain false positives: the net
  binders' only refs are `lea` inside unanalysed generated stubs (`48 8D 1D` at `0x4ef584`, stride
  `0x12F`; `4C 8D 3D` at `0xadf734`). The criterion should be "no caller AND no `lea`-style data
  xref", not "no caller".
- Semantics of the combat property nodes.

**State after batch 5.**

```
functions 215,358   named 66,556 (30.9 %)   unnamed 148,802
  semantic 82 + structural 60,208 + thunk 6,266
  unknown 105,012   unreferenced 33,102   game 7,792
  not_a_function 2,823   thunk 6,280   library 138   import_stub 3
IDB sha256 3daa7cf8135c4a3da6dae126f1497648c2ee40684d16effe1b94764eebcb7506
functions.jsonl sha256 8c1e2a5eff8bbfb335ae4179ecc2be7904c345d5aef94cc174a1c01b7e3ea0c7
```

`coverage --check` PASS; `unknown` unchanged because all 17 sat in the `game` bucket.
