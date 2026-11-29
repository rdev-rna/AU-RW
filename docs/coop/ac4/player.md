# AC4 spec sheet: the player puppet and player data (from ACU)

For AC4Coop problem A7 (the player puppet) and W10 (`docs/coop/AC4COOP_RE_PLAN.md`). This sheet states ACU's rules
as evidenced, and what each one means for AC4.
- **Pattern-only** means AC4 can copy the rule over its own event layer.
- **Needs hook** means AC4 needs an engine call it does not have today.

| # | ACU rule | Evidence | AC4 use | Kind |
|---|---|---|---|---|
| P1 | **Position is dead-reckoned.** Position, velocity and heading are sent past thresholds: 5 cm or 50 cm prediction error, 2.5 m or 4 m distance, 10° heading. The receiver keeps the newest update and extrapolates. | 0076, 0077 | Replace the 33 kB/s mirror with threshold sends plus extrapolation. | pattern-only |
| P2 | **Actions travel as intentions.** The owner starts an action; the replica starts the same action locally with the same parameters. | 0080, 0081 | Send "start action X(params)" events, and have the puppet play them. | needs hook (AC4 action start on the puppet) |
| P3 | **The replica's AI state may refuse an intention.** | 0101 | Log refusals; do not assume every event was applied. | pattern-only |
| P4 | **Leaps are contracts** sent at takeoff: takeoff point, landing point and directions. | 0094 | Send one leap event, and land the puppet on the given point. | needs hook |
| P5 | **The loadout replicates by reference.** The whole list is sent on change and on re-creation. The drawn slot is enforced every frame. | 0105 | Send item IDs, not meshes; re-assert the drawn weapon every frame. | pattern-only |
| P6 | **Skills are an owner-authored u64** in the avatar state (`HumanAvatar +0x18`). They are also sent as an RFC. | 0111 obs 2 | Replicate the set of unlocked upgrades as a bitmask if it changes the puppet's moves. | pattern-only |
| P7 | **Only the owning game sends player data,** with mode 4 (owner broadcast). | 0111 obs 3–4 | Each game sends only its own player's data. | pattern-only |
| P8 | **Some events are addressed to one player** (healing, morphing). They carry the target player, and only that player's game applies them. Healing is rate-limited against the sender's time stamp. | 0111 obs 5–6 | Send `heal(target, amount)` and similar; apply only when the target is the local player. | pattern-only |
| P9 | **Everything is stamped with the shared session clock,** and the newest wins. | 0078, 0084, 0111 obs 9 | Use one host-relative millisecond clock for all events and states. | pattern-only |
| P10 | **Join-in-progress re-sends active intentions and stored messages,** unicast to the new peer. | 0083 | On join, re-send the current loadout, the skills and the active action. | pattern-only |
| P11 | **Features with no AC4 counterpart:** boosters, morphing, villa trophies, refill stations and Rift weapons. | 0111 | Not needed. | ACU-only |

## Open (tracked in ACU-RE-0111)

- the loadout blob consumer on the replica;
- `SetSelected*` values per weapon class (only heavy = 3 is known);
- the other `HumanAvatar` fields;
- the handlers of the comms (`OnLetsGo`, `OnThanks`, countdown), emotes, pings and the partner HUD (`UIPlayerInfo`).
