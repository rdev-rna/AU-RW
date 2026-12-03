# ACU-RE-0040 — Whole-binary census of ACU.exe 1.5.0: what the numbers actually are

Date 2026-10-25 / investigator: orchestrator agent (IDA MCP + local tooling) / related task: P0
(hand-off §6.1), issue #138 branch `acu-137-whole-map`
State: **observed** (all counts reproduced twice or cross-checked against an independent source;
the descriptor-registry entry count is explicitly unmeasured)

## Provenance

**Binary.** `C:\Program Files (x86)\Ubisoft\Ubisoft Game Launcher\games\Assassin's Creed Unity\ACU.exe`,
30,907,608 B, SHA-256 `748ABDC6456397FE7D8080F975F2A5ED3123BCE548E7BF1C68B23F47E8B27E40`
(re-hashed this session; matches the hand-off and ACU-RE-0031). Preferred image base
`0x140000000`; `image_size 0x7825000`. **Packed**: `.text` (RVA `0x1000`, vsize 48,658,351),
`.rdata` (`0x2e6a000`, 11,886,426), `.data` (`0x39c0000`, 25,950,824) and `.pdata`
(`0x527f000`, 3,163,956) all have `RawSize = 0`.

**Runtime image used for all byte-level reads.** `local/dump/ACU_dump.raw`, 125,980,672 B
`= 0x7825000 = image_size`, RVA == file offset, first 64 bytes zero (no PE header), internal
pointers carry the `0x140000000` preferred base.

**IDB.** `local/dump/ACU_dump_raw.i64`, md5 `d333718cc428c8dbf10c3fddf90c1947`, sha256
`4a6f7026a903368be405770be36470747254b3fd8aaba223f023ea80774e5c0d`, image base `0x0`, one
segment `0x0..0x7825000` with permissions `---`, IDA `9.3.26.0213` (idat.exe, IDAPython 3.14.6).

**Artefacts produced** (all under `local/`, gitignored): `symbols/functions.jsonl` (215,247 rows,
sha256 `29377E0A97B564FF188ECB7188ECCF91C5E5EA0C6B275A944D10C490BCEBF031`), `symbols/calls.jsonl`
(569,221 edges), `symbols/strings.jsonl` (90,641), `symbols/globals.jsonl` (91,977),
`symbols/import_stubs.jsonl` (3), `symbols/iat_slots.jsonl` (15), `symbols/pdata.jsonl`
(263,663), `symbols/pdata-summary.json`, `symbols/acu_symbols.sqlite`, `symbols/meta.json`.

**Exact commands.**

```powershell
# census (headless IDA, on a copy; the live IDB is never opened for writes by this pass)
Copy-Item local\dump\ACU_dump_raw.i64 E:\acu-census\ACU_census.i64 -Force
$env:ACU_CENSUS_OUT="E:\acu-census\out"; $env:ACU_CENSUS_LIMIT="0"
& "C:\Program Files\IDA Professional 9.3\idat.exe" -A -S"...\tools\symbols\census.py" `
    -L"E:\acu-census\census2.log" "E:\acu-census\ACU_census.i64"     # exit 0, 89.1 s
py -3 tools\symbols\pdata_inventory.py
py -3 tools\symbols\db.py --init
py -3 tools\symbols\ingest.py --dir local\symbols
py -3 tools\symbols\classify.py --db local\symbols\acu_symbols.sqlite --apply --force
py -3 tools\symbols\coverage.py --check ; py -3 tools\symbols\coverage.py --report
py -3 tools\symbols\type_ids.py counts ; py -3 tools\symbols\type_ids.py reconcile
```

**IDA session used for live queries**: `idb_open(prefer_headless)` → session `20ddf773`.

**Citation gate.** `tools/verify_cited_addresses.py` requires an MZ image, which the dump is not
and the on-disk exe is (packed). It was therefore run against a derived image: the reconstructed
PE (ACU-RE-0031) at `C:\Users\Administrator\acu-unity-re\dump\dump.exe`, SHA-256
`3723c9109aa4aaa0e0db26739b98e40be64252fbdba4d63739ba357cd466fc6d`, zero-padded from 125,979,136
to `SizeOfImage` 125,980,672 B. Result: 5 citations, 0 function entries, 1 guard-audit item —
`0x140000000` at line 21, which is the PE **preferred base** (a header field, not an address in
the image) and is expected to be "absent". The reconstruction differs from the dump only in the
header page, so byte guards resolve against identical code bytes.

## Result

### Observations

**O1 — The function count is not a fixed property of this IDB.** `survey_binary(minimal)` on the
live IDB reported `total_functions = 215,246`, `named_functions = 6,357`, `unnamed = 208,889`,
`total_strings = 90,641`, `base_address 0x0`, `image_size 0x7825000`, md5/sha256 as above. On a
saved copy, `get_func_qty()` returned **215,247** at open, after iteration, and at close. The
hand-off quotes 215,244. The IDB gains a function per open because auto-analysis was saved
incomplete and resumes. Within a run the list is stable; across runs it is not.

**O2 — The export is deterministic.** Two independent census runs on fresh copies produced
`functions.jsonl` with the same SHA-256 (`29377E0A…F031`), satisfying P0-2's "byte-identical on
re-export" oracle.

**O3 — The binary is effectively unnamed.** Of 215,247 functions: 208,890 `sub_*`, 6,349
`nullsub_*`, and **8** others (`__alloca_probe` ×2 and six chained `j_*_nullsub_*` thunks).
Zero game names. "named_functions = 6,357" from `survey_binary` is `nullsub_* + 8` and is not
evidence of recovered symbols.

**O4 — Bucket histogram (first pass, cheap features only).**

| bucket | count | % |
|---|---|---|
| `unknown` | 198,214 | 92.1 |
| `game` (candidate, string anchor) | 7,795 | 3.6 |
| `thunk` | 6,278 | 2.9 |
| `not_a_function` | 2,823 | 1.3 |
| `library:other` | 74 | 0.0 |
| `library:havok` | 60 | 0.0 |
| `import_stub` | 3 | 0.0 |

`compiler` / `crt` / `stl` are empty because their rules are name-based and only 8 real names
exist. Of the 198,214 `unknown`: 11,047 reference ≥1 string (458 reference ≥3), 24,289 have no
strings and no callees, 102,271 have no static callers, 20,062 are ≤8 B.

**O5 — 2,823 "functions" are misdecoded data.** A single instruction at ≤8 B that cannot execute
in 64-bit user mode: `retf` 2,669, `retfq` 146, `hlt` 7, `iret` 1. Evidence: census `mnem0`,
`n_insns = 1`, `first` bytes. This supplies the `not_a_function(reclassified)` term of §0's
identity.

**O6 — The 497-string discrepancy between 90,641 and 90,144 is an enumeration-option artefact.**
IDA's saved string list has 90,641 entries; the census initially enumerated 90,144 because
`idautils.Strings` defaults to `strtypes=[STRTYPE_C]`. Measured matrix on a pristine copy:
`[C] minlen5 7bit` → 90,144; `[C] minlen4` → 112,274; `[C,C_16] minlen5 7bit` → **90,641**;
`[C,C_16,C_32]` → 90,641 (no C_32 strings). The census now pins
`[STRTYPE_C, STRTYPE_C_16], minlen 5, only_7bit` and exports exactly 90,641. 21,197 strings have
≥1 xref; 69,444 are flagged `unreferenced` (a disposition, not a deadness claim).

**O7 — `.pdata` is readable from the dump and reconciles both totals exactly.** `.pdata` is
3,163,956 B = **263,663** `RUNTIME_FUNCTION` triples at RVA `0x527f000`; all 263,663 are non-zero
and 0 are invalid (begin < end, inside `.text`; unwind inside `.rdata`). Using the binary's own
`UNW_FLAG_CHAININFO` bit:

| `.pdata` class | count |
|---|---|
| begin == IDB start (plain) | 159,291 |
| begin == IDB start (chained) | 568 |
| chained fragment, no IDB start | 101,755 |
| **not chained, no IDB start** | **2,049** (1,983 outside any IDB function; 1,842 of those prologue-like) |
| invalid | 0 |
| **sum** | **263,663** ✓ |

| IDB class | count |
|---|---|
| has an unwind entry at its start | 159,859 |
| thunk, no unwind | 6,261 |
| no unwind, start inside a `.pdata` range | 1,617 |
| no unwind, frameless prologue | 47,148 |
| no unwind, has a frame prologue | 362 |
| **sum** | **215,247** ✓ |

**O8 — The IDB misses real functions (verified sample).** `.pdata` lists begin RVA `0x4880`;
`ida.analyze_function(0x4880)` returns *"No function at 0x4880"*; the bytes are
`48 89 5C 24 08 55 48 8D AC 24 90 FE FF FF 48 81 EC 70 02 00 00` =
`mov [rsp+8],rbx; push rbp; lea rbp,[rsp-0x170]; sub rsp,0x270`. 1,842 of the 1,983 are
prologue-like, so the IDB's 215,247 is a **lower bound**, not the function count.

**O9 — There is no import table, and x64 has no import stubs.** `get_import_module_qty() = 0`,
`get_entry_qty() = 0`. An independent byte scan finds 4,547 `FF 15`/`FF 25` sites; 711 slots hold
a pointer outside `0x140000000 + 0x7825000`, 1,192 hold an internal pointer, 1,990 hold 0. The
census resolves 560 functions calling through **15 distinct foreign slots**, plus 3 structural
`FF 25` stubs. IDA creates no xref to these slots in a headerless dump, so the ModRM RIP-relative
displacement is decoded from instruction bytes.

**O10 — The "descriptor table" model is wrong; `0x4e9c800` is a pointer, not a table.**
`qword_4E9C800` holds `0x144ea3810`, so the registry object is at **RVA `0x4ea3810`**
(`sub_1DF38D0` = `mov rax, cs:qword_4E9C800; retn`). `sub_1DE9B70` passes that base to
`sub_26EE7D0`, which keys on `*(u32*)(base+40)`; the value is `0x2ed0c5d7`, a tag with 203 aligned
occurrences in `.data`. **No dense static array of `{id,size}` records exists**: the `0x38` stride
in id adjacency belongs to unrelated arrays (longest `0x38` run = 122 copies of one id), and no
tagged record has an index id at ±4/8/12 bytes (0 of 203).

**O11 — Type-id three-way reconciliation.** `type_label` = **484** rows = 484 distinct
`resource.type_id` (1:1). Paris scan `summary.json` `types` = **134** (the hand-off's "122" is
stale). **134 ⊂ 484** exactly; 350 index ids never occur in the Paris scan. All **484** ids occur
in `.data` (4,444 aligned occurrences). The registry's entry count is `UNMEASURED` (O10).

### Inferences and alternatives

- **I1.** The function-count drift (215,244 → 215,246 → 215,247) is auto-analysis resuming from a
  non-final save, not a difference of definition: `survey_binary` skipped xref analysis past
  10,000 functions but its total is `get_func_qty()`. *Alternative:* two functions were deleted
  and three added between sessions; indistinguishable from the artifacts, and it does not change
  the conclusion that the number must be re-measured.
- **I2.** `retf`/`iret`/`hlt` single-instruction "functions" are data, not code: those opcodes are
  legal to *decode* but cannot be used in Windows user mode, and no compiler emits them at a
  function entry.
- **I3.** The 47,148 frameless functions legitimately need no unwind record (a function that
  neither saves a non-volatile register nor allocates stack needs no `UNWIND_INFO`, even if it
  makes calls). This is the expected explanation, not an anomaly.
- **I4.** The descriptor registry is built at startup from scattered static registrations; its
  entry count is a runtime property. *Alternative:* a static array exists but is not contiguous
  with the base object — not supported: all 484 ids are scattered over 1.9 MB of `.data`.

### Unknowns / incomplete coverage

- Descriptor-registry entry count (`UNMEASURED`; needs W1 record layout or a live probe).
- PE export count (`UNMEASURED`; needs the on-disk export directory — the dump has none).
- Import *names*: slot→module mapping needs a live session (P4-2); the dump gives pointers only.
- The 362 frame-prologue functions with no `.pdata` entry.
- The 1,617 IDB starts that fall inside a `.pdata` range (IDA boundary disagreement).
- Whether `nullsub_*` (6,349) is a real disposition class or padding; §7.4 has no bucket for it.

### Independent comparison / falsification tests

1. `.pdata` count 263,663 was derived independently of ACU-RE-0031 and matches it.
2. Function export determinism: identical SHA-256 on two runs from fresh copies (O2).
3. Import model: IDA-side count (560 functions / 15 slots) was cross-checked against an
   independent Python scan of the raw image (4,547 sites, 711 foreign) — same phenomenon, and the
   IDA side is deliberately the stricter ModRM decoder.
4. `.pdata`↔IDB delta sums to both totals exactly on both sides (O7) — the table is a
   decomposition, not a subset claim.
5. String count reproduced exactly (90,641) only after pinning options, which identifies the
   mechanism of the discrepancy rather than accepting either number.

### Reproduction steps

`docs/COVERAGE.md` §11 lists the exact command sequence. The IDB is opened **read-only by
contract**: the census runs on a copy, so the live IDB is the single writer's.

### Implementation implications and finding-linked constants

- The rewrite must not treat `215,244` (or any single number) as "the function count". The
  registry is the source of truth and `coverage.py --check` is the gate.
- `0x4e9c800` = **`qword` pointer**, value `0x144ea3810`; registry RVA **`0x4ea3810`**; tag at
  `+40` = `0x2ed0c5d7`. Any W1 work starts here, not at `0x4e9c800` as an array.
- Import calls are `FF 15` through slots holding pointers outside the module; the decoder rule
  (REX-aware, `ModRM 00 r 101`, `disp` relative to instruction end) is in
  `tools/symbols/census.py` and is reusable for any headerless AnvilNext dump.
- 2,823 functions are data (`not_a_function`); do not spend naming effort on them.
- The highest-value naming targets are the 458 unknown functions that reference ≥3 strings;
  the largest single targets are `sub_6ADE30` (58,043 B), `sub_B70EA0` (56,016 B) and
  `sub_1FE1120` (30,288 B, the `qword_4E9C800` consumer).
