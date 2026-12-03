# ACU-RE-0041 — The PE export surface: 12 named symbols and the `scimitar::GraphicLibFacade` cluster

Date 2026-10-25 / investigator: orchestrator agent (pe_surface.py + IDA MCP) / related task: P0-6,
first P1 names
State: **observed** (export table read byte-for-byte from the installed file; every function RVA
confirmed as an IDB function start; the vtable confirmed by a decompile that writes it)

## Provenance

**Binary.** `C:\Program Files (x86)\Ubisoft\Ubisoft Game Launcher\games\Assassin's Creed Unity\ACU.exe`,
30,907,608 B, SHA-256 `748ABDC6456397FE7D8080F975F2A5ED3123BCE548E7BF1C68B23F47E8B27E40`.
PE at file offset `0x198`, machine `0x8664`, 10 sections, optional magic `0x20b`, 16 data
directories.

**Why the on-disk file is the right source.** The runtime dump has no PE header (first 64 bytes
zero), so IDA reports 0 imports / 0 entry points. The packed file still carries its headers and
directories. Its four code/data sections are virtual-only (`RawSize = 0`), but the export and
import directories live in `.UBX1`/headers, which *are* file-backed:

| directory | RVA | size | file-backed |
|---|---|---|---|
| export | `0x7549148` | 3,601 | yes |
| import | `0x633e450` | 620 | yes |
| iat | `0x633c000` | 544 (68 slots) | yes |
| exception (`.pdata`) | `0x527f000` | 3,163,956 | **no** (read from the dump, ACU-RE-0040) |
| delay_import | `0x39bb220` | 64 | no |

**Tool.** `tools/symbols/pe_surface.py` (pure CPython, no IDA), `tools/symbols/names_exports.py`.
IDA session `20ddf773` for function-start confirmation, rename and decompile.

**Exact commands.**

```powershell
py -3 tools\symbols\pe_surface.py            # section/directory map, exports, imports
py -3 tools\symbols\pe_surface.py --json     # machine-readable
py -3 tools\symbols\names_exports.py         # registry rows + local\symbols\rename-batch.txt
# then, via MCP: rename(dry_run=true) -> 12/12 ok -> rename -> force_recompile(12) -> idb_save
```

## Result

### Observations

**O1 — The exe exports 13 functions / 13 names, of which 12 carry a real RVA.** The export DLL
name is **`scimitar_engine_win64_f.exe`** — the engine codename is in the binary's own export
directory. Entries, in ordinal order:

| ord | RVA | name |
|---|---|---|
| 1 | `0x1cba330` | `??0GraphicLibFacade@scimitar@@QEAA@AEBV01@@Z` (copy ctor) |
| 2 | `0x1cba330` | `??0GraphicLibFacade@scimitar@@QEAA@XZ` (default ctor) — **ICF-folded** onto ord 1 |
| 3 | `0x1cbbe40` | `??1GraphicLibFacade@scimitar@@UEAA@XZ` (virtual dtor) |
| 4 | `0x1b5850` | `??4GraphicLibFacade@scimitar@@QEAAAEAV01@AEBV01@@Z` (operator=) |
| 5 | `0x30188b0` | `??_7GraphicLibFacade@scimitar@@6B@` — **the vftable** (`.rdata`, not a function) |
| 6 | `0x2131864` | `GetBP` |
| 7 | `0x5b20` | `GetDataBufferSize` |
| 8 | `0x2131860` | `GetSP` |
| 9 | `0x5b30` | `InitBufferSynchro` |
| 10 | `0x2321720` | `InstantiateGraphicLibFacade` |
| 11 | `0x5b60` | `ReadData` |
| 12 | `0x5c80` | `WriteData` |
| 13 | `0x0` | name pointer decodes into packed bytes — not a symbol |

The 13th entry has `AddressOfFunctions[12] = 0` and a name RVA that resolves into `.UBX1`
ciphertext. It is recorded as *absent*, not guessed.

**O2 — Every function RVA is an IDB function start, and none was named before.** All 11 distinct
function RVAs are function starts in the census (so the export table costs no boundary work), and
none had a name. `GetSP` is 4 bytes and decompiles to `return &retaddr` (`mov rax, rsp`); `GetBP`
is 4 bytes and returns `rbp`. The pair is literal stack/base-pointer accessors on the buffer
synchronisation facade.

**O3 — The vftable is confirmed by the export symbol and by a decompile that writes it.**
`??_7GraphicLibFacade@scimitar@@6B@` is at `0x30188b0`, and `sub_1CBC660` stores `&unk_30188B0`
into the object at `0x1cbc6c0`. Slots read from the image: `+0x00 -> 0x1cbc660`,
`+0x08 -> 0x28f566c`, `+0x10 -> 0x28f566c`, then a null.

**Correction (ACU-RE-0042).** An earlier draft called the qword at `vf-8` (`0x1408085e0`) an
"RTTI/COL pointer". It is not: RVA `0x8085e0` is inside `.text`, and a Complete Object Locator
always lives in `.rdata`. It is the preceding table's last slot. **RTTI is absent for engine
classes**, as the hand-off §10.6 states, and the registry evidence has been corrected.
Independently, ACU-RE-0042 O4 shows that in this binary vtables are packed back-to-back with no
terminator, so "then a null" is consistent with a 3-slot class but is not itself proof of the end.

**O4 — Slot 0 is the MSVC deleting destructor.** `sub_1CBC660` tests `flags & 2`, walks back
`*(int*)(this-8)` elements restoring the vftable, calls `sub_28F6958` when deleting, and returns
`this-1` / `this`. That is the scalar-deleting-destructor ABI pattern, so the slot is named by role
(`virtual_0x00`), not by an invented mangled symbol.

**O5 — Slots 1 and 2 are fold-identical.** `+0x08` and `+0x10` both point at `0x28f566c`, so the
class has two virtual methods with one implementation (ICF). The function is named
`virtual_0x08`; `+0x10` is recorded as an alias on the symbol row.

**O6 — Import surface, measured from the PE.** 30 `IMAGE_IMPORT_DESCRIPTOR`s across 30 DLL names
(`KERNEL32.dll` appears three times), ~35 imported functions total, and an IAT directory of 544 B
(68 slots). Modules include `d3d11.dll`, `dxgi.dll`, `d3d9.dll`, `D3DCOMPILER_43.dll`,
`GFSDK_SSAO.win64.dll`, `GFSDK_ShadowLib.win64.dll`, `bink2w64.dll`, `XINPUT1_3.dll`,
`DINPUT8.dll`, `HID.DLL`, `uplay_r1_loader64.dll`. ~35 imports is far below what an AnvilNext
title uses, which is consistent with the packer resolving the rest at runtime.

**O7 — 12 functions are now named, and nothing else changed.** The rename batch was dry-run first
(12/12 ok), applied, then `force_recompile`d (12/12). A fresh census on a saved copy differs from
the previous export in exactly **12 rows** and only in the `name` field; all counts are identical
(215,247 functions, 569,221 edges, 90,641 strings, 91,977 globals). New `functions.jsonl` SHA-256:
`DF75BCE71EFED26E1344891530A190C97B9F494BF9351DA96EF12DFA74531883`.

### Inferences and alternatives

- **I1.** `GraphicLibFacade` is the renderer-facing facade of the engine, not a world object: its
  exports are buffer read/write/synchronisation and a factory (`InstantiateGraphicLibFacade`), and
  its vtable has one deleting destructor plus two folded methods. *Alternative:* it could be an
  abstract interface implemented per-API (D3D11/D3D9 are both imported); the two folded virtuals
  and the absence of backend code in the cluster argue against it, and one live call would settle
  it.
- **I2.** The exported destructor at `0x1cbbe40` is an 11-byte, `lea`-first function while the
  deleting destructor calls `sub_28F6958` directly; `0x1cbbe40` is therefore probably a thunk or a
  second-stage dtor. Unresolved, and recorded as such.
- **I3.** The 13th export entry is either anti-dump padding or a name whose RVA was rewritten by
  the packer. It is not evidence of a 13th export.

### Unknowns / incomplete coverage

- Whether `GraphicLibFacade` is the sole renderer facade; the class's two virtual methods are
  undecompiled beyond size (51 B, one call to `sub_5A0A5D8`).
- The relationship between the exported `??1` (`0x1cbbe40`) and the destructor called by slot 0.
- The 35-import count is a lower bound on the *static* import table; the runtime IAT resolved by
  the packer is not visible without a live probe (ACU-RE-0040 §6).
- Export ordinals for the vftable's two virtuals: the ABI order is known, the semantics are not.

### Independent comparison / falsification tests

1. The export directory was parsed independently of IDA; each function RVA was then confirmed
   against the census (11/11), and one (`GetSP`) was decompiled to check the name makes sense.
2. The vftable was read from the image and cross-checked against a decompile that writes it — two
   independent sources, hence `corroborated` rather than `observed` on that row.
3. Re-export diff: exactly 12 rows changed (O7), so the rename touched nothing but names.

### Reproduction steps

`py -3 tools/symbols/pe_surface.py` prints the section/directory map and the export/import tables.
`py -3 tools/symbols/names_exports.py` writes the registry rows and emits
`local/symbols/rename-batch.txt`. The batch is applied through the MCP `rename` tool (dry-run
first), then `force_recompile`, then `idb_save`.

### Implementation implications and finding-linked constants

- `scimitar_engine_win64_f.exe` is the export DLL name: the engine's own spelling, usable as the
  namespace root instead of the project-invented "Anvil".
- The renderer facade surface is `GetSP` `0x2131860`, `GetBP` `0x2131864`, `GetDataBufferSize`
  `0x5b20`, `InitBufferSynchro` `0x5b30`, `ReadData` `0x5b60`, `WriteData` `0x5c80`,
  `InstantiateGraphicLibFacade` `0x2321720`; vftable `0x30188b0` (3 slots).
- D3D11 + D3DCOMPILER_43 are both imported, so shader compilation is runtime, not offline — W7
  must look for a compiler call path, not only stored bytecode.
- Naming grammar note: the two folded ctors share one address, so the registry keeps one
  `scimitar::GraphicLibFacade::GraphicLibFacade` row with both mangled spellings in evidence; IDA
  holds the default-ctor mangled name.
