# ACU-RE-0107 — How does a guard owned by one game perceive the other game's player?

Date / investigator / related task: 2026-11-29 / Claude (Opus 5.5), static (corpus + IDA read-only) / #85, AC4Coop
plan W3 (`docs/coop/AC4COOP_RE_PLAN.md` W3.1–W3.5)
State: partially established (static). The budget for this pass was cut, so several items are listed but not read.
- Established:
  - the stimulus director's witness messages are **NPC-to-NPC** handshakes routed through the director's owner;
  - awareness zones: **each game reports its own player's zone state**, and a zone's level is the maximum over all
    players;
  - `Request_RegisterNPC` registers **guards into detective areas**, not players as targets;
  - the 14 `HumanReplica` vtable overrides and what each does differently.
- Not established:
  - where the guard's sight test reads its target list, and whether `HumanReplica` is in it (**the core W3.1
    question stays open**);
  - detective ownership rule, high-alert-zone leader, alarm-bell ringer protocol, eagle vision (handlers not read);
  - nothing here was observed live.

## Provenance

Binary path / SHA-256 / image base / VA / RVA: captured mapped main image, SHA-256
`9a1124f1c4c368939ad3d08315b3dc968e6e48cc22f7b096f34a94a5e7380520`, image base `0x140000000`.

Corpus path and lines / export identity status: `E:/ReverseEngineering/Projects/Unity/ACU - Decompiled/<VA>.c`,
Hex-Rays pseudocode of the mapped image (match checked by the lead at two addresses).

Archive identity / byte range / range hash / file ID (hex string): not applicable.

Stored and decoded lengths / SHA-256: not applicable.

Tool/provider/version / evidence IDs or saved output:
- corpus files named per observation;
- IDA (idalib) on the mapped image, session `acu85`, read-only: `xrefs_to`, `find` (string), `get_bytes` (vtables),
  `decompile` (`0x1409FC460`);
- handler VAs, role guards and payload fields from `local/coop/message_handlers.json` (ACU-RE-0098) and
  `local/coop/message_payloads.json` (ACU-RE-0093). Guard code `n` there = `sub_141C53E20` on the director's net
  object (acts only when not a remote replica); `M` = entity master test.

Backend boundary: send mode 4 is the object-path case table of ACU-RE-0081 (owner: broadcast; replica: send to the
owner). Storm routing is not decoded.

## Result

### Observations

1. **Witness line of sight is a handshake between two NPCs, routed to the stimulus director's owner.**
   - Sender of `RequestWitnessHasLOS_RFC`: `sub_14054DCD0`. With a net object at director `+176` it sends mode 4,
     target −1; without one it calls the handler directly (corpus `14054DCD0.c`).
   - Its only caller `sub_1409107C0` is an AI state update (IDA xref `0x140910A1B`). On a 30000 × factor ms timer it
     takes the stimulus director (`sub_140549900(component+1000 → +96)`) and sends two handles: the entity at
     component `+1584` (the witness) and the requesting AI component at `+1000`. The same routine sends
     `RequestWitnessDangerSourceLKP_RFC` (`sub_14054DAB0`, xref `0x140910C20`) on a second timer.
   - Handler `sub_14054DC20` (no role guard): resolves the witness handle (`sub_1401720E0`); allocates an event
     (`sub_14044FFA0`, vtable `off_142EAB340`); writes the requester at event `+24` (`sub_140569520`); posts it to the
     witness entity's queue (`sub_141E2E640`).
   - The witness's state handler `sub_140921840` reads event `+24`. If its own byte `+1000` is set, it replies with
     `SendWitnessHasLOSPermissionToEngageEvent_RFC` (`sub_14054EC40`) and changes state (`sub_14275DD60`). That
     handler `sub_14054EBA0` posts an event to the requester.
   - The LKP reply `sub_140921570` sends `SendWitnessDangerLKPInfoEvent_RFC` (`sub_14054EA30`) with the 16 bytes at
     component `+1008` when byte `+1024` == 1. Its handler `sub_14054E980` copies them to event `+32` and posts.
2. **Awareness zones are reported per player by that player's game.**
   - `sub_1409FC460` (a zone component's update, decompiled in IDA) watches its occupant count (`+658`). When
     "occupied" changes against `+509`, it sends `SetPlayerAwarenessZone` (`sub_140A5D590`) with the zone, the player
     entity (`+216` of the zone's owner chain), the player's index (`sub_140D9B530` in the player list at
     `qword_1451B4C58 + 2896`), and the zone's level (`+496`). Otherwise it sends `ClearPlayerAwarenessZone`
     (`sub_140A4B980`).
   - The sender uses mode 4 on director net object `+560`, else calls the handler locally.
   - Handler `sub_140A5D3F0` (no role guard; acts only when `qword_1451B4C58+6376 → +133` is set and the level is
     non-zero): map at director `+80` keyed by zone id → map keyed by player → record `{int level, u8 player index,
     sender peer (msg ctx +24)}`.
   - `sub_140A4F250(director, zone, filter)` returns the **maximum level over all players' records**, optionally for
     one player. `sub_1409FC460` compares before and after levels and switches a feedback state (`sub_140C37880()`
     `+680`/`+728`/`+776`, meaning not traced).
3. **`Request_RegisterNPC` puts a guard into a detective area; it is not perception-target registration.**
   - Handler `sub_140A5BD10`: acts only when `sub_141C53E20(director+208 → +56)` passes (owner). It finds the area whose
     list (`area+96`, u16 count `+106`, stride 32) holds handle `a2` (`sub_140A4E860`; areas at director `+144`,
     stride 512, u16 count `+154`). If NPC `a3` is not in the area's member list (`area+305`, stride 24, count `+10`;
     `sub_140A61BE0`), it adds it (`sub_1402739D0`).
   - `Request_DeRegisterNPC` `sub_140A5BCA0`: owner-only; removes the NPC from the first area holding it
     (`sub_140A615E0`).
   - Sender `sub_140A5BD90`, called only from `sub_140979650` (IDA xref `0x1409796F1`, not read).
4. **Detective ownership is decided on the director's owner.** `sub_140A5A420`: owner guard, director lock `+96`,
   then `sub_140A5A190(director, msg)` (not read).
5. **Other senders found** (IDA xrefs, bodies not read): `RequestGuardStateNetwork` ← `sub_140A5AF30` ←
   `sub_140A5A620`; `RequestHighAlertZoneLeader_RFC` ← `sub_140A5B4E0` ← `sub_14095BBD0`, `sub_14095C400`.
   `GuardMigratedNetwork`, `ClearGuardStateNetwork` and `RequestDetectiveOwnership_RFC` handlers are referenced only
   from the registration table `sub_140ADF500`.
6. **`NetStimulusAIWorldComponent` is a net carrier.** `sub_1411145F0` registers its class name
   (`sub_141C68500`) and three members (`sub_141C42310`, `sub_141C42370`, `sub_141C42550`) on the net layer. No body
   registration is visible there.
7. **`HumanReplica` overrides 14 of `HumanBase`'s 43 slots.** Vtables from IDA bytes: `HumanReplica` `0x142F18FC0`,
   `HumanBase` `0x142F17750` (found as the table holding `0x141EB1C50` at slot 13).

   | Slot | HumanBase | HumanReplica | Difference |
   |---|---|---|---|
   | 0 | `0x140BF9DA0` | `0x140BF9E80` | destructor; sets four vtables (ACU-RE-0092 obs 12) |
   | 2 | `0x140C0D460` | `0x140C0E810` | thunk to the base body: same behaviour |
   | 3 | `0x140C08090` | `0x140C091E0` | clone: allocates the `HumanReplica` type (`off_143DD6C98`) and runs the base copy |
   | 5 | `0x140C12D40` | `0x140C12D70` | type getter: `off_143DD6C98` instead of `off_143DD6650` |
   | 13 | `0x141EB1C50` | `0x141E6D4E0` | base work removed (null) |
   | 14 | `0x140C20960` | `0x140C20BF0` | base init (creates the `+1816`…`+1840` sub-objects) then drives `+456` (`sub_140C1D020`) |
   | 15 | `0x140C1B980` | `0x140C1BA20` | thunk to the base body |
   | 16 | `0x141EC3190` | `0x141E6D4E0` | base work removed (null) |
   | 17 | `0x140C0AC20` | `0x140C0AC50` | skips `sub_141EB5D90` (re-arms 5 slot records at `+392`, stride 80); keeps `+1808` call |
   | 19 | `0x140C0B4E0` | `0x140C0B510` | skips `sub_141EB7300` (clears 5 records and resets an `+448` attachment); instead updates 34 records from the `+456` sub-object (`sub_14131D550`) |
   | 30 | `0x141EC18C0` | `0x140C26F70` | interface query: id 6 → `this+456`, id 64 → `this+2448`, else base |
   | 32 | `0x141E6D4E0` (null) | `0x140C215D0` | behaviour reset drives `+456` (`sub_140C1D020`) |
   | 39 | `0x140C2F350` | `0x140C2F360` | stores byte `+1856` and also writes `!byte` to `+41` of an object looked up by `sub_141CD0A00` |
   | 40 | `0x1402900E0` | `0x140C2B190` | base only releases a handle; replica resolves the entity, takes position/direction (defaults from its transform) and calls `sub_140EAF780` (14 arguments) |

   None of the 14 slots touches the awareness or stimulus directors directly in the bodies read. The string
   `"HumanReplica"` (`0x142F17220`) has no code reference.

### Inferences

- **No message reports "my player was seen".** Of the 84 awareness messages, the witness messages pass a request
  between two NPCs, and the zone messages carry occupancy, not sight. So the sight test itself most likely runs on the
  guard's owner against bodies present in its world, the remote player's `HumanReplica` included. This is not proven:
  the target list was not found. `CSLineOfSightNetData_UpdatePlayerLineOfSight` (master-guarded, `0x140A6B5C0`) and
  `StealthAssassinationWasSeen_RFC` are the two messages that could carry a sight result and were not read.
- **Shared awareness is built from per-player facts plus an owner arbiter.** Zone level = max over players; detective
  roles, area membership, high-alert leaders and tickets are decided on a director's owner.
- **The `HumanReplica` difference is in its driver sub-object `+456`** (interface id 6), which replaces two base
  per-frame updates. Whether that sub-object exposes the body to perception was not read (`sub_140C1D020`, 2,700
  bytes).

### Implementation choice (`coop/core` and AC4Coop)

- `coop/core`: `AwarenessZones` keyed by `(zone, player)` with `level`; zone level = max over players. Each game sends
  only its own player's enter/leave/level.
- Director-owned roles (area membership, detective, high-alert leader, alarm ringer) arbitrated on one peer, same shape
  as the `TicketArbiter` of ACU-RE-0106.
- NPC-to-NPC requests (witness LOS, LKP) addressed by entity id and delivered as events to that NPC on the game that
  receives them.
- For AC4's P6 wall: since ACU shows no "seen" report route, AC4 should keep the puppet-perceivable experiment as plan
  A and add a **message route as plan B**: the guard owner's game sends `detect(guardId, playerId)` when its local
  test against the puppet would fire; the remote player's game raises its local awareness for that guard. That route
  is an implementation choice, not an ACU rule.

### Unknowns and next checks

- **The target list** of the guard's sight test, and whether `HumanReplica` is in it. Next static step: callers of the
  player list `qword_1451B4C58 + 2896` (`sub_140D9B3C0`/`sub_140D9B530`), and `sub_140C1D020`.
- Not read: `sub_140A6B5C0` (UpdatePlayerLineOfSight), `sub_140A5DC20` (StealthAssassinationWasSeen),
  `sub_140A5A190` (detective rule), `sub_140A5B090` (high-alert leader), all 12 AlarmBell handlers, NetEagleVision,
  CSrvFactionInteraction, AwarenessPostConflict, GcLHealthNetData.
- **Live hooks** (plan S5, host owns the guard, joiner approaches):
  - `0x14054DC20` entry on both games: `rdx` = witness handle, `r8` = requester handle; expect it only when NPCs
    co-ordinate, not on first sight of a player;
  - `0x140A5D3F0` entry: `rdx` = zone, `r8` = player handle, `r9b` = player index, `[rsp+28h]` = level; expect the
    joiner's zone entries to arrive from the joiner;
  - `0x140A6B5C0` entry: log `rdx`/`r8` and the caller, to see which game reports line of sight;
  - `0x140C1D020` entry on the joiner's replica of the host player: confirm it runs per frame.

## Reproduction status

Static. Each observation names its corpus file or IDA query.
