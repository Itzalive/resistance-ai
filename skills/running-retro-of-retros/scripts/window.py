#!/usr/bin/env python3
"""The retro of retros' mechanical steps (#132): the catch-up count, selection, counts and candidates.

  window.py catch-up [--since <rev>] [--max-catch-up N]
  window.py select [--max-catch-up N]
  window.py group --run <nonce>          (plan 5)
  window.py judge --run <nonce> --model <name>   (plan 5)

Prints JSON of ids, counts and refusals; never a finding text, a note's prose or a block question. Exit codes:
0 done, 1 git failed, 2 the routine can't go on as asked. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RETRO = HERE.parents[1] / "running-retrospectives" / "scripts"
sys.path.insert(0, str(RETRO))
sys.path.insert(0, str(HERE))

import gather  # noqa: E402

CHANGES = RETRO / "changes.py"


def fail(code: int, *lines: str) -> int:
    for line in lines:
        print(line, file=sys.stderr)
    return code


def parse_positive(text: str, name: str) -> tuple[int | None, str | None]:
    """A whole number of at least 1 from a flag: (value, None), or (None, the refusal)."""
    try:
        value = int(text)
    except ValueError:
        value = 0
    if value < 1:
        return None, f"window: {name} must be a whole number of at least 1"
    return value, None


def catch_up(root: Path, since: str | None, max_catch_up: str | None) -> int:
    if max_catch_up is not None:
        cap, problem = parse_positive(max_catch_up, "--max-catch-up")
        if problem:
            return fail(2, problem)
    else:
        cap, problem = gather.positive_int_setting(root, "retro_catch_up_max", 25)
        if problem:
            return fail(2, f"window: {problem}")
    args = [sys.executable, str(CHANGES), "pending", "--max", "1"] + (["--since", since] if since else [])
    result = subprocess.run(args, cwd=root, capture_output=True, text=True, encoding="utf-8")
    if result.returncode != 0:
        sys.stderr.write(result.stderr)
        return result.returncode
    batch, problem = gather.positive_int_setting(root, "retro_pending_max", 5)
    if problem:
        return fail(2, f"window: {problem}")
    if batch > cap:
        return fail(2, f"window: retro_pending_max ({batch}) is larger than the catch-up cap ({cap}), so no batch "
                       f"could start; set retro_pending_max to at most {cap}")
    out = json.loads(result.stdout)
    print(json.dumps({"cap": cap, "pending": len(out["changes"]) + out["remaining"], "batch": batch}))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="The retro of retros' mechanical steps.")
    commands = parser.add_subparsers(dest="command", required=True)
    up = commands.add_parser("catch-up", allow_abbrev=False)
    up.add_argument("--since")
    up.add_argument("--max-catch-up")
    args = parser.parse_args(argv)
    root = gather.checkout_root(Path.cwd())
    if root is None:
        return fail(2, "window: needs a git repository")
    return catch_up(root, args.since, args.max_catch_up)


if __name__ == "__main__":
    sys.exit(main())
