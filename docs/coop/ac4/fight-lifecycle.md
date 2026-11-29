# AC4 spec sheet: fight lifecycle (owner, membership, join-in-progress), from ACU

For AC4Coop problem A4 and plan W4.3–W4.8 (`docs/coop/AC4COOP_RE_PLAN.md`). Evidence is static (ACU-RE-0108, with
ACU-RE-0102 and ACU-RE-0106). **Pattern-only** means AC4 copies the rule over its own event layer. **Needs hook**
means AC4 needs an engine call it does not have today.

| # | ACU rule | Evidence | AC4 use | Kind |
|---|---|---|---|---|
| L1 | **One fight director per world.** It sits inside the world component `Fight2WorldComponent`; its master flag is that component's net-object master flag. | 0108 obs 1 | One arbiter per session, on the host. Never one per fight or per guard. | pattern-only |
| L2 | **Only the director's master arbitrates.** The director tick runs its decision code only with the master flag set. | 0108 obs 3, 0106 obs 3 | Guests never decide tickets, locks or reactions; they ask the host. | pattern-only |
| L3 | **A new master rebuilds, then announces.** On the edge it re-derives its state from the live fighters, then sends `FightDirectorMasterChanged`. Nothing is transferred. | 0108 obs 2 | If AC4 ever moves the arbiter (host leaves), rebuild from live guards on the new host and broadcast `arbiter_owner(peer, epoch)`. Add the epoch; ACU has none. | pattern-only |
| L4 | **Followers queue owner announcements** until their own owner flag is refreshed. | 0108 obs 4 | Apply the owner change before acting on arbiter messages that follow it. | pattern-only |
| L5 | **No load-balance hand-over of fights.** The handler gives an NPC to a peer, but no readable code sends it. NPCs move by distance only. | 0108 obs 5, 0103 | Do not build it. AC4 keeps guards on the host. | ACU-only |
| L6 | **Lockstep padding on owner change.** A peer told a member's owner changed repeats that member's last input up to the announced frame. An unknown member is kicked, and only its master may kick. | 0108 obs 6–7, 0102 | Only if AC4 adopts lockstep fights (C6 in `combat.md`). With outcome sync, the matching rule is: a guest that loses contact stops sending inputs and the host keeps the guard on its last order. | ACU-only unless lockstep |
| L7 | **Join-in-progress is request, reply, snapshot.** The joiner asks; a current member answers with a reply then a member-state snapshot (about 39 fields), or with a failure. | 0108 obs 9 | A late guest asks the host for the current fight: members, targets, health, current action per guard. A failure answer is allowed and must be handled (retry or watch only). | pattern-only |
| L8 | **Kill authority is the owner's.** No replica-side kill was found; damage on a body another game owns is forwarded (combat.md C2). | 0106 obs 9, 0108 inference | AC4's guest→host kill relay; the host's death edge is final. | pattern-only |

## Open (tracked in ACU-RE-0108)

- which peer masters `NetFight2WorldComponent`, and what host migration does to it;
- the JIP snapshot's field meanings, and the kill, kick and leave bodies;
- firearms and bombs: whose hit decides, and whether projectiles are replicated (handlers located, not read);
- corpses: `ZenHealthReplication_RFCRequestSetDeadBodyExpiredState` (senders located, W5); how ACU avoids reviving a
  corpse or killing a dead body is not answered here.
