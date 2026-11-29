# AC4 spec sheet: perception and stealth with two players (from ACU)

For AC4Coop problem A1 (guards do not perceive the other player's puppet), plan W3. This sheet gives ACU's rules as
far as they are evidenced (ACU-RE-0107, static) and what each one means for AC4. **Pattern-only** means AC4 can copy
the rule over its own event layer. **Needs hook** means AC4 needs an engine call it does not have today.

| # | ACU rule | Evidence | AC4 use | Kind |
|---|---|---|---|---|
| P1 | **The remote player is its own body class** (`HumanReplica`, 14 of 43 slots overridden). Its differences are a driver sub-object at `+456` that replaces two base per-frame updates, two removed base calls, and a positional action slot (40). None of the bodies read touches awareness directly. | 0107 obs 7, 0092 obs 12 | AC4's puppet is a duplicated local body. Whether ACU's guards see the replica through an engine target list is **not established**, so ACU gives no registration list yet. | open |
| P2 | **No "my player was seen" message.** Witness messages are NPC-to-NPC (a guard asks a witness NPC for line of sight or last-known position; the witness answers). They go through the stimulus director's owner and arrive as events on the named NPC. | 0107 obs 1 | Use the same shape for guard-to-guard coordination: `witness_request(guardA, guardB)` → event on `guardB`. | pattern-only |
| P3 | **Awareness zones are per player.** Each game reports only its own player's enter, leave and level in a zone. A zone's level is the maximum over all players. | 0107 obs 2 | `awareness_event(zone, player, level)` from each game; the host keeps max over players. | pattern-only |
| P4 | **Guards are registered into detective areas on the director's owner** (`Request_RegisterNPC` / `DeRegisterNPC`). This is area membership, not target registration. | 0107 obs 3 | Host keeps "which guards search which area". | pattern-only |
| P5 | **Roles are arbitrated by a director's owner**: detective ownership, high-alert-zone leader, attack tickets. | 0107 obs 4–5, 0106 | Host-side arbiters, same shape as combat C4. | pattern-only |
| P6 | **Sight is most likely tested on the guard's owner** against bodies in its world (inference: no report route exists). | 0107 inferences | Plan A: make the puppet perceivable (needs hook). Plan B (implementation choice, not an ACU rule): the guard owner's game sends `detect(guardId, playerId)` and both games raise that guard's alert. | needs hook (plan A) / pattern-only (plan B) |
| P7 | Crowd ambiance mood is local to the master and fanned out to listeners. | handler table | Not needed for AC4. | ACU-only |

## Open (tracked in ACU-RE-0107)

- the guard sight test's target list and whether `HumanReplica` is in it;
- `CSLineOfSightNetData_UpdatePlayerLineOfSight` and `StealthAssassinationWasSeen_RFC` (the two candidate sight
  reports);
- the alarm-bell ringer protocol (AC4 forts have alarm bells), eagle-vision sharing, post-conflict search;
- live scenario S5 (host owns the guard, joiner approaches) with the hooks listed in the finding.
