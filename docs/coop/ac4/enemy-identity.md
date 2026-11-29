# AC4 spec sheet: enemy identity, spawn authority and despawn (from ACU)

For AC4Coop problems A2 (enemy identity across two worlds) and A3 (placement and spawning)
(`docs/coop/AC4COOP_RE_PLAN.md` W1). This sheet states ACU's rules as evidenced, and what each one means for AC4.
**Pattern-only** means AC4 can copy the rule over its own event layer. **Needs hook** means AC4 needs an engine call
it does not have today. All evidence is static; live hooks are listed in ACU-RE-0114.

| # | ACU rule | Evidence | AC4 use | Kind |
|---|---|---|---|---|
| E1 | **A placed entity's net id is its data id.** The id is `(fileId & 0x7FFFFFFFFFFFF) << 7`. Both games load the same data, so they get the same id without any message. | 0114 obs 1 | Key placed spawners, coordinators and guard posts by their data identity. This replaces P4's `hash(archetype, spawnCell, spawnIndex)`; keep the hash only where AC4 has no stable data id. | needs hook (read AC4's data id of a placed entity) |
| E2 | **A runtime child's id is its parent's id plus a slot:** `parent + (slot << 58)`. The owner numbers its slots with a counter (`2·(n mod 31) + 1`); one family uses slot 1. | 0114 obs 2, 4, 5 | "Spawner id + slot". A spawner's n-th spawn gets the same id on both games, provided both count spawns in the same order. Let the host send the slot to be safe. | pattern-only |
| E3 | **The owner spawns runtime children and the other game builds a replica from a record.** The record carries the id, transform fields and template reference. The replica is created with role replica. | 0114 obs 3–4 | The host spawns and sends `{childId, template, transform}`. The guest builds a puppet. | pattern-only, plus AC4's spawn call |
| E4 | **The role is written at instantiation, from a record flag, and can be demoted later.** A replica can use a replica-specific template when the builder has one. | 0114 obs 6–7 | For placed content, both games spawn from data. The guest marks its copy as a puppet (no AI decisions, no damage apply) once the host claims it. | needs hook (AI enable/disable per NPC) |
| E5 | **No NPC-spawn message exists.** Coordinators replicate their state (waves to spawn, coordinator state, force-unspawn), and each game spawns from its own data. | 0114 obs 9 | Sync coordinator state (alerted, wave n, done) from the host, not individual spawns, for placed missions. | pattern-only |
| E6 | **Crowds are never networked.** Crowd humans are local masters on every game. Only stimulus events (danger, victim, attractor) and staged crowd events, created on the controller's owner, are sent. | 0092 obs 17, 0114 obs 11 | Do not sync civilians. Send "danger at P" events so each local crowd flees. | pattern-only |
| E7 | **Networked NPCs never use the crowd spawn route.** They are instantiated from a template, added to the world and have their behaviour started. | 0114 obs 3, 6 | A3's crash: AC4 should look for its world-builder instantiation (the path that streams placed guards in), not the crowd spawner, to create a guard-shaped body. | needs hook |
| E8 | **Interactive objects are arbitrated by their owner.** Every game keeps a local mirror; the owner's copy decides. "Ready" goes to the first writer, "in use" to the last writer. | 0114 obs 12 | The host holds `{inRange, ready, inUse}` per door, chest or lock. The guest sends its intent and shows the mirror. Add a capacity check on in-use. | pattern-only |
| E9 | **Despawn and unload:** the give-to-any-peer fallback (`sub_141C43390`) exists, but its trigger and the replica delete timing are not established. | 0103 obs 6, 0114 obs 8, 10 | Provisional: on owner unload, hand the NPC to the other player if it is in range, else despawn on both games by id. | open |

## Open (tracked in ACU-RE-0114)

- the mission-NPC creator under `Coord_Spawn_*` and who sets the instantiation role byte;
- the game-side handler of `CreateReplicaEvent` / `DeleteReplicaEvent`;
- the fallback's trigger;
- whether systemic `FRV_Coord_Toy_*` guards bind by data id (live S2).
