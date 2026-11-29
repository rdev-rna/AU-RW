# ACU-RE-0112 — How does ACU replicate mission flow and objective coordinators between co-op peers?

Date / investigator / related task: 2026-11-29 / Claude (Opus 5.5), static (corpus + IDA xrefs) / #85, AC4Coop plan
W6 (`docs/coop/AC4COOP_RE_PLAN.md` W6.1–W6.5)
State: partially established (static).
- Established:
  - the Domino mission-graph channel: any peer posts operator data to the graph component's master, the master
    keeps it in replicated lists, and it is garbage-collected only when **every registered peer** has consumed it;
  - the Domino join-in-progress snapshot (static + execution context of one graph) and how it is loaded;
  - the per-peer consumed-list slots, keyed by session peer index, and their release when a peer goes away;
  - the GcL coordinator base (`GcLAbstractNetData`): per-peer table on the master, "can start locally" gate, a
    master-only start roll, triggers, and re-posting local data on a master change;
  - every objective-coordinator message handler in scope is master-guarded (role-guard table of ACU-RE-0098).
- Not established:
  - the meaning of the graph net-event kinds 1, 3, 5, 6, 7 (inferred below, not proven);
  - who owns the mission objects in a session (the master rule of the Domino/GcL net objects);
  - per-coordinator completion logic beyond names and payloads;
  - `GameplayCoordinatorPersistenceManager`, `AccomplishmentEventsNetHelper`, `MissionMatchmakingNetHelper`,
    `CoordinatorOutputConditionOperatorRFC` and `GclSrvNetworkedEventPropagation` handlers were not read
    (payload and guard data only).
  - Nothing here was observed live.

## Provenance

Binary path / SHA-256 / image base / VA / RVA: mapped main image, SHA-256
`9a1124f1c4c368939ad3d08315b3dc968e6e48cc22f7b096f34a94a5e7380520`, image base `0x140000000`.

Corpus path and lines / export identity status: corpus `E:/ReverseEngineering/Projects/Unity/ACU - Decompiled/<VA>.c`,
Hex-Rays pseudocode of the mapped image (the lead checked the match at `0x140A8C710` and `0x140B22E40`).

Archive identity / byte range / range hash / file ID (hex string): not applicable.

Stored and decoded lengths / SHA-256: not applicable.

Tool/provider/version / evidence IDs or saved output:
- corpus files named per VA below;
- IDA (idalib) on the mapped image, session `acu85`, read-only `xrefs_to` / `xref_query` for callers;
- handler VAs and role guards from `local/coop/message_handlers.json` (ACU-RE-0098); payload fields from
  `local/coop/message_payloads.json` (ACU-RE-0093); scope from `local/coop/coverage_systems.json` (`mission`).

Backend boundary: Storm delivery of mode-4 sends is taken from ACU-RE-0081 (mode 4: replica → master, master →
broadcast when the target is −1) and ACU-RE-0092 obs 15.

## Result

### Observations

1. **All Domino senders use the mode-4 RFC wrapper.** `sub_141F26640` (SendOperatorData), `sub_141F25010`
   (ConsumeOperatorData), `sub_141F261F0` (SendJIP) and `sub_141F24C90` (ClearLocalInfo) have the same shape as
   ACU-RE-0106's `sub_140A8C800`: with a net object at component `+80` they build `"<type><Msg>_NetProtocol_ID"`
   and send with the value 4 in the context; without one (solo) they call the handler directly. Registration of the
   four messages and the `_DominoComponentNetData_NetProtocol_ID` state is `sub_141F33F70` (bind) /
   `sub_141F35C50` (unbind).
2. **DominoComponentNetData layout (as used).**

   | Field | Use |
   |---|---|
   | `+16` | owning entity; the master test is `entity+212 & 0xC0000 == 0x40000`, or no entity |
   | `+24` | shared lists object: operator lists `+16` (count u16 `+26`), consumed lists `+28` (count u16 `+38`) |
   | `+32` / `+42` | this peer's pending operator records (32 bytes: u32 `+0`, operator id u64 `+8`, blob `+16`/`+24`) |
   | `+48` | this peer's slot id = session peer index (`sub_141F36CD0`: `qword_145212F48+32` virtual `+216`) |
   | `+56` / `+64` | operator ids this peer has consumed locally |
   | `+80` | net object |

3. **Posting an operator (any peer).** `sub_141F26370` and `sub_141F25E60` (thunks `sub_141F3B1B0`,
   `sub_141F3B190`) check that the operator id is not already in a shared list, serialise the payload into a blob,
   append a record to the pending list `+32`, and send SendOperatorData. Callers are Domino operator code
   (`sub_14153BD10` via `sub_141533790`; `sub_1415339D0`, `sub_141534450`, `sub_141540BA0`, `sub_140BE0180`).
4. **Master stores it** (`sub_141F26550`, master-guarded). If no shared list holds the id, it appends to the first
   list with room (`sub_141F26A40`): at most 127 records and 7000 bytes per list. This is why the state exists as
   `DominoComponentOperatorNetDataListImpl0..2`. `sub_141F26940` writes a list into its state (per record: u32,
   u64, blob; dirty flags per field); `sub_141F267C0` reads it on a replica when the state version (`+80`) is not
   older.
5. **Consume is a barrier over all peers.**
   - A peer consumes with `sub_141F24E50` (thunk `sub_141F22A20`; callers include `sub_140BDFDE0` and
     `sub_14152FDD0`…`sub_1415303D0`): it adds the id to `+56`, drops it from its pending list, sends Consume.
   - The master (`sub_141F24F30`, guarded) finds or claims the consumed list of the **sender's peer id**
     (message context `+24`; `sub_141F24630` claims a free slot, id −1) and appends the operator id.
   - `sub_141F24BD0` then asks `sub_141F24400`: is the id in **every** active consumed list (id ≠ −1)? Only then it
     removes the id from all consumed lists, removes the record from the operator lists (`sub_141F244D0`, size
     accounting −96 − 8·n) and sends ClearLocalInfo, which the master broadcasts.
   - ClearLocalInfo (`sub_141F24C70`, not guarded) removes the id from each peer's local `+56` set.
6. **A peer that goes away stops blocking the barrier.** `sub_141F25BA0` (thunk `sub_141F36D10`, called from
   `sub_142058BD0` in the graph's vtable `0x143064310`) frees the consumed list whose id is that peer (id = −1,
   count 0) and re-runs `sub_141F24BD0` for this peer's consumed ids.
7. **Resync.** `sub_141F25C50` (thunk `sub_141F36D40`) re-claims this peer's slot, re-sends SendOperatorData for
   every pending record not yet in a shared list, and re-sends Consume for every local consumed id missing from its
   list. It is called from the graph net-event callback (obs 8, kind 3).
8. **Graph net-event callback `sub_1420587D0`.** The Domino graph object (constructor `sub_142037BB0`, vtable
   `off_1430640C0`, component at `+872`, "synced" byte `+880`) installs it at `+840`. By the third argument:
   - kind 1: set `+880`; if flag `0x10000000` of `+8` and not `+123`/`+124`, call virtual `+560` (run);
   - kind 3: same, then resync (obs 7);
   - kind 5: snapshot the graph's state at `+40` (static `sub_1420E2510`, execution `sub_1420E2600`, combined
     `sub_1420E5610`) and send it with `sub_141F26050`, which also claims a consumed slot for the fifth argument
     (a peer id) and sends SendJIP.
   - `sub_1420586C0`, next to it, forwards events to the GcL base handler `sub_141F2AF30` (obs 11).
9. **JIP apply** (`sub_141F26130`, not guarded). It unpacks the blob into two snapshot objects and calls
   `sub_141F24AC0`: resolve the graph by handle (registry `unk_14525BB70`), find its execution context (virtual
   `+536`), skip it if context byte `+83` is set, optionally load context data (`sub_141D16250`, `sub_140D50F50`,
   under `byte_145218CD2`), then `sub_14205BB00`: set `+880`, reset (`sub_1420E07E0(+96)`), load the snapshot into
   `+40` (`sub_1420E0EB0`) and run (virtual `+560`) when flag `0x10000000` is set.
10. **GcLAbstractNetData (base of every coordinator net data).**

    | Item | Handler | Guard | Effect |
    |---|---|---|---|
    | BroadcastLocalNetData | `0x141F296A0` | master | upsert per-peer record `{peer u32, forceUnspawn u8, canStartLocally u8}` in table `+48`/`+58` |
    | SetForceUnspawnEnabled | `0x141F2AD50` | master (sender also sets own `+64`) | per-peer byte `+4` |
    | SetCanStartLocally | `0x141F2AB70` | master (sender also sets own `+65`) | per-peer byte `+5` |
    | AddReleasedEntity | `0x141F293F0` | master | append entity handle (dedup) to `+36`/`+46` |
    | UnicastTrigger | `0x141F2B0C0` | master | fire trigger `sub_14275DD60(+24, id)` |
    | BroadcastTrigger | `0x141F29950` | none | fire trigger on every peer |
    | state `GcLAbstractNetData_NetProtocol` | write `0x141F2A910`, read `0x141F2A6F0` | owner writes | u32 `+32`, released entities, per-peer table |

    - **Start gate.** `sub_141F2B290` (master only, latched by `+77`): if **any** peer record has
      canStartLocally, it rolls `sub_14206E090` once: game LCG at `qword_14525FAE0+4`, `(x>>8) % 100 + 1 ≤`
      settings `+132` (a start chance in percent). Result in `+76`.
    - **Peer events** (`sub_141F2AF30`): kinds 6 and 7 remove that peer's record, then call class virtuals
      `+304` / `+272` with the peer id. Kind 3 re-sends this peer's local data (BroadcastLocalNetData) if the
      master's copy differs, then calls virtual `+240`.
11. **Objective coordinators are master-decided.** Every handler of GcLChase, GcLTail, GcLFollow,
    GcLLocateTarget, GcLEavesdrop, GcLEntice, GcLMcPlayerGoto, GcLPlayerEscape, GcLPlayerStealNPC,
    GcLMilitaryTrap, GcLRingPuzzle, GcLIntimidate and GcLCEResolution{Chase,Manipulation,Wait} is role-guarded
    `master` in `message_handlers.json`. Their payloads (ACU-RE-0093) are the per-player condition flags
    (`Set…ConditionMet(bool)`, `TargetInRange`, `InCameraFOV`, `PlayerDetected`) and join/leave
    (`OnPlayerJoinGcL`, `RegisterPlayer`) and the master's verdicts (`SetHasCompleted`, `SetChaseCompleted`,
    `TrapCompleted`, `EavesdropSceneCompleted`, `CompleteGameplay`, `CoordinatorFailed`, `SetReadyToFail`).
    `BroadcastLocalData` carries a peer's whole local view (for example LocateTarget: u32 + nine bools).

    | Class | Join/leave | Per-player reports | Completion / fail |
    |---|---|---|---|
    | Chase | OnChaserJoin/LeaveGcL | TargetInRange, InWarningDistance, InLOS, InFightingDistance, CloseDistance | TargetCaught / Killed / Reached / Lost, SetChaseCompleted |
    | Tail | OnTailerJoin/LeaveGcL | TargetInRange, AlmostTooFar, TooFar, In/OutOfCameraFOV, TailerInSight, Suspicious, Investigated, FightingTarget | PlayerDetected (fail) |
    | Follow | RegisterPlayer, Add/RemoveNpc | IsInRange, Slow/Stop/Warning distance, IsTooFar, NPCAhead, LeaderFound, NpcHealthRatio, NpcStatus | SetReadyToSucceed / SetReadyToFail, SetGcLState |
    | LocateTarget | OnPlayerJoin/LeaveGcL | EagleVision, LOS, TargetMarked, OpenConflict, TargetDeath, TargetKilled, TargetAnalysed, CoordinatorOutput | SetHasCompleted |
    | Eavesdrop | OnEaveDropStarted/Stopped | EavesdropperInZone | EavesdropSceneCompleted, AbortEavesdropScene |
    | Entice | — | TargetFar/Close, EnticerInterrupted, RunTimeTarget(Not)Available, CustomAction(Not)Playing | CantEnticeTarget |
    | McPlayerGoto | OnPlayerJoin/LeaveGcL | Vehicle, BehaviorDuration, Anonymous conditions | (state) |
    | PlayerEscape | OnEscaperJoin/LeaveGcL | PlayerInZone, PlayerOnGround | PlayerInSuccessStatus |
    | PlayerStealNPC | OnTargetJoin/LeaveGcL | Detected by target / non-target, target reacting | SetTargetPickPocketed, CoordinatorFailed |
    | MilitaryTrap | — | HasNPCInRange, hide/search spots | TrapCompleted |
    | RingPuzzle | — | SetRingNbrInteraction | (state) |
    | Intimidate | — | — | CompleteGameplay(u32) |
    | CE Chase / Manipulation / Wait | Register/UnregisterPlayer, target, victim | TargetInRange/TooFar, TrySetTargetState | SetFleeDone, SetMasterResolutionState, SetWaitingDone / Interrupted / FailingInterrupted |

12. **Other mission helpers (guard data only, handlers not read).** `GameplayCoordinatorPersistenceManager`
    (Start/StopPersistence, AddTimePeriodCompletedCoordinator, **ClearTimePeriodCompletedCoordinators**,
    **ScheduleCoordinatorForReplay** (u64, f32)) and `AccomplishmentEventsNetHelper`, `MissionMatchmakingNetHelper`,
    `CoordinatorOutputConditionOperatorRFC_BroadcastCoordinatorOutput` (u64, u64, u32) have no role guard;
    `GclSrvNetworkedEventPropagation_ReplicateEventNetwork` is master-guarded. `DominoManagerProxyData_RecordHistoryLog`
    (`sub_141F7DB20`) stores a 32-byte value from the message when it changed.

### Inferences

- **The mission graph is replicated as messages with an all-peer acknowledgement, plus a JIP snapshot.** Domino
  graphs run on every peer. Network operators exchange data through the master's lists; a datum stays until every
  peer has consumed it. A late joiner gets one snapshot of the graph's execution context and resumes from it.
- **Event kinds (inferred, not proven):** 5 = a peer joined (the peer id is the JIP target and gets a consumed
  slot); 3 = the master changed (peers resend to the new master: Domino pending data, GcL local data); 6/7 = a peer
  left or was removed; 1 = the graph became network-ready.
- **The owner leaving.** Nothing is lost by design: the replicated states (operator lists, GcL state) survive on
  the remaining replicas, the new master receives re-posted local data (kind 3), and the leaver's consumed slot is
  freed so the barrier can complete. Whether a migrated coordinator resumes correctly is a live question.
- **Objective = coordinator, decided by its master.** Each player reports conditions; the master combines them and
  sends the completion or failure. Start is gated by "any peer can start" plus a master-only roll.
- **Grow-only fit (AC4 D-003).** Domino consumption is grow-only per datum but is then cleared. Persistence has
  explicit "clear completed" and "schedule for replay", and coordinators send failure verdicts. So ACU mission
  state is **not** grow-only: fail, abort, replay and time-period reset un-complete it.
- **Per-player vs shared.** Shared: the graph, consumed data, coordinator verdicts. Per-player: each peer's
  condition reports, canStartLocally/forceUnspawn, its consumed slot. Kill counts and rewards were not found in
  scope (accomplishment handler not read).

### Implementation choice (`coop/core` and AC4Coop)

- `MissionChannel` in coop/core: `post(op_id, blob)` by any peer → host list; `consume(op_id)` per peer; host
  clears when every live peer consumed; on peer leave, drop its slot and re-check.
- `CoordinatorHost`: per objective, the host holds a per-player table of reported conditions and alone emits
  `complete`, `fail`, `abort`. Start when any player can start, roll once on the host.
- AC4's set becomes `(missionId, objectiveId) → state` with `active | complete | failed`, plus `reset(mission)` for
  restart and checkpoint reload, versioned so a stale update is ignored (ACU's state version `+80` rule).
- Join: the host sends a full mission snapshot, not a replay of events.

### Unknowns and next checks

- **Live hooks** (x64 calling convention; read arguments at entry):
  - `0x141F26550` SendOperatorData master handler: `rcx` component, `rdx` record (`[rdx+8]` operator id). Expect it
    only on the mission master.
  - `0x141F24F30` Consume master handler: `[[r8+24]+24]` = sender peer id. Expect one per peer per operator.
  - `0x141F24BD0`: return `al=1` only when the last peer consumed. Then expect `0x141F24C70` on every peer.
  - `0x1420587D0`: `r8d` = event kind, `[rsp+28h]` = fifth argument (peer id for kind 5). Map kinds on join, leave
    and master change (S13).
  - `0x141F26130` JIP apply on the joiner; `0x14205BB00` after it.
  - `0x141F2AF30`: `edx` kind, `r9d` peer id; `0x141F2B290` / `0x14206E090` start roll (only on the master).
- Who is master of the Domino component and GcL net data in a session (0092 saw coordinators stay with the
  joiner); log `entity+212` on both games.
- Read the persistence, accomplishment, matchmaking, coordinator-output and event-propagation handlers.
- Checkpoint and restart flow, mission fail screen, rewards split.

## Reproduction status

Static. Each observation names its corpus file or IDA xref. No live run.
