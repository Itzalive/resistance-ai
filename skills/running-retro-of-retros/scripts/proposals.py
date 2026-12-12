#!/usr/bin/env python3
"""The one writer of the `retrospective-proposals` branch (#132 A19).

  proposals.py fetch
  proposals.py push

  fetch    remove worktrees a killed run left; check and print origin's push target (K8); create the branch's
           orphan root when origin has none (K4), else fetch origin's branch and merge it into the local one,
           never resetting it (K5). A conflict in a proposal file stops and resolves nothing (D9); a group label
           conflict keeps origin's and INDEX.md is regenerated (D28)
  push     check and print origin's push target (K8, no bypass), then push the local branch, never forced. A
           rejected push is fetched, merged (D9 as in fetch) and retried once; a push origin refuses is reported
           and not retried. With no origin the branch stays local (A20)

Exit codes: 0 done; 1 git failed, a merge conflict, an overlap, or a refused push; 2 the routine can't go on as
asked (no marker, another push repository, a newer format). Every message starts `proposals:`.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import branchops  # noqa: E402
import gather  # noqa: E402  (checkout_root; on sys.path through store)


def say(*lines: str, err: bool = False) -> None:
    for line in lines:
        print(f"proposals: {line}", file=sys.stderr if err else sys.stdout)


def cmd_fetch(root: Path) -> int:
    say(*branchops.fetch(root))
    return 0


def cmd_push(root: Path) -> int:
    """A person's push after a failed run: there is no run commit to drop, so no overlap rollback."""
    branchops.push(root, before=None, report=say)
    return 0


def parser_for() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="proposals.py", description="The proposals branch's one writer (#132).")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("fetch", help="create, recognise and merge the proposals branch")
    sub.add_parser("push", help="check the target and push the proposals branch, retrying once")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = parser_for().parse_args(argv)
    root = gather.checkout_root(Path.cwd())
    if root is None:
        say("not inside a git checkout", err=True)
        return 2
    try:
        if args.command == "fetch":
            return cmd_fetch(root)
        if args.command == "push":
            return cmd_push(root)
    except branchops.BranchError as error:
        say(*error.message.splitlines(), err=True)
        return error.code
    return 2


if __name__ == "__main__":
    sys.exit(main())
