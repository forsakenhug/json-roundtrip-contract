import pathlib
import subprocess
import sys
import unittest

from json_roundtrip_contract import compare, unique_object

ROOT = pathlib.Path(__file__).parent


def run(after, *args):
    return subprocess.run([sys.executable, "-B", str(ROOT / "json_roundtrip_contract.py"),
                           str(ROOT / "before.json"), str(ROOT / after), *args],
                          capture_output=True, text=True)


class RoundTripTests(unittest.TestCase):
    def test_reported_roundtrip(self):
        r = run("after.json", "--ordered", "choices", "--state", "when_false")
        self.assertEqual(r.returncode, 1)
        self.assertIn("'when_false' state: null -> absent", r.stdout)
        self.assertIn("['z', 'a', 'b'] -> ['z', 'b', 'a']", r.stdout)

    def test_positive(self):
        r = run("before.json", "--ordered", "choices", "--state", "when_false")
        self.assertEqual(r.returncode, 0)

    def test_missing_and_value_are_distinct(self):
        self.assertEqual(compare({}, {"x": 0}, ["x"], []), ["'x' state: absent -> value"])

    def test_order_opt_in(self):
        left, right = {"x": {"z": 0, "a": 1}}, {"x": {"a": 1, "z": 0}}
        self.assertEqual(compare(left, right, ["x"], []), [])

    def test_not_an_object(self):
        self.assertEqual(compare({"x": []}, {"x": {}}, [], ["x"]),
                         ["'x': expected an object on both sides"])

    def test_duplicate_keys_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            unique_object([("x", None), ("x", 1)])

    def test_requires_contract(self):
        self.assertEqual(run("before.json").returncode, 2)

