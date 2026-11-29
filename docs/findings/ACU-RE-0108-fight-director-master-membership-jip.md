# ACU-RE-0108 — Who owns a fight, how does ownership move, and what does a late joiner get?

Date / investigator / related task: 2026-11-29 / Claude (Opus 5.5), static (corpus, IDA, capstone) / #85, AC4Coop plan
W4.3–W4.8 (`docs/coop/AC4COOP_RE_PLAN.md`)
State: partially established (static only; nothing here was observed live).
- Established:
  - the fight director is one object inside the world-level `Fight2WorldComponent`; its master flag follows that
    component's net object;
  - what the director does when it becomes master, including the `FightDirectorMasterChanged_RFC` send;
  - how a received `FightDirectorMasterChanged_RFC` is queued until the local director next updates its master flag;
  - the `RFC_RequestLoadBalanceMigration` handler gives an NPC to a peer, and no sender exists in readable code;
  - `NetFight_RFC_MasterChanged`: its sender is the join routine; the handler fills a member's missing frames, or asks
    for a stall kick;
  - who may act on `RFC_RequestKickStalled` (the entity's master only);
  - the sender and caller of every fight join-in-progress (JIP) message, and the snapshot's field list.
- Not established:
  - which peer holds the `Fight2WorldComponent` net object (host or creator), and whether it ever migrates;
  - the bodies of the join, leave, kill and kick routines, and the JIP snapshot's meaning;
  - every melee, ranged, bomb, firearm, smart-ring and reaction handler (listed by name and handler only);
  - corpses: `RFCRequestSetDeadBodyExpiredState` belongs to `ZenHealthReplication` (W5); only its senders were
    located.

## Provenance

Binary path / SHA-256 / image base / VA / RVA: mapped main image, SHA-256
`9a1124f1c4c368939ad3d08315b3dc968e6e48cc22f7b096f34a94a5e7380520`, image base `0x140000000`. Its analysis view
`local/85-coop-ida/ACU.runtime-analysis.pe` (`47a81dc9…d8c2`, raw offset = RVA) was read for capstone.

Corpus path and lines / export identity status: corpus `<VA>.c` (Hex-Rays pseudocode of the mapped image),
`E:/ReverseEngineering/Projects/Unity/ACU - Decompiled/`. Files used: `1404AFB50.c`, `14049B9D0.c`, `14049BAD0.c`,
`1404AF920.c`, `1404AF7F0.c`, `1404C93D0.c`, `14049B560.c`, `140F8D0C0.c`, `140F96230.c`, `140F93020.c`,
`140F84BB0.c`, `1404B81B0.c`, `1407069E0.c`, `1406F7020.c`, `1406EE9B0.c`, `1406EE620.c`, `1405093B0.c`,
`14065C230.c`, `1407741E0.c`, `141D41680.c`.

Archive identity / byte range / range hash / file ID (hex string): not applicable.
Stored and decoded lengths / SHA-256: not applicable.

Tool/provider/version / evidence IDs or saved output:
- IDA (idalib) on the mapped image, database `acu85`, read-only: string search, `xrefs_to`, immediate search.
- capstone 5.0.3 over the analysis view for `0x140706830` and `0x1406E4AF0` (Hex-Rays treats `sub_14211F710` as
  no-return, ACU-RE-0102; the corpus files of these functions stop there).
- Item list: `local/coop/coverage_systems.json` (`combat`), handlers and guards from `local/coop/message_handlers.json`
  (ACU-RE-0098), fields from `local/coop/message_payloads.json` (ACU-RE-0093).

Observation from capstone: `sub_14211F710` returns a value that is compared with the lock owner at `[lock+0x14]`
(`0x1407068B3`–`0x14070690C`). It is the current-thread id of a recursive lock, not a no-return call.

## Result

### Observations

1. **The fight director lives in a world component.**
   - `sub_140F96230` (a virtual of the class whose vtable slot `0x142F68448` points to it) initialises a director at
     object `+568` (`sub_140504740`, `sub_1404E59B0(+568, +64)`), then registers four callbacks on lists of the world
     object (`a2+2000` → `+6092`, `+6104` twice, `+6116`, through `sub_141D41680` / `sub_141D416A0` /
     `sub_141D41660`).
   - The same vtable's slot `sub_140F84BB0` creates the net-object descriptor `off_143ECF430`, whose name pointer is
     `"NetFight2WorldComponent"` (`0x142F63FC0`). This is the `NetNetFight2WorldComponent` object of the inventory.
   - Callback `sub_140F8D0C0(obj)` = `sub_1404AF920(obj+568, sub_141C53E20(obj+32))`. `sub_141C53E20` is the
     "not a replica here" test of ACU-RE-0106 obs 3. **So the director is master exactly where this world
     component's net object is master.** It is the only caller of `sub_1404AF920` (through thunk `sub_1405065A0`).
   - The other callbacks run director ticks: `sub_140F8D0F0` → `sub_1404B81B0`, `sub_140F8D0B0` → `sub_1404AF7F0`.
   - `sub_140F93020` sets object `+560` = `1000 / settings+256`, with the settings object
     `qword_1451B4C58+6328` that ACU-RE-0102 obs 4 and 7 use for the fight delay and CRC.
2. **Becoming master** (`sub_1404AF920(director, isMaster)`):
   - stores the flag at `+280`; `+281` = "became master now" (flag set and was clear);
   - for each fighter record in the list at `+80` (count `+90`, read lock `+92`), `sub_1404C93D0` walks its target
     entries and calls `sub_1404996E0` on each entry whose byte `+69` is set;
   - re-runs `sub_1404BC4F0` and `sub_1404B8E30`, and `sub_1404C6A50` for each 26-byte record at `+608`
     (count `+618`);
   - if `+281`: sends `FightDirectorMasterChanged_RFC` (`sub_14049BAD0`; header field 4, through `sub_141C44920`;
     in solo play it calls the handler directly);
   - finally drains the queued master-changed events (`sub_14049B560`).
3. **Only the master arbitrates.** `sub_1404AF7F0` (director tick) runs `sub_1404BE8D0`, `sub_1404BE660`,
   `sub_1404B9940`-family and `sub_1404BEBA0`/`sub_1404BF770` only when `+280` is set. `sub_1404B81B0` runs
   `sub_1404B9940` and `sub_1404BB170` only when `+280` is set.
4. **`FightDirectorMasterChanged_RFC` is a deferred notification** (`sub_14049B9D0`).
   - It builds a 16-byte event (vtable `0x142EA5538`).
   - With the context byte set (the local send path sets it), it posts the event at once through the event system
     (`off_145221CF8` vtable `+40`).
   - Otherwise it appends the event under lock `+720` to the queue `+708` (count `+718`). That queue is drained and
     posted at the end of the next `sub_1404AF920`, that is, the next time the local master flag is set.
5. **`RFC_RequestLoadBalanceMigration` hands an NPC over, and nothing sends it.**
   - Handler `sub_1404AFB50(…, npc, peerEntity)`: when `npc` is master here (`+212 & 0xC0000 = 0x40000`) and
     `peerEntity` is absent or a replica here (`0x80000`), it calls `sub_141C56030(netobj+32, (peerEntity.dword+8 >> 2)
     & 0x1F, 0)`, "Give Master Role" (ACU-RE-0097 obs 2), to that entity's peer.
   - The id string `0x142EA8358` is referenced only by the registration `sub_1404EF310`, the id table
     `sub_1404FB6D0` and the field coders `sub_1404A4580` and `sub_1404A95A0`. The unicast string `0x142EA9560`
     only by the first two.
   - The wire ids `0xEB33FD98` and `0xD93755F9` occur as immediates only in `sub_1404A4580` and the type
     registration `sub_1405093B0`.
   - Every other FightDirector RFC has a small sender that names its id string (for example `sub_1404B3300`,
     `sub_14049BAD0`). This one has none in readable code.
6. **`NetFight_RFC_MasterChanged` keeps the lockstep going when a member's owner changes.**
   - Sender `sub_1407069E0(out, entity, frame)` (header field 4, `sub_14021B360`). Callers: the join routine
     `sub_1406E4AF0` at `0x1406E57EE`, and code at `0x1406FF076` that IDA has not placed in a function.
   - Handler `0x140706830` (capstone): gets the fight manager (`sub_140C18FE0(0)`), takes the recursive lock of the
     fight system at `[manager+0x18]+0x10`, and finds the member (`sub_140701910(entity, system+0x28)`).
     - Member found: `sub_1406F7020(member+0x28, ctxByte, frame)` fills every frame from the member's last input
       (`+544`/`+548`, or its join frame `+496`) up to `frame` with a copy of that last input (`sub_1406DCCE0`,
       `sub_1406DD410`, per-frame map `+576`). Then `sub_140708EE0(system, member, byte, frame)`.
     - No member: sends `RFC_RequestKickStalled` (`sub_1406EEAD0(out, entity, [system+0x88], frame, 1)`).
7. **Stall kick is decided by the entity's master.** `RFC_RequestKickStalled` handler `sub_1406EE9B0` acts only when
   the entity is master here (`0x40000`). If the fight system holds the entity (`sub_1407051C0`) and no leave is
   pending (`sub_1406E4700`), it calls `sub_1406E36F0(manager, entity, flag)` (body not read). Senders:
   `sub_1406E4010` (`0x1406E4394`) and the `MasterChanged` handler.
8. **Join routine** (`sub_1406E4AF0`, capstone, partial). After the frame and member lookups it tests the entity's
   master role (`0x1406E504D`, `cmp 0x40000`). On the master branch it sends `RFC_JoinFightVictimReply`
   (`sub_1406EE430`) with a flag of 1 (`0x1406E521C`) or 0 (`0x1406E5284`); it also sends `NetFight_RFC_MasterChanged`
   (`0x1406E57EE`). The victim-reply fields (`u64 u64 u32 u32 u64 u8 bool×3 f32×6 bool u32×4 bool`) carry a member
   state.
9. **Fight join-in-progress senders** (IDA xrefs to the `zenitar_NetFightJIPManager_*` strings).

   | Message | Sender | Called from |
   |---|---|---|
   | `RFC_RequestJIP` | `sub_1406DF210` | `sub_1406DF770` |
   | `RFC_SendJIPReply` | `sub_1406DF430` | `sub_1406DF7F0` |
   | `RFC_SendJIPSnapshot` | `sub_1406DF670` | `sub_1406DF7F0` (the same routine sends reply then snapshot) |
   | `RFC_JIPFailed` | `sub_1406DEFF0` | the `RequestJIP` handler `sub_1406DF0D0` (`0x1406DF104`), and `sub_1405A4590` |

   - The snapshot has 39 fields (`u32 u32 u64 u32 u32 u64 u8 bool×3 f32×6 bool u32×7 u64×3 u32 u32 u64 u32×3 f32
     u32`). Its middle repeats the victim-reply member record (obs 8).
10. **Other NetFight senders.** `RFC_KillFight`: `sub_1406EE660` (from thunk `sub_1406F3880`) and `sub_140705910`
    (from `sub_1406FE940`, `sub_1406FFA30`); handler `sub_1406EE620` → `sub_1406E5D20(manager)`.
    `RFC_VerifyMasterPosition`: `sub_1406EEC40` from `sub_1409E8340`. `NetFightPeer_RFC_RequestKick`:
    `sub_1406F1A10` from `sub_1405ADAF0`. `NetFightPeer_RFC_KickReply`: `sub_1406F1720` from `sub_1405AB810`.
    `NetFight_RFC_KickUnresponsive`: no sender; its strings are used only by the coder pair `sub_140705CA0` /
    `sub_140705FB0`, and its wire ids only in registrations (`sub_14065C230`, `sub_1407741E0`).
11. **Corpse expiry is a health message.** `ZenHealthReplication_RFCRequestSetDeadBodyExpiredState`: id string
    `0x142EFCEF0` is referenced by `sub_140AEC970`, `sub_140AF6D60` (registration and coder) and by
    `sub_140B237E0`, `sub_140B24200`, `sub_140B24DD0` (sender candidates). Not read; W5.

### Per-item table (combat scope not in `verdicts.json`)

Guard column: `M` = master-only (ACU-RE-0098), `Q` = queued, `–` = none found by the tool. "Read" = handler body
read here; otherwise by name and payload only.

| Item | Handler | Guard | Effect |
|---|---|---|---|
| `FightDirectorMasterChanged_RFC` | `0x14049B9D0` | Q | read: post event, or queue until the local master flag is set (obs 4) |
| `RFC_RequestLoadBalanceMigration` | `0x1404AFB50` | M | read: give the NPC to the peer of the second entity; no sender (obs 5) |
| `NetFight_RFC_MasterChanged` | `0x140706830` | – | read: fill the member's frames to `frame`, else ask a stall kick (obs 6) |
| `NetFightManager_RFC_RequestKickStalled` | `0x1406EE9B0` | M | read: entity master kicks a stalled member (obs 7) |
| `NetFightManager_RFC_KillFight` | `0x1406EE620` | – | `sub_1406E5D20(manager)`, body unread |
| `NetFightManager_RFC_JoinFightVictimReply` | `0x1406EE350` | – | member-state reply from the victim's master (obs 8); handler unread |
| `NetFightManager_RFC_VerifyMasterPosition` | `0x1406EEBE0` | – | entity, entity, position; unread |
| `NetFight_RFC_KickUnresponsive` | `0x1407063D0` | – | no sender (obs 10); body unread |
| `NetFightPeer_RFC_RequestKick` / `_KickReply` | `0x1406F1800` / `0x1406F1650` | – | peer vote on a kick; unread |
| `NetFightJIPManager_RFC_RequestJIP` | `0x1406DF0D0` | – | can answer `JIPFailed` (obs 9) |
| `…SendJIPReply` / `…SendJIPSnapshot` / `…JIPFailed` | `0x1406DF2E0` / `0x1406DF510` / `0x1406DEE30` | – | reply then member snapshot; unread |
| Melee/ranged lock release, `FinishedUsing…`, ranged lock request | `0x1404B19E0`, `0x1404B1D00`, `0x14049D7E0`, `0x1404B3470`, `0x14049DA90`, `0x1404B1EE0`, `0x1404B2100` | – | unread; same director, see 0106 obs 7 |
| `RequestMeleeAttack`, `ConfirmMeleeAttack` | `0x1404B3F70`, `0x140497070` | Q | unread |
| `RequestFirearmAim/Shoot/Miss/Cancel` | `0x1404B36B0`, `0x1404B3D30`, `0x1404B3AF0`, `0x1404B38F0` | Q | unread; requester + target + bool |
| `RequestBombAim/Throw/Cancel`, `RequestBombCooldown` | `0x1404B2930`, `0x1404B3030`, `0x1404B2B70`, `0x1404B2D70` | Q / – | unread |
| `RegisterBombInFight`, `UnRegisterBombInFight`, `NetAIBombHelper_NetSendBombInteractionEvent` | `0x1404AFCB0`, `0x1404B6AE0`, `0x140586A20` | – | bomb position, radius, type, time; unread |
| `SetIsFightMemberLogicIn…State`, `…ExecutingScriptedFightAction`, `ResetFightMemberCurrentAction`, `SetCurrentHSMFightActionStatus`, `UpdateFighterNpcAIFightStatus`, `UpdateFighterConflictLoopStatus`, `ForceValidateNpcFighterNpcAIActionStatus` | `0x1404B4E60`… | – / Q / MQ | per-fighter status bits mirrored on the director; unread |
| `EnterConflict`, `ExitConflict`, `FighterTerminated`, `RemoveFightTeam`, `FighterTargetChanged`, `SetTargetForAutoJoinFight`, `TriggerBroadcastFightTargetUpdate` (noop) | `0x14049A060`, `0x14049B670`, `0x14049D4D0`, `0x1404B2500`, `0x14049D2C0`, `0x1404B5880`, `0x1404B6990` | – / Q | fight membership on the director; unread |
| Taunt, reactions (`CreateFightReaction_*` ×4) | `0x1404B64E0`, `0x1404B4A30`, `0x140497E90`… | – / Q | unread |
| Positions: smart rings (16), fight positions (6), desired position (4), nav-flow fork (2), LKP, search timer, guard notice, clear path, interior, 360 LOS, chase distance, strafe pos | `0x1404B1380`… | – / Q | AI positioning mirrored on the director; unread |
| `FightHostilityManager_RegisterHostileAct` / `_RFC` | `0x1404C1190` / `0x1404C1360` | – | records a hostile act between two entities; unread |
| States `FightDirector_NetProtocol`, `FighterNPC_NetProtocol`, `FightHostilityManager_NetProtocol` | – | – | fields not read |
| `NetNetFight2WorldComponent` (+ descriptor) | – | – | world component's net object; owns the director's master flag (obs 1) |

### Inferences

- **One fight director per world, owned with a world object.** The director is not per fight or per NPC. Its owner
  is whoever is master of the `Fight2WorldComponent` net object. World components are normally created by, and
  mastered on, one peer (likely the session host). No code here moves that ownership; host migration would.
- **Ownership change is self-healing, not transferred.** The new master re-derives its arbitration state
  (`sub_1404BC4F0`, `sub_1404B8E30`, lock-entry walk) and announces itself. Other games queue the announcement and
  act on it when their own flag is next refreshed. No state blob moves with the change.
- **Load-balance migration is dead or hidden.** The handler works, but no readable code sends it. Either the feature
  was cut, or its sender is in the virtualised sections (`.UBX0`/`.UBX1`). NPC ownership moves by distance
  (ACU-RE-0103), not by this RFC.
- **A lockstep member whose owner changed is padded, not stalled.** The receiver repeats that member's last input up
  to the announced frame so the fight can advance. A member nobody knows is kicked, and only its master may kick.
- **Kill authority** for NPCs stays with the owner (0106 obs 9; lockstep kills come out of the shared step, 0102).
  No code read here kills a body from a replica.

### Implementation choice (`coop/core` and AC4Coop)

- `FightArbiter` = one per session, owned by the host (AC4: always the host). Its owner flag comes from one place.
  On becoming owner: rebuild tickets and locks from live state, then broadcast `arbiter_owner(peer, epoch)`.
- Followers queue arbiter notifications until they have applied the new owner, as ACU does.
- Do not port load-balance migration. Keep NPC ownership fixed (AC4) or distance-based (ACU-RE-0103).
- Lockstep option (`coop/core` only): on a member owner change, pad that member's inputs with its last input to the
  announced frame; unknown members are kicked by their owner.
- Modern improvement: carry an epoch on the owner announcement so a late or duplicated one is ignored.

### Unknowns and next checks

Live hooks (two-game testbed; scenarios S8 and S9):

| VA | Read | Expect |
|---|---|---|
| `0x1404AF920` entry | `rcx` = director, `dl` = isMaster; `[rcx+0x118]` before | `dl = 1` on one game only; an edge (`[rcx+0x119]` = 1) once per session, or on host migration |
| `0x14049BAD0` entry | `rdx` = director | one call on the new master per edge |
| `0x14049B9D0` entry | `rcx` = director, `byte [rdx]` | on the other game with `[rdx]` = 0 (queued) |
| `0x1404AFB50` entry | `rdx`, `r8` = entity handles | never hit; a hit means a hidden sender exists |
| `0x1407069E0` entry | `rdx` = entity, `r8d` = frame | on join (S9) |
| `0x140706830` entry | `rcx` = entity, `edx` = frame, `r8` = context | on the peer; then `0x14070695A` (pad) or `0x140706998` (kick request) |
| `0x1406EE9B0`, `0x1406E36F0` | `rcx` = entity | only on the entity's master |
| `0x1406DF210`, `0x1406DF7F0`, `0x1406DEFF0` | — | S9: request from the joiner, reply + snapshot from an existing member, or a failure |

Static next checks:
- which peer creates and masters `NetFight2WorldComponent`; whether host migration re-masters it;
- `sub_1404996E0` (what is reset on entries with `+69`), `sub_1406E36F0`, `sub_1406E5D20`, the JIP handlers and the
  snapshot's field meanings (`0x1406DD580` coder);
- every unread FightDirector handler, especially firearms (`RequestFirearmShoot/Miss`: does the shooter or the
  director's owner decide the hit?) and bombs;
- `RFCRequestSetDeadBodyExpiredState` senders `sub_140B237E0`, `sub_140B24200`, `sub_140B24DD0` (W5).

## Reproduction status

Static. Every observation names its addresses; capstone output can be re-made from the analysis view at the VAs
given. Live confirmation of every rule is pending.
