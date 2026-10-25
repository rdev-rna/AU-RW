# ACU-RE-0045 — Shader interface: the deferred renderer's material schema

Date 2026-10-25 / investigator: orchestrator agent / related task: W7 (materials, textures,
shaders); follows ACU-RE-0044
State: **observed** — decoded from the D3D11 reflection chunk of the game's own DXBC blobs

## Provenance

**Binary.** `ACU.exe` 30,907,608 B, SHA-256
`748ABDC6456397FE7D8080F975F2A5ED3123BCE548E7BF1C68B23F47E8B27E40`; runtime image
`local/dump/ACU_dump.raw`. IDB snapshot `871d5612…` (only for the shader inventory that produced
the blob list, ACU-RE-0044).

**Inputs.** `docs/references/acu-shaders.csv` (952 registrations, 685 distinct DXBC programs) and
the blobs themselves.

**Tool.** `tools/symbols/dxbc_reflection.py` (pure CPython; parses the `RDEF` chunk of every
distinct blob).

**Exact command.** `py -3 tools/symbols/dxbc_reflection.py`

**Outputs.** `docs/references/acu-shader-bindings.csv` (4,806 rows) and
`docs/references/acu-shader-cbuffers.csv` (1,305 rows).

## Result

### Observations

**O1 — 685 shaders declare 4,806 bindings, 519 distinct names.** 1,305 constant-buffer bindings use
**145 distinct names**; 43 of 685 shaders (6.3 %) declare no resources at all — mostly debug and
platform helpers (`PreGPUDataInspector`, `OrbisCopyTexture1D/3D`, `TessTestShader`,
`FillAmbientCube`), which is the expected shape, not a parse failure.

**O2 — The constant-buffer hierarchy is the engine's per-frame / per-pass / per-instance model.**

| cbuffer | shaders binding it |
|---|---|
| `cb_g_Pass` | 269 |
| `cb_g_DeferredLights` | 165 |
| `cb_g_Frame` | 119 |
| `g_SkySHConstants` | 48 |
| `g_WorldGICells` | 43 |
| `g_IndoorGIVolumes` | 42 |
| `cb_g_Decal` | 23 |
| `cb_g_VolumeCloudsShadow` | 21 |
| `cb_g_CInstance` | 18 |
| `cb_g_InstanceBatch` | 16 |

**O3 — The deferred G-buffer channels are named in the shaders themselves.**

| texture | shaders |
|---|---|
| `t_Normals` | 172 |
| `t_SpecularReflectance` | 169 |
| `t_DepthSurface` | 167 |
| `t_MiscProps` | 163 |
| `t_BRDFLUT` | 161 |
| `t_Albedo` | 107 |
| `t_SSAO` | 99 |
| `t_g_ProjectorShadow` | 56 |

So the G-buffer is at least **albedo, normals, specular+reflectance (one target), misc properties**,
plus a depth surface; lighting reads a **BRDF LUT**, **SSAO** and **projector shadows**. Samplers are
a small fixed set (`s_TrilinearClamp` 221, `s_PointClamp` 182, `s_TrilinearWrap` 76,
`s_LinearCmpWithBorder` 76).

**O4 — The main lighting pass is the widest interface.** `DeferredSunLightTiledFullShader` and its
MSAA variants each bind **34 resources**; they are the top consumers in the whole set.

**O5 — A full technique binding set, for shape.** `ColorBalanceFilterFast` (pixel):

```
t_FrameBuffer          texture  bp0
t_ColorBalance3DTexture texture bp1
cb_g_ColorBalance      cbuffer  bp5
s_PointClamp           sampler  bp10
s_TrilinearClamp       sampler  bp12
```

### Inferences and alternatives

- **I1.** `cb_g_Frame` / `cb_g_Pass` / `cb_g_CInstance` / `cb_g_InstanceBatch` implement the classic
  frame→pass→instance constant-buffer split, so the rewrite can mirror it directly instead of
  inventing a uniform layout.
- **I2.** `t_MiscProps` alongside `t_Normals` and `t_SpecularReflectance` indicates a packed
  G-buffer with material masks in the misc target (typical AnvilNext layout); the exact channel
  packing needs the pixel shader disassembly, not just reflection.
- **I3.** GI is real at runtime: `g_WorldGICells` (43 shaders) and `g_IndoorGIVolumes` (42) are
  bound by shaders, so the GI data the hand-off called "baked irradiance volumes" is uploaded as
  structured buffers/constants, not baked into lightmaps alone.

### Unknowns / incomplete coverage

- Per-variable layout inside each cbuffer (offsets/types) — reflection exposes variable tables too;
  this pass only decoded the buffer headers.
- Which shaders write versus read each G-buffer target (requires the shader IL or the pass list).
- The 43 resource-less shaders are assumed legitimate; 6.3 % is the bound on any parse misses.
- `RDEF` names are the engine's HLSL names; they are not yet tied to resource IDs in the asset index.

### Independent comparison / falsification tests

1. The decoded names are engine-style identifiers in coherent families (`cb_g_*`, `t_*`, `s_*`,
   `g_WorldGI*`), not random strings — a wrong offset would produce garbage.
2. The zero-binding set contains exactly the debug/platform shaders identified independently by
   name in ACU-RE-0044, which is consistent.
3. The binding count per shader is bounded (max 34) and the sampler set is tiny, as expected for a
   deferred renderer.

### Reproduction steps

`py -3 tools/symbols/dxbc_reflection.py` reads `docs/references/acu-shaders.csv`, walks each blob to
its `RDEF` chunk, and writes the two CSVs. No IDB access is needed, so this runs even while the
database is locked.

### Implementation implications and finding-linked constants

- The rewrite's material interface is now enumerated: 145 cbuffer names, 519 resource names, with
  per-technique sets in `acu-shader-bindings.csv`.
- Deferred pipeline inputs to model: `t_Albedo`, `t_Normals`, `t_SpecularReflectance`,
  `t_MiscProps`, `t_DepthSurface`, `t_BRDFLUT`, `t_SSAO`, `t_g_ProjectorShadow`.
- Upload model: `cb_g_Frame` (frame), `cb_g_Pass` (pass), `cb_g_CInstance`/`cb_g_InstanceBatch`
  (instances), plus per-effect buffers (`cb_g_Decal`, `cb_g_ColorBalance`, clouds).
- GI at runtime: `g_WorldGICells`, `g_IndoorGIVolumes`, `g_SkySHConstants`.
