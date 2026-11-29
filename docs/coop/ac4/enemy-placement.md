# AC4 spec sheet: enemy placement and guard coordinators (from ACU)

For AC4Coop problems A2 (enemy identity) and A3 (placement and spawning), `docs/coop/AC4COOP_RE_PLAN.md` W1.3.
Source finding: ACU-RE-0113 (static). **Pattern-only** means AC4 can copy the rule over its own event layer.
**Needs hook** means AC4 needs an engine call it does not have today.

| # | ACU rule | Evidence | AC4 use | Kind |
|---|---|---|---|---|
| P1 | **One owner per coordinator.** Guard post, patrol, blocking guard, bodyguard, ambush, defend, sniper and patrol-tracker handlers run only on the coordinator's master. | 0113 obs 1–2 (101 of 104 handlers guarded) | The host owns every mission coordinator. | pattern-only |
| P2 | **Every coordinator message is a request to the owner** (send mode 4). Without a network, the sender calls the handler locally. | 0113 obs 1 | The guest never changes coordinator state directly. It sends `coord_request(coordId, msg)` to the host. | pattern-only |
| P3 | **Placement comes from mission data on each game.** No guard position is sent. The owner sends only dynamic state: NPC state, target, threat leader, wave index, counts, patrol index. | 0113 obs 3–5, inference | Both games load the same mission. The host sends state edges, never positions for placement. | pattern-only |
| P4 | **Random placement choices are rolled only on the owner** (ambush wave count, per-wave NPC count) and replicated. | 0113 obs 4 | Roll on the host, send the result. Never roll on both games. | needs hook (AC4's wave or spawn-count site) |
| P5 | **Identity = coordinator + slot.** A spawn gets `100000·k + slot` (slot = index in wave, or `i + size·wave` when looping), and a seed derived from that id. | 0113 obs 6 | Replace P4's `hash(archetype, spawnCell, spawnIndex)` with `SpawnKey{coordinator, wave, slot}`. Use it as the cross-game id, and derive the spawn seed from it. | needs hook (AC4 spawner) |
| P6 | **After spawn, the coordinator tracks a guard by entity handle.** The NPC's own master reports `(wave, slot) → status` and `Add_NPC(handle)`. | 0113 obs 7, 9 | Keep a map `SpawnKey ↔ network entity id`. The owner of the NPC reports its status to the host. | pattern-only |
| P7 | **Per-player perception reports.** GuardPost, Bodyguard, Defend and Ambush keep a participant list keyed by the sender's id. Each game reports its local player's flags (visible, warning zone, pushed, in range), and the owner decides. | 0113 obs 2–3 | Helps A1: the guest reports "my player is in this post's warning zone or visible", and the host's coordinator reacts without its AI perceiving the puppet. | pattern-only, plus AC4's zone tests |
| P8 | **Patrol progress comes from the guard's owner:** patrol index, and start position relative to an anchor entity. | 0113 obs 8 | When ownership is fixed on the host, the host sends the patrol index. The guest moves its copy along the same local path. | pattern-only |

## Open (tracked in ACU-RE-0113)

- whether the ambush wave spawn runs on every game or only on the owner (live hook `0x140E7E000`);
- the meaning of `k` in `100000·k`;
- non-ambush coordinators (posts, patrols) probably bind pre-placed world NPCs by entity id; not traced;
- flag meanings in the GuardPost and Bodyguard participant entries;
- the FleeToCrowd and Sniper handlers.
