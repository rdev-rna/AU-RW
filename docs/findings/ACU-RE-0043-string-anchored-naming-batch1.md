# ACU-RE-0043 — String-anchored naming: shader techniques, animation states, net messages, libcurl

Date 2026-10-25 / investigator: two read-only agents + orchestrator review / related task: P1
(§7.2 rank 2, §7.3 string grouping)
State: **observed** — every name is backed by literals the function itself references and a
structural fact; two are behaviour-form because no literal names their owner

## Provenance

**Binary.** `ACU.exe` 30,907,608 B, SHA-256
`748ABDC6456397FE7D8080F975F2A5ED3123BCE548E7BF1C68B23F47E8B27E40`; runtime image
`local/dump/ACU_dump.raw`; IDB `local/dump/ACU_dump_raw.i64` (sha256 at this snapshot
`871d5612fab2ae61f6d2d80db3854287ac1bfd3316e47d329d8d164a7812dfd5`), IDA 9.3.26.0213.

**Snapshot.** `functions.jsonl` sha256 `0a028255126b0844944391479bf21c3fd68a38e47edffc4c663e6bb013e66513`,
**215,312** functions. Two exports from this same saved DB were byte-identical, so the exporter is
deterministic for a fixed IDB; the count moves only when the DB is re-saved after analysis (see O7).

**Exact commands.**

```powershell
# per target, read-only
#   MCP: analyze_function(rva)  [+ decompile pages / analyze_batch for truncated bodies]
# proposals reviewed, then:
py -3 tools\symbols\apply_names.py --proposals local\symbols\name-proposals.jsonl --dry-run
py -3 tools\symbols\apply_names.py --proposals local\symbols\name-proposals.jsonl
# MCP: rename(dry_run) -> rename -> force_recompile(10) -> idb_save
```

`apply_names.py` rejects any proposal whose RVA is not an IDB function start, requires a
confidence in `{hypothesis,observed,corroborated,verified,implemented}`, and preserves the previous
name as a `symbol` alias.

## Result

### Observations

**O1 — Ten functions named, with the literals that justify each.**

| RVA | Name | W | Decisive evidence |
|---|---|---|---|
| `0x22f8420` | `acu_gfx_register_shader_techniques` | W7 | **799** shader-technique literals (`AnalyseHistogram`, `ZPrepass`, `VolumetricFog_ApplyWithMultisampleMSAA2x`, `ZoneRender_PassThrough`, `ClearSky`); 42,212 B, 4 blocks, cyclomatic complexity 1, 0 callers; a straight-line chain building `{size, bytecode blob, name}` entries indexed 0..181+ |
| `0x18975c0` | `acu_anim_exit_state_by_id` | W10 | **602** `Exit_<State>` literals (`Exit_HumanGround`, `Exit_TackleAlign`, `Exit_Idle` = case 6); `switch (a3)` on a `u16` at `0x18975fb`, case N → `v11=N; v12="Exit_..."`; 946 callers, 721 blocks |
| `0x1743320` | `acu_anim_character_map_exit_state_name` | W10 | 98 human exit-state literals (`Exit_HumanUpperBody`, `Exit_CrouchedIdleWeaponPose`, `Exit_PickPocket`), same switch shape, 79 callers |
| `0xcc8380` | `acu_anim_animal_map_exit_state_name` | W10 | 96 animal exit-state literals (`Exit_AnimalBehavior`, `Exit_QuadrupedAnimalNavigation`, `Exit_WaitForAirAssassination`), 96 callers |
| `0x69f200` | `acu_net_encode_message` | W14 | **171** `<Type>MSG_NetProtocol_ID` literals (`SwitchToBoneTransformMSG_NetProtocol_ID`, `SheathWeaponMSG_NetProtocol_ID`); 60,464 B, 951 callees, 1,299 blocks; one branch per message type, fields packed at fixed offsets |
| `0x28f1d90` | `acu_protocol_userstorage_dispatch_message` | W14 | 65 `UserStorageProtocol::<Method>_V1` literals tried in turn, each dispatched to a distinct handler |
| `0x1d63bb0` | `acu_task_register_frame_graph` | W3 | 88 literals pairing a function pointer with a node name (`Ai::UpdateCharacterActionSet`, `UpdateActionAfterCameraGather`, `UpdateActionWorldIsPausedBranch`), then `sub_29984D0` registers it |
| `0x2a3f4f0` | `acu_profile_build_scope_name_table` | W3 | 89 straight-line calls appending `{string, ARGB colour}` (`Physics 2012`, `BuildJacobians`, `hkaQuantizedSampleAndCombineJob`) into an array at `a4+16`, count at `a4+24` |
| `0x2c09a20` | `curl_easy_strerror` | — | 81 verbatim libcurl `CURLcode` strings returned by a switch: `No error` (0), `Unsupported protocol` (1), `Failed initialization` (2), … `Access denied to remote resource` (10) |
| `0x2c189c0` | `Curl_http` | — | libcurl request builder: method tokens `GET/POST/HEAD/PUT`, `User-Agent:`, `Referer: %s`, `Cookie:`, `Accept-Encoding: %s`; 329 blocks, cc 210 |

**O2 — The literals are enumerable data sets, not just name anchors.** 799 shader techniques, 602
animation exit states, 171 network message types, 65 user-storage methods. Each is a candidate
schema for the rewrite's own tables (W7 technique keys, W10 state names, W14 message ids) and each
is extractable from `strings.jsonl` by host function with no further decompilation.

**O3 — The animation switch is the central state lookup.** 946 static callers for
`acu_anim_exit_state_by_id` make it the most-called function named so far; the character/animal
name maps are its per-family variants. W10 should start here, not from the clip codec.

**O4 — libcurl is statically linked and in-process.** `curl_easy_strerror` returns libcurl's exact
81 error strings, and `Curl_http` builds HTTP requests, so the HTTP client is inside `ACU.exe`
(not a DLL import — the PE import list has no `libcurl.dll`, ACU-RE-0041). That is a W14 boundary
fact: the rewrite would have to *implement* HTTP itself, and the strings tell us the exact
CURLcode set to expect.

**O5 — Two names are behaviour-form on purpose.** `acu_task_register_frame_graph`,
`acu_profile_build_scope_name_table`, `acu_anim_*` and `acu_net_encode_message` name what the
function does, because no literal names its owner. §7.7 reserves the class form for proven
classes; inventing `Engine::TaskGraph::Add` from a node name would have been a guess.

**O6 — One name's spelling is external.** `Curl_http` is libcurl's own symbol name, inferred from
public libcurl source plus a verbatim literal set; the binary has no symbol table for it. Marked
`corroborated`, and the evidence says so explicitly.

**O7 — Census methodology, now pinned.** Two exports from the *same* saved DB are byte-identical
(`0a0282...6513`, 215,312 functions). The function list moved 215,247 → 215,252 → 215,312 across
this session: one deliberate `.pdata` define (`0x4880`) plus IDA re-analysis that the define
triggered on later opens. Therefore:

* the exporter is deterministic — a count difference always means the **DB** changed;
* every census must be quoted with its DB sha256 (here `871d5612...`) and re-measured after each
  `idb_save`; carrying a number across saves is invalid.

### Inferences and alternatives

- **I1.** The 602-case switch at `0x18975c0` is a name lookup for an exit-state id, not the state
  machine itself (it maps id → name → `sub_17C7150`). The machine is elsewhere; the 946 callers
  suggest the mapping is used for logging and for state transitions alike.
- **I2.** `acu_gfx_register_shader_techniques` builds a table of `{size, bytecode, name}` at
  startup (0 callers, cc 1). *Alternative:* it is a static initialiser for a variant list built by
  a macro, which is the same thing for our purposes; either way it is the technique registry W7
  needs.
- **I3.** `acu_net_encode_message` is the *encoder* (packing fields at fixed offsets) rather than a
  dispatcher, because each branch allocates a buffer and writes at offsets before returning.

### Unknowns / incomplete coverage

- Whether `LABEL_718` in `0x18975c0` returns or registers the resolved state (the tail was not
  read); the same for the two name maps' shared tail.
- The shader table's `bytecode blob` contents (W7's next step: 799 techniques × blob).
- Which class owns the frame-graph struct at `a4` (`acu_task_register_frame_graph`), and the
  meaning of the constant passed to `sub_276E0C0`.
- `0x2c189c0`: only 10 of its 75 literals were listed by the analysis call.

### Independent comparison / falsification tests

1. Each name was checked against the census: the RVA must be a function start (10/10), and
   `apply_names.py` rejects anything else.
2. `curl_easy_strerror`'s libcurl identity rests on 81 exact error strings matching libcurl's
   public `CURLcode` table — an independent, checkable artefact rather than a guess.
3. The census determinism claim (O7) was tested by exporting twice from one DB and comparing
   SHA-256, not assumed.

### Reproduction steps

`local/symbols/proposals-A.jsonl` and `proposals-B.jsonl` (agent output) were merged into
`local/symbols/name-proposals.jsonl` with subsystems from HANDOFF §6.2, then applied with
`apply_names.py` (dry-run first) and renamed in IDA. The buckets were re-derived with
`classify.py --apply --force`, which now also maps a recovered third-party name to
`library:other` via `rule.library.other_name`.

### Implementation implications and finding-linked constants

- W7: technique registry `0x22f8420`; 799 technique names are the rewrite's technique enum.
- W10: `acu_anim_exit_state_by_id` `0x18975c0` (602 states, 946 callers) is the animation entry
  point; character/animal maps `0x1743320` / `0xcc8380`.
- W14: message encoder `0x69f200` (171 message types), user-storage dispatcher `0x28f1d90` (65
  methods), libcurl `0x2c09a20` / `0x2c189c0`.
- W3: frame-graph registration `0x1d63bb0`, profiler scope table `0x2a3f4f0`.
- Bucket effect: `library:other` 74 → 76; `game` 7,796 → 7,794.
