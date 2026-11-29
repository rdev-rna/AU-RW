# ACU-RE-0113 — Who places mission guards, and how is a guard bound to a coordinator slot?

Date / investigator / related task: 2026-11-29 / Claude (Opus 5.5), static (corpus + IDA read-only) / #85, AC4Coop
plan W1.3 (`docs/coop/AC4COOP_RE_PLAN.md`)
State: partially established (static).
- Established:
  - all 104 guard-placement coordinator messages in scope are **owner-guarded**: the handler runs only where the
    coordinator's NetData has no net object or is master (`+212 & 0xC0000 == 0x40000`); 101 of 104 carry that guard
    in `message_handlers.json`, the other three were not read;
  - senders use **send mode 4** (to the NetData's master), or call the handler directly when there is no net object;
  - coordinators track guards **by entity handle**, not by slot index; ambush waves also index status by
    `(wave, slot)`;
  - ambush wave counts and per-wave NPC counts are **rolled only on the ambush owner** (game LCG) and replicated;
  - the shared spawn path gives each spawn a deterministic id `100000·k + slot` and a seed derived from it.
- Not established:
  - whether the wave spawn (`sub_140E7E000`) runs on every game or only on the owner (no master check seen in the
    function; its caller is a vtable slot);
  - the meaning of `k` (owner `+120 → +216`, u16);
  - per-class meanings of most memento booleans;
  - FleeToCrowd, Sniper and most Defend/Bodyguard handlers beyond their guard;
  - nothing here was observed live.

## Provenance

Binary path / SHA-256 / image base / VA / RVA: mapped main image, SHA-256
`9a1124f1c4c368939ad3d08315b3dc968e6e48cc22f7b096f34a94a5e7380520`, image base `0x140000000`.

Corpus path and lines / export identity status: `E:/ReverseEngineering/Projects/Unity/ACU - Decompiled/<VA>.c`,
Hex-Rays pseudocode of the mapped image (correspondence checked by the lead at two addresses).

Archive identity / byte range / range hash / file ID (hex string): not applicable.

Stored and decoded lengths / SHA-256: not applicable.

Tool/provider/version / evidence IDs or saved output:
- corpus files named per VA below;
- IDA (idalib) on the mapped image, session `acu85`, read-only: `xrefs_to`, `lookup_funcs`, `find` (strings);
- inventories `local/coop/message_handlers.json` (ACU-RE-0098), `message_payloads.json` (ACU-RE-0093),
  `memento_codecs.json` (ACU-RE-0095), `coverage_systems.json`.

Backend boundary: Storm routing of mode-4 sends is taken from ACU-RE-0092 obs 15 and ACU-RE-0106; not re-checked.

## Result

### Observations

1. **One owner per coordinator; every message is a request to it.**
   - Handlers open with `v = netdata+16; if (!v || (v+212 & 0xC0000) == 0x40000) {…}` and clear the message's
     "pending" byte (`msg_ctx+24 → +17`). Examples: `14031C3C0.c` (GuardPost Register), `14031CAC0.c`
     (SetNPCState), `140AAD0A0.c` (Ambush Add_NPC), `14033F030.c` (PatrolTracker SetCurrentIndex…).
   - Senders (`14031D800.c` SetTarget, `1403185E0.c` GuardPost BroadcastLocalData, `14033F1E0.c` PatrolTracker,
     `140AB29B0.c`, `140AB2070.c`, `140AB1570.c` Ambush): with a net object (`+296`, `+80` or `+88` by class) they
     build `"<Msg>_NetProtocol_ID"`, hash it (`sub_1426D10D0`) and send with a descriptor whose mode is **4**; without
     one they build a local context (`sub_141C4CD10`) and call the handler.
   - The local context gets `+20` = a clock value (`sub_141F89950`) and `+24` = a value from the session object's
     vtable `+216` (`sub_141F884A0`). Handlers that key per-player data use `msg_ctx+24 → +24`.
   - Two handlers also write a field **before** the owner guard, when context byte 0 is set: SetTarget
     (`14031CCB0.c`, handle at `+240`) and Ambush NPCEnterConflict (`140AB0580.c`, list `+208`).
2. **Per-class table** (handler VA; guard M = owner only; "–" = no guard detected, not read).

   | Item (class) | Handler | Guard | Effect |
   |---|---|---|---|
   | GuardPost Register / Unregister | `0x14031C3C0` / `0x14031DD80` | M | add a 64-byte participant entry keyed by `msg_ctx+24` u32 (list `+168`, count `+178`, `sub_1403188D0`) / remove via vtable `+80`; Unregister first resets `+228..+234` and two handles when context byte set |
   | GuardPost BroadcastLocalData | `0x140318470` | M | upsert that participant's entry: 7 flag bytes `+4..+10`, handles `+16`, `+40` |
   | GuardPost SetNPCState / SetNPCIsDead | `0x14031CAC0` / `0x14031C8F0` | M | find-or-create the NPC entry **by handle** (`sub_140318B10`, list `+180`, 48-byte entries, count `+190`; prunes dead handles); write state `+24` and `+40 = (state==0)` / dead byte `+42` |
   | GuardPost SetTarget | `0x14031CCB0` | M (+pre-guard write) | participant entry `+16` = target handle |
   | GuardPost Need/Submit/ReleaseThreatLeader | `0x14031B3A0` / `0x14031DB70` / `0x14031C750` | M | `+192` = 1 (need); submit stores the first handle at `+200` and clears `+192`; release clears `+200` |
   | GuardPost other Set* (GonePast, InPushZone, InsideWarningZone, Pushed, Visible, WatchingEnabled, AllowFreeConflict, ReleaseTarget) | `0x14031CD30`… | M | not read one by one; payloads are a bool or handle (ACU-RE-0093) |
   | MTPatrol (10) | `0x1403229C0`… | M | same family (Register, BroadcastLocalData, SetNPCState, SetState, SetOverridePatrolPath = handle + 2 u32 + bool); not read |
   | SrvPatrolTracker SetCurrentIndexAndStartingPosition | `0x14033F030` | M | store tracked entity handle, u8 index, u32, and start position **relative to the entity's position**; mark dirty (vtable `+112`) on change |
   | SrvPatrolTracker RegisterTrackedEntity | `0x14033ECE0` | M | upsert a `{handle, u64 key}` 32-byte entry (list `+16`, count `+26`); mark dirty |
   | GuardAmbush Add_NPC / Remove_NPC / ClearNPCs | `0x140AAD0A0`… | M | add the NPC handle to lists `+172` and `+184` (24-byte entries) |
   | GuardAmbush UpdateNPCStatus | `0x140AB2960` | M | `waves[+160][wave].status[slot] = status` |
   | GuardAmbush SetWavesToSpawn / OnWaveStarted | `0x140AB25E0` / `0x140AB16C0` | M | `+236` = wave count / `+244` = current wave |
   | GuardAmbush other (Add/Remove_Target, RegisterPlayer, SetPause/Cancel/ReadyToComplete/HasNPCs, UpdateConflictState, NPCEnterConflict, BroadcastLocalData) | `0x140AAD3D0`… | M (OnNPCFinishedConflict: –) | not read one by one |
   | MTBlockingGuard (11) | `0x140304FB0`… | M | same family as GuardPost/Patrol; not read |
   | MTBodyguard (25) | `0x140310FF0`… | M | same family: VIP state, warner-guard proposal/selection, danger source; not read |
   | Defend (18) | `0x1402D7390`… | M | NPC roster (AddNpc, SetNpcStatus, SetNpcHealthRatio), defender in-range edges, success and failure reasons; not read |
   | SniperBehavior SetIsNpcAiming / IncrementShotCount | `0x14033D3F0` / `0x14033CA50` | M | not read |
   | SrvFleeToCrowd Coordinator/StaticFleeToCrowd | `0x14033D590` / `0x14033DFF0` | – | not read |

3. **Memento layout (ACU-RE-0095 codecs).** All nine states share a base block: u32 `+0x20`, two vslots `+0x2e`,
   `+0x3a`, u16 `+0x44`, u32 `+0x48`, bools `+0x4c`, `+0x4d`, and a list at `+0x30` of `{u32, bool, bool}` (writer
   `sub_141F1FFB0`). Class-specific parts:
   - GuardPost: 6 bools `+0x80..+0x85`, u32 `+0x88`, u64 `+0x98`, u64 `+0xd0`; **participant list** `+0xa8[]`
     `{u32 id, 7 flags, handle, handle}` (writer `0x14036E8C0`); **NPC list** `+0xb4[]` `{handle, u32 state, 3 bools}`
     (writer `0x14036E5E0`).
   - Bodyguard: list `+0x110[]` `{u32 id, 4 bools, handle, handle}` and scalars; Patrol: u32 `+0x98`, `+0x9c`,
     3 bools, 3 f32 `+0xa4..+0xac`, u32 `+0xb0`; Defend: nested NPC list `+0xb4[]` `{handle, u32, f32, u32}` and
     participant list `+0x60[]`; Ambush: per-wave list `+0xa0[]` `{u32 count, status vslot}`, participant list
     `+0x60[]`, current wave u32 `+0xf4`, wave count `+0xec`; PatrolTracker: u8 `+0x28` (index), u32 `+0x2c`, two
     codec calls `+0x30`, `+0x38`; Sniper: u32 `+0x60`, bool `+0x64`.
4. **Ambush: the owner rolls, the state replicates.**
   - `sub_140E7ABD0` (state step): on the owner only (`sub_140B22F50` sets ready `+232` when a registered entry has a
     non-zero word `+45`), it picks the wave count with the game LCG (`qword_14525FAE0+4`), when flag `+883` is set
     uniformly in `1..N`; applies it (`sub_140B193E0`) and sends SetWavesToSpawn (`sub_140B1FDD0`).
   - `sub_140E64DC0`: per-wave NPC count = wave size `+18`, or, when `+40` is set, a uniform LCG roll between the
     minimum `+36` and the size; written by `sub_140AB21F0` on the owner (it also zeroes the wave's status array).
   - `sub_140E7A7E0` (wave tick) returns at once unless the NetData is master (`sub_141F32ED0`). It handles the
     timer `30000 × wave float +32`, alive cap `+740`, and sends OnWaveStarted (`sub_140B01170`).
5. **Wave spawn reads replicated state.** `sub_140E7E000` compares a local counter `+940` with the replicated current
   wave (`+244`). For each new wave it takes the first `count` spawn entries of that wave (`+208[wave] → +8[]`); in
   loop mode (`+882`) it sets entry `+144 = i + waveSize·waveIndex`. Then it calls `sub_140D3CF90(owner, list)`. No
   master check is visible in this function.
6. **Deterministic spawn id.** `sub_140D3CF90` calls, per entry, `sub_142096940(entry, owner+48, …, slotIndex,
   …, 100000·k)`, with `k = *(u16*)(owner+120 → +216)`. `sub_142096940` creates the spawn record through
   `qword_145219C88` vtable `+304`. The slot is entry `+144` (sticky once set) or the list index. Then
   `sub_142079FF0` stores `id = 100000·k + slot` at record `+80` and a seed `+68 = LCG((id+1)·v) >> 8`, where `v` is a
   value from vtable `+216` of the template object. `sub_1420964B0` then submits the record.
7. **The NPC is bound to the coordinator by handle, then by slot.** `sub_140E86930` (GuardAmbush "NPC added"):
   - appends the NPC handle (`npc+304`) to `+944`;
   - only if the NPC is master here: finds `(wave, slot)` whose spawn entry's vtable `+184` returns this NPC and sends
     UpdateNPCStatus(wave, slot, 1) (`sub_140B231E0 → sub_140AB29B0`);
   - then sends Add_NPC with the handle (`sub_140A3D220 → sub_140AAD250`).
8. **Patrol progress comes from the NPC's owner.** `sub_140FFA3C0` sets the patrol index (`+280`) and sends
   SetCurrentIndexAndStartingPosition only when a feature bit is set and the patrolling NPC's net object is master
   (`sub_142052BD0`).
9. Message handles are u64 entity handles that the receiver resolves by entity id (ACU-RE-0079, 0080). Static world
   NPCs are matched by entity id, not spawned (ACU-RE-0076 obs 4).

### Inferences

- **Placement is mission data plus owner decisions, not a replicated position.** No coordinator in scope sends a
  guard position, except PatrolTracker's start position, which is stored relative to an entity. Where guards stand
  comes from each game's own mission data (spawn entries, posts, patrol paths). The owner decides only the
  **random and dynamic parts**: wave count, per-wave count, current wave, NPC state, target, threat leader and
  patrol index. These replicate as memento state.
- **Identity recipe: coordinator + slot.** A spawned guard gets `100000·k + slot`, with `slot` = index in the wave
  (or `i + size·wave` in loop mode). Both games compute it from the same data. Its seed is derived from it, so
  appearance rolls can match without sending them. On the wire, the coordinator then refers to the guard by entity
  handle. AC4's P4 plan `hash(archetype, spawnCell, spawnIndex)` is best replaced by
  `(coordinator id, wave, slot)`.
- **Per-player reports to one owner.** GuardPost, Bodyguard, Defend and Ambush keep a participant list keyed by the
  sender's id (`msg_ctx+24`, likely the peer id). Each game reports its own player's local view (visible, in warning
  zone, pushed, in range) with BroadcastLocalData, and the owner decides from all entries.
- If `sub_140E7E000` runs on every game, each game spawns the wave locally from the replicated count, and the ids
  match. The NPC's master then reports status. This fits observation 7: only the NPC's master sends
  UpdateNPCStatus.

### Implementation choice (`coop/core` and AC4Coop)

- `Coordinator` with one owner (AC4: the host). API: `request(msg)` is sent to the owner; the owner applies it to
  state; the state replicates with change flags.
- Rolls (wave count, wave size, random choices) happen only on the owner and are sent as state.
- Guard identity is `SpawnKey{coordinator, wave, slot}`. Each game spawns from its own mission data with that key.
  A deterministic seed comes from the key. The key maps to the network entity id after spawn.
- A participant table per coordinator, keyed by peer: each peer reports its local player's perception edges, and
  the owner aggregates them (AC4 A1 helper: the host learns that the guest's player is in a guard post's warning
  zone without the host's AI perceiving the puppet).
- Patrol progress (index and start position relative to an anchor entity) is reported by the guard's owner.

### Unknowns and next checks

- Whether `sub_140E7E000` runs on replicas, and what `k` is. Live hooks, both games, during an ambush:
  - `0x140E7E000` (rcx = behaviour, `[rcx+24]` = coordinator): expect a hit on both games if the spawn is local;
  - `0x142096940`: log rdx (`owner+48`), r9 and stack args 5 and 7 (slot, `100000·k`); compare across games;
  - `0x140AB25E0` and `0x140AB16C0` (edx = wave count or wave index): expect hits on the owner only.
- `0x140318470` (GuardPost BroadcastLocalData): `[r8+24]+24` = participant id. Expect one id per peer.
- Bit meaning of GuardPost/Bodyguard flags, Patrol floats, PatrolTracker codec `0x1403FE450`.
- MTBlockingGuard, Bodyguard, Defend, Sniper and FleeToCrowd handlers were not read individually.
- Non-ambush placement (guard posts, patrols): no spawn call was traced from those coordinators. They may bind
  pre-placed world NPCs by entity id (ACU-RE-0076).

## Reproduction status

Static only. Every claim names a corpus file or VA; IDA was used read-only for xrefs and strings.
