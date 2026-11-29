# ACU-RE-0116 — How does ACU admit a joining peer, check its version, and bring it up to date?

Date / investigator / related task: 2026-11-29 / Claude (Opus 5.5), static (IDA and corpus) / #85, AC4Coop plan W8
(and the W7 items that need no live run), `docs/coop/AC4COOP_RE_PLAN.md`
State: partially established (static). The pass was cut short by the coordinator's budget; the open items are listed
under Unknowns.
- Established:
  - Storm's join result codes, including "version mismatch", and the one place that raises it;
  - the game's join-in-progress channel (`JIP_SynchroProtocolID`): its sender, its 4000-byte fragments, how the
    receiver reassembles them, and how handlers are offered the result;
  - one JIP handler: the world-persistence snapshot (`PersistenceManagerJIP`);
  - the game's session-flow message types;
  - the order of work in the network tick.
- Not established:
  - any game-level build, data or mod check;
  - who triggers the JIP send on join;
  - the remaining cross-cutting items (rates, the camera shape, the `+0xC1` clear, the `storm+1648` consumer, lag
    compensation, desync outside fights).
- Nothing here was observed live.

## Provenance

Binary path / SHA-256 / image base / VA / RVA: captured mapped main image, SHA-256
`9a1124f1c4c368939ad3d08315b3dc968e6e48cc22f7b096f34a94a5e7380520`, image base `0x140000000`.

Corpus path and lines / export identity status: corpus `141C5B010.c` and `140480F30.c`, Hex-Rays pseudocode of the
mapped image. One bounded corpus search for `SetRefreshRate|MementoTransmissionThreshold`.

Archive identity / byte range / range hash / file ID (hex string): not applicable.
Stored and decoded lengths / SHA-256: not applicable.

Tool/provider/version / evidence IDs or saved output:
- IDA (idalib) on the mapped image, database `acu85`, read-only: decompile, xrefs, string regex, immediate search.
- `local/coop/net_protocol_atlas.json` (ACU-RE-0072) for the type-record names and their VAs.

Backend boundary: Storm's session and protocol code is recorded from its result codes and entry points only. The
`buildVersion`/`gameVersion` strings (`sub_1428834A0`, `sub_1428630B0`) are in the online-services layer and were
not read (`docs/coop/BACKEND_BOUNDARY.md`).

## Result

### Per-mechanism table

| Item | Function | Guard / trigger | Effect |
|---|---|---|---|
| Join accept (joiner) | `sub_141C0EE50` | session state `+1836` = 1 | Builds the host's session descriptor. On failure it reports −999982 `VERSION_MISMATCH` and leaves. |
| Protocol validation | `sub_141BA6450` → `sub_141B67530` → `sub_141BC4130` | once per object (`+156` latch) | Every protocol entry type must be registered; otherwise −999963. |
| Per-message version | `sub_140480F30` | message descriptor version ≥ 5 and type match | Drops the message otherwise. |
| JIP send | `sub_141C6E240` | caller not found | Serialise, split into 4000-byte fragments, unicast on `JIP_SynchroProtocolID`. |
| JIP receive | `sub_141C549A0` (reassembly `sub_141C6DCB0`) | registered in `sub_141C39190` | Reassemble, deserialise, offer to handlers by id. |
| JIP world persistence | send `sub_141D90390`, receive `sub_141D8CFA0` | id 2 | World-persistence snapshot (`PersistenceManagerJIP`). |
| Session-flow messages | `sub_141C5A420`, `sub_141C75630` | registration | Peer-connected, fully-connected, join-through-session, update, return-to-lobby, end-flow-join-party, join-request data. |

### Observations

1. **Storm names its join failures.** The result-code table `sub_1426B9520` includes:

   | Code | Text |
   |---|---|
   | −999988 / −999987 | unregistered object type / type id |
   | −999985 | unregistered protocol entry id |
   | −999983 | timeout |
   | −999982 | version mismatch |
   | −999977 | checksum mismatch |
   | −999963 | protocol validation failure |

2. **"Version mismatch" has one producer:** the joiner's join-accept handler.
   - The immediate −999982 occurs once in `.text`, at `0x141C0F38D` in `sub_141C0EE50`.
   - `sub_141C0EE50` handles the host's join accept. It builds the session descriptor from the message's attachment
     (`sub_141B7BB50(msg+48)`, `sub_141B69550`).
   - If that fails, it logs "Session::OnReceiveJoinAcceptMessage failed to setup the session descriptor". It then
     reports −999982 with the reason hash `VERSION_MISMATCH` (`dword_145203C80`, initialised by `sub_142DF08B0`) and
     leaves (`sub_141C02780`, `sub_141B70A60`).
   - A second check, an application lookup (session `+176`, virtual `+224`, descriptor `+208`), returns −1000000 when
     it fails.
   - The online layer maps the reason hash to one of 36 UI error categories (`sub_14253EE50`).
3. **Protocol validation.**
   - `sub_141BA6450` calls `sub_141B67530`. That routine walks each protocol-entry list through `sub_141BC4130`.
   - The entries are sorted 96-byte records. Each entry's type must be registered (`sub_1426BF530`).
   - Failure returns −999963 (immediate at `0x141BA64BA`).
   - Whether those lists come from the remote peer was not established.
   - No immediate −999977 (checksum mismatch) was found in `.text`.
4. **A per-message version check exists in game code.** `sub_140480F30` (the `CrowdHerderGroupMigration_TransferGroup`
   receive, ACU-RE-0097 obs 4) drops the message unless its descriptor's version (`+8`) is at least 5 and its type
   (`+80`) equals `dword_145163B50`.
5. **No game-level build or mod check was found.** No game function was seen sending a build, data or mod identity
   at join. The name hashes are CRC-32s of type names (ACU-RE-0084), so a peer whose message or memento set differs
   fails Storm's registration lookups (codes −999988 to −999985).
6. **The game's session-flow messages.** These are registered on one channel (`unk_1452135D0`) by `sub_141C5A420`,
   with type records from the atlas:
   - `PeerToPeerConnectionNotification` (`0x145214BF8`);
   - `SessionFullyConnectedNotification` (`0x145214C28`);
   - `JoinThroughSession` (`0x145214C58`);
   - `UpdateMessage` (`0x145214CE8`);
   - `ReturningToLobbyMessage` (`0x145214D18`, registered twice);
   - `EndFlowJoinPartyMessage` (`0x145214CB8`);
   - one more record at `0x145214C88`, not named here.

   `sub_141C75630` registers the same set plus `JoinRequestData` (`0x1452137A0`). The atlas also names
   `NetMissionHistoryContainer`, `NetMissionStateContainer`, `NetMissionCommandContainer` and
   `NetMissionTransitionIndexContainer` (`0x145214B38`–`0x145214BC8`). Their senders were not traced.
7. **The join-in-progress manager** (`qword_1451EB020`, constructed by `sub_141C39190`).
   - It registers the receive callback `sub_141C549A0` on the channel `JIP_SynchroProtocolID`, through
     `qword_145139D00` (`+272`, virtual `+56`).
   - The message type `JoinInProgressSynchroMessageContainer` (`0x145213980`) is registered by `sub_141C67270`, called
     from the protocol setup `sub_141C43490`.
   - Its update `sub_141C76C00` runs every network tick (observation 10).
8. **JIP send:** `sub_141C6E240(manager, object, id, peer)`.
   1. It serialises the object (`sub_14276BBB0`).
   2. It splits the result into fragments of 4000 bytes (`0xFA0`), with count = (length − 1) / 4000 + 1.
   3. Each fragment carries its index, the count and the byte `id`.
   4. Each is sent to `peer` alone through `qword_145139D00` virtual `+128`, under the cookie
      "JoinInProgressManager::Send".
9. **JIP receive:** `sub_141C549A0`.
   - When the count (`msg[112]`) is above 1, `sub_141C6DCB0` collects fragments under the key `id | peer << 16`, the
     fragment index being `msg[80]`. It concatenates them once all have arrived.
   - It deserialises the result (`sub_1427637A0`).
   - It offers the object to each registered handler (list `+52`, count `+62`, virtual `+16(handler, id, object)`)
     until one accepts.
   - **The world-persistence handler** (vtable `0x143010F78`, global `qword_1452139D0`, constructor
     `sub_141C47D60`):
     - **send slot** `sub_141D90390(handler, peer)`: snapshots the persistence map `qword_1452586E0` with
       `sub_1426EAC70`, skipping ids `0xF0000000`–`0xF7FFFFFF`, and sends it as id 2;
     - **receive slot** `sub_141D8CFA0`: accepts id 2 only, deserialises it and stores it at handler `+8`;
     - the snapshot serialises as `PersistenceManagerJIP` (`sub_1427788D0`), with entries `PersistenceObjectJIP`
       (`sub_142778A70`).
10. **Network tick order** (`sub_141C630C0`). It runs when the frame value `sub_141CD1A80` changes. In order:
    1. the message flush `sub_141C77700`;
    2. when `dword_144E52380` is set:
       - `sub_141B370F0(…, 2)`;
       - the JIP manager update `sub_141C76C00`;
       - two subsystem updates;
       - `sub_141C76D40`;
       - the memento push `sub_141C55BB0` (ACU-RE-0084);
       - `sub_141C64F60`;
       - `sub_1427641A0`.
11. **Leave and rejoin vocabulary** (names only, from the atlas and strings):
    - Storm `session::inEvent` `Kick`, `Leave`, `Secede`, `Dissolve` and `TransferHost`;
    - `outEvent` `PeerGone`, `Leave` and `router::outEvent::Disconnected`;
    - the messages `SessionReJoinRequestMessage`, `SessionReJoinDelayMessage` and `SessionPeerUnreachableMessage`;
    - the setting `TIMEBEFOREJOININGAGAIN_IN_SECONDS`, read in `sub_1424A66C0`;
    - in the game, about 25 mission-logic classes have `OnPlayerJoin`/`OnPlayerLeave` message pairs (for example
      `GcLHealthNetData_OnPlayerLeaveGcLMSG`);
    - ACU-RE-0100 gives the host-leave outcome (return to lobby before the mission starts; continue after it) and the
      fight leave reasons.
12. **Refresh rates are left to Storm.** The bounded corpus search for `SetRefreshRate|MementoTransmissionThreshold`
    finds only Storm's own type functions (`141B77150.c`, `141B771A0.c`, `141B7A8C0.c`). No game caller sets a rate.
13. **Timestamps** (collected from earlier findings):
    - every memento write stamps `+0x50` with session milliseconds, and the receiver keeps the newest (ACU-RE-0084);
    - every message's first slot is stamped with network time at send (`sub_141C41BD0`, ACU-RE-0083 obs 5);
    - intention instances carry their origin peer and start time (ACU-RE-0083 obs 7);
    - the clock is the host-origin session clock (ACU-RE-0078).

### Inferences

- **Version compatibility is implicit.** ACU relies on identical builds. A mismatch shows up as a join failure:
  - the joiner cannot build the host's session descriptor ("version mismatch");
  - or a type or protocol entry is not registered.

  There is no game-level mod or data handshake.
- **The same mission instance is guaranteed by the session flow, not by a check.**
  - The host picks the mission in matchmaking (ACU-RE-0092 obs 1–2), and joiners load the host's mission.
  - `SessionFullyConnectedNotification`, `JoinThroughSession` and `ReturningToLobbyMessage` probably sequence this.
    That is not proven.
- **A joiner gets three kinds of state.**
  - The world-persistence snapshot arrives over the JIP channel.
  - Each object's mementos and active intentions are re-sent when its replica is created (ACU-RE-0083,
    ACU-RE-0105 obs 8).
  - Fight and Domino JIP are separate managers, owned by other agents.
- **Rates are Storm defaults.** The game pushes every memento every tick, and Storm paces what goes on the wire.

### Implementation choice (`coop/core` and AC4Coop)

- **The join handshake** carries the build, data and mod hashes, the protocol table hash and the mission/scene id. On
  mismatch, the host refuses with a named reason. This makes ACU's implicit failure explicit.
- **A join-in-progress channel:**
  - a unicast, fragmented blob (ACU uses 4000 bytes) with a handler id;
  - handlers are registered per subsystem (world persistence, missions, fights);
  - the joiner applies the blobs before it simulates.
- **Join order:** first the world-persistence snapshot, then each replica's full state on creation, then events.

### Unknowns and next checks (live hooks)

- **Who calls the JIP send.** Hook `sub_141C6E240` on the host during a join and read the return address and `r9d`
  (the peer). Expect one call with `r8b` = 2 per joiner.
- **The JIP receive.** Hook `sub_141C549A0` on the joiner and read `[rdx+144]` (id), `[rdx+112]` (count) and
  `[rdx+80]` (index).
- **The version check, live.** Hook `sub_141C0EE50` on the joiner and check it does not reach `0x141C0F38D` in a
  normal join.
- **Still open, not reached in this pass:**
  - the `+0xC1` clear and timeout;
  - the `storm+1648` consumer;
  - the camera-scoped classes (`+208` writers);
  - the meaning of the shape floats;
  - the grid values;
  - lag compensation;
  - desync outside fights;
  - the state sent at hand-over;
  - the real send rates (Storm internals; measure bytes per second per channel live, for example with Storm's
    `BandwidthStatsStateEvents`, `0x145257950`–`0x145257E60`).

## Reproduction status

Static. Decompile the listed VAs in the mapped image above (IDA `acu85`, read-only).
