# ACU-RE-0114 — How does ACU make the same NPC exist on both games, and who arbitrates crowds and interactive objects?

Date / investigator / related task: 2026-11-29 / Claude (Opus 5.5), static (corpus + IDA read-only) / #85, AC4Coop
plan W1.1, W1.2, W1.4, W1.5 (`docs/coop/AC4COOP_RE_PLAN.md`); systems `crowd`, `npc_ai`, `interaction`.
State: partially established (static). The work was stopped early by a budget cut.
- Established:
  - how a networked entity's id is built (from the data file id for placed entities; from the owner's id plus a
    slot for child entities);
  - the child-entity creator pair: the owner creates and writes master, and the other game builds a replica from a
    creation record that carries the same id;
  - roles are written when an entity is instantiated, from a flag in the instantiation record;
  - there is no "spawn NPC" message in the network atlas;
  - the owner-copy / local-copy pattern of interactive-object handlers.
- Not established:
  - the mission-NPC spawner itself (which creator a `Coord_Spawn_*` coordinator calls);
  - who sets the instantiation record's role byte;
  - the game-side handler of Storm's `CreateReplicaEvent` / `DeleteReplicaEvent`;
  - what triggers the give-to-any-peer fallback `sub_141C43390`;
  - the senders of the interaction messages.
  - Nothing here was observed live.

## Provenance

Binary path / SHA-256 / image base / VA / RVA: mapped main image, SHA-256
`9a1124f1c4c368939ad3d08315b3dc968e6e48cc22f7b096f34a94a5e7380520`, image base `0x140000000`.

Corpus path and lines / export identity status: corpus `<VA>.c` under `ACU - Decompiled/`, Hex-Rays pseudocode of the
mapped image. The files read are named by VA below.

Archive identity / byte range / range hash / file ID (hex string): coordinator names only, from the asset index
(version 2026-10-22.1, type label `Entity`, confidence `crc-name`). Examples:
`FRV_Coord_Toy_Agressors_Guardpost_4Guards_TempleGate_001` `000000215333b5db` (`DataPC_ACU_Paris.forge`),
`ACU_AC107_Coord_Spawn_Ambush_001` `00000022ac61c393` (`DataPC_ACU_Paris.forge`).

Stored and decoded lengths / SHA-256: not applicable.

Tool/provider/version / evidence IDs or saved output:
- IDA (idalib) on the mapped image, database `acu85`, read-only: string search, xrefs and decompiles.
- Handler VAs and role guards come from `local/coop/message_handlers.json` (ACU-RE-0098). Message names come from
  `local/coop/net_protocol_atlas.json` (ACU-RE-0072).

Backend boundary: Storm's replica create and delete were located as type records only. They were not decoded.

## Result

### Observations

1. **A networked entity's id comes from its data identity** (`sub_141C3A230`).
   - For an entity, it reads `v = [entity+304]+16`.
   - If `v` is outside `0xF0000000..0xF7FFFFFF`, the id is `(v & 0x7FFFFFFFFFFFF) << 7`. Placed data entities get this
     form, so their id derives from the file id.
   - Otherwise it calls `sub_141C71FC0`, which has two cases:
     - when entity `+136` has bit `0x40000000000000`, a world virtual (`[world+1272]` vtable `+120`) returns a 16-bit
       value and a 16-bit index, and the id is `((hi << 16 | lo) & mask) << 7 | 2`;
     - otherwise it returns the id already stored in the net component at `+528`.
   - `sub_141C3A230` has 56 code callers (IDA), including the fight director (`sub_140A8D350`) and the child creator
     below.
2. **Child entities take the owner's id plus a slot.**
   - `sub_141C471A0(id, out, k)` returns `id + (k << 58)`.
   - Its only two callers are `sub_1419F2DE0` and `sub_140CE5BD0` (IDA).
3. **The child-entity creator writes the id and the role** (`sub_140C1E360(owner, netId, isMaster, pos, record, a6)`).
   It:
   1. instantiates from the record's template (`[record]+0x88`), or a default at `qword_1451B4C58+4184`
      (`sub_141CC3230`, which ORs `0x800014` into entity `+136`);
   2. stores `netId` through `sub_141C72490(netcomp+32, netId)`. That function notifies listeners with the old and
      new id and writes it at `netcomp+528`, the field `sub_141C71FC0` reads back;
   3. sets role bits 18–19 to `2 - (isMaster != 0)`;
   4. places the entity (`sub_1420F7540`), adds it to the owner's world (`sub_141CBEC30`) and starts its behaviour
      (`sub_140D0AAD0`).
4. **The owner creates, and the other game builds from a record.**
   - The local path is `sub_1419F2DE0`:
     - id = owner id (`sub_141C3A230(owner = a1+7304)`) + `((2·(counter mod 31) + 1) << 58)`;
     - the counter is at `a1+7024` and is incremented on every call;
     - it passes `isMaster = 1`.
     - Its callers `sub_141988870` and `sub_1419C7610` are reached only when the owner entity is not a replica:
       `sub_141914F40` returns on `0x80000`, and `sub_1419C7610` sets `*a4 = 1` and returns on a replica owner.
   - The record path is `sub_14191A730`:
     - it copies record fields (`+0`, `+24`, `+48`, `+72`…`+92`, byte `+96`) into the component's slot;
     - it sets a 300 m radius (`sub_140CD82A0`);
     - it calls `sub_140C1E360` with **`netId = record+104`** and `isMaster = 0`.
     - **Correction to ACU-RE-0092 obs 17:** `+104` is the net id passed to the id setter, not a template.
   - The component's mode at `a1+3380` takes the values 5, 13, 18, 19, 25 and 30 (`sub_1419C6A70`). This family
     creates tool-like children of a character, not mission NPCs (0092 obs 17 agrees).
5. **A second derived-id creator inherits the role.**
   - `sub_140CE5BD0` gives the child the id = owner data id + `(1 << 58)`.
   - It copies role bits `0xC0000` from the owner entity (`[a1+256]+212`) instead of choosing them.
   - Its callers are `sub_140CE5690`, `sub_140D053B0` and `sub_140D15D20`. They test distance radii at `+280`…`+292`
     against nearby entities, an area-effect family, not NPCs.
6. **The generic instantiation writes the role from a record flag.**
   - `sub_141CD0470(builder, isReplica, b)`:
     - uses the builder's replica template (`+240`) when `isReplica` is set and that template exists, else `+232`;
     - writes the role: replica `0x80000` or master `0x40000`.
   - Its callers `sub_141CC1260` and `sub_141CC1D80` pass record byte `+28` as `isReplica`.
   - The callers of `sub_141CC1D80` are `sub_1413F2FE0`, `sub_1413F3550`, `sub_141CC1C90` and `sub_1420814D0`. They
     were not read.
7. **A role can be demoted after creation** (`sub_140CAC400`, vtable-referenced).
   - It applies to an entity that is not a player (kind ≠ 1) and not already a replica.
   - When its net object answers `sub_141C50B40` and the net object's virtual `+200` returns a record whose byte `+9`
     is 0, it sets role replica and posts an event.
8. **Storm replica events are only type records.**
   - `CreateReplicaEvent` (type function `sub_141B74E40`), `ReplicaCreatedEvent` (`sub_141B790C0`),
     `DeleteReplicaEvent` (`sub_141B75070`) and `MasterDeleteReplicaEvent` (`sub_141B76DF0`).
   - Each is referenced from Storm registration (`sub_141BB0740`, `sub_141BC1DA0`, `sub_141B38xxx`).
     `DeleteReplicaEvent` is also referenced by `sub_141BAB590`, and `MasterDeleteReplicaEvent` by `sub_141BAB020`.
   - No game-side consumer was identified.
9. **No NPC spawn message exists.**
   - The atlas has no message that creates an NPC.
   - The spawn-related messages are `GcLGuardAmbushNetData_SetWavesToSpawn`, `GcLAbstractNetData_SetForceUnspawnEnabled`,
     `EventController_HandleBulkEntitySpawnedNetworked` and `StimulusDirector_OnBulkSpawninigFinished`.
   - The binary has no `Coord_Spawn` or `FRV_Coord_Toy` string. These are data entities (`Entity` resources in the
     Forge archives, from the asset index).
10. **The fallback give-to-any-peer.** The scan finds `sub_141C43390` called only from `sub_141C43330` and
    `sub_141EB1740`, as in ACU-RE-0103 obs 6. Its trigger was not found.
11. **Crowds are local; their events are owner-guarded.**
    - The live census (ACU-RE-0092 obs 17) found nearly all NPC humans to be local masters on both games.
    - The `EventController_*Networked` handlers run only when the controller is not a replica (`sub_140D9EC40` →
      `sub_141C53E20`).
    - `CreateCrowdEventNetworked` (`0x140488B80`):
      - is refused when byte `+344` is set or `sub_1404918B0` refuses;
      - takes the first free slot in the list at `+72` (count `+82`);
      - branches on message `+36`: 2 → `sub_1404900B0`, 1 → `sub_140488E90`.
    - `HandleBulkEntitySpawnedNetworked` and `StartCreationProcessOnOwner` decompile only up to a lock (`sub_140185AC0`
      is shown as noreturn). The second runs only when a session value (`qword_145212F48+32`, virtual `+216`) equals
      message argument 4.
12. **Interactive objects keep an owner copy and a local copy.** The owner test is `entity == 0 ||
    (entity+212 & 0xC0000) == 0x40000`. The peer is `[msg+24]+24`. The handlers clear `[msg+24]+17` after an owner
    write.

    | Item | Handler | Guard | Effect |
    |---|---|---|---|
    | `GcLInteractNetData_AddPlayer` | `0x140AB2B60` | owner | msg byte 0 → `+132` = 1; owner adds the peer to the set `+120` |
    | `…_PostMigrationRemovePlayer` | `0x140AB65F0` | owner | msg byte 0 → `+132` = 0; owner removes the peer from `+120` |
    | `…_RemovePlayer` | `0x140AB67C0` | none | resolves the entity; `sub_140E841D0(component, peer)` |
    | `…_PlayerInteracting` | `0x140AB5590` | local + owner | slot `a2`: `+28` = peer when count `+66` = 0; add peer to `+56`. Local table `+108`, owner table `+96` |
    | `…_PlayerInteracted` | `0x140AB5310` | local + owner | add peer to slot set `+68` when slot `+16` is set or count `+78` = 0 |
    | `…_PlayerReady` | `0x140AB5EC0` | local + owner | add peer to `+32`; `+24` = −1; **first ready** `+20` = peer if still −1 |
    | `…_InteractionConfirmed` | `0x140AB3340` | owner | msg flag → `+153`; owner `+152` = 1 |
    | `GcLDoorInteractNetData_SetInteractionStateInUse` | `0x140AA2260` | local + owner | all: handle `+144`, state `+168` = 2, peer bits `(msg+8 >> 2) & 0x1F` at `+172`. Owner: `+128` = 2, handle `+104`, peer `+132` |
    | `GcLCollectableNetData_SetInteractionInUse` | `0x1402BE7D0` | local + owner | same shape: `+180`/`+152`/`+184`; owner `+132`/`+104`/`+136` |
    | `GcLLockPickingNetData_SetPlayerHandle` | `0x1402F0BE0` | local + owner | handle `+152`, peer `+176`; owner handle `+104`, peer `+128` |
    | `GcLLockPickingNetData_InteractionConfirmed` | `0x1402EEDE0` | local + owner | `+184` = 1; owner `+136` = 1 |
    | Other Door/Collectable/LockPicking/Interact setters, `InteractionComponentNetData_SetState` | see `message_handlers.json` | owner (ACU-RE-0098) | not read in depth |

13. **Other per-class guards** (from ACU-RE-0098's table, handlers not read in depth):
    - `AILockSettings_Add/RemoveOwner_RFC`: not-replica guard (`0x140D9EC54`).
    - `NetFakeCrowd_RFCRequest*` and `RequestNetData`: net-object guard.
    - `NetBulkManager_RequestExistingAllClients`, `SendClientsValidation` and `SendRegisterNewClient`: net-object
      guard.
    - The `GcLCrowdEventNetData_*` and `CrowdLifeZone*` updates: owner.
    - `NetAIUIHelper_*`: unguarded, so every game shows the icon. Three share the no-op `0x141E6D4E0`.
    - `ReactionHandlerNetData_*` and `GSrvGroupFormationNetData_*`: unguarded.

### Inferences

- **Two creation rules coexist.**
  - **Placed (data) entities bind by data identity.** Every game loads the same world data, so they compute the same
    id (`fileId << 7`). The role comes from the instantiation record (obs 6) or a later demotion (obs 7). This matches
    0092's live result: mission coordinators and NPCs exist on both games and only their roles differ.
  - **Runtime children are created by the owner.** The other game builds a replica from a record carrying the same
    id (obs 4). The id is deterministic (owner id + slot), so a lost record can be matched again later.
- **Mission NPCs are probably the first kind**, because no NPC-spawn message exists (obs 9). Coordinators replicate
  their state (waves, coordinator state, force-unspawn), each game instantiates from the same data, and the ids match
  by construction. The NPC creator under `Coord_Spawn_*` was not found, so this stays an inference until hook S1.
- **The identity key is a net id = data id `<< 7`, or a parent id + (slot `<< 58`).** It is not a pointer, a manager
  index or a hash of the archetype.
- **Systemic guards (`FRV_Coord_Toy_*`) are data entities too.** They should bind the same way, by inference only.
- **Interaction arbitration is the object owner's.** Every game writes a local mirror for display. Only the owner's
  copy (`+96`/`+104`/`+128`…) is authoritative:
  - "ready" is first-writer-wins (`+20`);
  - "in use" is last-writer-wins, with no capacity check, like ACU-RE-0106's melee locks.
- **Not replicated:**
  - crowd humans (local masters per game);
  - their bulk reactions are not bodies: stimulus events (danger, victim, attractor, replace) are broadcast and each
    game's crowd reacts locally;
  - staged crowd events are created and resolved on the controller's owner.
- **AC4's guard-spawn crash.** ACU never sends a crowd member as a networked NPC. Networked NPCs and children go
  through:
  - template instantiation (`sub_141CC3230` or `sub_141CD0470`);
  - add to world (`sub_141CBEC30`);
  - start behaviour (`sub_140D0AAD0`).

  The crowd spawn route is not used for them.

### Implementation choice (`coop/core` and AC4Coop)

- **Identity:** `NetId = dataId << 7` for placed spawners and coordinators, and `childId = parentId + (slot << 58)`
  for anything spawned at runtime by a parent. For AC4, use the spawner's data identity (or the closest stable
  equivalent) plus a slot, not `hash(archetype, spawnCell, spawnIndex)`. Keep the hash only as a fallback where AC4
  has no stable data id.
- **Spawn authority:** for placed content, both games spawn from their own data and bind by id; the host is the owner,
  and the guest demotes its copy to a puppet. For runtime spawns, the owner spawns and sends `{childId, templateRef,
  transform, record}`, and the guest builds a puppet from it.
- **Interaction:** an owner-side record per interactive object: players in range, ready (first wins), in use (holder).
  The guest shows its local mirror and sends its intent to the owner.

Modern improvements over ACU:
- an explicit "bind failed" report when a received id has no local entity;
- an owner-side capacity check on "in use", instead of last-writer-wins.

### Unknowns and next checks (live hooks to run)

- **S1, DEFEND Danton, both games:**
  - hook `0x141CD0470` entry (`dl` = isReplica, `rcx` = builder) and log the returned entity's `+212` and its net id
    (`[sub_141CD25B0(e)]+528`);
  - hook `0x140C1E360` entry (`rdx` = net id, `r8b` = isMaster);
  - hook `0x140CAC400` (demotion).
  - Expected: the same ids on both games; master on one game, replica or demotion on the other.
- **Who sets builder record byte `+28`.** Read the callers of `sub_141CC1D80`.
- **S3, unload and leave:** hook `0x141C43390` (`rcx` = net object) with a stack trace, and Storm's `sub_141BAB590`
  (DeleteReplica) and `sub_141BAB020` (MasterDeleteReplica). The aim is to see whether an owner that walks away gives
  the object up or deletes it.
- **S2, systemic zone:** log the net id and role of the `FRV_Coord_Toy_*` guards on both games.
- **Interaction:** two players use one door. Hook `0x140AA2260` (`rdx` = message, `[rdx+8]` peer bits) on both games,
  and find the senders.

Not closed: `ownership.fallback_trigger` and `interest.delete_replica`. The checklist item `not_replicated` is
answered statically from ACU-RE-0092's live census and obs 11–13; a live confirmation of the stimulus broadcast is
pending.

## Reproduction status

Static. Each observation names its VAs (corpus files `<VA>.c`, or IDA on the mapped image).
