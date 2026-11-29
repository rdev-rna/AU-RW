# ACU-RE-0111 — How does ACU sync player data (skills, healing, morphing, booster, comms) and the avatar state?

Date / investigator / related task: 2026-11-29 / Claude (Opus 5.5), static (corpus plus IDA idalib, read only) / #85,
AC4Coop plan W10 (`docs/coop/AC4COOP_RE_PLAN.md`), systems `intention`, `avatar`, `player_data`
State: partially established (static only; nothing here was observed live).
- Established:
  - `HumanAvatar_NetProtocol` source `+0x18` (u64) is the **avatar skills** value: the `UpdateAvatarSkills` handler
    writes it;
  - the owner object of the `HumanAvatar` memento (96 bytes, constructor `sub_140158130`) hangs at `+1832` of the
    human component built by `sub_140C20960`;
  - every `LocalPlayerData`, `PlayerCharacterData` and `PlayerInventoryData` RFC uses one sender shape: mode 4
    through the intention-start family when a net object exists, otherwise a direct local call of the handler;
  - `LocalPlayerData` subscribes its send listeners only on the game that owns that player (peer index match);
  - morphing and co-op healing are **addressed to one player**: the handler acts only when the entity handle's
    5-bit peer field equals the local peer index;
  - player-data handlers gate on the message start time against a per-component time (`+528`);
  - timestamps on intentions, mementos, proxies and these RFCs all use the session network clock. This closes
    `time.timestamps` statically; live confirmation is pending.
- Not established:
  - the `PlayerInventoryData` blob consumer on the replica (left open by 0105). It was not found in this pass;
  - `SetSelected*` values for weapon classes other than heavy (= 3, 0105);
  - the other `HumanAvatar` fields (u8 `+0x10`, u64 `+0x20`, u32 `+0x28`, u8 `+0x2C`, eight floats);
  - the comms (`OnLetsGo`, `OnThanks`, countdown, `ResetTarget`), refill-station, trophy and gameplay-settings
    handlers. Their VAs are known; their bodies were not read;
  - emotes and pings: no dedicated message was found in these three systems.

## Provenance

Binary path / SHA-256 / image base / VA / RVA: captured mapped main image, SHA-256
`9a1124f1c4c368939ad3d08315b3dc968e6e48cc22f7b096f34a94a5e7380520`, image base `0x140000000`.

Corpus path and lines / export identity status: corpus `E:/ReverseEngineering/Projects/Unity/ACU - Decompiled/<VA>.c`,
Hex-Rays pseudocode of the mapped image. The files are named per VA below, and whole functions were read.

Archive identity / byte range / range hash / file ID (hex string): not applicable.

Stored and decoded lengths / SHA-256: not applicable.

Tool/provider/version / evidence IDs or saved output:
- IDA Pro (idalib) on the mapped image, session `acu85`, read only: `xrefs_to`, `disasm` (`0x1404EBE80`), and
  `find` (strings `HumanAvatar_NetProtocol`).
- Inventory: `local/coop/coverage_systems.json`, `message_handlers.json` (ACU-RE-0098), `message_payloads.json`
  (ACU-RE-0093) and `memento_codecs.json` (ACU-RE-0095).

Exact commands and search boundary: the VAs listed. Intention handlers come from `message_handlers.json` and
earlier findings (0079–0083, 0098, 0101). Their bodies were not re-read.

Backend boundary: Storm routing of mode-4 sends is recorded from the game side only (ACU-RE-0081, 0092 obs 15).

## Result

### Observations

1. **The `HumanAvatar` owner.** `sub_140C20960` (a human component init) allocates three objects:
   - `+1824`: a 2160-byte object (`sub_14060C9F0`). It calls `sub_140738D20` on it when the entity kind
     `(+212 & 7)` is 1;
   - `+1840`: a 24-byte object (`sub_140156830`);
   - `+1832`: a 96-byte object built by `sub_140158130` (vtable `off_142E840F8`, interface at `+8`).
     `sub_140C20960` is the only caller of that constructor. For a player entity (kind 1) it calls
     `sub_140ADDEF0` (interface virtual `+0x30`).
   - The `HumanAvatar` codec's descriptor `0x1439E5B80` is referenced only from `sub_140158130`. The codec's source
     offsets `+0x10`…`+0x4C` and its registry at `+0x58` fit this 96-byte object: corpus `140158130.c` zeroes
     `+16`…`+88`.
2. **`HumanAvatar` source `+0x18` holds the avatar skills.** The `UpdateAvatarSkills` handler `sub_1404EBFE0`:
   - returns unless the start-context byte `+0` is 0;
   - keeps the instance handle in slot `+128` (`sub_141F876C0`) and returns when either:
     - the message start time (`ctx+0x18 → +0x14`, the instance time of ACU-RE-0083 obs 7) is older than the
       component's `+528`;
     - or the entity is not resolved;
   - otherwise gets the human component with `sub_140CF3C00(entity)` and works on its `+1832` object:
     - if `+24` differs from the received u64, it calls interface virtual `+0x70` (`sub_1404ED8E0`);
     - it then stores the u64 at `+24`;
   - also stores the u64 at component `+40` when the component's peer `+32` equals the message's u32;
   - then releases the held instance (`sub_141C75130` → `sub_141C458D0`).
   - Payload (0093): u64 entity `+0x30`, u64 skills `+0x40`, u32 `+0x48`.
3. **One sender shape for every player-data RFC.** Examples: `sub_1404EC0C0` (skills), `sub_1404EC650` (co-op
   healing), `sub_1404EC8E0` (morphing), `sub_1404EBE80` (stop booster), `sub_1405057E0` (character params) and
   `sub_1405060E0` (respawn replica).
   - **With a net object:**
     - The net object sits at `+536`, or at `+184` and `+120` for the character and inventory data.
     - The sender builds the message ID from `"<prefix><Name>MSG_NetProtocol_ID"`.
     - It starts the message with this start context (disassembly `0x1404EBF91`…`0x1404EBFA4`): byte `+0` = 1,
       dword `+4` = 4, `+0xC`/`+0x10` = −1 (`dword_14300E064`), byte `+0x20` = 1.
     - The start call is one of `sub_1402178D0`, `sub_140444600`, `sub_1404483B0`, `sub_141C44920` or
       `sub_14044B4C0`.
   - **Without a net object (solo):** it calls its own handler directly, with `+4` = 4 and `+8` = 1.
   - Mode 4 is the mode `SendFightDamageEventToMaster` uses: the master broadcasts it, and a replica forwards it to
     the master (ACU-RE-0081 obs 4, 0092 obs 15).
4. **Sends come from local events, and only on the owning game.**
   - **`LocalPlayerData`** (constructor `sub_1404E9540`):
     - It stores the player's peer index at `+32` and zeroes `+528` and `+536`.
     - It creates an event listener (`sub_1420EDE40`, hash `0x7E3C2BF3` at `+88`) only when `+32` equals the local
       peer index (`qword_145212F48+0x20`, virtual `+0xD8`).
     - The listener's callbacks: `sub_1404EA160` sends skills, `sub_1404EA1F0` sends healing and `sub_1404EA2D0`
       sends morphing.
     - `sub_140A3BF40` (booster logic) calls the stop-booster sender.
   - **`PlayerCharacterData`** (`sub_1405051B0`): event kind 2 for the matching peer and id sends
     `UpdateCharacterParams`; event kind 3 clears `+72`.
   - **`PlayerInventoryData`** (`sub_140505C50`): event kind 1 sends `RespawnReplica`; event kind 0 for the matching
     peer calls `sub_140505960`.
5. **Morphing is addressed to one player.** Handler `sub_1404EC7D0`:
   - returns unless context byte `+0` is 0 and the entity handle's peer field `(handle+8 >> 2) & 0x1F` equals the
     local peer index;
   - then gets an object with `sub_140C17990`;
   - calls `sub_141AC73D0` when the bool argument is set, then `sub_141AC2480`.
6. **Co-op healing is addressed per entry and rate-limited** (reference only; the health agent owns this).
   Handler `sub_1404EC280` walks 24-byte entries (count u16 `+10`). For an entry whose handle peer field equals the
   local index:
   - it requires `now_msg − last ≥ (setting +5416 × setting +5384) × 1000` ms. The settings are at
     `qword_1451B4C58`, and the last time is at a component's `+272`;
   - it then heals by `min(missing, amount +12)` (`sub_140F93740`, or `sub_141211BA0`).

   It calls `sub_1404EB6E0` for every resolved entry.
7. **Two smaller RFCs.**
   - **`PlaySFXBasedOnMetaStat`** (`sub_1404EB790`): the same time and entity gate as obs 2. A switch on the stat
     (0–4) adds the entity to lists at `sub_140C37880() + 3224…3608`.
   - **`StopBoosterRFC`** (`sub_1404EBE40`): on the local player it stops the booster whose id is at `+32`
     (`sub_140AD1440` → `sub_140A3BD70`). It then resets `+64` = −1 and `+68` = 0.
8. **States in scope** (codecs from `memento_codecs.json`):

   | State | Fields (source) | Note |
   |---|---|---|
   | `HumanAvatar` | u8 `+0x10`, **u64 skills `+0x18`**, u64 `+0x20`, u32 `+0x28`, u8 `+0x2C`, f32 [−2,2], 7 × f32 [−1,1] | NetPlayer memento (0084) |
   | `AnimComponentNetData` | f32, u32, u32, f32, f32 | NetGclEntity / NetStaticEntity only (0084), not players |
   | `FollowTrajectoryComponent` | 2 × f32 | |
   | `NetAnimalIntention` | bool | |
   | `CSrvBlendingNetData` | bool | NetPlayer memento (crowd blending) |
   | `LocalPlayerData` | bool, bool, u32, u32, bool, bool, u32 | stamp `+0x210` |
   | `PlayerCharacterData` | one u32 vslot | |
   | `PlayerOnlineData` | 2 arrays, u8, bool | |
   | `PlayerCommTools` | u64, u32 vslot | |
   | `UIPlayerInfo` | u32, u32, array, u32, bool, vec3, … | partner HUD candidate |
   | `VillaTrophyManager` | u32 vslots and flags | |
   | `PlayerInfo` | u64 | |
   | `PlayersNetData` | 2 u32 vslots | |
   | `NetHumanIntention` / `_Activated_Navigation` | see 0095 | |

9. **Timestamps (answers `time.timestamps`, static).** All of them use the session clock `sub_141F89950`
   (ACU-RE-0078):
   - an intention instance holds its start time at `+0x14` and its origin peer at `+0x18`. Both are copied on a
     re-send (0083 obs 7);
   - re-broadcast messages stamp their first slot with the network time (0083 obs 5);
   - mementos stamp `+0x50` on every write, and the read applies the newest (0084 obs 5);
   - proxies carry a u32 timestamp; the newest wins, with a wrap-around comparison (0076, 0077);
   - player-data handlers compare the message start time with a per-component time at `+528` (obs 2, 7).

### Per-class table (backbone)

| Item | Handler | Guard | Effect |
|---|---|---|---|
| `UpdateAvatarSkills` | `0x1404EBFE0` | ctx byte 0 = 0; time ≥ `+528` | writes `HumanAvatar +0x18` skills |
| `UpdatePlayerMorphingState` | `0x1404EC7D0` | handle peer = local peer | applies the morph on the addressed player |
| `UpdatePlayerCoopHealing` | `0x1404EC280` | per entry, peer = local; rate gate | heals the addressed player |
| `PlaySFXBasedOnMetaStat` | `0x1404EB790` | time ≥ `+528` | audio or HUD lists per stat 0–4 |
| `StopBoosterRFC` | `0x1404EBE40` | none | stops booster id `+32` |
| `UpdateCharacterParams` | `0x140505710` | not read | sent on character event kind 2 |
| `RespawnReplica` | `0x140506040` | not read | sent on inventory event kind 1 |
| Comms ×4 | `0x140592800`, `0x140592D90`, `0x140592E10`, `0x1405934D0` | none at depth 1 (0098) | not read; header-only, except `ResetTarget` (u64) |
| `CreateRefillPointStation` | `0x140B01760` | queued | not read; u32 + u64 |
| 94 intentions | `0x140718280`…`0x1407388B0` | 9 master, 16 replica, 2 both (0098) | start the same intention locally (0080), which is offered to the AI state (0101) |

### Inferences

- **Skills ride the avatar memento.** The owner's skills value is copied into the `HumanAvatar` object and pushed
  with the memento. The RFC also delivers it directly. The two u64 values seen live (0105 obs 7) are probably
  skill sets, not appearance. Which value belongs to which player is not established.
- **Player data is owner-authored and sent with mode 4.** Only the owning game listens for the local events. The
  message goes out as an owner broadcast, or through the master when sent from a replica.
- **Some RFCs are addressed to one player.** Morphing and healing name a target player in the entity handle.
  Every game receives them, and only the addressed player's game applies them. This delivers to one player without
  unicast.
- **Context byte `+0` = 1 probably marks a locally originated call.** The skills and morphing handlers ignore such
  calls, so the solo local call does nothing for them. This is not verified.

### Implementation choice (`coop/core` and AC4)

- Owner-authored player state travels as small versioned records: the skills bitmask, and the loadout per 0105.
  Each record is stamped with the session clock and applied newest-wins.
- Player-addressed events (`heal(target, amount)`, `morph(target, …)`) carry the target player id. Only that
  player's game applies them, and the healer's game rate-limits them.
- Comms (let's go, thanks, countdown) are fire-and-forget broadcast events whose only payload is the sender.
- Modern improvement over ACU: an explicit target field instead of peer bits packed into the entity handle.

### Unknowns and next checks

- **The blob consumer (0105).** Not found. Live: set a hardware read watch on the replica's `PlayerInventoryData`
  object `+0x28` buffer after `sub_140505FF0` returns, and log the reader's RIP.
- **Skills, live.** Hook `0x1404EBFE0` on both games and read `r8` (the skills u64) and `[rcx+0x20]` (the peer).
  Expected:
  - a call on the replica when the owner unlocks a skill;
  - `HumanAvatar +0x18` (owner `+1832 → +0x18`) matching the received value.
- **Morphing and healing addressing.** Hook `0x1404EC7D0` and `0x1404EC280` on both games. Expect action only on
  the addressed player's game.
- **`SetSelected*` values.** Hook `0x1406D4E10` (edx = value) while switching to one-handed, long, pistol and rifle.
- **Comms, refill points, trophies and gameplay settings.** Read handlers `0x140592800`, `0x140592D90`,
  `0x140592E10`, `0x1405934D0` and `0x140B01760`. Find the `NetGamePlaySettings` descriptor fields.
- **Still open:**
  - the other `HumanAvatar` fields;
  - the writer of `+528`;
  - the source of event hash `0x7E3C2BF3`;
  - emotes and pings;
  - `remove_proxy`, which was not traced here.

## Reproduction status

Static.
- Corpus files read: `1404EBFE0`, `1404EC7D0`, `1404EC280`, `1404EB790`, `1404EBE40`, `1404EC0C0`, `1404EC650`,
  `1404EC8E0`, `1404EBE80`, `1405057E0`, `1405060E0`, `1404EA160`, `1404EA1F0`, `1404EA2D0`, `1405051B0`,
  `140505C50`, `1404E9540`, `140C20960`, `140158130`, `141F876C0`, `141C75130`, `1404ED8E0` and `140ADDEF0`.
- IDA xrefs to `0x140158130`, `0x1439E5B80`, `0x1404EC0C0`…`0x1405060E0` and `0x140CF3C00`.
