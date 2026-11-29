# Plan: reverse-engineer all of Unity's co-op so it can drive AC4Coop

Written 2026-11-29 for issue #85. It turns the AC4Coop mod's open problems into Unity (ACU) RE work.

- **The question each problem asks:** for every problem the mod has, how ACU solves it.
- **The deliverable:** a spec that AC4Coop and `coop/core` can implement.
- **Scope:** every facet of ACU co-op is covered, with this priority:
  - enemy placement and identity;
  - combat;
  - objectives and mission flow;
  - the other syncs.

Rules from the steer of 2026-11-16 still apply: findings with provenance, the verdict file, the coverage checker
and commit-per-stride. **AC4Coop stays read-only.** This repository delivers specs. The AC4Coop owners pull them.

## 1. Where AC4Coop is stuck (read 2026-11-29)

Sources:
- `AC4Coop/docs/STATUS.md` (2026-11-11);
- `docs/LEDGER.md` (2026-11-12);
- `docs/ops/PLAN-COOP-V2.md`, `P6-RESULT.md`, `ANGLE-GAMER-AVATAR.md`, `DECISIONS.md`, `LESSONS.md`.

The mod's `main` is at `a6935d2`. The last pinned build is `cddbc41`, which has never had a two-machine run. The
active slice is lobby codes.

| # | AC4Coop problem | Their evidence | Their plan gate |
|---|---|---|---|
| A1 | **Guards do not perceive the other player.** A guard stood 0.1 m from the puppet for 50 s and stayed idle. The puppet is a duplicated Edward (`BhvAssassin`) with no perception registration. The "second Gamer" idea is unproven, and two anchors for the Gamer global came back negative. | `P6-RESULT.md`, `ANGLE-GAMER-AVATAR.md` | P6, D-008 |
| A2 | **Enemy identity across two independent worlds.** Pointer and manager-index identity left about 40 % of NPCs "not there". A naval-index match drowned the guest's own Jackdaw. The plan is `hash(archetype, spawnCell, spawnIndex)`, which is not built. | `DECISIONS.md` 2026-10-29, `PLAN-COOP-V2.md` P4 | P4 |
| A3 | **Enemy placement and spawning.** Each game spawns its own enemies. Only a player-shaped body can be spawned; a guard-shaped spawn through the crowd route crashed 3 of 3 times. The product decision (2026-10-29) is to sync **enemies only, driven by the host**. | `README.md` "What does not", `DECISIONS.md` | P4, P5 |
| A4 | **Combat apply path.** Guards' `FightDamageEvent`s reach the puppet and nothing applies them. The kill is `SetLife(hp, -1)`. Host→guest kills work; guest→host was never run. Corpses revived, and killing an already-dead body crashed (both fixed). Whether to record and replay hits or to diff health is open. | `DECISIONS.md` D-009, D-016, 2026-10-29 | P3 |
| A5 | **Objectives.** The plan is a host-owned, grow-only set of `(missionId, objectiveId)`. Nothing is built. The risk is "mission graph". | `PLAN-COOP-V2.md` P8, D-003 | P8 |
| A6 | **Naval.** A duplicated local ship mirrors the peer's hull HP (`GcLShip+0xD0`) and transform. Sails are only a spec. Sinking or boarding-only is open (D-004). Ship identity is the A2 problem again. | `STATUS.md`, D-004 | P7 |
| A7 | **The player puppet.** Position and animation are mirrored at about 33 kB/s. Glide and skeleton fixes are built but not live-tested. | `STATUS.md` | P0 |
| A8 | **Reliability and session.** The event layer is proven in Python only. Setup is manual IP; lobby codes are being designed. Saves are never transferred, and divergence must be detected at join. | `STATUS.md`, `LEDGER.md`, D-006 | P1, P2 |
| A9 | **Same world and scene.** The `[Scene]` anchor is planned but not built. | `PLAN-COOP-V2.md` P1 | P1 |

**The key mismatch.**
- AC4 has no netcode, and AC4Coop chose **outcome sync**: each game simulates and they agree on events.
- ACU has a full replication layer:
  - Storm net objects with mementos and intentions;
  - per-object ownership that migrates to the nearer player;
  - lockstep fights.
- So each ACU mechanism falls into one of two classes, recorded in the verdict file:
  - **pattern-only:** AC4 copies the rule and emulates the transport;
  - **needs a hook:** AC4 must add an engine call it does not have today, such as registering a perceivable
    remote body.
- The 2026-10-29 decision "enemies driven from the host" is ACU's owner/replica model with a fixed owner. The plan
  below gives AC4 both a fixed-owner version and a migrating version.

## 2. What Unity has already answered (findings 0072–0105)

| AC4 problem | ACU answer so far | Findings | Status |
|---|---|---|---|
| A1 perception | A remote player is its own class, `HumanReplica` (14 overrides), not a flagged local human. Awareness has 83 messages (`AwarenessDirector`, `StimulusDirector`, `AlarmBellNetDirector`, `ConflictLoopDirector`), including `Request_RegisterNPC`, `GuardMigratedNetwork` and `RequestDetectiveOwnership_RFC`. | 0091, 0101 | Names and listeners only. **The registration path is not found.** |
| A2 identity | Entities that matter are Storm net objects with stable ids. Creation writes the role (master or replica) once. A data-driven child creator builds replicas from a received creation record, with a template at `+104` and a 300 m radius. Crowds are not net objects and stay local. | 0092 obs 17, 0084, 0095 | Mission-NPC creation path **not found**. |
| A3 placement | Mission NPCs are a few replicated kind-2 entities. Crowds are simulated per game. Mission logic lives in coordinator entities (`COOP_RB050*`: `Coord_Patrol_Aggressors_Custom`, `PatrolSniper`, `Coord_Defend`, `Coord_Spawn_Danton`, …), all owned by one peer and never migrated. | 0092 obs 17–18 | Who spawns and where is **open**. |
| A4 combat | A hit on a body this peer does not own becomes `SendFightDamageEventToMaster`; the owner applies it and replicates health (`RFCSetMasterLife`, live both ways). `NetFight` is deterministic lockstep: only per-frame inputs cross the wire, and moves are chosen locally from the weapon data. Attack tickets are owner-arbitrated (`ConflictLoopDirector_RequestTicket_Master` / `_Dispatch`). | 0091, 0092 obs 10/14/15, 0102, 0105 | Damage and lockstep established. **Tickets, locks, director master and fight JIP open.** |
| A5 objectives | The mission system is 260 messages and 35 states, almost all gameplay coordinators (`GcL*NetData`), plus `DominoComponent*` (mission flow, with a join-in-progress snapshot) and `GameplayCoordinatorPersistenceManager`. Objectives changed on both games live (0105 obs 8). | 0092, 0105 | Nothing decoded beyond fields and handlers. |
| A6 naval | No ships in ACU. The patterns are the owned vehicle (carriages), mounted weapons (Rift) and fight-director hand-over (boarding). | COVERAGE "Portability" | Carriages and Rift not decoded. |
| A7 puppet | Position and heading replication, the proxy receiver, intentions, parkour leap contracts, and gear/weapon loadout as item references. | 0075–0083, 0094, 0105 | Largely established. |
| A8 reliability/session | Storm transport is out of scope (backend boundary). Session create and join, LAN mode, host migration codes, the acquisition request/give/fail protocol, and interest modes are known. | 0087–0090, 0100, 0104 | JIP, leave/rejoin and the migration consumer are open. |
| Ownership | It migrates to the nearer player, with hysteresis (claim about 50 m, release 55–89 m). The radius comes from the world load-distance grid. Storm accepts or refuses hand-overs. No state moves at hand-over. | 0092 obs 18–20, 0097, 0100, 0103 | Grid values and the fallback trigger are open. |

## 3. Workstreams

Each workstream lists:
- the AC4Coop problem it serves;
- the ACU questions, in order;
- the method;
- **the AC4 deliverable**: a spec sheet `docs/coop/ac4/<topic>.md` with the ACU rule, AC4's equivalent engine site
  (if the AC4 docs name one), and a `coop/core` test;
- **done:** the finding exists, the verdicts are set, the checker passes for the workstream's items, and a testbed
  trace is saved.

### W1 — Enemy placement and identity (A2, A3) · first

How does ACU make the *same* enemy exist on both games, and who decides where it stands?

1. **The mission-NPC creation path.** Hook every entity creator during mission start on both games:
   - `sub_140C1E360` and its callers `0x1419F2DE0` and `0x14191A730`;
   - Storm's `CreateReplicaEvent` / `ReplicaCreatedEvent` handler;
   - the creators reached from `Coord_Spawn_*` coordinators.

   Record the template id, position, spawning coordinator, role written, and net-object id. The question to answer:
   does the owner spawn and the replica get built from a creation record, or does every game spawn from mission
   data and then bind?
2. **The identity key.** Given a replica creation, what ties it to a game-data identity? Candidates:
   - the descriptor's template (`+104`);
   - the coordinator's slot;
   - the Storm object id.

   Decode `NetObject` descriptors (0072, 0104 byte `+208`) for NPC classes. Check whether the same id is used on
   both games, live: compare `net object → template → entity` tables.
3. **Placement data.** Decode the coordinator states that place enemies:
   - `GcLMTGuardPostNetData`, `GcLMTPatrolNetData`, `GcLGuardAmbushNetData`, `GcLMTBlockingGuardNetData`;
   - `GcLMTBodyguardNetData`, `GcLDefendNetData`, `GcLSrvPatrolTrackerNetData`, `GcLSniperBehaviorNetData`.

   For each: who owns it, what its memento carries (post index, patrol node, alert state), and its messages. Link
   templates to the asset index (coordinator and NPC archetype file ids).
4. **Systemic guards outside missions** (`FRV_Coord_Toy_*`):
   - are they spawned per game or replicated?
   - what does ACU do when two players stand in the same systemic zone?
5. **Despawn and unload.**
   - What happens to an owned NPC when its owner moves away: the fallback give-to-any-peer `sub_141C43390`, or
     deletion?
   - When does a replica get `DeleteReplicaEvent`?

**AC4 deliverable** `ac4/enemy-identity.md`:
- the identity recipe ACU actually uses, with the AC4 mapping. P4's `hash(archetype, spawnCell, spawnIndex)` is
  either confirmed or replaced by "spawner id + slot";
- the spawn-authority rule: owner spawns, others build from a record;
- the despawn rule;
- for A3's crash: whether ACU's replica creation avoids the crowd spawn path, and which creator AC4 should look for
  in its own build.

**Live scenarios:**
- S1: start DEFEND Danton with both games hooked, and diff the creation logs;
- S2: walk into a systemic guard zone, one player then both;
- S3: walk the owner away until the NPC unloads.

### W2 — Enemy AI authority and migration (A3) · with W1

1. Close the ownership leftovers:
   - the grid R values;
   - the fallback trigger;
   - where the pending flag (`+0xC1`) clears;
   - Storm pending-state forwarding (record only).
2. **What a replica NPC runs.**
   - Is its behaviour tree off? Is it driven only by intentions (0080) and `NetBehaviorAI` messages (0101)?
   - Name the AI states (state `+36`) live, with each event's outcome (accept, refuse, ignore).
3. `AILockSettings` / `AILockOwner`: exclusive AI locks. What does a lock protect, and who grants it?
4. Group AI: `NetAbstractGroupAI`, `GSrvGroupFormationNetData`. Who owns a group, and do members migrate together?

**AC4 deliverable** `ac4/enemy-authority.md`:
- a fixed-owner mode (AC4's current host-driven decision), and the migrating mode ACU uses with its thresholds;
- the replica-NPC rule: which local AI to switch off, which messages drive it.

**Live:** S3, plus S4: a guard group fighting both players.

### W3 — Perception and stealth (A1) · first, it is AC4's hardest wall

1. **How a guard perceives the remote player in ACU.**
   - Hook the awareness sight test on the owner of a guard while the *other* player approaches.
   - Is `HumanReplica` registered as a target in the awareness system?
   - Find the registration call: the `HumanReplica` constructor and its add-to-world, `Request_RegisterNPC`, and
     the stimulus world component (`NetStimulusAIWorldComponent`).
2. **Who decides detection.**
   - Does the guard's owner run detection for both players, or does each player's game test its own player and send
     the result (`StimulusDirector_RequestWitnessHasLOS_RFC`, `RequestReactionValidation`)?
   - Detective ownership (`RequestDetectiveOwnership_RFC`), last known position, and the high-alert zone leader.
3. **Alarm and conflict escalation:** `AlarmBellNetDirector` (12 messages: ringers) and `ConflictLoopDirector`
   tickets.
4. **Eagle vision** (`NetEagleVision`) and `CSrvFactionInteraction`: are they local or shared?
5. **The 14 `HumanReplica` overrides.** Decompile each one and say what the remote body does differently:
   damage, awareness, physics, animation.

**AC4 deliverable** `ac4/perception.md`:
- the minimal set of engine registrations a remote body needs to be perceived, in ACU terms. That is the target
  list for AC4's Gamer/avatar experiment (`ANGLE-GAMER-AVATAR.md`).
- If ACU detects by message (each game tests its own player and reports), give AC4 the **message route**. That needs
  no perceivable body at all, which turns P6 from a wall into a protocol.

**Live:**
- S5: guard detection of the joiner while the host owns the guard;
- S6: an alarm rung by one player, seen on both games.

### W4 — Combat (A4) · first

1. **Damage to the owner.** Live-hook the `SendFightDamageEventToMaster` block (`0x140722B60`). Find its send
   trigger and the owner's apply path. This answers D-009 with ACU's choice.
2. **Attack tickets and locks.** `ConflictLoopDirector_RequestTicket/ReleaseTicket` (`_Master` / `_Dispatch`) and
   `FightDirector` melee and ranged locks (about 70 RFCs):
   - which action requests a ticket;
   - how many attackers a target allows;
   - who arbitrates.
3. **The fight director's master and migration.** Who owns a fight, and what happens when that owner walks away or
   leaves (`RequestLoadBalanceMigration` sender).
4. **Fight membership.** `JoinFight` / `LeaveFight` (frame-stamped, 1000-frame expiry, 0102), `KillFight`, and
   kick-unresponsive.
5. **Fight join-in-progress.** `NetFightJIPManager` (`RequestJIP`, `SendJIPReply`, `SendJIPSnapshot`,
   `JIPFailed`): what state a late joiner receives.
6. **Fight-input fields.** Name each field of the input record (0105 obs 6) by pressing each button while logging.
7. **Death and corpses.**
   - Kill authority: owner only?
   - The corpse lifetime (`RFCRequestSetDeadBodyExpiredState`) and corpse hand-over.
   - How ACU avoids "revived corpse" and "kill a dead body" (AC4's 2026-10-29 causes 6 and 7).
8. Firearms, bombs and the berserk dart: whose hit decides, and are projectiles replicated?

**AC4 deliverable** `ac4/combat.md`:
- the damage route (request to the owner, owner applies, health replicates);
- ticket and lock arbitration across two players;
- death and corpse rules;
- what AC4 can keep from outcome sync versus where ACU uses lockstep.

`coop/core` gains the ticket arbiter and corpse latch tests.

**Live:**
- S4;
- S7: the guest kills an NPC the host owns;
- S8: a three-NPC fight with both players, to watch tickets;
- S9: a player joins a running fight.

### W5 — Health, knock-out, revive, death, respawn (A4)

- ZenHealth (`RFCSetMasterLife`, `MaxLife`, `DamageDealer`, the `+1` offset still to check live).
- Co-op healing (`LocalPlayerData_UpdatePlayerCoopHealing`).
- Knock-out and revive.
- Player death and respawn: `PlayerInventoryData_RespawnReplica`, and the object re-creation seen in 0105 obs 8.
- Mission fail when the escort dies: Danton died in the 0105 run.

**AC4 deliverable** `ac4/health.md`.

**Live:**
- S10: a player is knocked down and the other revives them;
- S11: the escort dies, and the mission-fail path is watched on both games.

### W6 — Objectives and mission flow (A5) · first after W4

1. **Who owns the mission.** Coordinators stayed with the joiner in 0092. Find the rule (the first peer to load?
   the mission instigator?) and what happens when that peer leaves.
2. **How objective progress replicates.**
   - Decode `DominoComponent*` (the operator lists, consumed operators, and the JIP snapshot
     `DominoComponentNetData_SendJIPNetwork`): this is the mission graph.
   - Decode `GcLAbstractNetData`.
   - Decode `GclSrvNetworkedEventPropagation`.
3. **Objective types as coordinators:**
   - Defend, Chase, Tail, Follow, LocateTarget, Eavesdrop, Entice;
   - CE resolutions (Chase, Manipulation, Wait), RingPuzzle, PlayerEscape, PlayerStealNPC, MilitaryTrap.

   For each: the owner, its memento, its messages and the completion event.
4. **Start, end, fail, checkpoint, restart.**
   - `GameplayCoordinatorPersistenceManager` (checkpoints);
   - `MissionMatchmakingNetHelper`;
   - `AccomplishmentEventsNetHelper`;
   - the mission-fail and restart flow on both games.
5. **Scope:** what is per player (kill counts, rewards) and what is shared.

**AC4 deliverable** `ac4/objectives.md`:
- ACU's mission-state model compared with AC4's grow-only set (D-003). It either confirms D-003 or names the cases
  that need "un-complete" (fail, restart);
- the ownership rule for mission logic.

**Live:**
- S11;
- S12: complete each objective type in a co-op mission, logging coordinator state on both games;
- S13: the mission owner leaves mid-mission.

### W7 — Interest, bandwidth and time (A8)

- Interest: the camera-scoped classes and the meaning of the camera shape (0104 checks).
- Send rates per system and dirty frequencies.
- Timestamps on intentions and states, and lag compensation.
- The fight clock unit.

**AC4 deliverable** `ac4/rates-and-time.md`: budgets per system, which AC4's 33 kB/s puppet can be compared with.

### W8 — Session lifecycle (A8, A9)

- Join in progress: full-state memento sends (0105 obs 8), the Domino snapshot and fight JIP.
- Leave, rejoin and disconnect mid-mission.
- The consumer of the host-migration queue (`storm+1648`).
- The version and mod handshake on join.
- Same world and scene: how ACU makes sure both peers are in the same mission instance before syncing.

**AC4 deliverable** `ac4/session.md` (join, leave, rejoin and refusal rules), mapped to AC4's P1 and lobby codes.

### W9 — Naval patterns (A6)

ACU has no ships, so this decodes the closest patterns:
- carriages: an owned vehicle with its driver and passengers;
- Rift mounted weapons (39 messages, 22 states): who fires, and whose hit counts;
- the fight-director hand-over, for boarding.

**AC4 deliverable** `ac4/naval.md`:
- ship = owned vehicle;
- cannons = mounted weapons;
- crew = migrating NPCs;
- boarding = a fight-director hand-over.

It answers D-004 with ACU's health-authority rule.

### W10 — Player-side sync (A7)

- Finish what remains: `HumanAvatar_NetProtocol` field meanings, the blob consumer (0105), `SetSelected*` values per
  weapon class, emotes, pings and the partner HUD.
- Player data: skills, morphing, booster, comms.

**AC4 deliverable** `ac4/player.md`: the puppet contract (pose, intentions, leap contracts, loadout).

### W11 — Everything else (the easy-to-miss checklist)

Each item gets a finding even if the answer is "local by design":
- saves and progression;
- loot and economy;
- notoriety;
- pause and menus;
- cutscenes;
- fast travel and loading;
- time of day and weather;
- RNG seeds;
- physics, ragdolls and destruction;
- audio cues;
- difficulty scaling;
- achievements;
- crowd events (`GcLCrowdEventNetData`, `NetBulkManager`, `NetFakeCrowd`);
- interactions (doors, chests, lock picking, collectables, elevators);
- what ACU deliberately does not replicate.

**AC4 deliverable:** one line per item in `ac4/checklist.md`: ACU behaviour, then the AC4 choice.

## 4. Method for every item

1. **Static.**
   - Fields and handlers come from the existing atlases (`local/coop/*.json`).
   - The handler's effect comes from IDA. Where Hex-Rays truncates at `sub_14211F710`, use capstone.
   - Use the asset index to name any file id.
2. **Live.**
   - The two-game LAN testbed (`tools/coop_lan/README.md`), with hooks via `gearwatch.py --extra`.
   - `padnav.py` provides input. Combat needs an enemy: drop into the DEFEND Danton courtyard.
   - Batch each scenario's hooks so one launch answers several questions. Four hook slots per game is the limit.
3. **Finding.** `docs/findings/ACU-RE-01xx-*.md` with provenance: binary hash, VAs, output hashes.
4. **Verdict.** Set it in `docs/coop/verdicts.json` (port, engine-local, diagnostic or ACU-only) and add
   `pattern-only` or `needs-hook` for AC4.
5. **AC4 spec.** Add it to `docs/coop/ac4/`. Cite only AC4 sites that AC4's own docs name. Never invent an AC4
   address.
6. **`coop/core`.** A rule with a test: seeded and fixed-tick, replaying the saved trace where possible.
7. **Checker.** Refresh `tools/coop_coverage_check.py`, then commit and push.

## 5. Order

AC4Coop's sharpest pain (user, 2026-11-29) is **several players fighting the same guards**. So stride 1 is that
fight, end to end.

| Stride | Work | Why this order |
|---|---|---|
| 1 | **Several players vs guards:** W4.1–W4.4 (damage route, tickets and locks, director master, fight membership), W2.2 (what a replica guard runs), W1.1–W1.2 (which guard is which on each game); live S4 + S7 + S8 in one session | The fight AC4 cannot sync today. Answers D-009, guest→host kills and attacker arbitration |
| 2 | W3.1–W3.2 (perception route), live S5 | A1 is AC4's wall. A message route would unblock stealth without new engine work |
| 3 | W4.5–W4.8 and W5 (fight join-in-progress, inputs, corpses, firearms; health) | Finishes combat |
| 4 | W1.3–W1.5 and the rest of W2 (placement data, despawn, groups, locks), live S2–S3 | Completes enemy placement |
| 5 | W6.1–W6.2 (mission owner, Domino), live S11–S12 | Objectives (A5) |
| 6 | Live re-runs of every combat scenario with the decoded fields | Turns stride 1 and 3 traces into `coop/core` replay tests |
| 7 | W8, then W7 | Join, leave, rejoin, and budgets |
| 8 | W9, W10, W11 | Naval patterns, the player remainder, the checklist |

Progress (2026-11-29): stride 1 static is in ACU-RE-0106 and `ac4/combat.md`:
- W4.1 damage route;
- W4.2 tickets and melee locks.

Still open in stride 1:
- W4.3 director master;
- W4.4 fight membership;
- W2.2;
- W1.1–W1.2;
- the live run S4 + S7 + S8.

Each stride ends with a finding, the verdicts, an AC4 spec sheet, the checker refresh, a commit and a push.

**Live runs are batched.** One testbed launch should cover several scenarios, for example S1 + S5 + S7 + S11 in one
DEFEND Danton session.

## 6. Done

Unity's co-op is reverse-engineered for AC4Coop when:
- the coverage checker's criteria A–E pass (`docs/coop/COVERAGE.md`, "Definition of done");
- every AC4Coop problem A1–A9 has an `ac4/` spec sheet that cites findings;
- each spec sheet states whether AC4 can apply it as a pattern or needs an engine hook, and which one.

## 7. Risks

- **Storm is a backend boundary.** Scope, acceptance and pending-state forwarding live in Storm. They are recorded
  from their game-side effects, not decoded.
- **Decompiler limits.** Code after `sub_14211F710` must be read with capstone.
- **Engine distance.** ACU (AnvilNext 2.0) is not AC4 (AnvilNext). A pattern can port while its engine call does
  not. W3 especially may give AC4 a rule it cannot hook. The `needs-hook` verdict makes that visible early.
- **One PC.**
  - Both testbed games share one machine and one save, so loadout-dependent effects need a second save.
  - Game B needs cores 3–5: on cores 4–5 alone it hung at load.
- **Mission scripts differ.** ACU co-op missions were written for co-op. AC4 missions were not. W6's output is a
  model and a set of rules, not a mission-by-mission port.
