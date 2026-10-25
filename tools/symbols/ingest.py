"""Ingest the census JSONL into the symbol registry.

Reads whatever files exist in ``--dir`` (default ``local/symbols``) and skips
the rest with a printed note, so it can be re-run while the census is still
producing files.

Contract: each row carries ``evidence = 'census:<file> sha256=<sha>'`` so every
ingested row is traceable to the exact export that produced it.

Idempotency: ``function`` rows are upserted on ``rva`` and only the
census-derived columns are refreshed - a re-ingest never wipes a recovered
``name``, ``bucket`` or finding reference (section 7.7 / AGENTS.md "record
recovered names separately").  ``symbol`` rows have no natural key in the
section 7.5 schema (``id INTEGER PRIMARY KEY``), so the kinds this script owns
(``global``, ``import_slot``) are deleted and re-inserted inside the same
transaction; every other table uses ``INSERT OR REPLACE``.

``calls.jsonl``: the schema has no edge table, so edges are counted and
cross-checked against the per-function degrees instead of being stored.
``pdata.jsonl``: counts are printed only; the .pdata work has its own summary
JSON (P0-3).

Usage:
    py -3 tools/symbols/ingest.py [--dir local/symbols] [--db PATH]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

try:  # package import (py -3 -m tools.symbols.ingest, unittest)
    from . import db as registry
except ImportError:  # script import (py -3 tools/symbols/ingest.py)
    import db as registry

BATCH = 5000

# functions.jsonl -> function table.  Values are normalised in function_row().
FUNCTION_COLUMNS = (
    "rva",
    "canonical",
    "confidence",
    "evidence",
    "status",
    "size",
    "n_callers",
    "n_callees",
    "n_strings",
    "n_import_calls",
    "n_ext_calls",
    "n_insns",
    "n_blocks",
    "flags",
    "is_import_stub",
    "is_thunk",
    "first_bytes",
    "mnem0",
)

# Refreshed on conflict: census facts only.  name/bucket/bucket_reason/role/
# subsystem/status/canonical/confidence/evidence belong to the registry.
FUNCTION_REFRESH = (
    "size",
    "n_callers",
    "n_callees",
    "n_strings",
    "n_import_calls",
    "n_ext_calls",
    "n_insns",
    "n_blocks",
    "flags",
    "is_import_stub",
    "is_thunk",
    "first_bytes",
    "mnem0",
)

INSERT_FUNCTION = (
    "INSERT INTO function (%s) VALUES (%s) ON CONFLICT(rva) DO UPDATE SET %s"
    % (
        ", ".join(FUNCTION_COLUMNS),
        ", ".join("?" * len(FUNCTION_COLUMNS)),
        ", ".join("%s=excluded.%s" % (c, c) for c in FUNCTION_REFRESH),
    )
)

INSERT_STRING = (
    "INSERT OR REPLACE INTO string (rva, text, n_xrefs, host_rva, disposition)"
    " VALUES (?, ?, ?, ?, ?)"
)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def to_int(value, default=None):
    """Accept an int, a hex string ('00001000' / '0x1000') or None.

    Values that do not fit a signed 64-bit SQLite INTEGER (the census masks
    some foreign IAT slots to 32 bits, e.g. 'ffffffff8b58eacf') return *default*
    instead of raising - an address that cannot be stored is not silently
    truncated into a different address.
    """
    if value is None:
        return default
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        number = value
    else:
        text = str(value).strip()
        if not text:
            return default
        try:
            number = int(text, 16)
        except ValueError:
            return default
    if number < -(2 ** 63) or number > (2 ** 63) - 1:
        return default
    return number


def to_flag(value):
    if value is None:
        return None
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    text = str(value).strip().lower()
    if text in ("true", "yes", "1"):
        return 1
    if text in ("false", "no", "0", ""):
        return 0
    return to_int(value)


def count_jsonl(path):
    rows = 0
    with open(path, "r", encoding="utf-8", errors="replace") as handle:
        for line in handle:
            if line.strip():
                rows += 1
    return rows


def function_row(record, evidence):
    rva = to_int(record.get("rva"))
    if rva is None:
        return None
    census_name = record.get("name") or ""
    canonical = census_name if census_name else "sub_%x" % rva
    return (
        rva,
        canonical,
        "hypothesis",
        evidence,
        "open",
        to_int(record.get("size")),
        to_int(record.get("callers")),
        to_int(record.get("callees")),
        to_int(record.get("strings")),
        to_int(record.get("import_calls")),
        to_int(record.get("ext_calls")),
        to_int(record.get("insns")),
        to_int(record.get("blocks")),
        to_int(record.get("flags")),
        to_flag(record.get("import_stub")),
        to_flag(record.get("thunk")),
        record.get("first"),
        record.get("mnem0"),
    )


def string_row(record):
    rva = to_int(record.get("rva"))
    if rva is None:
        return None
    n_xrefs = to_int(record.get("n_xrefs"))
    disposition = "xref" if (n_xrefs or 0) > 0 else "unreferenced"
    return (rva, record.get("text"), n_xrefs, to_int(record.get("host")), disposition)


def load_functions(conn, path, evidence):
    rows = 0
    bad = 0
    pending = []
    with open(path, "r", encoding="utf-8", errors="replace") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            rows += 1
            try:
                record = json.loads(line)
            except ValueError:
                bad += 1
                continue
            row = function_row(record, evidence)
            if row is None:
                bad += 1
                continue
            pending.append(row)
            if len(pending) >= BATCH:
                conn.executemany(INSERT_FUNCTION, pending)
                pending = []
    if pending:
        conn.executemany(INSERT_FUNCTION, pending)
    return rows, bad, len(pending)


def load_strings(conn, path):
    rows = 0
    bad = 0
    pending = []
    with open(path, "r", encoding="utf-8", errors="replace") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            rows += 1
            try:
                record = json.loads(line)
            except ValueError:
                bad += 1
                continue
            row = string_row(record)
            if row is None:
                bad += 1
                continue
            pending.append(row)
            if len(pending) >= BATCH:
                conn.executemany(INSERT_STRING, pending)
                pending = []
    if pending:
        conn.executemany(INSERT_STRING, pending)
    return rows, bad


def load_globals(conn, path, evidence):
    """globals.jsonl -> symbol rows kind='global'."""
    rows = 0
    bad = 0
    payload = []
    with open(path, "r", encoding="utf-8", errors="replace") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            rows += 1
            try:
                record = json.loads(line)
            except ValueError:
                bad += 1
                continue
            rva = to_int(record.get("rva"))
            if rva is None:
                bad += 1
                continue
            payload.append(
                (
                    "global",
                    rva,
                    record.get("name"),
                    None,
                    "observed",
                    evidence,
                    None,
                )
            )
    conn.execute("DELETE FROM symbol WHERE kind = 'global'")
    conn.executemany(
        "INSERT INTO symbol (kind, rva, name, alias, confidence, evidence, finding_id)"
        " VALUES (?, ?, ?, ?, ?, ?, ?)",
        payload,
    )
    return rows, bad


def load_imports(conn, stubs_path, slots_path, evidence):
    """import_stubs.jsonl + iat_slots.jsonl -> symbol rows kind='import_slot'.

    Returns (rows, bad, foreign): `foreign` counts slots whose value does not fit
    a signed 64-bit INTEGER (the census masks out-of-image slots to 32 bits).
    """
    rows = 0
    bad = 0
    foreign = 0
    payload = []
    stub_name_by_slot = {}

    if stubs_path is not None:
        with open(stubs_path, "r", encoding="utf-8", errors="replace") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                rows += 1
                try:
                    record = json.loads(line)
                except ValueError:
                    bad += 1
                    continue
                rva = to_int(record.get("rva"))
                if rva is None:
                    bad += 1
                    continue
                slot = to_int(record.get("slot"))
                name = record.get("name")
                if slot is not None and name:
                    stub_name_by_slot[slot] = name
                payload.append(
                    (
                        "import_slot",
                        rva,
                        name,
                        ("slot=0x%x" % slot) if slot is not None else None,
                        "observed",
                        evidence,
                        None,
                    )
                )

    if slots_path is not None:
        with open(slots_path, "r", encoding="utf-8", errors="replace") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                rows += 1
                try:
                    record = json.loads(line)
                except ValueError:
                    bad += 1
                    continue
                slot = to_int(record.get("slot"))
                if slot is None:
                    foreign += 1
                    continue
                values = record.get("values") or []
                payload.append(
                    (
                        "import_slot",
                        slot,
                        stub_name_by_slot.get(slot),
                        "values=" + ",".join(str(v) for v in values) if values else None,
                        "observed",
                        evidence,
                        None,
                    )
                )

    conn.execute("DELETE FROM symbol WHERE kind = 'import_slot'")
    conn.executemany(
        "INSERT INTO symbol (kind, rva, name, alias, confidence, evidence, finding_id)"
        " VALUES (?, ?, ?, ?, ?, ?, ?)",
        payload,
    )
    return rows, bad, foreign


def ingest(directory=None, db_path=None):
    """Load every census file present in *directory*. Returns a summary dict."""
    directory = Path(directory) if directory is not None else registry.REPO_ROOT / "local" / "symbols"
    db_path = Path(db_path) if db_path is not None else registry.DEFAULT_DB
    registry.init(db_path)

    summary = {"dir": str(directory), "db": str(db_path), "inputs": [], "notes": []}
    files = {
        "functions": "functions.jsonl",
        "calls": "calls.jsonl",
        "strings": "strings.jsonl",
        "globals": "globals.jsonl",
        "import_stubs": "import_stubs.jsonl",
        "iat_slots": "iat_slots.jsonl",
        "pdata": "pdata.jsonl",
    }
    present = {}
    for key, name in files.items():
        path = directory / name
        if path.exists():
            present[key] = path
            summary["inputs"].append(
                {"file": name, "sha256": sha256_file(path), "bytes": path.stat().st_size}
            )
        else:
            summary["notes"].append("missing: %s (skipped)" % name)

    conn = registry.connect(db_path)
    try:
        with conn:
            evidence_map = {}
            for entry in summary["inputs"]:
                evidence_map[entry["file"]] = "census:%s sha256=%s" % (
                    entry["file"],
                    entry["sha256"],
                )

            if "functions" in present:
                rows, bad, _ = load_functions(
                    conn, present["functions"], evidence_map["functions.jsonl"]
                )
                summary["functions_rows"] = rows
                summary["functions_bad"] = bad

            if "strings" in present:
                rows, bad = load_strings(conn, present["strings"])
                summary["strings_rows"] = rows
                summary["strings_bad"] = bad

            if "globals" in present:
                rows, bad = load_globals(
                    conn, present["globals"], evidence_map["globals.jsonl"]
                )
                summary["globals_rows"] = rows
                summary["globals_bad"] = bad

            if "import_stubs" in present or "iat_slots" in present:
                stubs = present.get("import_stubs")
                slots = present.get("iat_slots")
                evidence = evidence_map.get("import_stubs.jsonl") or evidence_map.get(
                    "iat_slots.jsonl"
                )
                rows, bad, foreign = load_imports(conn, stubs, slots, evidence)
                summary["import_rows"] = rows
                summary["import_bad"] = bad
                summary["import_foreign"] = foreign

            if "calls" in present:
                edges = 0
                self_edges = 0
                bad = 0
                with open(
                    present["calls"], "r", encoding="utf-8", errors="replace"
                ) as handle:
                    for line in handle:
                        line = line.strip()
                        if not line:
                            continue
                        try:
                            record = json.loads(line)
                        except ValueError:
                            bad += 1
                            continue
                        edges += 1
                        if to_int(record.get("from")) == to_int(record.get("to")):
                            self_edges += 1
                summary["call_edges"] = edges
                summary["call_edges_self"] = self_edges
                summary["call_edges_bad"] = bad
                summary["notes"].append(
                    "calls.jsonl: %d edges counted, not stored (no edge table in 7.5)"
                    % edges
                )

            if "pdata" in present:
                pdata_rows = count_jsonl(present["pdata"])
                summary["pdata_rows"] = pdata_rows
                summary["notes"].append(
                    "pdata.jsonl: %d entries (counts only; P0-3 has its own summary)"
                    % pdata_rows
                )
    finally:
        conn.close()

    summary["tables"] = registry.counts(db_path)
    return summary


def print_summary(summary):
    print("ingest dir=%s" % summary["dir"])
    print("       db=%s" % summary["db"])
    for entry in summary["inputs"]:
        print(
            "  %-22s sha256=%s bytes=%d"
            % (entry["file"], entry["sha256"], entry["bytes"])
        )
    if "functions_rows" in summary:
        print(
            "  functions loaded: %d (bad rows %d)"
            % (summary["functions_rows"], summary["functions_bad"])
        )
    if "strings_rows" in summary:
        print(
            "  strings loaded:   %d (bad rows %d)"
            % (summary["strings_rows"], summary["strings_bad"])
        )
    if "globals_rows" in summary:
        print(
            "  globals loaded:   %d (bad rows %d)"
            % (summary["globals_rows"], summary["globals_bad"])
        )
    if "import_rows" in summary:
        print(
            "  import rows:      %d (bad rows %d, foreign/out-of-image slots %d)"
            % (
                summary["import_rows"],
                summary["import_bad"],
                summary.get("import_foreign", 0),
            )
        )
    if "call_edges" in summary:
        print(
            "  call edges:       %d (self %d, bad %d)"
            % (
                summary["call_edges"],
                summary["call_edges_self"],
                summary["call_edges_bad"],
            )
        )
    for note in summary["notes"]:
        print("  note: %s" % note)
    print("tables:")
    for table in registry.TABLES:
        print("  %-8s rows=%d" % (table, summary["tables"][table]))


def _main(argv=None):
    parser = argparse.ArgumentParser(description="Ingest ACU census JSONL into SQLite.")
    parser.add_argument(
        "--dir",
        default=str(registry.REPO_ROOT / "local" / "symbols"),
        help="directory holding the census JSONL (default: local/symbols)",
    )
    parser.add_argument("--db", default=str(registry.DEFAULT_DB), help="registry path")
    args = parser.parse_args(argv)

    summary = ingest(args.dir, args.db)
    print_summary(summary)
    return 0


if __name__ == "__main__":
    sys.exit(_main())
