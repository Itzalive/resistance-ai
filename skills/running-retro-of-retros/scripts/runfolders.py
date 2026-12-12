#!/usr/bin/env python3
"""The run's two folders (#132 D29, A24): the state folder and the replies folder.

- The state folder, `<git common dir>/retro-of-retros/<nonce>/`, holds `run.json` (the nonce, the start time and
  the calls), the texts and `window.json`. Only the scripts write it.
- The replies folder, `.retro-of-retros/replies/<nonce>/` at the checkout root, holds only the agents' replies,
  saved by the main session as `grouper-<n>-<a>.json` or `judge-<n>-<a>.json`. Git ignores it through one
  `/.retro-of-retros/` line in `<git common dir>/info/exclude`.

A run is named by its nonce only, 16 lowercase hex digits; no call takes a path to either folder. Before any write
or delete, `check_safe` stops when `.retro-of-retros`, `.retro-of-retros/replies` or `<git common dir>/retro-of-retros`
is a symlink or isn't a directory, or when `.retro-of-retros` is tracked by git. `cleanup` removes only real
directories named by a nonce and older than 24 hours; anything else is left alone and reported.
"""
from __future__ import annotations

import json
import os
import re
import secrets
import shutil
import stat
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path

import store  # noqa: E402  (now() and safe(); the scripts folder is on sys.path when run or imported)

NONCE = re.compile(r"[0-9a-f]{16}")
REPLY = re.compile(r"(grouper|judge)-([1-9][0-9]*)-([12])\.json")
KINDS = ("grouper", "judge")
MAX_AGE = 24 * 3600            # A24: a run's folders older than this are left over
DOT = ".retro-of-retros"
EXCLUDE_LINE = f"/{DOT}/"
STATE_DIR = "retro-of-retros"
RUN_JSON = "run.json"


class RunError(Exception):
    """A refusal: a malformed nonce, a missing run.json, an unsafe folder or a bad reply."""


@dataclass
class Run:
    root: Path
    nonce: str
    state: Path
    replies: Path
    left_alone: list[str] = field(default_factory=list)   # what cleanup left alone, to report (AC55)


def common_dir(root: Path | str) -> Path:
    """The absolute git common directory of the checkout at root."""
    result = subprocess.run(["git", "-C", str(root), "rev-parse", "--path-format=absolute", "--git-common-dir"],
                            capture_output=True, text=True)
    if result.returncode != 0 or not result.stdout.strip():
        raise RunError("not a git checkout")
    return Path(result.stdout.strip())


def _bases(root: Path) -> tuple[Path, Path, Path]:
    """(.retro-of-retros, its replies folder, the state base under the git common directory)."""
    return root / DOT, root / DOT / "replies", common_dir(root) / STATE_DIR


def _paths(root: Path, nonce: str) -> tuple[Path, Path]:
    """(state folder, replies folder) of the run with this nonce."""
    _, replies, state = _bases(root)
    return state / nonce, replies / nonce


def _real_dir(path: Path) -> bool | None:
    """None when path is missing, True for a real directory (by lstat), False for anything else."""
    try:
        mode = os.lstat(path).st_mode
    except FileNotFoundError:
        return None
    return stat.S_ISDIR(mode)


def check_safe(root: Path | str) -> None:
    """Raise RunError("unsafe: ...") when a run folder base is a symlink or a non-directory, or the replies tree is
    tracked by git."""
    root = Path(root)
    dot, replies, state = _bases(root)
    for path, name in ((dot, DOT), (replies, f"{DOT}/replies"), (state, f"<git common dir>/{STATE_DIR}")):
        if _real_dir(path) is False:
            raise RunError(f"unsafe: {name} is a symlink or not a directory")
    tracked = subprocess.run(["git", "-C", str(root), "ls-files", "--error-unmatch", "--", DOT],
                             capture_output=True, text=True)
    if tracked.returncode == 0:
        raise RunError(f"unsafe: {DOT} is tracked by git")
    if tracked.returncode != 1:   # 1 is "not tracked"; anything else means git couldn't answer
        raise RunError(f"unsafe: git could not say whether {DOT} is tracked")


def _mkdir_private(path: Path) -> None:
    os.mkdir(path, 0o700)
    os.chmod(path, 0o700)   # the umask may have narrowed or the mode may need setting explicitly


def _ensure_dir(path: Path) -> None:
    real = _real_dir(path)
    if real is None:
        _mkdir_private(path)
    elif not real:
        raise RunError(f"unsafe: {path.name} is a symlink or not a directory")


def _exclude(root: Path) -> None:
    """Append `/.retro-of-retros/` to `<git common dir>/info/exclude` once, creating `info/` when missing."""
    info = common_dir(root) / "info"
    info.mkdir(parents=True, exist_ok=True)
    exclude = info / "exclude"
    text = exclude.read_text(encoding="utf-8") if exclude.exists() else ""
    if EXCLUDE_LINE in text.splitlines():
        return
    with exclude.open("a", encoding="utf-8") as handle:
        handle.write(("" if not text or text.endswith("\n") else "\n") + EXCLUDE_LINE + "\n")


def create(root: Path | str) -> Run:
    """Start a run: check the folders, clean up old runs, ignore the replies tree, make both folders 0700."""
    root = Path(root)
    check_safe(root)
    left_alone = cleanup(root)
    _exclude(root)
    dot, replies_base, state_base = _bases(root)
    for base in (dot, replies_base, state_base):
        _ensure_dir(base)
    while True:
        nonce = secrets.token_hex(8)
        state, replies = _paths(root, nonce)
        if _real_dir(state) is None and _real_dir(replies) is None:
            break
    _mkdir_private(state)
    _mkdir_private(replies)
    run = Run(root, nonce, state, replies, left_alone)
    save_state(run, {"nonce": nonce, "started": store.now(), "calls": {}})
    return run


def _read_regular(path: Path, what: str) -> str | None:
    """A regular file's UTF-8 text, None when missing; refuses a symlink or anything else (no following)."""
    try:
        # O_NONBLOCK: a FIFO planted under a reply's name must not block the open (fstat then refuses it)
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return None
    except OSError as error:
        if os.path.islink(path):
            raise RunError(f"{what} is a symlink") from error
        raise RunError(f"{what} can't be read") from error
    try:
        regular = stat.S_ISREG(os.fstat(fd).st_mode)
    except OSError:
        os.close(fd)
        raise
    if not regular:     # checked on the raw fd: os.fdopen raises IsADirectoryError before any check of ours
        os.close(fd)
        raise RunError(f"{what} is not a regular file")
    with os.fdopen(fd, "rb") as handle:
        data = handle.read()
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as error:
        raise RunError(f"{what} is not UTF-8") from error


def open_run(root: Path | str, nonce: object) -> Run:
    """The run named by `--run <nonce>`: the nonce must match, the folders be safe, and run.json hold that nonce."""
    if not isinstance(nonce, str) or not NONCE.fullmatch(nonce):
        raise RunError("malformed nonce: --run takes 16 lowercase hex digits")
    root = Path(root)
    check_safe(root)
    state, replies = _paths(root, nonce)
    if _real_dir(state) is False:
        raise RunError("unsafe: the run's state folder is a symlink or not a directory")
    text = _read_regular(state / RUN_JSON, RUN_JSON) if _real_dir(state) else None
    try:
        data = json.loads(text) if text is not None else None
    except ValueError:
        data = None
    if not isinstance(data, dict) or data.get("nonce") != nonce:
        raise RunError(f"no {RUN_JSON} with that nonce in the run's state folder")
    return Run(root, nonce, state, replies)


def _check_run(run: Run) -> None:
    """The run's paths are the ones its nonce names, and every folder on the way is safe."""
    if not isinstance(run.nonce, str) or not NONCE.fullmatch(run.nonce) \
            or (run.state, run.replies) != _paths(run.root, run.nonce):
        raise RunError("malformed nonce or run paths")
    check_safe(run.root)
    for path in (run.state, run.replies):
        if _real_dir(path) is False:
            raise RunError("unsafe: a run folder is a symlink or not a directory")


def read_reply(run: Run, kind: str, n: int, attempt: int) -> str | None:
    """The text of `<kind>-<n>-<attempt>.json` in the run's replies folder, or None when it is missing."""
    name = f"{kind}-{n}-{attempt}.json"
    if not (type(n) is int and type(attempt) is int and REPLY.fullmatch(name)):
        raise RunError("malformed reply name")
    _check_run(run)
    return _read_regular(run.replies / name, f"reply {name}")


def unexpected_replies(run: Run) -> list[str]:
    """Names in the replies folder that aren't `grouper-<n>-<a>.json` or `judge-<n>-<a>.json` (reported, ignored)."""
    _check_run(run)
    if _real_dir(run.replies) is None:
        return []
    return sorted(store.safe(name) for name in os.listdir(run.replies) if not REPLY.fullmatch(name))


def load_state(run: Run) -> dict:
    _check_run(run)
    text = _read_regular(run.state / RUN_JSON, RUN_JSON)
    try:
        data = json.loads(text) if text is not None else None
    except ValueError:
        data = None
    if not isinstance(data, dict) or data.get("nonce") != run.nonce:
        raise RunError(f"no {RUN_JSON} with that nonce in the run's state folder")
    return data


def save_state(run: Run, data: dict) -> None:
    """Write run.json through a temporary file and os.replace, so a reader never sees half a file."""
    _check_run(run)
    temp = run.state / f".{RUN_JSON}.{secrets.token_hex(4)}.tmp"
    fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=1, sort_keys=True)
            handle.write("\n")
        os.replace(temp, run.state / RUN_JSON)
    except BaseException:
        temp.unlink(missing_ok=True)
        raise


def record_call(run: Run, kind: str, n: int, *, sent: list[str], attempt: int) -> None:
    """Record in run.json that call n of kind was sent these ids or group ids, on this attempt."""
    if kind not in KINDS or not (type(n) is int and n >= 1) or attempt not in (1, 2) or type(attempt) is not int:
        raise RunError("malformed call")
    data = load_state(run)
    call = data.setdefault("calls", {}).setdefault(kind, {}).setdefault(str(n), {"sent": [], "attempts": []})
    call["sent"] = list(sent)
    if attempt not in call["attempts"]:
        call["attempts"].append(attempt)
    save_state(run, data)


def cleanup(root: Path | str) -> list[str]:
    """Remove left-over run folders: real directories named by a nonce, older than MAX_AGE. Returns report lines
    for every other entry, which is left alone. Raises RunError when a folder base is unsafe, before any delete."""
    root = Path(root)
    check_safe(root)
    _, replies_base, state_base = _bases(root)
    reported: list[str] = []
    for base, label in ((replies_base, f"{DOT}/replies"), (state_base, f"<git common dir>/{STATE_DIR}")):
        if not _real_dir(base):
            continue
        for name in sorted(os.listdir(base)):
            path = base / name
            if not NONCE.fullmatch(name):
                reported.append(f"left alone: {label}/{store.safe(name)} is not a run folder")
                continue
            st = os.lstat(path)
            if not stat.S_ISDIR(st.st_mode):
                reported.append(f"left alone: {label}/{name} is not a real directory")
                continue
            if time.time() - st.st_mtime > MAX_AGE:
                shutil.rmtree(path)
    return reported


def finish(run: Run) -> None:
    """Remove this run's two folders, after checking every folder on the way is still safe."""
    _check_run(run)
    for path in (run.replies, run.state):
        if _real_dir(path):
            shutil.rmtree(path)
