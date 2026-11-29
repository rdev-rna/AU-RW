# AC4 spec sheet: the easy-to-miss checklist (from ACU)

For `docs/coop/AC4COOP_RE_PLAN.md` W11. One line per item: ACU behaviour, then the AC4 choice. Evidence is
ACU-RE-0117 (static). **Pattern-only** means AC4 can copy the rule over its own event layer. **Needs hook** means AC4
needs an engine call it does not have today. "Local" means no ACU net class was found (inference from absence).

| # | Item | ACU rule | Evidence | AC4 use | Kind |
|---|---|---|---|---|---|
| K1 | Saves and progression | No save data is sent. The master keeps the persistent and completed coordinator lists and replicates them. Skills replicate by reference. | 0117 obs 1 | Each game saves its own profile. Host mission completion reaches the guest as an event; the guest credits locally. | needs hook (AC4 save/credit site) |
| K2 | Loot and economy | Only the loot animation replicates (body, position). No money or item-transfer message. | 0117 obs 2 | Send the loot action for the puppet; credit money and items on the looter's game only. | pattern-only |
| K3 | Notoriety | Local. | 0117 obs 3 | Local per game. | pattern-only |
| K4 | Pause and menus | No game-pause message. Coordinator "override paused" flags are master-owned mission state. | 0117 obs 4 | Never pause the shared world; menus are local. | pattern-only |
| K5 | Cutscenes | No cinematic net class. Cinematics start from mission flow (Domino operators), which the master replicates. | 0117 obs 5 | Host sends "scene start/skip" as a mission event; each game plays it locally. | needs hook (AC4 cinematic start) |
| K6 | Fast travel and loading | Local. Join uses a snapshot (Domino JIP). | 0117 obs 6 | Local travel; resend state after a load as a join snapshot. | pattern-only |
| K7 | Time of day and weather | Local. One AI world time delta (u32) replicates; it is not time of day. | 0117 obs 7 | Local; optionally send time of day at join and on change (improvement). | pattern-only |
| K8 | RNG seeds | No seeds sent. The owner rolls and sends results. | 0117 obs 8, 0106 | Never share seeds; send outcomes. | pattern-only |
| K9 | Partner HUD, markers, pings | Per-player comm tools: "Let's go", "Thanks", countdown, a replicated marked-target list; partner HUD state memento; guard detection icons. | 0117 obs 9 | A per-player ping object plus a partner HUD state. | pattern-only |
| K10 | Audio cues | A few explicit sound RFCs (meta-stat SFX, lock-picking sound). | 0117 obs 10 | Send only sounds no replicated action triggers. | pattern-only |
| K11 | Difficulty scaling | No per-count message; player-count conditions in data (inference: evaluated locally). `NetGamePlaySettings` not decoded. | 0117 obs 11 | Scale locally from the session's player count. | pattern-only |
| K12 | Achievements | Local per profile. The trophy room state is replicated (ACU-only). | 0117 obs 12 | Local only. | pattern-only (trophy room ACU-only) |

## Open (tracked in ACU-RE-0117)

- `NetGamePlaySettings` contents;
- whether a game pauses during a session;
- whether a looted body shows as looted on the other game;
- senders of the persistence and sound RFCs;
- all of it live.
