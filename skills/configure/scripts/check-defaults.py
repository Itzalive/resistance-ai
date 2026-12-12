#!/usr/bin/env python3
"""Check a .claude/resistance-engine.json against ../schema.json.

Usage: check-defaults.py [PATH]   (default: .claude/resistance-engine.json)

Prints one line per problem and exits 1 if there are any, else prints "OK" and exits 0.
Errors: the file isn't a JSON object, an unknown key, a wrong type (an integer below the key's
`minimum`, 0 unless set), a path outside the repository, and a value equal to its default (the
file holds only non-default values).
Standard library only.
"""

from __future__ import annotations

import json
import posixpath
import re
import sys
from pathlib import Path

SCHEMA = Path(__file__).resolve().parents[1] / "schema.json"


def path_problem(value: str) -> str | None:
    if not value.strip():
        return "is empty"
    if "\\" in value or value.startswith("/") or re.match(r"^[A-Za-z]:", value):
        return f"{value!r} must be a relative path inside the repository"
    if posixpath.normpath(value).split("/")[0] == "..":
        return f"{value!r} must be a relative path inside the repository"
    return None


def check_value(name: str, spec: dict, value: object) -> list[str]:
    kind = spec["type"]
    if kind in ("string", "path", "enum"):
        if not isinstance(value, str):
            return [f"{name}: must be a string, not {type(value).__name__}"]
        if kind == "string" and not value.strip():
            return [f"{name}: is empty"]
        if kind == "path" and (problem := path_problem(value)):
            return [f"{name}: {problem}"]
        if kind == "enum" and value not in spec["values"]:
            return [f"{name}: {value!r} is not one of {', '.join(spec['values'])}"]
    elif kind == "boolean":
        if not isinstance(value, bool):
            return [f"{name}: must be true or false, not {value!r}"]
    elif kind == "integer":
        minimum = spec.get("minimum", 0)
        if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
            return [f"{name}: must be a whole number, {minimum} or more, not {value!r}"]
    elif kind == "object":
        if not isinstance(value, dict):
            return [f"{name}: must be an object, not {type(value).__name__}"]
        return check_object(name + ".", spec["properties"], value)
    else:
        raise ValueError(f"schema: {name} has unknown type {kind!r}")
    if value == spec["default"]:
        return [f"{name}: {value!r} is the default; leave it out"]
    return []


def check_object(prefix: str, keys: dict, data: dict) -> list[str]:
    problems = []
    for key, value in data.items():
        if key not in keys:
            problems.append(f"{prefix}{key}: unknown key (known: {', '.join(keys)})")
            continue
        problems += check_value(prefix + key, keys[key], value)
    if prefix and not data:
        problems.append(f"{prefix[:-1]}: an empty object is the default; leave it out")
    return problems


def main(argv: list[str]) -> int:
    path = Path(argv[1] if len(argv) > 1 else ".claude/resistance-engine.json")
    keys = json.loads(SCHEMA.read_text(encoding="utf-8"))["keys"]
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except OSError as err:
        print(f"{path}: cannot read: {err.strerror or err}")
        return 1
    except ValueError as err:
        print(f"{path}: not valid JSON: {err}")
        return 1
    if not isinstance(data, dict):
        print(f"{path}: must be a JSON object, not {type(data).__name__}")
        return 1
    problems = check_object("", keys, data)
    for problem in problems:
        print(f"{path}: {problem}")
    if not problems:
        print("OK")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
