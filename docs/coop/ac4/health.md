# AC4 spec sheet: health, knock-out, revive, death, respawn (from ACU)

For AC4Coop problem A4 (combat apply path; revived corpses and killing a dead body) and plan W5
(`docs/coop/AC4COOP_RE_PLAN.md`). **Pattern-only** means AC4 can copy the rule over its own event layer. **Needs
hook** means AC4 needs an engine call it does not have today. Evidence is static unless noted.

| # | ACU rule | Evidence | AC4 use | Kind |
|---|---|---|---|---|
| H1 | **The body's owner alone writes life, max life, invulnerability and last attacker.** A replica's setter returns without effect. | 0109 obs 4 | The puppet's and each enemy's health on the non-owner is a display of the owner's value. Never let local regeneration or local hits change it. | pattern-only |
| H2 | **Life travels as a value on change** from the owner, plus a stamped full-state snapshot for join (newest wins). | 0109 obs 1–5; live 0092 obs 11–16 | Send `LifeChanged(id, life)` only when it changes; include health in the join snapshot. | pattern-only |
| H3 | **"+1" is snapshot packing only.** The snapshot stores life+1 and max+1 (so −1 packs as 0); the read subtracts 1. Events carry the raw value. | 0109 obs 2 | Carry life raw and signed. No offset needed in events. | pattern-only |
| H4 | **−1 = dead.** The owner's damage handler ignores a body with life < 0. | 0109 obs 6 | A `DeathLatch`: once dead, refuse damage and revive. This removes AC4's "kill a dead body" crash and "revived corpse" causes. | pattern-only, plus AC4's `SetLife` site |
| H5 | **Corpse expiry is a request to the owner**, accepted only when life < 0. | 0109 obs 5 | `CorpseExpired(id)` from the host only, after death. | pattern-only |
| H6 | **Knock-out is its own flag** (`SetIsKO`), separate from life. Downed and revive are behaviour states driven by the downed player's game and mirrored elsewhere. | 0109 obs 5, 8 | `Downed(id)` / `Revived(id)` edges from the downed player's game; the partner plays the matching animation. | needs hook (AC4 has no downed state) |
| H7 | **Revive timer = one start stamp** written by the owner (default 15 s); every game counts down locally; the owner writes 0 on exit. | 0109 obs 7 | Send `revive_start_time` once; no per-tick traffic. | pattern-only |
| H8 | **Co-op heal is an edge with an amount**; each game heals only its own player, capped at max, with a cooldown; heal FX on all. | 0109 obs 9 | `Heal(players, amount)`; the receiver applies only to its own Edward. | pattern-only |
| H9 | **Last attacker and death witnesses are owner state** (`DamageDealer`, a faction bitmask). | 0109 obs 1, 5 | Kill credit and "body seen by" on the host. | pattern-only |
| H10 | **Kill credit only for a local, non-replica player attacker**, and never for a player victim. | 0109 obs 6 | Award kills on the killer's game only. | pattern-only |
| H11 | **Player respawn sends `RespawnReplica`** with the new entity; the partner re-applies (meaning open). | 0109 obs 10 | After a respawn, resend the puppet's loadout and pose. | pattern-only |
| H12 | **Escort death:** the escort's own life (−1) comes from its owner; the mission owner also sets a terminal per-NPC status (2) and a ready-to-fail state. | 0109 obs 11 | Host-owned `EscortStatus(npc, dead)` that never reverts, then `MissionFail`. | pattern-only |
| H13 | **God mode and 33 immunity flags replicate** from the owner. | 0109 obs 1, 12 | Optional: mirror scripted invulnerability. | pattern-only |

## Open (tracked in ACU-RE-0109)

- What sets the KO flag, and how KO, "agony" (life 0) and dead (−1) relate.
- Whether an RFC also runs on its sender.
- The respawn apply (`vtable +336`) and the immunity flag names.
- What sets the escort's status 2.
- Live checks S10 (knock-down and revive) and S11 (escort death), hooks listed in ACU-RE-0109.
