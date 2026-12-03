# ACU-RE-0051 — Naming batch 5: exit-state dispatch family completed, AI socket hash table, net message-slot binders

Date 2026-10-26 / investigator: @medium (three parallel readers + orchestrator review) / related
task: W1 serialisation, W10 animation state, W11 input, W12 combat, W13 inventory, W14 net
State: **observed** 13, **corroborated** 3, **hypothesis** 1 (the `hypothesis` row is `0x6f9320`;
two dispatch claims flagged as inference below)

## Provenance

**Binary.** `ACU.exe` 30,907,608 B, SHA-256
`748ABDC6456397FE7D8080F975F2A5ED3123BCE548E7BF1C68B23F47E8B27E40`. Image base **`0x0`** in the
IDB, so every address in this finding is an RVA and equals the IDB VA.

**Databases.** IDB `local/dump/ACU_dump_raw.i64`, 1,027,761,451 B, SHA-256
`3daa7cf8135c4a3da6dae126f1497648c2ee40684d16effe1b94764eebcb7506`. Post-batch export
`local/symbols/functions.jsonl`, 81,574,933 B, SHA-256
`8c1e2a5eff8bbfb335ae4179ecc2be7904c345d5aef94cc174a1c01b7e3ea0c7`. Census snapshot **215,358**
functions.

**Tool.** IDA MCP (IDA Professional 9.3.26.0213 headless backend). The decompiled corpus
(`ACU - Decompiled/`) was **not** used for any of these names: every attribution here is IDA-side
(disassembly, decompiler, xrefs, string literals). No archive bytes were read.

**Exact commands.**

```
py -3 -c "import sqlite3;c=sqlite3.connect(r'local/symbols/acu_symbols.sqlite')"
  SELECT confidence,COUNT(*) FROM function WHERE rva IN (0x4a4580,0xa51bc0,0x6f9320,0xf122a0,
    0x7029a0,0x8d8510,0xf3ae40,0x1372db0,0x168cf20,0x17246c0,0x25108a0,0x2510c40,0x2526ee0,
    0x2771f80,0x2887740,0x2da6e20,0x2da6ff0) GROUP BY confidence
py -3 tools/symbols/coverage.py --check
py -3 -c "import hashlib,sys;print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" local/dump/ACU_dump_raw.i64
py -3 -c "import hashlib,sys;print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" local/symbols/functions.jsonl
```

The last two commands read 1.03 GB and 82 MB respectively; both were run in this session and are
the sha256 values quoted above.

**Registry confidence for the 17 rows** (measured, not estimated): `observed` **13**,
`corroborated` **3**, `hypothesis` **1**.

## Result

### Observations

#### O1 — The seventeen names

`W` is the workstream id carried in the registry. `str` is `n_strings`; `callers` is `n_callers`
as ingested from IDA's xref graph *after* this batch (see O5 for the two zeros).

| RVA | name | confidence | role | W | size | callers | str | decisive evidence |
|---|---|---|---|---|---|---|---|---|
| `0x4a4580` | `acu_net_bind_fight_message_slots` | corroborated | builds the fight-message slot table | W14 | 20502 | 0 | 78 | 78 `*_RFCMSG_NetProtocol_ID` literals; per message a 33 B slot getter is called and name->slot is bound; 831 blocks. Refs are `lea` in generated stubs (O5) |
| `0x6f9320` | `acu_combat_evaluate_attack_property_nodes` | hypothesis | aggregator over ~20 per-property evaluators for one attack/combo descriptor | W12 | 16318 | 2 | 27 | 27 combat property literals (windup, combo input window, dodge, kill/shoot damage); 774 blocks; callee `0x6f5450` has the same 12-arg double-valued shape and owns one of the literals |
| `0x7029a0` | `acu_combat_action_type_to_name` | observed | enum -> string formatter | W12 | 484 | 1 | 30 | the 29 action-type values plus the `Unknown` default (O7) |
| `0x8d8510` | `acu_input_button_binding_token_lookup` | observed | gamepad button ordinal -> binding token string | W11 | 544 | 2 | 30 | switch over a small button ordinal range, one token literal per case |
| `0xa51bc0` | `acu_net_bind_guard_state_message_slots` | corroborated | same generator family as `0x4a4580`, guard-state / detective-migration group | W14 | 10331 | 0 | 34 | 34 `*MSG_NetProtocol_ID` literals paired with their message field slot; 565 blocks; refs are `lea` at `0xadf734` (O5) |
| `0xf122a0` | `acu_inventory_classify_item_kind` | observed | unlockable / collectible name -> small integer kind | W13 | 1843 | 1 | 50 | 50 item-name literals, each returning a small int |
| `0xf3ae40` | `acu_mission_validate_oom_flags` | observed | predicate over out-of-memory / mission flags | W12 | 586 | 1 | 25 | flag-test chain, boolean return |
| `0x1372db0` | `acu_ride_action_exit_state_dispatch` | corroborated | rider-action exit dispatch | W10 | 548 | 52 | 30 | 30 cases onto ONE shared pop body; list base `[obj+0x38]`, `u16` count at `[obj+0x42]`, 16 B stride; literals are rider *actions* (`Exit_RiderActions`, `Exit_ThrowProjectile`, `Exit_BlockStance`) |
| `0x168cf20` | `acu_lockpick_exit_state_dispatch` | observed | lockpick exit-state dispatcher | W10 | 912 | 42 | 31 | 31 cases, every one to `0x163a9b0` with index 1..31 |
| `0x17246c0` | `acu_haystack_exit_state_dispatch` | observed | haystack (blend-in) exit-state dispatcher | W10 | 862 | 24 | 29 | 29 cases; pop callee identity not asserted (O2, U2) |
| `0x25108a0` | `acu_serialize_describe_actor_state` | observed | field-descriptor emitter over one actor state record | W1 | 599 | 1 | 24 | name -> offset / value / enum-index triples |
| `0x2510c40` | `acu_inventory_write_loadout_fields` | observed | loadout serializer | W1 | 908 | 1 | 27 | ordered field writer over one loadout record |
| `0x2526ee0` | `acu_net_format_session_states` | observed | session-state formatter | W14 | 915 | 0 | 33 | session-state literals; no caller in the IDB |
| `0x2771f80` | `acu_debug_format_watch_value` | observed | type-tag -> display string, width cap + ellipsis | W1 | 2815 | 11 | 28 | 11 callers; per-tag formatting with truncation |
| `0x2887740` | `acu_net_errno_format_message` | observed | socket / errno code -> human message (engine runtime, not gameplay) | W14 | 759 | 2 | 30 | switch over Windows socket error codes, one message literal per case |
| `0x2da6e20` | `acu_anim_build_ai_pos_hash_table` | observed | initialiser | W10 | 459 | 0 | 25 | 25 consecutive dwords written to `0x51B3280..0x51B32E0` from `"AI_Pos_00".."AI_Pos_24"` (O4) |
| `0x2da6ff0` | `acu_anim_build_ai_rot_hash_table` | observed | initialiser | W10 | 459 | 0 | 25 | 25 consecutive dwords written to `0x51B32F0..0x51B3350` from `"AI_Rot_00".."AI_Rot_24"` (O4) |

#### O2 — Exit-state dispatch is one family with a shared pop path

Each context dispatcher is a switch over a `u16` state id whose cases all funnel into **one** pop
helper passed an **index**, rather than per-state code. Known dispatchers and their measured state
counts:

| context | dispatcher RVA | states | source |
|---|---|---|---|
| parkour | `0x168d330` | -- | ACU-RE-0049 |
| ride | `0x1372280` | -- | ACU-RE-0049 |
| swim | `0x168dcc0` | -- | ACU-RE-0049 |
| ledge | `0x18f3810` | -- | ACU-RE-0049 |
| lockpick | `0x168cf20` | **31** | this batch |
| haystack | `0x17246c0` | **29** | this batch |

The lockpick case is the cleanest instance: all 31 cases call `0x163a9b0` (named
`acu_anim_exit_state_pop_ledge` in ACU-RE-0050) with a distinct index 1..31, and the dispatcher
carries **42 callers**. The ride-action dispatcher (`0x1372db0`, O3) does the same with 30 cases
onto a single pop body.

**Inference (I1).** The pop helper is a *generic indexed pop* bled by several contexts. The
ACU-RE-0050 suffixes on `acu_anim_exit_state_pop_parkour` / `_swim` / `_ride` / `_ledge` should
therefore be read as **the context each entry point is associated with**, not as proof that each
context owns a private pop body.

> **Correction (ACU-RE-0053).** I1 is **confirmed, and stronger than stated**: the pop path is
> shared. `0x163a9b0` has **195 pop sites from 11 distinct callers** (lockpick, ledge, haystack,
> wall/slope, ride/melee, locomotion plus five unnamed functions), and a signature search finds
> **six** byte-identical 95-byte instances (`0x131b2d0`, `0x163a9b0`, `0x163aa10`, `0x163aa70`,
> `0x16e2e60`, `0x1732490`), differing only in five `disp8` bytes. The "generic **indexed** pop"
> reading is corrected: the body takes **no** index - it reads only `rcx` and returns `u16`
> (`0xFFFF` after a pop, `0` when empty) - so the instance is selected at compile time by which
> body is called, and the `N` in the case bodies belongs to a preceding status/notify call
> (inference pending a read of `0x168cf20` at `0x168cf60`). The four ACU-RE-0050 suffixes are
> replaced by field offsets: `acu_anim_exit_stack_pop_f050` (`0x163a9b0`), `_f060` (`0x163aa10`),
> `_f058` (`0x163aa70`), `_f070` (`0x1732490`). The two bodies neither finding knew are `0x131b2d0`
> (`+0x38/+0x42`, ride-action + gameflow, **not an IDB function**) and `0x16e2e60` (`+0x68/+0x72`).
> See [ACU-RE-0053](ACU-RE-0053-naming-batch7-module-bootstrap-and-exit-pop-correction.md) O3.

#### O3 — Naming collision caught in review

Two ride-family dispatchers exist and were about to receive the same name:

| RVA | size | callers | switches on | verdict |
|---|---|---|---|---|
| `0x1372280` | -- | -- | ride exit *states* | already named `acu_ride_exit_state_dispatch` (ACU-RE-0049) |
| `0x1372db0` | 548 | 52 | 30 rider *actions* | named `acu_ride_action_exit_state_dispatch` (this batch) |

`0x1372db0` truncates a 16-byte-stride entry list (`u16` count at object`+0x42`, base object
`+0x38`), which is the same list shape as the exit-state stacks, but its literals are rider actions
(`Exit_RiderActions`, `Exit_ThrowProjectile`, `Exit_BlockStance`), not exit-state names. The
review step is what caught the duplicate: the proposal as written would have collided **silently**
with the existing ride name, and `apply_names.py` would have applied it to a different address.

#### O4 — A 25-slot AI socket hash table, and ACU is inferred to hash names with CRC32

`0x2da6e20` writes `dword_51B3280 .. 0x51B32E0` — 25 consecutive dwords — computed from
`"AI_Pos_00"` through `"AI_Pos_24"`. `0x2da6ff0` does the same for `"AI_Rot_00"` through
`"AI_Rot_24"` into `0x51B32F0 .. 0x51B3350`. Both call `0x2759cf0`, a `strlen` + CRC-32 wrapper
(0x51 B = 81 B, **73 callers**, 5 callees) over a slice-by-8 table at `0x525DA20`, seed
`0xFFFFFFFF`. The 73 call sites make it the engine's general name hasher, not a local helper.

**Inference (I2).** The globals hold **32-bit CRC32 name hashes**, so the engine's name->id path
here is CRC-32, not FNV. That matters twice: for the rewrite's socket-name lookup, and for
comparing recovered asset names against ids without guessing the hash function.

**Note.** Three dwords at `0x51B32E4 .. 0x51B32EF` sit between the two arrays and are not written
by either function: **unaccounted**, not assumed to be padding.

#### O5 — "Zero callers" is an IDB artifact for the generated families

`0x4a4580` (20,502 B, 78 `*_RFCMSG_NetProtocol_ID` literals, 831 blocks) and `0xa51bc0`
(10,331 B, 34 literals, 565 blocks) both report **0 callers** in the registry, yet both are real
functions in continuous use. Their references are `lea reg,<target>` instructions inside
**unanalysed generated stub regions**: `48 8D 1D` at `0x4ef584` with stride `0x12F`, and
`4C 8D 3D` at `0xadf734`. IDA has not defined those stub regions as code, so no call edge exists
in `calls.jsonl`.

Corroboration for the family: the two bodies have the same generator shape (literal -> 33-byte
slot accessor -> bind name to slot), which is why they are `corroborated` and not `observed`.
Counts were taken from the DB, not from the readers' notes: `0x4a4580`'s 78 literals reproduced
exactly; `0xa51bc0` records **34**, not the 42 an earlier hand count reported.

**Consequence for the disposition pass (open item, not fixed here).** `dispose.py`'s
`unreferenced_anonymous` bucket (33,102 rows) may contain false positives from this pattern. The
correct criterion is **"no caller AND no `lea`-style data xref"**, not "no caller". Recorded as an
audit item; no code was changed in this batch.

#### O6 — What was rejected / not claimed

`0x6f9320` received a **`hypothesis`** name, `acu_combat_evaluate_attack_property_nodes`: the
topology is observed (27 property literals, a callee `0x6f5450` with the same 12-argument
double-valued call shape owning one of the same literals), the name is inferred. It is the only
non-`observed` row here besides the three corroborations above.

**No `not_a_function` rows in this batch.** That contradicts the prior expectation that a
20 KB / 0-caller / 78-string region is a data blob: the two net binders are code, not tables
(O5). Disposition of large string-heavy regions by size and caller count alone is therefore unsafe.

#### O7 — `0x7029a0` is the full combat action-type enum (data oracle)

29 values plus a default, in the binary's own order:

```
NONE  ATTACK  HEAVYATTACK  SHOOT  DODGE  SHLDCHARGE  BLOCKSTART  BLOCKEND  BLOCK  PARRY
PERFECTPARRY  MOBILATTACK  ASSASSHIGH  ASSASSLOW  ASSASSAIR  TAUNT  WINDUPATTACKSTART
WINDUPATTACKEND  WINDUPSHOOTSTART  WINDUPSHOOTEND  BOMBAIM  BOMBTHROW  ASSASSNONLETHAL
OUTOFAMMO  RELOAD  ATTACKANTICIPATE  SHOOTMISS  SHOOTCANCEL  BOMBCANCEL
```

default `Unknown`. This is a data oracle for the rewrite (W12): the ordinal order is the game's,
not an invention.

### Inferences and alternatives

- **I1.** Shared indexed pop helper (O2). Alternative not excluded: six byte-identical private
  bodies that only *look* shared because the callers were folded. U1 is the test that separates them.
- **I2.** CRC-32 name hashing (O4). Alternative: the table is a cache of pre-hashed socket names
  computed elsewhere and these two functions merely warm it. Either way the *values* are CRC-32 of
  the printed names, which is what the rewrite needs.
- **I3.** The 31 lockpick states and 29 haystack states are exit-state ids in the same numbering
  space as the parkour/ride/swim/ledge counts, i.e. the movement-context partition of ACU-RE-0049
  is now six contexts, not four.

### Unknowns / incomplete coverage

- **U1.** Whether `0x163a9b0` is truly shared by all six dispatchers, or only by lockpick + ledge.
  Unresolved. Worth a targeted check: `0x163a9b0` itself carries **11 callers** in the registry
  (95 B), which is more than one lockpick context needs and is consistent with a shared pop. The
  lockpick dispatcher carrying 42 callers is separate evidence that the *dispatcher* is not
  lockpick-exclusive.

> **Correction (ACU-RE-0053).** U1 is **resolved: shared** - 195 pop sites from 11 distinct callers, one of six byte-identical instances. The original text above is preserved unchanged.
- **U2.** The haystack dispatcher's pop callee identity (29 cases, 24 callers) was not confirmed
  against `0x163a9b0`.
- **U3.** Neither AI socket hash-table initialiser (`0x2da6e20`, `0x2da6ff0`) has a caller, so
  *when* they run is unproven (indirect dispatch, table entry, or dead). IDA also warns
  "write access to const memory" for both target ranges.
- **U4.** The `unreferenced_anonymous` false-positive audit implied by O5.
- **U5.** What the combat property nodes *mean* semantically (O6): the evaluator set is observed,
  the per-property units are not.
- **U6.** The three unwritten dwords at `0x51B32E4..0x51B32EF` (O4).

### Independent comparison / falsification tests

1. All 17 RVAs were validated as IDB function starts by `apply_names.py` before any rename.
2. The 17-row table is read back **from the registry**, not from the proposal files; the
   confidence histogram (`13 observed / 3 corroborated / 1 hypothesis`) is a DB `GROUP BY`, so a
   lost or mis-scoped rename shows up as a missing row.
3. `coverage --check` re-derives totals independently of this prose:
   `PASS functions: 215358 total, 105012 unclassified (bucket IS NULL: 0, 'unknown': 105012),
   0 unnamed-without-reason`; `PASS ingest: functions.jsonl rows=215358 == registry rows=215358`.
4. The zero-caller claim for `0x4a4580` / `0xa51bc0` was falsified against raw bytes (`48 8D 1D`,
   `4C 8D 3D` at the cited addresses) rather than accepted from the xref count (O5).

### Reproduction steps

String-literal and xref reading in the shared IDA session -> proposals JSONL -> `apply_names.py`
(dry run, then apply) -> MCP `rename` -> `force_recompile` -> `idb_save` -> census re-export ->
`ingest.py` -> `classify.py --apply --force` -> `dispose.py` -> `label_slots.py` ->
`label_thunks.py` -> `coverage.py --check`.

### Implementation implications and finding-linked constants

- **Exit-state family.** Six dispatchers (O2 table) are inferred to funnel into one indexed pop. For the rewrite,
  model the pop as a single routine `pop(index)` over a 16-byte-stride stack (`u16` count at
  `+0x0A` past the list pointer, per ACU-RE-0050), and keep the per-context count
  (31 lockpick, 29 haystack) as the state-id range.
- **Ride.** Two distinct dispatchers: states (`0x1372280`) vs actions (`0x1372db0`,
  list base `+0x38`, count `+0x42`). Do not merge them.
- **Socket names.** `AI_Pos_00..24` and `AI_Rot_00..24`, 50 names, ids = CRC32 (seed
  `0xFFFFFFFF`, slice-by-8 table `0x525DA20` via `0x2759cf0`), stored at
  `0x51B3280..0x51B32E0` and `0x51B32F0..0x51B3350`.
- **Combat.** Action-type enum order in O7 (29 + `Unknown`); property-node evaluator entry
  `0x6f9320` behind `0x6f5450` (unconfirmed semantics).
- **Net.** Message-slot binders `0x4a4580` (fight) and `0xa51bc0` (guard state / detective
  migration); errno formatter `0x2887740`; session-state formatter `0x2526ee0`.
- **Coverage after this batch.** Named **66,556** of **215,358** (30.9 %): **82** semantic +
  **60,208** structural + **6,266** thunk labels. `unknown` unchanged at **105,012** — all 17 sat
  in the `game` bucket, so semantics grew without moving the unknown count.

### Machinery lessons (process, not binary)

1. `apply_names.py` writes `local/symbols/rename-batch.txt` to a **single fixed default path**, so
   each batch silently clobbers the previous rename list. Recommendation: pass an explicit
   per-batch `--batch` path. The batch-4 list is no longer on disk for that reason.
2. Three of the 17 rows are **registry-only** names whose `ida_name` is still the canonical
   `sub_*` shape (`0x4a4580`, `0xa51bc0`, `0x6f9320`). IDA and the registry diverge for them; the
   post-ingest re-apply of proposals is what keeps the registry correct.
3. Parallel readers each opened an extra IDA session. Convention should be **one shared session
   per batch** — sessions hold the IDB, and a save from two sessions can lose a rename.
4. `label_thunks` reports **14 unnamed thunk rows with 0 resolvable targets**. Pre-existing gap,
   unchanged by this batch.
