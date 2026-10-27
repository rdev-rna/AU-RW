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

## Naming batch 6 (2026-10-26)

**Targets.** 14 functions across W3, W6, W8, W12, W13, W14, chosen by string-literal anchoring:
the Club UI pair, three online-service initialisers, the matchmaking V1 dispatcher, the net
protocol message dispatcher, the cheat-menu builder, the content-name classifier, the reward flag
table, the stats metric registration, and the three geometry/physics oracles (Havok member
reflection, vertex streams, post-build validation).

**Results.** Registry `GROUP BY confidence` after ingest: **7 `corroborated`, 7 `observed`,
0 `hypothesis`**.

| RVA | name | conf | W | size | callers |
|---|---|---|---|---|---|
| `0x8bced0` | `acu_ui_club_menu_ctor` | corroborated | W13 | 4121 | 0 |
| `0x8bbde0` | `acu_ui_build_club_notification_table` | observed | W13 | 4325 | 0 |
| `0x2532680` | `acu_online_register_actions_and_rewards` | observed | W14 | 5928 | 1 |
| `0x24c4c90` | `acu_online_build_environment_table` | observed | W14 | 5402 | 1 |
| `0x252caf0` | `acu_ulc_catalog_init` | observed | W14 | 6551 | 1 |
| `0x2342470` | `acu_matchmaking_dispatch_method_v1` | corroborated | W14 | 2443 | 0 |
| `0x311a90` | `acu_net_dispatch_protocol_message` | observed | W14 | 6274 | 0 |
| `0xf56da0` | `acu_content_classify_name_tokens` | corroborated | W3 | 1881 | 2 |
| `0x107a770` | `acu_rewards_init_name_flag_table` | corroborated | W13 | 4479 | 2 |
| `0x250e510` | `acu_stats_register_mission_metrics` | observed | W12 | 1392 | 1 |
| `0x2a76fa0` | `acu_havok_register_hknpworldcinfo_members` | corroborated | W8 | 2770 | 1 |
| `0x2a68b00` | `acu_mesh_build_vertex_streams` | corroborated | W6 | 3783 | 0 |
| `0x2af5020` | `acu_geometry_report_build_stats` | corroborated | W6 | 4298 | 1 |
| `0xea52a0` | `acu_cheat_build_menu_entries` | observed | W13 | 10843 | 1 |

**Corrections (both settled by querying the DB, not by argument).**

1. **Confidence split: 7/7, not 6/8.** Review notes carried two different splits. `SELECT confidence,
   COUNT(*) ... WHERE rva IN (...)` returns `corroborated 7, observed 7, hypothesis 0`. The
   `corroborated` seven are `0x8bced0`, `0x2af5020`, `0x2a76fa0`, `0x2a68b00`, `0x2342470`,
   `0x107a770`, `0xf56da0`.
2. **Semantic names: 96, and the "82" is an arithmetic trap.** `named` 66,570 − `acu_fpt_*` 60,208
   − `acu_thunk*` labels 6,266 = 96. Subtracting the **bucket** `thunk` (6,280 rows, because 14
   thunk rows are still unnamed — the `label_thunks` gap) gives 82, which is batch 5's number. The
   identity `96 + 60,208 + 6,266 = 66,570` closes exactly.
3. **Drift 215,358 → 215,377 (+19).** Auto-analysis on save, no deliberate edit: +18 `unknown`,
   +1 `game`, +1 `fptr_table_member`. The batch-5 state block's eight bucket numbers sum to
   215,357 against its own 215,358 total, so one of them was already off by one — recorded rather
   than smoothed over.

**Rejected / undecided.**

- The Club pair is **not** asserted to be one class. `0x8bced0` is a constructor (vtable
  `0x2EE6390`, base `0x8C2070`, members `0x2E88FF0`); `0x8bbde0` builds the notification table
  through the same three helpers. The ownership is an explicit inference, because the engine
  classes carry no RTTI. Action item: check `0x8bbde0` against vtable `0x2EE6390` slots.
- The 29 `MatchmakingProtocol::*_V1` literals do **not** name `0x2342470`'s owner: each block only
  builds a key, tests it, and on success calls one shared routine then exits. A
  `..._V1_handler` style name would be wrong.
- No cheat-menu reachability claim: the enabling gate was not found.
- `dispose.py --apply` was a no-op (`share_disposed 0.0`) because dispositions persist and
  `--force` was not passed. Expected behaviour, not a regression.

**Machinery lessons.**

- `apply_names.py` still writes `rename-batch.txt` at one fixed default path (batch 5 M1, unfixed).
- One shared IDB session per batch was used; no lost rename, no save conflict.
- `label_thunks` still 14 unnamed with 0 resolvable targets — that is what makes the
  6,280-vs-6,266 distinction above possible.
- The registry `evidence` column mixes census generations (115,581 rows stamped `29377E0A…`,
  19 stamped `40C2C2AC…`); "grep the current export sha" is not a way to count rows.

**Open items.**

- Vtable check for `0x8bbde0` vs `0x2EE6390` (converts the inference into a `Class::virtual_0x`).
- Name the next target — sole recorded caller of the three online-service initialisers,
  reader-identified as `sub_24C36F0`.
- Enumerate Havok member reflection from the 28 writes into `0x526BB80` (40 B stride; end address
  unreconciled, U1); re-derive
  the true end address, which does not reconcile with the recorded `0x526BFC0`.
- Find the cheat-menu gate before assuming the menu is usable in a test harness.
- Audit `unreferenced_anonymous` (33,102) with three negative checks: no call xref, no `lea`-style
  data xref, no stored absolute pointer of either width. A bare 32-bit immediate equal to the RVA is
  not a reference. Observed patterns: `lea` in unanalysed
  region (`0x311a90` at `0x390c9d`), tail thunks (`0x8a4dc0`, `0x8adbc0`), tail jump from real
  code (`0x264aa15`), and two rows with no reference anywhere in this IDB — no call xref, no `lea`,
  no stored pointer — (`0x2342470`, `0x2a68b00`).

**State after batch 6.**

```
functions 215,377   named 66,570 (30.9 %)   unnamed 148,807
  semantic 96 + structural 60,208 + thunk 6,266
  unknown 105,030   unreferenced 33,102   game 7,793
  not_a_function 2,823   thunk 6,280   library 138   import_stub 3
IDB sha256 c52df8d82c0fc01af2e02e0a4efa4c3fa4ba5badc176cbd99902ccb3facb7465
functions.jsonl sha256 40c2c2ac47d2a0288e31ccd3147297956f2f4684b14190c5455c164b9645e8a3
```

`coverage --check` PASS (215377 / 105030 / bucket NULL 0 / confidence NULL 0); `unknown` moved only
by drift.

## Naming batch 7 (2026-10-26)

**Targets.** The exit-state dispatch family's remaining contexts; the engine module bootstrap that
ACU-RE-0052 O6 identified as the sole recorded caller of three online initialisers; the Club UI
vtable check (ACU-RE-0052 A1); the Havok descriptor end address (ACU-RE-0052 U1); and a caller
census of the four exit-pop helpers named in ACU-RE-0050 (which turned into the batch's main result).

**Results.** 18 registry rows: **14 first-time names + 4 renames**. Registry
`GROUP BY confidence` over the 14: **7 `observed`, 4 `corroborated`, 3 `hypothesis`**. (Use
`function.confidence`; the `symbol.confidence` column is stamped `observed` for all 18 rows and
disagrees - cleanup item.)

| RVA | name | conf | W | size | callers |
|---|---|---|---|---|---|
| `0x2bf970` | `acu_net_build_session_message_data` | observed | W14 | 6281 | 0 |
| `0x85a4a0` | `acu_ui_build_club_competition_page` | observed | W13 | 3305 | 0 |
| `0xf1ce00` | `acu_map_parse_world_map_descriptor` | observed | W3 | 3677 | 0 |
| `0x12baed0` | `acu_animation_task_exit_handler` | observed | W10 | 2220 | 20 |
| `0x168da20` | `acu_ride_melee_exit_state_dispatch` | hypothesis | W10 | 587 | 15 |
| `0x168e0b0` | `acu_wall_slope_exit_state_dispatch` | corroborated | W10 | 712 | 17 |
| `0x1723de0` | `acu_locomotion_exit_state_dispatch` | corroborated | W10 | 575 | 24 |
| `0x18c8cf0` | `acu_airborne_exit_state_dispatch` | corroborated | W10 | 539 | 26 |
| `0x1e78f70` | `acu_gameflow_exit_state_dispatch` | corroborated | W12 | 378 | 33 |
| `0x21a4a90` | `acu_graphic_register_world_update_tasks` | observed | W3 | 1488 | 1 |
| `0x233b1d0` | `acu_net_dispatch_clans_protocol_request` | observed | W14 | 2100 | 0 |
| `0x24c36f0` | `acu_engine_register_modules` | observed | W14 | 1799 | 1 |
| `0x2845890` | `acu_http_request_send` | hypothesis | W14 | 1769 | 3 |
| `0x286e580` | `acu_http_uri_components_build` | hypothesis | W14 | 3489 | 35 |

**The correction (this is the result that matters).** ACU-RE-0050 named four 95-byte helpers
`acu_anim_exit_state_pop_{ledge,parkour,swim,ride}` by guessing which context called them. A caller
census plus a byte diff falsifies that:

| RVA | old (ACU-RE-0050) | new | callers |
|---|---|---|---|
| `0x163a9b0` | `acu_anim_exit_state_pop_ledge` | `acu_anim_exit_stack_pop_f050` | 11 (6 named contexts + 5 unnamed) |
| `0x163aa10` | `acu_anim_exit_state_pop_parkour` | `acu_anim_exit_stack_pop_f060` | 1 (parkour only - unproven, not falsified) |
| `0x163aa70` | `acu_anim_exit_state_pop_swim` | `acu_anim_exit_stack_pop_f058` | 2 (swim + airborne) |
| `0x1732490` | `acu_anim_exit_state_pop_ride` | `acu_anim_exit_stack_pop_f070` | 2 (ride + character-name map) |

Old names kept as aliases. Evidence: the bodies are byte-identical except five `disp8` bytes at
`+03, +0f, +1e, +40, +5c`; the pairs `+0x50/+0x5A`, `+0x58/+0x62`, `+0x60/+0x6A`, `+0x70/+0x7A` are
**fields of the object in `rcx`**, not stack slots (ACU-RE-0050 said "stack slots"); and a signature
search finds **six** instances, not four - `0x131b2d0` (`+0x38/+0x42`, called by ride-action and
gameflow, **not an IDB function**) and `0x16e2e60` (`+0x68/+0x72`). The six pairs tile one region
`+0x38..+0x7A` on an 8-byte stride: one object, six exit-state stacks.

This **resolves ACU-RE-0051 U1** (yes, the pop path is shared) and corrects its "one pop helper
passed an index" reading: the body reads only `rcx`, returns `u16` (`0xFFFF` after a pop, `0` when
empty), so the helpers are selected at compile time by which body is called. What the `N` in the
dispatchers' case bodies belongs to is an inference (a preceding status/notify call) pending a read
of `0x168cf20` at `0x168cf60`.

**Other results.** Exit-state dispatch family complete enough to state (12 dispatchers, one generated
template; 312 pop sites measured). `acu_engine_register_modules` `0x24c36f0`: 35 callees / 106 sites,
22 create + 22 resolve + 30 step-walker calls, **0 strings**, **1 caller = an 84-byte function
`0x24c4740` that is itself `acu_fpt_03604f60::virtual_0x68`** - per-context and re-entrant, not a
global initialiser. Club UI vtable: **no slot of `0x2ee6390` is `0x8bbde0`** (54 slots read) -
hypothesis falsified; the run is three 18-slot blocks each ending in a null. Havok: first gap 0x30,
then uniform 0x28, last store `0x526bfc0` - U1 closed, ACU-RE-0052's `+27*40` arithmetic corrected.

**Rejected / undecided.**

- A zero qword in a vtable is **not** a terminator - it is an interface-entry gap. Bounding a table
  by the first null would truncate `0x2ee6390` at 17 slots. Both readings are needed.
- The `0x8bbde0` ownership question is falsified **against that one table only**; it may belong to
  another of the 21,465 pointer tables.
- "writes a byte into code at `0x116bf1da`" **does not verify**: the address is beyond the image
  size `0x7825000`, no RIP-relative reference in the function resolves there, and the value occurs
  zero times in the image. Recorded as an open unknown, not as a property of the function.
- The tag `0x45226008` is **not** a 32-bit immediate in `0x24c36f0` (0 occurrences in 1,799 bytes);
  the "22 creates pass the tag" reading is a decompile reading, not a byte fact.
- 22 create + 7 helper-only = 29 steps, but the byte census finds **32** distinct single-call
  callees. Unreconciled; needs the 30 `0xd50f50` step ids.
- `0x168da20` stays `hypothesis` (mixed horse + melee literals); the HTTP pair stays `hypothesis`
  (truncated decompiles).

**Machinery lessons.**

- `apply_names.py` rewrites `rename-batch.txt` even on `--dry-run` (batch 5 M1, still unfixed).
- Inline `py -3 -c "..."` with nested quotes is mangled by PowerShell - always write a temp script.
- `Get-Content` without `-Encoding UTF8` corrupts this repo's non-ASCII characters silently.
- `string.host_rva` under-attributes: `0x233b1d0` has `n_strings = 23` but only 3 strings are
  attributed to it. Never equate `n_strings` with `string` rows.
- `n_callers` is distinct calling functions, not call sites (`0x163a9b0`: 11 vs 195).
- Byte-level checks need no IDA: `ACU_dump.raw` has `RVA == file offset`, so `E8/E9` scans and
  signature searches are a few lines of Python. Every census in this batch was re-derived that way.

**Open items.**

- Define and name `0x131b2d0` / `0x16e2e60` (`..._stack_pop_f038` / `_f068`).
- Zero-caller audit needs a fourth check: separate a 4-byte code immediate from a 4-byte entry in a
  data table (bare RVAs found at `0x54f3f64`, `0x380c848`, `0x538f46c`, `0x713b694`). Do not edit
  `dispose.py` until the audit is re-cut in one pass.
- Who owns `0x3604f60` (the vtable slot that invokes the module bootstrap).
- The 30 `0xd50f50` step ids, to bind the 22 module sizes to names.
- Policy: 18 name-carrying rows are still `bucket='unknown'` (5 from this batch). Should a read +
  named row leave `unknown`?
- Re-read the `0x116bf1da` note.

**State after batch 7.**

```
functions 215,381   named 66,584 (30.9 %)   unnamed 148,797
  semantic 110 + structural 60,208 + thunk 6,266
  unknown 105,034   fptr_table_member 60,208   unreferenced_anonymous 33,102
  game 7,793   thunk 6,280   not_a_function 2,823
  library:other 78   library:havok 60   import_stub 3
IDB census copy sha256 99d3fd197bcef5c898bfc4189be15753b2cd38f0f8b81c793503a424937947e5
functions.jsonl sha256 5dd05f7f7572e05a6341bfd21f19bae048f9812aaff295f397481d8e6ddce817
```

`coverage --check` PASS (215381 / 105034 / bucket NULL 0 / confidence NULL 0); `unknown` moved only
by drift (+4). The batch added 14 names and turned 4 wrong names into right ones; it named no new
module object, so no bucket left `unknown`.

## Naming batch 8 (2026-10-26)

**Targets.** The Windows networking cluster at `0x25b0000-0x25bffff`; the two exit-state dispatcher
contexts left open by batch 7 (`0x168cd00`, `0x1724070`); a scattered run through the `game` bucket
(AI world frame, Club UI create screen, config parser, NPC-state packer, mission OOM state); and one
measurement of how much of the string-anchored backlog is third-party code rather than game code.

**Results.** 16 rows named, every one previously a `sub_*`, every one `bucket='game'`: **12
`observed`, 2 `corroborated`, 2 `hypothesis`** (counted from the column below). No row was a rename
and no name was withdrawn.

| RVA | name | conf | W |
|---|---|---|---|
| `0x25ba890` | `acu_upnp_log_igd_data` | observed | W14 |
| `0x25be650` | `acu_zlib_inflate_stream` | observed | W2 |
| `0x25baa20` | `acu_http_read_response` | observed | W14 |
| `0x25b9b90` | `acu_upnp_get_port_mapping_entry` | observed | W14 |
| `0x25b9730` | `acu_upnp_add_port_mapping` | observed | W14 |
| `0x168cd00` | `acu_anim_exit_state_pop_dispatch` | observed | W10 |
| `0x1724070` | `acu_climb_exit_state_dispatch` | corroborated | W10 |
| `0x2062630` | `acu_ai_update_world_frame` | observed | W12 |
| `0x8bb040` | `acu_ui_construct_club_create_screen` | observed | W13 |
| `0x6e6390` | `acu_net_apply_fight_message_fields` | corroborated | W14 |
| `0x2131200` | `acu_config_parse_file` | observed | W13 |
| `0x2845f80` | `acu_http_dump_response` | observed | W14 |
| `0xaa84a0` | `acu_net_pack_npc_state_messages` | observed | W14 |
| `0xf2acd0` | `acu_entity_get_state_label` | hypothesis | W11 |
| `0xf53060` | `acu_mission_build_oom_state_name` | hypothesis | W12 |
| `0x3969e0` | `acu_net_bind_gcl_military_trap_message_slots` | observed | W14 |

**The lead (this is the result that matters).** `0x25b0000-0x25bffff` reads as a bundled **MiniUPnP**
stack - the literal `miniwget.c`, the SOAP actions `AddPortMapping` /
`GetGenericPortMappingEntry`, and the default description string `"libminiupnpc"` - sitting next to
a **zlib** inflate engine, not game code. No upstream symbol names were imported (no FLIRT, no
signature match), so these are behaviour names at `observed`, not recovered names: the literals
prove what the code does, not what the vendor called it.

Sizing that lead: of the 7,692 unnamed `game` rows, **755** lie in `0x2c00000-0x2c9ffff`
(OpenSSL/libcurl - one contiguous block, lowest `0x2c00260`, highest `0x2c9ddf0`, no gap larger than
`0x10000`) and **22** in `0x25b0000-0x25bffff`. That is **777 = 10.1 %** of the string-anchored
backlog that is third-party code in all likelihood and should be named as (or re-bucketed to) a
library, not read as game logic.

**Other results.**

- `0x16e2e60` (the sixth exit-stack pop instance) **does** have a function row - 95 B, unnamed.
  Prologue `0f b7 41 72 4c 8b c9 85 c0 74 52 44 0f b7 51 72 ...`, with `4c 8b 41 68` at `+0x1b`.
  Against `0x163a9b0` the bodies differ in exactly five bytes at `+03/+0f/+1e/+40/+5c`
  (`0x5a -> 0x72`, `0x50 -> 0x68`), and its five `E8` call sites are all inside `0x1724070`.
  Naming it `acu_anim_exit_stack_pop_f068` is queued for the next batch; `0x131b2d0` still has no
  row at all.
- `0x6e6390`: 14 `4c 8d 05` references image-wide, 7 of them inside `0x684000-0x6847ff` on a `0x120`
  stride - a consistent message-table fan-out, but only ~2 % of the body's statements were read,
  hence `corroborated` and not `observed`.
- The exit-state family now has both dispatcher contexts named, so batch 7's "12 dispatchers, one
  generated template" reading has no unnamed member left that is reachable by string.

**Rejected / undecided.**

- `acu_entity_get_state_label` `0xf2acd0` stays `hypothesis`: only `"GodMode"` and `"None"` appear in
  the 40-line body; the other 18 literals attributed to the row (`string.host_rva` attribution) are
  absent from it. The name describes the likely role, not the proven set.
- `acu_mission_build_oom_state_name` `0xf53060` stays `hypothesis`: 0 xrefs anywhere in the image.
- `acu_net_apply_fight_message_fields` `0x6e6390` stays `corroborated` at ~2 % body coverage; the
  fan-out supports the field-application reading but the field list was not read.
- No re-bucketing decision was taken for the 755 OpenSSL/libcurl rows; measurement only.

**Machinery lessons.**

- **`apply_names.py` writes the proposals file's `subsystem` field into the registry.** A DB-side
  normalisation is therefore undone by the next pipeline run. Twelve batch-8 rows carried path-style
  subsystems (`online/upnp`, `animation/exit-states`, ...) instead of house W-ids; they were
  normalised to W-ids **and the proposals file was rewritten**, so the normalisation survives the
  next `--apply`. Convention adopted: **proposals carry W-ids from the start.**
- W-ids, for reference: W1 serialisation, W2 archive/forge, W3 world/streaming, W4 cell contents,
  W5 LOD/culling, W6 mesh decode, W7 materials/textures/shaders, W8 collision/physics, W9
  fakes/impostors, W10 animation, W11 player/input/camera/movement, W12 AI/navigation/crowd/
  missions/combat, W13 audio/UI/video/save, W14 online/services/DRM.
- Four judgement calls this batch: zlib -> W2 (it is a container decoder used by the forge path, not
  a network service); config parse -> W13 (it lives with save/settings, not serialisation);
  `0x1724070` -> W10 (an exit-state dispatcher that happens to be climbed through, not a movement
  routine); HTTP reader -> W14.
- The census grew by 1 on its own (`215,381 -> 215,382`), consistent with IDA auto-analysis drift on
  open; no name moved with it.

**Open items.**

- Name `0x16e2e60` as `acu_anim_exit_stack_pop_f068` (row exists, 95 B, byte evidence above).
- Define `0x131b2d0` (`..._stack_pop_f038`): still no function row, and the define batch is blocked
  while the MCP session holds the IDB (trap 2).
- Decide whether to re-bucket the 755 contiguous OpenSSL/libcurl rows as `library:other`. That single
  decision removes 10 % of the `game` backlog from the "read the game" queue.
- The `dispose.py` four-check audit from ACU-RE-0053 (code immediate vs data-table entry) is still
  open; do not edit `dispose.py` until it is re-cut in one pass.
- 10 named rows have `subsystem IS NULL`; normalise them with the same W-id pass.

**State after batch 8.**

```
functions 215,382   named 66,600 (30.9 %)   unnamed 148,782
  semantic 126 + structural 60,208 + thunk 6,266
  unknown 105,035   fptr_table_member 60,208   unreferenced_anonymous 33,102
  game 7,793 of which 7,692 unnamed   thunk 6,280 (6,266 named, 14 unnamed)   not_a_function 2,823
  library:other 78   library:havok 60   import_stub 3
IDB census copy sha256 5736b0d708393414977106fb4abdf8265c3288277a391b1c322dfc57fdf26b38
IDB census copy md5    ad8f33cbc35390aff07ab547c1f2e51e   (1,028,474,155 B)
functions.jsonl sha256 aa0b9dcfcc6c5df65a4a9356a78cee9ce2d99cb4a6e309972d6b64ccefdddaea
```

`coverage --check` PASS (215382 / 105035 / bucket NULL 0 / confidence NULL 0); `unknown` moved only
by drift (+1). The batch added 16 names, all out of the `game` bucket: its unnamed set fell
`7,708 -> 7,692`.

## Continuation (2026-10-26/27) — the hand-off was taken up

The naming programme continued in four further batches after this journal was first written:
ACU-RE-0051 (exit-state dispatch family, AI socket CRC tables, net message binders), 0052 (Club UI,
online content tables, Havok member reflection), 0053 (engine module bootstrap; the four exit-pop
helpers were renamed by slot — `acu_anim_exit_stack_pop_f050/f058/f060/f070`), 0054 (MiniUPnP and
zlib found in the string-anchored set; exit-state family closed).

State at the time of this note: **126 semantic names**, 215,382 functions, 60,208 structural slot
labels, 6,266 thunk labels.

The rewrite-facing inventory is now generated, not hand-maintained:
[`docs/symbol_map.md`](../symbol_map.md) lists every semantic function by subsystem with its RVA,
confidence, role and a one-line purpose, plus the data symbols; the machine-readable forms are
`docs/references/acu-named-functions.csv`, `docs/references/acu-symbols.csv`, and
`local/symbols/named-functions-all.csv` (all layers). Regenerate with
`py -3 tools/symbols/symbol_map.py`.

Notable additions for map building: `acu_map_parse_world_map_descriptor` (0x00f1ce00 — root keys
`maps`/`districts`/`zones`/`icons`/`unfogged_*`), `acu_content_classify_name_tokens` (0x00f56da0),
`acu_engine_register_modules` (0x024c36f0), `acu_graphic_register_world_update_tasks` (0x021a4a90),
and the mesh/Havok pair `acu_mesh_build_vertex_streams` (0x02a68b00) /
`acu_havok_register_hknpworldcinfo_members` (0x02a76fa0).
