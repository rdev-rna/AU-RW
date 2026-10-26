# ACU-RE-0052 — Naming batch 6: Club UI pair, online service tables, Havok member reflection, mesh vertex streams

Date 2026-10-26 / investigator: @medium (parallel readers + orchestrator review) / related task:
W3 content classification, W6 geometry/streaming, W8 Havok, W12 stats, W13 UI/inventory/rewards,
W14 net/online services
State: **observed** 7, **corroborated** 7, **hypothesis** 0 (the confidence histogram is a DB
`GROUP BY`, not a hand count — see O2; one dispatch-side claim, the Club UI ownership, is
downgraded to an explicit inference in O5)

## Provenance

**Binary.** `ACU.exe` 30,907,608 B, SHA-256
`748ABDC6456397FE7D8080F975F2A5ED3123BCE548E7BF1C68B23F47E8B27E40`. Image base **`0x0`** in the
IDB, so every address in this finding is an RVA and equals the IDB VA.

**Databases.** IDB `local/dump/ACU_dump_raw.i64`, **1,027,933,483 B**, SHA-256
`C52DF8D82C0FC01AF2E02E0A4EFA4C3FA4BA5BADC176CBD99902CCB3FACB7465`. Post-batch export
`local/symbols/functions.jsonl`, **81,582,428 B**, SHA-256
`40C2C2AC47D2A0288E31CCD3147297956F2F4684B14190C5455C164B9645E8A3`. Census snapshot **215,377**
functions (O4 explains the +19 against batch 5).

**Tool.** IDA MCP (IDA Professional 9.3.26.0213 headless backend, IDAPython 3.14.6). The decompiled
corpus (`ACU - Decompiled/`) was **not** used for any of these names: every attribution here is
IDA-side (disassembly, decompiler, xrefs, string literals). No archive bytes were read.

**Exact commands.**

```
py -3 tools/symbols/coverage.py --check
py -3 -c "import sqlite3; c=sqlite3.connect(r'local/symbols/acu_symbols.sqlite'); ..."
  SELECT rva,name,confidence,role,subsystem,size,n_callers,n_strings,n_callees,n_insns,n_blocks
    FROM function WHERE rva IN (0xea52a0,0x2532680,0x24c4c90,0x8bbde0,0x2a76fa0,0x250e510,
      0x252caf0,0x2342470,0x2af5020,0x107a770,0x2a68b00,0x311a90,0x8bced0,0xf56da0)
  SELECT confidence,COUNT(*) FROM function WHERE rva IN (...) GROUP BY confidence
  SELECT bucket,COUNT(*) FROM function GROUP BY bucket
  SELECT COUNT(*) FROM function WHERE name IS NOT NULL
  SELECT COUNT(*) FROM function WHERE name LIKE 'acu\_fpt\_%' ESCAPE '\'
  SELECT COUNT(*) FROM function WHERE name LIKE 'acu\_thunk%' ESCAPE '\'
```

`coverage --check` output for this snapshot, verbatim:

```
PASS functions: 215377 total, 105030 unclassified (bucket IS NULL: 0, 'unknown': 105030), 0 unnamed-without-reason
PASS strings: 90641 total, 0 without xref or flag
PASS type_ids: 484 total, 0 missing evidence
PASS ingest: functions.jsonl rows=215377 == registry rows=215377
```

Registry confidence for the 14 rows (measured by `GROUP BY confidence`, not estimated):
`corroborated` **7**, `observed` **7**, `hypothesis` **0**.

## Result

### Observations

#### O1 — The fourteen names

`W` is the workstream id carried in the registry. `str` is `n_strings`. The `role` column is the
registry's own `role` value quoted verbatim (several rows carry a free-text role instead of a
one-word class; that is a registry data-quality item, not an invention here). `callers` is
`n_callers` as ingested from IDA's xref graph after this batch.

| RVA | name | conf. | role | W | size | callers | str | decisive evidence |
|---|---|---|---|---|---|---|---|---|
| `0xea52a0` | `acu_cheat_build_menu_entries` | observed | worker | W13 | 10843 | 1 | 54 | 54 cheat-menu entry literals ("Ghost mode cheat codes : Press Y to display.", "Nuke Enemies", "Spawn Debug Horse", "God Mode :", "Cheat Debug Menu") stored into one entry array (O9) |
| `0x311a90` | `acu_net_dispatch_protocol_message` | observed | dispatcher | W14 | 6274 | 0 | 27 | 27 `<Name>MSG_NetProtocol_ID` literals, one `else if` per message compared against `*(a5+8)`; copies `a5+8/+0x20/+0x40` with dirty flags (O10) |
| `0x2532680` | `acu_online_register_actions_and_rewards` | observed | worker | W14 | 5928 | 1 | 53 | 53 literals = `ACUACTION01..27` (27) + `ACUREWARD01..21` (21) + `PREACUREWARD01..05` (5); the three ranges sum exactly to `n_strings` |
| `0x24c4c90` | `acu_online_build_environment_table` | observed | worker | W14 | 5402 | 1 | 33 | environment table: `main_A..main_J` paired with `ASCU_PC_UAT_A.._J`, plus `ASCU_PC_CERT_A`, `ASCRD_BRAND_UAT_A`, `localhost`, `privilege`, `unittests` (O6) |
| `0x252caf0` | `acu_ulc_catalog_init` | observed | constructor | W14 | 6551 | 1 | 31 | 31 x 34-byte records through `0x28f9498`: `ULCGAMEPLAY00001..3`, `ULCGEAR000000001..008`, `ULCWEAPON0000001..015`, `ULCOUTFIT0000001..2`, `DLCWEAPONPACK000`, `DLCULCPACK000001..2` - 3+8+15+2+1+2 = 31 = `n_strings` |
| `0x8bced0` | `acu_ui_club_menu_ctor` | corroborated | constructor | W13 | 4121 | 0 | 27 | real constructor: `*(a4)=&unk_2EE6390`, base `0x8C2070`, member objects `&unk_2E88FF0`, then 27 literals ("CREATE A CLUB", "SEARCH A CLUB", "Heist Mission 2 Players :") built by `0x26F3760`+`0x4510`+`0x28F66C0` (O5) |
| `0xf56da0` | `acu_content_classify_name_tokens` | corroborated | classifier | W3 | 1881 | 2 | 27 | ordered prefix chain `SQ01..SQ12`, `THDLC_`, `ACDLC_`, `MMDLC_`, `COOP_DLC`, `HEDLC`, `OUTPOSTS`, `SQDLC`, `COOP_MissionHeist`, `COOP`, `RIFT`, `AC_`, `MM_`, `TH_`, `Villa`, `Nodes` -> ids 14..38; second 19-case switch -> 25..42 (O10) |
| `0x2342470` | `acu_matchmaking_dispatch_method_v1` | corroborated | dispatcher | W14 | 2443 | 0 | 29 | 29 `MatchmakingProtocol::*_V1` literals; per block: build key (`0x2584EF0`), test `0x259EB80(ctx,key)`, on true `0x2342E30(a2,a3)` then jump to epilogue; 566 instructions / 42 blocks; zero references of any kind (O7) |
| `0x2af5020` | `acu_geometry_report_build_stats` | corroborated | builder | W6 | 4298 | 1 | 29 | post-build validation: "Found N degenerated triangle(s) after build, rebuilding." vs "... marking them as invalid.", `0xDEADDEAD` sentinel over 4-byte vertex records, compression modes `CM_GLOBAL`/`CM_LOCAL_4`/`CM_LOCAL_2` (O8c) |
| `0x2a76fa0` | `acu_havok_register_hknpworldcinfo_members` | corroborated | registers hknpWorldCinfo class-member descriptors (28 entries) through one helper | W8 | 2770 | 1 | 32 | 28 sequential `0x2BCDE00(0, name, &global, ...)` calls filling `0x526BB80..` at 40 B stride, 25 of them passing `"hknpWorldCinfo"` (O8a) |
| `0x2a68b00` | `acu_mesh_build_vertex_streams` | corroborated | converter | W6 | 3783 | 0 | 28 | 128-case switch on channel width (1/2/4/8/16/32/64/128 bits) emitting `diffuse`, `u`+`v`, `w0..w3`, `i0..i3` into `uint32Data`/`floatData`/`uint8Data` at `byteOffset = 4*n` (O8b) |
| `0x8bbde0` | `acu_ui_build_club_notification_table` | observed | builds the Club notification definition table (per-event id + localised title/body) | W13 | 4325 | 0 | 32 | per-notification table from the same three helpers, literals "NEW LEADER", "KICKED", "PROMOTED", "DEMOTED", "%Gamertag invites you to join the Club %ClubName"; stored to `a4+4k` for ids 7/8/9/11/35/36/38 (O5) |
| `0x107a770` | `acu_rewards_init_name_flag_table` | corroborated | table_init | W13 | 4479 | 2 | 28 | `ACUREWARD01..21` + `OOGACUREWARD01..07` as (bitflag, string) pairs into `a4+24` / `a4+344` / `a4+416`, flags 64..0x40000 (O10) |
| `0x250e510` | `acu_stats_register_mission_metrics` | observed | registers the named mission/session metric scheme, then binds per-player-slot metric ids | W12 | 1392 | 1 | 31 | metric registrations `DamageBoss`, `CountEndWatcher`, `EnemiesKilled`, `HealthLost`, `StartReason`, `Mission`, `World`, `Map` with id bases 0x150000/0x160000/0x170000/0x1A0000/0x1B0000/0x320000/0x330000 (O10) |

#### O2 — Confidence histogram, and the disagreement it settles

```
SELECT confidence,COUNT(*) FROM function WHERE rva IN (<the 14>) GROUP BY confidence
  corroborated  7
  observed      7
  hypothesis    0
```

Review notes for this batch carried two different splits (6/8 and 7/7). The DB says **7
`corroborated` + 7 `observed`**, and the 7/7 split is the one that survives. The rows are:

- `corroborated`: `0x8bced0`, `0x2af5020`, `0x2a76fa0`, `0x2a68b00`, `0x2342470`, `0x107a770`,
  `0xf56da0` — each has an independent second signal (a vtable store + constructor layout, or a
  second block structure with the same shape, or the same literal appearing in a callee that
  shares the call shape).
- `observed`: `0xea52a0`, `0x2532680`, `0x24c4c90`, `0x8bbde0`, `0x250e510`, `0x252caf0`,
  `0x311a90` — read and judged, single-source topology.

No row is flagged `hypothesis`; the `corroborated` rows still rest on the second signals listed above.
The Club *ownership* question (O5) is deliberately not a confidence value: the row is `observed`
for what the function does, and its class membership is recorded as an inference in prose.

#### O3 — Why "semantic = 96" and not 82 (the arithmetic that keeps confusing reviewers)

```
named (name IS NOT NULL)             66,570
  minus acu_fpt_* (structural labels) 60,208
  minus acu_thunk* (thunk labels)      6,266
  = semantic                            96
```

The trap is that the **`thunk` bucket holds 6,280 rows, 14 of which carry no name**
(`SELECT ... WHERE bucket='thunk' AND name IS NULL` = 14). Subtracting the bucket instead of the
labels gives 66,570 − 60,208 − 6,280 = **82**, which is the batch-5 figure. 96 is the correct
current value: batch 5 ended with `66,556 = 82 + 60,208 + 6,266`, and this batch added 14 semantic
names, so `96 + 60,208 + 6,266 = 66,570`. The 14 unnamed thunk rows are the pre-existing
`label_thunks` gap (O12.3), not a naming omission.

#### O4 — Drift: 215,358 -> 215,377 (+19), from IDA auto-analysis on save

| quantity | batch 5 | now | delta |
|---|---|---|---|
| functions | 215,358 | **215,377** | **+19** |
| named (`name IS NOT NULL`) | 66,556 | **66,570** | +14 (this batch) |
| semantic | 82 | **96** | +14 |
| structural `acu_fpt_*` | 60,208 | 60,208 | 0 |
| thunk labels | 6,266 | 6,266 | 0 |
| unnamed | 148,802 | **148,807** | +5 |
| bucket `unknown` | 105,012 | **105,030** | +18 |
| bucket `game` | 7,792 | **7,793** | +1 |
| bucket `fptr_table_member` | 60,207 | **60,208** | +1 |
| bucket `unreferenced_anonymous` | 33,102 | 33,102 | 0 |
| bucket `thunk` | 6,280 | 6,280 | 0 |
| bucket `not_a_function` | 2,823 | 2,823 | 0 |
| bucket `library:*` / `import_stub` | 138 / 3 | 138 / 3 | 0 |
| **bucket sum** | | **215,377** | |

The +19 is **not** work done by this batch: it is IDA's auto-analysis resuming on open and being
saved, the same effect documented in ACU-RE-0043 O7 and ACU-RE-0051. The new starts landed in
`unknown` (+18), `game` (+1) and `fptr_table_member` (+1). Note the honest residue: the three
deltas sum to +20 against a total of +19, because the batch-5 state block's eight bucket numbers
sum to 215,357 while its own total line says 215,358 — one of those eight numbers was already off
by one. That is exactly the class of error `coverage --check` is for, and the check now passes on
the current numbers.

**The trap (hand-off §trap 3) in one sentence:** a function total is only meaningful as a
`(DB sha256, count)` pair. Quote the count with
`IDB sha256 C52DF8D82C0FC01AF2E02E0A4EFA4C3FA4BA5BADC176CBD99902CCB3FACB7465` or do not quote it.
Two exports from one saved DB are still byte-identical; a count difference always means the DB
changed.

#### O5 — The Club UI pair: a constructor and a table builder that are *very likely* the same class

**`0x8bced0` is a real constructor** (evidence, not inference): it stores `&unk_2EE6390` into
`*(a4)`, i.e. installs a vtable, then calls a base constructor at `0x8C2070`, constructs member
objects whose vtables are `&unk_2E88FF0`, and only then builds 27 display literals ("CREATE A
CLUB", "SEARCH A CLUB", "Heist Mission 2 Players :") through the same three helpers
(`0x26F3760`, `0x4510`, `0x28F66C0`). Vtable install + base call + member construction is the
constructor signature; the string work is what makes it a *menu* constructor.

**`0x8bbde0`** (4,325 B, `n_callers = 0` **in the registry** — a `jmp` tail thunk at `0x8adbc0`
reaches it (see O11) — 32 literals) builds a per-notification table of localised
strings with the *same three helpers*, with literals "NEW LEADER", "KICKED", "PROMOTED",
"DEMOTED", "%Gamertag invites you to join the Club %ClubName", and stores each pair into
`a4+4k` (4-byte stride) for event ids 7, 8, 9, 11, 35, 36, 38. It is a table builder over an
object whose base it never sets — consistent with a method called on an already-constructed
object.

**Inference (I1, explicitly labelled — NOT a fact).** `0x8bbde0` is **very likely a method of the
class constructed at `0x8bced0`**. This is *not proven*. The owner is unproven because these engine
classes carry **no RTTI** (ACU-RE-0042: vtables are packed back-to-back and the facade carries no
RTTI), so there is nothing in the binary that ties a free function to a class other than a vtable
slot. Shared helper usage plus a shared literal family is strong circumstantial evidence and
nothing more.

**Action item (A1).** Check `0x8bbde0` against the **vtable at `0x2EE6390`**, slot by slot. If it
sits in a slot, the hypothesis converts into a mechanical name of the form
`scimitar::<Class>::virtual_0x<off>` — which is the only form this project accepts for a proven
owner. Until then the registry keeps the behavioural name and `observed`/`corroborated`
confidence, and no `Class::` prefix is invented.

#### O6 — The online-service init cluster, and the single routine that wires it (next target)

Three of this batch's rows are initialisers of *online service state*, and the DB records **exactly
one caller for each** (`n_callers = 1` for `0x2532680`, `0x24c4c90`, `0x252caf0`). The registry
stores caller *counts*, not addresses; the reader's decompile identifies that caller as
`sub_24C36F0` in all three cases. The identity is a **reader observation, not a registry fact**.

| RVA | what it initialises | literals |
|---|---|---|
| `0x2532680` | action + reward registration | `ACUACTION01..27`, `ACUREWARD01..21`, `PREACUREWARD01..05` (27+21+5 = 53 = `n_strings`) |
| `0x24c4c90` | environment table | `main_A..main_J` paired with `ASCU_PC_UAT_A.._J`, plus `ASCU_PC_CERT_A`, `ASCRD_BRAND_UAT_A`, `localhost`, `privilege`, `unittests` (33 literals) |
| `0x252caf0` | ULC catalog constructor | 31 records x 34 B via `0x28f9498`: `ULCGAMEPLAY00001..3`, `ULCGEAR000000001..008`, `ULCWEAPON0000001..015`, `ULCOUTFIT0000001..2`, `DLCWEAPONPACK000`, `DLCULCPACK000001..2` |

**`sub_24C36F0` is the next batch's highest-value target (A2).** One routine that wires action
ids, reward ids, per-environment build labels *and* ULC entitlements is the online service's
composition root: naming it turns four separate literal families into one object graph, and every
later online feature (entitlement checks, reward grant paths) can be anchored to it instead of to
individual leaf initialisers. Nothing about its internals is claimed here — only that the reader
traces it to the three rows above.

**Evidence discipline note.** The environment table contains live-looking service hostnames. They
are **game data** and are recorded as literals, exactly as the binary stores them. No inference is
drawn about which environment a retail build selects, and no editorial claim is made about them.

#### O7 — Matchmaking V1 dispatcher, and a genuine zero-reference function

`0x2342470` (2,443 B, 566 instructions, 42 blocks, 29 `MatchmakingProtocol::*_V1` literals) has one
block per method name. Each block: build a key (`0x2584EF0`), test it with `0x259EB80(ctx, key)`,
and **if true** call `0x2342E30(a2, a3)` and jump to the epilogue. That is **early-exit routing of
an incoming V1 request by method name** — a chain of tests with a shared success call — *not*
per-branch handler registration: no per-branch handler pointer is passed anywhere, so the 29
literals describe the protocol's method set, **not this function's owner**. Consequence for naming:
`acu_matchmaking_dispatch_method_v1` is the correct shape; a name like
`..._<Something>_V1_handler` would be wrong, because no handler table is built here.

**The reference situation is the interesting part.** `0x2342470` has **0 code xrefs, 0 data xrefs,
and no stored absolute 8-byte pointer** anywhere in the image (the 4-byte form of the address
appears exactly once, as an immediate at `0x54f45c8`), yet it is a well-formed 566-instruction
function with a normal prologue and 42 blocks. It is therefore **"unreferenced in the IDB", not
garbage** — a distinction the disposition pass currently cannot make (O11).

#### O8 — Three data oracles for the rewrite (Havok reflection, vertex streams, geometry validation)

**(a) `0x2a76fa0` — Havok registers its own member names at runtime.** 28 sequential
`0x2BCDE00(0, name, &global, …)` calls fill a global array starting at `0x526BB80` at **40-byte
stride** (end address unreconciled, U1), and **25 of the 28 pass the literal `"hknpWorldCinfo"`**.
So the class name *and* the member names of a Havok physics descriptor live in the binary as
ordinary strings with a known registration order. **The strings and the registration calls needed to
reconstruct the `hknpWorldCinfo` member list are therefore present in the binary** (A3): walk the
28 writes, read each name literal and each destination global, and enumerating them yields a
candidate member list in **registration order** — a schema candidate for the rewrite's
collision/shape setup, obtained without guessing *the names*. Registration order equals declaration
order only if hypothesis I3 (a table) holds.

*Arithmetic caveat (U).* The recorded destination end `0x526BFC0` does not reconcile with 28
entries x 40 B from `0x526BB80` (entry 28 starts at `0x526BFB8`, one-past `0x526BFE0`). Either the
stride or the end quote is off by a little; the enumerator must re-derive both from the writes
rather than from this prose.

**(b) `0x2a68b00` — the vertex-descriptor decoder.** A 128-case switch over **channel width**
(1, 2, 4, 8, 16, 32, 64, 128 bits) emits semantic names `diffuse`, `u`, `v`, `w0..w3`, `i0..i3`
into typed destinations `uint32Data` / `floatData` / `uint8Data`, with `byteOffset = 4*n`, and
member names `vertexData`, `hkxVertexBufferVertexData`, `numVerts`, `vertexDesc`, `decls`, `type`,
`usage`. This is the **vertex-descriptor decoder on the mesh asset path**: width -> array type,
semantic -> which output array, `4*n` -> the offset rule.

**(c) `0x2af5020` — post-build geometry validation.** Literals "Found N degenerated triangle(s)
after build, rebuilding." and the softer "… marking them as invalid."; a `0xDEADDEAD` sentinel
written over 4-byte vertex records classing quads / tris / customs / invalids; and compression-mode
names `CM_GLOBAL`, `CM_LOCAL_4`, `CM_LOCAL_2` with a "Bits per key" metric.

**Which of these is directly reusable by `acu-rs` now, and which is only named:**

| Item | Status for the rewrite |
|---|---|
| Vertex stream layout: width -> `uint32`/`float`/`uint8` array, `byteOffset = 4*n`, semantics `diffuse`/`u,v`/`w0..w3`/`i0..i3` | **Directly reusable** - this is a concrete decode rule for mesh vertices, expressible as a pure function with no engine dependency |
| Compression modes `CM_GLOBAL` / `CM_LOCAL_4` / `CM_LOCAL_2` + "Bits per key" | **Directly reusable as an enum and a validation rule** (mode name and the bit-width notion); the *bitstream* format is not decoded and must not be assumed |
| `hknpWorldCinfo` member schema (O8a) | **Reusable after enumeration** (A3) - needs the 28-write walk first; do not hard-code 25 or 28 until then |
| `0xDEADDEAD` sentinel + quad/tri/custom/invalid classification | **Named only** - the sentinel value is known, the 4-byte record layout is not |
| Degenerate-triangle reporting | **Named only** - useful as a validation behaviour to mirror, not as data |

#### O9 — A debug cheat menu is present in the shipping executable

`0xea52a0` (10,843 B, 54 literals) carries 54 string literals from which the cheat-menu entries are
built, including "Ghost mode cheat
codes : Press Y to display.", "Nuke Enemies", "Spawn Debug Horse", "God Mode :" and
"Cheat Debug Menu". The function is **present in the shipping `ACU.exe`** — this is an observation
about code and strings, nothing more.

**Relevance (A4).** For this project's game-automation/test harness, an in-binary cheat menu would
be a far cheaper way to set up test scenes ("Nuke Enemies", "God Mode", "Spawn Debug Horse") than
driving normal menus. **No claim is made that the menu is currently reachable**: the gate,
condition or build flag that enables it is unknown (U4). The action item is to find the gate, not
to assume the menu works.

#### O10 — The four smaller finds

- **`0x250e510` — stats metric registration (W12).** Registers the named mission/session metric
  scheme (`DamageBoss`, `CountEndWatcher`, `EnemiesKilled`, `HealthLost`, `StartReason`,
  `Mission`, `World`, `Map`) with id bases `0x150000`, `0x160000`, `0x170000`, `0x1A0000`,
  `0x1B0000`, `0x320000`, `0x330000`, then binds per-player-slot metric ids. A data oracle for a
  stats/mission layer: the id bases are the game's, not invented.
- **`0x107a770` — reward flag table (W13).** `ACUREWARD01..21` plus `OOGACUREWARD01..07` as
  (bitflag, string) pairs stored into `a4+24`, `a4+344`, `a4+416`, flags running `64 .. 0x40000`.
  Pairs "reward name" with a bit, which is exactly the representation a reimplementation wants.
- **`0x311a90` — net protocol message dispatcher (W14).** 27 `<Name>MSG_NetProtocol_ID` literals,
  one `else if` per message compared against `*(a5+8)`, then builds an object and copies
  `a5+8` / `a5+0x20` / `a5+0x40` with dirty flags. Same shape as `0x2342470` (O7): routing by id
  string, not a handler table.
- **`0xf56da0` — content-name classifier (W3).** Ordered prefix chain `SQ01..SQ12`, `THDLC_`,
  `ACDLC_`, `MMDLC_`, `COOP_DLC`, `HEDLC`, `OUTPOSTS`, `SQDLC`, `COOP_MissionHeist`, `COOP`,
  `RIFT`, `AC_`, `MM_`, `TH_`, `Villa`, `Nodes` -> ids 14..38, plus a separate 19-case switch on
  `a5` -> 25..42. Order matters (prefix chain), so a reimplementation must preserve it.

#### O11 — "Zero callers" is three different things, and the dispose audit must tell them apart

Six of the 14 rows report `n_callers = 0`. Reading each one's raw reference situation shows
**three distinct patterns**:

| pattern | instance | the actual reference |
|---|---|---|
| (i) `lea reg,<target>` inside an **unanalysed** region | `0x311a90` | `4C 8D 3D EC 0D F8 FF` at `0x390c9d` |
| (i) tail thunk (`jmp rel32`) from an unanalysed stub | `0x8bced0` / `0x8bbde0` | `E9 0B 81 01 00` at `0x8a4dc0` / `E9 1B E2 00 00` at `0x8adbc0` |
| (ii) a tail jump at the end of a **real** function | `0x2a76fa0` | `E9 86 C5 42 00` at `0x264aa15` |
| (iii) no reference anywhere in this IDB (no call xref, no `lea`, no stored pointer) | `0x2342470`, `0x2a68b00` | none found: no call xref, no `lea`, no stored absolute pointer (O7); the shipped build may still reach them (U5) |

**Consequence for `dispose.py` (A5).** The `unreferenced_anonymous` bucket (33,102 rows) must
require **all three** negative checks, naming three distinguishable kinds — **no call xref**,
**no `lea`-style data xref**, **no stored absolute pointer** (of either width) — or it will file
live code as dead. A bare 32-bit immediate equal to the RVA **does not count as a reference of any
kind**: `0x2342470` has exactly one such coincidence, at `0x54f45c8` (O7), and it is an immediate,
not a pointer. Patterns (i) and (ii)
alone already produce false positives, and the two rows in (iii) prove that "no reference" is a real
category too, so the bucket is not uniformly wrong; it is unfalsified, which is worse.

**Not a regression.** `dispose.py --apply` was a no-op this run (`share_disposed 0.0`) because
prior dispositions are persisted in the DB and the pass was not run with `--force`. That is the
designed behaviour (idempotent re-apply), not a failure and not evidence that nothing needed
disposing.

### Inferences and alternatives

- **I1.** `0x8bbde0` is very likely a method of the class constructed at `0x8bced0` (O5).
  Alternative not excluded: two unrelated UI classes that merely share a string-building helper
  family (the helpers are general-purpose builders called from many UI classes). The vtable check
  in A1 is the discriminator.
- **I2.** `sub_24C36F0` is the online service's composition root (O6), inferred from being the sole
  caller of three independent initialisers. Alternative: it is a generic "init all online
  subsystems" step inside a larger session bootstrap. Either way it is the single entry point that
  wires actions, rewards, environments and ULC entitlements, which is why it is the next target.
- **I3.** Havok member reflection at `0x526BB80` is a *table of registered descriptor names*, so
  the enumeration order equals declaration order (O8a). Alternative: the array is a hash-slot
  table and the order is not declaration order — in which case the names are still recoverable but
  the ordering claim must be dropped.
- **I4.** The 29 `MatchmakingProtocol::*_V1` literals describe the V1 protocol's method set (O7),
  which makes them a data oracle for a protocol schema even though they name no owner.

### Unknowns / incomplete coverage

- **U1.** The exact end of the `hknpWorldCinfo` descriptor array: `0x526BFC0 - 0x526BB80 = 0x440 =
  1,088 B`, which is not a multiple of the 40 B stride (27.2 entries), so a one-slot slip cannot
  explain it. 28 x 40 B from `0x526BB80` would end at `0x526BFE0`; 27 entries end at `0x526BFB8`.
  Start, stride, count and end must be re-derived from the writes — at least one of the four is
  misquoted (O8a).
- **U2.** Which class owns `0x8bbde0` — unproven, no RTTI (O5, A1).
- **U3.** `sub_24C36F0`'s own identity, size, callee set and role. Untouched by this batch.
- **U4.** The gate/condition that enables the cheat menu (O9). Unknown whether reachable in a
  retail run.
- **U5.** Why `0x2342470` and `0x2a68b00` have no reference of any kind (O7, O11). Candidates: an
  indirect dispatcher outside the analysed set, a registration table entry that was optimised into
  an immediate, or dead code in the shipped build. Not distinguishable with xref data alone.
- **U6.** `0x2af5020`'s 4-byte vertex record layout beyond the `0xDEADDEAD` sentinel (O8c).
- **U7.** Whether the three free-text `role` values (`0x2a76fa0`, `0x8bbde0`, `0x250e510`) in the
  registry (O1) should be normalised
  to one-word classes; cosmetic, but it makes role-based queries unreliable.
- **U8.** The registry's `evidence` column still stamps the **old** census hash on 115,581 rows
  (`census:functions.jsonl sha256=29377E0A…`); only 19 rows carry the current
  `40C2C2AC…` stamp, because those rows were rewritten by later passes. The stamps are
  historical provenance, not a claim about the current export — but a reader who greps for the
  current sha will conclude 19 functions exist. Recorded as a machinery item (M4).

### Independent comparison / falsification tests

1. All 14 RVAs were validated as IDB function starts by `apply_names.py` before any rename.
2. The table is read back **from the registry**, not from the proposal files: the confidence
   histogram (`7 corroborated / 7 observed / 0 hypothesis`) is a DB `GROUP BY`, so a lost or
   mis-scoped rename shows up as a missing row. This is what settled the 6/8-vs-7/7 disagreement.
3. `coverage --check` re-derives the totals independently of this prose:
   `215377 total, 105030 unclassified (bucket IS NULL: 0, 'unknown': 105030), 0
   unnamed-without-reason`; `functions.jsonl rows=215377 == registry rows=215377`.
4. `n_strings` was cross-checked against the literal counts where the literals are enumerable:
   `0x2532680` 27+21+5 = 53 = `n_strings`; `0x252caf0` 3+8+15+2+1+2 = 31 = `n_strings`;
   `0x2342470` 29 literals = `n_strings`; `0xea52a0` 54 literals = `n_strings`. Four exact
   matches out of four attempted.
5. The semantic-name arithmetic in O3 was computed three ways (`named - fpt - thunk_labels` = 96,
   `named - fpt - thunk_bucket` = 82, and the batch-5 identity `82 + 60,208 + 6,266 = 66,556`
   which now reads `96 + 60,208 + 6,266 = 66,570`). The discrepancy is explained, not papered over.
6. The zero-caller claims were falsified against raw bytes at the cited addresses rather than
   accepted from the xref counts (O11).

### Reproduction steps

String-literal and xref reading in the shared IDA session -> proposals JSONL -> `apply_names.py`
(dry run, then apply) -> MCP `rename` -> `force_recompile` -> `idb_save` -> census re-export ->
`ingest.py` -> `classify.py --apply --force` -> `dispose.py` -> `label_slots.py` ->
`label_thunks.py` -> `coverage.py --check`.

### Implementation implications and finding-linked constants

- **Online services (W14).** Registration entry points `0x2532680` (actions 27, rewards 21, pre-ACU
  rewards 5), `0x24c4c90` (10 environments x 2 build labels + 3 specials + 3 mode strings),
  `0x252caf0` (31 ULC entitlements, 34-byte records). Composition root to name next:
  `sub_24C36F0`.
- **Net (W14).** Protocol message dispatcher `0x311a90` (27 `*MSG_NetProtocol_ID`, request header
  fields at `+8` / `+0x20` / `+0x40`); matchmaking V1 method set (29 names) routed by
  `0x2342470` through key-build `0x2584EF0` + test `0x259EB80` + shared success `0x2342E30`.
- **UI (W13).** Club menu constructor `0x8bced0` (vtable `0x2EE6390`, base `0x8C2070`, members
  `0x2E88FF0`) and the notification table builder `0x8bbde0` (event ids 7/8/9/11/35/36/38);
  ownership unproven.
- **Rewards (W13).** `ACUREWARD01..21` + `OOGACUREWARD01..07` as (bitflag, string) at
  `a4+24`/`+344`/`+416`, flags `64..0x40000`.
- **Stats (W12).** Metric name set with id bases `0x150000`, `0x160000`, `0x170000`, `0x1A0000`,
  `0x1B0000`, `0x320000`, `0x330000`.
- **Geometry (W6).** Vertex stream rule (width -> array type, `byteOffset = 4*n`, semantics
  `diffuse`/`u,v`/`w0..w3`/`i0..i3`); compression modes `CM_GLOBAL`, `CM_LOCAL_4`, `CM_LOCAL_2`;
  validation sentinel `0xDEADDEAD`.
- **Content classification (W3).** Ordered prefix chain in O10 (`0xf56da0`) -> ids 14..38, second
  switch -> 25..42. Order is semantic; preserve it.
- **Coverage after this batch.** Named **66,570** of **215,377** (30.9 %): **96** semantic +
  **60,208** structural + **6,266** thunk labels. `unknown` **105,030** (was 105,012; the +18 is
  drift, not disposal). All 14 rows sat in the `game` bucket, so semantics grew without moving the
  unknown count by any amount attributable to this batch.

### Machinery lessons (process, not binary)

1. **M1.** `apply_names.py` still writes `rename-batch.txt` at one fixed default path, so each
   batch clobbers the previous rename list. Pass an explicit per-batch `--batch` path. Unchanged
   from ACU-RE-0051 M1 — it was recorded and not fixed.
2. **M2.** Readers now share **one** IDB session per batch (ACU-RE-0051 M3 recommendation, adopted).
   This run had no lost-rename incident and no save conflict.
3. **M3.** `label_thunks` still reports **14** unnamed thunk rows with 0 resolvable targets.
   Pre-existing, unchanged; it is what makes the `thunk` bucket (6,280) differ from the thunk label
   count (6,266) and therefore what makes O3's arithmetic trap possible.
4. **M4.** The registry's `evidence` column mixes census generations (115,581 rows stamped
   `29377E0A…`, 19 stamped `40C2C2AC…`). Provenance is still valid per row, but "grep the current
   export sha" is not a safe way to count rows.
5. **M5.** Review arithmetic is the weak link, not the reads: this batch produced both a confidence
   split disagreement (O2) and a one-off bucket sum inherited from batch 5 (O4). Both were settled
   by DB queries, not by argument. **Every count in a finding should be a query result.**

## Open action items

1. **A1.** Check `0x8bbde0` against the vtable at `0x2EE6390`, slot by slot, to convert I1 into a
   proven `Class::virtual_0x` name — or to reject it.
2. **A2.** Name the next target (reader-identified as `sub_24C36F0`; sole-caller status per the DB; single entry point wiring actions, rewards, environments and
   ULC entitlements).
3. **A3.** Enumerate Havok member reflection from the 28 writes into `0x526BB80` (40 B stride,
   25 x `"hknpWorldCinfo"`) and re-derive the true end address (U1).
4. **A4.** Find the gate/condition for the debug cheat menu (`0xea52a0`); do not assume reachable.
5. **A5.** Audit `dispose.py`'s `unreferenced_anonymous` (33,102 rows) against the three-check rule
   — no call xref, no `lea`-style data xref, no stored absolute pointer of either width.
