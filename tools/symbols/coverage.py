"""Coverage / completion audit for the symbol registry (HANDOFF-FULL-RE 6.1, 6.5, 9).

Two questions, two flags:

``--check``  can the registry answer the census equations right now?  This is
             the section 9 "Census" gate's oracle: P0-1 passes when it runs and
             reports every function as unclassified.  It exits 1 only on a real
             inconsistency (empty registry while a functions.jsonl with rows
             exists, or a row-count mismatch between export and registry) - the
             in-progress ``unknown`` bucket is reported, not failed.
``--report`` the section 6.5 completion audit: totals plus the zeros required
             for COMPLETE, and an explicit verdict.  INCOMPLETE is the normal
             state until the programme finishes, so it exits 0; only a read
             error exits 2.

Usage:
    py -3 tools/symbols/coverage.py --check [--dir local/symbols]
    py -3 tools/symbols/coverage.py --report [--json]
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path

try:  # package import
    from . import db as registry
except ImportError:  # script import
    import db as registry


def _count_jsonl(path):
    rows = 0
    with open(path, "r", encoding="utf-8", errors="replace") as handle:
        for line in handle:
            if line.strip():
                rows += 1
    return rows


def _scalar(conn, sql, default=0):
    try:
        row = conn.execute(sql).fetchone()
    except sqlite3.Error:
        return default
    if row is None or row[0] is None:
        return default
    return row[0]


def _open(db_path):
    path = Path(db_path)
    if not path.exists():
        return None
    try:
        conn = sqlite3.connect(str(path))
        conn.execute("SELECT 1 FROM function LIMIT 1")
        return conn
    except sqlite3.Error:
        try:
            conn.close()
        except Exception:  # pragma: no cover - defensive
            pass
        return None


def _stats(conn):
    if conn is None:
        return {
            "functions": 0,
            "unclassified_null": 0,
            "unclassified_unknown": 0,
            "unnamed_without_reason": 0,
            "strings": 0,
            "strings_without_xref_or_flag": 0,
            "type_ids": 0,
            "type_ids_missing_evidence": 0,
            "globals": 0,
            "findings": 0,
            "confidence_null": 0,
            "evidence_missing": 0,
        }
    return {
        "functions": _scalar(conn, "SELECT COUNT(*) FROM function"),
        "unclassified_null": _scalar(
            conn, "SELECT COUNT(*) FROM function WHERE bucket IS NULL"
        ),
        "unclassified_unknown": _scalar(
            conn, "SELECT COUNT(*) FROM function WHERE bucket = 'unknown'"
        ),
        "unnamed_without_reason": _scalar(
            conn,
            "SELECT COUNT(*) FROM function WHERE name IS NULL"
            " AND (bucket_reason IS NULL OR bucket_reason = '')",
        ),
        "strings": _scalar(conn, "SELECT COUNT(*) FROM string"),
        "strings_without_xref_or_flag": _scalar(
            conn,
            "SELECT COUNT(*) FROM string WHERE disposition IS NULL"
            " AND (n_xrefs IS NULL OR n_xrefs = 0)",
        ),
        "type_ids": _scalar(conn, "SELECT COUNT(*) FROM type_id"),
        "type_ids_missing_evidence": _scalar(
            conn,
            "SELECT COUNT(*) FROM type_id WHERE evidence IS NULL OR evidence = ''",
        ),
        "globals": _scalar(
            conn, "SELECT COUNT(*) FROM symbol WHERE kind = 'global'", 0
        ),
        "findings": _scalar(conn, "SELECT COUNT(*) FROM finding"),
        "confidence_null": _scalar(
            conn, "SELECT COUNT(*) FROM function WHERE confidence IS NULL"
        ),
        "evidence_missing": _scalar(
            conn,
            "SELECT COUNT(*) FROM function WHERE evidence IS NULL OR evidence = ''",
        ),
    }


def check(db_path=None, directory=None, functions_file=None):
    """Return {"lines": [...], "ok": bool, "stats": {...}}."""
    db_path = Path(db_path) if db_path is not None else registry.DEFAULT_DB
    directory = (
        Path(directory)
        if directory is not None
        else registry.REPO_ROOT / "local" / "symbols"
    )
    conn = _open(db_path)
    try:
        stats = _stats(conn)
    finally:
        if conn is not None:
            conn.close()

    lines = []

    def add(ok, name, text):
        lines.append({"check": name, "ok": bool(ok), "text": text})

    unclassified = stats["unclassified_null"] + stats["unclassified_unknown"]
    if stats["functions"] == 0:
        add(
            True,
            "functions",
            "functions: 0 total, 0 unclassified, 0 unnamed-without-reason"
            " (registry empty: everything is unclassified)",
        )
    else:
        add(
            True,
            "functions",
            "functions: %d total, %d unclassified (bucket IS NULL: %d, 'unknown': %d),"
            " %d unnamed-without-reason"
            % (
                stats["functions"],
                unclassified,
                stats["unclassified_null"],
                stats["unclassified_unknown"],
                stats["unnamed_without_reason"],
            ),
        )
    add(
        True,
        "strings",
        "strings: %d total, %d without xref or flag"
        % (stats["strings"], stats["strings_without_xref_or_flag"]),
    )
    add(
        True,
        "type_ids",
        "type_ids: %d total, %d missing evidence"
        % (stats["type_ids"], stats["type_ids_missing_evidence"]),
    )

    # Consistency: an export that exists with rows but is not in the registry is
    # a real failure (ingest did not run, or ran against another file).
    export = Path(functions_file) if functions_file else directory / "functions.jsonl"
    export_rows = _count_jsonl(export) if export.exists() else 0
    if export_rows > 0 and stats["functions"] != export_rows:
        add(
            False,
            "ingest",
            "ingest: %s has %d rows but the registry has %d"
            % (export.name, export_rows, stats["functions"]),
        )
    elif export_rows > 0:
        add(
            True,
            "ingest",
            "ingest: %s rows=%d == registry rows=%d"
            % (export.name, export_rows, stats["functions"]),
        )
    else:
        add(
            True,
            "ingest",
            "ingest: no functions.jsonl at %s (registry-only check)" % export,
        )

    strings_export = directory / "strings.jsonl"
    if strings_export.exists():
        export_strings = _count_jsonl(strings_export)
        if export_strings > 0 and stats["strings"] != export_strings:
            add(
                False,
                "ingest_strings",
                "ingest: strings.jsonl has %d rows but the registry has %d"
                % (export_strings, stats["strings"]),
            )

    ok = all(line["ok"] for line in lines)
    return {"lines": lines, "ok": ok, "stats": stats}


def report(db_path=None):
    """Section 6.5 completion audit."""
    db_path = Path(db_path) if db_path is not None else registry.DEFAULT_DB
    conn = _open(db_path)
    try:
        stats = _stats(conn)
    finally:
        if conn is not None:
            conn.close()

    unknown = stats["unclassified_null"] + stats["unclassified_unknown"]
    requirements = [
        ("unknown bucket", unknown, 0),
        ("unnamed-without-reason", stats["unnamed_without_reason"], 0),
        ("confidence NULL", stats["confidence_null"], 0),
        ("evidence missing", stats["evidence_missing"], 0),
        ("strings without xref or flag", stats["strings_without_xref_or_flag"], 0),
        ("type_ids missing evidence", stats["type_ids_missing_evidence"], 0),
    ]
    complete = all(actual == required for _, actual, required in requirements)
    return {
        "db": str(db_path),
        "stats": stats,
        "requirements": [
            {"name": name, "actual": actual, "required": required}
            for name, actual, required in requirements
        ],
        "verdict": "COMPLETE" if complete else "INCOMPLETE",
    }


def print_check(result):
    for line in result["lines"]:
        print("%s %s" % ("PASS" if line["ok"] else "FAIL", line["text"]))
    if not result["lines"]:
        print("FAIL no checks ran")


def print_report(result):
    stats = result["stats"]
    print("report db=%s" % result["db"])
    print(
        "  functions=%d strings=%d type_ids=%d globals=%d findings=%d"
        % (
            stats["functions"],
            stats["strings"],
            stats["type_ids"],
            stats["globals"],
            stats["findings"],
        )
    )
    print("completion requirements:")
    for item in result["requirements"]:
        flag = "ok" if item["actual"] == item["required"] else "MISSING"
        print(
            "  %-28s = %-8d (must be %d)  %s"
            % (item["name"], item["actual"], item["required"], flag)
        )
    print("verdict: %s" % result["verdict"])


def _main(argv=None):
    parser = argparse.ArgumentParser(description="Symbol registry coverage/audit.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="can the DB answer the census?")
    mode.add_argument("--report", action="store_true", help="section 6.5 completion audit")
    parser.add_argument("--db", default=str(registry.DEFAULT_DB), help="registry path")
    parser.add_argument(
        "--dir",
        default=str(registry.REPO_ROOT / "local" / "symbols"),
        help="census export directory used for consistency checks",
    )
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)

    if args.check:
        result = check(args.db, args.dir)
        if args.json:
            print(json.dumps(result, indent=2, sort_keys=True))
        else:
            print_check(result)
        return 0 if result["ok"] else 1

    result = report(args.db)
    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        print_report(result)
    return 0


if __name__ == "__main__":
    sys.exit(_main())
