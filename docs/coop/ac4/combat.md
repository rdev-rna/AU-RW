# AC4 spec sheet: combat with several players (from ACU)

For AC4Coop problems A4 (combat apply path, guest→host kills) and the multi-player fight
(`docs/coop/AC4COOP_RE_PLAN.md` W4). This sheet states ACU's rules as evidenced, and what each one means for AC4.
**Pattern-only** means AC4 can copy the rule over its own event layer. **Needs hook** means AC4 needs an engine call
it does not have today.

| # | ACU rule | Evidence | AC4 use | Kind |
|---|---|---|---|---|
| C1 | **One owner per NPC.** It simulates the NPC and is the only game that applies damage to it. Ownership follows the nearer player, with hysteresis (claim about 50 m, release 55–89 m). | 0092 obs 18–20, 0097, 0103 | Matches AC4's "enemies driven from the host" with a fixed owner. Migration is an option, not a requirement. | pattern-only |
| C2 | **A hit on an NPC another game owns is forwarded, never applied.** The owner rebuilds it as a local damage event: attacker, kind→subtype, amount, direction, flags. | 0092 obs 14–15, 0106 obs 9 | The guest→host kill relay: the guest sends `damage(attackerId, victimId, kind, amount, dir)`. The host applies it through its own damage path (AC4's `SetLife` route, D-016) and answers with health or death. | pattern-only, plus AC4's apply site |
| C3 | **Health returns from the owner** (`RFCSetMasterLife`, `MaxLife`, `DamageDealer`). | 0092 obs 11 | Send health edges or death (AC4 invariant 2), never absolute values from the other world. | pattern-only |
| C4 | **Attack tickets.** An NPC must hold a ticket for its target before attacking. One arbiter (the director's owner) grants or refuses per target, up to a capacity. Over capacity, a random overflow roll may grant anyway. Grants carry a random duration. A release frees the attacker from every target in the pool and starts a per-holder cooldown. | 0106 obs 1–6, live 2026-11-29 (host owns the director; pool 1 capacity 1; 2–4.6 s) | With two players, each player is a target with its own capacity, so guards split between them. AC4 needs an arbiter on the host and a "may I attack" gate on each game's NPC AI. | needs hook (AC4's attacker-selection site) |
| C5 | **Only the arbiter rolls randomness.** Other games receive the result. | 0106 obs 3 | Never roll on both machines. | pattern-only |
| C6 | **Fights are lockstep.** Each member's per-frame inputs (buttons, directions) are exchanged, both games simulate, and moves are chosen locally from the equipped weapon's data. | 0102, 0105 obs 6 | Optional for AC4. It needs identical simulation and data on both games, so AC4's outcome sync (C2–C3) is the safer default. | ACU-only unless AC4 can run deterministic fights |
| C7 | **The weapon is known by reference.** The loadout replicates as item references, and the drawn slot is enforced per frame on the replica. | 0105 | The puppet shows the right weapon, and moves follow from local data. | pattern-only |
| C8 | **Melee locks are recorded on the owner.** A fighter asks the fight director's owner to lock a target; the owner writes the locker into the target's entry. There is no capacity check, so the last request wins. | 0106 obs 7 | A host-side "who is engaging this guard" record, set only by the host, keeps both players from being shown as the same guard's duel partner. | pattern-only |

## Open (tracked in ACU-RE-0106)

- per-pool capacities, the overflow chance and the meaning of each pool;
- what counts a released holder's cooldown down;
- melee and aiming locks;
- who owns the fight director and when it migrates;
- corpse expiry (`RFCRequestSetDeadBodyExpiredState`);
- fight join-in-progress;
- whose hit counts for firearms.
