"""Hermetic tests for the symbol registry tooling (tools/symbols/).

No network, no dependency on local/symbols/acu_symbols.sqlite, no absolute path
outside tempfile.  Four synthetic functions exercise one rule each:
a jmp-only thunk, a compiler guard, an import stub and a bare row that must stay
unknown.

    py -3 -m unittest tools.test_symbols -v
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.symbols import classify, coverage, db, ingest  # noqa: E402

FUNCTIONS = [
    {
        "rva": "00001000",
        "end": "00001005",
        "size": 5,
        "flags": 0,
        "thunk": False,
        "tail": False,
        "lib": False,
        "seg": ".text",
        "name": "sub_1000",
        "callers": 0,
        "callees": 0,
        "strings": 0,
        "ext_calls": 0,
        "import_calls": 0,
        "data_refs_in": 0,
        "blocks": 1,
        "insns": 1,
        "first": "e9",
        "mnem0": "jmp",
        "import_stub": False,
        "jump_target": "00002000",
    },
    {
        "rva": "00002000",
        "end": "00002010",
        "size": 16,
        "flags": 0,
        "thunk": False,
        "tail": False,
        "lib": False,
        "seg": ".text",
        "name": "_guard_dispatch_icall_nop",
        "callers": 3,
        "callees": 0,
        "strings": 0,
        "ext_calls": 0,
        "import_calls": 0,
        "data_refs_in": 1,
        "blocks": 1,
        "insns": 3,
        "first": "48",
        "mnem0": "mov",
        "import_stub": False,
        "jump_target": None,
    },
    {
        "rva": "00003000",
        "end": "00003006",
        "size": 6,
        "flags": 0,
        "thunk": True,
        "tail": False,
        "lib": False,
        "seg": ".text",
        "name": "sub_3000",
        "callers": 2,
        "callees": 0,
        "strings": 0,
        "ext_calls": 0,
        "import_calls": 1,
        "data_refs_in": 0,
        "blocks": 1,
        "insns": 1,
        "first": "ff25",
        "mnem0": "jmp",
        "import_stub": True,
        "jump_target": None,
    },
    {
        "rva": "00004000",
        "end": "000040c8",
        "size": 200,
        "flags": 0,
        "thunk": False,
        "tail": False,
        "lib": False,
        "seg": ".text",
        "name": "sub_4000",
        "callers": 0,
        "callees": 0,
        "strings": 0,
        "ext_calls": 0,
        "import_calls": 0,
        "data_refs_in": 0,
        "blocks": 5,
        "insns": 60,
        "first": "55",
        "mnem0": "push",
        "import_stub": False,
        "jump_target": None,
    },
]


class SymbolsCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.db_path = self.dir / "acu_symbols.sqlite"
        self.functions_path = self.dir / "functions.jsonl"
        with open(self.functions_path, "w", encoding="utf-8") as handle:
            for record in FUNCTIONS:
                handle.write(json.dumps(record) + "\n")
        db.init(self.db_path)
        self.summary = ingest.ingest(self.dir, self.db_path)

    def tearDown(self):
        self.tmp.cleanup()

    def _classify(self):
        rows = classify.load_rows_from_db(self.db_path)
        strings = classify.load_strings_from_db(self.db_path)
        return classify.classify(rows, strings, self.db_path)

    def _bucket_map(self):
        conn = db.connect(self.db_path)
        try:
            return {
                rva: (bucket, reason)
                for rva, bucket, reason in conn.execute(
                    "SELECT rva, bucket, bucket_reason FROM function"
                )
            }
        finally:
            conn.close()

    def test_ingest_writes_four_rows(self):
        self.assertEqual(self.summary["functions_rows"], 4)
        self.assertEqual(self.summary["tables"]["function"], 4)
        conn = db.connect(self.db_path)
        try:
            row = conn.execute(
                "SELECT canonical, name, confidence, evidence, status FROM function"
                " WHERE rva = ?",
                (0x1000,),
            ).fetchone()
        finally:
            conn.close()
        self.assertEqual(row[0], "sub_1000")
        self.assertIsNone(row[1])
        self.assertEqual(row[2], "hypothesis")
        self.assertIn("functions.jsonl", row[3])
        self.assertIn("sha256=", row[3])
        self.assertEqual(row[4], "open")

    def test_ingest_is_idempotent_and_keeps_buckets(self):
        self._classify()
        before = self._bucket_map()
        ingest.ingest(self.dir, self.db_path)
        after = self._bucket_map()
        self.assertEqual(before, after)
        self.assertEqual(len(after), 4)

    def test_buckets(self):
        self._classify()
        buckets = self._bucket_map()
        self.assertEqual(buckets[0x1000][0], "thunk")
        self.assertEqual(buckets[0x2000][0], "compiler")
        self.assertEqual(buckets[0x3000][0], "import_stub")
        self.assertEqual(buckets[0x4000][0], "unknown")
        for bucket, reason in buckets.values():
            self.assertTrue(reason.startswith("rule."), (bucket, reason))

    def test_import_stub_wins_over_thunk(self):
        self._classify()
        self.assertEqual(self._bucket_map()[0x3000], ("import_stub", "rule.import_stub"))

    def test_histogram_sums_to_four(self):
        result = self._classify()
        rows = classify.histogram_rows(result)
        self.assertEqual(sum(row["count"] for row in rows), 4)
        self.assertEqual(result["total"], 4)
        # deterministic: sorted by count desc then bucket name
        pairs = [(row["count"], row["bucket"]) for row in rows]
        self.assertEqual(pairs, sorted(pairs, key=lambda p: (-p[0], p[1])))

    def test_check_reports_one_unclassified(self):
        self._classify()
        result = coverage.check(self.db_path, self.dir)
        self.assertTrue(result["ok"], result["lines"])
        stats = result["stats"]
        unclassified = stats["unclassified_null"] + stats["unclassified_unknown"]
        self.assertEqual(unclassified, 1)
        self.assertEqual(stats["unnamed_without_reason"], 0)
        self.assertEqual(stats["functions"], 4)

    def test_check_exit_codes(self):
        self._classify()
        self.assertEqual(coverage._main(["--check", "--db", str(self.db_path), "--dir", str(self.dir)]), 0)

    def test_report_incomplete(self):
        self._classify()
        result = coverage.report(self.db_path)
        self.assertEqual(result["verdict"], "INCOMPLETE")
        names = {item["name"]: item for item in result["requirements"]}
        self.assertEqual(names["unknown bucket"]["actual"], 1)
        self.assertEqual(result["stats"]["functions"], 4)

    def test_json_output_is_stable(self):
        first = json.dumps(classify.result_json(self._classify()), sort_keys=True)
        second = json.dumps(classify.result_json(self._classify()), sort_keys=True)
        self.assertEqual(first, second)
        payload = json.loads(first)
        self.assertEqual(payload["total"], 4)

    def test_empty_registry_is_not_a_failure(self):
        empty = self.dir / "empty.sqlite"
        result = coverage.check(empty, self.dir)
        self.assertEqual(result["stats"]["functions"], 0)
        # functions.jsonl exists with rows but the registry is empty -> real FAIL
        self.assertFalse(result["ok"])

        other = Path(self.tmp.name) / "nosuchdir"
        result = coverage.check(other / "none.sqlite", other)
        self.assertTrue(result["ok"])
        self.assertEqual(result["stats"]["functions"], 0)


if __name__ == "__main__":
    unittest.main()
