import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from json_roundtrip_contract import compare

ROOT = Path(__file__).parent


class MappedFieldsTests(unittest.TestCase):
    def test_mapping_keeps_exact_strings(self):
        before = {"topic": "evt.Mixed_1"}
        after = {"rows": [{"value": "evt.Mixed_1"}]}
        pairs = [("/topic", "/rows/0/value")]
        self.assertEqual(compare(before, after, [], [], mapped_pointers=pairs), [])
        after["rows"][0]["value"] = "Evt.Mixed 1"
        self.assertEqual(compare(before, after, [], [], mapped_pointers=pairs),
                         ["'/topic' -> '/rows/0/value': round-trip value changed"])

    def test_missing_paths_and_null_are_distinct(self):
        pairs = [("/a~1b", "/rows/0/v")]
        self.assertEqual(compare({"a/b": None}, {"rows": [{"v": None}]}, [], [], mapped_pointers=pairs), [])
        self.assertIn("round-trip path missing", compare({"a/b": None}, {}, [], [], mapped_pointers=pairs)[0])
        self.assertIn("baseline path missing", compare({}, {}, [], [], mapped_pointers=pairs)[0])

    def test_cli_exit_codes_and_two_mappings(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as folder:
            before, after = Path(folder) / "before.json", Path(folder) / "after.json"
            before.write_text(json.dumps({"topic": "one", "resource": 7}), encoding="utf-8")
            after.write_text(json.dumps({"rows": ["one", 7]}), encoding="utf-8")
            cmd = [sys.executable, "-B", str(ROOT / "json_roundtrip_contract.py"), str(before), str(after)]
            args = ["--map", "/topic", "/rows/0", "--map", "/resource", "/rows/1"]
            self.assertEqual(subprocess.run(cmd + args, capture_output=True).returncode, 0)
            after.write_text(json.dumps({"rows": ["one", "7"]}), encoding="utf-8")
            self.assertEqual(subprocess.run(cmd + args, capture_output=True).returncode, 1)
            self.assertEqual(subprocess.run(cmd + ["--map", "/topic"], capture_output=True).returncode, 2)
            self.assertEqual(subprocess.run(cmd + ["--map", "/topic", "rows"], capture_output=True).returncode, 2)
