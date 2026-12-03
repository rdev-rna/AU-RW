"""SQLite registry for the ACU.exe function/symbol census.

Schema source: docs/HANDOFF-FULL-RE.md section 7.5 (P0-1). The registry lives at
``local/symbols/acu_symbols.sqlite``; ``local/`` is gitignored, the DB is
generated and never committed.

Two deliberate deviations from the literal schema text, both forced by the
hand-off's own rules:

1. ``function.bucket`` is ``TEXT NOT NULL DEFAULT 'unknown'`` instead of plain
   ``TEXT NOT NULL``.  Ingest has to insert 215k rows before the classifier has
   run, and SQLite cannot hold NULL in a NOT NULL column.  The "no bucket yet"
   state is therefore spelled ``'unknown'`` - the same bucket section 7.4 says
   must reach zero.  Anything that asks for "unclassified" means
   ``bucket IS NULL OR bucket = 'unknown'``.
2. Rows are upserted (``ON CONFLICT(rva) DO UPDATE``) rather than blindly
   ``INSERT OR REPLACE``-ed, so a re-ingest cannot wipe registry-owned columns
   (``name``, ``bucket``, ``bucket_reason``, ``role``, ``subsystem``).  Section
   7.5: "``canonical`` is never overwritten" and promotion edits ``name``; a
   re-ingest that reset those columns would be a registry bug.

Usage:
    py -3 tools/symbols/db.py --init [--db PATH]
"""

from __future__ import annotations

import argparse
import os
import sqlite3
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB = REPO_ROOT / "local" / "symbols" / "acu_symbols.sqlite"

# Columns beyond the hand-off schema, all nullable.  They carry the census
# features the cheap classifier (7.4) needs so it can run straight off the DB.
SCHEMA = [
    """
    CREATE TABLE IF NOT EXISTS function (
      rva INTEGER PRIMARY KEY,           -- image base 0 in the IDB; live = module_base + rva
      size INTEGER,
      bucket TEXT NOT NULL DEFAULT 'unknown',
      bucket_reason TEXT,                -- machine-readable rule.<name>[.<detail>]
      subsystem TEXT,                    -- W-id from section 6.2, NULL until swept
      name TEXT,                         -- recovered name, NULL when anonymous
      canonical TEXT NOT NULL,           -- IDA's current name, e.g. sub_1000
      confidence TEXT NOT NULL,          -- hypothesis|observed|corroborated|verified|implemented
      role TEXT,                         -- entry|virtual|ctor|dtor|callback|worker|dispatcher|getter|stub
      evidence TEXT NOT NULL,            -- finding id + address/line/command
      status TEXT NOT NULL DEFAULT 'open',
      n_callers INTEGER,
      n_callees INTEGER,
      n_strings INTEGER,
      n_import_calls INTEGER,
      n_ext_calls INTEGER,
      n_insns INTEGER,
      n_blocks INTEGER,
      flags INTEGER,
      is_import_stub INTEGER,
      is_thunk INTEGER,
      first_bytes TEXT,
      mnem0 TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS symbol (
      id INTEGER PRIMARY KEY,
      kind TEXT,                         -- function|global|vtable|slot|type_id|struct|enum|string|import|export
      rva INTEGER,
      name TEXT,
      alias TEXT,
      confidence TEXT,
      evidence TEXT,
      finding_id TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS string (
      rva INTEGER PRIMARY KEY,
      text TEXT,
      n_xrefs INTEGER,
      host_rva INTEGER,
      disposition TEXT                   -- xref|unreferenced
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS type_id (
      id_hex TEXT PRIMARY KEY,
      name TEXT,
      size INTEGER,
      reader_rva INTEGER,
      index_count INTEGER,
      scan_count INTEGER,
      evidence TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS finding (
      id TEXT PRIMARY KEY,
      path TEXT,
      state TEXT,
      sha256 TEXT
    )
    """,
    "CREATE VIEW IF NOT EXISTS coverage AS "
    "SELECT bucket, COUNT(*) n, SUM(name IS NULL) unnamed FROM function GROUP BY bucket",
    "CREATE INDEX IF NOT EXISTS idx_function_bucket ON function(bucket)",
    "CREATE INDEX IF NOT EXISTS idx_function_rva ON function(rva)",
    "CREATE INDEX IF NOT EXISTS idx_string_host ON string(host_rva)",
    "CREATE INDEX IF NOT EXISTS idx_symbol_kind_rva ON symbol(kind, rva)",
]

TABLES = ("function", "symbol", "string", "type_id", "finding")


def connect(path=DEFAULT_DB):
    """Open the registry, creating the parent directory if needed."""
    path = Path(path)
    parent = path.parent
    if str(parent) and not parent.exists():
        parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init(path=DEFAULT_DB):
    """Create the schema if absent. Idempotent; returns the path used."""
    conn = connect(path)
    try:
        with conn:
            for stmt in SCHEMA:
                conn.execute(stmt)
    finally:
        conn.close()
    return Path(path)


def counts(path=DEFAULT_DB):
    """Row counts per table; missing tables count as 0."""
    out = {}
    conn = connect(path)
    try:
        for table in TABLES:
            try:
                out[table] = conn.execute("SELECT COUNT(*) FROM " + table).fetchone()[0]
            except sqlite3.Error:
                out[table] = 0
    finally:
        conn.close()
    return out


def _main(argv=None):
    parser = argparse.ArgumentParser(description="ACU symbol registry (SQLite).")
    parser.add_argument("--init", action="store_true", help="create schema (idempotent)")
    parser.add_argument("--db", default=str(DEFAULT_DB), help="registry path")
    args = parser.parse_args(argv)

    if not args.init:
        parser.print_help()
        return 0

    path = init(args.db)
    rows = counts(args.db)
    print("registry: %s" % path)
    for table in TABLES:
        print("  %-8s rows=%d" % (table, rows[table]))
    return 0


if __name__ == "__main__":
    sys.exit(_main())
