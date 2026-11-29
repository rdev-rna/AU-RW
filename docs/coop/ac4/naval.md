# AC4 spec sheet: ships, cannons, crew and boarding (from ACU)

This sheet covers AC4Coop problem A6 and decision D-004 (`docs/coop/AC4COOP_RE_PLAN.md` W9). ACU has no ships, so
these rules come from its closest patterns:
- the Rift mounted weapons;
- NPC-driven carriages;
- stamped entity state;
- the fight director.

Evidence is static: ACU-RE-0115 unless another finding is named.

**Pattern-only** means AC4 can copy the rule over its own event layer. **Needs hook** means AC4 needs an engine
call it does not have today.

| # | ACU rule | Evidence | AC4 use | Kind |
|---|---|---|---|---|
| N1 | **The driver, not the vehicle, is the replicated unit.** A carriage has no net class. The driver's intentions (`FlickReins`, `PullReins`, `NavigateOnVehicleToPatrolPoint`) replicate, and each game drives its local carriage from them. | 0115 obs 7 | Ship = owned entity. AC4 must also send its transform, because sailing is player-driven and physics-heavy (see N2). Do not rely on replaying commands. | pattern-only |
| N2 | **Owned state is stamped.** The owner writes a small state with a sequence stamp, and receivers apply only stamps `>=` the stored one. Examples are entity position and quaternion, and mounted-weapon vec3 plus two u32. | 0115 obs 5, 8 | Ship transform and hull HP from the ship's owner, with a stamp. This replaces a mirror both games may write. | pattern-only |
| N3 | **Health authority = the owner applies damage and sends the result.** No ACU vehicle or weapon carries replicated HP. Characters' health comes from the owner (`RFCSetMasterLife`). | 0092 obs 11, 0106 obs 9, 0115 inference | **D-004:** the hull HP of the guest's ship is written only by its owner. A cannon hit from the other game is forwarded as `damage(attacker, ship, amount, point)`. Sinking is an owner-sent edge event. | pattern-only, plus AC4's hull damage site (needs hook) |
| N4 | **Cannons = operator commands from the operator's owner.** NPC gunners: the owner sends enter, fire and reload, which only replicas apply. Players: `UseRiftWeapon(weapon)`, `SetRiftWeaponAimingAngle(3×f32)`, `StartFiringRiftWeapon(target, point, flag)`. | 0115 obs 2, 4 | Send `man(gun)`, `aim(angles)`, `fire(target, point)`, `reload`. Replicas show the broadside but never apply its hits. | pattern-only |
| N5 | **Whose hit counts: the victim's owner.** An impact on an NPC is applied only where the NPC is not a replica (`TryRiftThreatImpact`). Rift weapon hits build ordinary damage events at the victim. | 0115 obs 3, 6 | Cannon hits on enemy ships and crew are applied by the owner of the victim (the host for AI ships). | pattern-only |
| N6 | **Claims are first-wins on the owner.** `RequestOutpostMaster` keeps the first claimant and ignores later ones. | 0115 obs 1 | Helm and gun seats: ask the ship's owner, which grants the first request. | pattern-only |
| N7 | **Crew = migrating NPCs.** Ownership follows the nearer player, with hysteresis. | 0097, 0103 | Crew and boarders are NPCs with one owner each, and identity uses the A2 hash. | pattern-only |
| N8 | **Boarding = fight-director hand-over.** One arbiter, the director's owner, grants attack tickets, and damage goes to each victim's owner. | 0106 | When ships lock for boarding, both crews join one fight whose director is owned by one game. | needs hook (AC4's attacker-selection site, as combat C4) |

## Open (tracked in ACU-RE-0115)

- what the mounted-weapon fields `+0x180`, `+0x208` and `+0x20C` mean;
- whether the weapon impact callback also runs on replicas, which would be a double-hit risk;
- the owning class of `NetStaticEntitySynchronisation`;
- doors and destructibles;
- live confirmation of every rule above.
