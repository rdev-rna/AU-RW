# ACU-RE-0117 — Which of the easy-to-miss systems does ACU co-op send over the network, and which stay local?

Date / investigator / related task: 2026-11-29 / Claude (Opus 5.5), static (corpus + IDA idalib, read-only) / #85,
AC4Coop plan W11 (`docs/coop/AC4COOP_RE_PLAN.md`), checklist in `docs/coop/verdicts.json`
State: partially established (static). Twelve checklist items. Each has a section.
- Established (static): which items have a networked class (`*_NetProtocol` memento or RFC message, or a
  `NetObject` descriptor) and, for the main ones, the handler, its role guard and its effect.
- Not established: anything live; the meaning of most memento fields; the senders' triggers for several messages.
- "Local" below means: **no networked class was found** in the census of 1508 net type records
  (`local/coop/net_protocol_atlas.json`, ACU-RE-0072) and 289 reflected net-adjacent classes
  (`local/coop/net_census.json`). It is an inference from absence, not proof that nothing is sent.

## Provenance

Binary path / SHA-256 / image base / VA / RVA: mapped main image, SHA-256
`9a1124f1c4c368939ad3d08315b3dc968e6e48cc22f7b096f34a94a5e7380520`, image base `0x140000000`.

Corpus path and lines / export identity status: `E:/ReverseEngineering/Projects/Unity/ACU - Decompiled/<VA>.c`,
Hex-Rays pseudocode of the mapped image (match checked by the lead at `0x140A8C710`, `0x140B22E40`).

Archive identity / byte range / range hash / file ID (hex string): not applicable.

Stored and decoded lengths / SHA-256: not applicable.

Tool/provider/version / evidence IDs or saved output:
- IDA Pro (idalib) on the mapped image, session `acu85`, read-only: `find_regex` on strings, `xrefs_to`,
  `decompile` of `0x1404D4840`.
- Inventories: `local/coop/message_handlers.json` (ACU-RE-0098, handler VA and role guard),
  `local/coop/message_payloads.json` (ACU-RE-0093, fields), `local/coop/memento_codecs.json` (ACU-RE-0095),
  `local/coop/net_protocol_atlas.json` (ACU-RE-0072), `local/coop/net_census.json`.
- Bounded `rg` on corpus string literals (class names are mostly hashed, so literal hits are rare).

Backend boundary: Storm routing is not decoded. Send options are quoted as seen at the call site only.

Role-guard helper: `sub_141C53E20(netobj + 56)` is the master test (ACU-RE-0106 obs 3). `(state +212 & 0xC0000)`
is `0x40000` on the master and `0x80000` on a replica (as read in the handlers below; ACU-RE-0098).

## Result

### Backbone table

| Checklist item | Networked class found | Handler / guard | Effect (static) | Verdict |
|---|---|---|---|---|
| saves_progression | `GameplayCoordinatorPersistenceManager` (memento + 5 RFCs); `LocalPlayerData_UpdateAvatarSkills` | `0x1404D7270`, `0x1404D74C0`, `0x1404D4CF0`, `0x1404D4EF0`, `0x1404D6CA0`: master only | Master keeps the lists of persistent and completed coordinators; the memento carries them to peers. No save-file message found. | port |
| loot_economy | `NetBehaviorAI_EnterLoot` / `EnterLootExit`; `PlayerInventoryData` memento | `0x140698400`: replica | Only the looting animation (body id + position) replicates. No money, currency or item-transfer message found. | port |
| notoriety | none | — | `NotorietyManager`, `WorldNotorietyValue(s)` exist; no net class. | port (local) |
| pause_menus | none for game pause (`SetOverridePaused` messages pause coordinators, not the game) | — | `PauseManager`, `PauseManagerClient`, world-paused update branches exist; no net class. | port (local) |
| cutscenes | none dedicated; cinematics are Domino operators (`SkipCinematicOperator`, `CinematicSyncPointOperator`) | Domino `SendOperatorDataNetwork` `0x141F26550`: master | Inference: a cinematic starts through mission flow (Domino) on each game; playback is local. | port |
| fast_travel_loading | none (`FastTravelManager`, `FastTravelDoneEvent` are local); join snapshot exists (`JoinInProgressSynchroMessageContainer`, Domino `SendJIPNetwork`) | — | No fast-travel message found. | port (local) |
| time_of_day_weather | none for time of day or weather; `GameAIWorldComponentNetData` (one u32) + `SetWorldNetTimeDelta` | `0x1404D4AF0`: no guard | Sets component `+0x20` (a "world net time delta"). Not time of day (inference). | port (local) |
| rng_seeds | none | — | No seed field or seed message found. `*EventSeed` strings are event types. Randomness is rolled by the arbiter and the result is sent (ACU-RE-0106). | port |
| partner_hud_markers | `PlayerCommTools` (memento + `OnLetsGo`, `OnThanks`, `OnTriggerCountdown`, `ResetTarget`); `UIPlayerInfo` memento (33 fields); `NetAIUIHelper` (14 icon RFCs) | `0x140592800`, `0x140592D90`, `0x140592E10`, `0x1405934D0`: no role guard | Pings and a replicated marked-target list; partner HUD state; guard detection icons. | port |
| audio_cues | `LocalPlayerData_PlaySFXBasedOnMetaStat`; `GcLLockPickingNetData_SetSoundRequest` / `ClearSoundRequest` | `0x1404EB790`: no guard; `0x1402F0DB0`: writes on all, applies on master | A few explicit sound RFCs. Most audio follows replicated actions (inference). | port |
| difficulty_scaling | none per player; `NetGamePlaySettings` NetObject (contents not decoded) | — | Data conditions `NumPlayersCondition`, `PlayerCountCondition`, `MissionPlayerCountCondition` exist (inference: scaling is data evaluated locally). | port |
| achievements | none for achievements; `VillaTrophyManager_NetProtocol` (9 fields) | memento only | Achievements and Uplay rewards have no net class (local per profile). The trophy room state is replicated. | acu-only (trophy room); local otherwise |

### Observations

1. **Saves and progression.**
   - `GameplayCoordinatorPersistenceManager` has a memento (read `0x1404D5DB0`, write `0x1404D6590`; four
     `vslot_u32` counts at `+0x1A`, `+0x7A`, `+0x86`, `+0x92`) and five RFCs.
   - `StartPersistence` (`0x1404D7270`) and `StopPersistence` (`0x1404D74C0`) both run only when
     `sub_141C53E20(+40 → +56)` is true (master). Start adds the coordinator to the list at `+16`
     (`sub_14029CA60` check, `sub_1402739D0` add); stop removes it (`sub_1403FA480`). Both take the lock at `+64`.
   - `AddTimePeriodCompletedCoordinator` (`0x1404D4CF0`) adds to the list at `+112`;
     `ClearTimePeriodCompletedCoordinators` (`0x1404D4EF0`) clears it (count `+122` = 0). Master only.
   - `ScheduleCoordinatorForReplay` (`0x1404D6CA0`, payload u64 + f32) is also master-gated.
   - `LocalPlayerData_UpdateAvatarSkills` (`0x1404EBFE0`): applies a skill reference (u64) to the avatar's
     component at entity `+1832 → +24` when the message stamp is not older than `+528`; otherwise it queues it
     (`sub_141F876C0`).
   - No message carries a save file, a checkpoint blob or the guest's profile. Save-data classes
     (`OnlineGameSaveData`, `OnlineProfileSaveData`, `SnapshotPlayerProgressionSaveDataDelta`,
     `PlayerProgressionOnlineEntity`) are online-service objects (Storm/backend side), not net mementos.
2. **Loot and economy.**
   - Sender `sub_1406986B0`: with the NBAI net object (`+2144`) it sends `EnterLoot` (u64 body, vec3 position;
     descriptor bytes `{1, 4}` at the call site); without one it calls the handler directly.
   - Handler `sub_140698400`: records the request (`sub_1406D4710`), then on a replica
     (`+1032 → +212 & 0xC0000 == 0x80000`) plays the loot entry (`sub_14069C510`).
   - `PlayerInventoryData` memento has one array (`+0x28`); `RespawnReplica` (`0x140506040`) calls a vfunc
     `+336` on a resolved object (respawn the replica's inventory view, inference). Gear sync is ACU-RE-0105.
   - `GcLCEResolutionManipulationNetData_SetGrabMoneyHackDangerSource` (`0x1402ABE30`, master only) is a mission
     danger source, not currency.
   - No `Money`, `Livre` or `Currency` net class in the atlas.
3. **Notoriety.** Strings `NotorietyManager`, `NotorietyLogic`, `WorldNotorietyValue`
   (serializer `sub_140D760D0`), `NotorietyMeterDecrease`, `MissionActionEnableNotorietySystem`. Corpus literals
   "Increase/Decrease Notoriety" in `140EA52A0.c` (a debug list, inference). No net class.
4. **Pause and menus.** Strings `PauseManager`, `PauseManagerClient`, `PauseCondition`,
   `Engine::EngineLoop::UpdateWhileEngineIsPaused` and the `*WorldIsPausedBranch` update branches. No net class.
   The `SetOverridePaused` RFCs (`GcLMTPatrol` `0x140325C60`, `GcLMTBlockingGuard` `0x1403083B0`,
   `GcLComplexCrowdLife` `0x140A9EAB0`) and `GcLGuardAmbush_SetPauseWaves` (`0x140AB2270`) are master-gated
   coordinator pauses, not a game pause.
5. **Cutscenes.** Strings `SkipCinematicOperator`, `CinematicSyncPointOperator(2)`, `MissionSkipCinematicEvent`,
   `HUDSkipCinematicModule`, `CinematicComponentListActivateProxy`. No cinematic net class. Domino mission flow has
   `SendOperatorDataNetwork` (`0x141F26550`, master), `ConsumeOperatorDataNetwork` (`0x141F24F30`, master),
   `SendJIPNetwork` (`0x141F26130`) and operator-list mementos (read `0x141F267C0`, `0x141F243C0`).
   `GcLEavesdropNetData` replicates eavesdrop scene start, stop, abort and completion (master-gated handlers
   `0x1402DE210`, `0x1402DE3C0`, `0x1402DCA60`, `0x1402DCEC0`).
6. **Fast travel and loading.** Strings `FastTravelManager`, `FastTravelEntry`, `FastTravelDoneEvent`,
   `FastTravelLockChangeEvent`, `MissionActionFastTravel`, "Fast Travel unavailable". No net class. The join path
   has `JoinInProgressSynchroMessageContainer` and the Domino JIP message.
7. **Time of day and weather.** Strings `TimeOfDayManager`, `WeatherManager`, `TimeOfDayChangedEvent`,
   `MissionActionTimeOfDay`, `ActionWeatherWindSelection`. No net class.
   - `GameAIWorldComponentNetData` memento: one u32. Read `sub_1404D4AB0` copies it to `+32` when the stamp is newer
     (`+36`); write `sub_1404D4AD0` marks dirty when `+32` changed.
   - `SetWorldNetTimeDelta` handler `sub_1404D4AF0` writes the u32 to `+32` after `sub_141F89950()`.
     Builder `sub_1404D4840`; registration `sub_140500A40`.
8. **RNG seeds.** Only one plain `randomSeed` string (`0x14370CA28`), unreferenced by the net code inspected. No
   seed field in any decoded payload or memento. ACU-RE-0106 obs 3: the ticket arbiter rolls and sends results.
9. **Partner HUD, markers, pings.**
   - Sender `sub_140592880` (`OnLetsGo`): with the net object (`+200`) it sends with descriptor bytes `{1, 4}`;
     otherwise it calls handler `sub_140592800` locally. `sub_140592EE0` (`OnTriggerCountdown`) and
     `sub_140593750` (`ResetTarget`) have the same shape.
   - Handlers: `OnLetsGo` `0x140592800` sets state 1 (`sub_1405938D0`), `OnThanks` `0x140592D90` state 2,
     `OnTriggerCountdown` `0x140592E10` state 3 (or plays a sound event at `sub_140C37880()+296`). Each stores the
     net time at `+92`. When `+56` equals the local player index (`qword_145212F48` vfunc `+216`) it raises UI
     event 31, 30 or 29 (`sub_140F545B0(qword_1451C5B00, id, 0)`).
   - `ResetTarget` `0x1405934D0`: when `+56` is the local player, finds the target in the list at `+184`
     (count `+194`) and resets it (`sub_14058FB30`). The memento's `vslot_u32 +0xC2` is that count: the marked
     target list is replicated.
   - `UIPlayerInfo` memento (read `0x1408A0EB0`, 33 fields incl. a vec3 at `+0x440`): partner HUD data.
   - `NetAIUIHelper` icon RFCs (detection, investigation, aware, scold; handlers `0x140586BD0`…`0x140589A60`; three
     are no-ops at `0x141E6D4E0`) carry entity pairs and a fill f32.
   - Classes `HUDRemotePlayerWidgetModule`, `ShowHideRemotePlayerWidgetOperator`, `OnlineMapMarkerEvent`,
     `HUDCoopBriefingModule` are UI, not net classes.
10. **Audio cues.**
    - `PlaySFXBasedOnMetaStat` `0x1404EB790` (u64 + five u32): drops stale stamps (`+528`), resolves the entity,
      switches on the stat kind and posts sound events from the table `sub_140C37880()` (`+3224`…`+3608`) with
      `sub_1401859B0`. A flag byte in the RFC context selects an extra event (inference: the local-player variant).
    - `GcLLockPickingNetData_SetSoundRequest` `0x1402F0DB0`: writes `+180` always and `+132` on the master.
    - `NetFightSoundTypeTag` is a fight action tag (lockstep, ACU-RE-0102).
11. **Difficulty scaling.** No per-player-count message. `NetGamePlaySettings` is a NetObject: registration
    `sub_140DA0810` registers dynamic RFC types (`NetObjectRemoteFunctionCallDynamic`); descriptor factory
    `sub_140D9AAF0`. Its contents are not decoded. Data conditions `NumPlayersCondition`, `PlayerCountCondition`,
    `MissionPlayerCountCondition`, `MissionPlayerCountConstraintCondition` and `FightManagerDifficultyData` exist.
    `LocalPlayerData_UpdatePlayerCoopHealing` (`0x1404EC280`) is a co-op-only player rule.
12. **Achievements.** Strings `aciofflineachievements`, `UplayRewardUnlockedCondition`, `LivingBreathingAchievement`,
    `VillaTrophyAchievementCondition`. No net class. `VillaTrophyManager_NetProtocol` (ACU-RE-0099 obs 3) replicates
    the trophy-room state (six counts, one u32, two bools).

### Inferences

- ACU replicates **world and mission state owned by the master** (coordinator persistence, Domino, coordinators)
  and **per-player presentation** (pings, HUD info, a few sounds, loot animation). It keeps **profile-level state
  local**: saves, money, notoriety, achievements, fast travel, time of day, weather, pause.
- Cinematics and time of day follow mission flow, which is replicated; playback itself is local.
- Pause is not a network event. Each game pauses only its own UI, or does not pause in a session (not checked).
- No seeds are shared. Deterministic agreement comes from one roller sending results.

### Implementation choice (`coop/core` and AC4Coop)

- `save_hook`: each game saves only its own profile. The host's mission completion reaches the guest as a mission
  event; the guest credits it locally. Never send a save file. Keep a host-owned "persistent coordinator" list as
  the model for world progress.
- Loot: send the loot action for the puppet; credit money and items only on the looter's game.
- Notoriety, time of day, weather, fast travel, pause: local per game. AC4 may optionally send time of day once at
  join and on change (a modern improvement; ACU does not).
- RNG: never share seeds; the owner rolls and sends results.
- HUD: a small comm-tools object per player (ping kind, net time, marked-target list); partner HUD as a memento.
- Audio: send only sounds no replicated action would trigger.
- Difficulty: evaluate player-count conditions locally from the session's player count.
- Achievements: local only.

### Unknowns and next checks (live hooks to run)

- `NetGamePlaySettings` contents and owner: decode its dynamic RFCs; hook its registration `sub_140DA0810` callers.
- Whether the game pauses in a session: live, open the menu on one game. Hook `PauseManager` entry (not found yet).
- Pings: hook `0x140592800` on both games; expect it on both when one player presses "Let's go"; read `[rcx+0x38]`
  (`+56`, player index) against the local index.
- Loot: hook `0x140698400` on the replica; expect `[r9]` = 0 on a remote message; check whether the body is marked
  looted on the other game, and whether money changes there.
- Persistence: hook `0x1404D7270` and `0x1404D4CF0` on the master during a crowd event; expect calls on the master
  only.
- `SetWorldNetTimeDelta`: hook `0x1404D4AF0`; log `edx` (the u32) and when it fires.
- `PlaySFXBasedOnMetaStat`: hook `0x1404EB790`; log `r8d` (stat kind).
- Senders of the persistence and sound RFCs were not traced.

## Reproduction status

Static. Each observation names its addresses. Nothing was observed live.
