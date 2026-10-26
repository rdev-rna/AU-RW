# Finding index

Census baseline: [ACU-RE-0040](findings/ACU-RE-0040-whole-binary-census-p0.md) is the first
whole-binary count — 215,247 IDB functions (the hand-off's 215,244 is a stale sample of a list
that drifts +1 per open), 90,641 strings, 198,214 unclassified (92.1 %), and `.pdata` proves the
IDB misses ≥1,983 real function starts. Ledger: [COVERAGE.md](COVERAGE.md).

First recovered symbols: [ACU-RE-0041](findings/ACU-RE-0041-pe-export-surface-and-graphiclibfacade.md)
reads the on-disk export directory — the engine's own DLL name is `scimitar_engine_win64_f.exe` —
and lands 12 names from the binary's export table: the `scimitar::GraphicLibFacade` ctor, dtor,
`operator=`, vftable (3 slots) and two virtuals, plus `GetSP`, `GetBP`, `GetDataBufferSize`,
`InitBufferSynchro`, `ReadData`, `WriteData` and `InstantiateGraphicLibFacade`. Every function RVA
was confirmed as an IDB start; the rename changed exactly 12 rows and no count.

Renderer and frame loop: [ACU-RE-0042](findings/ACU-RE-0042-renderer-facade-implementation.md)
follows `InstantiateGraphicLibFacade` into the concrete implementation — object `+0x00` table
`0x35d4e48`, `+0x08` table `0x35d4bd8`, derived→base destructor sequence proving it implements
`GraphicLibFacade` — and names `acu_engine_frame_loop` (`0x1ce4650`), which orders the profiled
stages `BeginFrame → BeginGraphicFrame → GraphicFrame → EndGraphicFrame`. It also records two
traps: vtables here are packed back-to-back with no terminator, and engine classes carry no RTTI
(correcting an earlier COL claim in ACU-RE-0041).

String-anchored naming: [ACU-RE-0043](findings/ACU-RE-0043-string-anchored-naming-batch1.md) names
ten more functions from literals they reference — a **799-technique shader registry** (W7), the
**602-case animation exit-state switch** with 946 callers (W10), a **171-message net encoder** and a
65-method user-storage dispatcher (W14), frame-graph registration and a profiler scope table (W3),
and two **libcurl** routines that prove the HTTP client is statically linked. It also pins the
census method: exports are byte-identical per DB, so a count difference always means the DB moved.

Enumerable tables: [ACU-RE-0044](findings/ACU-RE-0044-enumerable-tables-dxbc-and-anim-states.md)
turns two of those discoveries into data: the technique registry's **901 DXBC shaders (685 distinct,
4.9 MB) across all six stages** — pixel 557, vertex 176, compute 153, geometry 11, hull 2, domain 2
— plus **three dense animation state enums (602 / 98 / 96, ids contiguous from 1, no gaps)**.
Tables committed under `docs/references/`; extractors in `tools/symbols/`.

Shader interface: [ACU-RE-0045](findings/ACU-RE-0045-shader-interface-material-schema.md) decodes
the `RDEF` reflection chunk of all 685 distinct shaders: **145 cbuffer names, 519 resource names**
(`cb_g_Frame`/`cb_g_Pass`/`cb_g_CInstance`, `t_Albedo`/`t_Normals`/`t_SpecularReflectance`/
`t_MiscProps`/`t_DepthSurface`, `t_BRDFLUT`/`t_SSAO`, `g_WorldGICells`). That is the rewrite's
material schema, taken from the game's own shaders.

Naming batch 2: [ACU-RE-0046](findings/ACU-RE-0046-naming-batch2-world-and-services.md) names
eight more functions: the **world task-graph root** (`0x1d60ec0`, 188 B, twelve declarators then
one commit), two task registrars, trigger/zone validation (W4), the net-message **decoder** to
pair with the encoder (W14), a 267-key settings registry, the UI text table (269 literals) and a
CELP speech decoder. 32 functions are now named.

Disposition pass: [ACU-RE-0047](findings/ACU-RE-0047-disposition-pass-and-naming-limits.md) finds **21,465 function-pointer
tables (248,502 slots, 63,146 function-start targets)** and moves 47.1 % of the `unknown` bucket
into evidence-backed classes: 60,204 `fptr_table_member` and 33,105 `unreferenced_anonymous`.
`unknown` falls 198,282 → **104,973**. No function was named by that pass: a slot name needs a
proven owner, and the remaining 104,973 can only be resolved by reading them.

Mechanical ceiling: [ACU-RE-0048](findings/ACU-RE-0048-structural-slot-labels-and-the-mechanical-ceiling.md) adds
**60,204 structural slot labels** (`acu_fpt_<table>::virtual_0x<offset>`, confidence `hypothesis`),
raising named coverage to **60,236 of 215,317 (28.0 %)**. It also states the ceiling: the
remaining 155,081 functions admit no further bulk derivation — 7,794 are string-anchored (30–50 h
of judgement), 104,973 are read-bound (500+ h), 33,105 are unreferenced, 6,279 thunks, 2,823
non-functions.

Naming batch 3: [ACU-RE-0049](findings/ACU-RE-0049-naming-batch3-movement-contexts-and-libraries.md) adds 20 names and
three structural results: the animation state space is partitioned by movement context (parkour 68 /
ride 48 / swim 37 / ledge 32 states around the global 602-case map), `0x21a3e10` declares the view's
culling/split/reflection pass nodes, and **OpenSSL, libcurl and SQLite are statically linked**
(`X509_print_ex`, `Curl_http_connect`, `sqlite3Pragma`). 52 functions now carry semantic names.

Naming batch 4: [ACU-RE-0050](findings/ACU-RE-0050-naming-batch4-frame-graph-complete.md) completes the
frame task graph — all twelve declarators under `acu_world_build_task_graph` are named (anim
skeleton, AI pre/update/after-update/after-physics, graphic FX, engine fight, UI update/after-
update/after-physics) — and shows the four "animation handlers" are one 95-byte per-context
exit-state **pop** routine instantiated four times. 65 functions carry semantic names.

Corpus identity: [ACU-RE-0031](findings/ACU-RE-0031-corpus-binary-identity.md) binds the
mapped runtime image and the function export to installed `ACU.exe` by SHA-256, PE
headers, `.rsrc` and `.tls`, and resolves the export against the binary's own unwind
table (0.996712 of 263,663 starts). Code identity is unavailable: the installed file is
packed, so `.text`/`.rdata`/`.data`/`.pdata` have RawSize 0 and no code byte was
compared. The verdict is `bound_without_code_comparison`; 867 absent starts and three
patched `.UBX1` pages remain unexplained.

Latest pose-stage evidence: [ACU-RE-0028](findings/ACU-RE-0028-model-pose-bone-modifiers.md)
identifies the traced slot-2 array as the model-space pose written by skeleton
bone modifiers (MaxLookAt, Orientation/PositionConstraint, Hinge), recovers
the weighted set and interpolation, and live-gates the MaxLookAt,
PositionConstraint and OrientationConstraint ports per apply (worst 3.96e-5 deg).

Latest movement evidence: [ACU-RE-0027](findings/ACU-RE-0027-native-binding-mode-pose-conformance.md)
confirms native clip-binding modes against runtime bytes and compares a flagged
21-joint transition pose; full graph, root and codec-7 avoidance coverage remain open.

Movement follow-up: [ACU-RE-0026](findings/ACU-RE-0026-graph-clip-binding-coverage.md)
records eleven decoded observed clips, codec-7 avoidance failure, rejected
direct-time blend coverage, and candidate native source/target binding modes.

Latest: [ACU-RE-0025](findings/ACU-RE-0025-player-root-full-rig.md) links a repeated
movement-responsive root through native component fields to a 421-joint rig;
full root/pose replays and focused runtime-image IDA evidence are preserved.
Native clip selection and pose parity remain open.

Latest pose discovery: [ACU-RE-0024](findings/ACU-RE-0024-pose-signature-rediscovery.md)
reacquires changing skeletal buffers from exact captured topology bytes without
hooks. Current pose data is established; player identity and root ownership
remain open.

Latest follow-up: [ACU-RE-0021 — virtual controller enters world and XInput polling is observed](findings/ACU-RE-0021-live-controller-capture.md).

The live sweep proves menu entry and records XInput polling calls; action
bindings, returned controller state and gameplay semantics remain unverified.
The accompanying category launcher records capture requests, with only input
currently mapped to a verified native hook.

Navigation tracks: [ACU-RE-0018](findings/ACU-RE-0018-animation-tracks.md)
records original clip mappings, time/value codecs and external skeleton root
placement. The walk/sprint/idle adapter uses the imported primary pose objective;
events, native selection and traversal remain incomplete.

Use `docs/templates/FINDING.md`; store durable findings under `docs/findings/`.
Link bulky raw evidence in ignored `outputs/` with identity and reproduction steps.

| ID | Question / evidence | State |
| --- | --- | --- |
| PREP-001 | Corpus layout and local inputs: `STATUS.md`, reproducible via `tools/acu.py inventory` | Observed; export/build correspondence unknown |
| PREP-002 | ACU prefixes versus For Honor reader: `FORGE_REUSE.md` | Prefix/source observations only; compatibility unknown |
| ACU-RE-0001 | [Plaintext Forge container compatibility](findings/ACU-RE-0001-forge-compatibility.md) | Four container tables verified; compressed decoder/provider and patch order unresolved |
| ACU-RE-0002 | [Runtime frame decoding](findings/ACU-RE-0002-runtime-framing.md) | LZO frames, zero-seed checksums, base/patch native-library oracle agreement; remaining package variants explicit |
| ACU-RE-0003 | [Runtime TextureMap](findings/ACU-RE-0003-texture-runtime.md) | Inline 2D texture variant with checked pixel/mip ranges; external/other variants unsupported |
| ACU-RE-0004 | [Global archive metadata and control dispatch](findings/ACU-RE-0004-archive-controls.md) | ID0x10 metadata typed; other control IDs explicit |
| ACU-RE-0005 | [Inline texture dimensions, cube faces and volume mip spans](findings/ACU-RE-0005-texture-variants.md) | Cube/volume/padded inline variants; descriptor-only variants explicit |
| ACU-RE-0006 | [ACU prefetch control index](findings/ACU-RE-0006-prefetch-control.md) | ID0x91 prefetch typed and validated against a native census |
| ACU-RE-0007 | [Texture resources without inline pixels](findings/ACU-RE-0007-texture-no-inline-pixels.md) | Two typed descriptors count as parsed but have no uploadable pixels |
| ACU-RE-0008 | [Embedded compiled mesh data](findings/ACU-RE-0008-mesh-runtime.md) | Mesh graph, MeshData and cluster-only geometry typed; cluster descriptor typing extended in ACU-RE-0012, bit-mask semantics unresolved |
| ACU-RE-0010 | [Complete simple skeletons and embedded bones](findings/ACU-RE-0010-skeleton-subset.md) | Simple-skeleton slice validated; modifiers/pose groups unresolved |
| ACU-RE-0011 | [Clustered vertex attribute decode and the first character render](findings/ACU-RE-0011-clustered-vertex-decode.md) | Vertex layouts and position scale validated against stored cluster boxes; Arno renders in a synthetic grey arena; axes/winding/skinning unresolved |
| ACU-RE-0012 | [Clustered mesh descriptor and draw-primitive layout](findings/ACU-RE-0012-clustered-mesh-layout.md) | 52 B cluster / 36 B draw-primitive records typed and validated on 15 meshes; descriptor vertex bases correct a stale `min_index`; bit-mask semantics still unresolved |
| ACU-RE-0013 | [Material and diffuse texture chain](findings/ACU-RE-0013-material-texture-chain.md) | Typed materials/sets/selectors, nonboolean reference scope; nineteen Arno parts bind eight materials and seven diffuse textures in an inspected grey scene |
| ACU-RE-0040 | [Whole-binary census of ACU.exe 1.5.0](findings/ACU-RE-0040-whole-binary-census-p0.md) | 215,247 functions / 90,641 strings / 484 type ids; `.pdata` 263,663 reconciles both sides; IDB misses ≥1,983 starts; the "descriptor table" is a pointer, not an array |
| ACU-RE-0041 | [PE export surface and the GraphicLibFacade cluster](findings/ACU-RE-0041-pe-export-surface-and-graphiclibfacade.md) | 12 named symbols from the binary's own export table (`scimitar_engine_win64_f.exe`), vftable 3 slots, 30 import modules; rename changed 12 rows and nothing else |
| ACU-RE-0042 | [Renderer facade implementation and the engine frame loop](findings/ACU-RE-0042-renderer-facade-implementation.md) | Concrete impl object layout (`+0x00`/`+0x08` tables), derived→base dtor proof, `acu_engine_frame_loop`; vtables are back-to-back (no null terminator) and engine classes have no RTTI |
| ACU-RE-0043 | [String-anchored naming: shader techniques, animation states, net messages, libcurl](findings/ACU-RE-0043-string-anchored-naming-batch1.md) | 10 names from string literals: 799-technique shader registry, 602-case anim switch, 171-message net encoder, 65-method user-storage dispatcher, frame-graph registry, profiler table, libcurl pair |
| ACU-RE-0044 | [Enumerable tables: 901 DXBC shaders and three dense animation state enums](findings/ACU-RE-0044-enumerable-tables-dxbc-and-anim-states.md) | Six per-stage registration callees, 952 registrations, 901 DXBC (685 distinct, 4.9 MB), 51 code-pointer techniques; exit states 602/98/96 with contiguous ids; CSVs under `docs/references/` |
| ACU-RE-0045 | [Shader interface: the deferred renderer's material schema](findings/ACU-RE-0045-shader-interface-material-schema.md) | RDEF of 685 shaders: 145 cbuffers, 519 resources — frame/pass/instance buffers, G-buffer channels, BRDF LUT, SSAO, GI cells; two CSVs |
| ACU-RE-0046 | [Naming batch 2: world task graph, trigger validation, net decode, settings, UI, audio](findings/ACU-RE-0046-naming-batch2-world-and-services.md) | 8 names; W3 task-graph root + 2 registrars, W4 trigger validation, W14 net decoder + 267-key settings registry, W13 UI text table + CELP audio |
| ACU-RE-0047 | [Disposition pass: 21,465 function-pointer tables and the limits of mechanical naming](findings/ACU-RE-0047-disposition-pass-and-naming-limits.md) | 248,502 slots / 63,146 targets; 60,204 `fptr_table_member` + 33,105 `unreferenced_anonymous`; unknown 198,282 → 104,973; states why the rest cannot be named mechanically |
| ACU-RE-0048 | [Structural slot labels and the mechanical ceiling](findings/ACU-RE-0048-structural-slot-labels-and-the-mechanical-ceiling.md) | 60,204 `acu_fpt_<table>::virtual_0x<off>` labels (hypothesis); named 60,236 / 215,317 = 28.0 %; the remaining 155,081 and their cost |
| ACU-RE-0049 | [Naming batch 3: movement-context dispatchers, view task graph, embedded libraries](findings/ACU-RE-0049-naming-batch3-movement-contexts-and-libraries.md) | 20 names; 4 per-context animation dispatchers (parkour/ride/swim/ledge), view pass declarator, net protocol registry, `EResult::GetErrorName`, OpenSSL + libcurl + SQLite identified |
| ACU-RE-0050 | [Naming batch 4: the twelve frame-graph declarators and the exit-state stack routine](findings/ACU-RE-0050-naming-batch4-frame-graph-complete.md) | 13 names; frame graph complete (12 declarators by phase), 4 pop routines are one 95-byte body, per-context stack slots +0x50/58/60/70 |

Humanoid extension: [ACU-RE-0014](findings/ACU-RE-0014-humanoid-skeleton.md)
adds complete male/base payload reads and four modifier schemas; runtime solver
and skinning mapping remain unresolved.

Use `ACU-RE-0001` onward for implementation research. Findings should narrow
uncertainty, not just accumulate search dumps.

Skin audit: [ACU-RE-0015](findings/ACU-RE-0015-skin-palettes-bind-transform.md)
checks nineteen hardware palettes / 29,481 vertices and compares stored mesh
matrices to skeleton globals. 105/397 active bone entries match the male rig;
additive selection and runtime deformation remain unresolved.

Rig references: [ACU-RE-0016](findings/ACU-RE-0016-build-table-rig-references.md)
decodes ten selected BuildTables, identifies eleven skeleton links and the
specific 134-bone Arno head rig, and adds wrinkle modifier input decoding.
The pose-group storage now decodes as bounded raw i16 channels (no unpack/playback).

Controlled rig: [ACU-RE-0017](findings/ACU-RE-0017-composed-rig-skinning.md)
adds typed HingeVector/BallJoint/SpringBox inputs and composed diagnostic skinning.
All original weight slots are preserved; one active shoulder parent is unavailable.
Authored movement and inferred normal shading do not establish native parity.
110/116 active head bones match that rig; composition and deformation stay open.

Original navigation: [ACU-RE-0018](findings/ACU-RE-0018-animation-tracks.md)
decodes original tracks and the external skeleton root frame.
Directional selection: [ACU-RE-0019](findings/ACU-RE-0019-directional-navigation.md)
records original lateral roots, fixes the forward-only adapter and documents
the FH trajectory/steering and cloth reference boundaries.
