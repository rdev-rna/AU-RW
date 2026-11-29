# AC4 spec sheet: enemy authority and the replica NPC (from ACU)

For AC4Coop problem A3 (enemy placement and authority; `docs/coop/AC4COOP_RE_PLAN.md` W2). This sheet states
ACU's rules as evidenced and what each one means for AC4. **Pattern-only** means AC4 can copy the rule over its
own event layer. **Needs hook** means AC4 needs an engine call it does not have today.

## Two authority modes

- **Fixed owner** (AC4's current choice, host-driven enemies): the host owns every synced enemy. The rules below
  still apply; only migration is dropped.
- **Migrating owner** (ACU): ownership follows the nearer player. The radius R is a world load-distance grid at
  the focus; release at R − 40, claim at R − 45, planar (0103). Live it showed as claim about 50 m, release
  55–89 m (0092). The owner gives the master role; the backend accepts or refuses; no state is sent at hand-over
  (0097, 0103).

## Rules

| # | ACU rule | Evidence | AC4 use | Kind |
|---|---|---|---|---|
| E1 | **NPCs and players use different channels.** Intentions are registered on `NetNpc`; all 171 behaviour messages are registered on `NetPlayer` and apply only to a player-avatar replica (kind 1). | 0080 obs 1; 0110 obs 1–2 | Send NPC commands as intentions (goal + parameters), player actions as behaviour messages. Reject a behaviour message aimed at an NPC. | pattern-only |
| E2 | **A replica NPC re-enacts the owner's intentions.** It decodes the intention and starts the same intention locally through StartIntention; a newer intention replaces the old one (no queue). | 0080 obs 3–4; 0101 inference 2 | The non-owner's guard gets "navigate to X", "attack Y", "look at Z" and runs it with local animation and pathing. | needs hook (AC4's NPC task/goal start site) |
| E3 | **On a replica, local AI decisions are refused at the start gate.** StartIntention refuses start-context source 2 when the net component is a replica. | 0080 obs 4; 0082 correction | Switch off the guard's own *decision output* on the non-owner, not its whole update: keep animation, physics and the intention executor running. | needs hook (AC4's decision → task site) |
| E4 | **Whether the replica's behaviour tree still ticks is not known.** | 0110 unknowns | Safe default: let it tick, block its output (E3). Confirm with the gate hook in 0110. | open |
| E5 | **A message applies only if the current AI state wants it.** States act, accept, refuse or ignore each event; cover events are refused in 46 of 85 states. | 0101 obs 4; 0110 obs 4 | Make a refused or ignored message visible (log, retry or resync), never drop it silently. | pattern-only |
| E6 | **AI locks are a list of holders on the owner.** Any game asks the lock's master (send mode 4); the master appends `{owner, handle, asking peer}`; release removes the matching entry; dead holders are pruned; no capacity check. Requests made before the net object is ready are queued and sent later. | 0110 obs 5 | A host-side "reserved by script or player" list per guard (e.g. a mission cutscene or a takedown) blocks normal AI on both games. Keep it on the owner only. | pattern-only |
| E7 | **Damage, health and attack arbitration stay with the owner.** | 0092, 0106; `combat.md` C1–C5 | Unchanged by migration: route to the current owner. | pattern-only |

## Open (tracked in ACU-RE-0110)

- whether the replica NPC's behaviour tree ticks;
- AI-state names (state `+36`), live;
- what reads an AI lock, and which actions take one;
- group AI (`NetAbstractGroupAI`, `GSrvGroupFormationNetData`): who owns a group and whether members migrate
  together.
