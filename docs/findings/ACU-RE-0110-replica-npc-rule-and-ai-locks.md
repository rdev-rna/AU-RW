# ACU-RE-0110 — What does a replica NPC run, and who grants an AI lock?

Date / investigator / related task: 2026-11-29 / Claude (Opus 5.5), static only / #85, W2 of
`docs/coop/AC4COOP_RE_PLAN.md` (W2.2 replica NPC, W2.3 AI locks, W2.4 groups)
State: partially established.
- Established (static):
  - all 171 `NetBehaviorAI` messages are registered on the **`NetPlayer`** object type, not `NetNpc`;
  - their receive handlers apply only on a **player-avatar replica** (kind 1, replica bit);
  - so a replica NPC never applies a `NetBehaviorAI` message. It is driven by `NetHumanIntention` (on `NetNpc`)
    through StartIntention, whose gate refuses local AI starts on a replica (0080, 0082);
  - `AILockSettings` owner lists live on the lock's master. AddOwner and RemoveOwner are requests sent to the
    master (send mode 4) and applied only there.
- Not established:
  - whether the replica NPC's behaviour tree is switched off or keeps running and is only blocked at the
    StartIntention gate;
  - the AI-state names (checklist `ai_state_names` stays open: no static name table was found);
  - what an AI lock protects at its readers; group AI ownership and migration.

## Provenance

- Mapped main image SHA-256 `9a1124f1c4c368939ad3d08315b3dc968e6e48cc22f7b096f34a94a5e7380520`, image base
  `0x140000000`.
- Corpus `E:/ReverseEngineering/Projects/Unity/ACU - Decompiled/<VA>.c`, Hex-Rays pseudocode of the mapped image.
- IDA (idalib) on the mapped image, session `acu85`, read only: immediate search, xrefs, disassembly and one
  decompile (`0x140473840`).
- Inputs: `local/coop/message_handlers.json` (0098), `local/coop/event_listeners.json` (0101),
  `local/coop/net_protocol_atlas.json` (wire IDs and type records).
- Object-type keys checked as zlib CRC-32 of the class name: `NetNpc` = `0xB09FEC97` (as in 0080),
  `NetPlayer` = `0x5E02482C`.
- Static evidence only. No game run, no probe.

## Result

### Observations

1. **`NetBehaviorAI` is a `NetPlayer` protocol.**
   - `sub_140764710` registers each message with the same three registry calls as the intentions
     (`sub_141C42310`, `sub_141C42370`, `sub_141C42550`). For `AbortGettingRevive` it passes the broadcast wire
     ID `0x8352B72B`, the unicast `0x0BDF4EF9`, and the object-type key `0x5E02482C` (at `0x140764779`).
   - `0x5E02482C` = CRC-32(`"NetPlayer"`). It occurs 3 times per message in one run from `0x140764779` to
     `0x1407727D5`, the same shape as the `NetNpc` (`0xB09FEC97`) run for intentions (`0x1407745F9` to
     `0x14077C145`).
2. **Every receive handler tests "player avatar, replica".** The handlers take the component (`a1`); the entity is
   `a1+1032` (`+0x408`), the flags `entity+212` (`+0xD4`). Kind `& 7` = 1 is the player avatar, 2 the NPC human
   (0092 obs 17); `(flags & 0xC0000) == 0x80000` is the replica (0098).
   - Counts below are per distinct handler VA (165 handlers serve the 171 messages).
   - 116 handlers: if kind ≠ 1, skip; if replica, apply (example `sub_14068BFF0`, AbortGettingRevive).
   - 36 handlers: if kind = 1 and not replica, return; otherwise apply (example `sub_1406CE400`, ParkourLeap,
     which then calls `sub_1420F2460(entity+24)` and `sub_140695380`).
   - One of the 36 (`sub_140694510`, DoWhistle) tests both role values.
   - 10 handlers have no kind or role test in their own body: SetSelectedWeapon/Equipment/RangedWeapon
     (`0x1406D4E10`, `0x1406D4A90`, `0x1406D4C50`, see 0105), SetLastDamageEvent `0x1406D47B0`,
     PlayImmuneToDamageFX `0x1406D2430`, DoAffectedByBombInternal `0x140693CA0`, StopHealing `0x1406D6C60`,
     StopRefillPoint `0x1406D6FF0`, TryRiftThreatImpact `0x1406D8AE0`.
   - SendFightDamageEventToMaster `0x1406D3F30` tests the master bit (`0x40000`); StartReplicatedStunFx
     `0x1406D6200` has a role test but no kind test (0098 lists it as master-guarded; not re-read).
   - FireGunShot `0x14069B6F0` has no corpus file; not read.
3. **Apply also needs message byte 0 = 0.** The apply call is under `if (!*msg)`. When the handler does not apply,
   it clears byte `+17` of the record at `msg+24`. The shared prologue `sub_1406D4710` (kind 1 only) copies that
   32-byte record into `component+1048` when it differs, and sets its byte `+16` to 1. Meaning of byte 0 and of
   the record: unknown.
4. **Fan-out reach (from 0101 data).** Of the 82 fan-out behaviour messages, the events land in the 178-entry
   tables (85) and in 855-entry tables. Outcomes per message are in `event_listeners.json`; the notable refusals:
   the shared cover event `0x89AD9ED2` (39 act, 46 refuse), ReloadWeapon (50 act, 1 refuse), StartUseAvatarBooster
   (1 act, 4 refuse), StopHealing and StopRefillPoint (1 act, 3 refuse), GroundAim (3 accept-only).
   ParkourScramble/ParkourSlide raise `0x21A41FC0` first, which 43 states ignore.
5. **AILockSettings: the owner list is on the master.**
   - Public AddOwner `sub_140472BB0(lock, owner, handle)`: if the lock's net component is ready (virtual `+112`
     on `lock+16 → +16`), it calls `sub_140472D90`; otherwise it queues `{owner, handle, op 0}` in the pending
     list at `lock+36`. RemoveOwner `sub_1404742F0` is the same with op 1 (via `sub_140474490`).
     `sub_1404732D0` drains one pending op per call (op 0 add, op 1 remove).
   - `sub_140472D90`: when the lock has a net object (`lock+64`) it builds the `AddOwner_RFCMSG_NetProtocol_ID`
     call with send mode 4 (`v14 = 4`, to the master, as in 0106) through `sub_14044E330`. Without a net object
     it calls the handler directly with a local context.
   - Handler `sub_140472CA0` (AddOwner) runs only when `sub_140D9EC50` → `sub_141C53E20(lock+16)` is true: the
     net component's `+440 → +56` is not 1, i.e. **not a replica**. With a live handle it appends
     `{owner, handle, sender id}` (sender id = `ctx+24 → +24`) to the array at `lock+24` (stride 24, count u16
     `lock+34`) via `sub_140475880`. A dead handle triggers `sub_140472F20`, which rebuilds the list keeping only
     live handles.
   - Handler `sub_1404743E0` (RemoveOwner), same guard, removes the entry matching owner, handle and sender id.
   - There is no capacity check. Several owners may hold one lock.
   - The lock is a world singleton: both owner-side callers get it from `qword_145219C88` virtual `+312`.
     They are `sub_141EB6540` (add; needs the owner's handle at `owner+64` live with byte `+0x10` bit 0 set) and
     `sub_141EC3C90` (remove), in adjacent vtable slots `0x143048520` / `0x143048528`.
   - Related strings: `AILockOwner_NetProtocol`, `MissionActionAILock`, `MissionAILockCondition`, `AILockAction`,
     `AILockCondition`.
   - Correction to `message_handlers.json` (0098): both AILock handlers carry a master guard, through the
     `sub_140D9EC50` call, which the tool recorded as unguarded.
6. **Group formation.** Wire IDs and registration sites only: Register `0xC8AF6A48` (sender `0x1404D39CD`),
   Unregister `0xFC4BA251` (`0x1404D3B12`), ElectNewLeader `0x0EEF072F` (`0x1404D3C30`), memento `0x945C491E`;
   handlers `0x1404D41F0`, `0x1404D4670`, `0x1404D3360` not read.

### Per-class table

| Item | Handler | Guard | Effect |
|---|---|---|---|
| 116 NBAI handlers (cover, revive, hide spot, swim, fight entry, …) | e.g. `0x14068BFF0` | kind 1 and replica | fan-out or direct apply on the player puppet |
| 36 NBAI handlers (parkour moves, leap, beam, climb, swing, carry, …) | e.g. `0x1406CE400` | kind 1 and not master | direct apply on the player puppet |
| DoWhistle | `0x140694510` | kind 1, both tests | apply |
| 10 unguarded NBAI handlers | see obs 2 | none in body | apply (selection, last damage, FX) |
| SendFightDamageEventToMaster, StartReplicatedStunFx | `0x1406D3F30`, `0x1406D6200` | master | owner applies (0092, 0106) |
| FireGunShot | `0x14069B6F0` | not read | not read |
| `NetBehaviorAI_NetProtocol` | — | — | state; fields not decoded here |
| AILockSettings_AddOwner / RemoveOwner | `0x140472CA0` / `0x1404743E0` | master (`sub_141C53E20`) | append / remove `{owner, handle, sender}` |
| GSrvGroupFormationNetData Register / Unregister / ElectNewLeader | `0x1404D41F0` / `0x1404D4670` / `0x1404D3360` | not read | not read |

### Inferences

- **The replica-NPC rule.** A replica NPC is moved by the master's intentions only. ACU does not drive it with
  behaviour messages: those are player-only. Its local AI may still run, but every intention it would start
  locally (start-context source 2) is refused by the StartIntention gate on a replica (0080 obs 4, 0082).
- The 855-entry tables of 0101 receive `NetBehaviorAI` events, and those messages only apply to kind-1 entities.
  So those tables belong to state machines that player avatars also run. 0101's label "NPC" for them is
  probably too narrow.
- **AI locks are a master-side reference list.** A lock is held while its list is non-empty; any game may ask,
  the master records the asker's peer id, and there is no arbitration. The mission strings suggest locks are
  taken by mission scripts to reserve an NPC. Its readers were not found.

### Implementation choice (coop/core and AC4)

- coop/core: separate the two channels by object class. NPC puppets accept intentions only; player puppets
  accept behaviour messages only. Drop and report a behaviour message aimed at an NPC.
- AC4: on the non-owner, block the NPC's own decision output (the equivalent of the StartIntention gate), not
  the whole update. Animation, physics and the intention executor keep running.
- AI lock: keep an owner list per lock on the NPC's owner; requests go to the owner; release by `{owner, peer}`;
  prune entries whose owner is gone.

### Unknowns and next checks

- Whether the replica NPC's behaviour tree ticks. Live hooks:
  - `0x141C45720` (StartIntention gate) on the guest while a host-owned guard patrols: `rcx` = manager, `rdx` =
    start context. Expect refusals with `[rdx+4]` = 2 if the replica's AI still runs; none if it is off.
  - `0x1406CE400` (ParkourLeap handler) entry: `rcx` = component; read `[[rcx+0x408]+0xD4]`. Expect kind 1 and
    `0x80000`; never kind 2.
- AI-state names: hook `sub_14275C670` (fan-out, `edx` = event hash) and log the current state's `+36` hash and
  the `accepted` byte; map hashes to observed situations. Checklist `ai_state_names` stays open.
- AI locks live: hook `0x140472CA0` on the host (`rcx` lock, `rdx` owner, `r8` handle pointer, `r9` context;
  `[[r9+0x18]+0x18]` = sender id) during a mission with scripted guards (S3). Find the lock's readers
  (xrefs of `lock+24` / `+34`).
- Group AI: read the three formation handlers and the `NetAbstractGroupAI` descriptor; check whether group
  members change owner together (S4).
- FireGunShot `0x14069B6F0`: decompile.

## Reproduction status

Static. Re-run: IDA immediate search for `0x8352B72B`, `0x5E02482C`, `0x4709C746`; open the corpus files named
above. Live checks pending.
