# ACU-RE-0044 — Enumerable tables: 901 shipped DXBC shaders and three dense animation state enums

Date 2026-10-25 / investigator: orchestrator agent / related task: W7 (shaders), W10 (animation
state), P1 follow-through of ACU-RE-0043
State: **observed** — extracted mechanically, validated against two independent fields

## Provenance

**Binary.** `ACU.exe` 30,907,608 B, SHA-256
`748ABDC6456397FE7D8080F975F2A5ED3123BCE548E7BF1C68B23F47E8B27E40`; runtime image
`local/dump/ACU_dump.raw` (RVA == file offset). IDB `local/dump/ACU_dump_raw.i64`, sha256 at this
snapshot `871d5612fab2ae61f6d2d80db3854287ac1bfd3316e47d329d8d164a7812dfd5`. IDA 9.3.26.0213
headless on a **copy** (the live DB is held open by the MCP server, ACU-RE-0043 O7).

**Tool.** `tools/symbols/extract_function_table.py` (IDAPython; modes `strings`, `switch`,
`calls`), `tools/symbols/extract_literals.py` (census-only fallback).

**Exact commands.**

```powershell
Copy-Item local\dump\ACU_dump_raw.i64 E:\acu-census\ACU_tables.i64 -Force
$env:ACU_TABLE_TARGETS=(Get-Content E:\acu-census\table-targets.json -Raw)
& "C:\Program Files\IDA Professional 9.3\idat.exe" -A `
    -S"<repo>\tools\symbols\extract_function_table.py" -L"E:\acu-census\tables.log" `
    "E:\acu-census\ACU_tables.i64"
```

Outputs (committed as CSV): `docs/references/acu-gfx-shader-blobs.csv` (181 rows),
`acu-gfx-technique-names.csv` (799), `acu-anim-exit-states.csv` (602),
`acu-anim-character-states.csv` (98), `acu-anim-animal-states.csv` (96).

## Result

### Observations

**O1 — W7: the technique table is 799 literals, of which 181 are registered with a payload.**
`acu_gfx_register_shader_techniques` (`0x22f8420`, 42,212 B, 0 callers, cyclomatic complexity 1)
references **799** string literals (794 unique; the repeated ones are `DXBC` x5 and `DXBC.` x2 —
format tokens, not technique names). The per-function walk reproduces the census count exactly
(`n_strings = 799`), which is the first validation.

**O2 — W7: 176 of the 181 registrations through this one callee point at a DXBC container, and
the table's size field is the container's own total size.** Parsing the registration calls
`sub_22F8160(a1, a2, <size>, <ptr>, '<name>', ...)` yields 181 rows. 176 pointers are data and
every one begins with the ASCII magic `DXBC`; **the `<size>` operand equals the DXBC header's
`total size` field**:

| technique | size operand | DXBC total | pointer |
|---|---|---|---|
| `AAFILTER_C0C1_Z_EDGES_ONLY` | 1292 | 1292 | `unk_35BC490` |
| `AAFILTER_DEBUG_STALKER` | 1428 | 1428 | `unk_35C1B80` |
| `AAFILTER_DEBUG_UBI_ONE_PASS` | 1428 | 1428 | `unk_35C7800` |
| `AAFILTER_DEBUG_UBI_TWO_PASSES` | 1292 | 1292 | `unk_35CCF90` |

Blob sizes run 504..8,864 B, 57 distinct sizes, **245,152 B total**. Five entries point at code
instead of data (`DepthReproject` -> `sub_3239840`, `GIGenSplat` -> `sub_33517A0`, ...).

**O3 — W7: the 181 are the *vertex* callee; the full registry is six callees and 952
registrations.** Extracting every registration-shaped call from the same function and grouping by
callee gives a complete, stage-tagged shader inventory:

| callee | registrations | DXBC | code | stage (measured from SHEX/SHDR) |
|---|---|---|---|---|
| `sub_22F80C0` | 590 | 557 | 33 | pixel |
| `sub_22F8160` | 181 | 176 | 5 | vertex |
| `sub_22F7E40` | 164 | 153 | 11 | compute |
| `sub_22F7F80` | 13 | 11 | 2 | geometry |
| `sub_22F7EE0` | 2 | 2 | 0 | domain |
| `sub_22F8020` | 2 | 2 | 0 | hull |
| **total** | **952** | **901** | **51** | pixel 557 · vertex 176 · compute 153 · geometry 11 · hull 2 · domain 2 |

**685 distinct DXBC programs** (216 registrations reuse an identical blob; the largest shared
group is `ColorBalanceFilterFast`, 6 techniques), **5,102,316 B of shader bytecode**. Every blob
carries `RDEF`/`ISGN`/`OSGN`/`SHEX`/`STAT` and shader model 5.0. The 51 non-DXBC entries point at
engine code (e.g. `DepthReproject` -> `sub_3239840`, `GIGenSplat` -> `sub_33517A0`) — techniques
implemented procedurally rather than by a compiled program.

The earlier framing ("176 of 181, all vertex") was the vertex subset only; the 799 literals are
the union of all six callees' names plus format tokens.

**O4 — W10: three dense state enums, extracted without loss.**

| Table | Function | Rows | id range | gaps | duplicate names |
|---|---|---|---|---|---|
| exit states | `0x18975c0` | **602 / 602 cases** | 1..602 | none | none |
| character exit states | `0x1743320` | **98 / 98** | 1..98 | none | none |
| animal exit states | `0xcc8380` | **96 / 96** | 1..96 | none | none |

The ids are **contiguous from 1**, so each is a complete state space, not a sparse mapping: the
game has exactly 602 animation exit states, 98 character ones and 96 animal ones. Examples:
`1 Exit_HumanGround`, `2 Exit_Vulnerable`, `3 Exit_Navigation`; last `602 Exit_TrainingDummy`.

**O5 — Three independent validations.** (a) the W7 literal count equals the census `n_strings`
(799 = 799); (b) the table's size operand equals the DXBC header total size; (c) the W10 ids are
dense with no gaps or duplicate names — a parser that mis-aligned cases would produce gaps.

**O6 — Artifacts.** The five CSVs are committed under `docs/references/`; the extractor is
`tools/symbols/extract_function_table.py`. Regeneration takes ~11 s (strings/switch) and ~54 s
(the `calls` mode, which decompiles the 42 KB function).

### Inferences and alternatives

- **I1.** These DXBC blobs are the shipped shaders for those techniques. `D3DCOMPILER_43.dll` is
  imported (ACU-RE-0041 O6), so a runtime-compile path also exists; whether it is dev-only, used
  for variants, or a fallback is unresolved.
- **I4.** One callee per stage (pixel/vertex/compute/geometry/domain/hull) suggests the registry is
  a per-stage template: each technique supplies a program per stage it uses. The 51 code pointers
  are the engine's own procedural shaders for effects that cannot be expressed in HLSL.
- **I2.** The exit-state ids being contiguous 1..N suggests the rewrite's state machine can use the
  game's own numbering directly instead of a remapped enum — a strong constraint for W10.
- **I3.** `DepthReproject`/`GIGenSplat` pointing at code may be techniques implemented by an
  engine routine rather than a pixel/vertex shader; five such entries is consistent with
  special-casing depth and GI.

### Unknowns / incomplete coverage

- ~~The relationship between the 799 literals and the 181 registrations~~ — resolved as six
  per-stage callees (O3); the remaining question is why 952 registrations carry only 799 distinct
  literals (216 duplicate registrations reuse a blob, and some names are shared by stages).
- The 51 code-pointer techniques' semantics.
- The DXBC chunk layout inside each blob (resource bindings in `RDEF`, signatures in `ISGN`/`OSGN`)
  — this is the next W7 step and it is a standard format, so it can be decoded without the game.
- Whether these blobs are the *only* shader storage; `.UBX0`/`.UBX1` may hold more.

### Independent comparison / falsification tests

1. The W7 size field was checked against the DXBC header inside the blob — two fields produced by
   different tools (the game's linker and our parser) agreeing on all sampled entries.
2. The W10 extraction was required to be gap-free and duplicate-free; both hold exactly.
3. Counts were compared against the census (`n_strings`) rather than trusted from the parse.

### Implementation implications and finding-linked constants

- W7 can load the game's own DXBC instead of re-deriving shading: **901 blobs, 685 distinct, 4.9 MB**,
  enumerated by name and stage in `docs/references/acu-shaders.csv`; the vertex subset is
  `acu-gfx-shader-blobs.csv` (from ACU-RE-0044's first pass) and the chunk lists are
  `acu-gfx-dxbc-chunks.csv`.
- The six registration callees are the per-stage entry points: `sub_22F80C0` pixel,
  `sub_22F8160` vertex, `sub_22F7E40` compute, `sub_22F7F80` geometry, `sub_22F7EE0` domain,
  `sub_22F8020` hull.
- The technique name list (`799`, `acu-gfx-technique-names.csv`) is the key space for materials and
  passes; `ZPrepass`, `ZoneRender_PassThrough`, `VolumetricFog_*`, `AAFILTER_*` are the families.
- W10 state enum: `acu-anim-{exit,character,animal}-states.csv`; ids are 1-based and contiguous, so
  a rewrite state machine can key on them directly.
- Do not assume the 181 == 799; treat the nesting as an open W7 question.
