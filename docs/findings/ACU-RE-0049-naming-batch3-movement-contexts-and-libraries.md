# ACU-RE-0049 — Naming batch 3: four movement-context state dispatchers, the view task graph, and three embedded libraries

Date 2026-10-26 / investigator: four read-only agents + orchestrator review / related task: P1,
W5/W8/W10/W13/W14
State: **observed** (one row `hypothesis`; two library rows `corroborated`)

## Provenance

**Binary.** `ACU.exe` 30,907,608 B, SHA-256
`748ABDC6456397FE7D8080F975F2A5ED3123BCE548E7BF1C68B23F47E8B27E40`; runtime image
`local/dump/ACU_dump.raw`. IDB saved after the batch; census snapshot **215,343** functions
(`functions.jsonl` re-exported and re-ingested).

**Exact commands.** four read-only agents (`analyze_function`/`decompile` only) produced
`local/symbols/proposals-{E,F,G,H}.jsonl`; merged and applied with
`tools/symbols/apply_names.py` (dry-run, 20/20), then MCP `rename` 20/20, `force_recompile` 20/20,
`idb_save`, re-export, `ingest.py`, `dispose.py --apply`, `label_slots.py --apply`.

## Result

### Observations

**O1 — Twenty names, and five of them change the picture rather than just labelling one function.**

| RVA | Name | W | What it establishes |
|---|---|---|---|
| `0x168d330` | `acu_parkour_exit_state_dispatch` | W10 | 68 literals, 98 callers: `Exit_FreeRun`, `Exit_Pilotis`, `Exit_TreeFork*` |
| `0x1372280` | `acu_ride_exit_state_dispatch` | W10 | 48 literals, 76 callers: `Exit_QuadrupedGround`, `Exit_Rearing`, `Exit_CartNavigation` |
| `0x168dcc0` | `acu_swim_exit_state_dispatch` | W10 | 37 literals, 68 callers: `Exit_HumanSwim`, `Exit_DiveUnderFast`, `Exit_SurfaceStart` |
| `0x18f3810` | `acu_ledge_exit_state_dispatch` | W10 | 32 literals, 53 callers: `Exit_HumanLedge`, `Exit_PullDown`, `Exit_SwingVaultOnBeam` |
| `0x21a3e10` | `acu_view_register_graphic_tasks` | W5 | declares the per-view pass nodes: `Graphic::ReflectionLightsCulling`, `Graphic::VisualsCulling`, `ProjectorSetup`, `MinVisibilitySetup`, `QTVisualsCulling`, `SplitInit/SplitNodes/SplitEnd/SortA/SortB`, `ViewPreRender`/`ViewPostRender`, `UpdateSky`, `WorldComponentsGraphicTraversal` |
| `0x1d62880` | `acu_ai_register_update_tasks` | W3 | second of the twelve declarators; **its only caller is `acu_world_build_task_graph`**, confirming that dispatcher's role; declares `Ai::UpdateAISetup`, `Ai::UpdateAIGatherForMultiThread`, `PreFetchAnimationInfo`, `AssassinationSpotsGeneration` |
| `0x3857d0` | `acu_net_register_message_protocols` | W14 | 45 `*MSG_NetProtocol_ID` entries registered with per-message callback tables (not an encoder) |
| `0x26b9520` | `EResult::GetErrorName` | W14 | the default branch emits the self-identifying literal `EResult::GetErrorName() - Unknown Error`; ~67 result codes |
| `0xf55410` | `acu_telemetry_emit_game_options` | W13 | reports every user option by label: Brightness, Blood FX, X/Y sensitivity (×10), X/Y inverted, HUD presets, mini-map |
| `0x250f8f0` | `acu_telemetry_emit_matchmaking_session_stats` | W14 | session record fields: map, world, mission, party size, NAT, match id |
| `0x2b966a0` | `acu_physics_format_world_command` | W8 | Havok `hkpWorld` verb vocabulary as an opcode→text switch (`setBodyCollisionFilterInfo`, `rebuildBodyCollisionCaches`, ...) |
| `0x2a6d430` | `acu_physics_register_dynamic_tree_types` | W8 | 45 descriptor registrations, `hkcdDynamicTreeCodec18/32`, metric and storage variants |
| `0x2c20c50` | `X509_print_ex` | — | OpenSSL `t_x509.c`: `%2d Subject: %s`, `Serial Number: %ld (0x%lx)` |
| `0x2c92d60` | `r2i_pci` | — | OpenSSL `v3_pci.c`, own `__FILE__` literal |
| `0x2c3adb0` | `X509_verify_cert_error_string` | — | OpenSSL `x509_txt.c` error table |
| `0x2c5f480` | `OpenSSL_add_all_ciphers` | — | cipher/alias registrations (`DES-EDE3-CBC`, `AES-128-CBC`) |
| `0x2c1b060` | `Curl_http_readwrite_headers` | — | libcurl `http.c` header loop, `HTTP/1.0 proxy connection set to keep alive!` |
| `0x2c253a0` | `Curl_http_connect` | — | libcurl CONNECT tunnel, `Establish HTTP proxy tunnel to %s:%hu` |
| `0x27e2b00` | `sqlite3Pragma` | — | **SQLite** `pragma.c`, 12,650 B, 612 blocks, 395 cyclomatic; caller is the generated parser |
| `0x2c09e30` | `acu_net_format_winsock_error_text` | — | Winsock/`h_errno` code→text; library **not** identified (`hypothesis`) |

**O2 — The animation state space is partitioned by movement context.** ACU-RE-0043's 602-case
`acu_anim_exit_state_by_id` is the global map; these four are per-context dispatchers with the same
prototype `(…, int64, u16 id, void* rec)` and the same `switch (id) → "Exit_*" → per-family callee`
shape. Parkour 68, ride 48, swim 37, ledge 32 states. That is a decomposition the rewrite can use
directly: the state machine is not one flat enum, it is a family of context tables.

**O3 — The frame task graph's declarator list is now partly enumerated.** `acu_ai_register_update_tasks`
is called only by `acu_world_build_task_graph`, which is exactly what ACU-RE-0046 predicted for the
twelve declarators. Its node family is `Ai::*`, and `acu_view_register_graphic_tasks` is the
view-side counterpart (`Graphic::*`, `QT*`, `Split*`).

**O4 — Three third-party libraries are statically linked and now named.** OpenSSL (X509/ASN1/PEM
layer), libcurl (HTTP), SQLite (`sqlite3Pragma`). With ACU-RE-0043's `curl_easy_strerror` and
`Curl_http`, the binary contains at least: **SQLite** (likely save/profile storage), **libcurl**
(HTTP), **OpenSSL** (TLS), plus Havok and the engine. This matters for W13/W14 boundary work and for
licensing/porting decisions in the rewrite.

**O5 — `EResult::GetErrorName` is a data oracle.** Its switch enumerates ~67 result codes by name;
together with ACU-RE-0043's 171 message types that is the network error/result vocabulary.

### Inferences and alternatives

- **I1.** SQLite at `0x27e2b00` being real (`pragma.c`, 612 blocks, called from a generated parser)
  suggests the game keeps a local database; where it is used (save, telemetry cache, catalog) is
  open and is a W13 question.
- **I2.** The four context dispatchers share per-family callees (`sub_163AA10`, `sub_1732490`,
  `sub_163AA70`, `sub_163A9B0`), so the per-context *handlers* are the next layer; naming those four
  would complete the animation dispatch chain.
- **I3.** The telemetry emitters (O1) show the game reports player options and matchmaking state;
  they are a low-risk place to confirm field names by observing what a live session sends (P4-2).

### Unknowns / incomplete coverage

- `0x2c09e30`'s library: Winsock/`h_errno` text with no matching TU fingerprint.
- The four per-family animation callees and the per-context handler functions behind the dispatchers.
- OpenSSL's full extent (only the X509/cipher/ASN1 slice is named).
- Whether SQLite is used for save data or only for caches.

### Independent comparison / falsification tests

1. Every RVA was validated as an IDB function start by `apply_names.py` (20/20).
2. Library identities rest on verbatim source literals (`__FILE__` paths, exact error strings),
   not on similarity.
3. The declarator claim for `0x1d62880` was checked against the caller set (only
   `acu_world_build_task_graph`), not inferred from its literals alone.
4. `0x2c5f480` was left at `observed` because its alias payload does not match upstream `c_allc.c`
   byte-for-byte; the finding records that rather than rounding up.

### Reproduction steps

`proposals-{E,F,G,H}.jsonl` → `local/symbols/name-proposals.jsonl` (with the `EResult::GetErrorName`
override, since its own default branch spells the method) → `apply_names.py` → MCP `rename` →
`force_recompile` → `idb_save` → census re-export → `ingest.py` → `dispose.py` → `label_slots.py`.

### Implementation implications and finding-linked constants

- W10 dispatch table per movement context: `0x168d330` parkour, `0x1372280` ride, `0x168dcc0` swim,
  `0x18f3810` ledge; global map `0x18975c0` (602 states).
- W5 view pass list: `0x21a3e10` (culling/split/reflection/sky/traversal nodes).
- W3 declarators: `0x1d62880` (`Ai::*`) joins `0x1d66480` / `0x1d5f630` under
  `acu_world_build_task_graph`.
- W14: protocol registry `0x3857d0`, encoder `0x69f200`, decoder `0x71f090`, result names
  `EResult::GetErrorName`.
- Embedded libraries: OpenSSL (`0x2c20c50`, `0x2c92d60`, `0x2c3adb0`, `0x2c5f480`), libcurl
  (`0x2c1b060`, `0x2c253a0`), SQLite (`0x27e2b00`).
