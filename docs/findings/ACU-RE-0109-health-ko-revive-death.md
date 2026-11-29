# ACU-RE-0109 — Who owns health in ACU co-op, and how do damage, knock-out, revive, death and respawn travel?

Date / investigator / related task: 2026-11-29 / Claude (Opus 5.5), static (corpus, then IDA read-only) / #85, AC4Coop
plan W5 (`docs/coop/AC4COOP_RE_PLAN.md`)
State: partially established (static).
- Established:
  - the full `ZenHealthReplication` component layout, its memento and its ten RFCs (handler, guard, effect);
  - the owner-only write gate for life, max life, god mode and damage dealer;
  - the "+1" offset (ACU-RE-0092/0095): memento only, removed on read; RFC and getter use the raw value;
  - corpse expiry applies only on the master and only to a body with life < 0;
  - the damage handler ignores a body whose life is < 0;
  - the revive timer is one net-time stamp written by the owner; every game counts down locally (15 s default);
  - co-op healing: each game heals only its own player, with a cooldown and a cap.
- Not established: the exact meaning of KO versus "agony" versus dead; who sends `SetIsKO`; the respawn replica's
  apply (`vtable +336`); which event sets an escort's coordinator status; the meaning of the 33 immunity flags.
- Nothing here was observed live in this finding. The live route of `RFCSetMasterLife` is ACU-RE-0092 obs 11–16.

## Provenance

Binary path / SHA-256 / image base / VA / RVA: mapped main image, SHA-256
`9a1124f1c4c368939ad3d08315b3dc968e6e48cc22f7b096f34a94a5e7380520`, image base `0x140000000`.

Corpus path and lines / export identity status: `E:/ReverseEngineering/Projects/Unity/ACU - Decompiled/<VA>.c`,
Hex-Rays pseudocode of the mapped image (correspondence checked by the lead at two addresses). Corpus files are cited
as `<VA>.c`.

Archive identity / byte range / range hash / file ID (hex string): not applicable.

Stored and decoded lengths / SHA-256: not applicable.

Tool/provider/version / evidence IDs or saved output:
- corpus read with `grep`/`sed`;
- IDA (idalib) on the mapped image, session `acu85`, read-only: `xrefs_to`, `find` (strings), `disasm`;
- handler VAs and payload fields from `local/coop/message_handlers.json` (ACU-RE-0098) and
  `local/coop/message_payloads.json` (ACU-RE-0093); memento layout from `local/coop/memento_codecs.json`
  (ACU-RE-0095).

Backend boundary: RFC delivery inside Storm (`sub_14021D730` → `sub_141C66360`/`sub_141C66660`) is read from the game
side only. Whether an RFC also runs on its sender was not decoded.

## Result

### Observations

1. **Component layout** (`ZenHealthReplication`, called "component" below; memento read `0x140B24960`, write
   `0x140B24A70`). `+16` owner entity (role bits at entity `+212`: `& 0xC0000` = `0x40000` master, `0x80000`
   replica); `+72` the `CSrvHealth`; vtable `+112` marks dirty.

   | Field | Meaning (from the RFC name that writes it) | Memento slot |
   |---|---|---|
   | `+24` i16 | life | `0x60`, stored **+1** |
   | `+26` i16 | max life | `0x80`, stored **+1** |
   | `+28` u8 | god mode | `0xA0` |
   | `+32`/`+40` | damage dealer handle / id | `0xC0` (u64 `+40`) |
   | `+56` u8 | dead body expired | `0xE0` |
   | `+58` u16 | bitmask of factions that witnessed the death (bit = faction ≤ 15) | `0x100` |
   | `+60` u32 | revive timer start, net time (ms) | `0x120` |
   | `+64` u8 | not named (setter `0x140B1F920`, no guard) | `0x140` |
   | `+208` u32 | memento stamp; read applies only if newer (`cmp eax,[rcx+0D0h]` at `0x140B24973`) | — |

2. **The "+1" offset is a memento encoding only.**
   - Write `0x140B24A70`: slot = `+24` + 1 and `+26` + 1.
   - Read `0x140B24960`: `movzx eax, word ptr [rdx+70h]; dec ax; mov [rcx+18h], ax` at `0x140B24985`–`0x140B2498C`,
     the same for max life at `0x140B24990`–`0x140B2499A`.
   - The RFC carries the raw u16 (payload `0x78 u16 ← +0x28`, ACU-RE-0093), and the handler stores it raw at `+24`.
   - So both paths leave the same value in `+24`. Life −1 (dead) is carried as 0 in the memento.
3. **`CSrvHealth` reads life from the component when networked.**
   - Getter `sub_141206A80`: if health byte `+260` is set, returns component(`health+240`)`+24`; else local `+256`.
   - Health `+240` is a small storage object: `[+0]` component, `+16` local life, `+18` local max, `+20` networked
     flag (= health `+260`), `+21` local god mode.
   - `sub_141208620` (at net bind, entity flag `0x10000000`) sets `+20` = 1 and pushes the current life, max life and
     god mode into the component (`sub_140B1FB00`, `sub_140B1FB40`, `sub_140B1FAC0`).
4. **Only a non-replica can change life, max life, god mode or the damage dealer.**
   - Life setter `sub_14122E430` → `CSrvHealth` vtable `+0xC8` (life still in `edx`, `0x14122E43D`) →
     `sub_14122E6B0(health+240, life)`.
   - `sub_14122E6B0`: networked → `sub_140B1FB00`; else writes component `+24` and local `+16` directly.
   - `sub_140B1FB00`, `sub_140B1FB40` (max), `sub_140B1FAC0` (god mode), `sub_140B1FA60` (damage dealer): return
     without doing anything when the entity is a replica (`0x80000`) or the value is unchanged. Otherwise they call the
     RFC sender.
   - RFC senders (`0x140B255C0` life, `0x140B257C0` max, `0x140B253C0` god mode, `0x140B251F0` damage dealer) build
     `"<type>RFCSet…MSG_NetProtocol_ID"`, use **mode 4** and `sub_14021D730`. Mode 4 is the owner-relative route of
     ACU-RE-0081/0092: from a replica to the master, from the master to every peer. Without a net object (`+216` = 0)
     they call the handler directly.
5. **Ten RFC handlers** (component = `a1`):

   | Item | Handler | Guard (code) | Effect |
   |---|---|---|---|
   | `RFCSetMasterLife` | `0x140B25550` | replica for the health write | replica: life setter `sub_14122E430`; all: `+24` = value, dirty, per-field stamp `+112` |
   | `RFCSetMasterMaxLife` | `0x140B25740` | replica for the health write | replica: `sub_14122E730` (vtable `+208`); all: `+26`, stamp `+144` |
   | `RFCSetMasterGodMode` | `0x140B25350` | replica for the health write | replica: `sub_14122E0A0` (health `+238` bit 0); all: `+28`, stamp `+80` |
   | `RFCSetMasterDamageDealer` | `0x140B25100` | none | handle stored at `+32` when it differs; dirty |
   | `RFCSetReviveTimerStartNetTime` | `0x140B25940` | **not** replica (the json says replica; the code tests `!= 0x80000`) | `+60` = net time, dirty, stamp `+176` |
   | `RFCRequestSetDeadBodyExpiredState` | `0x140B24D80` | master **and** life `+24` < 0 | `+56` = value, dirty |
   | `RFCSetFactionWhoWitnessedMyDeath` | `0x140B24F50` | master | calls the `SetFactionWhoWitnessedMyDeath` sender `0x140B25B90` |
   | `SetFactionWhoWitnessedMyDeath` | `0x140B25B40` | none | `+58` \|= 1 << faction (faction ≤ 15), dirty |
   | `SetIsKO_RFC` | `0x140B25D00` | none | health `+238` bit 3 = value (not stored in the component, not in the memento) |
   | `PlayHealFX_RFC` | `0x140B24BB0` | none | posts an FX through entity `+96 → +264` (`sub_141E34040`) |

   - The `SetIsKO` path has **no** role check on the send side either: `sub_14122E2F0` (networked only) →
     `sub_140B1F860` → sender `0x140B25D20` (value in `r8b`, `0x14122E2FD`). Its callers are four event-listener thunks
     (`0x140EC7170`, `0x140EC7190`, `0x1411752F0`, `0x141276150`), data-referenced only.
   - `PlayHealFX` sender `0x140B24C40` ← `sub_141220F20` (networked only) ← `0x140E9F060`.
   - Corpse expiry: `sub_14122C080` sends the request when networked, else `sub_140B186C0` applies it locally with the
     same `life < 0` test. Callers are listener thunks `0x14124BDD0`, `0x14124C3B0`.
   - Witness: `sub_14122DD30` sends the `RFC…` request when networked (to the master), else sets the bit locally.
6. **A dead body takes no damage.** The health `DamageEvent` handler `0x140EBBFD0` (ACU-RE-0092 obs 13) reads life
   with `sub_141210860` and continues only when it is ≥ 0 (`140EBBFD0.c` lines 205–206).
   - After applying, a victim that is a local or master player (`&7 == 1`, not replica) gets `sub_140D031C0` and a
     damage statistic (lines 291–296).
   - Kill credit (lines 305–330): only when life < 1, the victim is **not** a player (`&7 != 1`) and the attacker is a
     player that is not a replica here.
   - `sub_140ED50A0` (a `CSrvHealth` vtable entry) sets health byte `+239` = 1 after a set that leaves life < 0.
7. **Revive timer** (`sub_140ED6630`, a health-state entry reached from `0x140EC9540` and `0x140ED00C0`):
   - duration = 15.0 s, or float `+196` of the object `sub_1411C6150` returns;
   - on the master (`0x40000`): start = net time `sub_141F89950()`, written through `sub_14122EDA0` (RFC when
     networked), and the HUD call `sub_140902710(start, duration, 1)`;
   - on others: start = component `+60` (`sub_141207100`); if 0, nothing; else remaining = duration − (now − start) ×
     0.001;
   - arms a local deadline `+512` = clock + 30000 × remaining.
   - The exit routine `sub_140ECD030` (master only) writes start = 0 and calls the HUD with 0.
8. **Downed and revive behaviour states are mirrored, not decided, on replicas** (behaviour system; reference only).
   - `NetBehaviorAI_EnterRevive` `0x140699300`, `EnterGetRevivedNet` `0x140696D90`, `DeadFromAgonizing`
     `0x140693A50`: each first records the event (`sub_1406D4710`), then acts only when the entity is a **player**
     (`&7 == 1`) and a **replica** (`0x80000`).
   - `ReplicaReviveSuccessful` `0x1406D2B10` acts (`sub_141992FA0`) only when the entity is not a replica.
9. **Co-op healing** (`LocalPlayerData_UpdatePlayerCoopHealing`, player_data system; reference only). Handler
   `0x1404EC280`:
   - The message holds a list of player handles (24-byte records, count u16 `+10`) and an amount (u32 `+12`).
   - Each game acts only on records whose peer index (`(record+8 >> 2) & 0x1F`) equals the local peer index (Storm
     vtable `+216`). **So each game heals only its own player.**
   - A cooldown: message time (`ctx+24 → +20`) minus the player's last-heal time (`+272` of a component) must reach
     `setting(+5416) × setting(+5384) × 1000` ms (`qword_1451B4C58`).
   - Only below max life (`sub_1409E77B0` < `sub_140CF4700`); amount capped to max − current; applied by
     `sub_140F93740`, or `sub_141211BA0` on the other branch.
   - Then a heal FX for every listed player (`sub_1404EB6E0`, the same FX path as `PlayHealFX`).
   - Sender `0x1404EC650` ← `sub_1404EA1F0` (vtable `0x1452D1C50`); its trigger was not traced.
10. **Respawn** (`PlayerInventoryData_RespawnReplica`, player_data; reference only).
    - Sender `0x1405060E0` ← `sub_140505C50` on an event of type 1 with a valid entity handle at `+24`. Type 0 with a
      matching peer and id applies locally (`sub_140505960`).
    - Handler `0x140506040`: unless context byte 0 is set, resolves the entity in the message (u64 `+0x30`) and calls
      vtable `+336` on an object found from the inventory owner (`+32`) through `sub_141D50F30(…, sub_140F8E030())`.
      Meaning not decoded.
11. **Escort coordinator** (`GcLFollowNetData`, mission system; reference only). Per-NPC entries (40 bytes at `+160`,
    count u16 `+170`): handle `+0`, status u32 `+24`, health ratio f32 `+28`.
    - `SetNpcHealthRatio` `0x140AAC7F0` and `SetNpcStatus` `0x140AACA70` apply only on the coordinator's master (or
      with no net object).
    - Status 2 is **terminal**: once an entry holds 2 it is never changed. Status 1 also sets `+176`.
    - `SetReadyToFail` `0x140AACCC0`: sets `+144` = 3 when its flag is set; on the master, sets state `+32` = 3 for the
      entry it names.
    - Status sender `0x140AACB30` ← `0x1409F6460` (sets every status-0 entry to 1) and a vtable thunk `0x140B1FBB0`.
      Ready-to-fail sender `0x140AACD20` ← thunk `0x140B1FC60`.
12. **`ImmunityDataItem_NetProtocol`**: 33 bools (`+0x18`…`+0x38`), stamp `+0x3C`, read `0x1409E49A0`. Names not
    recovered.

### Inferences

- **Health has one owner: the entity's master.** A replica's setter (regeneration, local hits) cannot change the
  replicated life (obs 4). The replica's life changes only through the RFC handler or a newer memento (obs 1, 5).
- **Damage, death and revive edges:**
  - damage travels as a request to the owner (ACU-RE-0092/0106);
  - the result travels as a life value (RFC on change, mode 4 from the owner);
  - death is the value −1 (0 is seen briefly before −1 in ACU-RE-0092 obs 16, probably a dying/agony stage);
  - knock-out is a separate flag (`SetIsKO`), and downed/revive are behaviour states driven by the downed player's
    own game.
- **What prevents double death or a revived corpse:**
  1. only the owner writes life;
  2. its damage handler ignores a body with life < 0;
  3. corpse expiry is accepted only for life < 0, and only by the master;
  4. replicas never decide revive; they mirror it;
  5. stamps make mementos newest-wins, so an old snapshot cannot undo a death.
- **The revive countdown needs no traffic**: one start stamp, and each game computes the remaining time.
- **Healing is an edge with an amount**, applied by each player's own game, so it cannot double-apply on the partner.
- **An escort's death reaches the other game twice**: as its own life (−1) from its owner, and as the escort
  coordinator's terminal status 2 / ready-to-fail state from the coordinator's master. Which event sets status 2 was
  not traced.

### Implementation choice (`coop/core` and AC4Coop)

- `HealthAuthority`: `set_life`, `set_max`, `set_invulnerable`, `set_last_attacker` are accepted only on the owner and
  only on change. They emit a `LifeChanged(id, life)` edge. A replica keeps the last received value and never computes
  its own.
- Life is a signed 16-bit value; −1 = dead. Carry it raw in events. If AC4 packs a snapshot, the +1 trick is optional.
- A `DeathLatch` per body: once dead (life < 0), refuse damage, refuse a revive and accept corpse expiry.
- Knock-out: a separate `ko` flag. A `revive_start_time` written by the downed player's owner; each game counts down
  from it; the owner clears it on revive or death.
- Co-op heal: `Heal(list of player ids, amount)` broadcast. Each game applies it only to its own player, capped at
  max, with a cooldown.
- Escort: the mission owner holds a terminal per-NPC status and a ready-to-fail state; the escort's own death still
  comes from the escort's owner.

### Unknowns and next checks

- KO semantics: what sets health `+238` bit 3, and whether "downed" = life 0, KO, or a behaviour state only.
- Whether an RFC runs on its sender too (the master's own `+24` update; obs 4 shows only the send).
- `RespawnReplica` apply (`vtable +336`); the meaning of component `+64`; the 33 immunity flags.
- The escort status trigger (status 2), and the `GcLFollowNetData` memento fields that replicate it.
- **Live hooks to run** (both games, plan S10/S11):

  | VA | Read | Expect |
  |---|---|---|
  | `0x140B25550` (life RFC handler) | `rcx` = component, `dx` = life, `[[rcx+10h]+0D4h]` role | runs on replicas (`0x80000`); check whether it also runs on the owner |
  | `0x140B2498C` (memento read, after `dec ax`) | `ax`, `[rdx+70h]` | `ax` = `[rdx+70h]` − 1 and equal to the last RFC value (closes the "+1" question live) |
  | `0x140B1FB00` (life send gate) | `rcx`, `dx` | fires on the owner only |
  | `0x140ED6630` / `0x140ECD030` | `rcx` = `CSrvHealth`; then `[[rcx+0F0h]]+3Ch` | start stamp on knock-down, 0 on revive/death; same value on both games |
  | `0x140B25D20` (KO sender) | `r8b` | 1 at knock-down, 0 at revive; note which game sends |
  | `0x140699300`, `0x140696D90`, `0x1406D2B10` | `rcx` entity component | revive states on the partner's game |
  | `0x1404EC280` (co-op heal) | `rdx`: `[rdx+0Ah]` count, `[rdx+0Ch]` amount | each game heals only its own player |
  | `0x140506040` (respawn replica) | `rdx` handle, `r8` context | runs on the partner after a player respawns |
  | `0x140AACA70`, `0x140AACCC0` (escort) | `r8d` status | status 2 when the escort dies, then ready-to-fail, on the coordinator's master |

## Reproduction status

Static. Each observation names its addresses; corpus line numbers are given for `140EBBFD0.c`.
