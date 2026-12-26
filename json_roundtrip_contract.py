"""Check selected JSON fields across a round trip."""
import argparse
import json
import re
from decimal import Decimal, DecimalException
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
                       object_pairs_hook=unique_object, parse_float=Decimal, parse_constant=bad_constant)
    if not isinstance(value, dict):
        raise ValueError(f"{path}: expected a JSON object")
    return value


def state(obj, field):
    if field not in obj:
        return "absent"
    return "null" if obj[field] is None else "value"


MISSING = object()


def pointer_parts(pointer):
    if not pointer.startswith("/") or re.search(r"~(?![01])", pointer):
        raise ValueError(f"invalid JSON Pointer {pointer!r}: expected /field or /field/0, with ~0 and ~1 escapes")
    return [segment.replace("~1", "/").replace("~0", "~") for segment in pointer[1:].split("/")]


def at_pointer(value, parts):
    for part in parts:
        if isinstance(value, dict):
            value = value.get(part, MISSING)
        elif isinstance(value, list) and re.fullmatch(r"0|[1-9][0-9]*", part):
            if len(part) > len(str(len(value))):
                return MISSING
            index = int(part)
            value = value[index] if index < len(value) else MISSING
        else:
            return MISSING
    return value


def same_value(left, right):
    if type(left) in (int, Decimal) and type(right) in (int, Decimal):
        return left == right
    if type(left) is not type(right):
        return False
    if isinstance(left, dict):
        return left.keys() == right.keys() and all(same_value(left[k], right[k]) for k in left)
    if isinstance(left, list):
        return len(left) == len(right) and all(same_value(a, b) for a, b in zip(left, right))
    return left == right



def compare(before, after, state_fields, ordered_fields, preserved_pointers=(), mapped_pointers=()):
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
    for source, destination in [*((p, p) for p in preserved_pointers), *mapped_pointers]:
        left = at_pointer(before, pointer_parts(source))
        right = at_pointer(after, pointer_parts(destination))
        label = repr(source) if source == destination else f"{source!r} -> {destination!r}"
        if left is MISSING:
            problems.append(f"{label}: baseline path missing")
        elif right is MISSING:
            problems.append(f"{label}: round-trip path missing")
        elif not same_value(left, right):
            problems.append(f"{label}: round-trip value changed")
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before")
    parser.add_argument("after")
    parser.add_argument("--state", action="append", default=[], metavar="FIELD")
    parser.add_argument("--ordered", action="append", default=[], metavar="FIELD")
    parser.add_argument("--preserve", action="append", default=[], metavar="JSON_POINTER")
    parser.add_argument("--map", action="append", nargs=2, default=[], metavar=("BEFORE_POINTER", "AFTER_POINTER"))
    args = parser.parse_args()
    if not (args.state or args.ordered or args.preserve or args.map):
        parser.error("select at least one field with --state, --ordered, --preserve or --map")
    try:
        issues = compare(load(args.before), load(args.after), args.state, args.ordered, args.preserve, args.map)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        parser.exit(2, f"invalid input: {exc}\n")
    if issues:
        print(*issues, sep="\n")
        return 1
    print("OK: selected round-trip contracts match")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

