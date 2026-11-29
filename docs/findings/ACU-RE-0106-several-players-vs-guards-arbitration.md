# ACU-RE-0106 — How does ACU arbitrate a fight between several players and the same guards?

Date / investigator / related task: 2026-11-29 / Claude (Opus 5.5), static (IDA Hex-Rays) / #85, AC4Coop plan stride 1
(`docs/coop/AC4COOP_RE_PLAN.md` W4.1–W4.3)
State: established for ownership, capacity and duration (live, 2026-11-29); the rest is static.
- Established:
  - an NPC must hold an attack ticket before it attacks;
  - ticket requests go to the owner of the conflict-loop director, which alone decides;
  - the grant rule, the random duration and the dispatch that applies a grant;
  - the data layout of directors, pools, tickets and holders;
  - the damage-to-owner rebuild on the owner (the live route is ACU-RE-0092 obs 14–15).
- Not established:
  - per-pool capacities and overflow chances (data);
  - what pool 3 and the other pools mean;
  - what counts a released holder's cooldown down;
  - melee-lock release and aiming locks;
  - how the fight director's owner is chosen.
  - Observations 1–6 were confirmed live on 2026-11-29 (section "Live run").

## Provenance

Binary path / SHA-256 / image base / VA / RVA: captured mapped main image, SHA-256
`9a1124f1c4c368939ad3d08315b3dc968e6e48cc22f7b096f34a94a5e7380520`, image base `0x140000000`. IDB
`local/85-coop-ida/ACU.runtime-analysis.pe.i64`.

Corpus path and lines / export identity status: not used.

Archive identity / byte range / range hash / file ID (hex string): not applicable.

Stored and decoded lengths / SHA-256: not applicable.

Tool/provider/version / evidence IDs or saved output:
- IDA Pro (idalib, Hex-Rays) through ida-pro-mcp.
- Handler addresses come from `local/coop/message_handlers.json` (ACU-RE-0098). Message names come from the atlas
  (ACU-RE-0072).

Backend boundary: Storm routing of the mode-4 sends is recorded from the game side only (ACU-RE-0092 obs 15).

## Result

### Observations

1. **An NPC asks before it attacks.**
   - `sub_140997FE0` is an AI routine. It:
     1. reads the NPC's fight director (`sub_140A895C0` on NPC `+992 → +96`) and its current fight target
        (`sub_1404A1F00`);
     2. calls `sub_140A8C380(director, 3, target, self)`;
     3. arms a timer of 30000 (at NPC `+1176`…`+1208`);
     4. starts an intention (`sub_140736770`, with a mode of 22, 2 or 5 from a setting at `+1828`).
   - **`sub_140A8C380`, "may I attack?"** It takes the director's lock (`+120`) and finds the pool whose id (`+28`)
     matches, in the director's list (`+32`, u16 count `+42`). Then:
     - it looks for the requester's holder record (`sub_140B22B20`);
     - with an active one (`+44` = 0 and `+60` = 0), it returns 1;
     - otherwise it calls the sender `sub_140A8C800` and returns 0, and the NPC waits.
2. **The request goes to the director's owner.**
   - `sub_140A8C800`, when the director has a net object (`+184`), sends `RequestTicket_Master` with mode 4
     (`sub_140A10A70`). Mode 4 is the send-to-master route of ACU-RE-0092 obs 15.
   - Without a net object, in solo play, it calls the owner's handler `sub_140A8C710` directly.
3. **Only the owner decides** (`sub_140A8C710`, the `RequestTicket_Master` handler).
   - It runs only when `sub_141C53E20(director net object)` is true: no Storm object, or Storm state `+56` ≠ 1.
     That is, the director is not a replica here.
   - It finds the pool, then applies the grant rule `sub_140B22970(pool, target, requester)`:
     - if the target has no ticket yet (`sub_140B22C10`), **grant**;
     - if the requester already holds that target's ticket (`sub_140A8E200`), or the ticket is full (holders `+50` ≥
       capacity `+52`), **refuse**, unless the pool's overflow chance (float `+32`, refused when ≤ 0) wins a roll;
     - otherwise **grant**.
   - The roll uses the game LCG at `qword_14525FAE0+4`: `x = 1664525·x + 1013904223`, uniform = `(x >> 8)·2⁻²⁴`.
   - On a grant, it draws a duration uniformly between a minimum and a maximum that the pool's virtual `+48`
     returns (`sub_140B22CA0`, the same LCG). It replies through `sub_140A8C530`.
4. **The grant reaches everyone, or the requester.**
   - `sub_140A8C530` sends `RequestTicket_Dispatch` with mode 4 when networked. It carries the pool, target,
     requester, duration and a context value. In solo play it applies locally.
   - The dispatch handler `sub_140A8C460`:
     1. gets the target's ticket (`sub_140B22C10`), or creates it (`sub_140B22A30`);
     2. adds the requester as a holder (`sub_140A8E020`). That allocates a 64-byte holder record (`sub_140A25350`)
        and grows the list at `+40` (count `+50`) by a third, or by 4 below 24 entries;
     3. posts two notification objects to the event system (`off_145221CF8` vtable `+40`).
5. **Release starts a cooldown; it does not remove the holder.**
   - `ReleaseTicket_Master` (`sub_140A8BDF0`) runs under the same owner guard (`sub_141C53E20`). It clears a byte in
     the message (`+24 → +17`), finds the pool and calls `sub_140A8BC30`.
   - `sub_140A8BC30` sends `ReleaseTicket_Dispatch` with mode 4 when networked, or calls the dispatch handler locally.
   - The dispatch handler (`sub_140A8BBA0`) optionally stores a value from the message (`+28`), then calls
     `sub_140B22E40(pool, attacker, context)`.
   - `sub_140B22E40` walks **every ticket in the pool**. For each active holder record of that attacker (`+44` = 0),
     it sets:
     - `+48` = context;
     - `+44` = `(int)(holder float +40 × 1000)`.
   - So a release frees the attacker from all targets in that pool at once. The holder stays listed, with a
     cooldown in milliseconds that is non-zero (inactive) until something counts it down. What counts it down was
     not found.
6. **Data layout.**

   | Object | Fields |
   |---|---|
   | Director | pools `+32`, count `+42` (u16); lock `+120`; net object `+184` |
   | Pool | id `+28`; tickets `+16`, count `+26` (u16); overflow chance `+32` (float); virtual `+48` gives (min, max) duration |
   | Ticket | target handle `+16` (compared by `sub_1401F32D0`); holders `+40`, count `+50` (u16), capacity `+52` |
   | Holder | requester handle `+16`; seconds `+40` (float, cooldown source); cooldown ms `+44` (u32, 0 = active); context `+48`; byte `+60` (0 when active) |

7. **A melee lock records who holds it, with the same send-to-owner pattern.**
   - `sub_1404B3300` sends `RequestFightTargetMeleeLock_RFC` (mode 4) when the fight director has a net object
     (`+904`), else it calls the handler.
   - Its callers are `sub_1404BBAA0` and `sub_1404BD890`.
   - The handler `sub_1404B3270(director, target, locker)`:
     - looks up the target's entry, by handle (`target+8`), in the director's map at `+104`, under the read lock
       `+112`;
     - if entry byte `+69` is clear, tail-calls `sub_140569520(entry + 232, locker)` (`r8` → `rdx` at
       `0x1404B32D3`).
   - `sub_140569520` is a spin-locked, reference-counted handle assignment. So the effect is: the target's entry
     now names the locker.
   - There is no capacity check, so the last request to reach the owner wins.
   - The release, aiming-lock and "finished using" messages have their own handlers (`0x1404B19E0`…`0x14049DA90`);
     they were not read.
8. **The fight director's master change is queued.**
   - `FightDirectorMasterChanged_RFC` (`sub_14049B9D0`) builds a 16-byte event object (vtable `0x142EA5538`).
   - It either posts the event at once, or appends it under the lock `+720` to a queue at `+708`, drained later.
   - The sender, and the rule that picks the director's master, were not found.
9. **Damage to an NPC's owner is rebuilt as a local hit.**
   - Both `SendFightDamageEventToMaster` handlers apply only when the victim is master here (`entity+212 & 0xC0000`
     = `0x40000`):
     - `NetHumanIntention`: `sub_140734650` → `sub_1407346F0`;
     - `NetBehaviorAI`: `sub_1406D3F30` → `sub_1406D3FA0`.
   - They take a `FightDamageEvent` (`sub_140BC7BE0`) and initialise it with `sub_140BDE710`:
     - attacker handle (`+88`), direction (`+48`), damage kind `+84`;
     - kind maps to a subtype at `+20`, for example 6→10, 8→5, 7/10→19, 14→24, 15→26;
     - amount `+80`, flag `+125`.
   - They then copy message `+92`/`+96` to event `+20`/`+28`, `+104` to `+368`, and bits `+126`/`+127` into the flag
     word `+40`.
   - The `NetHumanIntention` version also copies `+120` to `+16` when the attacker is a local master player
     (kind 1).
   - The event is posted to the victim's event queue (`sub_141E2E640` → `sub_1420F5B40`), or delayed
     (`sub_141E2E7A0`) when the handler's fourth argument is non-zero.
   - Live (ACU-RE-0092 obs 14–15):
     - a hit on a replica is sent to the owner, which applies it and passes it on;
     - health returns through `RFCSetMasterLife`.

### Inferences

- **Several players against the same guards: one arbiter per director.**
  - Guards may be owned by either game (ownership follows the nearer player, ACU-RE-0097/0103). Every one of them
    asks the director's owner for a ticket against its target.
  - Tickets are kept **per target**, so each player is a separate target with its own attacker capacity. Two
    players fighting one group therefore split the guards between them under one consistent count.
  - The random overflow and duration rolls happen only on the director's owner, so the games cannot disagree about
    who may attack.
- **A non-owner never applies damage.** It forwards the hit. The owner runs its normal local damage pipeline, and
  health replicates back. No game applies the same hit twice.
- **The NPC waits while its request is in flight.** `sub_140A8C380` returns 0 until the grant arrives, so a slow
  owner slows attacks rather than letting extra attackers through.

### Implementation choice (`coop/core` and AC4Coop)

- A `TicketArbiter` owned by one peer (AC4: the host, or the owner of the fight):
  - `request(pool, target, attacker)` → `grant(duration)` or `refuse`;
  - capacity per target;
  - an optional overflow chance, rolled only by the arbiter;
  - holders keyed by attacker.
- NPC AI on every game asks before attacking, and waits for the grant.
- Damage to a body this game does not own is forwarded to its owner and never applied locally (AC4's guest→host kill
  relay). The owner sends health or death back as an edge event (AC4 invariant 2).

Modern improvements over ACU:
- release tickets explicitly on death, on target loss and on duration expiry, and count cooldowns down in one place;
- a request timeout, so an NPC whose request was lost does not wait for ever;
- the arbiter logs every refusal with its reason (full or overflow-roll lost).

### Unknowns and next checks

- **Live, two players against one guard group** (plan scenario S8). Hook on both games:
  - `sub_140A8C380` (request), `sub_140A8C710` (owner decision), `sub_140A8C460` (dispatch) and `sub_1406D3FA0`
    (damage execute);
  - expected: requests on whichever game owns each guard; decisions only on the director's owner; dispatches on
    both.
- **Capacities and overflow chances.** Read pool `+32` and ticket `+52` live. Name the pools: id 3 is the one used by
  `sub_140997FE0`.
- **Cooldown tick.** What decrements holder `+44`; and `RegisterQuickTicketRFC` (`0x140A8B500`).
- **Melee and aiming locks.** The release, aiming and "finished" handlers, and what entry byte `+69` means.
- **The director's owner.** Who sends `FightDirectorMasterChanged_RFC` and `RFC_RequestLoadBalanceMigration`, and
  when.

## Live run (2026-11-29, two games, DEFEND Danton)

Setup:
- the LAN testbed (`tools/coop_lan/README.md`): game A is the joiner, game B the host;
- probe execution hooks on both games, logged with `gearwatch.py` (which now records all registers);
- `regen.py` kept every body's life at max on the game that owns it, with data writes only. This kept Danton and the
  guards alive, but not the players: they still went down, probably through the knock-out path (ACU-RE-0109);
- `ticketsample.py` read the directors' pools, tickets and holders every 0.25 s.

The outputs are ignored machine data in `local/coop/live-ac4-20261129/` (SHA-256 prefixes):
- `s1_identity_tickets.jsonl` `0fb7da44e72f131a`;
- `regen_fight.jsonl` `37457f59722aa331`;
- `tickets.jsonl` `07a41751a133dbb4`.

Results:
1. **One director, owned by the host.**
   - The director's Storm state (net object `+16` → `+56` → `+440` → `+56`) was 1 (replica) on the joiner and 0
     (master) on the host.
   - Both games enter the master handler `0x140A8C710`, always from the send routine (return `0x140A10C70`): 364
     calls on the joiner, 409 on the host.
   - Only the host passes the owner check. The dispatch `0x140A8C460` then ran on both games, entered from the
     network-receive path (return `0x140A1768A`): 8 times on the joiner and 10 on the host.
2. **Both games hold the same ticket table.** The samples show the same tickets and holders on each game: the grant
   is applied everywhere, and only the decision is single-owner.
3. **Pools and capacity.**
   - The director has three pools, ids 1, 2 and 3. The overflow chance is 0 for pools 1 and 2 and 0.2 for pool 3.
   - This fight used pool 1 only. Every pool-1 ticket had capacity 1: **one attacker per target at a time**.
   - 7 distinct targets were seen on each game.
4. **Duration and release.**
   - Holder `+40` (seconds) varied between about 2.0 and 4.6 s (for example 2.01, 2.39, 3.24, 3.74, 4.16, 4.62).
   - On release, `+44` became the duration × 1000 (3.6 s gave 3597 ms) and counted down. This matches observation 5.
5. **Damage on the owner.** The `NetHumanIntention` damage executor `0x1407346F0` ran twice on the joiner, the owner
   of the victim, entered from its message handler (return `0x1407346D2`). No game applied a hit to a body it does
   not own.

What this means for AC4: the host arbitrates attackers, one attacker per target in the common pool, with a random
2–4.6 s window, and the grant is broadcast. Implement exactly that in `coop/core`'s `TicketArbiter`.

## Reproduction status

Static. Each observation names its addresses in the capture above.
