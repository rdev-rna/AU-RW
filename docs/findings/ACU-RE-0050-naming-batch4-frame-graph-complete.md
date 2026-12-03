# ACU-RE-0050 — Naming batch 4: the twelve frame-graph declarators and the exit-state stack routine

Date 2026-10-26 / investigator: two read-only agents + orchestrator review / related task: W3
frame graph, W10 animation state
State: **observed** (one inference flagged: `0x1d61200`'s entry into the sequence)

## Provenance

**Binary.** `ACU.exe` 30,907,608 B, SHA-256
`748ABDC6456397FE7D8080F975F2A5ED3123BCE548E7BF1C68B23F47E8B27E40`; runtime image
`local/dump/ACU_dump.raw`. IDB saved after the batch; census snapshot **215,358** functions.

**Exact commands.** agents wrote `proposals-{I,J}.jsonl`; concatenated to
`local/symbols/name-proposals.jsonl`; `apply_names.py` (13/13) → MCP `rename` 13/13 →
`force_recompile` 13/13 → `idb_save` → census re-export → `ingest.py` → `classify.py --apply
--force` → `dispose.py` → `label_slots.py` → `label_thunks.py`.

## Result

### Observations

**O1 — The four "handlers" are one 95-byte routine, instantiated four times.**
Every one is byte-identical except for two displacements: a 16-byte-element array pointer
(`[ctx+0x50]`, `+0x58`, `+0x60`, `+0x70`) and a `u16` count stored 10 bytes after it. The effective
body is:

```c
if (count) { entry[count-1].id = 0; entry[count-1].qword8 = 0; --count; return 0xFFFF; }
return count;
```

That is a **pop** on a per-context exit-state stack. Named
`acu_anim_exit_state_pop_{parkour,ride,swim,ledge}` (`0x163aa10`, `0x1732490`, `0x163aa70`,
`0x163a9b0`).

> **Correction (ACU-RE-0053).** These four are byte-identical stack-pop primitives, and there
> are **six** of them, not four. The context surnames were inferred from the callers and are wrong
> for three of the four (`_f050`, `_f058`, `_f070`); unproven - not falsified - for `_f060`, whose
> single caller is parkour:
> `0x163a9b0` alone is reached by six named contexts (lockpick, ledge, haystack, wall/slope,
> ride/melee, locomotion) plus five unnamed functions. Renamed `acu_anim_exit_stack_pop_f050`
> (`0x163a9b0`), `_f060` (`0x163aa10`), `_f058` (`0x163aa70`), `_f070` (`0x1732490`), old names kept
> as `symbol` aliases; a sixth and seventh instance are `0x131b2d0` and `0x16e2e60`, candidates for
> `_f038`/`_f068` in a later batch (ACU-RE-0053 A1); neither carries a registry name today. "Stack
> slots `+0x50/+0x58/+0x60/+0x70`" should read **`rcx`-relative fields of one
> object**: `+0x38/+0x42`, `+0x50/+0x5A`, `+0x58/+0x62`, `+0x60/+0x6A`, `+0x68/+0x72`, `+0x70/+0x7A`.
> See [ACU-RE-0053](ACU-RE-0053-naming-batch7-module-bootstrap-and-exit-pop-correction.md) O3.

**O2 — Correction to ACU-RE-0049.** Those four are called *inside* each dispatcher's per-case body
(and the case then clears `[ctx + 0x10*id]`), not as tail calls from the switch. They are also not
domain-exclusive: the swim slot is used by the air/gliding dispatcher `sub_18C8CF0`, and the ride
slot by the generic `acu_anim_character_map_exit_state_name`. So the suffixes name the context
**slot** each dispatcher polls, not a strict state domain.

**O3 — The twelve frame-graph declarators are now all named, and they are one per phase/subject.**
`acu_world_build_task_graph` (`0x1d60ec0`) calls them in sequence and commits once:

| declarator | RVA | node family |
|---|---|---|
| `acu_world_register_component_update_tasks` | `0x1d66480` | `Engine::UpdateWorldComponents*`, `Ai::ActivateDeactivateHRBulk` |
| `acu_world_register_skel_particle_tasks` | `0x1d5f630` | `Anim::SkeletonPostUpdate*`, `Engine::WorldParticlesUpdate*` |
| `acu_anim_register_skeleton_update_tasks` | `0x1d67120` | `Anim::SkeletonUpdate*`, `Physic::LiteRagdollComponent::Update` |
| `acu_ai_register_pre_ai_tasks` | `0x1d66e00` | `Ai::UpdatePreAI*` |
| `acu_ai_register_update_tasks` | `0x1d62880` | `Ai::UpdateAI*`, `AssassinationSpotsGeneration` |
| `acu_ai_register_after_update_tasks` | `0x1d605b0` | `Ai::AfterUpdateSetup`, `Engine::UpdateAfter` |
| `acu_ai_register_after_physics_tasks` | `0x1d5e890` | `Ai::AfterPhysicSetup`, `Ai::UpdateAfterPhysics` |
| `acu_graphic_register_fx_update_tasks` | `0x1d67920` | `Graphic::FX*`, `WhenPausedBranch` |
| `acu_engine_register_fight_tasks` | `0x1d60e20` | `Engine::FightTask` (150 B, one node) |
| `acu_ui_register_update_tasks` | `0x1d61f10` | `UIUpdate*`, `IAnimationComponent::UpdateTime` |
| `acu_ui_register_after_update_tasks` | `0x1d61820` | `UIAfterUpdate*`, `UpdateBoundingVolumes` |
| `acu_ui_register_after_physics_tasks` | `0x1d61200` | `UIAfterPhysicsUpdate*`, `Anim::UISkeleton*` |

Together with `acu_view_register_graphic_tasks` (`0x21a3e10`, ACU-RE-0049) the per-frame order is:
**anim skeleton → AI (pre-AI, update, after-update, after-physics) → graphic FX → engine fight →
UI (update, after-update, after-physics)**, with a separate per-view graphic pass list.

**O4 — `0x1d61200` has no direct xref.** The other eight declarators have `acu_world_build_task_graph`
as their only caller; this one has none in IDA's xrefs, so its place in the sequence is an inference
from adjacency, recorded as such.

### Inferences and alternatives

- **I1.** The declarator set being one-per-phase is exactly what a rewrite needs: each entry names the
  nodes to run and the body pointer to run. Reproducing the order gives a frame graph.
- **I2.** The exit-state stacks (`[ctx+0x50..0x70]`) are per-context push/pop stacks; the matching
  push is the next thing to find, and would complete W10's transition mechanism.

### Unknowns / incomplete coverage

- The push counterpart of the four pop routines.
- Whether `0x1d61200` is called through a table or an inline sequence.
- The twelve declarators' individual node bodies (each is a separate function, mostly unnamed).

### Independent comparison / falsification tests

1. All 13 RVAs validated as IDB function starts by `apply_names.py`.
2. The pop identification is a byte-level claim (identical 95-byte bodies, differing displacements),
   not a name inference; the finding states the exact offsets.
3. The declarator list was cross-checked against `acu_world_build_task_graph`'s callee set rather
   than assumed from naming style.

### Reproduction steps

`proposals-{I,J}.jsonl` → `name-proposals.jsonl` → `apply_names.py` → MCP `rename` →
`force_recompile` → `idb_save` → re-export → ingest/classify/dispose/label chain.

### Implementation implications and finding-linked constants

- Frame graph: twelve declarators (table above) under `0x1d60ec0`; view-side list at `0x21a3e10`.
- W10: pop routines `0x163aa10` / `0x1732490` / `0x163aa70` / `0x163a9b0`, stack slots
  `+0x50` / `+0x58` / `+0x60` / `+0x70`, count at slot `+0x0A`, element stride 16 bytes.
- Naming coverage after this batch: 66,538 of 215,358 (30.9 %) — 65 semantic, 60,207 structural,
  6,266 thunk labels.
