# ACU modding capability map (2026-12-03)

What this machine can now do to Assassin's Creed Unity, assembled from every local
source: the AU-RW repository, the AC4 sibling project's rules, a complete pseudocode
corpus, an AnvilNext name dictionary, and the community toolchain.

## The five pillars

| # | Pillar | Where | What it gives |
| --- | --- | --- | --- |
| 1 | **Decoded data layer** | `AU-RW` (`acu_assets`, 54 findings) | Forge v27 container, frame/LZO codec, resource envelopes, 484 type ids, textures, clustered meshes, skeletons, materials, animations, world `GridCellDataBlock → Entity → LODSelector → Mesh` |
| 2 | **Naming** | `tools/acu_known.py`, `name_acu_types_from_dict.py`, `name_acu_resource_fields.py` + `D:\AC4-RE\ac4tweaker\hashes\Hashes.hl` | 820,037 `crc32(name) → name`. Names 132/134 Paris types; names **fields inside resources** (`Visual`, `MeshInstanceMaterialInfo`, `GuidanceSystem`, `3:Layer0_Normal`) |
| 3 | **Code search** | `C:\Users\Administrator\acu-movement-rs\decomp_all` | **217,041** VA-named pseudocode files. Any name → function in ~7–11 s |
| 4 | **Runtime injection** | `ACUFixes` (cloned at `C:\Users\Administrator\ACUFixes`, installed in the game) | `version.dll` proxy, plugin loader, `CommonLibACU` engine classes, ImGui, in-game console, crash log, **main integrity check disabled**, debugger attachable |
| 5 | **Asset tooling** | `ACExplorer` (+`pyUbiForge\ACU`), `AnvilToolkit` | Read/export assets incl. assembled world meshes and Cell DataBlock; unpack/repack forges and edit resources |

Plus: 1.05 GiB IDA DB (`acu-unity-re\dump\dump.exe.i64`), the install's own `ACU.exe.i64`,
Ghidra ACU projects, a live image (`image.bin`), and `AU-RW`'s own probes
(`dump-image.ps1`, `scan-memory.ps1`, `trace-call.ps1`, `acu_tap` MinHook detours).

## Measured capability (AU-RW as of branch `acu-137-whole-map`)

- Index: 63 archives, 180,245 entries, 3,289,051 resources, 484 types.
- Render: whole map **1,064,087 placements / 55,644 entities / 8,330 cells**, 4K capture
  in 17.5 min, windowed ring 31–55 fps, single-cell oracle IoU **1.00000**.
- Shaders: 685 distinct DXBC decoded → **145 cbuffers, 519 named resources**, G-buffer
  channel names (`t_Albedo`, `t_Normals`, `t_SpecularReflectance`, `t_BRDFLUT`, …).
- Engine policy mirrored from a live probe: texture residency pool + per-frame slice +
  per-frame cap (update at RVA `0x2222780`).
- Naming: 66,600 of 215,382 functions named (30.9 %); 60,208 structural slot labels.

## The gap that still blocks modding

1. **No writer.** Every AU-RW tool is read-only by construction (`acu-scan` "writes JSON
   reports only", `acu-resource` "Read-only", `acu-links` "Writes TSV only"). There is no
   forge writer, repacker or resource injector. Writing today means AnvilToolkit/ACExplorer
   outside this stack, with AU-RW used only to *verify* the result.
2. **Type naming depends on an external file** (`Hashes.hl` is not in the repo); the
   committed asset index still labels ~440 of 484 types `unknown`.
3. **World types are only partly decoded** — every non-texture/mesh/skeleton world type
   reports `typed_parsed: 0`.
4. **Launching the game is gated** by a Ubisoft Connect password prompt; the previous
   session deliberately did not bypass it (ACUFixes is installed, so the integrity check
   is already off; the prompt is the blocker).

## What this enables that was not possible before

1. **Live world authoring** — decoded cells/entities + ACUFixes asset overrides: move,
   clone, re-material or delete Paris entities at runtime with no forge repack.
2. **Named gameplay hooks** — corpus + dictionary give name → VA → pseudocode; e.g.
   parkour exit dispatch `0x168d330` (68 literals), engine frame loop `0x1ce4650`,
   texture streaming update `0x2222780`. `CommonLibACU` supplies typed engine classes.
3. **Verified asset mods** — edit with ATK/ACExplorer, then prove the payload actually
   changed with `acu-resource`/`acu-scan` (the ATK "XML edited, binary untouched" trap).

## Method rules borrowed from the AC4 project (`ops/RULES-RE.md`)

- **Rule 11**: query what is already extracted before commissioning RE. Three false
  "impossible" verdicts there came from skipping it. `tools/acu_known.py` is that tool.
- **Rule 13**: resolve every hash with the dictionary before calling it unknown.
- Define the oracle before building; every negative carries METHOD / COVERED / NAMES.

## Commands

```powershell
# name anything: hash, type id, VA, or a plain term
py -3.14 tools/acu_known.py 415d9568
py -3.14 tools/acu_known.py 0x140177c40        # -> decomp_all\140177c40.c
py -3.14 tools/acu_known.py Parkour --limit 6  # -> NetBehaviorAI_*Parkour* registers

py -3.14 tools/name_acu_types_from_dict.py     # 132/134 Paris types named
py -3.14 tools/name_acu_resource_fields.py     # field names inside a payload
```
