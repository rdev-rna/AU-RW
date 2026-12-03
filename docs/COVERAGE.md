# Coverage ledger — whole-binary RE of ACU.exe 1.5.0

Generated 2026-10-25 (rev 2: P0-6 exports measured, `type_id` table populated, 12 symbols
named) from the artefacts named under each section. **Every number here is a counting claim with
a command that reproduces it.** Numbers that are not measured are marked `UNMEASURED` with the
reason; they are never estimated.

Programme definitions: [`HANDOFF-FULL-RE.md`](HANDOFF-FULL-RE.md) §0 (equations), §6.1 (P0),
§7.4 (buckets). The finding that records this pass is
[ACU-RE-0040](findings/ACU-RE-0040-whole-binary-census-p0.md).

---

## 0. Snapshot (authoritative numbers)

Every other section elaborates these. A snapshot is a *(DB, export)* pair; **counts are only valid
for the DB sha256 shown**, because IDA's analysis adds functions between saves (ACU-RE-0043 O7).
Two exports from one saved DB are byte-identical, so a difference always means the DB changed.

| Item | Value |
|---|---|
| Snapshot | 2026-10-26, ACU-RE-0054 naming batch 8 applied |
| IDB (census input copy `E:\acu-census\ACU_census.i64`) sha256 | `5736b0d708393414977106fb4abdf8265c3288277a391b1c322dfc57fdf26b38` (md5 `ad8f33cbc35390aff07ab547c1f2e51e`, 1,028,474,155 B) |
| `functions.jsonl` sha256 | `aa0b9dcfcc6c5df65a4a9356a78cee9ce2d99cb4a6e309972d6b64ccefdddaea` |
| functions | **215382** |
| …unknown | **105035** |
| …named | **66600** — 126 semantic + 60208 structural + 6266 thunk labels |
| strings | 90,641 (21,197 with an xref) |
| type ids | 484 |
| globals | 91,977 |
| `.pdata` entries | 263,663 (1,982 starts still missing from the IDB) |

Drift history: 215,244 (hand-off) → 215,246 → 215,247 → 215,252 → 215,312 → 215,317 → 215,343 → 215358 → 215377 → 215381 → **215382**. The jumps are
re-analysis, one of them triggered by the `.pdata` define of `0x4880`; the 215377 → 215381 step is
auto-analysis on save with no deliberate edit (ACU-RE-0053 O14), and 215381 → 215382 is the same
effect on the batch-8 save (ACU-RE-0054 O9).

---

## 1. Target identity

| Item | Value |
|---|---|
| `ACU.exe` on disk | 30,907,608 B, SHA-256 `748ABDC6456397FE7D8080F975F2A5ED3123BCE548E7BF1C68B23F47E8B27E40` (re-hashed 2026-10-25, matches the hand-off) |
| On-disk exe layout | **packed**: `.text`/`.rdata`/`.data`/`.pdata` have `RawSize = 0`; the section table survives. `.pdata` virtual size **3,163,956 B at RVA `0x527f000`**; `.UBX1` holds the only large raw payload (30,336,000 B at RVA `0x56ab000`) |
| Runtime dump | `local/dump/ACU_dump.raw`, 125,980,672 B = `image_size 0x7825000`, PE headers **zeroed** (first 64 B are `00`), RVA == file offset, internal pointers are `0x140000000`-based |
| IDB | recorded values are the **census input copy** `E:\acu-census\ACU_census.i64`, md5 `ad8f33cbc35390aff07ab547c1f2e51e`, sha256 `5736b0d708393414977106fb4abdf8265c3288277a391b1c322dfc57fdf26b38`, 1,028,474,155 B (re-hashed 2026-10-26, ACU-RE-0054); the live `local/dump/ACU_dump_raw.i64` is re-saved by the MCP session, so its current hash is informational only. Image base `0x0`, **1 segment** `0x0..0x7825000`, permissions `---` (no execute flag) |
| Tool | IDA Professional 9.3.26.0213 headless (`idat.exe`), IDAPython 3.14.6; registry on CPython 3.14.6 (`py -3`) |

Consequences that shape every number below:

1. `get_import_module_qty() = 0`, `get_entry_qty() = 0`, `library_functions = 0`: a headerless
   dump cannot carry an import directory or an entry point. Imports are recovered structurally
   (§6), never from IDA metadata.
2. The one segment has **no execute permission**, so IDA's broad instruction scans
   (`insn_query` with a bare range) return `No executable segments found`. Function-scoped
   queries and `FuncItems` work normally.

---

## 2. Functions (P0-2)

| Item | Value |
|---|---|
| `get_func_qty()` at open / iterated / at close | **215382 / 215382 / 215382** (snapshot §0) |
| `functions.jsonl` rows | 215382 |
| `functions.jsonl` SHA-256 | `29377E0A97B564FF188ECB7188ECCF91C5E5EA0C6B275A944D10C490BCEBF031` — **byte-identical across two independent runs** on fresh copies (determinism oracle). After the ACU-RE-0041 renames the export is `DF75BCE71EFED26E1344891530A190C97B9F494BF9351DA96EF12DFA74531883`; it differs from the pre-rename file in exactly 12 rows, all in the `name` field. Current post-batch-8 export: `AA0B9DCFCC6C5DF65A4A9356A78CEE9CE2D99CB4A6E309972D6B64CCEFDDDAEA` (post-batch-7 was `5DD05F7F7572E05A6341BFD21F19BAE048F9812AAFF295F397481D8E6DDCE817`) |
| Call edges (`calls.jsonl`, unique `from→to`) | 569,221 (719 self-edges) |
| Defined function bytes | 43,644,957 of `.text` 48,658,351 (89.7 %) |
| Median function size | 96 B |
| IDA thunk flag | 6,274 |
| IDA tail/chunk flag | 0 |
| IDA library flag | 0 |

### 2.1 The count is not stable — do not quote one number

| Source | Count |
|---|---|
| Hand-off `HANDOFF-FULL-RE.md` (as written) | 215,244 |
| `survey_binary(minimal)` on the live IDB, 2026-10-25 16:26 | 215,246 |
| `get_func_qty()` on a saved copy, 16:40 | 215,247 |
| after the ACU-RE-0041/0042 renames + one `.pdata` define, 18:00 | 215,252 (one deliberate define + four from auto-analysis resuming) |
| after the ACU-RE-0043 naming batch, 18:15 | 215,312 (the define's follow-on analysis) |
| after the ACU-RE-0046 naming batch, 19:16 | 215,317 |
| after the ACU-RE-0047..0053 passes (dispositions, slot labels, batches 4-7) | 215,381 (ACU-RE-0053 O12) |
| after the ACU-RE-0054 naming batch 8 | **215,382** (current snapshot) |

The IDB gains functions between saves: auto-analysis was saved incomplete, resumes on open, and a
define can trigger more discovery. Both the hand-off and `survey_binary` are therefore quoting a
moving target. The authoritative figure is the one in **§0** for the snapshot's DB sha256
(`5736b0d7…` → 215,382), and it must be re-measured (not assumed) after any re-analysis. A
re-export from the *same* saved DB is byte-identical (ACU-RE-0043 O7), so a count difference
always means the DB changed. The `.pdata` cross-check in §5 is what makes the number meaningful:
it bounds how many real function starts the IDB *misses*.

### 2.2 Naming state

| Class | Count |
|---|---|
| unnamed (`sub_*` / `nullsub_*` / other, no registry name) | **148,782** |
| . of the above, with an IDA `nullsub_*` name | 6,349 |
| **Semantic names** (ACU-RE-0041..0054) | **126** |
| **Structural slot labels** (`acu_fpt_<table>::virtual_0x<off>`, ACU-RE-0048) | **60208** |
| of which other names (`__alloca_probe` x2, six chained `j_*_nullsub_*` thunks) — already included in the semantic count | 8 |

Batch 6 ([ACU-RE-0052](findings/ACU-RE-0052-naming-batch6-club-ui-online-content-and-havok-reflection.md))
contributes **14** of the 96 semantic names — 7 `corroborated`, 7 `observed`, 0 `hypothesis` — and
adds no structural or thunk label, so named grew 66,556 → **66,570** while the other two classes
did not move. `named = 96 + 60,208 + 6,266 = 66,570`; note that subtracting the *bucket* `thunk`
(6,280 rows, 14 of them unnamed) instead of the *label* count (6,266) yields 82, which is the
stale batch-5 figure, not a disagreement about the DB.

Batch 7 ([ACU-RE-0053](findings/ACU-RE-0053-naming-batch7-module-bootstrap-and-exit-pop-correction.md))
writes **18 registry rows**: 14 first-time names and 4 **renames** of ACU-RE-0050 exit-pop rows,
the old names kept as aliases. Only the 14 are new name-carrying rows, so `named` grows 66,570 →
**66,584** and `semantic` 96 → **110**; the renames change no count. Split: 7 `observed`,
4 `corroborated`, 3 `hypothesis`. `named = 110 + 60,208 + 6,266 = 66,584` closes exactly.
The four renames are the batch's correction: a caller census showed the "context" pop helpers are
**six** byte-identical stack pops bound to `rcx`-relative object fields, not four context-specific
ones, hence `acu_anim_exit_stack_pop_f038/f050/f058/f060/f068/f070` rather than a context surname.

Batch 8 ([ACU-RE-0054](findings/ACU-RE-0054-naming-batch8-third-party-clusters-and-exit-state-completion.md))
writes **16 registry rows**, all first-time names (no renames), so `named` grows 66,584 → **66,600**
and `semantic` 110 → **126**. Split: 12 `observed`, 2 `corroborated`, 2 `hypothesis`.
`named = 126 + 60,208 + 6,266 = 66,600` closes exactly. Two results matter beyond the count: the
`0x25b0000-0x25bffff` family is very likely the bundled MiniUPnP stack plus a zlib inflate engine
rather than ACU code (identification from path literals and SOAP action names; no upstream symbol
match), and the exit-state family is completed by the generic pop dispatcher `0x168cd00`. The
third-party lead is quantified: of the 7,692 unnamed `bucket='game'` rows, **755** sit in the
contiguous `0x2c00000-0x2c9ffff` OpenSSL/libcurl block and **22** in the MiniUPnP range, i.e.
**777 = 10.1 %** of the string-anchored backlog sits in code that is very likely a statically
linked dependency (region litmus: `curl_*` / `X509_*` / `sqlite3Pragma` names, and no import table,
ACU-RE-0040) that the `rule.game_string_anchor` candidate rule cannot distinguish from ACU code.
Nothing was re-bucketed; the finding only recommends a tighter rule.

`survey_binary`'s "named = 6,357" is `nullsub_* + 8`; it is not evidence of recovered symbols. The
24 names are the `scimitar::GraphicLibFacade` cluster (7), `acu_gfx_facade_impl_deleting_destructor`,
`acu_engine_frame_loop`, and the ACU-RE-0043 batch: `acu_gfx_register_shader_techniques`,
`acu_anim_exit_state_by_id`, `acu_anim_character_map_exit_state_name`,
`acu_anim_animal_map_exit_state_name`, `acu_net_encode_message`,
`acu_protocol_userstorage_dispatch_message`, `acu_task_register_frame_graph`,
`acu_profile_build_scope_name_table`, `curl_easy_strerror`, `Curl_http`. The remaining 148,782
functions have never been named.

---

## 3. Cheap bucket histogram (P0-4 of the hand-off's §7.4; the work estimate)

`py -3 tools/symbols/classify.py --db local/symbols/acu_symbols.sqlite --apply --force`

| Bucket | Count | % | Rule(s) that fired |
|---|---|---|---|
| `unknown` | **105035** | 48.8 % | `rule.unknown` + `rule.unknown.single_ret_or_nop` |
| `fptr_table_member` | **60,208** | 28.0 % | `rule.fptr_table_slot` — slot target of one of 21,465 tables (ACU-RE-0047) |
| `unreferenced_anonymous` | **33102** | 15.4 % | `rule.unreferenced_anonymous` — no caller, no data ref, no table, no string (ACU-RE-0047) |
| `game` | 7,793 | 3.6 % | `rule.game_string_anchor` (candidate only: ≥1 non-library string of ≥8 chars) |
| `thunk` | 6,280 | 2.9 % | `rule.thunk.flag` / `rule.thunk.jmp` |
| `not_a_function` | 2,823 | 1.3 % | `rule.not_a_function.invalid_x64_opcode` |
| `library:other` | 78 | 0.0 % | strings, or a recovered third-party name (`rule.library.other_name`, ACU-RE-0043) |
| `library:havok` | 60 | 0.0 % | `rule.library.havok_string` |
| `import_stub` | 3 | 0.0 % | `rule.import_stub` (structural `FF 25`) |
| **TOTAL** | **215382** | | |

`tools/symbols/classify.py` prints its **rule assignments**, not the stored buckets; downstream dispositions (`dispose.py`, `label_slots.py`) change the stored values, and classify now also prints the DB histogram after `--apply`. The authoritative bucket counts are the ones above (refreshed at ACU-RE-0053: `thunk` 6,279 -> 6,280 and `library:other` 76 -> 78 were stale against the stored histogram; the total, `unknown`, `game`, `fptr_table_member`, `unreferenced_anonymous`, `not_a_function`, `library:havok` and `import_stub` rows were already correct).

`compiler`, `crt` and `stl` are **empty**, not absent: their rules are name-based, and the IDB
has 8 real names. They cannot fire until naming begins. `__alloca_probe` is the one CRT function
the name list misses.

### 3.1 `not_a_function` — misdecoded data, now disposed of

2,823 functions are a **single instruction that cannot execute in 64-bit user mode** — far
returns (`retf` 2,669, `retfq` 146), `hlt` (7), `iret` (1) — at ≤8 bytes with exactly one
instruction. MSVC never emits these; the bytes are padding/jump-table/UTF-16 data IDA decoded as
code. This is the `not_a_function(reclassified)` term of §0's equation. Evidence per row: the
census `first` bytes, `mnem0`, `n_insns`.

### 3.2 Anatomy of the 105,034 `unknown` (the actual work)

| Property | Count |
|---|---|
| references ≥1 string | 11,047 |
| references ≥3 strings | 458 |
| calls a foreign (DLL) target | 557 |
| no strings **and** no callees | 21,528 |
| no callers at all (static) | 99,508 |
| size ≤ 8 B | 17,267 |
| size 1–32 / 33–128 / 129–512 / 513–4096 / >4096 | 42,289 / 75,407 / 66,174 / 14,065 / 347 |

The 11,047 string-anchored functions are the highest-value naming targets; 458 of them (≥3
strings) name whole classes at once. The largest unknown functions are `sub_6ADE30` (58,043 B,
171 strings), `sub_B70EA0` (56,016 B), `sub_1FE1120` (30,288 B — the function that references
`qword_4E9C800`, §7).

---

## 4. Strings (P0-5)

| Item | Value |
|---|---|
| Enumerated | **90,641** — exactly the hand-off figure |
| Enumeration definition (pinned) | `strtypes = [STRTYPE_C, STRTYPE_C_16]`, `minlen = 5`, `only_7bit = True` |
| With ≥1 xref | 21,197 |
| Flagged `unreferenced` | 69,444 |
| With a host function | 19,883 |

The 497-row discrepancy found during this pass is **explained**: IDA's default setup is
`[STRTYPE_C]` only and yields 90,144; adding UTF-16 (`STRTYPE_C_16`) yields 90,641, and
`STRTYPE_C_32` adds nothing. The 497 are UTF-16 literals of length ≥5.

`unreferenced` is a **disposition, not a deadness claim** (§8.4 requires xref count 0 *and* a
vtable scan *and* a string-xref check before anything is called dead).

---

## 5. `.pdata` vs the IDB (P0-3)

Read from the dump at RVA `0x527f000` (3,163,956 B ÷ 12 = **263,663** Win64 `RUNTIME_FUNCTION`
triples). This independently reproduces ACU-RE-0031's 263,663. The chain flag
(`UNW_FLAG_CHAININFO = 0x4`) is read from the `UNWIND_INFO` byte at `unwind_rva`, so "fragment"
is the binary's own classification, not a heuristic.

**`.pdata` side — sums exactly to 263,663**

| Class | Count |
|---|---|
| begin == an IDB function start (plain) | 159,292 |
| begin == an IDB function start (chained) | 568 |
| chained fragment, no IDB function at that start | 101,755 (91,970 of them inside an IDB function; 9,785 outside any) |
| **not chained, no IDB function at that start** | **2,048** — of which **1,982 are outside any IDB function** and 66 sit inside one; 1,841 of the 1,982 begin with a plausible prologue byte |
| invalid (begin ≥ end, outside `.text`, unwind outside `.rdata`) | 0 |

**IDB side — snapshot taken at ACU-RE-0048, summing to 215,317 rows; the current total is 215,382**

| Class | Count |
|---|---|
| has an unwind entry at its start | 159,860 |
| thunk-flagged, no unwind | 6,262 |
| no unwind, start lies **inside** a `.pdata` range (boundary disagreement) | 1,617 |
| no unwind, frameless prologue (no `push`/`sub rsp`/`[rsp]` store) | 47,216 |
| no unwind, **has** a frame prologue (unexplained anomaly) | 362 |

**The load-bearing result: the IDB misses real functions.** 1,982 `.pdata` starts have **no IDB
function covering them at all** (1,841 begin with a canonical prologue byte), and a further 9,785
chained fragments belong to functions whose parent is equally absent. One of them (`0x4880`) has
since been defined and verified, which is why the counts above are one lower than ACU-RE-0040's.
The remaining batch is `local/symbols/define-batch.jsonl` (2,563 rows).

So: **the true function count is at least 215,382 + 1,982**; the IDB's list is not a superset of
the binary's. Any future "N functions" claim must state which side of this table it comes from.

---

## 6. Imports / exports (P0-6)

| Item | Value |
|---|---|
| IDA-reported imports | 0 (no PE header in the dump) |
| IDA-reported entry points | 0 |
| `FF 15`/`FF 25` indirect sites in the image (independent byte scan) | 4,547 |
| …whose slot holds a **foreign** pointer (outside `0x140000000 + 0x7825000`) | **711** |
| …whose slot holds an internal pointer | 1,192 |
| …whose slot holds 0 | 1,990 |
| Census-resolved: functions making a foreign call / distinct slots | 560 / **15** |
| Structural `FF 25` stubs (`jmp qword ptr [rip+d]`) | 3 |
| **PE exports, on-disk file** (ACU-RE-0041) | **13 declared / 13 names / 12 with a non-zero RVA**: 11 distinct function RVAs + 1 vftable. DLL name `scimitar_engine_win64_f.exe` |
| **PE import modules, on-disk file** | **30 descriptors / 30 DLL names** (`KERNEL32.dll` ×3), ~35 imported functions; IAT directory 544 B (68 slots) |

x64 code has no import stubs; an import is an indirect `call`/`jmp` through an IAT slot whose
pointer lies outside the module. IDA creates no xref to those slots in a headerless dump, so the
census decodes the ModRM RIP-relative displacement from the instruction bytes. Slot values
cluster to module bases, which the live probe (P4-2) can name.

**Exports are measured, not assumed.** The on-disk file exports 12 real symbols from
`scimitar_engine_win64_f.exe`; every function RVA is an IDB function start, and all 12 are now
named (ACU-RE-0041). The 13th name entry has function RVA 0 and a name RVA that resolves into
`.UBX1` ciphertext — recorded as absent, never guessed.

**Import *names* are still pending.** The PE gives 30 module names and ~35 imported functions, but
the runtime IAT is filled by the packer; mapping the 711 foreign pointers to specific imports
needs a live probe (P4-2).

---

## 7. Type ids (P0-4)

Three numbers were supposed to collapse to one; they do not, and here is what each is:

| Source | Count | Meaning |
|---|---|---|
| `local/asset_index.sqlite` `type_label` | **484** | one row per distinct `type_id` in `resource` (484 distinct — 1:1, no gaps) |
| `local/scan-paris/summary.json` `types` | **134** | distinct hash-keyed ids observed in the *Paris* forge scan — **not 122**; the hand-off figure is stale |
| Descriptor registry | `UNMEASURED` | see below |

Set relations (exact): **134 ⊂ 484**, all 134 present, 350 index types never appear in the Paris
scan (other archives/levels). **All 484 ids occur in `.data`** (4,444 aligned occurrences).

The hand-off's model — "descriptor table at `0x4e9c800`, entry count unmeasured" — is corrected:

- `0x4e9c800` is a **`qword` global**, not the table. Its value in the dump is `0x144ea3810`, i.e.
  the registry object is at **RVA `0x4ea3810`** (`sub_1DF38D0` is a one-instruction getter:
  `mov rax, cs:qword_4E9C800; retn`).
- `sub_1DE9B70` passes that base to `sub_26EE7D0`, which keys on `*(u32*)(base+40)`; the value
  there is **`0x2ed0c5d7`**, a tag that recurs in `.data` (203 aligned occurrences).
- There is **no dense static array of `{id,size}` records** to count. The `0x38` stride seen in
  id adjacency belongs to unrelated arrays (the longest `0x38` run is 122 copies of a *single*
  id). Records carrying the tag never have an index id adjacent at ±4/8/12 bytes (0 of 203).
- The registry is therefore **runtime-built** from scattered static registrations; its entry
  count is a runtime property, not a static one. W1 must decode the record layout (it needs the
  type import from P3 before the decompile is readable) or measure it live.

`type_ids` rows in the registry: **484**, one per index id, each with `index_count`, `scan_count`
and evidence (`size` and `reader_rva` stay NULL: the descriptor layout is not decoded, and a guess
there would poison W1). The registry's own entry count remains the open item.

---

## 8. Globals / symbols

| Item | Value |
|---|---|
| Named non-function data locations (`globals.jsonl`) | 91,977 |
| `symbol` rows kind=`global` | 91,977 |
| `symbol` rows kind=`import_slot` | 18 (3 stubs + 15 foreign slots) |
| `symbol` rows kind=`vtable` / `export` / `slot` | 3 / 11 / 3 — the facade vftable `0x30188b0`, the implementation's `0x35d4e48` and `0x35d4bd8` (ACU-RE-0042) |
| Named singletons with recovered init/vtable | 1 (`qword_523C6D0` → texture streaming, §2.3 of the hand-off) |

---

## 9. Gates

```
py -3 tools/symbols/coverage.py --check
PASS functions: 215382 total, 105035 unclassified (bucket IS NULL: 0, 'unknown': 105035), 0 unnamed-without-reason
PASS strings: 90641 total, 0 without xref or flag
PASS type_ids: 484 total, 0 missing evidence
PASS ingest: functions.jsonl rows=215382 == registry rows=215382

py -3 tools/symbols/coverage.py --report
functions=215382 strings=90641 type_ids=484 globals=91977 findings=0
unknown bucket               = 105035   (must be 0)  MISSING
unnamed-without-reason       = 0        ok
confidence NULL              = 0        ok
evidence missing             = 0        ok
strings without xref or flag = 0        ok
type_ids missing evidence    = 0        ok
verdict: INCOMPLETE
```

`--check` passes because the registry is internally consistent and every row carries evidence;
`--report` is INCOMPLETE because 92.1 % of functions are still `unknown`. Those are different
claims and both are true.

---

## 10. Exceptions (dated, with a reason and an owner)

| Item | State | Reason | Next step |
|---|---|---|---|
| Descriptor registry entry count | `UNMEASURED` | no dense static array; runtime-built (§7) | W1 after P3 type import, or a live probe of the registry object |
| PE exports | **measured** (ACU-RE-0041) | on-disk export directory is file-backed: 13 names, 12 non-zero RVAs | done |
| Import *names* | pending | the packer fills the IAT at runtime; the PE lists 30 modules / ~35 functions | P4-2 live probe: map slot pointer → module + export |
| 2,563 `.pdata`-derived function starts | batch ready, not applied | the live IDB is loaded inside the MCP server process, so its loose `.id0/.id1` stay locked and headless `idat` cannot open the file; a headless run needs the session closed **and** the detached worker released | `py -3 tools/symbols/define_from_pdata.py` headless once the file is free, or apply in MCP chunks |
| Vtable length for `acu_gfx_facade_impl::vftable` | unknown | vtables are packed back-to-back with no null terminator (ACU-RE-0042 O4), so a slot scan over-reads | bound it from the class's own constructor/destructor code |
| RTTI / class names for engine classes | absent | `vf-8` is a `.text` code pointer, not a COL (ACU-RE-0042 O5) | names must come from strings, exports and call structure |
| 13th export name entry | absent | function RVA 0; name RVA resolves into `.UBX1` ciphertext | none — recorded, not guessed |
| 47,216 frameless functions | no unwind | expected: a frameless function needs no unwind record | none — this is the correct explanation |
| 362 frame-anomaly functions | unexplained | frame prologue but no `.pdata` entry | decompile a sample; possibly hand-written asm |
| 1,617 IDB starts inside a `.pdata` range | boundary disagreement | IDA split/started mid-function | reconcile in the naming pass |
| `__alloca_probe` bucketed `unknown` | classifier gap | CRT name list lacks it | add to `tools/symbols/classify.py` |
| 6,349 `nullsub_*` | no bucket of their own | §7.4 has no nullsub bucket | decide: `not_a_function` or a named CRT/stub bucket |

---

## 11. How to regenerate

```powershell
# 1. Census (IDAPython, on a copy; never on the live IDB)
Copy-Item local\dump\ACU_dump_raw.i64 E:\acu-census\ACU_census.i64 -Force
$env:ACU_CENSUS_OUT="E:\acu-census\out"; $env:ACU_CENSUS_LIMIT="0"
& "C:\Program Files\IDA Professional 9.3\idat.exe" -A `
    -S"C:\Users\Administrator\AU-RW\tools\symbols\census.py" `
    -L"E:\acu-census\census.log" "E:\acu-census\ACU_census.i64"
Copy-Item E:\acu-census\out\*.json* local\symbols\ -Force

# 2. .pdata reconciliation
py -3 tools\symbols\pdata_inventory.py

# 3. Registry
py -3 tools\symbols\db.py --init
py -3 tools\symbols\ingest.py --dir local\symbols
py -3 tools\symbols\classify.py --db local\symbols\acu_symbols.sqlite --apply --force
py -3 tools\symbols\coverage.py --check
py -3 tools\symbols\coverage.py --report

# 4. Type ids
py -3 tools\symbols\type_ids.py counts
py -3 tools\symbols\type_ids.py reconcile
py -3 tools\symbols\type_ids.py load

# 5. PE surface + names (run AFTER ingest; the registry is the source of truth)
py -3 tools\symbols\pe_surface.py
py -3 tools\symbols\names_exports.py            # writes rows, emits local\symbols\rename-batch.txt
# then via MCP: rename(dry_run) -> rename -> force_recompile -> idb_save -> re-run step 1 and diff
```
