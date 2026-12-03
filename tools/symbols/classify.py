"""Cheap bucket classifier over census function rows (HANDOFF-FULL-RE 7.4).

Authoritative taxonomy: docs/HANDOFF-FULL-RE.md section 7.4.  Test order
matters, first match wins.  Every assignment carries a machine-readable
``bucket_reason`` of the form ``rule.<name>[.<detail>]`` so the histogram can be
audited rule by rule.

Every bucket label here is a *candidate*, produced from cheap features only
(size, thunk/import flags, string refs, call degree, instruction counts).  It is
not proof of provenance, and section 7.4's ``game`` bucket is the weakest of the
set: ``rule.game_string_anchor`` only claims "this function references at least
one >=8 character string that no library signature matched".  Decompile :game
and :unknown before trusting either label.

Usage:
    py -3 tools/symbols/classify.py --db PATH [--apply] [--force]
    py -3 tools/symbols/classify.py --functions functions.jsonl [--strings strings.jsonl]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

try:  # package import
    from . import db as registry
except ImportError:  # script import
    import db as registry

# --- rule 3: compiler / EH / security glue -----------------------------------

COMPILER_PATTERNS = (
    ("guard", r"^_?guard_"),
    ("security", r"^__security_"),
    ("eh", r"^_?except_handler"),
    ("cxxframehandler", r"^_?cxxframehandler"),
    ("catch", r"catch\$"),
    ("finally", r"finally\$"),
    ("vector_dtor", r"vector deleting destructor"),
    ("scalar_dtor", r"scalar deleting destructor"),
    ("watson", r"^_?invoke_watson"),
    ("gshandler", r"^__gshandlercheck"),
    ("adjustor", r"^_?adjustor"),
    ("std_throw", r"^_?std_?throw"),
    ("rtc", r"^_rtc"),
    ("chkstk", r"^_?chkstk"),
    ("security_cookie", r"^_?security_init_cookie"),
)

COMPILER_RES = tuple(
    (tag, re.compile(pattern, re.IGNORECASE)) for tag, pattern in COMPILER_PATTERNS
)

# --- rule 4: curated MSVC CRT names (compare raw and underscore-stripped) -----

CRT_NAMES = frozenset(
    """
    malloc calloc realloc free _expand _msize _aligned_malloc _aligned_free
    memcpy memmove memset memcmp memchr memccpy memcpy_s memmove_s
    strlen strcmp strncmp strcpy strcpy_s strncpy strncpy_s strcat strncat
    strchr strrchr strstr strspn strcspn strtok strtok_s strdup strnlen
    strerror strcoll strxfrm stricmp strnicmp strlwr strupr strrev strnset strset
    wcslen wcscmp wcsncpy wcscpy wcscat wcsstr wcschr wcsrchr
    printf fprintf sprintf snprintf sprintf_s vsprintf vsnprintf vprintf
    vfprintf printf_s fprintf_s scanf sscanf fscanf
    puts putchar getchar fputc fgetc fputs fgets fopen fclose fread fwrite
    fflush fseek ftell fsetpos fgetpos freopen remove rename tmpfile tmpnam perror
    atoi atol atof atoll strtol strtoul strtod strtof strtold strtoll strtoull
    itoa ltoa ultoa qsort bsearch abs labs llabs div ldiv lldiv
    rand srand rand_s time clock difftime mktime localtime gmtime
    strftime asctime ctime exit abort atexit system getenv putenv setenv
    localeconv setlocale isalpha isdigit isalnum isspace isupper islower
    ispunct isxdigit isprint iscntrl isgraph toupper tolower toascii
    signal raise longjmp setjmp operatornew operatordelete
    purecall initterm initterm_e getptd amsg_exit cinit doexit
    calloc_impl heap_alloc heap_free get_heap_handle fpieee_flt
    controlfp controlfp_s fpreset invalid_parameter_handler
    type_info name_dot_dtor
    """.split()
)

# --- rule 5/6: library string anchors ---------------------------------------

HAVOK_STRING_RES = (
    re.compile(r"(?i)havok"),
    re.compile(r"^hk[A-Z]"),
    re.compile(r"(?i)\bhk[a-z]+::"),
)
HAVOK_NAME_RE = re.compile(r"^hk")
OTHER_LIBRARY_RE = re.compile(
    r"(?i)zlib|inflate|scaleform|gfx|wwise|ak::|fmod|lua_|physx|d3d1[12]|dxgi"
    r"|xinput|steam_api|uplay|ubisoft"
)
# Recovered names of statically-linked third-party routines (ACU-RE-0043).
LIBRARY_NAME_RE = re.compile(r"^(curl_|Curl_|zlib_|inflate|deflate|hk[A-Z]|_?lua[A-Z_]|FMOD|Wwise)", re.I)

# Strings that look like CRT/runtime chatter rather than game data.  Used only
# to keep rule 8 from calling "malloc.c" a game anchor.
CRT_STRING_RE = re.compile(
    r"(?i)\b(memcpy|memmove|memset|malloc|calloc|realloc|free|strlen|strcpy|strncpy"
    r"|strcmp|printf|sprintf|snprintf|qsort|assert|operator new|operator delete"
    r"|invalid parameter|pure virtual|runtime error)\b"
)

# --- rule 7: names ----------------------------------------------------------

TEMPLATE_NAME_RE = re.compile(r"^_?\?")
STD_NAME_RE = re.compile(r"^std::")

VALID_BUCKETS = (
    "import_stub",
    "thunk",
    "compiler",
    "crt",
    "library:havok",
    "library:other",
    "stl",
    "game",
    "unknown",
)


def looks_like_havok(text):
    return any(pattern.search(text) for pattern in HAVOK_STRING_RES)


def string_is_library_or_crt(text):
    if OTHER_LIBRARY_RE.search(text) or looks_like_havok(text):
        return True
    if CRT_STRING_RE.search(text):
        return True
    lowered = text.strip().lower()
    return lowered in CRT_NAMES


def classify_row(row, host_strings):
    """Return (bucket, bucket_reason) for one normalised row.

    Name tests run over both the recovered ``name`` (once a finding promotes it)
    and ``canonical`` (IDA's current name, e.g. ``_guard_dispatch_icall_nop`` or
    ``?foo@std@@...``).  Ingest stores the census name in ``canonical`` and
    leaves ``name`` NULL until a finding promotes it, so testing only ``name``
    would classify every row as anonymous.
    """
    name_candidates = []
    for candidate in (row.get("name"), row.get("canonical")):
        if candidate and candidate not in name_candidates:
            name_candidates.append(candidate)

    # 1. import_stub
    if row.get("is_import_stub"):
        return "import_stub", "rule.import_stub"

    # 1b. not_a_function (§0's "not_a_function(reclassified)" term).
    # A single instruction that cannot execute in 64-bit *user mode* means IDA
    # decoded data as code. MSVC never emits far returns; hlt/iret are
    # privileged. Evidence: bytes at the start + n_insns==1.
    mnem0 = (row.get("mnem0") or "").lower()
    if ((row.get("size") or 0) <= 8 and (row.get("n_insns") or 0) == 1
            and mnem0 in ("retf", "retfq", "iret", "iretd", "iretq", "hlt")):
        return "not_a_function", "rule.not_a_function.invalid_x64_opcode"

    # 2. thunk
    if row.get("is_thunk"):
        return "thunk", "rule.thunk.flag"
    if (
        (row.get("size") or 0) <= 8
        and (row.get("n_insns") or 0) == 1
        and mnem0 in ("jmp", "jmpq")
    ):
        return "thunk", "rule.thunk.jmp"

    # 3. compiler
    for name in name_candidates:
        for tag, pattern in COMPILER_RES:
            if pattern.search(name):
                return "compiler", "rule.compiler.%s" % tag

    # 4. crt
    for name in name_candidates:
        lowered = name.lower()
        stripped = lowered.lstrip("_")
        if lowered in CRT_NAMES:
            return "crt", "rule.crt.%s" % stripped
        if stripped in CRT_NAMES:
            return "crt", "rule.crt.%s" % stripped

    # 5/6. library anchors from referenced strings (havok before other)
    texts = host_strings.get(row.get("rva"), ())
    for text in texts:
        if looks_like_havok(text):
            return "library:havok", "rule.library.havok_string"
    for name in name_candidates:
        if HAVOK_NAME_RE.match(name):
            return "library:havok", "rule.library.havok_name"
    for text in texts:
        if OTHER_LIBRARY_RE.search(text):
            return "library:other", "rule.library.other_string"
    # Named statically-linked third-party routines (ACU-RE-0043): once a name is
    # recovered for a library function, the name is stronger than its strings.
    for name in name_candidates:
        if LIBRARY_NAME_RE.match(name):
            return "library:other", "rule.library.other_name"

    # 7. stl: numeric conditions are mandatory; the name test is an OR
    n_strings = row.get("n_strings") or 0
    n_import_calls = row.get("n_import_calls") or 0
    n_insns = row.get("n_insns") or 0
    n_blocks = row.get("n_blocks") or 0
    if (
        n_strings == 0
        and n_import_calls == 0
        and 8 <= n_insns <= 400
        and n_insns > 0
        and n_blocks >= 2
    ):
        for name in name_candidates:
            if TEMPLATE_NAME_RE.search(name):
                return "stl", "rule.stl.template_name"
            if STD_NAME_RE.search(name):
                return "stl", "rule.stl.std_name"

    # 8. game (candidate only): a real, non-library string anchor of >=8 chars
    for text in texts:
        if len(text) >= 8 and not string_is_library_or_crt(text):
            return "game", "rule.game_string_anchor"

    # 9. unknown -- with a sub-reason for classes the next pass can dispose of
    # quickly (single ret/nop at <=8 bytes: nullsub or padding, not yet decided).
    if (row.get("size") or 0) <= 8 and (row.get("n_insns") or 0) == 1 \
            and mnem0 in ("retn", "retnq", "nop"):
        return "unknown", "rule.unknown.single_ret_or_nop"
    return "unknown", "rule.unknown"


def load_rows_from_db(db_path):
    conn = registry.connect(db_path)
    try:
        cursor = conn.execute(
            "SELECT rva, name, canonical, size, n_insns, n_blocks, n_strings,"
            " n_import_calls, is_import_stub, is_thunk, mnem0, bucket FROM function"
        )
        rows = []
        for record in cursor:
            rows.append(
                {
                    "rva": record[0],
                    "name": record[1],
                    "canonical": record[2],
                    "size": record[3],
                    "n_insns": record[4],
                    "n_blocks": record[5],
                    "n_strings": record[6],
                    "n_import_calls": record[7],
                    "is_import_stub": record[8],
                    "is_thunk": record[9],
                    "mnem0": record[10],
                    "bucket_now": record[11],
                }
            )
        return rows
    finally:
        conn.close()


def load_strings_from_db(db_path):
    conn = registry.connect(db_path)
    try:
        hosts = {}
        for rva, text in conn.execute(
            "SELECT host_rva, text FROM string WHERE host_rva IS NOT NULL"
            " AND text IS NOT NULL"
        ):
            hosts.setdefault(rva, []).append(text)
        return hosts
    finally:
        conn.close()


def _int(value):
    if value is None:
        return None
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    text = str(value).strip()
    if not text:
        return None
    try:
        return int(text, 16) if not text.startswith(("0x", "0X")) else int(text, 16)
    except ValueError:
        return None


def load_rows_from_jsonl(path):
    rows = []
    with open(path, "r", encoding="utf-8", errors="replace") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            record = json.loads(line)
            rows.append(
                {
                    "rva": _int(record.get("rva")),
                    "name": None,
                    "canonical": record.get("name"),
                    "size": _int(record.get("size")),
                    "n_insns": _int(record.get("insns")),
                    "n_blocks": _int(record.get("blocks")),
                    "n_strings": _int(record.get("strings")),
                    "n_import_calls": _int(record.get("import_calls")),
                    "is_import_stub": record.get("import_stub"),
                    "is_thunk": record.get("thunk"),
                    "mnem0": record.get("mnem0"),
                    "bucket_now": None,
                }
            )
    return rows


def load_strings_from_jsonl(path):
    hosts = {}
    with open(path, "r", encoding="utf-8", errors="replace") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            record = json.loads(line)
            host = _int(record.get("host"))
            text = record.get("text")
            if host is not None and text is not None:
                hosts.setdefault(host, []).append(text)
    return hosts


# Buckets produced by tools/symbols/dispose.py and label_slots.py. The cheap
# classifier owns only its own rules and must not overwrite these on --force.
DISPOSITION_BUCKETS = ("fptr_table_member", "unreferenced_anonymous")


def classify(rows, host_strings, apply_to_db=None, force=False):
    """Classify every row; optionally write bucket/reason to the registry."""
    assignments = []
    histogram = {}
    reasons = {}
    unnamed = {}
    protected = 0
    written = 0

    for row in rows:
        bucket, reason = classify_row(row, host_strings)
        current = row.get("bucket_now")
        assignments.append((bucket, reason, row))
        histogram[bucket] = histogram.get(bucket, 0) + 1
        reasons.setdefault(bucket, {})
        reasons[bucket][reason] = reasons[bucket].get(reason, 0) + 1
        if not row.get("name"):
            unnamed[bucket] = unnamed.get(bucket, 0) + 1
        if current not in (None, "", "unknown") and current != bucket:
            protected += 1

    if apply_to_db is not None:
        conn = registry.connect(apply_to_db)
        try:
            with conn:
                updates = []
                for bucket, reason, row in assignments:
                    if row.get("rva") is None:
                        continue
                    current = row.get("bucket_now")
                    # Downstream dispositions (dispose.py / label_slots.py) are not
                    # the classifier's to overwrite, even with --force.
                    if current in DISPOSITION_BUCKETS:
                        continue
                    if not force and current not in (None, "", "unknown"):
                        if current != bucket:
                            continue  # a differing bucket is history; keep it
                        # same bucket -> refresh the reason only
                    updates.append((bucket, reason, row["rva"]))
                    if len(updates) >= 20000:
                        if force:
                            conn.executemany(
                                "UPDATE function SET bucket=?, bucket_reason=?"
                                " WHERE rva=?",
                                updates,
                            )
                        else:
                            conn.executemany(
                                "UPDATE function SET bucket=?, bucket_reason=?"
                                " WHERE rva=? AND (bucket IS NULL OR bucket='unknown')",
                                updates,
                            )
                        written += len(updates)
                        updates = []
                if updates:
                    if force:
                        conn.executemany(
                            "UPDATE function SET bucket=?, bucket_reason=? WHERE rva=?",
                            updates,
                        )
                    else:
                        conn.executemany(
                            "UPDATE function SET bucket=?, bucket_reason=?"
                            " WHERE rva=? AND (bucket IS NULL OR bucket='unknown')",
                            updates,
                        )
                    written += len(updates)
        finally:
            conn.close()
        # The histogram above counts *rule assignments*; downstream dispositions
        # (dispose.py / label_slots.py) change the stored buckets. Print the DB.
        conn = registry.connect(apply_to_db)
        try:
            print("db bucket histogram (authoritative, after dispositions):")
            for b, n in conn.execute(
                    "SELECT bucket, COUNT(*) FROM function GROUP BY bucket ORDER BY 2 DESC"):
                print("  %-24s %d" % (b, n))
        finally:
            conn.close()

    return {
        "total": len(rows),
        "histogram": histogram,
        "reasons": reasons,
        "unnamed": unnamed,
        "protected_differing": protected,
        "written": written,
        "force": force,
    }


def histogram_rows(result):
    total = result["total"]
    ordered = sorted(
        result["histogram"].items(), key=lambda item: (-item[1], item[0])
    )
    out = []
    for bucket, count in ordered:
        pct = (100.0 * count / total) if total else 0.0
        out.append(
            {
                "bucket": bucket,
                "count": count,
                "pct": round(pct, 1),
                "unnamed": result["unnamed"].get(bucket, 0),
            }
        )
    return out


def reason_rows(result, top=10):
    out = {}
    for bucket in sorted(result["reasons"]):
        items = sorted(result["reasons"][bucket].items(), key=lambda kv: (-kv[1], kv[0]))
        out[bucket] = [{"reason": r, "count": n} for r, n in items[:top]]
    return out


def print_result(result, top=10):
    rows = histogram_rows(result)
    print("%-16s %8s %7s %9s" % ("bucket", "count", "%", "unnamed"))
    for row in rows:
        print(
            "%-16s %8d %6.1f%% %9d"
            % (row["bucket"], row["count"], row["pct"], row["unnamed"])
        )
    print("%-16s %8d %6.1f%% %9d" % ("TOTAL", result["total"], 100.0 if result["total"] else 0.0, sum(result["unnamed"].values())))
    print("")
    for bucket in sorted(result["reasons"]):
        print("reasons for %s (top %d):" % (bucket, top))
        items = sorted(result["reasons"][bucket].items(), key=lambda kv: (-kv[1], kv[0]))
        for reason, count in items[:top]:
            print("  %8d  %s" % (count, reason))
    if result["force"]:
        print("")
        print("apply: force=True, %d rows written" % result["written"])
    elif result["written"]:
        print("")
        print(
            "apply: %d rows written, %d rows kept their existing differing bucket"
            % (result["written"], result["protected_differing"])
        )


def result_json(result, top=10):
    return {
        "total": result["total"],
        "buckets": histogram_rows(result),
        "reasons": reason_rows(result, top),
        "protected_differing": result["protected_differing"],
        "written": result["written"],
        "force": result["force"],
    }


def _main(argv=None):
    parser = argparse.ArgumentParser(description="Cheap bucket classifier (7.4).")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--db", default=str(registry.DEFAULT_DB), help="registry path")
    source.add_argument(
        "--functions", help="dry run over a functions.jsonl (no DB required)"
    )
    parser.add_argument("--strings", help="strings.jsonl for --functions dry runs")
    parser.add_argument("--apply", action="store_true", help="write bucket+reason")
    parser.add_argument(
        "--force", action="store_true", help="overwrite a differing existing bucket"
    )
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)

    if args.functions:
        rows = load_rows_from_jsonl(args.functions)
        if args.strings:
            host_strings = load_strings_from_jsonl(args.strings)
        else:
            host_strings = {}
            if not args.json:
                print(
                    "note: no --strings given; string-anchored rules"
                    " (library:havok/other, game) cannot fire in this dry run",
                    file=sys.stderr,
                )
        target = None
    else:
        rows = load_rows_from_db(args.db)
        host_strings = load_strings_from_db(args.db)
        target = args.db if args.apply else None

    result = classify(rows, host_strings, target, force=args.force)
    if args.json:
        print(json.dumps(result_json(result), indent=2, sort_keys=True))
    else:
        print_result(result)
    return 0


if __name__ == "__main__":
    sys.exit(_main())
