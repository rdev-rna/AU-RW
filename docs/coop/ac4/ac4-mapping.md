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
| A hit on a body the other game owns is forwarded; only the owner applies it; health returns as an edge (0092, 0106 live, 0109) | `CSrvNPCHealth_SetLife` `0x19FB4C0` (life `+0x5C`), `CSrvNPCHealth_GetLife` `0x1BFF520`. These are AC4Coop's names. | Apply site known (AC4Coop) |
| Each game reports its own player's awareness-zone state; sight is tested on the guard's owner (0107) | `AI_Detection_GetStateName` `0x13DD550`, `AIAlertState` (`+0x40` detection bits, `+0x146` alerted). These are AC4Coop's names. | Partial |
| Enemy identity = spawner/coordinator id + wave + slot; placement comes from mission data on each game (0113, 0114) | not mapped | Open |
| Objectives: active, complete or failed, plus a reset epoch; the master decides (0112) | not mapped | Open |

`ticket`/`ticketTTL` strings in AC4 belong to a network keep-alive config parser (`sub_E47DB0`), not to combat.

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
