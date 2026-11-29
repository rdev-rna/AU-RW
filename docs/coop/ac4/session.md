# AC4 spec sheet: session, join, leave and rejoin (from ACU)

For AC4Coop problems A8 and A9 (`docs/coop/AC4COOP_RE_PLAN.md` W8). **Pattern-only** means AC4 can copy the rule over
its own transport. **Needs hook** means AC4 needs an engine call it does not have today.

| # | ACU rule | Evidence | AC4 use | Kind |
|---|---|---|---|---|
| S1 | **Version compatibility is implicit.** A join fails as "version mismatch" when the joiner cannot build the host's session descriptor. Unregistered types or protocol entries fail too. There is no game-level build or mod check. | 0116 obs 1–5 | Do better: AC4's lobby handshake sends the game build, mod version, data hash and protocol hash. The host refuses with a reason. | pattern-only |
| S2 | **The host picks the mission; joiners load the host's mission.** The mission id travels in matchmaking. The session flow (fully-connected notification, join-through-session, return-to-lobby) sequences entry. | 0092 obs 1–4, 0116 obs 6 | The `[Scene]` anchor (P1): the host sends its scene/mission id in the join reply, and the guest syncs only after it has loaded the same one. | pattern-only, plus AC4's load hook |
| S3 | **The joiner gets a world snapshot first.** A unicast, fragmented (4000-byte) JIP blob carries the world persistence state (`PersistenceManagerJIP`). Subsystem handlers claim blobs by id. | 0116 obs 7–9 | AC4 sends the host's world-state delta (chests, kills, completed objectives) as one fragmented blob at join, instead of transferring saves. | needs hook (AC4's world-state read and apply) |
| S4 | **Then each object's full state, then events.** A replica's mementos and active intentions are re-sent when it is created. | 0083, 0105 obs 8 | When a puppet or NPC is created on the guest, send its full state once, then deltas. | pattern-only |
| S5 | **Host leaves before the mission starts: back to lobby. After it starts, the mission continues on the new host.** Peers that had not finished joining are dropped. | 0100 obs 1–2 | With no host migration in AC4, define the rule: the guest returns to free roam when the host leaves. | pattern-only |
| S6 | **Mission logic reacts to a player leaving.** About 25 mission-logic classes have `OnPlayerJoin`/`OnPlayerLeave` messages. | 0116 obs 11 | AC4 mission objectives that track a player need a leave hook (for example, drop the guest from "defend"/"tail" targets). | needs hook |
| S7 | **Rejoin has a cool-down setting** (`TIMEBEFOREJOININGAGAIN_IN_SECONDS`) and Storm rejoin-request and delay messages. | 0116 obs 11 (names only) | Allow a rejoin after a delay. The rejoin runs the full join path (S1–S4). | pattern-only |

## Open (tracked in ACU-RE-0116)

- who triggers the JIP send on join;
- the mission-state containers (`NetMission*Container`): their senders and contents;
- the consumer of the host-migration queue (`storm+1648`);
- disconnect detection timeouts.
