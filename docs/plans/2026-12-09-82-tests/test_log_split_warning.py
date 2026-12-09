"""The split-log warning in a linked worktree (#82 rule 1, AC20, Task 3)."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from log_support import *  # noqa: F403 (fixtures and helpers)
from log_support import isolated  # noqa: F401 (autouse)


def test_split_warning_only_for_lines_this_log_lacks(repo: Path, worktree: Path) -> None:
    line = json.dumps({"ts": "2026-01-01T00:00:00Z", "item_id": "x", "phase": "CODE_REVIEW"})
    (repo / ".review_log.jsonl").write_text(line + "\n", encoding="utf-8")
    result = append(worktree, item="x")
    assert result.returncode == 0
    assert str(repo) in result.stderr and "lines for x " in result.stderr
    assert append(worktree, item="y").stderr == ""
    shared = worktree / ".review_log.jsonl"
    shared.write_text(line + " \r\n" + shared.read_text(encoding="utf-8"), encoding="utf-8")
    assert append(worktree, item="x").stderr == "", "lines compare after rstrip() (spec rule 1)"
