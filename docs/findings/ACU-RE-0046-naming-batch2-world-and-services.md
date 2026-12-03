# ACU-RE-0046 — Naming batch 2: the world task graph, trigger validation, net decode, settings, UI, audio

Date 2026-10-25 / investigator: two read-only agents + orchestrator review / related task: P1,
W3/W4/W13/W14 area seeding
State: **observed** (one row `hypothesis`)

## Provenance

**Binary.** `ACU.exe` 30,907,608 B, SHA-256
`748ABDC6456397FE7D8080F975F2A5ED3123BCE548E7BF1C68B23F47E8B27E40`; runtime image
`local/dump/ACU_dump.raw`; IDB `local/dump/ACU_dump_raw.i64` (sha256 at this snapshot
`70cc5f46c131ec80037124e7ec439bd17a9108c1cd6ffa5c45084ad38f9c3dce`), IDA 9.3.26.0213.

**Snapshot.** `functions.jsonl` sha256 `538460677a3419258218d6324e9bef65e5156da1b831e426190182d0da2ebcd0`,
**215,317** functions, 32 named. Drift: 215,312 -> 215,317 across this slice (analysis on open).

**Exact commands.** `apply_names.py --dry-run` then `apply_names.py`, then MCP `rename` (8/8),
`force_recompile` (8/8), `idb_save`, re-export, `ingest.py`, `classify.py --apply --force`.

## Result

### Observations

**O1 — Eight functions named, all behaviour-form (no literal names its owner).**

| RVA | Name | W | Size | Evidence |
|---|---|---|---|---|
| `0x1d60ec0` | `acu_world_build_task_graph` | W3 | **188 B** | calls twelve task declarators (`sub_1D66480`, `sub_1D5F630`, `sub_1D67120`, `sub_1D5E890`, `sub_1D66E00`, `sub_1D62880`, `sub_1D605B0`, `sub_1D67920`, `sub_1D60E20`, `sub_1D61F10`, `sub_1D61820`, `sub_1D61200`) then commits once through `acu_task_register_frame_graph`; single caller `sub_1D522C0` |
| `0x1d66480` | `acu_world_register_component_update_tasks` | W3 | 2,432 B | stores task bodies (`sub_1D6E0B0`, `sub_1AB9840`, `sub_1E407BC`) and names nodes `UpdateWorldComponentsSetup`/`Engine::UpdateWorldComponentsSetup`, `UpdateSingleThreadedWorldComponents`, `UpdateMultiThreadedWorldComponents`(+`SecondWave`), `ActivateDeactivateHRBulk` |
| `0x1d5f630` | `acu_world_register_skel_particle_tasks` | W3 | 3,964 B | names nodes `AfterSkelSetup`, `Anim::SkeletonPostUpdate`, `SkeletonPostUpdateCopyCat`, `SkeletonPostUpdateInteraction`, `WorldParticlesUpdateSetup`, `WorldParticlesUpdate` |
| `0x1ecf7b0` | `acu_trigger_validate_zone_definition` | W4 | 751 B | walks `ZoneEntities` (count `+114`, array `+104`) and target entities (`+48`/`+80`), rejecting missing `TriggerComponent` and `Plane` trigger zones; logs four specific messages; returns 0/1 |
| `0x71f090` | `acu_net_decode_netmessage` | W14 | 30,993 B | per branch: build the `*MSG_NetProtocol_ID` string, hash it (`sub_26D10D0`) and compare against the message id, then store a precomputed 32-bit id at `obj+8` and copy the payload with dirty flags (`+64/+72/+80`); 95 message literals, 725 callees |
| `0x24a66c0` | `acu_settings_register_defaults` | W14 | 24,926 B | repeated `name + SECTION + ordinal + default` registration via `sub_2494600` (`services::clanmanager::AutoUpdateNotificationsFrequency` / `CLANMANAGER` / 406 / 1200); **267 setting keys** |
| `0x1f74bf0` | `acu_ui_bind_localized_text` | W13 | 16,912 B | materialises a literal then stores it into a fixed struct field (`sub_4760` -> `sub_1CEF290(...,a4+308)`); **269 UI literals** (`Joining world of %d`, `Buy (Creed)`, `You have been kicked from the group`) |
| `0x2699050` | `acu_audio_decode_speech_frame` | W13 | 4,442 B | CELP-shaped: mode field tested (`==3`/`==1`), float coefficient tables `dword_3630610`/`dword_3630630` scaled into accumulators; `Invalid wideband mode ... corrupted stream?`, `No fixed codebook`, `No pitch prediction, what's wrong` |

**O2 — The frame task graph now has a root.** `acu_world_build_task_graph` is 188 bytes and does
nothing but call twelve declarators and commit them. With ACU-RE-0043's
`acu_task_register_frame_graph` and the two registrars above, the W3 entry chain is:
`sub_1D522C0 -> acu_world_build_task_graph -> 12 declarators -> acu_task_register_frame_graph ->
frame-graph nodes named "Engine::…"/"Anim::…"/"Ai::…"`.

**O3 — The net protocol now has both directions.** `acu_net_encode_message` (ACU-RE-0043,
171 message literals) and `acu_net_decode_netmessage` (95 literals) are separate functions, so the
protocol's wire format can be studied bidirectionally.

**O4 — Two more enumerable tables were found but not yet extracted:** 267 settings keys with
sections, ordinals and defaults (`0x24a66c0`), and 269 UI text entries (`0x1f74bf0`). Both are the
same shape as the shader table (a straight-line registration chain) and are the obvious next
extraction targets.

**O5 — Audio is a speech codec, not just a mixer.** The literals identify a CELP-family decoder with
wideband/narrowband modes. Codec identity is `hypothesis`: SILK/Opus was *not* proven; the
arithmetic and literals are consistent with CELP, nothing more.

### Inferences and alternatives

- **I1.** `acu_world_build_task_graph`'s twelve callees are the world's frame phases; listing them
  in call order gives the engine's per-frame ordering, which is the W3 deliverable.
- **I2.** `acu_settings_register_defaults` is the config schema: 267 keys with defaults means the
  rewrite can reproduce engine defaults rather than guessing them.
- **I3.** `acu_ui_bind_localized_text` writing into a const text table suggests the UI strings are
  baked per build (not loaded from localization files) — consistent with the 69k unreferenced
  strings in the census.

### Unknowns / incomplete coverage

- The twelve declarators' individual semantics (only three are named so far).
- The settings keys' value types and ranges beyond the sampled default.
- Codec identity/sample rate for `0x2699050`.
- Whether the UI text table is the complete UI surface or one of several.

### Independent comparison / falsification tests

1. Each name was validated against the census (RVA must be a function start) and applied through
   `apply_names.py`, which rejects non-starts.
2. `acu_world_build_task_graph` is corroborated by two independent facts: the declarator fan-out and
   the single commit call.
3. The audio row is deliberately `hypothesis`, and the finding says which part is inferred.

### Reproduction steps

`local/symbols/proposals-C.jsonl` and `proposals-D.jsonl` were merged into
`local/symbols/name-proposals.jsonl`, applied with `apply_names.py`, renamed in IDA, recompiled and
saved; the census was re-exported and re-ingested.

### Implementation implications and finding-linked constants

- W3 entry: `0x1d60ec0` -> `0x1d66480` / `0x1d5f630` / ten more -> `0x1d63bb0`
  (`acu_task_register_frame_graph`).
- W4: `0x1ecf7b0` documents the trigger/zone validation contract (`ZoneEntities` at `+104/+114`,
  targets at `+48/+80`, watches at `+138`).
- W14: encode `0x69f200`, decode `0x71f090`, settings `0x24a66c0`.
- W13: UI text `0x1f74bf0`, speech decode `0x2699050`.
