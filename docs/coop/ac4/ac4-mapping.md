# AC4 mapping: where ACU's co-op rules land in AC4 (static, first pass)

Date: 2026-11-29.

Binary: `AC4BFSP.exe`, SHA-256 `bc11ad7924e1eca7363ee86aa3332c05386d0a05896c0b7370131daee9ab5150`, image base
`0x400000`. This is the build AC4Coop targets (`known_builds.txt`, "AC4BFSP 1.0 deployed-2026-10-25").

Tool: IDA (idalib, Hex-Rays) on `E:/ReverseEngineering/IDA/ac4/AC4BFSP.exe.i64`, read-only. AC4 has no RTTI type
names, so classes are found through their reflection-name strings and class-registry CRC lookups.

Everything here is static. Addresses AC4Coop already named (`docs/ops/evidence/IDB-2026-10-29/names.md`) are reused,
not re-derived.

## Rules and their AC4 sites

| ACU rule (finding) | AC4 site | State |
|---|---|---|
| One attack arbiter per world, owned by the host. One attacker per target, 2–4.6 s grants, grants broadcast (0106, live) | `FightManagerv2`, a world-level component. **Cache:** `sub_71D340` fills a cache of about 22 world manager components (example: `ConflictLoopManager` via `sub_71BE00`). `sub_71C1F0` stores the `FightManagerv2` pointer at cache `+0x8DC` (2268), found through `Tweaker_ClassRegistry_FindByCrc(…, crc("FightManagerv2"))`. **Callers of the cache fill:** `sub_722650`, `sub_7227C0`, `sub_729130`. **Related reflected event names:** `FightManagerRequestEvent`, `FightManagerEnemiesOverFlowEvent`, `FightManagerPlayerFacingNewThreatEvent`, `FightManagerArmedEntityEvent` | Site found; the attacker-selection method is not yet located |
| Conflict escalation (ACU `ConflictLoopDirector`) | `ConflictLoopManager`, cached by `sub_71BE00`. **Related names:** `ConflictLoop_IndividualEnterChase`, `ConflictLoop_GlobalEnterChase`, `ConflictLoop_SearchLKP`, `ConflictLoop_LostLOSChase` | Site found |
| A hit on a body the other game owns is forwarded; only the owner applies it; health returns as an edge (0092, 0106 live, 0109) | **`FightDamageEvent` apply path, callable (answers D-009; recipe below).** AC4Coop's sites: `CSrvNPCHealth_SetLife` `0x19FB4C0` (life `+0x5C`), `CSrvNPCHealth_GetLife` `0x1BFF520` | Found statically |
| Each game reports its own player's awareness-zone state; sight is tested on the guard's owner (0107) | **Lead for P6: `TargetableComponent`** (details below). The perception job `Ai::UpdatePerceptionManager` is scheduled in `sub_6626C0` (`0x662B79`). AC4Coop's sites: `AI_Detection_GetStateName` `0x13DD550`, `AIAlertState` (`+0x40` detection bits, `+0x146` alerted) | Lead; runtime check needed |
| Enemy identity = spawner/coordinator id + wave + slot; placement comes from mission data on each game (0113, 0114) | `SpawnerComponent`: descriptor `0x27B041C`, hash `0xCB0F23F4`, size `0x130`, factory `0x79C4F0`. `SpawnerActionEvent`: descriptor `0x278DE6C`, hash `0xFA6F25A3`, size `0x10`, factory `0x6962E0` | Classes found |
| Objectives: active, complete or failed, plus a reset epoch; the master decides (0112) | not mapped | Open |

`ticket`/`ticketTTL` strings in AC4 belong to a network keep-alive config parser (`sub_E47DB0`), not to combat.


## D-009: applying a forwarded hit in AC4 (static recipe)

The model is `sub_1A316E0`, a damage action that builds and delivers a `FightDamageEvent` itself.

**Event class.**
- Name `FightDamageEvent`; descriptor `0x2A23C00`, hash `0x67F2E868`, size `0x170`.
- Factory `0x18D2E70` → constructor `sub_18C9470`, which sets the vtable to `0x2700720`.
- Destructor `sub_18C95E0`.
- Other creators: `sub_10EFC30`, `sub_18C96B0`, `sub_18CAD00` and `sub_1D326C0`; `sub_1C213F0` also uses the vtable.

**Steps:**
1. `char evt[0x170]; sub_18C9470(evt);`
2. Fill it: `sub_18B5AC0(evt /*this*/, 0, kind, &dir16, dword_4E36C9C, attackerEntity)`.
   - `kind` is stored at `+340`; `sub_1A31480` uses 0, 2 (mode 7) or 3 (modes 8 and 9).
   - `dir16` is a 16-byte direction, stored at `+48`.
   - `dword_4E36C9C` is a global value stored at `+100`. Its meaning is not established.
   - The attacker's handle (`attacker+200`) is stored at `+88`.
   - `sub_1A31480` adds a random jitter to the direction with the game LCG `1664525·x+1013904223` at
     `dword_4DD992C+4`. That is the same generator as ACU.
3. `comp = victim->vtbl[+72](victim, 96)`: component 96 is the one that receives the damage event.
4. `if (comp->vtbl[0](comp, evt)) comp->vtbl[1](comp, evt);` These are "can receive" and "apply".
5. `sub_18C95E0(evt);`

Run this only on the game that owns the victim, and send the result back as a health or death edge. That
`victim+112` in the action is the victim entity is an inference from the call shape.

## P6 lead: `TargetableComponent`

- Descriptor `0x2752BD8` (the class-table entry referenced from `0x2750D00`; corrected by the AC4Coop session), hash `0xB4347336`, size `0x5C`.
- Factory `0x48B970` → constructor `0x4885C0`, which sets the vtable to `0x1E455F8`. There is a second
  constructor or copy at `sub_4886C0`, and a clone at vtable slot 3 (`sub_48E530`).
- **Check at runtime** whether the local player's component list (entity `+40`, count `+46`, the pattern used in
  `sub_71C1F0`) holds an object with vtable `0x1E455F8`, and whether the puppet lacks one.
- If so, create one with the factory, attach it to the puppet and repeat the P6 measurement.

## Functions the mod has to create

ACU does these over its network layer. AC4 has no counterpart, so the mod adds them. Each one copies the ACU
behaviour named in its row.

| Mod function | Inputs | What it calls in AC4 | ACU behaviour it reproduces |
|---|---|---|---|
| `HostTicketArbiter::Request(pool, target, attacker)` → grant(duration) or refuse | Target and attacker stable ids (`coop/core`) | **Host:** decide with the capacity table. **Guest:** forward to the host | `RequestTicket_Master` handler `0x140A8C710`: capacity 1 per target, a random 2–4.6 s window, overflow chance only for pool 3 (ACU-RE-0106, live) |
| `ApplyTicketGrant(grant)` on both games | A grant event | Lets the guard's attack go ahead. The AC4 hook point is the `FightManagerv2` attack decision, to be found at runtime | `RequestTicket_Dispatch` `0x140A8C460`: the same table on both games |
| `ReleaseTicket(attacker, pool)` | — | Starts a per-holder cooldown of duration × 1000 ms | `ReleaseTicket_Dispatch` `0x140A8BBA0` / `sub_140B22E40` |
| `ForwardHit(victimId, attackerId, kind, dir)` | Sent by the game that does not own the victim | **Owner:** run the D-009 recipe above | `SendFightDamageEventToMaster` → owner rebuilds the event (ACU-RE-0092, 0106 obs 9) |
| `HealthEdge(victimId, life, dead)` | Sent by the owner | `CSrvNPCHealth_SetLife` `0x19FB4C0` on the other game | `RFCSetMasterLife`; dead bodies ignore damage (ACU-RE-0109) |
| `AwarenessReport(zoneId, playerIdx, level)` | Each game sends only its own player's state | Feeds the host's guards. Needs the P6 result above | `SetPlayerAwarenessZone` (ACU-RE-0107) |
| `ObjectiveState(id, state, epoch)` | Sent by the mission owner | Active, complete or failed, plus a reset epoch | Domino and coordinator master rule (ACU-RE-0112) |

## What AC4Coop should do with this

1. **One arbiter.** Treat the host's `FightManagerv2` and `ConflictLoopManager` as the only ones that decide.
   - On the guest, stop the local fight manager from granting attacks to host-owned guards. This is ACU's replica
     rule: the request is made, but only the owner's check passes.
   - Send the host's grants to the guest as events.
2. **Find the attacker-selection method at runtime.**
   - Hook `sub_71C1F0` once to get the world cache object, then read `+0x8DC` for the `FightManagerv2` instance.
   - Put a data breakpoint or memory watch on its attacker list while one guard engages, to find the selection
     method.
   - This replaces the static search, which stalled because AC4 has no RTTI.
3. **Copy ACU's numbers as the first defaults:**
   - one attacker per player target in the common pool;
   - a random 2–4.6 s window;
   - a cooldown of the same length on release;
   - an overflow roll of 0 for the common pool and 0.2 for pool 3 (ACU-RE-0106 live).

## Next steps (small and targeted)

- Read the `FightManagerv2` component's vtable from the instance found at runtime, then decompile its update method.
- Locate the AC4 equivalent of `FightDamageEvent` creation and the routine that applies it.
