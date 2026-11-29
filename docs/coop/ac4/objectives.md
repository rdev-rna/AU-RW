# AC4 spec sheet: objectives and mission flow (from ACU)

For AC4Coop problem A5 (objectives, D-003 grow-only set) and plan workstream W6. This sheet states ACU's rules as
evidenced in ACU-RE-0112 (static), and what each one means for AC4. **Pattern-only** means AC4 can copy the rule over
its own event layer. **Needs hook** means AC4 needs an engine call it does not have today.

| # | ACU rule | Evidence | AC4 use | Kind |
|---|---|---|---|---|
| O1 | **The mission graph runs on every peer.** Peers exchange graph data through the master; they do not stream the graph. | 0112 obs 3–5 | Both AC4 games run their own mission script. Only outcomes travel. Matches outcome sync. | pattern-only |
| O2 | **A mission datum needs every peer's acknowledgement.** Any peer posts operator data to the master. Each peer consumes it. The master clears it only when every registered peer consumed it, then tells everyone. | 0112 obs 5 | A host-side barrier for "advance the mission": the host waits for both games to reach the step before moving on (for example before a cutscene or a phase change). | pattern-only |
| O3 | **A leaving peer releases its slot.** Its consumed list is freed and the barrier is re-checked, so the others are not blocked. | 0112 obs 6 | On disconnect, drop the guest from every pending barrier at once. | pattern-only |
| O4 | **After a master change, peers resend what the new master lacks** (pending data, consumes, per-player local data). | 0112 obs 7, 10 (event kind 3, inferred) | If AC4 ever moves host, the new host rebuilds from the guests' resends, not from a transfer. | pattern-only |
| O5 | **Join in progress is one snapshot.** The graph's static and execution state is packed and loaded by the joiner, which then resumes. | 0112 obs 8–9 | A joining guest gets the host's mission state as one message (mission id, objective states, checkpoint id), never a history replay. | needs hook (AC4 mission-state load) |
| O6 | **An objective is a coordinator decided by one master.** Each player reports its own conditions (in range, seen, in zone, target marked). The master combines them and alone sends complete, fail or abort. | 0112 obs 11 | The host owns each objective's verdict. The guest sends condition edges (for example "guest reached zone", "guest was detected"). | pattern-only |
| O7 | **Start when any player can start; roll once on the master.** A coordinator starts when any peer reports "can start locally". A start chance is rolled once, on the master, and latched. | 0112 obs 10 | Either player may trigger an objective; randomness is rolled on the host only (same as combat C5). | pattern-only |
| O8 | **Per-player membership.** Coordinators track which players joined or left them (OnPlayerJoinGcL, RegisterPlayer). | 0112 obs 11 | Objectives such as tail or eavesdrop are satisfied by either player; detection of either player can fail them. | pattern-only |
| O9 | **Mission state is not grow-only.** Coordinators send failure verdicts; persistence has "clear completed coordinators" and "schedule coordinator for replay"; consumed data is cleared. | 0112 obs 5, 11, 12 | **D-003 needs un-complete.** Use `objective → active / complete / failed` with a mission `reset` for fail, restart and checkpoint reload; ignore stale updates by version. | pattern-only |
| O10 | **States carry a version; a replica ignores older ones.** | 0112 obs 4, 10 (`+80` check) | Number every mission-state update; drop older ones. | pattern-only |
| O11 | Crowd-event resolutions, ring puzzles, intimidate, entice, military trap. | 0112 obs 11 | No AC4 equivalent needed now. | ACU-only |

## Answer to D-003

ACU's mission state fits a grow-only set **only between resets**. These cases un-complete:
- objective failure (detected, target lost, escort or target dead);
- mission restart and checkpoint reload (coordinator replay, clear completed);
- time-period reset of completed coordinators.

AC4 should keep D-003's host-owned set, but add a failed state and an epoch: `reset(missionId)` starts a new epoch, and
updates from an older epoch are dropped.

## Ownership rule for mission logic

- One master per mission object decides; every peer reports.
- Who becomes that master in a session is still open (0092 saw coordinators stay with the joiner). For AC4: the host.

## Open (tracked in ACU-RE-0112)

- meaning of the graph net-event kinds 1, 3, 5, 6, 7 (live);
- the master rule of the Domino and GcL net objects, and the owner-leaves case (S13);
- persistence, accomplishment, matchmaking, coordinator-output and event-propagation handlers;
- checkpoint, fail screen and restart on both games (S11, S12);
- kill counts and reward split.
