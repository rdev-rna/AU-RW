# HAND-OFF — Complete reverse engineering of Assassin's Creed Unity

For a new agent starting an **exhaustive, whole-binary** RE of ACU with the goal of a 1:1 Bevy
rewrite ("Paris, walkable, as the game is").

This document is the complete state: what exists, what is proven, what is disproven (do not repeat
those), the tooling, and the programme. It is not a map of the parts we happen to need — it is a
plan that terminates only when **every function, every string, every global and every type in the
executable is accounted for by name, bucket or explicit disposition.**

Read §0–§4 before touching anything. §6 is the work programme. §7 is the symbol programme (the
part that makes this "full RE" rather than "the systems I needed"). §10 is the list of traps that
have already cost this project days.

---

## 0. Scope: what "complete" means here

The previous phase of this project reverse-engineered what the Paris map needed: forges, meshes,
textures, streaming, LOD, placement, collision, ground, animation. That produced a working
renderer and a lot of engine facts. It is **not** a reverse engineering of the game.

The target of this programme is the program:

1. **Every function in `ACU.exe`** — classified, and either named or explicitly disposed of.
2. **Every symbol** — functions, globals, vtables, strings, type descriptors, class ids, structs,
   enums, imports, exports — recovered, named, and registered.
3. **Every subsystem** — entry points known, state machine described, data formats decoded, and a
   behavioural oracle that the rewrite can be tested against.

Completeness here is a **counting claim, not a feeling**. These equations must hold, and the last
one is the only one that matters:

```
functions(total=215,244) = named + anonymous_with_reason + not_a_function(reclassified)
strings(total=90,641)    = xref'd + declared_unreferenced
type_ids                 = descriptor_table_entries = index_labels = registry_rows
unknown_bucket           = 0
```

Until `unknown_bucket = 0` and every row in the registry has an admissible evidence reference
(§8.4), the job is not done. Do not report a subsystem "done" on the basis of a screenshot.

**Explicit non-goals.** No DRM circumvention, no Ubisoft account bypass, no online-service
impersonation. The online/DRM surface (W14) is *described*, not defeated — the same rule the
project already applies in §3.4.

**Scale, honestly.** 215,244 functions, 90,641 strings, 1.0 GB IDB, 3.29 M resources. A full
decompile of everything is machine-cheap (roughly 6–12 machine-hours at ~50–200 ms per function)
and human-expensive. The programme is therefore built to make the *machine* pass exhaustive and the
*judgement* pass targeted: bucket everything first, then spend agent time only where a bucket
demands it. Budget realistically: **~300–500 agent-hours** for the function/symbol pass at
150–250 judged functions per hour, plus the subsystem work in §6.

---

## 1. Where everything is

| Thing | Path / value |
|---|---|
| Rewrite repo | `C:\Users\Administrator\AU-RW`, branch `acu-137-whole-map`, PR **#138** |
| Rust workspace | `<repo>\acu-rs` (crates: `acu_bevy` = app, `acu_assets` = forge/mesh/texture, `acu_motion`, `acu_sim`, `acu_tap_bridge`) |
| Release binary | `<repo>\acu-rs\target\release\acu_bevy.exe` |
| Game install | `C:\Program Files (x86)\Ubisoft\Ubisoft Game Launcher\games\Assassin's Creed Unity` |
| `ACU.exe` | 30,907,608 B, SHA-256 `748ABDC6456397FE7D8080F975F2A5ED3123BCE548E7BF1C68B23F47E8B27E40`, **no version resource**; patch forges `_patch_01..03` suggest 1.5.0 |
| Runtime dump / IDB | `<repo>\local\dump\ACU_dump_raw.i64` — md5 `d333718cc428c8dbf10c3fddf90c1947`, sha256 `4a6f7026a903368be405770be36470747254b3fd8aaba223f023ea80774e5c0d`, imagebase `0x0`, image size `0x7825000`, **215,244 functions**, 90,641 strings, single segment |
| Asset index (SQLite) | `<repo>\local\asset_index.sqlite` — 1.9 GB; tables `meta, archive, entry, resource(3,289,299), texture(65,479), link(12,575,691), type_label(484), loose_file` |
| Cell list | `<repo>\local\paris-world-cells.json` — 8,330 `{entry_index}` rows |
| Cell centroids | `<repo>\local\paris-cell-centres.json` — 6,537 `{entry,x,y,placements}` |
| Cell extents | `<repo>\local\cell-bounds.txt` — 6,537 `entry min_x min_y max_x max_y` (native axes) |
| Whole-map cache | `<repo>\local\paris-full.cache` — 4,373,294,576 B, `ACUCACH1` v4 |
| Paris forge scan | `<repo>\local\scan-paris\summary.json` — 24,675 packages, 2,199,415 resource envelopes, 122 hash-keyed types |
| Decompile corpus | `<repo>\local\...\ACU - Decompiled\` — address-named `.c` files, header `// 0xVA name size=N`. **Provenance unverified** (ACU-003); VAs are *export* addresses and correspondence to the installed exe is not proven. A name corpus, never evidence on its own. |
| AC1 reference implementation | `C:\Users\Administrator\Documents\Default Project\projects\assassins-creed\AC1-Movement-Rewritten` (remote `Banned445/AC1-Movement-Rewritten`); see §4 |
| Plan of record (map) | `<repo>\docs\status\139-plan-paris-1to1.md` |
| This session's findings | `<repo>\docs\findings\ACU-RE-0039-…streaming-inventory.md` |
| **Symbol registry (to create)** | `<repo>\local\symbols\acu_symbols.sqlite` (§7.5) |
| **Coverage ledger (to create)** | `<repo>\docs\COVERAGE.md`, generated (§9) |

Existing prose that this document deliberately does **not** duplicate: `docs/code_map.md`
(subsystem → location, most rows still "unresolved"), `docs/symbol_map.md` (4 rows; there is **no**
naming convention yet — §7.4 supplies it), `docs/FINDINGS.md` (index of 39 findings,
`ACU-RE-NNNN-slug.md`), `docs/STATUS.md`, `docs/TASKS.md`, `docs/PROJECT_BOARD.md`,
`docs/INFERRED.md` (inference ledger), `docs/NATIVE_DECOMPILE_XREF.md` (address↔decompile join),
`docs/ASSET_COVERAGE.md`.

IDA is driven through the `ida` MCP server (IDA Pro 9.3, `mrexodia/ida-pro-mcp`, idalib mode).
`idb_open(input_path=…)` → session id; pass `database=<session>` on every call; `idb_close` at the
end. Sessions expire when idle; re-open rather than reusing a stale id. See §3.5 for the
single-writer discipline that matters once more than one agent touches the IDB.

---

## 2. Proven engine facts

### 2.1 Type vocabulary (hex class ids, from the dump and the index)

| id | Meaning | Evidence |
|---|---|---|
| `ac2bbf68` | `GridCellDataBlock` — cell child-id manifest | reader `sub_1DEEBB0` (18-byte guard), `sub_1DEF490` (9-byte) |
| `0984415e` | Entity — 78-byte header, one row-major affine world matrix at +14 | `entity_matrix()`; 470,431 resources |
| `51dc6b80` | LODSelector — 5 × 35-byte records (level, mesh id, switch distance at +22) | `selector_records()`; 531,523 resources |
| `415d9568` | World mesh (clustered) | `resolve_mesh()`; 203,276 resources |
| `85c817c3` / `d70e6670` | Materials / TextureSets | materials resolve through these |
| `3f742d26` | `EntityGroup` — members inline, each `{u32 id, u32 Entity}` | `spawn_group()` |
| `ec658d29` | Tag marking an object boundary inside a group payload | `group_base()`, `spawn_group()` |
| `b22b3e61` | Havok collision component (not render geometry) | docs/status/137 |
| `a2b7e917` | TextureMap | 65,479 texture rows |
| `651b5aa3` | `ACU_Worlds` — 62 `{u16 flag, u64 world id}` entries (guards/interiors) | dumped, `local/ACU_Worlds.bin` |
| `6caecc37` | `GameWorld_Tree` — 111 B tree, no grid | dumped, `local/GameWorld_Tree.bin` |

The type descriptor table sits at **`0x4e9c800`** (`ac2bbf68` at `0x4e9d308`, size field `0x12`);
handlers are reached only through it — **no static callers exist** for the readers. The generic
typed reader is `sub_270FF90(ctx, …, type_id, …)`.

**Unreconciled count (open):** the Paris scan reports **122** hash-keyed types, `type_label` holds
**484** rows, and the descriptor table's entry count is still unmeasured. Three different numbers
for "how many types exist" — W1/P0-4 exist to collapse them to one.

### 2.2 Frame task graph

`sub_21A3930` registers `Graphic::GlobalUpdates` (`sub_219BA80`), `Graphic::PreUpdateNodes`
(`sub_219F4D0`), `Graphic::UpdateNodes` (`sub_21E75B0`), `Graphic::PostUpdateNodes` (`sub_219F450`),
`Graphic::EndGraphicTasks`, and **`Graphic::TextureStreamingManager` → `sub_21A8AC0`**.

That string set is also the single best naming anchor in the binary (§7.2): task-graph
registration sites name their own classes in literals.

### 2.3 Texture streaming (fully recovered, implemented)

- `sub_21A8AC0`: `mov rcx, cs:qword_523C6D0; test rcx,rcx; jz; mov rax,[rcx]; jmp qword [rax+0C0h]`
  — a virtual call on the manager singleton. Live: `qword_523C6D0` held `0x6CAE6F00` (a heap
  object **outside** the dumped image), whose vtable is `0x14309F1E0` → **RVA `0x309F1E0`**, and
  slot `+0xC0` = **RVA `0x2222780`** (the update).
- Config is deserialised by `sub_22055B0`: `u8 enabled` at `+32`, then four dwords at
  `+16/+20/+24/+28`. Live values: **`104857600` = exactly 100 MiB** at `+16`, 10, 2000, 5.
- `sub_2222780` accumulates elapsed time, compares against the float at `+24`, and when the slice
  trips walks a request array (`u16` count at `+44`) **stopping when `used(+280) >= budget(+28)`**,
  dispatching each texture as an async job `sub_26E4C80(…, 3, &qword_50A9600, sub_221B490, …)`.
- Manager shutdown clears the singleton in `sub_220DCD0`.

Implementation in the rewrite: `acu-rs/crates/acu_bevy/src/texture_stream.rs` (pool / slice / cap,
nearest-first, generation-driven bind-group rebuild).

### 2.4 LOD selection

`sub_43360`: for `0x51DC6B80` records it squares the record distance and bands it against
`dword_4E7E678` = `FLT_MAX, FLT_MAX, 400.0, 144.0, 64.0, 16.0` → cut-offs at **4, 8, 12, 20 m**
(band 5 nearest). This is *a* band table, not necessarily the world LOD ladder; the 12-byte record
here (distance at `+8`) differs from the 35-byte selector record (distance at `+22`). Do not
conflate them.

### 2.5 Meshes

- Part triangle indices are **absolute** into the piece vertex array (measured: `part_base=112`,
  `part_count=5`, `tri_min=112`, `tri_max=116`).
- Vertex formats: 0,1,4,5,6 were already mapped; **format 2 stride 40 was recovered from a dumped
  buffer** (`ACU_DUMP_VERTEX=1`, 1,234 vertices): positions at +0 with packed `w` always 32767,
  unit vectors at +8/+12/+16 (normal, tangent, binormal), UV pair at +20, 16 bytes of joint
  indices/weights at +24 — i.e. the same layout as format 1.

### 2.6 EntityGroup placement

- A group's member matrix is either an **absolute world placement** or a **local offset** from the
  header base. Rule now used: absolute iff its translation is within 50 m of the base; otherwise
  `base * local`.
- Measured over 4,160 groups / 26,748 objects: **4,177 absolute** (all > 100 m from the origin),
  **22,571 relative**; **no group fell back to an identity base** (0/4,160). The 50 m threshold has
  no ambiguous cases in this data.
- Row-major matrices (translation in slots 3/7/11) are normalised by `object_affine()`.
- `local * base` (row-vector order) was tested and is **wrong** — it scatters parts.

---

## 3. Tooling in the rewrite (use these; they exist because each saved a day)

### 3.1 Build / run

```
$env:RUSTUP_TOOLCHAIN='stable'          # rust-toolchain.toml pins a broken channel string
cd C:\Users\Administrator\AU-RW\acu-rs
cargo build --locked --release -p acu_bevy
$env:ACU_GAME_DIR="C:\Program Files (x86)\Ubisoft\Ubisoft Game Launcher\games\Assassin's Creed Unity"
```

Gates that must stay green: `cargo fmt --all -- --check`, `cargo clippy --locked --workspace
--all-targets`, `cargo test --locked --workspace`, `cargo build --locked --workspace`;
`python -m unittest discover -s tools -p 'test_*.py'`.

### 3.2 Flags that matter

| Flag | Use |
|---|---|
| `--map-cells FILE --map-centres-only --map-cell-centres OUT` | census pass (~15 s for 8,330 cells) |
| `ACU_CELL_BOUNDS=path` (env) | per-cell extents from the same pass |
| `--map-cell N --capture out.png` | single-cell still, deterministic |
| `--map-stream M --map-player --map-instanced` | the playable windowed mode |
| `--map-instanced` | one entity per (piece, part, cluster) with an instance buffer |
| `--texture-pool-mb / --texture-slice-ms / --texture-per-frame` | residency queue limits |
| `ACU_DUMP_RESOURCE="<file id>;<path>"` | resolve and write one resource through the catalog |
| `ACU_DUMP_VERTEX=1` | dump an unknown vertex layout to `local/vertex-fmtN-strideM.bin` |
| `ACU_GROUP_TRACE=1` | per-object group placement data (`local/grouptrace.log`) |
| `ACU_INDEX_TRACE=1` | part index range vs base/count |
| `ACU_GROUND_TRACE=1` | player position, ring bounds, collider boxes, nearest box |
| `ACU_STREAM_TRACE=1` | radius / centres / target / loaded |
| `ACU_MAP_TRACE=1`, `ACU_MAP_MISSING=1`, `ACU_DUMP_MISSING=dir` | decode diagnostics |
| `ACU_MAP_GREY=1` | force grey material (isolates material from geometry) |

### 3.3 Captures and the walk test

Captures are deterministic **only** if the ring is complete: `request_capture` waits for
`stream.pending == 0` and prints `capture-state: cells=… checksum=… player=…`. Two runs of the same
command now differ by ~0.13 % (they were 27 % before `target` became a `BTreeSet`).

Walk test (windowed, automated):
```
$p = Start-Process .\acu-rs\target\release\acu_bevy.exe -ArgumentList '--map-stream','150','--map-player','--map-instanced','--spawn','100,20,300','--size','1280x720' -RedirectStandardOutput local\walk.log -RedirectStandardError local\walk.err -PassThru
Start-Sleep 40
& "$env:USERPROFILE\.local\bin\um.exe" win drive --proc acu_bevy "focus" "hold 0x57 30000"
& "$env:USERPROFILE\.local\bin\um.exe" win shot --exe acu_bevy.exe local\walk.png
Stop-Process -Id $p.Id -Force
```
Positions come from `stream: at (x,z)` lines; fps from `fps:` lines (stdout). **Note:** redirected
logs are UTF-16 when written by `Start-Process` — parse with `encoding='utf-16'`.

### 3.4 Live probing (blocked without a login)

Launching `ACU.exe` spawns Ubisoft Connect and demands the account password. Do **not** work around
that (DRM). With a signed-in session, the probe is:
`qword[base+0x523C6D0]` → manager → `qword[manager]` → vtable → `qword[vtable+0xC0]` → RVA.
Read-only `ReadProcessMemory` via PowerShell `Add-Type`; `tools/scan-memory.ps1` in the repo has
the scaffolding. A live session is the highest-value evidence source in this project (§8.4): one
hour of live probing beats a day of decompiling where behaviour is in question.

### 3.5 IDA MCP operating discipline (read this before a long census)

The IDB is the single source of truth for the census, and IDA is effectively **single-writer**.
Violating this corrupts days of naming work.

1. **One writer.** Exactly one agent holds the analysis IDB open for writes. Other agents read
   *exports* (JSONL), never the live database. If you need parallel analysis, fork the IDB to a
   read-only copy and merge names through `tools/symbols/apply_names.py` (dry-run first).
2. **Save at slice boundaries**, not continuously: `idb_save` after each merged batch, then copy
   `ACU_dump_raw.i64` to a dated backup under `local/dump/backups/`. Never kill idalib mid-save.
3. **Batch calls.** `decompile` returns one page; follow `cursor.next`. Prefer
   `analyze_batch` / `export_funcs` over hundreds of one-function calls. `func_profile`,
   `func_query`, `callgraph`, `callees` give the cheap structural facts you need to *decide*
   whether to decompile at all.
4. **`rename` is a write.** Use its dry-run mode, keep the batch ≤ a few hundred, and call
   `force_recompile` on the affected functions afterwards or you will read stale pseudocode.
5. **Session expiry.** Idle sessions die; re-`idb_open` rather than reusing a stale id. Record the
   session id in the finding if a decompile is evidence.
6. **Never `make_data`/`set_type` speculatively on a large scale.** Type work is W1's job and it is
   gated by a decode oracle, not by convenience.

### 3.6 Inventory reality check (do this before trusting any number)

Two inventories exist and neither is a function census:

| Source | What it actually is | Count |
|---|---|---|
| `local/dump/ACU_dump_raw.i64` | IDA's function list on the dumped image | 215,244 |
| `tools/native_image.py` → `summary.json` | PE `.pdata` **unwind ranges** from a mapped image | `unwind_ranges` (not yet generated on disk) |

Unwind ranges are **not** functions: leaf functions have no unwind entry, and one function can
produce several ranges (fragments). `tools/native_image.py` also emits `types.jsonl` from an MSVC
`COL` self-RVA scan (`type_names`, `vtable_candidates`) — that is the best structural vtable
inventory available without the IDB.

`tools/decompile_xref.py` joins the corpus to ranges by *address* (filename VA − preferred base
`0x140000000` → exact unwind start, else containment), never by name. Its own "Evidence boundary"
section is binding: an address join is not binary-identity proof.

P0-3 requires publishing the delta: `ida_functions − unwind_ranges`, decomposed into
`leaf_no_unwind`, `fragment_of_larger`, `thunk`, `data_misidentified`. Until that table exists, do
not quote either number as "the number of functions in the game".

---

## 4. The AC1 reference implementation (use it as the design guide)

`Banned445/AC1-Movement-Rewritten` — a clean-room AC1 in Bevy that streams all of Damascus from the
user's install. Its `src/city/*` carry exe addresses, so its rules are engine facts:

| Rule | Where |
|---|---|
| Grid: `GridLayout` `0x7DB083ED` (cell size, origin, width, +20 radius byte), `GridPartition` `0x0E2F4444` (`{col,row,level}` per cell; level L spans `size·2^L`) | `city/grid.rs` |
| Wanted = box ± **per-cell radius byte** (`0x68AE10`, 64 m in Damascus) **plus all parents** (`0x68C3E0`, `0x55CC70`) | `city/stream.rs` |
| Priority `0.6·(1−cos view) + 0.4·d²/cell²` (`0x55D210`, `dword_18D6780`) | `city/stream.rs` |
| **Hold the player** while any wanted cell in the half-cell box is loading (`0x55D810`) | `city/stream.rs:375` |
| Fake meshes per 4·cell block with per-finest-cell index spans, hidden as cells load (`0x68B620`, `0x5E4AB0`) | `city/fakes.rs` |
| LOD by camera distance; per-size cull distances (`0xAC6E90`): small 12.5/3.75 m, medium 35/15 m | `city/stream.rs` |
| Ground = `Env_MultiBlender` layered materials (3 diffuse/normal layers, vertex weights, world-UV tiling) | `city/ground.rs` |
| Collision = shapes `Mesh/Box/Barrel(0x97CD8890)/Capsule(0xB8599052)/List(0x86EBFD8D)` | `city/shapes.rs` |
| Per-frame budgets: texture 6 MB, LOD 15k vertices, physics 40k triangles | `city/stream.rs` |
| Batching per material measured as **break-even** (0.15 ms saved still, slower moving) — Bevy's GPU batching already covers draw count | `city/stream.rs` header |

**ACU does not have the grid.** Tried and failed: the three AC1 class ids have zero resources in
ACU's index; `ACU_Worlds` and `GameWorld_Tree` contain no grid; a lattice fit over 6,537 cell
extents finds nothing (cells are content blocks, centroids are means of placements). The hold,
priority, fakes and budgets still transfer; the per-cell radius is a labelled approximation
(`HOLD_RADIUS = 40 m`).

Second reference: `docs/references/` holds Anvil/AnvilNext talks (crowd, engine). The For Honor and
AC4/Rogue material in `docs/FOR_HONOR_MOTION_REUSE.md` / `docs/FORGE_REUSE.md` is a **separate
build** — a name or address from it is a hypothesis, never evidence (§7.2).

---

## 5. Disproven (do not repeat)

| Claim | Result |
|---|---|
| The cache path can render the map | It renders only the sim ground/blocks; geometry data is hash-identical, so the defect is downstream, never found. Abandoned in favour of decode. |
| A whole-city 4K still is reachable by tuning | Fails with `Validation Error`/GPU exhaustion at 1.08 M instances + 3 GB pool after 20.6 min. The engine draws fakes instead. |
| Loose entity matrices are row-major | Transposing them makes buildings vanish. |
| Groups compose as `local * base` | Scatters every building part. |
| `no selector` entities are missing buildings | Their links resolve to `Night`/`Dawn`/`Noon`/`Sunset` and `GFX_Fire_StreetLamp` — lighting/FX. |
| Part indices are part-local | They are absolute (`part_base=112, tri 112..116`). |
| Streaming nondeterminism was timing | It was `HashSet` iteration order (`target`), fixed with `BTreeSet`; 27 % → 0.13 %. |
| Fragmentation was bad geometry | Mostly a half-filled ring: the capture gate fired between load batches. Wait for `pending == 0`. |
| `--map-centres-only` works on the whole-map path | It was hardcoded false in `MapRuntime`; 33 min → 15 s after the fix. |
| The AC1 grid classes exist in ACU under other ids | Three ids checked, zero resources; `ACU_Worlds`/`GameWorld_Tree` have no grid; no lattice fits the cell extents. |

---

## 6. The programme (dependency ordered)

Phases run in order, but P0 and P1 loop: every decompiled function feeds the census, every name
feeds the registry, every registry gap sends you back to P2.

```
P0  census + registry            (machine pass, whole binary)      §6.1
P1  symbol recovery              (names for everything)            §7
P2  subsystem sweeps W1..W14     (semantics + data formats)        §6.2
P3  data & type systems          (serialisation, structs, enums)   §6.3
P4  behaviour verification       (live game, oracles)              §6.4
P5  completion audit             (coverage = 100 %, gates green)   §6.5
```

### 6.1 P0 — instrument the target (do this first; everything else depends on it)

| id | Target | Method | Deliverable | Oracle |
|---|---|---|---|---|
| **P0-1** | Registry skeleton | SQLite at `local/symbols/acu_symbols.sqlite`, schema in §7.5; `tools/symbols/` package | empty DB + migration | `coverage.py --check` runs and reports 215,244 unclassified |
| **P0-2** | Function export | `survey_binary` (detail `minimal`), then `list_funcs`/`func_query` paged to completion; `export_funcs` for signatures | `local/symbols/functions.jsonl`: rva, size, flags, thunk?, segment, n_callers, n_callees, strings_ref | count == IDB's `get_func_qty()`, byte-identical on re-export |
| **P0-3** | Inventory reconciliation | `.pdata` inventory (`native_image.py --mapped --live-base 0x140000000`) vs IDB list | `docs/findings/ACU-RE-00xx-function-inventory-delta.md` | every delta row assigned to `leaf_no_unwind` / `fragment` / `thunk` / `misidentified`; counts sum to both totals |
| **P0-4** | Type id reconciliation | descriptor table `0x4e9c800` entries ↔ `type_label` (484) ↔ Paris scan types (122) | `local/symbols/type_ids.jsonl` | three-way set difference empty, or every difference explained in the finding |
| **P0-5** | String export | `search_text` sweep of `.rdata` + string list; for each string, xref count and host function | `local/symbols/strings.jsonl` | count == 90,641; every string has ≥1 xref or is flagged `unreferenced` |
| **P0-6** | Import/export surface | IDA imports + PE header; confirm export table presence | `local/symbols/imports.jsonl` | every import bound to its thunk function; export count stated (expected 0 — verify) |

P0 is mechanical and can be parallelised across agents because it only *reads* the IDB (export
once, then split the JSONL). Do not let it drift: re-export and diff after every `idb_save`.

### 6.2 P2 — subsystem sweeps

Each package: **target → method → deliverable → oracle**. A package is closed only when every
function in its bucket has a registry row with admissible evidence.

| id | Subsystem | Target (starting points) | Deliverable | Oracle |
|---|---|---|---|---|
| **W1** | Serialisation framework (the master key) | descriptor table `0x4e9c800`, `sub_270FF90` | full `type id → {size, alignment, reader}` table → `docs/findings/ACU-types.csv`; generic decoder | decoding 1,000 random resources consumes exactly their `record_length`, zero over/under-runs |
| **W2** | Archive / forge | `acu_assets` reader, `tools/*.py` index builder | documented entry/resource layout; rebuildable index | every indexed resource's `stored_sha256` round-trips |
| **W3** | World / streaming manager | frame task graph (§2.2), `GraphicWorld::Entity::Components` (`0x30941d0`/`0x3094200`), `BatchCullingSettings`, `Graphic::VisualsCulling*` (`0x3096d20`…`0x3096f00`) | cell set rule, hold condition, priority, unload rule — with addresses | live game's loaded-cell set vs the rule at three player positions |
| **W4** | Cell contents & components | `ac2bbf68` children; `0984415e` components by marker | complete component list: sizes, semantics, and what the loader skips (lights, nav, FX, GI blockers, fakes) | sample cell: every resource accounted for by a component or "not geometry" |
| **W5** | LOD & culling | `51dc6b80`, `sub_43360`, per-size cull distances, HiZ (`GfxHierarchicalVisibility::VisibilityDepthSurface`, `0x30a8da0`) | exact level choice, cull distances, occlusion algorithm | silhouette with our culling == with none; per-size ladder matches the live game |
| **W6** | Mesh decode | `415d9568`, `sub_1E176C0` (three 8-byte streams at +64/+76/+88) | every vertex & index format, quantization, submesh/material binding | decoded positions reproduce stored extents (true for 0/1/2/4/5/6) |
| **W7** | Materials, textures, shaders | `85c817c3`, `d70e6670`, texture-set graph, `Env_MultiBlender` templates, per-placement vertex colours; **native shader bytecode** and the material→program selection path | full template graph, blend model, shader variant selection | a street's ground matches a game screenshot at the same pose (P4) |
| **W8** | Collision & physics | `b22b3e61`, Havok shapes, character controller | shape parsing + physics world with the game's window radius | scripted walk: 100 m, no fall-through, no wall penetration |
| **W9** | Fakes / impostors | ACU's `FakeEntities` equivalent (merged low-detail meshes, per-cell index spans) | horizon coverage | 64 m ring: geometry beyond it, no empty band |
| **W10** | Animation, skeleton, IK, cloth, motion matching | skeleton `24aecb7c`/bone `95741049`, clip codec, blend/state selection, IK solvers, cloth | clip format, skeleton semantics, blend tree, IK chain solve | Arno's walk cycle matches the game frame-for-frame at fixed speed; footfall phase error < 1 frame |
| **W11** | Player, input, camera, movement state machine | `Parkour` seed `0x140141F90` (unverified), input mapping, controller, camera rig | the movement state machine (states, transitions, tolerances, capsule sizes, speeds) | scripted input sequence produces the same trajectory as the live game within tolerance |
| **W12** | AI, navigation, crowd, missions, combat | currently zero addresses (`code_map.md`: "unresolved") | nav-graph format, perception/awareness model, crowd density rules, mission/objective scripting, combat resolution | a mission's guard reaction times and a crowd's density profile match measured gameplay |
| **W13** | Audio, UI, video, save | zero addresses | audio event table, Scaleform/GFx UI binding, video playback path, save format | a UI screen and an audio event reproduce from decoded data |
| **W14** | Online / services / DRM (**describe only**) | Ubisoft service calls, entitlement checks | boundary map: what the rewrite will *not* do, what it must stub | documented refusal list; no circumvention attempted |

W1 is the master key and should be staffed first and continuously: it is the only package that
reduces cost for every other one. W11–W13 are the ones the current plan of record ignores and the
rewrite will hit next; start their *address discovery* early even if decoding comes later.

### 6.3 P3 — data & type systems

Folded into W1 structurally, but with its own exit criteria:

- struct layout recovery for every type id (offsets, sizes, alignment, unions), emitted as C
  declarations into `local/symbols/types.h` and imported via `declare_type` so decompiles improve;
- enum recovery from switch tables and dispatch tables (start with the message/opcode dispatchers
  found by `survey_binary`'s `dispatcher` classification);
- global inventory: every `qword_`/`dword_` that is written once and read many times is a
  singleton — name it, find its init, record its vtable (§2.3 is the template);
- resource-path ↔ type binding: string literals naming class ids or resource families.

Oracle: re-decompile 200 functions after type import and confirm pseudocode shrinks in size and
gains typed field accesses; no decompile may regress to `__int64` args for a recovered struct.

### 6.4 P4 — behaviour verification

- **P4-1 Ground-truth capture.** With a signed-in session: position Arno, hide HUD, screenshot,
  store pose + image. Deliverable: a pose→image corpus. Oracle: our frame vs the game's frame,
  geometry-mask IoU and per-pixel delta.
- **P4-2 Live probes.** For every "unobservable" question (singletons in the heap, vtable slots,
  config values, loaded-cell sets, timing), write a read-only probe. Deliverable: probe scripts +
  captured values in the finding. Oracle: the value is reproducible across two sessions.
- **P4-3 Trajectory oracles.** W11 needs numeric oracles, not screenshots: fixed input script →
  position trace at 60 Hz; compare to a live capture.

### 6.5 P5 — completion audit

The audit is a script, not a meeting. `tools/symbols/coverage.py --report` must print zeros:

```
functions:   215244 total   0 unclassified   0 unnamed-without-reason
strings:      90641 total   0 without-xref-or-flag
type_ids:         ? total   0 unreconciled
globals:          ? total   0 unnamed-singleton
findings:   39 files total 0 without SHA/VA/command
```

Anything non-zero is either the next slice of work or a written, dated exception in
`docs/COVERAGE.md` with a reason and an owner. "We didn't need it for the map" is not a reason.

---

## 7. Symbols (this is the part people skip, and the part "full RE" means)

A function census without names is a list of addresses. Names are what make the RE usable, and
they are recoverable in ACU to a much greater degree than the project has so far assumed: the
binary is full of self-identifying strings (`Graphic::UpdateNodes`,
`Graphic::TextureStreamingManager`), MSVC `COL` type descriptors, RTTI-less but structured vtables,
and a static-linked MSVC runtime whose symbol names are public knowledge.

### 7.1 Symbol classes and their counts

| Class | Count / source | Status |
|---|---|---|
| Functions | 215,244 (IDB) | census in P0-2 |
| Strings | 90,641 (IDB) | export in P0-5 |
| Vtables + `COL` type descriptors | `native_image.py` → `types.jsonl` (`vtable_candidates`), plus IDB | not yet generated |
| Anvil class ids | 122 (Paris scan) / 484 (`type_label`) | unreconciled (P0-4) |
| Globals / singletons | unknown | P3 |
| Structs / enums | unknown | P3 |
| Imports | PE import directory | P0-6 |
| Exports | expected 0, **verify** | P0-6 |
| Corpus names (`ACU - Decompiled` headers) | one per file | provenance unverified; candidate only |

### 7.2 Name sources, ranked by trust

Use the highest available; record which one you used.

1. **Live-verified** — a probe shows the object/vtable/slot doing the thing. Strongest. Never
   needed twice.
2. **Self-identifying string at the call site** — `Graphic::TextureStreamingManager` in the
   registration path. An assert/log literal naming its own class is effectively a symbol.
3. **MSVC `COL` type descriptor** — gives the *class* name for a vtable, even without RTTI.
4. **Called API identity** — a function whose body is `CreateFileW`+`ReadFile` is an archive reader;
   that names *behaviour*, not the symbol. Name the behaviour, not the class.
5. **Vtable slot ordinal + group shape** — slot `+0xC0` is the frame update because the task graph
   calls it as one. Gives `virtual_0xC0` style names, upgraded when a string anchor lands.
6. **Cross-game lineage** (AC1 repo, AC4/Rogue, For Honor, Unity patch forges) — **hypothesis**.
   AC1 rules transfer as *design* (§4); names transfer only with structural corroboration.
7. **Corpus headers** — `// 0xVA name size=N`. A candidate, not evidence (ACU-003).

**Never** name from a single string with no xref, from a class name you invented, or from "it
looks like the AC1 function". `docs/INFERRED.md` is where guesses live; the registry is where
evidence lives.

### 7.3 Discovery method per class

- **Functions**: bucket first (below), decompile the `game` + `unknown` buckets, name in batches.
- **Strings**: group by host function; a function referencing 3+ strings in one class namespace is
  that class's method. Build `string → function → class` triples; they name whole clusters at once.
- **Vtables**: enumerate via `types.jsonl`, resolve each slot to a function, then name the slot group
  from the class anchor. A vtable with a `COL` name gives its owner; its slots give the method set.
- **Globals**: singletons from write-once/read-many analysis; config structs from the deserialiser
  that fills them (pattern: `sub_22055B0` in §2.3).
- **Type ids**: descriptor-table walk (W1), cross-checked against the index and resource bytes.
- **Structs/enums**: from decompiled field accesses and switch tables; import into IDA so the next
  decompile is better (P3).

### 7.4 Bucket taxonomy and the cheap classifier

Classification must be automatic, or 215k functions will never be done. Order of tests:

| Bucket | Test |
|---|---|
| `import_stub` | body is `jmp qword [rip+…]` into the IAT |
| `thunk` | `jmp` to another function, no other body; or IDA's thunk flag |
| `compiler` | `_guard_*`, `__security_*`, EH funclets (`catch$`, `finally$`), `vector deleting destructor`, adjustor thunks, `std::` EH glue |
| `crt` | matches MSVC CRT byte signatures / known hashes (build the signature DB once from a stock VS2013-era CRT) |
| `library:havok` | string/API anchors (`hk*`, `Havok`), Havok RTTI survives (§10.6) |
| `library:other` | one of: zlib, Scaleform/GFx, audio (Wwise/FMOD), Lua, PhysX, DirectX/D3D, XInput, Steam/Uplay SDK |
| `stl` | no strings, no imports, high call degree into `crt`/`compiler`, template-shaped CFG |
| `game` | references Anvil strings, type descriptors, or game data; reached from the frame graph |
| `unknown` | everything else — **must reach 0** |

Cheap features only (size, thunk flag, import calls, string refs, vtable membership, call degree,
`.pdata` presence). Decompile nothing until bucketed; then decompile `game` and `unknown`.

### 7.5 Registry schema

`local/symbols/acu_symbols.sqlite` (generated, kept out of git; `local/` is ignored):

```sql
CREATE TABLE function (
  rva INTEGER PRIMARY KEY,          -- imagebase 0 in the IDB; live = module_base + rva
  size INTEGER, bucket TEXT NOT NULL,
  name TEXT,                        -- recovered name, NULL when anonymous
  canonical TEXT NOT NULL,          -- 'sub_<RVA>' until promoted
  confidence TEXT NOT NULL,          -- hypothesis|observed|corroborated|verified|implemented
  role TEXT,                         -- entry|virtual|ctor|dtor|callback|worker|dispatcher|getter|stub
  n_callers INTEGER, n_callees INTEGER, n_strings INTEGER,
  evidence TEXT NOT NULL,            -- finding id + address/line/command
  status TEXT NOT NULL DEFAULT 'open'
);
CREATE TABLE symbol (
  id INTEGER PRIMARY KEY, kind TEXT,  -- function|global|vtable|slot|type_id|struct|enum|string|import|export
  rva INTEGER, name TEXT, alias TEXT, confidence TEXT, evidence TEXT, finding_id TEXT
);
CREATE TABLE string (rva INTEGER PRIMARY KEY, text TEXT, n_xrefs INTEGER, host_rva INTEGER, disposition TEXT);
CREATE TABLE type_id (id_hex TEXT PRIMARY KEY, name TEXT, size INTEGER, reader_rva INTEGER,
  index_count INTEGER, scan_count INTEGER, evidence TEXT);
CREATE TABLE finding (id TEXT PRIMARY KEY, path TEXT, state TEXT, sha256 TEXT);
CREATE VIEW coverage AS SELECT bucket, COUNT(*) n, SUM(name IS NULL) unnamed FROM function GROUP BY bucket;
```

Rules: every row carries `evidence` and a **confidence**; `canonical` is never overwritten
(AGENTS.md: "Preserve original names and bytes. Record recovered names separately"), so promotion
means setting `name` + `confidence`, not renaming history away.

### 7.6 Applying names back to the IDB

1. Work in the registry, not in IDA.
2. `python tools/symbols/apply_names.py --dry-run` → prints the rename batch and conflicts.
3. Apply ≤ 500 per batch via `rename` (dry-run first), then `force_recompile` on the batch.
4. `idb_save`, back up the IDB, re-export `functions.jsonl`, diff the registry against it.
5. Any name that cannot be applied (address drift, thunk already deleted) is a registry bug — fix
   the row, do not skip silently.

### 7.7 Naming grammar

- Proven class + method: `Anvil::<Class>::<Method>` — exactly the string literal's spelling.
- Proven class, unknown method: `Anvil::<Class>::virtual_0x<slot>`.
- Behaviour known, owner unknown: `acu_<area>_<verb>_<noun>` (lower snake, e.g.
  `acu_stream_request_texture`).
- Vtable slot known only by ordinal: `vfn_0x<slot>` under the owner's name when found.
- Anonymous, nothing known: `sub_<RVA>` stays. That is a valid end state **only** with a bucket and
  a reason recorded; it is not an excuse.
- Never: `FUN_`, `nullsub_`, `unknown_`, abbreviations invented by the agent, or names copied from
  another game without a `hypothesis` confidence.

---

## 8. Record schemas

### 8.1 Function record (the unit of the "full RE of code and functions")

Address, bucket, name + confidence, signature (return type, parameters, calling convention,
confidence), role, callers/callees, strings touched, globals touched, subsystem (W-id),
one-sentence behaviour, evidence (finding id + decompile page/line or probe), open questions.
That is the minimum for a row to count as *done*.

### 8.2 Symbol record

Kind, address, name, alias, owner, confidence, evidence, and — for slots — the vtable it belongs to
and the ordinal. Parents are links, never copies of text.

### 8.3 Finding documents

`docs/findings/ACU-RE-NNNN-slug.md` from `docs/templates/FINDING.md`. Header fields (`Date`,
`investigator`, `related task`, `State:`) plus `## Provenance` (binary SHA-256, image base, VA/RVA,
corpus path and lines, archive identity and byte range, tool/version, exact commands) and
`## Result` (`Observations`, `Inferences and alternatives`, `Unknowns`, `Reproduction steps`,
`Implementation implications`). Status notes go to `docs/status/<issue#>-slug.md`.

### 8.4 What counts as evidence

| Claim | Minimum evidence |
|---|---|
| A name | one self-identifying string/vtable/`COL` anchor **and** a second independent source, or a live probe |
| A behaviour | decompile of the whole function **plus** one of: oracle test, live probe, or byte-level data read |
| A data format | round-trip: decode → re-encode → identical hash, or field-by-field match against the index's stored lengths |
| A live address | probe output with module base, timestamp, and the DLL/exe SHA |
| "It is unused/dead" | xref count 0 **and** vtable scan **and** string xref check, all stated |

Single-source claims are allowed in a finding, marked `observed`, and are **not** allowed to
propagate into the rewrite without an oracle.

---

## 9. Gates and oracles

| Check | Command | PASS |
|---|---|---|
| Build | `cargo build --locked --release -p acu_bevy` | exit 0, no new warnings |
| Determinism | same capture twice | `capture-state` checksum equal, PNGs ≤ 0.2 % apart |
| Single cell | `--map-cell 4884 --map-instanced --capture` | silhouette IoU ≥ 0.99 vs `local/tex-inst.png` |
| Ring complete | capture log | `stream: textures resident=…/…` and `pending == 0` before save |
| Hold | walk script | position stops while `pending_near > 0`; never over empty space |
| Textures | log | `parts [bound, textured]` ≥ 99 % textured |
| Decode | census | `0 unsupported vertex format`, `0 not decoded` |
| **Census** | `python tools/symbols/coverage.py --check` | `unknown == 0`, every row has evidence |
| **Symbols** | `python tools/symbols/coverage.py --report` | `0 unnamed-without-reason`, `0 confidence=NULL` |
| **Citations** | `python tools/verify_cited_addresses.py` | every cited VA resolves in the IDB |
| **Type ids** | `python tools/symbols/check_types.py` | descriptor / index / registry sets reconcile |
| Tests | `python -m unittest discover -s tools -p 'test_*.py'` | green |

Image stats: `py` with Pillow (mean/stddev/distinct/modal, IoU) — note the sibling project's `py`;
this repo's tools use `python`, keep each repo's own convention.

---

## 10. Traps already paid for

1. **`HashSet`/`HashMap` iteration order is randomised per process.** It decides batch order, so
   identical runs loaded different cells (27 % frame difference). Use `BTreeSet`/sorted `Vec`
   wherever order affects output.
2. **The capture gate must wait for `pending == 0`, not for the count to stop changing** — batches
   make the count plateau mid-fill (64 of 186 cells photographed as "fragmentation").
3. **Windows locks the exe** while a run is alive: stop by PID before rebuilding.
4. **`Start-Process` redirects produce UTF-16 logs** — read them as such.
5. **The IDB has imagebase 0**; live addresses are `module_base + RVA`. Some singletons point into
   the heap, which the dump does not contain — those need a live probe.
6. **Anvil classes carry no RTTI**; only Havok names survive. Strings are the map, not RTTI.
7. **Type ids are stored as hex text** in `asset_index.sqlite` (`'ac2bbf68'`, not the integer).
8. **`rust-toolchain.toml` pins a channel string rustup rejects**; build with `RUSTUP_TOOLCHAIN=stable`.
9. **A stale `--capture` path writes a valid-looking PNG of the wrong state** — always check the
   `capture-state` line.
10. **Do not infer a class's meaning from its name alone** — `sub_2A87740` ("Cannot convert vertex
    format from") is Havok, not Anvil.
11. **`.pdata` is not a function list.** Unwind ranges omit leaf functions and split large ones
    (§3.6). Quoting an unwind count as "functions in the game" is wrong and it is contagious.
12. **A `sub_` renamed on a whim poisons every later decompile.** The decompiler inlines the wrong
    mental model; name in the registry, apply in batches, re-decompile after.
13. **The corpus is address-joined, not hash-verified** (`NATIVE_DECOMPILE_XREF.md`). Never promote
    a corpus name to `verified` without a live probe or a byte-level match.
14. **Scale lies.** 39 findings and 11 subsystems can feel like near-completeness while 215,244
    functions sit unclassified. Always report the coverage percentage, not the story.
15. **Parallel agents + one IDB = corruption.** One writer, many readers, names merged through the
    registry (§3.5).

---

## 11. Current state of the rewrite (as of this hand-off)

Working, verified, pushed on `acu-137-whole-map`:

- instanced renderer (one entity per piece/part/cluster, instance matrix buffer, explicit AABBs);
- cluster frustum culling (633 of 3,568 clusters rejected in a street view; cell 4884 IoU 1.00000);
- texture residency queue mirroring the ACU manager (100 MiB, slice, cap, async-style uploads);
- lighting from `GlobalAmbientLight` + both `DirectionalLight`s (street RGB within ~7 % of the
  `StandardMaterial` path);
- vertex format 2 decoded; per-placement LOD by selector distance; EntityGroup placement rule;
  terrain containers expanded before the radius test; assets archive in the streaming catalog
  (untextured 71 → 8);
- deterministic streamed ring (BTreeSet); capture gate waits for completeness;
- **hold**: the player stops while cells within 40 m are loading (verified: 152 m of walking into
  empty sky became a 42 m walk that stops on loaded ground).

Known open defects: fake/distance coverage (M4), AABB-only collision (M5), single-diffuse materials
instead of layered ground (M6), per-size cull distances and LOD budgets (M7).

Plan of record: `docs/status/139-plan-paris-1to1.md` (M1–M7 with acceptance tests).

**RE state, plainly:** assets are far ahead of code. The asset side has 3.29 M indexed resources,
122 types with counts, a working decoder for the formats the map needs. The code side has roughly a
dozen cited addresses (all still `sub_`), one recovered vtable slot, and **zero of the 215,244
functions classified**. `code_map.md` still says "Native function/data locations unresolved" for
animation, player/input/collision/camera, and climbing/ledge/vault. That gap is the whole point of
this hand-off.

---

## 12. First 90 minutes (do this now, in order)

1. `idb_open(input_path=<repo>\local\dump\ACU_dump_raw.i64)`, then `survey_binary(detail_level="minimal")`
   and record the counts and top functions in a new finding. This is P0-2's first page and it tells
   you immediately whether the IDB matches this document.
2. Create `local/symbols/` and the DB from §7.5; write `tools/symbols/coverage.py` with `--check`
   and `--report` (they will only read the empty DB today).
3. Export `functions.jsonl` and `strings.jsonl` to completion (P0-2, P0-5). Diff counts against
   215,244 / 90,641. If they differ, stop and reconcile before trusting anything else.
4. Run the cheap classifier over all functions (§7.4) and print the bucket histogram. That single
   table is your work estimate; write it into `docs/COVERAGE.md`.
5. Pick the largest `unknown` cluster, decompile 20 of its functions with `analyze_component`, and
   name what you can. That is the loop you will run for the rest of the programme.
6. Only then start W1 (descriptor table). It is the highest-leverage package and it makes the rest
   cheap.

If you do nothing else, do 3 and 4 and publish the numbers. A census that reconciles is worth more
than any single subsystem finding, because it tells the next agent how much is actually left.
