# ACU-RE-0053 - Naming batch 7: engine module bootstrap, exit-state dispatch family completed, and a correction to the four exit-pop helpers

Date 2026-10-26 / investigator: @medium (parallel readers + orchestrator review; every byte-level claim
re-derived in the writing pass from `local/dump/ACU_dump.raw`) / related task: W3 content
classification, W10 animation, W12 stats, W13 UI/inventory/rewards, W14 net/online services
State: **observed** 7, **corroborated** 4, **hypothesis** 3 (the histogram is a DB `GROUP BY`, not a
hand count - O2). Four rows of ACU-RE-0050 are **superseded**: renamed here with the old names kept
as aliases (O3). One dispatch-side claim - a byte write into code - **failed verification** and is
downgraded to an open unknown (O9).

## Provenance

**Binary.** `ACU.exe` 30,907,608 B, SHA-256
`748ABDC6456397FE7D8080F975F2A5ED3123BCE548E7BF1C68B23F47E8B27E40`. Image base **`0x0`** in the
IDB, so every address in this finding is an RVA and equals the IDB VA. The runtime dump
`local/dump/ACU_dump.raw` (125,980,672 B = `image_size 0x7825000`) is a flat image with the PE
headers zeroed, so **RVA == file offset**; that is what makes the byte checks below reproducible
with `struct.unpack_from` alone, without IDA.

**Databases.** IDB **census input copy** `E:\acu-census\ACU_census.i64`, SHA-256
`99D3FD197BCEF5C898BFC4189BE15753B2CD38F0F8B81C793503A424937947E5`, md5
`f54b2a8f25f8ad244a014a9027187455`. The live IDB `local/dump/ACU_dump_raw.i64` is re-saved by the
MCP session, so findings quote the census copy's hash; the live IDB's current hash is informational
only (measured 2026-10-26: SHA-256
`CA2E478D622E13A2B49B6396F5CADE5F92B9881ABFD400A674630C1CE4DDC0AD`, 1,028,326,699 B, mtime
2026-10-26T15:31:02). **Open unknown:** the value previously recorded here,
`DB3152A0286C2B169738FADA5131D7932AF7805846D7BC721AA12677AA4B1B12`, matches neither the census copy
nor the current live file, so the pass that produced it is unestablished. Post-batch export
`local/symbols/functions.jsonl`, SHA-256
`5DD05F7F7572E05A6341BFD21F19BAE048F9812AAFF295F397481D8E6DDCE817`. Census snapshot **215,381**
functions (O12 explains the +4 against batch 6). Registry `local/symbols/acu_symbols.sqlite`.

**Tool.** IDA MCP (IDA Professional 9.3.26.0213 headless backend, IDAPython 3.14.6) for the reader
pass: decompile, xrefs, string literals. The decompiled corpus (`ACU - Decompiled/`) was **not**
used. No archive bytes were read.

**Writer-side verification (this session).** The writing pass re-derived, directly from
`ACU_dump.raw`, and these are therefore independent of the decompiler rather than restatements of
it: the four-body byte diff (O3), the two further instances (O3), the instruction-level body (O5),
the six field-offset pairs (O4), every pop-site census in O3/O6, the `0x24c36f0` callee census
(O8), the single call site into `0x24c36f0` (O8), the absence of the tag immediate (O9), the
absence of the code byte-write target (O9), and all 54 vtable slots (O10). Claims that rest on the
reader pass alone are marked **[reader]**.

**Exact commands.**

```
py -3 tools/symbols/coverage.py --check
Get-FileHash -Algorithm SHA256 local/symbols/functions.jsonl
Get-FileHash -Algorithm SHA256 local/dump/ACU_dump_raw.i64
```

Registry queries (all numbers below are query output, none hand-counted):

```
SELECT rva,confidence,role,subsystem,size,n_callers,n_strings,bucket
  FROM function WHERE rva IN (<the 14>)
SELECT confidence,COUNT(*) FROM function WHERE rva IN (<the 14>) GROUP BY confidence
SELECT bucket,COUNT(*) FROM function GROUP BY bucket
SELECT COUNT(*) FROM function WHERE name IS NOT NULL
SELECT COUNT(*) FROM function WHERE name LIKE 'acu\_fpt\_%' ESCAPE '\'
SELECT COUNT(*) FROM function WHERE name LIKE 'acu\_thunk%' ESCAPE '\'
SELECT bucket,COUNT(*) FROM function WHERE name IS NOT NULL
  AND name NOT LIKE 'acu\_fpt\_%' ESCAPE '\' AND name NOT LIKE 'acu\_thunk%' ESCAPE '\' GROUP BY bucket
SELECT * FROM symbol WHERE finding_id='ACU-RE-0053'
```

`coverage --check` output for this snapshot, verbatim:

```
PASS functions: 215381 total, 105034 unclassified (bucket IS NULL: 0, 'unknown': 105034), 0 unnamed-without-reason
PASS strings: 90641 total, 0 without xref or flag
PASS type_ids: 484 total, 0 missing evidence
PASS ingest: functions.jsonl rows=215381 == registry rows=215381
```

Body scans (dump-side, RVA == file offset):

```
for each of the 14 RVAs and the 13 candidate dispatchers:
  read d[rva:rva+size]; for i in range(size-5):
    if d[i] in (0xE8,0xE9): target = rva+i+5+<int32 at i+1>
  (repeated once with an 0xE8-only filter, to split direct calls from tail jumps)
```

## Result

### Observations

#### O1 - The fourteen names

`W` is the workstream id carried in the registry. `role` and `subsystem` are quoted verbatim from
the registry (four rows carry a free-text `role` instead of a one-word class; that remains a
registry data-quality item). `callers` is `n_callers`, `str` is `n_strings`. Confidence is
`function.confidence`, **not** `symbol.confidence` - see O2.

| RVA | name | conf. | role | W | size | callers | str | decisive evidence |
|---|---|---|---|---|---|---|---|---|
| `0x2bf970` | `acu_net_build_session_message_data` | observed | message_data_factory | W14 | 6281 | 0 | 22 | 19 of the 22 literals are `<Method>MSG_NetProtocol_ID` (`SetUIS*`, `ResolveCrowdEventMSG_NetProtocol_ID`, `SetFightFinishedMSG_NetProtocol_ID`, ...); reached by `lea` at `0x385a07` from inside the protocol registry `0x3857d0` [reader] |
| `0x85a4a0` | `acu_ui_build_club_competition_page` | observed | constructor | W13 | 3305 | 0 | 23 | competition-page literals `MY CLAN`, `MY PROFILE`, `ASSASSIN'S RANK`, `CLUB COMPETITION`, `Gold Division I/II/III`, `Silver Division I/II`, `Bronze Division I`, `Earn %i more Creed points`, `Club [[%ls]] finishes first` |
| `0xf1ce00` | `acu_map_parse_world_map_descriptor` | observed | resource_deserializer | W3 | 3677 | 0 | 26 | field literals `mapId`, `icons`, `state`, `center`, `color`, `zones`, `districts`, `unfogged_subdistrict_ids`, activity colours `co_mis`/`th_mis`/`mm_mis`, `ar_col`/`ch_col`/`co_col`/`nc_col`; 80-byte records via a `std::map` walk at `0x212c570` [reader] |
| `0x12baed0` | `acu_animation_task_exit_handler` | observed | animation task exit handler | W10 | 2220 | 20 | 23 | 22 `Exit_*` task literals in one table: `Exit_AssassinTask`, `Exit_Main`, `Exit_Lockpick`, `Exit_Hanging`, `Exit_Climbing`, `Exit_Elevator`, `Exit_RagdollGround`, `Exit_HayStack`, `Exit_Riding`, `Exit_Swim`, `Exit_Ledge`, `Exit_InAir`, `Exit_Ladder`, `Exit_Init` |
| `0x168da20` | `acu_ride_melee_exit_state_dispatch` | hypothesis | dispatcher | W10 | 587 | 15 | 18 | 14 literals mixing horse and combat states (`Exit_HumanRiding`, `Exit_MountHorse`, `Exit_HorseHurtFall`, `Exit_AssassinateTarget`, `Exit_TackleTargetOnGround`, `Exit_GetAssassinated`, `Exit_Teleport`); 18 tail jumps to the `+0x50` stack-pop body. **Mixed domain: the name is a guess** |
| `0x168e0b0` | `acu_wall_slope_exit_state_dispatch` | corroborated | dispatcher | W10 | 712 | 17 | 20 | 19 `Exit_*` literals in two clean groups, walling (`Exit_HumanWalling`, `Exit_WallingEntryA/B`, `Exit_WallingVertical`, `Exit_ReboundTransition`) and slope (`Exit_SlopeSlide`, `Exit_SlopeFall`, `Exit_SlopeRun`, `Exit_Turn180ToSlopeFall`); 20 tail jumps to `+0x50` |
| `0x1723de0` | `acu_locomotion_exit_state_dispatch` | corroborated | dispatcher | W10 | 575 | 24 | 17 | 15 `Exit_*` literals of ground locomotion and object handling (`Exit_Movement`, `Exit_StepUp`, `Exit_StepDown`, `Exit_Turn`, `Exit_MoveCycle`, `Exit_Drop`, `Exit_PickObject`, `Exit_HumanCarriedBody`); 17 tail jumps to `+0x50` |
| `0x18c8cf0` | `acu_airborne_exit_state_dispatch` | corroborated | dispatcher | W10 | 539 | 26 | 19 | 15 `Exit_*` literals of air/glide (`Exit_HumanInAir`, `Exit_Gliding`, `Exit_GlidingStart`, `Exit_GlidingFall`, `Exit_GlidingFallEnd`, `Exit_CornerSpin*`, `Exit_LeapOfFaithOrientation`, `Exit_Default`); 3 tail jumps to `+0x58` |
| `0x1e78f70` | `acu_gameflow_exit_state_dispatch` | corroborated | dispatcher | W12 | 378 | 33 | 20 | 20 `Exit_*` literals of mission/session flow (`Exit_Mission`, `Exit_Matchmaking`, `Exit_SearchingForSession`, `Exit_MissionBriefing`, `Exit_LoadingBodyStep`, `Exit_ChooseNextStep`, `Exit_WorldLoaded`, `Exit_Locked`); 20 tail jumps to a **different** body, `0x131b2d0` (O3) |
| `0x21a4a90` | `acu_graphic_register_world_update_tasks` | observed | frame task registrar | W3 | 1488 | 1 | 25 | 25 task literals, each as `X` + `Graphic::X`: `BeginGraphicWorldUpdate`, `UpdateMotionComponentsSim`, `UpdateVertexAnimationAfterMotionAfterSim`, `UpdateGraphicComponents`, `UpdateZoneRendererComponents`, `ParticleSystemsUpdate`, `Pre/Post/SplashFXsUpdate`, `CreateLayeredSkyGraphicNodes` |
| `0x233b1d0` | `acu_net_dispatch_clans_protocol_request` | observed | dispatcher | W14 | 2100 | 0 | 23 | `ClansProtocol::WriteClanMemberStats_V1`, `ClansProtocol::ReadClanMemberStats_V1`, `ClansProtocol::CancelMyApplication_V1`; the family form `ClansProtocol::<Method>_V1` and the error constant `0x80010002` are the reader's reading [reader] |
| `0x24c36f0` | `acu_engine_register_modules` | observed | bootstrap_registrar | W14 | 1799 | 1 | 0 | **no strings at all**; 35 distinct callees in 106 call sites, 22 create + 22 resolve + 30 step-walker calls (O8) |
| `0x2845890` | `acu_http_request_send` | hypothesis | http request path | W14 | 1769 | 3 | 26 | request dump literals `HttpRequest`, ` [BEGIN] <<<<`, `URL: `, `Header`, ` [BEGIN] ----`, `---- Request Body is Empty ----`, `DELETE`; **decompiler output truncated, the send path itself was not read** |
| `0x286e580` | `acu_http_uri_components_build` | hypothesis | uri component builder | W14 | 3489 | 35 | 18 | URI component labels `Scheme: `, `Netloc: `, `Host: `, `Port: `, `Path: `, `Username: `, `Password: `, `Query: `, `Parms: `, `Fragment: `, `Leftover: `; **decompiler output truncated, the parse loop was not read** |

#### O2 - Confidence split: 7 observed / 4 corroborated / 3 hypothesis

```sql
SELECT confidence,COUNT(*) FROM function WHERE rva IN (<the 14>) GROUP BY confidence
  corroborated  4
  hypothesis    3
  observed      7
```

- `corroborated` (4): `0x168e0b0`, `0x1723de0`, `0x18c8cf0`, `0x1e78f70` - each has a second
  independent signal: the literal family decomposes into named sub-groups that match the instruction
  shape, **and** the pop-site count equals the literal count for the row.
- `observed` (7): `0x2bf970`, `0x85a4a0`, `0xf1ce00`, `0x12baed0`, `0x21a4a90`, `0x233b1d0`,
  `0x24c36f0` - read and judged, single-source topology.
- `hypothesis` (3): `0x168da20` (mixed horse + melee literals; no single domain), `0x2845890`,
  `0x286e580` (both truncated decompiles).

**No row was upgraded.** The three `hypothesis` rows stay `hypothesis`: nothing in review moved a
row up a confidence level, and the HTTP pair stays a hypothesis until its send and parse bodies are
read.

**Data-quality observation.** The registry's two confidence columns disagree: all 18
`symbol` rows for this finding carry `confidence='observed'` (symbol.`confidence` is evidently
stamped per ingest, not per judgement), while `function.confidence` carries the 7/4/3 split.
**Quote `function.confidence`.** Making `symbol.confidence` a copy of the function's value is an
open cleanup item, not a rename. Counted across the registry: `symbol.confidence` = observed
92,112 / corroborated 3 (92,115 rows); `function.confidence` = hypothesis 175,906 / observed 39,449
/ corroborated 26 (215,381); 37 rows disagree on a per-row join.

#### O3 - **The correction**: there are **six** pop bodies, not four; the four context surnames are not supported by their callers, and the five differing displacement bytes per body are the only textual difference

**(a) ACU-RE-0050's four names were inferred from who called them.** ACU-RE-0050 named
`0x163aa10` `..._pop_parkour`, `0x1732490` `..._pop_ride`, `0x163aa70` `..._pop_swim`,
`0x163a9b0` `..._pop_ledge` - the wrong way round, by guess. A caller census plus a byte diff
falsifies a context surname for three of the four:

| body | field pair | call sites | distinct callers | the callers, by name |
|---|---|---|---|---|
| `0x131b2d0` | `+0x38` / `+0x42` | 50 | 2 | `acu_ride_action_exit_state_dispatch` (30), `acu_gameflow_exit_state_dispatch` (20) - **not an IDB function** |
| `0x163a9b0` | `+0x50` / `+0x5a` | 195 | 11 | lockpick (31), ledge (32), haystack (29), wall/slope (20), ride/melee (18), locomotion (17), plus five **unnamed** functions: `0xcc8dd0` (9), `0x168cd00` (14), `0x17244e0` (9), `0x1911480` (10), `0xd1bc70` (6) |
| `0x163aa10` | `+0x60` / `+0x6a` | 4 | 1 | `acu_parkour_exit_state_dispatch` only |
| `0x163aa70` | `+0x58` / `+0x62` | 6 | 2 | `acu_swim_exit_state_dispatch` (3), `acu_airborne_exit_state_dispatch` (3) |
| `0x16e2e60` | `+0x68` / `+0x72` | 5 | 1 | `0x1724070` (unnamed, 5 sites) |
| `0x1732490` | `+0x70` / `+0x7a` | 52 | 2 | `acu_ride_exit_state_dispatch` (48), `acu_anim_character_map_exit_state_name` (4) |

312 pop sites in total. Two facts kill the surnames outright:

1. `0x163a9b0` - called `_ledge` by ACU-RE-0050 - is called by **six different named contexts**
   (lockpick, ledge, haystack, wall/slope, ride/melee, locomotion) plus five unnamed functions.
   `0x163aa70` - called `_swim` - is called by swim **and** airborne. `0x1732490` - called `_ride`
   - is called by ride **and** `acu_anim_character_map_exit_state_name`.
2. The only body with a single caller is `0x163aa10` (parkour). That one is **unproven, not
   falsified** - it is the sole survivor of the four old names and it is still renamed here for
   consistency, because the discriminator is the field pair, not the caller.

**(b) The bodies are byte-identical except five displacement bytes.** Diffing 95 bytes of
`0x163aa10`, `0x163aa70`, `0x1732490`, `0x131b2d0`, `0x16e2e60` against `0x163a9b0`:

```
differing offsets (0-based): 0x03, 0x0f, 0x1e, 0x40, 0x5c   (exactly five, in every variant)
0x03, 0x0f, 0x5c  = the u16 count displacement
0x1e, 0x40        = the array-pointer displacement
```

`0x131b2d0` and `0x16e2e60` were found by signature search, not by the batch plan: scanning all of
`.text` for `0f b7 41 ?? 4c 8b c9 85 c0 74` returns **six** instances. ACU-RE-0050 and ACU-RE-0051
each knew a different subset, which is why their two accounts of "the pop" disagreed.

**(c) The field pairs are `rcx`-relative members of one object, not stack slots.** Measured pair
offsets, all six in one contiguous region:

```
+0x38 / +0x42     0x131b2d0
+0x50 / +0x5a     0x163a9b0
+0x58 / +0x62     0x163aa70
+0x60 / +0x6a     0x163aa10
+0x68 / +0x72     0x16e2e60
+0x70 / +0x7a     0x1732490
```

Eight-byte pointer, `u16` count 0x0A bytes later, six pairs at +0x38 and then +0x50..+0x70 on an
8-byte stride. ACU-RE-0050's wording "stack slots `+0x50/+0x58/+0x60/+0x70`" is therefore wrong in
two ways: they are **fields of the object in `rcx`**, and the four offsets it listed are not the
set of pairs - the set is six, and includes `+0x38` and `+0x68`.

**(d) Renamed.** The only real discriminator is the field offset, so the names carry it:

| RVA | old name (ACU-RE-0050) | new name | alias kept |
|---|---|---|---|
| `0x163a9b0` | `acu_anim_exit_state_pop_ledge` | `acu_anim_exit_stack_pop_f050` | yes |
| `0x163aa10` | `acu_anim_exit_state_pop_parkour` | `acu_anim_exit_stack_pop_f060` | yes |
| `0x163aa70` | `acu_anim_exit_state_pop_swim` | `acu_anim_exit_stack_pop_f058` | yes |
| `0x1732490` | `acu_anim_exit_state_pop_ride` | `acu_anim_exit_stack_pop_f070` | yes |

Confidence `observed` (the body is read instruction by instruction, O5). Old names are preserved as
`symbol` alias rows, so `WHERE alias LIKE 'acu_anim_exit_state_pop_%'` still resolves a historical
name. `role` is now `stack_pop` for all four.

**(e) This resolves ACU-RE-0051 U1: the pop path is shared.** Yes - `0x163a9b0` alone serves six
named dispatchers; the family is one template instantiated six times, and seven of the twelve
dispatchers in O6 use `0x163a9b0` or `0x1732490`, which are the two multi-context bodies (six on
`0x163a9b0` - lockpick, ledge, haystack, wall/slope, ride-melee, locomotion - and one on
`0x1732490`, ride).

**(f) ACU-RE-0051's "pop helper passed an index" reading is corrected.** The body takes **no**
index. It reads only `rcx`, and it **does** return a value (O5). A targeted read of the two lockpick
sites (`0x168cf60`, `0x168cfd0`) is still owed to say what the `N` in the dispatcher's case bodies
belongs to; **inference (I1): the `N` is an argument of the preceding status/notify call, and the
four helpers are selected at compile time by which body is called, not at run time by index.**

#### O4 - One object, six exit-state stacks (inference from O3c)

**Inference (I2).** Since the six pairs tile one region of a single object, the object carries
**six** 16-byte-element stacks - one per movement-context family - and each dispatcher is bound at
compile time to its own member. That is why an "index" never appears: the index is the field offset,
baked into the instruction. It also explains why the pairs start at `+0x38` rather than `+0x00`:
the object's head (up to `+0x38`) is shared state. The rewrite should model this as
`struct ExitStacks { ...; Stack<ExitEntry> s38, s50, s58, s60, s68, s70; }` with 16-byte entries,
not as one global stack indexed by context.

Not proven: that all six are reached on the same object instance. The evidence is the contiguous
offsets and the identical 0x0A gap; a read of one dispatcher's `rcx` origin would settle it.

#### O5 - What the body actually does, instruction by instruction

`0x163a9b0`, 95 bytes (`f3 c3` = `rep ret`), with `P` = the pointer disp and `C` = the count disp:

```asm
movzx eax, word [rcx+C]      ; count
mov   r9, rcx                ; keep the object
test  eax, eax
jz    empty                  ; empty: eax = 0, return
movzx r10d, word [rcx+C]     ; count again (bounds idiom)
lea   edx, [rax-1]           ; count-1
lea   eax, [rdx+1]           ; count
cmp   eax, r10d
jz    short ok
mov   r8, [rcx+P]            ; base pointer
lea   eax, [r10-1]           ; i = count-1
shl   eax, 4                 ; i*16
shl   edx, 4                 ; (count-1)*16   (== eax; the compiler emits a self-copy)
mov   ecx, eax
mov   rax, [rax+r8]          ; copy entry[count-1].qword0 to itself
mov   [rdx+r8], rax
mov   rax, [rcx+r8+8]
mov   [rdx+r8+8], rax
mov   rax, [r9+P]
xor   edx, edx
mov   rcx, r10
add   rcx, rcx               ; count*2
mov   [rax+rcx*8-0x10], dx   ; entry[count-1].id (u16) = 0
mov   [rax+rcx*8-8], rdx     ; entry[count-1].qword8 = 0
mov   eax, 0xFFFF
add   word [r9+C], 0xFFFF    ; --count
rep ret
```

Corrections to the earlier prose: the decrement is `add word[..], 0xFFFF`, not `sub` (equivalent,
but quote the instruction); the 16-byte "copy" is a **self-copy** of the last element (the compiler
emitted it from a checked back-fill that degenerated), so the only real effect is the two zero
stores plus the count decrement; the function returns `u16` - `0xFFFF` after a pop, `0` when empty -
so "returns void" is wrong.

#### O6 - The exit-state dispatch family, now complete enough to state

Twelve dispatchers, each a `switch` on a `u16` state id, each with `Exit_*` literals, each bound to
one of the six stacks. `cases` is the recorded case/state count; `sites` is the pop-site census
measured here (they agree for eight of twelve; parkour 68 vs 4, ride 48 vs 52, swim 37 vs 3 and
airborne 19 vs 3 disagree, because several switch cases share one entry, so the count is not a state
count).

| context | RVA | size | callers | cases (recorded) | body | sites |
|---|---|---|---|---|---|---|
| parkour | `0x168d330` | 1492 | 98 | 68 (ACU-RE-0049) | `+0x60` | 4 |
| ride | `0x1372280` | 1980 | 76 | 48 (ACU-RE-0049) | `+0x70` | 52 (48 ride + 4 name-map) |
| ride-action | `0x1372db0` | 548 | 52 | 30 (ACU-RE-0051) | `+0x38` | 30 |
| swim | `0x168dcc0` | 860 | 68 | 37 (ACU-RE-0049) | `+0x58` | 3 |
| ledge | `0x18f3810` | 937 | 53 | 32 (ACU-RE-0049) | `+0x50` | 32 |
| lockpick | `0x168cf20` | 912 | 42 | 31 (ACU-RE-0051) | `+0x50` | 31 |
| haystack | `0x17246c0` | 862 | 24 | 29 (ACU-RE-0051) | `+0x50` | 29 |
| locomotion | `0x1723de0` | 575 | 24 | 17 (this batch) | `+0x50` | 17 |
| wall / slope | `0x168e0b0` | 712 | 17 | 20 (this batch) | `+0x50` | 20 |
| airborne | `0x18c8cf0` | 539 | 26 | 19 (this batch) | `+0x58` | 3 |
| ride / melee | `0x168da20` | 587 | 15 | 18 (this batch) | `+0x50` | 18 |
| gameflow | `0x1e78f70` | 378 | 33 | 20 (this batch) | `+0x38` | 20 |

Common shape (observation across the twelve, plus the reader's decompiles **[reader]**):

- `switch (u16 state)`: handled cases **return `0xFFFF`** (exactly the pop body's success value);
  unhandled cases return `state - 1`.
- The pop is reached as a **tail jump** in the majority of cases: 184 of `0x163a9b0`'s 195 sites and
  44 of `0x1732490`'s 52 are `E9`; `0x131b2d0` has **no** direct `E8` call at all - all 50 sites are
  `E9`. `0x163aa70`, `0x163aa10` and `0x16e2e60` are reached by plain `E8` only.
- The "enter" case releases the owned action object at `self+16` / `self+32` through vtable
  `*0x145223768 + 40` **[reader]**.
- The family is **generated code**: one template, distinguished only by the stack member and the
  literal table. Treat it as one code generator, not twelve hand-written switches.

#### O7 - The two bodies that were missing from both earlier accounts

Two of the six were unknown to ACU-RE-0050 and ACU-RE-0051:

- **`0x131b2d0`** (`+0x38`/`+0x42`) - the body that **both** ride-action (30 sites) and gameflow
  (20 sites) jump to, and it is **not a defined function in the IDB**: no function start covers it
  (the next function start is `0x131b330`, `0x60` above; the previous function ends at `0x131b2ce`,
  so the 95-byte body fills a 96-byte gap exactly). It is unanalysed code in a gap, the same class of
  defect ACU-RE-0052 described for `lea`-only targets. This reconciles ACU-RE-0051 O2, which
  described the pop as base `[obj+0x38]`, count at `[obj+0x42]` - i.e. it was reading **this** body,
  while ACU-RE-0050 was reading the `+0x50` family. The two findings were never about the same
  function.
- **`0x16e2e60`** (`+0x68`/`+0x72`) - 5 sites from one unnamed function `0x1724070`. Whose stack it
  is is unknown.

**Action item (A1).** define `0x131b2d0`; `0x16e2e60` already has an unnamed function row (95 B) and
needs only a name. Name them `acu_anim_exit_stack_pop_f038` and `acu_anim_exit_stack_pop_f068` in a
later batch (not named here - `0x16e2e60` carries no registry name today, and this batch's scope was
the four renames).

#### O8 - `acu_engine_register_modules` `0x24c36f0`: 29 registration steps, not a process initialiser

1,799 B, **0 string literals**, `n_callers = 1`. Measured callee census: **35 distinct callees,
106 call sites**, of which:

```
0x26f3760  x22   create-or-find (89 B, 10,068 callers)
0x26d9a10  x22   resolve/find   (31 B,  9,859 callers)
0xd50f50   x30   the step walker sub_D50F50(context, step_id, id, id, 0, ...)  (183 B, 1,696 callers)
32 others  x1    one distinct single-call callee each
```

Three of the 32 are already named: `acu_settings_register_defaults` `0x24a66c0` (24,926 B),
`acu_ulc_catalog_init` `0x252caf0`, `acu_online_register_actions_and_rewards` `0x2532680`. One more
is a 5-byte thunk (`acu_thunk_to_0257ab80` `0x257af30`). The other 28 are unnamed.

Shape **[reader]**: 29 recorded steps, each walking the table via `0xd50f50`; 22 of them
create-or-find a module object (`0x26f3760(a1, a2, 8, <size>, 0x45226008, a6)` then `0x26d9a10` to
resolve, then `if (v) <module registrar>(...)`), 7 are helper-only steps with no module object.
Module sizes, in step order: 424, 312, 448, 368, 248, 424, 456, 248, 320, 440, 848, 352, 272, 368,
312, 248, 976, 2248, 1416, 72, 256, then a final type-4 / 40-byte object. Type argument 8 for every
module, 4 once. The unnamed registrars are object constructors over a common module base (vtable at
+0, secondary at +168, chained bases `0x249f330` / `0x249fb70` / `0x252b0d0` / `0x252b190`,
sub-objects at +176/+188/+200/+216, self-published into the singleton globals `qword_51C5FD0` /
`off_5137928` / `qword_51C6018`), spanning settings / ULC / online / stats.

**Reconciliation gap (recorded, not smoothed).** 22 create + 7 helper-only = 29 steps, but the byte
census finds **32** distinct single-call callees, not 29. Some steps therefore call more than one
distinct function, or a step's callee is shared. Resolving this needs the 30 `0xd50f50` step ids
read in order.

**Do not overclaim.** It takes `(a1, a2, a6)` and forwards them, it has exactly one caller, and it
is create-or-find - i.e. **re-entrant and per-context**. It is "a routine that runs 29 recorded
registration steps for a context", **not** "the process-wide initialiser". The caller is now known:

```
only call site: 0x24c4749, inside the 84-byte function 0x24c4740,
whose registry name is acu_fpt_03604f60::virtual_0x68
```

so the bootstrap is reached through **function-pointer table `0x3604f60`, slot `+0x68`** - a
polymorphic call, and the table's owner is unknown (U3).

#### O9 - The reported byte-write into code does not verify, and neither does the tag immediate

Two claims from the reader pass were checked against the dump and **both fail**:

1. **"writes a byte into code at `0x116bf1da`"** - `0x116bf1da` is **greater than the image size**
   `0x7825000` (126 MB), so it cannot be an address in this image at all. Scans of
   `0x24c36f0 .. +1799` for a RIP-relative reference resolving to `0x116bf1da`, `0x116bf1d` or
   `0x116bf1db` return **nothing**, and the 32-bit value occurs **nowhere** in the 126 MB image
   (0 hits; an 8-byte `mov` immediate would have matched too). Verdict: **not reproducible from
   this binary**. It is either a decompiler artifact or a transcription slip in the reader note.
   Recorded as **U1**, not as a property of the function. Nothing is claimed about it being a clean
   initialiser either way.
2. **"tag `0x45226008` on all 22 creates"** - the 4-byte value occurs **0 times** in the function's
   1,799 bytes (and 12 times in the whole image). A literal cannot be an argument of 22 calls
   without appearing in the body, so within this function the tag is **not** a 32-bit immediate; if
   it is used it is loaded from a global. The "copied into the created object at `+288` as
   `0x145226008`" reading is likewise unverified. Both are **[reader]** claims and are labelled so.

**Policy item (P1).** `0x24c36f0` is named but still `bucket='unknown'` (it has no strings, so
`rule.game_string_anchor` cannot fire). 18 name-carrying rows are in `unknown`, 5 of them from this
batch (the four pops and this one). Whether a read + named row should leave `unknown` - and into
which bucket - is an open decision; this batch does not change it.

#### O10 - The Club UI vtable hypothesis is falsified (so far)

ACU-RE-0052 I1/A1 hypothesised that `0x8bbde0` is a method of the class constructed at `0x8bced0`
(vftable `0x2ee6390`). All 54 qwords at `0x2ee6390` were read from the dump:

```
0x2ee6390  18 qwords: slots 0..16 real, slot 17 = 0
0x2ee6420  18 qwords: slots 18..34 real, slot 35 = 0
0x2ee64b0  18 qwords: slots 36..52 real, slot 53 = 0
0x8bbde0 present as 0x1408bbde0:  NO
```

So: **no slot equals `0x8bbde0`** - falsified for this table, and no `Class::virtual_0x` name may be
invented. The run is **three back-to-back 0x90-byte (18-qword) blocks**, each ending in a zero qword,
which sharpens ACU-RE-0052's hypothesis rather than replacing it:

- the three blocks are **the same interface three times**, not one table of 54 methods: slots
  1/19/37, 4/22/40, 6/24/42 and 8..16 / 26..34 / 44..52 are identical across blocks, while five
  slots per block (0, 2, 3, 5, 7) differ. That is three sub-objects of one menu class.
- **A zero qword here is an interface-entry gap, not a proven terminator.** The hand-off trap -
  "vtables are packed with no terminator" - still stands, and bounding a table by the first null
  would *still* be wrong: it would truncate this run at 17 slots. Both readings are needed: a null
  can be an end-of-interface gap, so a table boundary requires a second source.

#### O11 - Havok reflection U1 is settled: the first gap is 0x30, then 0x28

ACU-RE-0052 U1 could not reconcile 28 stores with a uniform 40-byte stride. Measured store
addresses: `0x526bb80`, `0x526bbb0`, `0x526bbd8`, `0x526bc00`, ... `0x526bfc0`.

```
0x526bbb0 - 0x526bb80            = 0x30   <- FIRST gap only (48 B)
all later steps                  = 0x28   <- uniform (40 B)
0x526bbb0 + 26*0x28              = 0x526bfc0  <- last store, inclusive
0x526bbb0 + 27*0x28              = 0x526bfe8
```

So: **28 descriptors**; `0x526bb80` is a singleton sitting 0x30 *below* the array proper at
`0x526bbb0`; 26 uniform 0x28 steps follow, ending at `0x526bfc0`. **ACU-RE-0052's arithmetic
(`+27*40 = 0x526bfb8`, from `0x526bb80`) was wrong** - it assumed a uniform grid starting at the
singleton. Corrected explicitly; the "does not reconcile" unknown is closed.

Names: the first three descriptors take **caller-supplied** names (`a2`); the remaining 25 take the
literal `"hknpWorldCinfo"`. The reader enumerated the 28 stores; the arithmetic above is verified
here, the store list is **[reader]**.

#### O12 - A bare 4-byte value **is** a plausible reference: the zero-caller rule needs a fourth check

ACU-RE-0052 A5 defined "no reference" as *no call xref, no `lea`, no stored 8-byte pointer; a bare
32-bit immediate does not count*. New evidence breaks that rule: bare 4-byte values equal to target
RVAs occur inside **data**:

```
0x233b1d0  <- 4-byte value at 0x54f3f64
0xf1ce00   <- 4-byte values at 0x380c848, 0x538f46c, 0x713b694
```

A 4-byte RVA entry inside a data table is a plausible reference in this binary - the engine stores
RVA tables (ACU-RE-0047 found 21,465 function-pointer tables; some of them are 4-byte, not 8-byte).
The rule is **too strict** and must distinguish:

- **(a)** a 4-byte immediate inside a **code** instruction (still not a reference - a comparison or a
  size constant);
- **(b)** a 4-byte entry inside a **table-like data region** (a plausible reference, and the row
  should not be called `unreferenced_anonymous`).

**No change to `dispose.py` in this batch** (A2). Recorded as an audit item so the instrument is not
changed and the numbers re-cut in the same pass as a naming batch.

#### O13 - New data oracles for the rewrite

These are the part of the batch that the Rust side can consume directly.

| item | RVA | what it gives |
|---|---|---|
| world-map descriptor | `0xf1ce00` | field names `mapId`, `center`, `rot`, `color`, `pos`, `icons`, `zones`, `districts`, `unfogged_subdistrict_ids`; activity colours `co_mis`, `th_mis`, `mm_mis` and `ar_col`/`ch_col`/`co_col`/`nc_col`; **80-byte records** via a `std::map` walk at `0x212c570` **[reader]** |
| Club competition page | `0x85a4a0` | `MY CLAN`, `ASSASSIN'S RANK`, `CLUB COMPETITION`, `Gold Division I..III` |
| Clans protocol dispatcher | `0x233b1d0` | `ClansProtocol::<Method>_V1` family, error `0x80010002` |
| session message builder | `0x2bf970` | 22 `*MSG_NetProtocol_ID` names, reached by `lea` at `0x385a07` from the `0x3857d0` protocol registry |
| graphic world-update registrar | `0x21a4a90` | `BeginGraphicWorldUpdate` .. `EndGraphicWorldUpdate`, ~20 tasks, each with its `Graphic::` twin |
| HTTP URI components | `0x286e580` | `Scheme`/`Netloc`/`Host`/`Port`/`Path`/`Username`/`Password`/`Query`/`Parms`/`Fragment`/`Leftover` (hypothesis) |
| HTTP request send | `0x2845890` | request dump format, `DELETE` (hypothesis) |

The world-map row is the one that matters most: it is the *descriptor format and the colour set* for
the world map, read out of the game rather than guessed, and it is the schema the rewrite's map
tooling should target.

#### O14 - Drift: 215,377 -> 215,381 (+4), cause unestablished

| quantity | batch 6 | now | delta |
|---|---|---|---|
| functions | 215,377 | **215,381** | **+4** |
| named (`name IS NOT NULL`) | 66,570 | **66,584** | +14 (this batch) |
| semantic | 96 | **110** | +14 |
| structural `acu_fpt_*` | 60,208 | 60,208 | 0 |
| thunk labels | 6,266 | 6,266 | 0 |
| unnamed | 148,807 | **148,797** | -10 |
| bucket `unknown` | 105,030 | **105,034** | **+4** |
| every other bucket | 7,793 / 60,208 / 33,102 / 6,280 / 2,823 / 78 / 60 / 3 | unchanged | 0 |
| **bucket sum** | 215,377 | **215,381** | +4 |

The +4 is IDA auto-analysis on save, the effect documented in ACU-RE-0043 O7, ACU-RE-0051 and
ACU-RE-0052 O4 - **no deliberate define was made in this batch**, and the +4 landed entirely in
`unknown`. `unnamed` falls by 10 because 14 rows gained names while 4 new rows arrived. The bucket
sum closes exactly on 215,381, which is what `coverage --check` is for.

`semantic` was re-derived, not assumed: `66,584 - 60,208 - 6,266 = 110`, and the same 110 is
reached by grouping the non-`fpt`/non-`thunk` names by bucket: `game 85 + library:havok 1 +
library:other 6 + unknown 18 = 110`. (The `unknown` 18 is the P1 population.)

#### O15 - Machinery lessons

- `apply_names.py` rewrites `rename-batch.txt` **even on `--dry-run`** (batch 5 M1, still unfixed).
  Use a scratch copy of the file when testing flags.
- Inline `py -3 -c "..."` with nested quotes is mangled by PowerShell - the shell strips the inner
  quotes and Python sees `select name from sqlite_master where type=table`. **Always write a temp
  script** (`$env:TEMP\*.py`) and run it; every query in this finding was run that way.
- `Get-Content` without `-Encoding UTF8` renders this repo's em dashes as `?` and silently corrupts
  a read. Pass `-Encoding UTF8` for every documentation read and write.
- The `string` table's host attribution is `host_rva`, and it under-reports: `0x24c36f0` has
  `n_strings = 0` (correct, it has none), but `0x233b1d0` has `n_strings = 23` while the index
  attributes only **3** strings to it. Never equate `n_strings` with the number of rows in `string`.
- The registry's `n_callers` counts distinct calling **functions**; `n_callers` agrees with a
  distinct-caller census for the four renamed rows (11 / 1 / 2 / 2). It does **not** count call
  sites: `0x163a9b0` has 11 callers and 195 sites.

### Inferences and alternatives

- **I1.** The `N` argument in the dispatchers' case bodies belongs to a preceding status/notify
  call, not to the pop: the pop body reads only `rcx` and returns `u16`. Pending a targeted read of
  `0x168cf20` at `0x168cf60` / `0x168cfd0`.
- **I2.** The six field pairs are six stacks in one object; each dispatcher is compile-time bound to
  its own member (O4). Alternative: six separate objects that happen to share a layout - rejected as
  less likely because the offsets tile one region contiguously and because a "layout twin" is what
  the generator already proves for the code.
- **I3.** `0x168da20` is a ride/melee dispatcher over one shared stack; the mixing of horse and
  combat literals is real, the *domain* is not established, hence `hypothesis`.
- **I4.** `0x24c36f0` is a per-context module bootstrap invoked once per context through vtable
  `0x3604f60+0x68`, not a global initialiser (its create-or-find and its forwarded `(a1,a2,a6)`
  both say so).

### Unknowns / incomplete coverage

- **U1.** The reported `MEMORY[0x116bf1da] = 0` write: **does not verify** (O9). Needs a re-read of
  the decompile, or the correct address, before it means anything.
- **U2.** Who calls `0x16e2e60`'s caller `0x1724070`, and which context that stack belongs to.
- **U3.** The owner of function-pointer table `0x3604f60`, i.e. who invokes the module bootstrap.
- **U4.** The 30 `0xd50f50` step ids and their order; without them the 32-vs-29 callee gap (O8) is
  open and the module-size list cannot be attached to module names.
- **U5.** Whether the two are unanalysed gap code or were folded into a neighbour: `0x131b2d0` is
  not covered by any function start; `0x16e2e60` has an unnamed row.
- **U6.** The `0x8bbde0` owner: falsified against `0x2ee6390`, but it may belong to some *other*
  table - the check so far is one table, not a search of all 21,465.
- **U7.** The two HTTP rows are `hypothesis`; their bodies were never read.

### Independent comparison / falsification test

Each claim above was tested against a second, independent artefact where one exists:

| claim | test | result |
|---|---|---|
| four bodies differ in exactly 5 bytes | byte diff of 95 B, dump-side | confirmed: offsets 0x03/0x0f/0x1e/0x40/0x5c |
| "the four" are the whole family | signature search over all `.text` | **falsified**: 6 instances |
| surnames are context-specific | caller census over 11 + 2 + 1 + 2 callers | **falsified** for f050/f058/f070; unproven for f060 |
| `0x8bbde0` is a slot of `0x2ee6390` | read all 54 qwords | **falsified** |
| Havok 40 B stride from `0x526bb80` | measured first gap and last store | **falsified**: first gap 0x30, then 0x28 |
| pop takes an index | instruction decode | **falsified**: reads only `rcx` |
| `0x116bf1da` byte write | address range + RIP-relative + LE32 scan | **not reproducible** |
| tag `0x45226008` on 22 creates | LE32 count in the body | **0 occurrences** - not an immediate |
| `n_callers` for the four | distinct-caller census | confirmed 11 / 1 / 2 / 2 |
| registry ingest is complete | `coverage --check` | PASS, 215,381 both sides |

### Reproduction steps

```
py -3 tools/symbols/coverage.py --check
Get-FileHash -Algorithm SHA256 local/symbols/functions.jsonl   # 5DD05F7F..CE817
Get-FileHash -Algorithm SHA256 E:\acu-census\ACU_census.i64        # 99D3FD19..937947E5 (census copy)
py -3 tools/asset_query.py sql "SELECT rva,name,confidence FROM function WHERE rva>=23308720 AND rva<=24323216"
```

Body checks (any Python 3): `d = open('local/dump/ACU_dump.raw','rb').read()`; compare
`d[0x163a9b0:0x163a9b0+95]` against `d[0x163aa10:+95]` etc.; find instances with
`d.find(bytes.fromhex('0fb741'))` filtered on the following bytes; enumerate pop sites by scanning
for `E8`/`E9` and computing `site+5+int32`; read `struct.unpack_from('<54Q', d, 0x2ee6390)` and
subtract `0x140000000`.

### Implementation implications and finding-linked constants

- **Exit-state stacks.** One object, six stacks, 16-byte entries, `u16` count at pointer+0x0A.
  Constants: member offsets `0x38, 0x50, 0x58, 0x60, 0x68, 0x70`; count offsets `0x42, 0x5a, 0x62,
  0x6a, 0x72, 0x7a`; entry size 16; popped element zeroed at +0 and +8..+15; success value `0xFFFF`;
  empty value `0`.
- **Six context bodies, not an index.** `f038, f050, f058, f060, f068, f070`.
- **Twelve dispatchers** (O6) with their RVAs - the rewrite can treat them as one generated family
  and drive the same state machine from the four-anim-state corpus already extracted in ACU-RE-0044.
- **Module bootstrap.** `0x24c36f0`, reached via `0x3604f60+0x68`; 29 steps; module sizes listed in
  O8 (recorded, not yet bound to names).
- **World map.** `0xf1ce00` descriptor fields + 80-byte record stride + the four activity colours -
  the schema for the rewrite's map.
- **Havok.** `0x526bb80` singleton + 27 descriptors from `0x526bbb0` at 0x28, ending `0x526bfc0`.
- **Audit.** A 4-byte table entry can be a reference (O12).

### Coverage after batch 7

```
functions 215,381   named 66,584 (30.9 %)   unnamed 148,797
  semantic 110 + structural 60,208 + thunk 6,266
  unknown 105,034   fptr_table_member 60,208   unreferenced_anonymous 33,102
  game 7,793   thunk 6,280   not_a_function 2,823
  library:other 78   library:havok 60   import_stub 3
IDB census copy sha256 99D3FD197BCEF5C898BFC4189BE15753B2CD38F0F8B81C793503A424937947E5
functions.jsonl sha256 5DD05F7F7572E05A6341BFD21F19BAE048F9812AAFF295F397481D8E6DDCE817
```

`coverage --check` PASS (215,381 / 105,034 / bucket NULL 0 / confidence NULL 0). `unknown` moved
only by drift (+4).

The batch writes **18 registry rows**: the 14 first-time names of O1 and the 4 renames of O3. Only
the 14 are new name-carrying rows, so `named` and `semantic` each grow by exactly **+14**
(66,570 -> 66,584 and 96 -> 110); the four renames change no count, because those rows already
carried a name. `66,584 = 110 + 60,208 + 6,266` closes exactly.

### Open action items

- **A1.** Define `0x131b2d0`; `0x16e2e60` already has a row (95 B, unnamed) and needs only a name.
  Then name them `f038` / `f068`.
- **A2.** Extend the zero-caller audit: separate a 4-byte code immediate from a 4-byte table entry
  (O12). Do not edit `dispose.py` until the audit is re-cut in one pass.
- **A3.** Read `0x168cf20` at `0x168cf60` to settle I1 (what the `N` belongs to).
- **A4.** Read the 30 `0xd50f50` step ids to bind the module sizes and close U4.
- **A5.** Search the remaining 21,465 tables for `0x8bbde0` before declaring the ownership question
  closed (U6).
- **A6.** Decide P1: whether a read + named row leaves the `unknown` bucket.
- **A7.** Re-read the `0x116bf1da` note (U1) - either the address or the claim is wrong.
