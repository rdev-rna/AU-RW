# ACU-RE-0054 - Naming batch 8: MiniUPnP and zlib identified inside the string-anchored set, exit-state dispatch completed

Date 2026-10-26 / investigator: @medium (parallel readers + orchestrator review; every byte-level
claim below was re-derived in the writing pass from `local/dump/ACU_dump.raw`, and every count is a
registry query, not a hand count) / related task: W2 data compression, W10 animation, W11
player state, W12 AI and missions, W13 config and UI, W14 net and online services
State: **observed** 12, **corroborated** 2, **hypothesis** 2 (16 rows, O1). One **lead** changes how
the remaining backlog should be read: a measurable slice of the string-anchored `game` bucket is
third-party code rather than ACU code, on the literal evidence (O2, O3). One registry defect in the naming pipeline was found and
fixed (O8).

## Provenance

**Binary.** `ACU.exe` 30,907,608 B, SHA-256
`748ABDC6456397FE7D8080F975F2A5ED3123BCE548E7BF1C68B23F47E8B27E40`. Image base **`0x0`** in the
IDB, so every address in this finding is an RVA and equals the IDB VA. The runtime dump
`local/dump/ACU_dump.raw` (125,980,672 B, `image_size 0x7825000`) is a flat image with the PE
headers zeroed, so **RVA == file offset**; every byte check below is reproducible with
`struct.unpack_from` alone, without IDA.

**Databases.** IDB **census input copy** `E:\acu-census\ACU_census.i64`, 1,028,474,155 B, SHA-256
`5736B0D708393414977106FB4ABDF8265C3288277A391B1C322DFC57FDF26B38`, md5
`AD8F33CBC35390AFF07AB547C1F2E51E` (both re-hashed this session). Post-batch export
`local/symbols/functions.jsonl`, SHA-256
`AA0B9DCFCC6C5DF65A4A9356A78CEE9CE2D99CB4A6E309972D6B64CCEFDDDAEA`. Census snapshot **215,382**
functions. Registry `local/symbols/acu_symbols.sqlite`, proposals
`local/symbols/name-proposals-b8.jsonl`.

**Tool.** IDA Professional 9.3.26.0213 via MCP (IDAPython 3.14.6) for the reader pass: decompile,
xrefs, string literals. The decompiled corpus (`ACU - Decompiled/`) was **not** used for any claim
here. No archive bytes were read, so no archive identity applies.

**Writer-side verification.** Re-derived directly from `ACU_dump.raw` in this writing pass, and
therefore independent of the decompiler: the `0x16e2e60` prologue and its five differing bytes
against `0x163a9b0` (O5), the five `E8` call sites into `0x16e2e60` and the absence of any other
`E8` site image-wide (O5), the 14 `4c 8d 05` references to `0x6e6390` and the seven inside
`0x684000-0x6847ff` (O6), the single `E8` caller of `0x25be650` and the two of `0x25baa20` (O2),
and the contiguity of the 755-row OpenSSL run (O3). Claims that rest on the reader pass alone are
marked **[reader]**.

**Exact commands.**

```
py -3 tools/symbols/coverage.py --check
Get-FileHash -Algorithm SHA256 local/symbols/functions.jsonl
Get-FileHash -Algorithm SHA256 E:\acu-census\ACU_census.i64
Get-FileHash -Algorithm MD5    E:\acu-census\ACU_census.i64
```

Registry queries (all numbers below are query output):

```
SELECT COUNT(*) FROM function
SELECT COUNT(*) FROM function WHERE name IS NOT NULL
SELECT bucket,COUNT(*) FROM function GROUP BY bucket
SELECT COUNT(*) FROM function WHERE bucket='game' AND name IS NULL
SELECT COUNT(*) FROM function WHERE bucket='game' AND name IS NULL
  AND rva BETWEEN 0x2c00000 AND 0x2c9ffff
SELECT COUNT(*) FROM function WHERE bucket='game' AND name IS NULL
  AND rva BETWEEN 0x25b0000 AND 0x25bffff
SELECT rva,name,confidence,subsystem FROM function
  WHERE name IS NOT NULL AND name NOT LIKE 'acu\_fpt\_%' ESCAPE '\'
    AND name NOT LIKE 'acu\_thunk%' ESCAPE '\'
SELECT * FROM symbol WHERE finding_id='ACU-RE-0054'
```

`coverage --check` output for this snapshot, verbatim:

```
PASS functions: 215382 total, 105035 unclassified (bucket IS NULL: 0, 'unknown': 105035), 0 unnamed-without-reason
PASS strings: 90641 total, 0 without xref or flag
PASS type_ids: 484 total, 0 missing evidence
PASS ingest: functions.jsonl rows=215382 == registry rows=215382
```

Body scans (dump-side, RVA == file offset):

```
for target in (0x16e2e60, 0x25be650, 0x25baa20):
  scan d[0x1000:] for byte 0xE8 with target == i+5+int32(d[i+1:i+5])
for target in (0x6e6390,):
  scan for 4c 8d 05 <int32> with target == i+7+int32(d[i+3:i+7])
body diff: [d[0x16e2e60+i] != d[0x163a9b0+i] for i in range(95)]
```

## Result

### Observations

#### O1 - The sixteen rows

`W` is the workstream id in `function.subsystem`; `callers` is `n_callers` (distinct calling
functions, not call sites); size is `function.size` in bytes. Confidence is `function.confidence`.

| RVA | name | conf. | role | W | size | callers | decisive evidence |
|---|---|---|---|---|---|---|---|
| `0x25b9730` | `acu_upnp_add_port_mapping` | observed | UPnP IGD SOAP client, AddPortMapping | W14 | 625 | 1 | literal `..\..\..\..\..\..\OnlineCore\Extern\MiniUPnP\upnpcommands.c`; fills all nine `New*` SOAP arguments through `0x28fc1d8(...,16,9,...)`, description defaulting to the string `"libminiupnpc"`, and issues action `AddPortMapping` via `0x25b9230` into a 4096-byte reply buffer [reader] |
| `0x25b9b90` | `acu_upnp_get_port_mapping_entry` | observed | UPnP IGD SOAP client, GetGenericPortMappingEntry | W14 | 904 | 1 | same `upnpcommands.c` literal; stores `NewPortMappingIndex` then invokes `GetGenericPortMappingEntry` through `0x25b9230` and reads the seven `New*` results back out of the 4096-byte reply [reader] |
| `0x25ba890` | `acu_upnp_log_igd_data` | observed | IGD record dump through a label/formatter logger pair | W14 | 397 | 1 | 22 literals (`Dump of IGD Data :`, `  urlbase = '%s'`, primary/secondary WAN Connection Device, WAN IPv6 Firewall Control) emitted via `0x25b95c0` + `0x25b95e0`; four service blocks at `+772/+1284/+1796/+2308` servicetype, `+388/+900/+1412/+1924` controlURL, `+516/+1028/+1540/+2052` eventSubURL, `+644/+1156/+1668/+2180` SCPDURL, urlbase at `+128` [reader] |
| `0x25baa20` | `acu_http_read_response` | observed | HTTP response reader: status/header/body split | W14 | 1893 | 2 | carries the literal `miniwget.c`; splits `name:value` on `:`/CR/LF, `strcasecmp` on `content-length` then `strtol`, else `transfer-encoding` + `chunked` sets a flag, then a 2048-byte recv loop [reader] |
| `0x25be650` | `acu_zlib_inflate_stream` | observed | inflate engine (gzip/zlib decompressor) | W2 | 5790 | 1 | 20 zlib error literals (`unknown compression method`, `invalid window size`, `incorrect header check`, `invalid block type`, `invalid code lengths set`, `too many length or distance symbols`); state word at `st+0` with modes 4/5/6 copying gzip header bytes into `head+32/+40`, CRC over the 2-byte header, `memcpy` sliding-window copy [reader] |
| `0x168cd00` | `acu_anim_exit_state_pop_dispatch` | observed | generic exit-state dispatch over the shared exit stack | W10 | 487 | 23 | `switch(u16)` with 14 cases, every case calls `acu_anim_exit_stack_pop_f050` (`0x163a9b0`); case 1 additionally unlinks the object at `ctx+0x10` (`*ctx+0x10 = 0` after a vtable call at `+40`) [reader] |
| `0x1724070` | `acu_climb_exit_state_dispatch` | corroborated | climbing/ledge exit-state dispatch | W10 | 716 | 16 | literals `Exit_HumanClimbing`, `Exit_LedgeInteraction`, `Exit_PullUp`, `Exit_GrabOnGround`, `Exit_GrabOnGroundToLedge`, `Exit_PullUpToActor`, `Exit_PullUpToActorInteraction`, `Exit_PullDown`, `Exit_Restabilization`, `Exit_Release`, `Exit_ReboundTransition`, `Exit_Movement`; five `E8` sites into `0x16e2e60` (O5) |
| `0x6e6390` | `acu_net_apply_fight_message_fields` | corroborated | per-message field applier for the NetFightManager RFC family | W14 | 16545 | 0 | zero callers but 14 RIP-relative `lea r8` references (O6); formats one `*_RFC_*MSG_NetProtocol_ID` literal at `0x28f66c0`, resolves it to a type id at `0x26d10d0`, compares with the dword at message-object `+8`, then copies changed fields setting per-field dirty/shadow bytes; `a6` selects 1722962161 / -1864128589 (full vs delta) [reader, 2 % of body] |
| `0x2131200` | `acu_config_parse_file` | observed | text config-file loader and parser | W13 | 1632 | 1 | `Unable to load file "%s"` on open failure, 720-byte global block at `0x522b5c0` cleared, tokenizer `0x28ff484` with delimiter set ` =\t`, unit modifiers `G4_KB`/`G4_MB`/`G4_GB`, toggles `G4_ENABLE`/`G4_DISABLE`, errors `Parsing error at line %u` / `Unknown config name at line %u` [reader, 37 % of file] |
| `0x2062630` | `acu_ai_update_world_frame` | observed | AI per-frame update registration | W12 | 1462 | 1 | registers named scheduler tasks `Ai::UpdatePathManager`, `Ai::UpdatePerceptionManager`, `GroupManager::UpdateSingleThreaded`, `GroupManager::UpdateMultiThreaded`, brackets them with `AIGlobalBeginNode`/`AIGlobalEndNode`, installs callbacks at `ctx+0x2a8` and `ctx+0x2c0` [reader] |
| `0x8bb040` | `acu_ui_construct_club_create_screen` | observed | constructor of the Club/clan create screen | W13 | 2943 | 0 | vtable `0x2ee5a90` stored into `*a4`, base ctor `0x8c2070`, literals `CLAN NAME`, `CLAN TAG`, `CREATE`, `SAVE`, `OPEN VIRTUAL KEYBOARD`, `Please type your desired Club's Name`; the only reference to the entry point is an `E9` thunk at `0x8a4860` [reader] |
| `0xaa84a0` | `acu_net_pack_npc_state_messages` | observed | NPC-state message packer | W14 | 5319 | 0 | message-id chain per literal `BroadcastLocalData`, `RegisterPlayer`, `SetNpcHealthRatio`, `AddNpc`, `RemoveNpc`, `SetNpcStatusMSG_NetProtocol_ID`; matched message allocated at `0x1b69550` and 3-9 fields copied setting the `+72/+104/+136` changed bytes; reference is `lea r15,[...]` at `0xae6342` in an unanalysed region [reader, 44 % of body] |
| `0x3969e0` | `acu_net_bind_gcl_military_trap_message_slots` | observed | message-slot binder for the GCL military-trap family | W14 | 4116 | 1 | 19 stack records `{qword[2], u64 tag, handler ptr}` bound through vtable slots `*a3+56` and `*a3+64`; handlers for `_GcLMilitaryTrapNetData_NetProtocol_ID`, `AddHideSpot`, `AddSearchSpot`, `BeginSearchSpot`, `EndSearchSpot`, `TrapCompleted..._UNICAST` [reader] |
| `0x2845f80` | `acu_http_dump_response` | observed | debug dump/formatter for an HttpResponse object | W14 | 1073 | 1 | flat sequence of `sub_257c280(sink,out,literal,sink+16)` for `\n---- `, `HttpResponse`, ` [BEGIN] ----`, `Status code: `, the status dword at `a3+32` formatted by `0x2589ef0`, `Header`, `---- Request Body is Empty ----`, ` [END] ----` [reader, 53 % of file] |
| `0xf2acd0` | `acu_entity_get_state_label` | hypothesis | entity state-label getter | W11 | 642 | 1 | 40-line body read in full: only the literals `GodMode` and `None` occur in it, selected by a predicate chain `0xc17990`/`0x1e55230`/`0xcfbda0`; the other 18 attributed literals (`LeapOfFaith`, `Swimming`, `InCover`, `OnLadder`, `Sprint`, `Standing`) are not in the body, so ownership of the state vocabulary is **unproven** [reader] |
| `0xf53060` | `acu_mission_build_oom_state_name` | hypothesis | out-of-mission state name builder | W12 | 4643 | 0 | zero xrefs in the whole IDB; literal scan of the qword array at `*(a4+396)` bounded by the u16 count at `*(a4+406)`, building `"%s_OOM"` / `"AC%d"` / `"Out Of Mission"` names, with `HE09_M010_OOM`, `SQXX_OutOfMission_OOM`, `SQDLC`; sibling `acu_mission_validate_oom_flags` `0xf39e40` supports the family but not the direction [reader] |

Registry detail: `symbol` holds 16 rows for `ACU-RE-0054`, all `kind='alias'` recording the previous
`sub_*` name, and `named` grew 66,584 -> **66,600** with `semantic` 110 -> **126** (16 new
name-carrying rows, no renames). Split by confidence: **12 observed / 2 corroborated / 2
hypothesis**. Split by subsystem: W14 8, W10 2, W13 2, W12 2, W11 1, W2 1.

Data-quality note: 8 of the 16 rows carry a one-word registry `role` (`rpc-client`, `logger`,
`http-parser`, `decompressor`, `worker` x2, `getter` x2) instead of a description; the descriptive
role lives in this table. That is a registry cosmetic item, not an evidence problem.

#### O2 - Lead: part of the `game` bucket is third-party code

The tight `0x25b0000-0x25bffff` family is, on the literal evidence below, almost certainly **not
ACU code**: it reads as a bundled **MiniUPnP** stack plus a **zlib** inflate engine, compiled into
the same binary as the online layer. The identification rests on the build-tree path literals
(`…\OnlineCore\Extern\MiniUPnP\…`) and the SOAP action strings, not on an upstream source match
(see Inferences).

- `0x25b9230` (46 B, unnamed) is the shared SOAP-action issuer that the two `upnpcommands.c`
  clients call; `0x25b95c0` (17 B) and `0x25b95e0` (298 B) are a label/formatter logger pair that
  `0x25ba890` uses to dump an IGD record (urlbase plus four service blocks of
  servicetype/controlURL/eventSubURL/SCPDURL).
- `0x25baa20` is MiniUPnP's `miniwget.c` reader: `name:value` header split, `content-length` via
  `strtol`, `transfer-encoding: chunked` with a 2048-byte recv loop.
- `0x25b9730` fills all nine `New*` SOAP arguments (description defaults to `"libminiupnpc"`) and
  issues `AddPortMapping`; `0x25b9b90` issues `GetGenericPortMappingEntry` and reads the seven
  `New*` results back out of a 4096-byte reply.
- `0x25be650` is the inflate engine behind the HTTP client's growable-buffer driver `0x2593380`
  (372 B): zlib error literals, gzip header copy, CRC over the 2-byte header, window copy.

**No upstream symbol name was imported.** These are behaviour names (`acu_upnp_*`,
`acu_http_read_response`, `acu_zlib_inflate_stream`) recorded at `observed`, because matching the
bundled code against miniupnpc/zlib source was **not** proven. A follow-up could map them to
upstream names (miniupnpc is BSD-3, zlib is zlib-licensed; a source match would need a
function-by-function comparison, not a literal match), but nothing in this finding depends on it.

#### O3 - Measurement: how much of the string-anchored backlog is third-party

Of the **7,692** unnamed `bucket='game'` rows at this snapshot:

| Region | Likely owner | Rows | Share |
|---|---|---|---|
| `0x2c00000-0x2c9ffff` | OpenSSL / libcurl | **755** | 9.8 % |
| `0x25b0000-0x25bffff` | MiniUPnP + zlib | **22** | 0.3 % |
| **both** | third-party | **777** | **10.1 %** |

`777 / 7,692 = 10.10 %`. Both counts are `WHERE bucket='game' AND name IS NULL` queries over the
given RVA ranges, taken **after** this batch's names were applied (so the 22 and 755 exclude the
five rows named here). The 755 OpenSSL rows are one contiguous run - lowest `0x2c00260`, highest
`0x2c9ddf0`, and **no gap larger than `0x10000` between consecutive rows** - which is what makes a
wholesale disposition possible. The 22 remaining rows span `0x25b03e0-0x25bc130`.

Inference: roughly a tenth of the "string-anchored ACU code" backlog is a statically linked
dependency, and the disposer's string-anchor rule cannot tell the difference. Recommendation only
(**nothing was changed**): if the anchor rule is tightened, the 755-row contiguous block could be
dispositioned wholesale as `library:other` with one documented rule instead of 755 per-function
reads. The 22-row upnp block is too small for that and needs a case-by-case pass. Note also that
`bucket='game'` is itself a string-anchor label, not a claim of authorship - this finding is the
first measurement of how wrong that label can be.

#### O4 - Exit-state dispatch completed

`0x168cd00` is the last missing piece: a **14-case switch whose every case calls
`acu_anim_exit_stack_pop_f050`** (95 B, `0x163a9b0`, 11 callers). It is therefore the thin
dispatcher **above** the generic pop primitive, not a context-specific one, and it has **23
callers**. Case 1 additionally unlinks the object at `ctx+0x10`. `0x1724070` is
`acu_climb_exit_state_dispatch` (corroborated; the same pop shape through `0x16e2e60`).

The complete named family, with literal counts (`n_strings`, quoted as measured - the "state
counts" of earlier batches are literal counts, not decoded case counts):

| RVA | name | conf. | size | callers | literals | notes |
|---|---|---|---|---|---|---|
| `0x18975c0` | `acu_anim_exit_state_by_id` | observed | 14221 | 946 | 602 | the global 602-case map; the id space all dispatchers partition |
| `0x1372280` | `acu_ride_exit_state_dispatch` | observed | 1980 | 76 | 48 | horse/riding states |
| `0x1372db0` | `acu_ride_action_exit_state_dispatch` | corroborated | 548 | 52 | 30 | ride *actions*; distinct from `0x1372280` (ACU-RE-0051 U1) |
| `0x168cf20` | `acu_lockpick_exit_state_dispatch` | observed | 912 | 42 | 31 | lockpick |
| `0x168d330` | `acu_parkour_exit_state_dispatch` | observed | 1492 | 98 | 68 | parkour; largest context block |
| `0x168da20` | `acu_ride_melee_exit_state_dispatch` | hypothesis | 587 | 15 | 18 | mixed horse + melee literals; name is a guess |
| `0x168dcc0` | `acu_swim_exit_state_dispatch` | observed | 860 | 68 | 37 | swim |
| `0x168e0b0` | `acu_wall_slope_exit_state_dispatch` | corroborated | 712 | 17 | 20 | walling + slope |
| `0x1723de0` | `acu_locomotion_exit_state_dispatch` | corroborated | 575 | 24 | 17 | ground locomotion + object handling |
| `0x1724070` | `acu_climb_exit_state_dispatch` | corroborated | 716 | 16 | 15 | climbing/ledge; pops via `0x16e2e60` |
| `0x17246c0` | `acu_haystack_exit_state_dispatch` | observed | 862 | 24 | 29 | haystack/assassination |
| `0x18c8cf0` | `acu_airborne_exit_state_dispatch` | corroborated | 539 | 26 | 19 | air/glide/leap |
| `0x18f3810` | `acu_ledge_exit_state_dispatch` | observed | 937 | 53 | 32 | ledge |
| `0x1e78f70` | `acu_gameflow_exit_state_dispatch` | corroborated | 378 | 33 | 20 | gameflow |
| `0x168cd00` | `acu_anim_exit_state_pop_dispatch` | observed | 487 | 23 | 14 | **new**: the pop dispatcher above the six pop bodies |

Adjacent, not dispatchers: `acu_anim_character_map_exit_state_name` `0x1743320` (98 literals) and
`acu_anim_animal_map_exit_state_name` `0xcc8380` (96 literals) map ids to names; they are the
decoder for the same vocabulary.

Observation: the family is now 13 context dispatchers plus the global map plus one generic pop
dispatcher. **Inference:** the 13 contexts are 13 call sites of one generated template over the same
`switch`, with the context determined by which pop body is inlined - which is why six byte-identical
pop bodies exist instead of one indexed helper (ACU-RE-0053 O3).

#### O5 - `0x16e2e60`: verified, has a row, has exactly one caller, and needs a name

ACU-RE-0053 found six byte-identical 95-byte pop bodies and could name only the four in the
registry. The sixth, `0x16e2e60`, was verified directly this session:

- prologue `0f b7 41 72` = `movzx eax, word [rcx+0x72]` (**count at `rcx+0x72`**), then
  `4c 8b c9 85 c0 74 52 44 0f b7 51 72 ...` and at `+0x1b` `4c 8b 41 68` =
  `mov r8, [rcx+0x68]` (**array at `rcx+0x68`**), element stride 16 (`c1 e0 04` / `c1 e2 04`),
  and the decrement `66 41 01 41 72` = `add [r9+0x72], ax` with return `0x0000ffff`;
- byte diff against `acu_anim_exit_stack_pop_f050` `0x163a9b0`: **exactly five bytes**, at
  `+0x03`, `+0x0f`, `+0x5c` (`0x5a -> 0x72`) and `+0x1e`, `+0x40` (`0x50 -> 0x68`) - the same
  five-`disp8` signature ACU-RE-0053 described, confirming it is the `+0x68/+0x72` instance;
- **call site confirmed**: `0x1724070` contains five `E8` sites that resolve to `0x16e2e60`
  (`0x17240b5`, `0x1724150`, `0x17241e9`, `0x172424f`, `0x1724327`), and those are the **only**
  `E8` sites to that address in the whole image, matching the registry's `n_callers = 1` for the
  row and `acu_climb_exit_state_dispatch` being that one caller.

**Recorded:** `0x16e2e60` is the `+0x68/+0x72` instance, **already has a function row** (95 B,
`bucket='unknown'`, `confidence='hypothesis'`, `n_callers=1`), currently `canonical='sub_16E2E60'`
with `name IS NULL`. Name it in the next batch as **`acu_anim_exit_stack_pop_f068`**.
`0x131b2d0` (the `+0x38/+0x42` instance) still has **no function row** at all; its define is blocked
while the MCP session holds the IDB, so it stays an open item.

#### O6 - `0x6e6390`: a zero-caller function with fourteen `lea` references

`acu_net_apply_fight_message_fields` `0x6e6390`, 16,545 B, **0 callers**, is reached by **14
RIP-relative `lea r8` references** (`4c 8d 05 <rel32>`). Verified: 14 image-wide hits, seven of them
inside `0x684000-0x6847ff` at a `0x120` stride (`0x684137`, `0x684257`, `0x684377`, `0x684497`,
`0x6845b7`, `0x6846d7`, `0x6847f7`), i.e. one per generated wrapper in the analysed range
`0x6837d0-0x6847c0`. The byte sequence at `0x684137` is `4C 8D 05 52 22 06 00`
(`lea r8,[rip+0x62252]`) and resolves to `0x6e6390`.

Per-message shape: the function formats a `*_RFC_*MSG_NetProtocol_ID` literal through `0x28f66c0`
into a 160-byte buffer, resolves the name to a type id with `0x26d10d0`, compares that against the
id stored in the message object, and for the matching type copies changed fields, setting a dirty
byte and a shadow byte per field. An `a6` argument selects the full or delta variant
(1722962161 / -1864128589). The 21 literals at `0x2ec21a0-0x2ec2720` include seven `*_FULL`
variants, consistent with the two encodings.

**Honest coverage:** only **780 lines of declarations plus body lines 800-855 of 3,147** were read,
about **2 % of the body statements** (27 % of the file by line number, which overstates it because
the declaration block is large). The name is therefore **`corroborated`, not `observed`**: the
family literal, the type-id comparison and the dirty-byte copy are established; the *complete* field
set and the exact full/delta split are not.

#### O7 - Other finds

- `acu_config_parse_file` `0x2131200` (W13): the text config loader. `Unable to load file "%s"`,
  a 720-byte global block at `0x522b5c0` cleared before parsing, unit modifiers
  `G4_KB`/`G4_MB`/`G4_GB`, toggles `G4_ENABLE`/`G4_DISABLE`, and `Parsing error at line %u`. This is
  the write side of the 267-key settings registry found in ACU-RE-0046.
- `acu_ai_update_world_frame` `0x2062630` (W12): registers `Ai::UpdatePathManager`,
  `Ai::UpdatePerceptionManager`, `GroupManager::UpdateSingleThreaded`,
  `GroupManager::UpdateMultiThreaded`, brackets them with `AIGlobalBeginNode`/`AIGlobalEndNode`,
  installs callbacks at `ctx+0x2a8`/`ctx+0x2c0`.
- `acu_ui_construct_club_create_screen` `0x8bb040` (W13): constructor, vtable `0x2ee5a90`,
  `CLAN NAME`/`CLAN TAG`/`CREATE`/`SAVE`/`OPEN VIRTUAL KEYBOARD`. Reached only through an `E9`
  thunk, which is why it shows 0 callers.
- `acu_net_pack_npc_state_messages` `0xaa84a0` (W14): `lea r15` at `0xae6342`;
  `BroadcastLocalData`/`RegisterPlayer`/`SetNpcHealthRatio`/`AddNpc`.
- `acu_net_bind_gcl_military_trap_message_slots` `0x3969e0` (W14): 19 stack records, handlers for
  `_GcLMilitaryTrapNetData_NetProtocol_ID` and `AddHideSpot`/`AddSearchSpot`/`BeginSearchSpot`/
  `EndSearchSpot`.
- `acu_http_dump_response` `0x2845f80` (W14): the debug formatter for the HTTP client; it names the
  object's fields (status dword at `+32`, header block, body) which is what makes the HTTP object
  layout readable at all.
- `acu_entity_get_state_label` `0xf2acd0` (**hypothesis**) and `acu_mission_build_oom_state_name`
  `0xf53060` (**hypothesis**, 0 xrefs, sibling of `acu_mission_validate_oom_flags` `0xf39e40`):
  both kept at hypothesis deliberately. For `0xf2acd0` the reason is specific - the 40-line body
  references **only** `"GodMode"` and `"None"`, while the string census attributes 20 literals to
  it, so the state vocabulary is attributed by co-location, not by use. Absence of a literal in a
  body is **not** proof it is unused (the strings may be read through a table), which is exactly why
  the row stays hypothesis rather than observed or rejected.

#### O8 - Machinery lesson: `apply_names.py` writes the proposals' `subsystem` straight into the registry

Batch 8's readers wrote path-style subsystem values (`online/upnp`, `animation/exit-states`) into
their proposal files, while the house convention is W-ids. `apply_names.py` copies the proposal's
`subsystem` field into `function.subsystem` verbatim, so those values landed in the registry.
Normalising the DB by `UPDATE` was then **undone** by the next pipeline run, because the pipeline
re-applies the proposals file: the proposals are the source of truth, the DB is derived.

Fix adopted: **proposals must carry W-ids from the start.** The pre-normalisation proposals are
preserved as `local/symbols/name-proposals-b8.jsonl.pre-norm.bak` (12,627 B,
`"subsystem": "online/upnp"` etc.), the normalised file is `name-proposals-b8.jsonl` (12,478 B), and
after the final pipeline run `SELECT COUNT(*) FROM function WHERE subsystem LIKE '%/%'` returns
**0** - no path-style value remains anywhere in the registry. The 16 rows end at W14 8, W10 2,
W13 2, W12 2, W11 1, W2 1.

The W-id table used:

| W | Area |
|---|---|
| W1 | serialisation |
| W2 | archive/forge |
| W3 | world/streaming |
| W4 | cell contents |
| W5 | LOD/culling |
| W6 | mesh decode |
| W7 | materials/textures/shaders |
| W8 | collision/physics |
| W9 | fakes/impostors |
| W10 | animation/skeleton/IK/cloth/motion matching |
| W11 | player/input/camera/movement state machine |
| W12 | AI/navigation/crowd/missions/combat |
| W13 | audio/UI/video/save |
| W14 | online/services/DRM |

Four judgement calls, recorded because each is arguable:

1. **zlib inflate -> W2**, not W14. It is used by the online layer, but it is a general
   decompressor that the archive path could equally call (W2 is archive/forge, i.e. compression).
   If a second caller turns up outside HTTP, W2 is right; if it is HTTP-only, W14 would be better.
2. **config parser -> W13**, not W3. It loads a text settings file, which is save/config territory
   (W13), even though it runs during world boot.
3. **climb dispatcher -> W10**, not W11. It is animation exit-state code by construction (it drives
   the exit stack); W11 is the player movement state machine that *owns* the states.
4. **HTTP reader -> W14**, not W2, because the MiniUPnP client is online-services plumbing even
   though the decompression it triggers sits in W2.

Pre-existing gap reported, not fixed: **10 named rows have `subsystem IS NULL`** (all semantic, mostly
library names from earlier batches, plus one ACU behaviour name): `sqlite3Pragma` `0x27e2b00`,
`curl_easy_strerror` `0x2c09a20`, `acu_net_format_winsock_error_text` `0x2c09e30`, `Curl_http` `0x2c189c0`,
`Curl_http_readwrite_headers` `0x2c1b060`, `X509_print_ex` `0x2c20c50`, `Curl_http_connect`
`0x2c253a0`, `X509_verify_cert_error_string` `0x2c3adb0`, `OpenSSL_add_all_ciphers` `0x2c5f480`,
`r2i_pci` `0x2c92d60`. Semantic subsystem histogram at this snapshot: W14 29, W10 23, W3 19, W7 14,
W13 11, NULL 10, W12 7, W1 3, W8 3, W11 2, W6 2, W4 1, W5 1, W2 1 (= 126).

#### O9 - Drift

**215,381 -> 215,382** (+1) against ACU-RE-0053's snapshot; the increment is consistent with IDA
auto-analysis on open; no define was issued this batch, so it is not a deliberate one (the one
candidate, `0x131b2d0`, is blocked). `unknown` therefore moves 105,034 -> **105,035** by the same
+1 while the batch's 16 names are absorbed by the `game` bucket, which is why `bucket='game'` with
a name rises to 101 and `unknown` does not fall. The `.pdata` 1,982-start gap is unchanged and
unmeasured this batch.

### Inferences and alternatives

- The MiniUPnP/zlib cluster being *bundled* (rather than imported) follows from the absence of an
  import table in the dump (`get_import_module_qty() = 0`, ACU-RE-0040) plus the path literals
  containing `OnlineCore\Extern\MiniUPnP\...`, which is a build-tree path. Alternative: the code
  could be ACU's own UPnP implementation *named after* MiniUPnP; the `libminiupnpc` default string
  and the `miniwget.c`/`upnpcommands.c` filenames make that alternative unlikely but not
  falsified without a source comparison.
- `acu_http_read_response` being MiniUPnP's `miniwget` reader while the game's own HTTP client is
  libcurl (ACU-RE-0043) means **two** HTTP stacks are linked: curl for game traffic, miniwget for
  NAT traversal. That is what the code shows; why the UPnP path did not reuse curl is unknown.
- The 13 exit-state dispatchers being one generated template is an inference from identical pop
  shape and identical switch structure, supported by the five-byte body diffs.

### Unknowns / incomplete coverage

- `0x2593380`, the 372-byte growable-buffer driver that is the sole caller of the inflate engine,
  carries only the structural label `acu_fpt_0361a440::virtual_0x160` and **0 callers**. It is a
  vtable slot; the owning class is unknown.
- `0x25b9230` (SOAP issuer), `0x25b95c0`/`0x25b95e0` (logger pair) are unnamed and were not named
  here to keep the batch to the 16 rows; they are the obvious next three.
- Tail bands not read: `0x25be650` END/DONE band, `0x6e6390` 98 % of body, `0x2131200` 63 % of file,
  `0x2845f80` 47 % of file.
- Whether the game ever calls the UPnP path in normal play (single-player) is unmeasured.
- `0x131b2d0` still has no function row, so the six-body family is five rows plus one ghost.

### Independent comparison / falsification test

- ACU-RE-0053 could not name `0x16e2e60` because it lacked a caller *and* a row. This pass tests the
  claim from the other end: the bytes give the field offsets, and a dump-wide `E8` scan finds the
  caller. Both agree (`+0x68/+0x72`, one caller = `0x1724070`). Had the scan found zero callers, the
  `+0x68/+0x72` identification would still stand and only the caller claim would fail.
- The 755-row "contiguous block" claim is falsifiable by a gap search and survived: zero gaps
  greater than `0x10000`.
- The `apply_names` subsystem defect was proved by observation, not assumption: the `.bak` file
  still holds `online/upnp` while the live registry has `W14` and zero path-style values - the
  regression and the fix are both visible in artefacts on disk.

### Reproduction steps

1. `py -3 tools/symbols/coverage.py --check` - expect the four PASS lines quoted above.
2. `py -3` dump scan for `0x16e2e60`: read 95 bytes, compare with `0x163a9b0`, expect five
   differences at `+03,+0f,+1e,+40,+5c`; scan for `E8` into `0x16e2e60`, expect exactly five sites,
   all inside `0x1724070`.
3. `py -3` scan for `4c 8d 05` into `0x6e6390`: expect 14 image-wide, seven in
   `0x684000-0x6847ff`.
4. Registry: the `SELECT` block in Provenance reproduces every count in O1-O4, O8 and O9.

### Implementation implications and finding-linked constants

- The exit-state pop primitive is `u16`-returning over an object array at `rcx+0x68..0x7a`
  (six 16-byte-element stacks, `0xFFFF` = popped, `0` = empty). A rewrite needs one such stack per
  movement context, not one global stack.
- The HTTP object's status dword at `+32`, header block and body are named by
  `acu_http_dump_response` `0x2845f80`, so that function is the reference for the client object
  layout even though it is debug code.
- The UPnP/zlib cluster is a **dependency**, not gameplay: a rewrite should not reimplement it by
  reading this code, it should take miniupnpc/zlib from upstream.
- Config keys are parsed as int/float/bool with `G4_KB/MB/GB` suffixes and `G4_ENABLE/DISABLE`
  toggles - the parser `0x2131200` is the ground truth for the settings file the rewrite must read.

### Open items

1. Name `0x16e2e60` as `acu_anim_exit_stack_pop_f068` next batch (row exists, caller proven).
2. Define `0x131b2d0` (`_stack_pop_f038`) once the IDB is released; it has no row.
3. Decide whether to re-bucket the 755 contiguous OpenSSL rows as `library:other` wholesale, and
   record the tightened string-anchor rule if so.
4. The `dispose.py` four-check audit from ACU-RE-0053 remains open (separate a 4-byte code immediate
   from a 4-byte entry in a data table before editing).
5. 10 named rows still have `subsystem IS NULL` (O8).
6. Name the three unnamed UPnP support routines (`0x25b9230`, `0x25b95c0`, `0x25b95e0`) and the
   `0x2593380` driver if its owner can be established.

### State after batch 8

```
functions 215382   named 66600 (30.9 %)   unnamed 148782
  semantic 126 + structural 60208 + thunk 6266
  unknown 105035   fptr_table_member 60208   unreferenced_anonymous 33102
  game 7793 (7692 unnamed)   thunk 6,280 (6,266 named, 14 unnamed)   not_a_function 2823
  library:other 78   library:havok 60   import_stub 3
IDB census copy sha256 5736b0d708393414977106fb4abdf8265c3288277a391b1c322dfc57fdf26b38
IDB census copy md5    ad8f33cbc35390aff07ab547c1f2e51e   (1028474155 B)
functions.jsonl sha256 aa0b9dcfcc6c5df65a4a9356a78cee9ce2d99cb4a6e309972d6b64ccefdddaea
```

`coverage --check` PASS (215382 / 105035 / bucket NULL 0 / confidence NULL 0). Named rows by
confidence: observed 90, corroborated 28, hypothesis 8 (semantic only, `126` total).
