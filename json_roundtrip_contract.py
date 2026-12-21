"""Check selected top-level JSON fields across a round trip."""
import argparse
import json
from pathlib import Path


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def bad_constant(value):
    raise ValueError(f"not a JSON number: {value}")


def load(path):
    value = json.loads(Path(path).read_text(encoding="utf-8-sig"),
                       object_pairs_hook=unique_object, parse_constant=bad_constant)
    if not isinstance(value, dict):
        raise ValueError(f"{path}: expected a JSON object")
    return value


def state(obj, field):
    if field not in obj:
        return "absent"
    return "null" if obj[field] is None else "value"


def compare(before, after, state_fields, ordered_fields):
    problems = []
    for field in state_fields:
        left, right = state(before, field), state(after, field)
        if left != right:
            problems.append(f"{field!r} state: {left} -> {right}")
    for field in ordered_fields:
        if not isinstance(before.get(field), dict) or not isinstance(after.get(field), dict):
            problems.append(f"{field!r}: expected an object on both sides")
            continue
        left, right = list(before[field]), list(after[field])
        if left != right:
            problems.append(f"{field!r} keys: {left!r} -> {right!r}")
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before")
    parser.add_argument("after")
    parser.add_argument("--state", action="append", default=[], metavar="FIELD")
    parser.add_argument("--ordered", action="append", default=[], metavar="FIELD")
    args = parser.parse_args()
    if not args.state and not args.ordered:
        parser.error("select at least one field with --state or --ordered")
    try:
        issues = compare(load(args.before), load(args.after), args.state, args.ordered)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"invalid input: {exc}\n")
    if issues:
        print(*issues, sep="\n")
        return 1
    print("OK: selected round-trip contracts match")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

