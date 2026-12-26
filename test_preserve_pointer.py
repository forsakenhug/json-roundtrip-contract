import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).parent


class PreservePointerTests(unittest.TestCase):
    def run_cli(self, before, after, *paths):
        with tempfile.TemporaryDirectory() as name:
            root = pathlib.Path(name)
            for filename, value in (("before.json", before), ("after.json", after)):
                (root / filename).write_text(json.dumps(value), encoding="utf-8")
            return subprocess.run([sys.executable, "-B", str(ROOT / "json_roundtrip_contract.py"),
                                   str(root / "before.json"), str(root / "after.json"),
                                   *[token for path in paths for token in ("--preserve", path)]],
                                  capture_output=True, text=True)

    def test_lost_animation_flags_and_keyframes(self):
        baseline = {"layers": [{"threeDLayer": True, "position": {
            "dimensionsSeparated": True, "x": [{"time": 0, "value": 1}, {"time": 1, "value": 4}],
        }}]}
        actual = {"layers": [{"threeDLayer": False, "position": {"x": []}}]}
        pointers = ["/layers/0/threeDLayer", "/layers/0/position/dimensionsSeparated", "/layers/0/position/x"]
        bad = self.run_cli(baseline, actual, *pointers)
        self.assertEqual(bad.returncode, 1)
        self.assertIn("threeDLayer': round-trip value changed", bad.stdout)
        self.assertIn("dimensionsSeparated': round-trip path missing", bad.stdout)
        self.assertIn("position/x': round-trip value changed", bad.stdout)
        self.assertEqual(self.run_cli(baseline, baseline, *pointers).returncode, 0)

    def test_equal_objects_ignore_key_order_but_not_array_order(self):
        baseline = {"x": {"b": [1, 2], "a": None}}
        self.assertEqual(self.run_cli(baseline, {"x": {"a": None, "b": [1, 2]}}, "/x").returncode, 0)
        self.assertEqual(self.run_cli(baseline, {"x": {"a": None, "b": [2, 1]}}, "/x").returncode, 1)

    def test_boolean_is_not_a_number_and_does_not_leak_values(self):
        before = {"x": [True, "private sample"]}
        result = self.run_cli(before, {"x": [1, "different sample"]}, "/x")
        self.assertEqual(result.returncode, 1)
        self.assertNotIn("sample", result.stdout)

    def test_escaped_keys_and_object_numeric_keys(self):
        source = {"a/b": {"~": {"01": 3}}}
        self.assertEqual(self.run_cli(source, source, "/a~1b/~0/01").returncode, 0)

    def test_both_missing_cannot_pass_and_null_is_not_missing(self):
        self.assertIn("baseline path missing", self.run_cli({}, {}, "/x").stdout)
        self.assertIn("round-trip path missing", self.run_cli({"x": None}, {}, "/x").stdout)
        self.assertEqual(self.run_cli({"x": None}, {"x": None}, "/x").returncode, 0)

    def test_card_only_history_requires_empty_text_and_payload(self):
        sent = {"id": "fixture-2", "role": "assistant", "content": "",
                "card": {"type": "key_dates", "dates": ["2027-02-03"]}}
        paths = ("/id", "/role", "/content", "/card")
        replayed = {**sent, "card": {"dates": ["2027-02-03"], "type": "key_dates"}}
        self.assertEqual(self.run_cli(sent, replayed, *paths).returncode, 0)
        for changed in ({}, {**sent, "content": None},
                        {k: v for k, v in sent.items() if k != "card"},
                        {**sent, "card": {"type": "key_dates", "dates": []}}):
            with self.subTest(changed=changed):
                self.assertEqual(self.run_cli(sent, changed, *paths).returncode, 1)

    def test_invalid_pointer_and_noncanonical_index(self):
        source = {"x": [0]}
        self.assertEqual(self.run_cli(source, source, "/x/~2").returncode, 2)
        self.assertIn("baseline path missing", self.run_cli(source, source, "/x/00").stdout)

    def test_schedule_time_zone_survives_codec_round_trip(self):
        schedules = (
            {"kind": "once", "at": "2027-01-03T09:00:00"},
            {"kind": "weekly", "days": [1], "time": "09:00"},
            {"kind": "cron", "expression": "0 9 * * MON"},
        )
        wrap = lambda schedule: {"trigger": {"schedule": schedule}}
        zone_path = "/trigger/schedule/timeZone"
        for legacy in schedules:
            with self.subTest(kind=legacy["kind"]):
                fixed = {**legacy, "timeZone": "America/Sao_Paulo"}
                self.assertEqual(self.run_cli(wrap(fixed), wrap(fixed), zone_path).returncode, 0)
                self.assertEqual(self.run_cli(wrap(fixed), wrap(legacy), zone_path).returncode, 1)
                self.assertEqual(self.run_cli(wrap(legacy), wrap(legacy), "/trigger/schedule").returncode, 0)
                null_zone = {**legacy, "timeZone": None}
                self.assertEqual(
                    self.run_cli(wrap(legacy), wrap(null_zone), "/trigger/schedule").returncode, 1)
