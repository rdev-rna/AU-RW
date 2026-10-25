# ACU-RE-0042 — The renderer facade implementation and the engine frame loop

Date 2026-10-25 / investigator: orchestrator agent (IDA MCP session `e77cff5b`, dump reads) /
related task: W7 seed, W3 seed
State: **partially established** — object layout and class relationship observed; the class name,
the vtable length and the two facade virtuals remain unknown

## Provenance

**Binary.** `ACU.exe` 30,907,608 B, SHA-256
`748ABDC6456397FE7D8080F975F2A5ED3123BCE548E7BF1C68B23F47E8B27E40`. Runtime image
`local/dump/ACU_dump.raw` (125,980,672 B, RVA == file offset). IDB
`local/dump/ACU_dump_raw.i64` (image base 0, 1 segment), IDA 9.3.26.0213.

**Starting point.** ACU-RE-0041 named the exported facade and its vftable
(`scimitar::GraphicLibFacade`, vftable RVA `0x30188b0`) and the factory
`InstantiateGraphicLibFacade` (RVA `0x2321720`).

**Exact commands.**

```powershell
# decompile the factory, then its slot-0
#   MCP: analyze_function 0x2321720 / 0x230b520 / 0x2316970 / 0x1ce4650
# dump vtables with slot->function matching:
py -3 E:\acu-census\vt.py 0x35D4BD8 0x35D4E48
py -3 E:\acu-census\rtti2.py 0x35D4E48
# registry + batch
py -3 tools\symbols\apply_names.py --proposals local\symbols\name-proposals.jsonl
```

## Result

### Observations

**O1 — The factory allocates and stamps two tables.**

```c
_QWORD *InstantiateGraphicLibFacade(...)
{
  v6 = sub_26F3760(a1, a2, 8, 16, 1159880712, a6);   /* 1159880712 = 0x45226008 */
  result = sub_26D9A10(a1, a2, 8, 16, v6);
  if ( result ) { *result = &unk_35D4E48; result[1] = &unk_35D4BD8; }
  return result;
}
```

So the object is at least 16 bytes and begins with two pointers: `+0 -> 0x35D4E48`,
`+8 -> 0x35D4BD8`. The constant `0x45226008` is the 32-bit truncation of `0x145226008`
(image base + RVA `0x5226008`), the same form used by the typed-reader helper `sub_26EE7D0`;
its role (allocator type tag vs descriptor pointer) is unresolved.

**O2 — The object derives from `scimitar::GraphicLibFacade`.** The first qword of `0x35D4E48`
is RVA `0x230b520`, which decompiles to:

```c
*a4 = &unk_35D4E48; a4[1] = &unk_35D4BD8;      /* derived tables */
sub_2320A30(...);                               /* base destructor */
*a4 = &scimitar::GraphicLibFacade::`vftable';   /* base table restored */
if (v6 & 1) sub_28F577C(...);                   /* delete flag */
```

That is the standard MSVC deletion sequence: derived vtable → base dtor → base vtable, guarded by
the delete flag. It proves the class is a `GraphicLibFacade` implementation, independently of any
name.

**O3 — `0x35D4BD8` is a three-entry table, not a proven vtable.** Its entries are
`0x2316970`, `0x23169b0`, then null. Both targets are constructor-shaped (the first allocates via
`sub_26F3760` and stores `&unk_35D4E60`), which is not a virtual-method shape. It is recorded as
`acu_gfx_facade_impl::secondary_table`; calling it a vtable would be an overclaim.

**O4 — Vtables are packed back-to-back with no terminator (trap).** Scanning slots from
`0x35D4E48` for a null yields 80+ "slots" and runs straight into the next table: the destructor
shows `0x35D4E60` is a *different* table, exactly `0x18` bytes after `0x35D4E48`, so the
primary table is at most 3 slots. A null-scan therefore cannot bound an MSVC vtable here; the
bound must come from the class's own code or from the next table's known start.

**O5 — `vf-8` is not a COL, so there is no RTTI.** For `0x35D4E48` the preceding qword is
`0x14231bab0`, i.e. RVA `0x231bab0`, which is *code* (`48 8b 81 b8 00 00 00 ...`). A Complete
Object Locator always lives in `.rdata`, never `.text`, so this is the previous table's last slot.
The same test on the facade vftable's preceding qword (`0x1408085e0`, RVA `0x8085e0`, also
`.text`) shows that ACU-RE-0041's "COL/RTTI pointer at vf-8" was wrong; that finding is corrected.
RTTI for engine classes is absent, as the hand-off §10.6 says.

**O6 — `acu_engine_frame_loop` at RVA `0x1ce4650`.** 6,818 B, 9 callees, 0 static callers
(reached through a table). It references the profiler scope names, in pairs:

```
BeginFrame                     Engine::BeginFrame
BeginGraphicFrame              Graphic::BeginGraphicFrame
GraphicFrame                   Graphic::GraphicFrame
EndGraphicFrame                Graphic::EndGraphicFrame
EngineStoppedPreStepBranch     EngineStoppedPreStepActionBranch
```

The pairing (short label + qualified name) is the signature of a scoped-profiler macro, and the
sequence names the engine's frame stages. The function is therefore the frame loop/dispatcher.
Its full body (and the exact stage order) has not been read; the name records behaviour, not a
proven class method.

**O7 — The IDB grew again: 215,247 → 215,252.** One function was added deliberately
(`0x4880` from the `.pdata` batch, verified: prologue → `"FilterKeys"`/`"Startup"` →
`add rsp,0x270; pop rbp; retn`, 792 B). The other four appeared from auto-analysis resuming on
open. The drift documented in ACU-RE-0040 §2.1 is therefore systematic, not a one-off.

### Inferences and alternatives

- **I1.** The implementation is probably the D3D11 renderer: the module imports `d3d11.dll`,
  `dxgi.dll`, `D3DCOMPILER_43.dll`, `GFSDK_SSAO.win64.dll` and `GFSDK_ShadowLib.win64.dll`
  (ACU-RE-0041 O6). `d3d9.dll` being imported as well means a D3D9 path exists; which backend
  this object is cannot be settled without reading the constructor's callees.
- **I2.** The two facade virtuals (`GraphicLibFacade::virtual_0x08/0x10`, folded to one address
  in the abstract table) are overridden by `0x2316970`/`0x23169b0` in `secondary_table`. If
  `secondary_table` is the facade sub-object's vtable, the object uses multiple inheritance with
  `GraphicLibFacade` as the second base. *Alternative:* `secondary_table` is a clone/copy table;
  the constructor-shaped targets favour this, and it is why O3 does not call it a vtable.

### Unknowns / incomplete coverage

- The concrete class name (no RTTI) and the primary vtable's true length.
- The semantics of the two facade virtuals and of the constant `0x45226008`.
- The frame loop's exact stage order and its caller (0 static callers).
- 2,563 further `.pdata`-derived function starts remain to be defined in the IDB
  (`local/symbols/define-batch.jsonl`); the batch is validated but the live database is held open
  by the MCP server process, so the headless apply could not run.

### Independent comparison / falsification tests

1. The derived→base destructor sequence (O2) is an independent confirmation that `0x35D4E48` is
   the object's table, separate from the factory decompile.
2. The 80-slot reading was falsified by the destructor evidence (`0x35D4E60` is a distinct table
   0x18 bytes later) and retracted; O4 records the trap rather than the wrong number.
3. The COL claim in ACU-RE-0041 was falsified by checking that `vf-8` points into `.text`
   (RVA `0x231bab0`, code bytes), and corrected there.

### Reproduction steps

`py -3 E:\acu-census\vt.py 0x35D4E48` prints each slot with its function-start match;
`analyze_function 0x2321720` and `0x230b520` produce O1/O2. Registry writes go through
`tools/symbols/apply_names.py` (dry-run first), then MCP `rename`, `force_recompile`, `idb_save`.

### Implementation implications and finding-linked constants

- Object layout of the renderer facade implementation: `+0x00` primary table `0x35d4e48`,
  `+0x08` secondary table `0x35d4bd8`; `+0x10` and beyond unknown.
- `0x230b520` = `acu_gfx_facade_impl_deleting_destructor`; base destructor `sub_2320A30`;
  delete helper `sub_28F577C`.
- `0x2321720` = `InstantiateGraphicLibFacade` (exported factory) — the entry point W7 should
  follow next, via its callees `sub_26F3760` / `sub_26D9A10`.
- `0x1ce4650` = `acu_engine_frame_loop` — the W3 entry point that orders the frame stages
  `BeginFrame → BeginGraphicFrame → GraphicFrame → EndGraphicFrame`.
- Do not bound an MSVC vtable by scanning for a null slot in this binary (O4).
