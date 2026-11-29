# ACU-RE-0115 — Who owns a mounted weapon, a vehicle or a world object in ACU co-op, and whose hit counts?

Date / investigator / related task: 2026-11-29 / Claude (Opus 5.5), static (corpus + IDA read-only) / #85, AC4Coop plan
W9 (naval patterns, `docs/coop/AC4COOP_RE_PLAN.md`)
State: partially established (static). The work was cut short by budget.
- Established:
  - Rift GcL objects use one owner rule: requests run only on the object's owner, and solo play applies them locally.
  - An NPC gunner's enter, fire and reload commands come from the NPC's owner and run only on replicas.
  - Mounted-weapon components replicate a small stamped state from their owner.
  - One Rift weapon's hit builds an ordinary damage event and posts it to the victim.
  - Carriages have no net class. They replicate through the driver's `NetHumanIntention` messages.
  - `NetStaticEntitySynchronisation` is a stamped position-and-rotation state.
- Not established:
  - the meaning of the mounted-weapon fields;
  - whether the impact callback runs on every game;
  - weapon health;
  - whether the `UnitTest_RFC_*` registrations can run in retail;
  - what `NetEntityObject` creates;
  - doors and destructibles.
  - Nothing here was observed live.

## Provenance

Binary path / SHA-256 / image base / VA / RVA: mapped main image, SHA-256
`9a1124f1c4c368939ad3d08315b3dc968e6e48cc22f7b096f34a94a5e7380520`, image base `0x140000000`.

Corpus path and lines / export identity status: `E:/ReverseEngineering/Projects/Unity/ACU - Decompiled/<VA>.c`,
Hex-Rays pseudocode of the mapped image. Files are cited by VA below.

Archive identity / byte range / range hash / file ID (hex string): not applicable.

Stored and decoded lengths / SHA-256: not applicable.

Tool/provider/version / evidence IDs or saved output:
- IDA (idalib) on the mapped image, session `acu85`, read-only. Used for string search (`find_regex`), xrefs and
  one disassembly.
- Inventory: `local/coop/coverage_systems.json`, `message_handlers.json` (ACU-RE-0098),
  `message_payloads.json` (ACU-RE-0093), `memento_codecs.json` and `net_protocol_atlas.json` (ACU-RE-0072).

Limitations:
- Hex-Rays stops at `sub_140185AC0` in several apply functions. It treats that function as noreturn: for
  example `0x141AE42D0` (disassembly: stack set-up, then a call at `0x141AE42FA`), `0x14069CB50`, `0x14068C5E0` and
  `0x14071CBD0`-family bodies. The bodies after that call were not read.

## Result

### Observations

1. **Rift GcL objects: requests go to the owner.**
   - Every master-guarded Rift GcL handler tests the GcL object's net object at `+16`. It runs when there is no net
     object, or when `entity+212 & 0xC0000 == 0x40000` (master, the same test as ACU-RE-0106 obs 9).
   - Examples (corpus):
     - `0x140331A70` (`AttackPlayer`): stores the target player handle at `+112` and sets `+120` = 1.
     - `0x14033A620` (`NetSetTargetPlayer`): writes the target into slot `a2` of the array `+116` (count `+126`).
     - `0x140AC4EF0` (`RequestOutpostMaster`): when `+104` is `-1`, it stores the requester value from the message
       (`msg+24 → +24`). So **the first claim wins**, and later claims are ignored.
   - Each sender shares one shape (`0x140AC4F30`, `0x140331AE0`, `0x140331930`, `0x140333870`, `0x1403452F0`,
     `0x14033A670`):
     - with a net object at `+88`, it builds `"<Msg>MSG_NetProtocol_ID"` and sends it with options byte 1 and value 4;
     - without one, it applies locally through the same guard.
   - The routing is decided by the receiving handler's guard, not by the sender. The options value 4 is identical
     for owner-bound and replica-bound messages here, so it is not read as a destination.
2. **An NPC gunner: the owner decides, replicas follow.**
   - The `NetBehaviorAI` Rift handlers (`EnterRiftWeapon` `0x1406999B0`, `Start/StopFiring`
     `0x1406D3730`/`0x1406D3A80`, `StartReloading` `0x1406D31C0`, `Enter/ExitRiftMachineGun`,
     `BeginRiftThreatImpact` `0x14068C7E0`) apply only when `entity+212 & 0xC0000 == 0x80000` (replica).
   - `EnterRiftWeapon` stores the weapon handle at NBAI `+2032`, then calls `sub_14069CB50`.
   - `StartFiring` calls `sub_141AE42D0(NBAI+1024)`.
   - Senders (`0x140699A70`, `0x1406D3780`, `0x14068C870`) send when NBAI `+2144` is set, else apply locally.
3. **Impacts on an NPC go to its owner.**
   - `TryRiftThreatImpact` (`0x1406D8AE0`) runs when the NPC is **not** a replica, and calls `sub_1419F3C70`.
   - Payload (0093): vec3 `+0x30`, u32 `+0x40`, u32 `+0x44`.
   - The literal `TryRiftThreatImpactMSG_NetProtocol_ID` has xrefs only from registration tables (`0x14069F200`,
     `0x1406ADE30`, `0x140738E30`, `0x14074EAD0`). The network sender was not found.
4. **Player-side Rift weapon intentions** (`NetHumanIntention_UseRiftWeapon` `0x1407385F0`,
   `StartFiringRiftWeapon` `0x140735D60`, `SetRiftWeaponAimingAngle`, `Stop/StartReloading`, `LeaveRiftWeapon`)
   - They have no role guard (0098).
   - `UseRiftWeapon`'s sender (`0x140738630`) applies locally first when intention `+1816` is null, then sends.
   - Payloads: `UseRiftWeapon` u64 `+0x30` (weapon handle); `StartFiringRiftWeapon` u64 `+0x30`, vec3 `+0x40`,
     bool `+0x50`; `SetRiftWeaponAimingAngle` three f32.
5. **Mounted-weapon components replicate a stamped state.**
   - `RiftWeaponComponent`, `RiftMachineGunComponent`, `RiftCrossbowComponent`, `RiftFighterPlaneGunComponent`
     and `RiftSearchLightGunComponent` share read `0x14051B3F0` and write `0x1405314E0`.
   - The write sends vec3 `+0x180`, and u32 `+0x208` and `+0x20C`, marking each dirty on change.
   - The read applies only if the message stamp is `>=` the stored one (`+0x244`).
   - The automatic machine gun has its own read (`0x140516650`), with the same fields and stamp `+0x330`.
   - The ballistic weapon (`0x1405192B0`/`0x1405194B0`) carries more vec3 and f32 fields from `+0x380`.
   - Bind example: `0x1404F9140` registers memento id `734583214` (`0x2BC8D9AE`) and stores the net object at
     `+584`.
   - Health is not among these fields.
6. **A Rift weapon hit is an ordinary damage event at the victim.**
   - The callback `sub_140518A70` is installed at `+1280` by the constructor `sub_140517260`. That constructor sits
     in the Rift weapon address range; the exact class is unconfirmed.
   - On event kind 5 (`+32`), with the attacker at `+48`, the callback:
     1. applies a per-target cooldown (`+796` = 0.5);
     2. for each victim, picks the damage `+784` (12.0) or `+788` (300.0) by victim kind (`entity+0xD4 & 7` = 1 or 2);
     3. builds a damage event (`sub_140BB6230`, `sub_140BDE1D0(ev, 23, dmg, attacker, 0, 0, 41, 0, 1)`);
     4. posts it to the victim (`sub_141E2E640`).
   - There is no role test inside the callback.
7. **Carriages have no net class.**
   - A string search (`find_regex` over net, replica, memento or protocol names combined with vehicle, rider,
     horse, carriage, wagon or mount) finds only `NetHumanIntention_NavigateOnVehicleToPatrolPoint` and
     `GcLMcPlayerGotoNetData_SetVehicleConditionMet`.
   - The local systems exist (`VehicleManager`, `RiderVehiclePair`, `SpawnVehicleParams`, `NavigateOnVehicle*Logic`,
     Havok `hknpVehicle*`).
   - The driver's intentions `FlickReins` (`0x14071D700`), `PullReins` (`0x140731DF0`, u64 `+0x28`) and
     `NavigateOnVehicleToPatrolPoint` (`0x14072E480`) set intention `+1624` = "driver is a replica", then start the
     intention.
   - `NavigateOnVehicle...` also calls `sub_14111A360(sub_141D50760(), …)` when the driver entity has `+96`.
   - Payload: six vec3, four handles or u32, five f32 and three bools (0093).
   - `SetVehicleConditionMet` (`0x140327F70`) is master-guarded. It sets a per-player flag and re-evaluates
     (`sub_140328170`).
8. **World objects.**
   - `NetStaticEntitySynchronisation` (bind `0x14074E9D0`, id `0x0C6A0947`) writes a packed position through three
     encoders, an f32 and a quaternion (`0x14075DCB0`).
   - The read (`0x14075DC50`) applies `+16` (position) and `+32` (quat) only if the stamp is `>=` `+48`.
   - The bind's only code xref is the thunk `0x1405B4020`, with no further xrefs, so the owning class is not
     identified.
9. **`test`.**
   - Four `UnitTest_RFC_*Static*` messages have static RFC registrations (atlas `static_rfcs`). Their register
     functions are `0x141F88D20`, `0x141F88E40`, `0x141F88AE0` and `0x141F88C00`, with unregister functions
     `0x141F7D5E0`…`0x141F7D7C0`.
   - Handlers: `TestBroadCastObject`/`TestBroadCastStatic` use the shared no-op `0x141E6D4E0`; the others use
     `0x141F8DCA0`…`0x141F8DDA0`.
   - The callers of the register functions were **not** checked, so retail reachability is open.
10. **`pvp`.**
    - `GcLPvPEavesdrop*` handlers are master-guarded (`0x140330270`…`0x140331720`).
    - The `GcLPVPGameStartFlow` counters are unguarded; `AddPlayerCabal` is master-guarded (`0x140AB74E0`).
    - Competitive-mode lobby logic only.

| Item group | Handler | Guard | Effect |
|---|---|---|---|
| GcLRift* requests (relay, threat, soldiers, probe, falling voxel, outpost) | `0x140331A70`, `0x14033A620`, `0x140AC4EF0`, … | owner (`+16` master or none) | owner writes the Rift logic state |
| GcLRift* unguarded (AgentFullyDead, RequestRespawn/Teleport, ChangeGameplayState, Dematerialize, SucceedCoordinator, ScoreEvent, probe data) | `0x140331920`, `0x14033ABE0`, `0x140333730`, … | none | applied on every receiver |
| GcLRiftVoxel Init/Start/Stop | `0x141E6D4E0` | — | no-op |
| Rift weapon component states (7) | read `0x14051B3F0` | stamp ≥ | owner's vec3 and two u32 |
| GcLRift* NetData states (15) | `memento_codecs.json` | stamp | Rift logic |
| NBAI Rift weapon commands (outside scope) | `0x1406999B0`, `0x1406D3730` | replica | replica copies the owner's gunner |
| NBAI TryRiftThreatImpact (outside scope) | `0x1406D8AE0` | not replica | impact applied by the NPC's owner |
| Carriage intentions (outside scope) | `0x14071D700`, `0x140731DF0`, `0x14072E480` | flag only | driver command replayed |
| NetStaticEntitySynchronisation | read `0x14075DC50` | stamp ≥ | position and quat |
| NetEntityObject / Descriptor | — | — | not decoded |
| PvP (15) | `0x140330270`…, `0x140AB74E0`… | mixed | competitive lobby |
| UnitTest_RFC_* (9), RFC bases (2) | `0x141F8DCA0`…, `0x141E6D4E0` | none | test or base classes |

### Inferences

- **The vehicle is not the owned unit; its driver is.**
  - ACU replicates the NPC driver's commands. Each game then drives its local carriage from them.
  - No vehicle transform or vehicle health state was found.
- **Mounted weapon: the operator's owner fires.**
  - For NPC gunners, the owner sends enter, fire and reload, and replicas replay them.
  - The weapon component also sends a small stamped state from its own owner. That is probably the aim and the
    state counters, but the field meanings are unverified.
- **Whose hit counts.**
  - Impacts on an NPC are applied by the NPC's owner (obs 3), as for melee (0106 obs 9, 0092 obs 14–15).
  - The weapon callback posts a normal damage event, so the ordinary forward-to-owner route most likely applies.
    Whether the callback also runs on a replica weapon (a double hit) is open.
- **Health authority of an owned object (AC4 D-004).**
  - No ACU object of this kind has its own replicated HP. Health replicates only for characters, from their owner
    (`RFCSetMasterLife`, 0092 obs 11).
  - So the ACU rule is: one owner applies damage and sends the resulting health. It is not a mirrored HP field
    written by both games.

### Implementation choice (`coop/core` and AC4Coop)

- **Ship = owned entity with a stamped state.** The owner sends transform and hull HP with a sequence stamp. Receivers
  apply only newer stamps (the `>=` rule of obs 5 and 8). Damage to a ship that this game does not own is forwarded to
  the owner, as in combat C2.
- **Cannons = commands from the operator's owner.** Send `use`, `aim(angles)`, `fire(target, point)` and `reload`
  as events. Replicas replay them visually and never apply hits.
- **Claims are first-wins on the owner** (obs 1, `RequestOutpostMaster`): use it for "who is at the helm" or "who
  mans this gun".
- **Crew** = migrating NPCs (0097/0103); **boarding** = a fight-director hand-over (0106).

### Unknowns and next checks

- Meanings of weapon `+0x180`, `+0x208` and `+0x20C`, and whether the impact callback runs on replicas.
- The class constructed by `sub_140517260`; weapon health; doors (`GcLDoorInteractNetData`, interaction system);
  destructibles and ragdolls. The `physics_ragdoll_destruction` checklist item stays open.
- Callers of the `UnitTest_RFC` register functions (`0x141F88D20` and the other three); the verdicts pattern note
  stays open.
- The owning class of `NetStaticEntitySynchronisation`, and what `NetEntityObjectDescriptor` creates.
- **Live hooks to run** (Rift mode or a mission with a mounted gun, two games):
  - `0x14051B3F0` entry: `rcx` = component, `rdx` = message. Log `[rdx+0x50]` (stamp), `[rcx+0x180]`,
    `[rcx+0x208]`, `[rcx+0x20C]` before and after. Expect: it fires on the non-owner only, with rising stamps.
  - `0x140518A70` entry, on both games: log `rcx`, `[rdx+0x20]` and `[rdx+0x30]`. A double hit shows as both
    games entering with the same victim.
  - `0x1406D8AE0` entry: `rcx` = NBAI; read `[[rcx+1032]+212] & 0xC0000`. Expect `0x40000` (owner) when the body
    runs.
  - `0x14072E480` entry (carriage driver): `rcx` = intention; read `[[rcx+1312]+212]`. Expect a hit on the replica
    game only.

## Reproduction status

Static, partial. Each observation names its corpus file or IDA address above.
