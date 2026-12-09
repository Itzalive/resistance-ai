"""Where the run logs live (#82 spec rule 1). Standard library only.

The logs go to the checkout root. With run_logs "main-checkout" in .claude/resistance-engine.json they go to the
main checkout's root instead: the first entry of `git worktree list`, unless that entry is bare.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

CONFIG = Path(".claude") / "resistance-engine.json"
MODES = ("committed", "main-checkout")


def git(cwd: Path | str, *args: str, timeout: float | None = None) -> str | None:
    """Stripped stdout of a git command, or None when it fails, times out or git can't run."""
    try:
        result = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return result.stdout.strip() if result.returncode == 0 else None


def checkout_root(cwd: Path | str, timeout: float | None = None) -> Path | None:
    """The root of the checkout holding cwd, or None outside git."""
    top = git(cwd, "rev-parse", "--show-toplevel", timeout=timeout)
    return Path(top) if top else None


def run_logs_mode(root: Path) -> tuple[str, str | None]:
    """The run_logs mode set at root, and a warning when the value is not a known mode."""
    try:
        config = json.loads((root / CONFIG).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "committed", None
    if not isinstance(config, dict) or "run_logs" not in config:
        return "committed", None
    value = config["run_logs"]
    if value in MODES:
        return value, None
    return "committed", f"review-log: run_logs '{value}' is not committed or main-checkout; using committed"


def main_checkout_root(root: Path, timeout: float | None = None) -> Path | None:
    """The main checkout's root: the first worktree entry, or None when it is bare or can't be resolved."""
    listing = git(root, "worktree", "list", "--porcelain", timeout=timeout)
    if not listing:
        return None
    stanza = listing.split("\n\n", 1)[0].splitlines()
    if not stanza or not stanza[0].startswith("worktree ") or "bare" in stanza:
        return None
    # In a submodule the first entry is its git directory under the superproject's .git/modules (spec D13).
    top = git(stanza[0][len("worktree "):], "rev-parse", "--show-toplevel", timeout=timeout)
    return Path(top) if top else None


def folder_for(root: Path, timeout: float | None = None) -> tuple[Path, str | None]:
    """The folder the logs of the checkout at root go to, and a warning about the setting if any."""
    mode, warning = run_logs_mode(root)
    if mode == "main-checkout":
        return main_checkout_root(root, timeout) or root, warning
    return root, warning


def default_branch(root: Path, timeout: float | None = None) -> str | None:
    """The default branch (#82 rule 3): the one origin/HEAD names, else main when it exists, else master, else None."""
    remote_head = git(root, "symbolic-ref", "-q", "--short", "refs/remotes/origin/HEAD", timeout=timeout)
    if remote_head:
        return remote_head.removeprefix("origin/")
    for name in ("main", "master"):
        if git(root, "rev-parse", "-q", "--verify", f"refs/heads/{name}", timeout=timeout) is not None:
            return name
    return None


def log_dir(cwd: Path | str, timeout: float | None = None) -> Path:
    """The folder the logs go to from cwd: the cwd itself outside git."""
    root = checkout_root(cwd, timeout)
    return Path(cwd) if root is None else folder_for(root, timeout)[0]
