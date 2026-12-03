# HAND-OFF — Name every function in ACU.exe

For an agent (or a sequence of agents) whose **only** job is to drive the function-naming
programme to completion, however many sessions that takes. Self-contained: state, machinery, the
per-batch loop, the quality bar, the traps, and the definition of done.

Read this whole document before naming anything. Read
[`HANDOFF-FULL-RE.md`](HANDOFF-FULL-RE.md) §7 (symbols) and §8.4 (what counts as evidence) once.

---

## 0. The goal, stated as a counting claim

Naming is finished when **every one of the 215,382 functions** in `ACU.exe` (SHA-256
`748ABDC6456397FE7D8080F975F2A5ED3123BCE548E7BF1C68B23F47E8B27E40`) is in exactly one of three
states, with admissible evidence for each:

```
functions = named_semantic + named_structural + not_a_function + anonymous_with_reason
                                                                  ^ must be a real reason,
                                                                    never "we didn't look"
```

and `unknown_bucket = 0`. That is the hand-off's §0 equation, applied to names.

**The one rule that cannot be broken:** a name must come from reading the function (or from a
verbatim self-identifying literal, an export table, or a proven table membership). Never invent a
class, never name from a single string with no structural support, never copy a name from another
game without `hypothesis` confidence. A wrong name poisons every later decompile (§10 trap 12).

---

## 1. Naming state (updated after ACU-RE-0054, 2026-10-26)

| class | count | evidence |
|---|---|---|
| **named, semantic** | **126** | read + judged, one finding each (ACU-RE-0041…0054) |
| named, structural slot label | 60,208 | `acu_fpt_<table>::virtual_0x<off>` — table membership, `hypothesis` |
| named, thunk label | 6,266 | `acu_thunk_to_<target>` — census `jump_target`, `observed` |
| **named total** | **66,600 (30.9 %)** | |
| unnamed, `unknown` | **105,035** | no literal, no table slot, no distinctive callee |
| unnamed, `unreferenced_anonymous` | 33,102 | no caller, no data ref, no table slot, no string |
| unnamed, `game` (string-anchored) | **7,793** (7,692 unnamed) | ≥1 non-library literal — **the tractable group** |
| `not_a_function` | 2,823 | single `retf`/`iret`/`hlt` — misdecoded data |
| `thunk` (named) / `library:*` / `import_stub` | 6,280 (6,266 named, 14 unnamed) / 138 / 3 | bucketed |

Also available and already extracted: 90,641 strings (21,197 xref'd), 484 type ids, 91,977 globals,
21,465 function-pointer tables (248,502 slots), 901 DXBC shaders with reflection data.

Registry: `local/symbols/acu_symbols.sqlite`. Ledger: [`COVERAGE.md`](COVERAGE.md) §0.
Session log: [`status/138-census-and-naming-session.md`](status/138-census-and-naming-session.md).

---

## 2. The remaining work, by class and cost

| class | count | method | observed rate | estimate |
|---|---|---|---|---|
| `game` (string-anchored) | **7,793** | decompile, read literals, judge | ~1 name per 1–2 functions read | **30–50 h** |
| `unknown` | **105,035** | decompile + read each; no shortcut exists | ~15 names per 15-function batch | **500+ h** |
| `unreferenced_anonymous` | 33,102 | nothing to derive from; **disposition is the correct end state** | — | audit only |
| `not_a_function` | 2,823 | must not be named | — | done |
| library / import | 141 | signature match or live probe | — | low priority |

Practical consequence: **the string-anchored group is where semantic value is, and the `unknown`
group is where the hours are.** At the measured rate (~13–20 names per batch of that many functions
read) the full set is on the order of 8,000–10,000 batches. Plan for months, checkpoint constantly.

---

## 3. Machinery (all committed, all reproducible)

### 3.1 Registry and pipeline

```
acu-rs/…                          (not needed for naming)
tools/symbols/
  census.py            IDAPython: exports functions/calls/strings/globals/imports to JSONL
  ingest.py            JSONL -> registry (idempotent; preserves name/bucket)
  classify.py          §7.4 cheap classifier; owns only its own rule buckets
  dispose.py           unknown -> fptr_table_member / unreferenced_anonymous
  label_slots.py       fptr_table_member -> acu_fpt_<table>::virtual_0x<off>
  label_thunks.py      thunk -> acu_thunk_to_<target>
  apply_names.py       proposals JSONL -> registry (+ IDA rename batch); validates & preserves history
  coverage.py          --check (gate) / --report (completion audit)
  db.py                schema/init
  vtable_sweep.py      image scan -> local/symbols/vtables.jsonl
  pdata_inventory.py   .pdata <-> IDB reconciliation + define batch
  names_exports.py     PE export table -> names (already applied)
  extract_function_table.py / extract_literals.py / dxbc_*.py / shader_inventory.py  (data, not naming)
```

**Proposals must carry W-ids** (`--apply` writes the proposals' `subsystem` into the registry; a
DB-side fix is undone by the next run).

### 3.2 The database

`local/symbols/acu_symbols.sqlite`, table `function`: `rva, size, bucket, bucket_reason, subsystem,
name, canonical, confidence, role, evidence, status, n_callers, n_callees, n_strings,
n_import_calls, n_ext_calls, n_insns, n_blocks, flags, is_import_stub, is_thunk, first_bytes,
mnem0`. `canonical` holds IDA's `sub_*` and is never overwritten; `name` is the recovered name;
`confidence` ∈ `hypothesis|observed|corroborated|verified|implemented`.

Useful queries:

```sql
-- next string-anchored targets
SELECT rva, canonical, size, n_strings, n_callers
FROM function WHERE bucket='game' AND name IS NULL
ORDER BY n_strings DESC LIMIT 20;
-- anything unclassified (must be 0 after every pipeline run)
SELECT COUNT(*) FROM function WHERE bucket IS NULL;
-- the semantic layer only
SELECT rva, name, confidence, role, subsystem FROM function
WHERE name IS NOT NULL AND name NOT LIKE 'acu_fpt_%' AND name NOT LIKE 'acu_thunk_%'
ORDER BY rva;
```

### 3.3 The IDB

`local/dump/ACU_dump_raw.i64`, image base `0x0`, one segment `0x0..0x7825000`, IDA 9.3.26.0213.
All addresses in this document are **RVAs** (live address = module base + RVA).

Open through the MCP tools: `tools.ida.idb_open(input_path=..., mode="prefer_headless")` → take
`session.session_id`. Sessions expire when idle — re-open rather than reusing an id.

---

## 4. The per-batch loop (this is the job)

One batch = **8–10 functions**, chosen from one thematic cluster. Expected cycle: 20–40 minutes.

### 4.1 Pick

```sql
SELECT rva, canonical, size, n_strings, n_callers FROM function
WHERE bucket='game' AND name IS NULL ORDER BY n_strings DESC LIMIT 10;
```

Prefer a *cluster* (a family of strings, one subsystem, one callee family). One naming insight then
covers the whole batch. Read `docs/HANDOFF-FULL-RE.md` §6.2 to assign a W-id.

### 4.2 Read (agent or you)

Each function: `tools.ida.analyze_function(addr, include_asm=False)`; if the body is truncated, page
`tools.ida.decompile` with `cursor.next`. Establish **what it does**, not just what it says.

### 4.3 Propose (strict schema)

Write `local/symbols/proposals-<X>.jsonl`, one object per line:

```json
{"rva":"0x168d330","name":"acu_parkour_exit_state_dispatch","ida_name":"acu_parkour_exit_state_dispatch",
 "confidence":"observed","role":"dispatcher","subsystem":"W10","finding":"ACU-RE-0051",
 "evidence":"switch on a u16; 68 Exit_* literals incl \"Exit_FreeRun\"/\"Exit_Pilotis\"; 98 callers; 0x5D4 B"}
```

Naming grammar (§7.7): proven class + method `Namespace::Class::Method` exactly as the literal
spells it; proven class, unknown method `Class::virtual_0x<slot>`; behaviour known, owner unknown
`acu_<area>_<verb>_<noun>`; nothing known → **no name** (leave it "anonymous with reason").

Evidence: one ASCII line, decisive literal(s) verbatim + structure (size, case/caller counts).

### 4.4 Review

Before applying, check every row against the four rules:
1. RVA is an IDB function start (apply_names enforces this);
2. the name is not a claim the evidence does not support (a string naming a *task being registered*
   does not name the registrar — see ACU-RE-0046's note);
3. subsystem matches §6.2, not `AREAS.md` (which has no W-ids);
4. confidence is `observed`/`corroborated`/`hypothesis` — never `verified` without an oracle.

### 4.5 Apply

```powershell
py -3 tools\symbols\apply_names.py --proposals local\symbols\name-proposals.jsonl --dry-run
py -3 tools\symbols\apply_names.py --proposals local\symbols\name-proposals.jsonl
```

Then MCP: `rename(batch={func:[{addr,name}], dry_run:True})` → same without `dry_run` →
`force_recompile(items=[{addr},…])` → `idb_save`.

### 4.6 Re-export and keep the counts honest

```powershell
Copy-Item local\dump\ACU_dump_raw.i64 E:\acu-census\ACU_census.i64 -Force
$env:ACU_CENSUS_OUT="E:\acu-census\out"; $env:ACU_CENSUS_LIMIT="0"
& "C:\Program Files\IDA Professional 9.3\idat.exe" -A `
    -S"<repo>\tools\symbols\census.py" -L"E:\acu-census\census.log" "E:\acu-census\ACU_census.i64"
Copy-Item E:\acu-census\out\*.json* local\symbols\ -Force
py -3 tools\symbols\ingest.py --dir local\symbols
py -3 tools\symbols\names_exports.py          # re-applies ACU-RE-0041 names
py -3 tools\symbols\apply_names.py --proposals local\symbols\name-proposals.jsonl   # re-applies yours
py -3 tools\symbols\classify.py --db local\symbols\acu_symbols.sqlite --apply --force
py -3 tools\symbols\dispose.py --apply
py -3 tools\symbols\label_slots.py --apply
py -3 tools\symbols\label_thunks.py --apply
py -3 tools\symbols\coverage.py --check
```

The order matters — see §7.1.

### 4.7 Checkpoint

One commit per batch. Update `docs/COVERAGE.md` §0 (snapshot + counts) and append to the batch
finding. A batch that is not committed did not happen.

---

## 5. Parallelisation

Naming is read-only in IDA and write-only in SQLite, so it parallelises cleanly:

- **Readers**: N agents, each given 8–10 disjoint RVAs, each writing its own `proposals-<X>.jsonl`.
  They must never call `rename`/`idb_save`/`patch`/`set_*`.
- **Writer**: exactly one agent (you) merges, reviews, applies, renames, saves, re-exports.
- IDA allows many readers on one session; the MCP server serialises calls.

Suggested agent prompt is reproduced verbatim in §9 — it is the one that produced 65 names across
five batches.

Throughput seen in practice: 4 readers × 4–8 targets ≈ 20 names per ~30 minutes wall clock,
plus a 3-minute pipeline. The limiting factor is review quality, not generation.

---

## 6. Definition of done

`py -3 tools/symbols/coverage.py --report` must print, with zero exceptions:

```
unknown bucket               = 0
unnamed-without-reason       = 0
confidence NULL              = 0
evidence missing             = 0
```

plus a second audit that this tool does not yet implement — **every row whose `name` is NULL must
carry a `bucket_reason` that is a fact, not a placeholder.** The three acceptable reasons are:

1. `rule.not_a_function.*` — the bytes are not a function (opcode-level evidence);
2. `rule.unreferenced_anonymous` — no caller, no data ref, no table slot, no string (all three
   checks recorded);
3. `rule.unread` — **not acceptable**. If a function is readable and unnamed, it is work, not a
   disposition.

---

## 7. Traps that have already cost time

1. **`classify.py --force` used to overwrite downstream dispositions.** Fixed: it now skips
   `fptr_table_member` / `unreferenced_anonymous` and prints the DB histogram after `--apply`.
   If you add a new disposition bucket, add it to `DISPOSITION_BUCKETS`.
2. **The live IDB is held open by the MCP server process.** Loose `.id0/.id1` stay locked, so
   headless `idat` cannot open the file (`Database initialization failed with error 4`). Consequences:
   the `.pdata` define batch cannot run, and FLIRT signatures cannot be applied. Work through MCP, or
   run headless on a *copy* (fine for reads and for data extraction; useless for writing the live DB).
3. **The census drifts.** IDA adds functions on open (215,244 → 215,358 in one session). Re-export
   after every save; quote counts with the DB SHA-256 (`COVERAGE.md` §0).
4. **Vtables are packed back-to-back with no terminator.** Never bound a vtable by scanning for a
   null slot (ACU-RE-0042 O4).
5. **No RTTI for engine classes.** `vf-8` is a code pointer, not a COL (ACU-RE-0042 O5).
6. **PowerShell redirects write UTF-16** — read them as such (hand-off trap #4).
7. **Patch scripts silently rewrite CRLF to LF**, producing 1,800-line diffs. After editing a CRLF
   file with Python, restore CRLF and `git -c core.autocrlf=false add`.
8. **MCP sessions expire when idle.** Re-open and pass the new session id.
9. **A string that names a task does not name the registrar.** ACU-RE-0046 hit this: the
   `Engine::UpdateWorldComponents` literals name nodes being *registered*, so the function got a
   behaviour name, not `Engine::WorldComponents::Update`.
10. **Structural labels are not names.** `acu_fpt_…` and `acu_thunk_to_…` are locators. Do not count
    them as semantic knowledge and do not "upgrade" them by guessing a class.

---

## 8. Bootstrap: what is already known, so you build on it

Do not re-derive these; they are the anchors that make the next batches cheap.

- **Frame graph (W3)**: `acu_world_build_task_graph` `0x1d60ec0` → twelve declarators (all named,
  see ACU-RE-0050) → `acu_task_register_frame_graph` `0x1d63bb0`. Per-frame order: anim skeleton →
  AI (pre/update/after-update/after-physics) → graphic FX → engine fight → UI (update/after-update/
  after-physics). View-side list: `acu_view_register_graphic_tasks` `0x21a3e10`.
- **Animation (W10)**: global exit-state map `0x18975c0` (602 states), per-context dispatchers
  `0x168d330` parkour / `0x1372280` ride / `0x168dcc0` swim / `0x18f3810` ledge, character/animal
  name maps `0x1743320` / `0xcc8380`, and the six stack-pop routines
  `acu_anim_exit_stack_pop_f038` `0x131b2d0` / `_f050` `0x163a9b0` / `_f058` `0x163aa70` /
  `_f060` `0x163aa10` / `_f068` `0x16e2e60` / `_f070` `0x1732490` - one 95-byte body,
  `rcx`-relative field pairs `+0x38/+0x42` .. `+0x70/+0x7A`. **Correction (ACU-RE-0053):**
  six instances, not four, and the ACU-RE-0050 context names were wrong.
- **Rendering (W7)**: technique registry `0x22f8420` (799 literals), six per-stage registration
  callees, 901 DXBC shaders / 685 distinct; interface in `docs/references/acu-shader-bindings.csv`.
- **Net (W14)**: encoder `0x69f200`, decoder `0x71f090`, protocol registry `0x3857d0`, result names
  `EResult::GetErrorName`, settings registry `0x24a66c0` (267 keys).
- **Libraries**: OpenSSL (`0x2c20c50`, `0x2c92d60`, `0x2c3adb0`, `0x2c5f480`), libcurl
  (`0x2c09a20`, `0x2c189c0`, `0x2c1b060`, `0x2c253a0`), SQLite (`0x27e2b00`), Havok
  (`0x2a3f4f0`, `0x2a6d430`, `0x2b966a0`).
- **Renderer facade**: `scimitar::GraphicLibFacade` vftable `0x30188b0`, impl `0x35d4e48` /
  `0x35d4bd8`, factory `0x2321720`.

---

## 9. The agent prompt that works (copy it)

> Naming pass in a reverse-engineered Assassin's Creed Unity 1.5.0 IDB. Read-only; write ONE file.
>
> **Setup.** `tools.ida.*` take a `database` arg. Call `tools.ida.idb_open` with `input_path` =
> `C:\Users\Administrator\AU-RW\local\dump\ACU_dump_raw.i64`, `mode` = `prefer_headless`; use the
> returned `session.session_id`. If `tools.ida.*` is unavailable reply `ESCALATE: no IDA tools`.
> NEVER call `rename`, `idb_save`, `patch`, `set_*`, `make_*`, `declare_*`, `define_func`, `idb_close`.
> Read `docs/HANDOFF-FULL-RE.md` §6.2, §7.2, §7.7. Shell python is `py -3`.
>
> **Targets.** <8–10 RVAs with their string families and sizes>
>
> **Method.** `tools.ida.analyze_function` (`include_asm:false`); read enough `decompiled` to decide
> what it does. Name per §7.7. Confidence `observed`/`corroborated`/`hypothesis`; never `verified`.
> Evidence = ONE ASCII line: decisive literals verbatim + structure.
>
> **Output.** `proposals-<X>.jsonl`, one JSON per line:
> `{"rva","name","ida_name","confidence","role","subsystem","finding","evidence"}`.
> `ida_name` legal in IDA. Undecidable → `"name":""`, `hypothesis`, say what is missing.
>
> Reply with a table (rva | name | confidence | reason) and end with `DONE:` + path. No pseudocode dumps.

---

## 10. Cadence and hand-off to the next agent

- **Every batch**: commit (finding + proposals + COVERAGE §0 update).
- **Every ~10 batches**: re-read `COVERAGE.md` §0 against the DB and reconcile drift.
- **Every ~50 batches**: re-audit a random sample of 20 applied names by re-decompiling — a
  regression here means a name was applied without reading, and the batch protocol slipped.
- **Before ending a session**: append to `docs/status/138-census-and-naming-session.md` (what was
  named, what was rejected and why), update §0, commit, and leave `proposals-*.jsonl` on disk.

The work is embarrassingly parallel and completely resumable. Nothing in this document depends on
the session that wrote it.

---

## 11. Appendix — one-screen summary

```
target        ACU.exe 748ABDC6…E8B27E40   IDB local/dump/ACU_dump_raw.i64 (image base 0)
functions     215,382
named         66,600   = 126 semantic + 60,208 structural + 6,266 thunk
unnamed       148,782  (= 215,382 - 66,600)
              of which 105,035 unknown, 7,692 in game (string-anchored)
loop          pick 8-10 -> read -> proposals-<X>.jsonl -> review -> apply_names.py (dry-run, apply)
              -> rename -> force_recompile -> idb_save -> census -> ingest -> classify -> dispose
              -> label_slots -> label_thunks -> coverage --check -> commit
done          coverage --report shows unknown = 0, and every unnamed row's reason is a fact
never         invent a class, name from one string, or call a structural label a semantic name
```
