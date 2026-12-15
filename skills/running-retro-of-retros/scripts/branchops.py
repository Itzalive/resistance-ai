#!/usr/bin/env python3
"""Git work on the proposals branch: recognise, create, fetch, merge and push it (#132 K4, K5, K8, D9, D28).

- K4: the branch is recognised by its `.retrospective-proposals` marker. An absent branch is told from a failed
  fetch with `ls-remote`, and the root is created only when the branch is absent, with a create-only `update-ref`.
- K5: `fetch` merges origin's branch into the local one and never resets it, so an unpushed move survives. Every
  write to the local ref is conditional on its old value. Merges run in a temporary worktree under the git common
  directory (`retro-proposals-wt-<random>`), removed in a `finally`; one left by a killed run is removed at start.
  Network calls use `changes.py`'s `run` (120-second timeout, no prompts). Every git call goes through `git_argv`.
  `push` sends the branch unforced; a rejected push is fetched, merged and retried once, a refused one never. Given
  the tip before a run's commit, it checks the run's run files against origin's before the push, after the fetch
  and after the merge; an overlap moves the local ref back to that tip, conditionally, and stops.
- K8: origin's push URL must name the repository its fetch URL names; only `owner/name` is ever printed.
- D9: a conflict in a proposal file aborts the merge, keeps the local ref and resolves nothing. D28: a conflict in
  a group's `label` keeps origin's; `INDEX.md` is regenerated from the merged proposals.
- P2-A14: every writer that commits content commits with `commit_checked`, which re-reads the files the commit
  changes with the store's read checks (the tracker from the main checkout's config) and commits nothing a later
  read would skip.
- D30: `push` and `fetch` resolve stale run files (local run files origin's tip lacks that overlap origin's runs)
  around their merge: before it, stops are found and `schedule` runs reverted; after it, a `person` run's
  `supersedes` is appended. All or nothing: every stop is found before any commit. `d30_stops` derives a stop from
  the local branch and origin's remote-tracking ref, with no network (P2-A17, P2-A20).

Never `reset`, never a forced push.
"""
from __future__ import annotations

import os
import re
import secrets
import shutil
import stat
import subprocess
import tempfile
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

import store  # noqa: E402  (also puts running-retrospectives/scripts on sys.path)
import changes  # noqa: E402  (run: the network calls)
import gather  # noqa: E402  (read_config)

BRANCH = store.BRANCH
REF = f"refs/heads/{BRANCH}"
ORIGIN_REF = f"refs/remotes/origin/{BRANCH}"
TEMP_PREFIX = "refs/retro-proposals/fetch-"
TEMP_REF = re.compile(r"refs/retro-proposals/fetch-([1-9][0-9]*)-[0-9a-f]{16}")   # <pid>-<16 hex> (P3-A10)
PURGE_REFUSAL = (
    "origin's retrospective-proposals history was rewritten (a purge, D16): the tip this clone last fetched is not "
    "an ancestor of origin's new tip. Nothing was written or pushed, and refs/remotes/origin/retrospective-proposals "
    "keeps its old value, so fetch, resolve and push refuse until you run, in order:\n"
    "  1. git fetch origin +retrospective-proposals:refs/remotes/origin/retrospective-proposals\n"
    "  2. git branch -f retrospective-proposals origin/retrospective-proposals\n"
    "  3. redo any unpushed decide.\n"
    "Step 2 drops every unpushed commit on the local proposals branch: unpushed decide moves (redo them) and "
    "unpushed run records too, whose changes the next run covers again (D31 (d))")
WT_PREFIX = "retro-proposals-wt-"
MERGE_MESSAGE = "merge origin's proposals"
ROOT_MESSAGE = "create the proposals branch"
MARKER_TEXT = ("This orphan branch holds the retrospective proposals of resistance-engine's retro of retros.\n"
               "Its only writer is proposals.py. Never merge it into the code.\n")

_HOST = r"([A-Za-z0-9.-]+)"
_URL_FORMS = (
    re.compile(rf"https://(?:[^@/]+@)?{_HOST}/(.+)"),
    re.compile(rf"ssh://(?:[^@/]+@)?{_HOST}/(.+)"),
    re.compile(rf"[^@/:]+@{_HOST}:(?!/)(.+)"),
)
_SEGMENT = re.compile(r"[A-Za-z0-9._-]+")


class BranchError(Exception):
    """A stop. code 1: git failed, or a conflict; code 2: the routine can't go on as asked."""

    def __init__(self, code: int, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


NO_HOOKS = (("core.hooksPath", "/dev/null"), ("core.fsmonitor", "false"))


def no_hooks_env() -> None:
    """D35, AC63: every git this process starts runs no repository hook and no fsmonitor. The writing commands run
    outside the sandbox (D34), so a hook a sandboxed command wrote (a working-tree `core.hooksPath`, as husky sets)
    would run unsandboxed. Set in `os.environ`, so each child git inherits it whichever module starts it: as the last
    `GIT_CONFIG_COUNT`/`GIT_CONFIG_KEY_<n>`/`GIT_CONFIG_VALUE_<n>` pairs (R46: the last pair wins, so they are added
    unless they are already the last ones; a count below 0 or unreadable counts as 0), and at the end of
    `GIT_CONFIG_PARAMETERS`, which an outer `git -c` passes down and which beats those pairs. No editor and no prompt
    either: `GIT_EDITOR` and `GIT_SEQUENCE_EDITOR` are `true`, `GIT_TERMINAL_PROMPT` is 0. An inherited count above the
    keys actually set makes every git fail on the missing key, which fails safe."""
    os.environ.update({"GIT_EDITOR": "true", "GIT_SEQUENCE_EDITOR": "true", "GIT_TERMINAL_PROMPT": "0"})
    try:
        count = max(int(os.environ.get("GIT_CONFIG_COUNT", "0")), 0)
    except ValueError:
        count = 0
    tail = [(os.environ.get(f"GIT_CONFIG_KEY_{n}"), os.environ.get(f"GIT_CONFIG_VALUE_{n}"))
            for n in range(count - len(NO_HOOKS), count) if n >= 0]
    if tail != list(NO_HOOKS):
        for key, value in NO_HOOKS:
            os.environ[f"GIT_CONFIG_KEY_{count}"] = key
            os.environ[f"GIT_CONFIG_VALUE_{count}"] = value
            count += 1
    os.environ["GIT_CONFIG_COUNT"] = str(count)
    ours = " ".join(f"'{key.lower()}'='{value}'" for key, value in NO_HOOKS)
    inherited = os.environ.get("GIT_CONFIG_PARAMETERS", "").strip()
    if inherited and not inherited.endswith(ours):
        os.environ["GIT_CONFIG_PARAMETERS"] = f"{inherited} {ours}"


def git_argv(root: Path | str, *args: str, network: bool = False, input: str | None = None,
             binary: bool = False) -> subprocess.CompletedProcess:
    """The only way branchops and proposals run git. A network call goes through `changes.run` (a timeout, no
    prompts, the transport killed with git); a local call captures stdout and stderr as text, or as bytes."""
    if network:
        return changes.run(Path(root), *args, network=True)
    if binary:
        return subprocess.run(["git", "-C", str(root), *args], capture_output=True, check=False)
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, encoding="utf-8",
                          errors="replace", input=input, check=False)


def git(root: Path | str, *args: str, input: str | None = None) -> subprocess.CompletedProcess:
    """A local git call: stdout and stderr captured as text."""
    return git_argv(root, *args, input=input)


def out(root: Path | str, *args: str, input: str | None = None) -> str:
    """Stripped stdout of a local git call that must succeed, else BranchError(1)."""
    result = git(root, *args, input=input)
    if result.returncode != 0:
        raise BranchError(1, f"git {args[0]} failed{_detail(result.stderr)}")
    return result.stdout.strip()


def _detail(stderr: str) -> str:
    """git's last error line, with anything URL- or credential-shaped cut (K8: never print a URL)."""
    lines = [line for line in stderr.splitlines() if line.strip()]
    if not lines:
        return ""
    words = ["<cut>" if ("://" in w or "@" in w) else w for w in lines[-1].split()]
    return ": " + store.safe(" ".join(words))


def ref(root: Path | str, name: str) -> str | None:
    """The commit `name` resolves to, or None."""
    result = git(root, "rev-parse", "--verify", "--quiet", f"{name}^{{commit}}")
    return result.stdout.strip() if result.returncode == 0 and result.stdout.strip() else None


def common_dir(root: Path | str) -> Path:
    return Path(out(root, "rev-parse", "--path-format=absolute", "--git-common-dir"))


def tracker(root: Path | str) -> str | None:
    """`issue_tracker` from the main checkout's `.claude/resistance-engine.json` when it is a string, else None. Never
    read from a worktree, which holds the proposals branch and no config (P2-A14)."""
    value = gather.read_config(Path(root)).get("issue_tracker")
    return value if isinstance(value, str) else None


# --- K8: the push target -------------------------------------------------------------------------------------

def normalise(url: str) -> tuple[str, str] | None:
    """(lowercased host, owner/name path) of an https, ssh or scp-like URL, or None when it doesn't parse. A trailing
    `/` and `.git` are dropped; a nested path (a GitLab subgroup) is kept whole; a port doesn't parse."""
    for form in _URL_FORMS:
        match = form.fullmatch(url.strip())
        if match:
            break
    else:
        return None
    path = match.group(2).rstrip("/").removesuffix(".git").rstrip("/")
    segments = path.split("/")
    if len(segments) < 2 or not all(_SEGMENT.fullmatch(s) and s not in (".", "..") for s in segments):
        return None
    return match.group(1).lower(), path


def push_target(root: Path | str) -> str:
    """origin's `owner/name` when every push URL (pushurl and insteadOf applied; `git push` sends to each) names the
    repository its fetch URL names; else BranchError(2), naming only `owner/name` values."""
    fetch_url = git(root, "config", "--get", "remote.origin.url").stdout.strip()
    push_urls = git(root, "remote", "get-url", "--push", "--all", "origin").stdout.split()
    fetched = normalise(fetch_url)
    if fetched is None:
        raise BranchError(2, "origin's fetch URL is not an https, ssh or user@host:owner/name URL "
                             "(a port or a local path is refused); nothing is pushed")
    if not push_urls:
        raise BranchError(2, "origin has no push URL; nothing is pushed")
    for push_url in push_urls:
        pushed = normalise(push_url)
        if pushed is None:
            raise BranchError(2, "origin's push URL is not an https, ssh or user@host:owner/name URL "
                                 "(a port or a local path is refused); nothing is pushed")
        if pushed != fetched:
            raise BranchError(2, f"origin's push URL names {pushed[1]} on another host or repository than its fetch "
                                 f"URL ({fetched[1]}); nothing is pushed")
    return fetched[1]


# --- K5: temporary worktrees ---------------------------------------------------------------------------------

def _drop(root: Path | str, path: Path) -> None:
    """Remove one of this script's worktrees and its directory, whatever state it was left in. A symlink or file of
    that name is only unlinked: git could resolve a symlink to a worktree that isn't ours."""
    if path.is_symlink() or path.is_file():
        path.unlink()
        return
    git(root, "worktree", "remove", "--force", str(path))
    if path.exists():
        shutil.rmtree(path, ignore_errors=True)


def remove_leftover_worktrees(root: Path | str) -> None:
    """Remove every `<common>/retro-proposals-wt-*` a killed run left, then `git worktree prune`; then every
    `refs/retro-proposals/fetch-<pid>-<hex>` ref whose pid no longer runs (P3-A10). Another command's temporary ref
    in the same clone is kept, and so is any other name. The pid check runs only on POSIX: elsewhere `os.kill`
    would end the process, so those refs are left alone (P3-A12)."""
    common = common_dir(root)
    for path in sorted(common.glob(f"{WT_PREFIX}*")):
        _drop(root, path)
    git(root, "worktree", "prune")
    if os.name != "posix":
        return
    for name in out(root, "for-each-ref", "--format=%(refname)", "refs/retro-proposals/").splitlines():
        match = TEMP_REF.fullmatch(name)
        if match is not None and not _running(int(match.group(1))):
            git(root, "update-ref", "-d", name)


def _running(pid: int) -> bool:
    """Whether a process with this pid runs (POSIX only: `os.kill(pid, 0)` sends no signal)."""
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OverflowError:
        return False
    return True


@contextmanager
def worktree(root: Path | str, ref: str = BRANCH) -> Iterator[Path]:
    """A detached worktree of `ref` at `<common>/retro-proposals-wt-<random>`, removed in `finally`. Commits made in
    it move no branch: the caller moves the ref with a conditional `update-ref`."""
    path = common_dir(root) / f"{WT_PREFIX}{secrets.token_hex(8)}"
    try:
        out(root, "worktree", "add", "--quiet", "--detach", str(path), ref)
        yield path
    finally:
        _drop(root, path)
        git(root, "worktree", "prune")


# --- K4: the branch ------------------------------------------------------------------------------------------

def remote_state(root: Path | str) -> str:
    """"none" (no origin), "absent" or "present", from `ls-remote`; a failed ls-remote is BranchError(1)."""
    if not changes.has_origin(Path(root)):
        return "none"
    result = git_argv(root, "ls-remote", "origin", REF, network=True)
    if result.returncode != 0:
        raise BranchError(1, f"fetch failed{_detail(result.stderr)}; nothing was created")
    return "present" if result.stdout.strip() else "absent"


def fetch_ref(root: Path | str) -> str:
    """Fetch origin's branch into the remote-tracking ref (the local branch is untouched); its tip.

    D31 (d), P3-A10: origin's tip lands first in a temporary ref of this process, deleted in `finally`; `--refmap=`
    keeps git's configured refspec from moving the remote-tracking ref on its own. When the remote-tracking ref
    exists and is not an ancestor of the new tip (a purge rewrote origin's history), it raises PURGE_REFUSAL and
    leaves the remote-tracking ref at its old value, so every later command refuses too. Otherwise the
    remote-tracking ref moves with a conditional `update-ref`."""
    temp = f"{TEMP_PREFIX}{os.getpid()}-{secrets.token_hex(8)}"
    old = ref(root, ORIGIN_REF)
    try:
        result = git_argv(root, "fetch", "--quiet", "--no-tags", "--refmap=", "origin", f"+{REF}:{temp}",
                          network=True)
        if result.returncode != 0:
            raise BranchError(1, f"fetch failed{_detail(result.stderr)}")
        new = ref(root, temp)
        if new is None:
            raise BranchError(1, "fetch failed: origin's branch was not fetched")
        if old is not None and not _ancestor(root, old, new):
            raise BranchError(1, PURGE_REFUSAL)
        if git(root, "update-ref", "-m", "proposals: fetch", ORIGIN_REF, new, old or "").returncode != 0:
            raise BranchError(1, "origin's tracking ref moved during the fetch; run the command again")
        return new
    finally:
        git(root, "update-ref", "-d", temp)


def create_root(root: Path | str) -> str:
    """One orphan root commit holding the marker and an empty INDEX.md, created only when the local branch is absent
    (a create-only `update-ref`)."""
    marker = out(root, "hash-object", "-w", "--stdin", input=MARKER_TEXT)
    index = out(root, "hash-object", "-w", "--stdin", input=store.render_index([]))
    tree = out(root, "mktree", input=f"100644 blob {marker}\t{store.MARKER}\n100644 blob {index}\tINDEX.md\n")
    commit = out(root, "commit-tree", tree, "-m", ROOT_MESSAGE)
    result = git(root, "update-ref", "-m", "proposals: create", REF, commit, "")
    if result.returncode != 0:
        raise BranchError(1, "the proposals branch appeared while it was being created; nothing was overwritten, "
                             "run fetch again")
    return commit


def has_marker(root: Path | str, ref: str) -> bool:
    return git(root, "cat-file", "-e", f"{ref}:{store.MARKER}").returncode == 0


def _ancestor(root: Path | str, older: str, newer: str) -> bool:
    return git(root, "merge-base", "--is-ancestor", older, newer).returncode == 0


def fetch(root: Path | str) -> list[str]:
    """Recognise, create or bring up to date the local proposals branch; the messages to print."""
    root = Path(root)
    messages: list[str] = []
    remove_leftover_worktrees(root)
    if changes.has_origin(root):
        messages.append(f"target {push_target(root)}")
    state = remote_state(root)
    local = ref(root, REF)
    if state != "present":
        if local is None:
            create_root(root)
            messages.append("created the proposals branch")
        elif not has_marker(root, REF):
            raise no_marker("the local branch")
        messages.append("no origin: the proposals branch stays local" if state == "none"
                        else "origin has no proposals branch yet; push sends the local one")
        return messages
    theirs = _fetch_checked(root)
    if local is None:
        if git(root, "update-ref", "-m", "proposals: fetch", REF, theirs, "").returncode != 0:
            raise BranchError(1, "the proposals branch appeared during the fetch; nothing was overwritten, "
                                 "run fetch again")
        messages.append("fetched origin's proposals branch")
        return messages
    if not has_marker(root, REF):
        raise no_marker("the local branch")
    if local == theirs:
        messages.append("up to date with origin")
        return messages
    if _ancestor(root, local, theirs):      # a fast-forward leaves no local-only run file (D30)
        if git(root, "update-ref", "-m", "proposals: fast-forward", REF, theirs, local).returncode != 0:
            raise BranchError(1, "the local branch moved during the fetch; nothing was overwritten, run fetch again")
        messages.append("fast-forwarded to origin's proposals")
        return messages
    if _ancestor(root, theirs, local):
        _d30_before(root, local, frozenset(), messages.append)
        messages.append("the local branch is ahead of origin's; push sends it")
        return messages
    local = _d30_before(root, local, frozenset(), messages.append)    # reverts and stops, before the merge
    after: list[str] = []
    merged = _merge_into_local(root, local, then=lambda commit: _d30_after(root, commit, frozenset(), after.append))
    return messages + merged + after


def _merge_into_local(root: Path, local: str, check: Callable[[str], None] | None = None,
                      then: Callable[[str], str] | None = None) -> list[str]:
    """Merge origin's branch into `local` in a worktree (D9, D28), run `check` on the merge commit, then `then` (D30's
    after-merge stage, which may commit on top of it and returns the commit to move to), then move the local ref
    from `local` to that commit, conditionally."""
    with worktree(root, local) as wt:
        messages = merge_origin(root, wt)
        merged = out(wt, "rev-parse", "HEAD")
    if check is not None:
        check(merged)
    if then is not None:
        merged = then(merged)
    if git(root, "update-ref", "-m", "proposals: merge", REF, merged, local).returncode != 0:
        raise BranchError(1, "the local branch moved during the merge; nothing was overwritten, run the command "
                             "again")
    return messages


def no_marker(which: str) -> BranchError:
    return BranchError(2, f"{which} {BRANCH} has no {store.MARKER} marker: it is not a proposals branch, "
                          "so it is neither read nor written")


# --- D9, D28: the merge --------------------------------------------------------------------------------------

def _side_state(wt: Path, path: str, stage: int, tracker_name: str | None) -> store.Proposal | str:
    """One stage of a conflicting proposal file (1 base, 2 local, 3 origin): the parsed proposal, "deleted" when
    the stage is missing, or "unreadable" when a read would skip it (P3-A9). Its bytes are never returned."""
    result = git_argv(wt, "cat-file", "blob", f":{stage}:{path}", binary=True)
    if result.returncode != 0:
        return "deleted"
    parsed, _problem = store.parse_proposal(path, result.stdout, tracker_name)
    return parsed if parsed is not None else "unreadable"


def _state_at(wt: Path, stage: int, path: str, tracker: str | None) -> str:
    """The proposal's `state` on one side of a conflict (2 ours, 3 theirs), or why there is none."""
    found = _side_state(wt, path, stage, tracker)
    return found if isinstance(found, str) else found.meta["state"]


def _is_label(path: str) -> bool:
    parts = path.split("/")
    return len(parts) == 3 and parts[0] == "groups" and parts[2] == "label"


def _abort(wt: Path, lines: list[str], code: int = 1) -> BranchError:
    git(wt, "merge", "--abort")
    return BranchError(code, "\n".join(lines))


def _start_merge(wt: Path) -> list[str]:
    """`git merge --no-ff --no-commit` of origin's tip into `wt`; the conflicting paths. A merge that fails without
    a conflict is aborted and raises BranchError(1)."""
    result = git(wt, "merge", "--no-ff", "--no-commit", "--allow-unrelated-histories", ORIGIN_REF)
    conflicted = [p for p in git(wt, "diff", "--name-only", "--diff-filter=U", "-z").stdout.split("\0") if p]
    if result.returncode != 0 and not conflicted:
        if git(wt, "rev-parse", "--verify", "--quiet", "MERGE_HEAD").returncode == 0:
            git(wt, "merge", "--abort")
        raise BranchError(1, f"the merge with origin's proposals failed{_detail(result.stderr + result.stdout)}")
    return conflicted


def _conflict_line(wt: Path, path: str, tracker_name: str | None) -> str:
    """One conflicting path as a stop names it: a proposal by its id and both sides' `state` (D9)."""
    match = store.PROPOSAL_PATH.fullmatch(path)
    if match:
        return (f"conflict in proposal {match.group(1)}: local state {_state_at(wt, 2, path, tracker_name)}, "
                f"origin's state {_state_at(wt, 3, path, tracker_name)}")
    return f"conflict in {store.safe(path)}"


def _settle(root: Path | str, wt: Path, conflicted: list[str]) -> list[str]:
    """The merge's last steps once every other conflict is staged: a label conflict takes origin's side (D28), an
    INDEX.md conflict takes origin's as a placeholder, and INDEX.md is regenerated from the merged proposals."""
    messages: list[str] = []
    for path in (p for p in conflicted if _is_label(p)):
        if git(wt, "cat-file", "-e", f":3:{path}").returncode == 0:
            _merge_step(wt, "checkout", "--theirs", "--", path)
            _merge_step(wt, "add", "--", path)
        else:
            _merge_step(wt, "rm", "--quiet", "--", path)
        messages.append(f"kept origin's label for {store.safe(path.split('/')[1])}")
    if "INDEX.md" in conflicted:
        _merge_step(wt, "checkout", "--theirs", "--", "INDEX.md")   # a placeholder, so the tree can be read
        _merge_step(wt, "add", "--", "INDEX.md")
    regenerate_index(root, wt)
    return messages


def merge_origin(root: Path | str, wt: Path) -> list[str]:
    """Merge origin's branch into the local one checked out (detached) in `wt`, committing in `wt` only.

    A proposal-file conflict (or any conflict outside a label and INDEX.md) aborts and raises BranchError(1) naming
    each file and both sides' `state` (D9). A label conflict takes origin's side (D28). INDEX.md is regenerated from
    the merged proposals."""
    tracker_name = tracker(root)
    conflicted = _start_merge(wt)
    stops = [p for p in conflicted if not _is_label(p) and p != "INDEX.md"]
    if stops:
        lines = [_conflict_line(wt, path, tracker_name) for path in stops]
        lines.append("nothing was merged or resolved; the local branch is unchanged and its moves stay unpushed. "
                     "Resolve each proposal with `proposals.py resolve <id> --take local|origin` (D9)")
        raise _abort(wt, lines)
    messages = _settle(root, wt, conflicted)
    _merge_step(wt, "commit", "--quiet", "--no-verify", "-m", MERGE_MESSAGE)
    messages.append("merged origin's proposals into the local branch")
    return messages


SIDES = {"local": 2, "origin": 3}    # a side of a conflict, and its index stage


def _not_kept(pid: str, side: str, entries: list[dict]) -> list[str]:
    """One line per `history` entry a resolve can't keep: its date, from and to only, never its reason (AC60)."""
    return [f"not kept: {pid} {e['date']} {e['from'] or 'none'} -> {e['to']} ({side}'s move)" for e in entries]


def _keep_side(wt: Path, path: str, side: str) -> None:
    """Stage `side`'s file of a conflict as it is, byte for byte."""
    _merge_step(wt, "checkout", "--ours" if side == "local" else "--theirs", "--", path)
    _merge_step(wt, "add", "--", path)


def _resolve_one(root: Path | str, wt: Path, pid: str, path: str, side: str, tracker_name: str | None) -> list[str]:
    """D31 (a)-(c) and D24 for one conflicting proposal: stage the result of taking `side` and return its report.
    An unreadable chosen side is refused (BranchError(2), after `git merge --abort`), except that with both sides
    unreadable `origin` keeps origin's file as it is. Every move the side not taken has after the base is reported
    as not kept, unless it stays in `history` as `superseded` (both sides readable, D24). No line holds a reason, a
    body or a file's bytes."""
    other = "origin" if side == "local" else "local"
    chosen = _side_state(wt, path, SIDES[side], tracker_name)
    lost = _side_state(wt, path, SIDES[other], tracker_name)
    if chosen == "unreadable":
        if lost == "unreadable" and side == "origin":
            _keep_side(wt, path, side)
            return [f"not kept: both sides of {pid} are unreadable and not kept; origin's file stays as it is"]
        raise _abort(wt, [f"{pid}: {side}'s side is unreadable and can't be taken (D31 (b)); take the other side; "
                          "nothing was resolved and the local branch is unchanged"], code=2)
    if chosen == "deleted":
        base = _side_state(wt, path, 1, tracker_name)     # read before `git rm` clears the conflict's stages
        _merge_step(wt, "rm", "--quiet", "--", path)
        head = f"resolved {pid}: took {side}'s deletion"
        if lost == "unreadable":
            return [head, f"not kept: {pid} {other}'s side is unreadable"]
        if lost == "deleted":
            return [head]
        base_history = [] if isinstance(base, str) else base.meta["history"]
        return [head, *_not_kept(pid, other, _superseded(base_history, lost.meta["history"]))]
    if isinstance(lost, str):
        _keep_side(wt, path, side)
        gone = f"deleted on {other}" if lost == "deleted" else f"{other}'s side is unreadable"
        return [f"resolved {pid}: took {side}'s ({chosen.meta['state']})", f"not kept: {pid} {gone}"]
    moves = _superseded(chosen.meta["history"], lost.meta["history"])
    meta = {**chosen.meta, "history": [*chosen.meta["history"], *moves]}
    _real_file(wt, path, may_be_missing=True).write_bytes(store.render_proposal(store.Proposal(meta, chosen.body)))
    _merge_step(wt, "add", "--", path)
    kept = ", ".join(m["to"] for m in moves) or "none"
    return [f"resolved {pid}: took {side}'s ({chosen.meta['state']}); {other}'s moves kept as superseded: {kept}"]


def _superseded(kept: list[dict], lost: list[dict]) -> list[dict]:
    """The losing side's `history` entries after the part both sides share, each marked `superseded: true` with its
    own `to` kept (A26, P3-A5): the losing move stays on record and the state stays the chosen side's."""
    shared = 0
    while shared < min(len(kept), len(lost)) and kept[shared] == lost[shared]:
        shared += 1
    return [{**entry, "superseded": True} for entry in lost[shared:]]


def merge_with_choices(root: Path | str, wt: Path, choices: dict[str, str]) -> list[str]:
    """Redo the D9 merge of origin's branch in `wt` (a worktree of the local tip) and resolve each conflicting
    proposal file with the side `choices` names for its id ("local" or "origin"): that side's file, with the other
    side's moves appended to `history` as `superseded` (D24, A26, P3-A5); a deleted or unreadable side as
    `_resolve_one` says (D31 (a)-(c)), every move it can't keep reported by id, date, from and to. Labels and
    INDEX.md as in `merge_origin`. The merge is left staged for the caller's `commit_checked` (which refuses a file
    past 20 KB, D31 (c)); the messages.

    Stops, each after `git merge --abort`: no proposal conflict (BranchError(2), "no conflict"); a conflict outside
    proposals, labels and INDEX.md, or a conflicting proposal with no choice (BranchError(1), naming each); a choice
    for a proposal that doesn't conflict (BranchError(2)); an unreadable chosen side (BranchError(2))."""
    tracker_name = tracker(root)
    conflicted = _start_merge(wt)
    merging = git(wt, "rev-parse", "--verify", "--quiet", "MERGE_HEAD").returncode == 0
    conflicts = {m.group(1): p for p in conflicted if (m := store.PROPOSAL_PATH.fullmatch(p))}
    others = [p for p in conflicted if p not in conflicts.values() and not _is_label(p) and p != "INDEX.md"]
    if not conflicts and not others:
        if merging:
            git(wt, "merge", "--abort")
        raise BranchError(2, "no conflict in a proposal file between the local branch and origin's; nothing to "
                             "resolve (run fetch to merge)")
    tail = "nothing was resolved; the local branch is unchanged"
    if others:
        raise _abort(wt, [*(_conflict_line(wt, p, tracker_name) for p in others),
                          f"resolve takes only proposal files; {tail}"])
    missing = sorted(set(conflicts) - set(choices))
    if missing:
        raise _abort(wt, [*(f"{_conflict_line(wt, conflicts[pid], tracker_name)}: no choice given" for pid in missing),
                          f"name every conflicting proposal with `<id> --take local|origin`; {tail}"])
    extra = sorted(set(choices) - set(conflicts))
    if extra:
        git(wt, "merge", "--abort")
        raise BranchError(2, "\n".join([*(f"no conflict in proposal {pid}" for pid in extra), tail]))
    messages: list[str] = []
    for pid, path in sorted(conflicts.items()):
        messages += _resolve_one(root, wt, pid, path, choices[pid], tracker_name)
    return messages + _settle(root, wt, conflicted)


def _merge_step(wt: Path, *args: str) -> str:
    """One step of a merge in progress; on failure the merge is aborted and BranchError(1) raised."""
    result = git(wt, *args)
    if result.returncode != 0:
        raise _abort(wt, [(f"git {args[0]} failed during the merge{_detail(result.stderr)}; "
                           "the local branch is unchanged")])
    return result.stdout.strip()


# --- P2-A14: the checked commit ------------------------------------------------------------------------------

TOPS = ("proposals", "runs", "groups")      # the folders a read looks in (store.read_branch)
UNCHECKED = (store.MARKER, "INDEX.md")
REGULAR = ("100644", "100755")


def _paths_z(result: subprocess.CompletedProcess) -> list[str]:
    """NUL-separated paths from a binary git call; a name that isn't UTF-8 is BranchError(1)."""
    if result.returncode != 0:
        raise BranchError(1, f"git failed while checking the commit{_detail(result.stderr.decode('utf-8', 'replace'))}")
    try:
        return [p.decode("utf-8") for p in result.stdout.split(b"\0") if p]
    except UnicodeDecodeError:
        raise BranchError(1, "a file name that is not UTF-8: nothing was committed") from None


def _staged(wt: Path) -> dict[str, tuple[str, str]]:
    """path -> (mode, blob) of every entry in the worktree's index."""
    out: dict[str, tuple[str, str]] = {}
    for entry in _paths_z(git_argv(wt, "ls-files", "--stage", "-z", binary=True)):
        head, _, path = entry.partition("\t")
        mode, blob, _stage = head.split()
        out[path] = (mode, blob)
    return out


def _changed_paths(wt: Path) -> set[str]:
    """The staged paths that differ from HEAD; for a merge (MERGE_HEAD present), those that differ from both."""
    def against(rev: str) -> set[str]:
        return set(_paths_z(git_argv(wt, "diff", "--cached", "--no-renames", "--name-only", "-z", rev, "--",
                                     binary=True)))
    changed = against("HEAD")
    if git(wt, "rev-parse", "--verify", "--quiet", "MERGE_HEAD").returncode == 0:
        changed &= against("MERGE_HEAD")
    return changed


def _group_folder(path: str) -> str:
    """The group folder a `groups/...` path is in; a path of any other depth is its own key (parse_groups reports
    it), as `store.read_branch` groups them."""
    parts = path.split("/")
    return parts[1] if len(parts) >= 3 else path


def _blob(wt: Path, path: str, entry: tuple[str, str]) -> tuple[bytes | None, str | None]:
    """A staged regular file's bytes, or (None, the problem a read would report)."""
    mode, blob = entry
    if mode not in REGULAR:
        return None, f"{store.safe(path)}: not a regular file"
    result = git_argv(wt, "cat-file", "blob", blob, binary=True)
    if result.returncode != 0:
        return None, f"{store.safe(path)}: cannot be read"
    if len(result.stdout) > store.MAX_BYTES:
        return None, f"{store.safe(path)}: over 20 KB"
    return result.stdout, None


def _run_problems(wt: Path, staged: dict[str, tuple[str, str]], changed: set[str], failed: set[str]) -> list[str]:
    """D32, P2-A14 for whole runs: each run whose run file or part file the commit changes, re-read as
    `store.read_branch` assembles it on the staged tree. A staged run file the read skips, or staged part files with
    no run file, is a problem, unless the run file or one of its own parts is in `failed` (its own read already
    failed and was reported)."""
    touched: set[str] = set()
    for path in changed:
        part = store.PART_FILE.fullmatch(path)
        if part:
            touched.add(f"runs/{part.group(1)}.md")
        elif store.RUN_FILE.fullmatch(path):
            touched.add(path)
    if not touched:
        return []
    runs = store.read_branch(wt, out(wt, "write-tree")).runs
    problems: list[str] = []
    for name in sorted(touched):
        if name in failed or any(_part_of(p, name) for p in failed):
            continue
        if name in staged and name not in runs:
            problems.append(f"{name}: a read would skip this run whole (its part files or supersedes, D32)")
        elif name not in staged and any(_part_of(p, name) for p in staged):
            problems.append(f"{name}: its part files would have no run file and cover nothing (D32)")
    return problems


def commit_problems(wt: Path, tracker_name: str | None) -> list[str]:
    """What a later read would skip among the files this commit changes, re-read as `store.read_branch` reads them:
    each changed proposal, run file and part file, each run they belong to as a whole (D32), and every group folder
    a changed path is in. Files the commit leaves alone are not read, so a bad file already on the branch blocks
    nothing (P2-A14)."""
    staged = _staged(wt)
    problems: list[str] = []
    folders: set[str] = set()
    failed: set[str] = set()          # the changed paths whose own read failed
    changed = _changed_paths(wt)
    for path in sorted(changed):
        top = path.split("/", 1)[0]
        if path in UNCHECKED:
            continue
        if top not in TOPS:
            problems.append(f"{store.safe(path)}: outside the branch's layout")
        elif top == "groups":
            folders.add(_group_folder(path))
        elif path in staged:
            data, problem = _blob(wt, path, staged[path])
            if problem is None and top == "proposals":
                problem = store.parse_proposal(path, data, tracker_name)[1]
            elif problem is None and store.PART_FILE.fullmatch(path):
                problem = store.parse_part(path, data)[1]
            elif problem is None:
                problem = store.parse_run(path, data)[1]
            if problem:
                problems.append(problem)
                failed.add(path)
    problems += _run_problems(wt, staged, changed, failed)
    for folder in sorted(folders):
        files: dict[str, str] = {}
        for path, entry in staged.items():
            if path.startswith("groups/") and _group_folder(path) == folder:
                data, problem = _blob(wt, path, entry)
                try:
                    files[path] = data.decode("utf-8") if data is not None else ""
                except UnicodeDecodeError:
                    problem = f"{store.safe(path)}: not UTF-8"
                if problem:
                    problems.append(problem)
        problems += store.parse_groups(files)[1]
    return problems


def commit_checked(wt: Path | str, message: str, *, tracker: str | None, move: bool = True) -> str:
    """Commit what is staged in `wt` (a `worktree` of the local branch) and, unless `move` is False, move the local
    branch to it, conditionally on its old value; the new commit. First every file the commit changes is re-read with
    the store's read checks, `tracker` (from `tracker(root)`, the main checkout's config) applied to proposals: on any
    problem BranchError(1, "<file>: <problem>") and nothing is committed (P2-A14). The author is git's configured
    user, never a guessed one (R30). With `move=False` (D30's `revert_run`) the commit stays in the worktree only and
    the caller moves the ref."""
    wt = Path(wt)
    problems = commit_problems(wt, tracker)
    if problems:
        raise BranchError(1, "\n".join([*problems, "nothing was committed"]))
    old = out(wt, "rev-parse", "HEAD")
    result = git(wt, "-c", "user.useConfigOnly=true", "commit", "--quiet", "--no-verify", "-m", message)
    if result.returncode != 0:
        raise BranchError(1, f"git commit failed{_detail(result.stderr)} (is user.name set?); nothing was committed")
    new = out(wt, "rev-parse", "HEAD")
    if move and git(wt, "update-ref", "-m", "proposals: commit", REF, new, old).returncode != 0:
        raise BranchError(1, "the local branch moved while this commit was made; nothing was overwritten, run the "
                             "command again")
    return new


def _real_file(wt: Path, rel: str, *, may_be_missing: bool) -> Path:
    """wt/rel, once every folder on its way is a real directory and it is a regular file (or absent, when that is
    allowed): a symlink there (a branch anyone can push to may hold one) stops before anything outside the worktree
    is written."""
    here = wt
    for part in rel.split("/")[:-1]:
        here = here / part
        try:
            mode = os.lstat(here).st_mode
        except FileNotFoundError:
            break
        if not stat.S_ISDIR(mode):
            raise BranchError(1, f"{store.safe(rel)}: a folder on its path is a symlink or a file; nothing was written")
    path = wt / rel
    try:
        regular = stat.S_ISREG(os.lstat(path).st_mode)
    except FileNotFoundError:
        regular = may_be_missing
    if not regular:
        raise BranchError(1, f"{store.safe(rel)}: a symlink or not a regular file; nothing was written")
    return path


def regenerate_index(root: Path | str, wt: Path | str) -> None:
    """Write INDEX.md in `wt` from the proposals staged there and stage it. The proposals are read with the main
    checkout's tracker (`tracker(root)`, P2-A14), so a filed proposal (an `issue`) is never dropped from INDEX.md.
    Used by `merge_origin`, `record` and `revert_run`."""
    wt = Path(wt)
    tree = out(wt, "write-tree")
    branch = store.read_branch(wt, tree, tracker(root))
    _real_file(wt, "INDEX.md", may_be_missing=True).write_text(
        store.render_index(list(branch.proposals.values())), encoding="utf-8")
    out(wt, "add", "--", "INDEX.md")


def commit_proposals(root: Path | str, proposals: list[store.Proposal], message: str, *, before: str) -> str:
    """Write `proposals` over the local branch's tip `before` in a worktree, regenerate INDEX.md and commit them
    with `commit_checked` (the main checkout's tracker, P2-A14, P3-A6); the new commit. The caller pushes. The
    local ref moves only if it is still `before` (a person's command never overwrites a concurrent write).
    `before` must hold a proposals/ folder (every caller writes a proposal it has just read from it); on a tip
    without one the write raises FileNotFoundError and nothing is committed."""
    with worktree(root, before) as wt:
        for proposal in proposals:
            path = _real_file(wt, f"proposals/{proposal.meta['id']}.md", may_be_missing=True)
            path.write_bytes(store.render_proposal(proposal))
            out(wt, "add", "--", f"proposals/{proposal.meta['id']}.md")
        regenerate_index(root, wt)
        return commit_checked(wt, message, tracker=tracker(root))


# --- D30: undoing one stale run commit -----------------------------------------------------------------------

LAYOUT = (store.RUN_FILE, store.PART_FILE,              # what a record commit may touch (K5, D32), matched whole
          re.compile(r"proposals/[0-9]{8}-[0-9a-f]{6}\.md"),                                  # proposals/<ID>.md
          re.compile(r"groups/g-[0-9a-f]{8}/(label|unjudged|[0-9a-f]{12}-n?[0-9]+)"),         # <GROUP>/<file>
          re.compile(r"INDEX\.md"))


def in_layout(path: str) -> bool:
    """Whether `path` is one a record commit may touch (P2-A22). Checked before a path reaches any git command."""
    return any(pattern.fullmatch(path) for pattern in LAYOUT)


@dataclass
class RunCommit:
    sha: str
    added: list[str]      # paths the commit added (A)
    changed: list[str]    # paths it modified (M), INDEX.md left out
    deleted: list[str]    # paths it deleted (D): unjudged markers


def _run_file_ok(run_file: str) -> None:
    if not (isinstance(run_file, str) and store.RUN_FILE.fullmatch(run_file)):
        raise BranchError(1, "a run file name outside the branch's layout; nothing was changed")


def _not(root: Path | str, origin_ref: str | None) -> list[str]:
    """`--not <origin's tip>` when origin_ref resolves, else nothing."""
    theirs = ref(root, origin_ref) if origin_ref else None
    return ["--not", theirs] if theirs else []


def _paths(root: Path | str, sha: str, *, combined: bool = False) -> list[tuple[str, str]]:
    """(status, path) of every path commit `sha` changes against its parent; with `combined` (a merge), the paths
    that differ from every parent (`--cc`), whose status has a letter per parent. NUL-separated (`-z`): no quoting."""
    args = ["diff-tree", "-z", "-r", "--no-commit-id", "--no-renames", "--name-status", *(["--cc"] if combined else [])]
    fields = _paths_z(git_argv(root, *args, sha, binary=True))
    return list(zip(fields[0::2], fields[1::2]))


def local_only(root: Path | str, run_file: str, origin_ref: str = ORIGIN_REF) -> bool:
    """Whether `run_file` never reached origin (D30): True when origin_ref doesn't resolve; else origin's tip lacks
    it and no commit on origin's history added it (a run file pushed once and deleted since is not local-only)."""
    _run_file_ok(run_file)
    theirs = ref(root, origin_ref)
    if theirs is None:
        return True
    if git(root, "cat-file", "-e", f"{theirs}:{run_file}").returncode == 0:
        return False
    return not out(root, "log", "--format=%H", "--full-history", "--diff-filter=A", theirs, "--", run_file)


def _not_found(run_file: str, rule: str) -> BranchError:
    return BranchError(1, f"{run_file}: the run commit can't be found (D30): {rule}; nothing was changed")


def run_commit(root: Path | str, tip: str, run_file: str, origin_ref: str | None) -> RunCommit:
    """The one first-parent commit in `<tip> --not <origin_ref>` that added `run_file`: a non-merge that adds exactly
    one run file (this one) and touches only paths in the branch's layout (P2-A22); else BranchError(1). A path
    outside the layout is never passed to git."""
    _run_file_ok(run_file)
    log = _paths_z(git_argv(root, "log", "-z", "--first-parent", "-m", "--diff-filter=A", "--format=%H%x09%P", tip,
                            *_not(root, origin_ref), "--", run_file, binary=True))
    commits = [entry.strip() for entry in log if entry.strip()]
    if len(commits) != 1:
        raise _not_found(run_file, "no local commit adds it" if not commits else "more than one local commit adds it")
    sha, _, parents = commits[0].partition("\t")
    if len(parents.split()) != 1:
        raise _not_found(run_file, "a merge adds it")
    rc = RunCommit(sha, [], [], [])
    for status, path in _paths(root, sha):
        if not in_layout(path):
            raise _not_found(run_file, "its commit touches a path outside the branch's layout")
        if status == "A":
            rc.added.append(path)
        elif status == "M":
            if path != "INDEX.md":
                rc.changed.append(path)
        elif status == "D":
            rc.deleted.append(path)
        else:
            raise _not_found(run_file, "its commit changes a path's type")
    if [p for p in rc.added if store.RUN_FILE.fullmatch(p)] != [run_file]:
        raise _not_found(run_file, "its commit adds more than one run file")
    parts = [store.part_file_name(run_file, n) for n in range(1, run_parts(root, sha, run_file) + 1)]
    if sorted(p for p in rc.added if p.startswith("runs/") and p != run_file) != sorted(parts):
        raise _not_found(run_file, "its commit adds part files its parts field doesn't count")
    return rc


def _part_of(path: str, run_file: str) -> bool:
    """Whether `path` is one of `run_file`'s part files (D32)."""
    match = store.PART_FILE.fullmatch(path)
    return match is not None and f"runs/{match.group(1)}.md" == run_file


def run_parts(root: Path | str, sha: str, run_file: str) -> int:
    """`parts` of `run_file` as commit `sha` holds it (D32); 0 when the file is absent, has no `parts` or doesn't
    read."""
    data = git_argv(root, "cat-file", "blob", f"{sha}:{run_file}", binary=True)
    run = store.parse_run(run_file, data.stdout)[0] if data.returncode == 0 else None
    return run.get("parts", 0) if run is not None else 0


def later_changes(root: Path | str, rc: RunCommit, tip: str, run_file: str, origin_ref: str | None) -> list[str]:
    """The paths the run commit added (and the group folders whose label it added) that a later local commit
    touched: a commit in `<rc>..<tip> --not <origin_ref>`, a non-merge by its paths against its parent, a merge by
    the paths that differ from every parent (a clean merge of origin's files doesn't count). The run file and its
    part files are not watched: the revert removes them whole, so D30's own `supersedes` appends to it never count
    (P2-A22, D32)."""
    watched = {p for p in rc.added if p not in (run_file, "INDEX.md") and not _part_of(p, run_file)}
    folders = {p.rsplit("/", 1)[0] for p in rc.added if _is_label(p)}
    hits: set[str] = set()
    for line in out(root, "rev-list", "--parents", f"{rc.sha}..{tip}", *_not(root, origin_ref)).splitlines():
        sha, *parents = line.split()
        for _status, path in _paths(root, sha, combined=len(parents) > 1):
            if path in watched:
                hits.add(path)
            folder = path.rsplit("/", 1)[0]
            if folder in folders:
                hits.add(folder)
    return sorted(hits)


def _shown(path: str) -> str:
    """A proposal path as its id; any other (layout-checked) path as it is."""
    match = store.PROPOSAL_PATH.fullmatch(path)
    return match.group(1) if match else store.safe(path)


def revert_checks(root: Path | str, tip: str, run_file: str, origin_ref: str | None) -> RunCommit:
    """The stops `revert_run` can find before writing anything: no single run commit, or a later local commit under
    a path it added (BranchError(1)); else the run commit. `resolve_stale` runs it for every revert first (D30's
    all or nothing)."""
    rc = run_commit(root, tip, run_file, origin_ref)
    later = later_changes(root, rc, tip, run_file, origin_ref)
    if later:
        raise BranchError(1, f"can't revert {run_file}: later local commits changed {', '.join(map(_shown, later))}; "
                             "run decide or resolve on them first, or drop-run (D30). Nothing was changed")
    return rc


def revert_run(root: Path | str, tip: str, run_file: str, *, origin_ref: str | None, message: str) -> str:
    """Undo the stale run's one record commit with a new commit on top of `tip`, made in a worktree (no ref moves:
    the caller moves the ref); its id. Added paths origin holds take origin's content, the others are removed;
    changed paths are undone three-way (`git merge-file`), so a later move stays; deleted paths come back. A later
    local commit under an added path, or a three-way conflict, stops before anything is written. The commit is made
    with `commit_checked`'s read checks (P2-A14). Every stop is BranchError(1)."""
    root = Path(root)
    rc = revert_checks(root, tip, run_file, origin_ref)
    theirs = ref(root, origin_ref) if origin_ref else None

    def undo(wt: Path) -> None:
        for path in rc.added:
            if path == "INDEX.md":
                continue
            if theirs and git(wt, "cat-file", "-e", f"{theirs}:{path}").returncode == 0:
                out(wt, "checkout", theirs, "--", path)
            else:
                out(wt, "rm", "-q", "--ignore-unmatch", "--", path)
        conflicts: list[str] = []
        with tempfile.TemporaryDirectory() as tmp:
            for n, path in enumerate(rc.changed):
                sides: list[str] = []
                for side, rev in (("ours", tip), ("base", rc.sha), ("theirs", f"{rc.sha}^")):
                    blob = git_argv(wt, "cat-file", "blob", f"{rev}:{path}", binary=True)
                    if blob.returncode != 0:
                        break
                    sides.append(str(Path(tmp) / f"{n}-{side}"))
                    Path(sides[-1]).write_bytes(blob.stdout)
                merged = git_argv(wt, "merge-file", "-p", *sides, binary=True) if len(sides) == 3 else None
                if merged is None or merged.returncode != 0:
                    conflicts.append(path)
                    continue
                _real_file(wt, path, may_be_missing=False).write_bytes(merged.stdout)
                out(wt, "add", "--", path)
        if conflicts:
            shown = ", ".join(map(_shown, conflicts))
            raise BranchError(1, f"can't revert {run_file}: proposal{'s' if len(conflicts) > 1 else ''} {shown} "
                                 f"{'were' if len(conflicts) > 1 else 'was'} moved since in the lines the run changed "
                                 "(D30); run decide or resolve on it first. Nothing was changed")
        for path in rc.deleted:
            if path != "INDEX.md" and git(wt, "cat-file", "-e", f"{tip}:{path}").returncode != 0:
                out(wt, "checkout", f"{rc.sha}^", "--", path)
        regenerate_index(root, wt)

    return _commit_in(root, tip, undo, message)


def _commit_in(root: Path, base: str, edit: Callable[[Path], None], message: str) -> str:
    """Run `edit` in a worktree of `base` and commit what it staged with `commit_checked`'s read checks (P2-A14),
    moving no ref; the new commit, which the caller moves the ref to."""
    with worktree(root, base) as wt:
        edit(wt)
        return commit_checked(wt, message, tracker=tracker(root), move=False)


def drop_run(root: Path | str, run_file: str) -> list[str]:
    """D30's way out, run only by a person (never granted): remove `run_file` from the local branch; the messages.

    The local branch must hold it and origin's tip (fetched first, with D31 (d)'s purge check) must not: either is
    BranchError(2). When origin's branch was deleted (`remote_state` "absent") nothing is fetched and its tip holds
    nothing, so `push`'s D30 stop against the stale tracking ref still has this way out (AC59). A run file that
    never reached origin has its record commit reverted with `revert_run` (whoever ran it), whose stops name the
    paths to settle first; one origin once held but no longer holds loses only its own file and its part files
    (D32). The local ref moves conditionally; nothing is pushed (the next `push` sends it, P2-A23)."""
    root = Path(root)
    _run_file_ok(run_file)
    remove_leftover_worktrees(root)
    local = ref(root, REF)
    if local is None:
        raise BranchError(2, "there is no local proposals branch; run fetch first")
    if not has_marker(root, REF):
        raise no_marker("the local branch")
    if git(root, "cat-file", "-e", f"{local}:{run_file}").returncode != 0:
        raise BranchError(2, f"no run file {run_file} on the local branch")
    present = remote_state(root) == "present"     # "absent": origin's branch was deleted and its tip holds nothing
    if present:
        _fetch_checked(root)
    theirs = ref(root, ORIGIN_REF)                 # local_only and revert_run still read it, as push's D30 check does
    if present and theirs is not None and git(root, "cat-file", "-e", f"{theirs}:{run_file}").returncode == 0:
        raise BranchError(2, f"origin's branch holds {run_file}; drop-run takes only a run file origin lacks (D30)")
    if local_only(root, run_file):
        new = revert_run(root, local, run_file, origin_ref=ORIGIN_REF if theirs else None,
                         message=f"drop-run {run_file} (D30)")
    else:
        own = [run_file, *(store.part_file_name(run_file, n) for n in range(1, store.PARTS_MAX + 1))]   # in LAYOUT
        new = _commit_in(root, local, lambda wt: out(wt, "rm", "-q", "--ignore-unmatch", "--", *own),   # nothing else
                         f"drop-run {run_file}: origin once held it (D30)")
    if git(root, "update-ref", "-m", "proposals: drop-run", REF, new, local).returncode != 0:
        raise BranchError(1, "the local branch moved during drop-run; nothing was overwritten, run it again")
    return [f"dropped {run_file}; run proposals.py push to send it"]


# --- K5: the overlap check and its rollback ------------------------------------------------------------------

OVERLAP_SHOWN = 20


def _listed(found: list[str]) -> str:
    """The first OVERLAP_SHOWN changes, and how many more."""
    return ", ".join(found[:OVERLAP_SHOWN]) + (f" and {len(found) - OVERLAP_SHOWN} more"
                                               if len(found) > OVERLAP_SHOWN else "")


def covered_changes(root: Path | str, ref: str) -> dict[str, str]:
    """change -> the run file covering it, from every well-formed `runs/*.md` on `ref` (first by name wins)."""
    covered: dict[str, str] = {}
    for name, run in sorted(store.read_branch(Path(root), ref).runs.items()):
        for entry in run["covered"]:
            covered.setdefault(entry["change"], name)
    return covered


def overlap(root: Path | str, local_before: str, local_after: str, origin_ref: str) -> list[str]:
    """The changes covered both by a run file added between `local_before` and `local_after` and by a run file on
    `origin_ref`. A run file already on origin (the same name) is origin's, not one this push adds."""
    before = store.read_branch(Path(root), local_before).runs
    after = store.read_branch(Path(root), local_after).runs
    theirs = store.read_branch(Path(root), origin_ref).runs
    added = {name: run for name, run in after.items() if name not in before and name not in theirs}
    covered = {entry["change"] for run in theirs.values() for entry in run["covered"]}
    return sorted({entry["change"] for run in added.values() for entry in run["covered"] if entry["change"] in covered})


def _check_overlap(root: Path, before: str, after: str, current: str) -> None:
    """K5: when this run's run file covers a change origin's run files already cover, move the local ref back from
    `current` to `before` (conditionally: a ref moved meanwhile is left alone) and stop."""
    found = overlap(root, before, after, ORIGIN_REF)
    if not found:
        return
    shown = _listed(found)
    if current != before and git(root, "update-ref", "-m", "proposals: overlap rollback", REF, before,
                                 current).returncode != 0:
        raise BranchError(1, f"overlap: origin's run files already cover {shown}; the local branch moved meanwhile, "
                             "so this run's commit was not dropped. Nothing was pushed")
    raise BranchError(1, f"overlap: origin's run files already cover {shown}; this run's commit was dropped and "
                         "the local branch is back where the run found it. Nothing was pushed: run again")


# --- D30: stale runs in push and fetch -----------------------------------------------------------------------

STOP_TAIL = "nothing was pushed; the local branch is unchanged"
_NOTHING_CHANGED = re.compile(r"[;.] [Nn]othing was changed$")


def _runs_on(root: Path | str, rev: str) -> set[str]:
    """The names of the files under `runs/` on `rev`, well-formed or not."""
    return set(_paths_z(git_argv(root, "ls-tree", "-r", "-z", "--name-only", rev, "--", "runs", binary=True)))


def _stale_state(root: Path, tip: str, origin_ref: str,
                 recorded: frozenset[str]) -> tuple[dict[str, dict], dict[str, dict], list[str]]:
    """(tip's runs, origin's runs, the stale run files): those on `tip` that origin's tip lacks, minus `recorded`,
    in name order (P2-A20)."""
    ours = store.read_branch(root, tip).runs
    theirs = store.read_branch(root, origin_ref).runs
    on_origin = _runs_on(root, origin_ref)
    return ours, theirs, sorted(n for n in ours if n not in on_origin and n not in recorded)


def stale_runs(root: Path | str, tip: str, origin_ref: str, *, recorded: frozenset[str] = frozenset()) -> list[str]:
    """The run files on `tip` that origin's tip lacks, leaving out `recorded` (the run just recorded, K5's), in name
    order (P2-A20)."""
    return _stale_state(Path(root), tip, origin_ref, recorded)[2]


def _overlaps(root: Path, tip: str, origin_ref: str, recorded: frozenset[str]
              ) -> tuple[dict[str, dict], dict[str, dict], dict[str, dict[str, list[str]]]]:
    ours, theirs, stale = _stale_state(root, tip, origin_ref, recorded)
    covered = store.effective_covered({**theirs, **ours})      # tip's copy wins a shared name
    found: dict[str, dict[str, list[str]]] = {}
    for name in stale:
        mine = {e["change"] for e in covered[name]}
        for other in sorted(theirs):
            both = sorted(mine & {e["change"] for e in covered[other]})
            if both:
                found.setdefault(name, {})[other] = both
    return ours, theirs, found


def overlaps(root: Path | str, tip: str, origin_ref: str, *,
             recorded: frozenset[str] = frozenset()) -> dict[str, dict[str, list[str]]]:
    """stale run -> {origin's run file: the changes both still cover}, with `store.effective_covered` over the runs
    of both trees (tip's copy wins a shared name), so a change a person run already superseded doesn't overlap."""
    return _overlaps(Path(root), tip, origin_ref, recorded)[2]


def _added_ids(run: dict) -> str:
    """A run's `added` proposal ids that match `store.ID`; anything else is left out, never printed."""
    added = run.get("added")
    ids = [i for i in added if isinstance(i, str) and store.ID.fullmatch(i)] if isinstance(added, list) else []
    return f"added proposals {', '.join(ids)}" if ids else "added no proposals"


def resolve_stale(root: Path | str, tip: str, origin_ref: str, *, recorded: frozenset[str] = frozenset(),
                  can_append: bool) -> tuple[str, list[str]]:
    """D30's (a)-(c) for the stale run files on `tip` that overlap origin's: a local-only `schedule` run is reverted,
    a local-only `person` run against `schedule` runs only gets a `supersedes` append (when `can_append`: the tree
    holds origin's run files), and anything else stops. Every stop is found before anything is written (all or
    nothing): BranchError(1) naming each run file and change, and no commit. No ref moves; returns the commit to move
    the ref to (`tip` when nothing changes) and the messages."""
    root = Path(root)
    ours, theirs, found = _overlaps(root, tip, origin_ref, recorded)
    reverts: list[str] = []
    appends: list[str] = []
    stops: list[str] = []
    for name in sorted(found):
        pairs = sorted(found[name].items())
        if not local_only(root, name, origin_ref):
            stops += [f"run {name} was pushed once and origin no longer holds it; it and {other} both cover "
                      f"{_listed(both)}; remove it with `proposals.py drop-run {name}` (D30)" for other, both in pairs]
        elif store.ran_by(ours[name]) == "schedule":
            try:
                revert_checks(root, tip, name, origin_ref)
            except BranchError as error:
                stops.append(_NOTHING_CHANGED.sub("", error.message))
            else:
                reverts.append(name)
        elif any(store.ran_by(theirs[other]) == "person" for other, _both in pairs):
            stops += [f"local person run {name} and origin's person run {other} both cover {_listed(both)}; keep one "
                      "with `proposals.py drop-run <run file>` (D30)"
                      for other, both in pairs if store.ran_by(theirs[other]) == "person"]
        elif can_append:
            appends.append(name)
    if stops:
        raise BranchError(1, "\n".join([*stops, STOP_TAIL]))
    head, messages = tip, []
    for name in reverts:
        head = revert_run(root, head, name, origin_ref=origin_ref, message=f"revert stale run {name} (D30)")
        messages += [f"reverted stale schedule run {name}: origin's {other} covers {len(both)} of its changes (D30)"
                     for other, both in sorted(found[name].items())]
    for name in appends:
        head = _append_supersedes(root, head, name, found[name])
        messages += [f"{name} supersedes {other} for {len(both)} changes (D30); {other} {_added_ids(theirs[other])}"
                     for other, both in sorted(found[name].items())]
    return head, messages


def _append_supersedes(root: Path, head: str, name: str, pairs: dict[str, list[str]]) -> str:
    """A commit on `head` that appends `{run}` for each run of `pairs` not already in run file `name`'s `supersedes`
    and changes nothing else, made only when the result passes the read check (P2-A19, D32); `head` itself when
    nothing is new. An append that would take the run file past 20 KB stops (D30 (c), A29). No ref moves."""
    data = git_argv(root, "cat-file", "blob", f"{head}:{name}", binary=True)
    run, _problem = store.parse_run(name, data.stdout) if data.returncode == 0 else (None, None)
    if run is None:
        raise BranchError(1, f"{name}: cannot be read for the supersedes append; nothing was changed")
    listed = {e["run"] for e in store.supersedes(run)}
    new = [other for other in sorted(pairs) if other not in listed]
    if not new:
        return head
    run["supersedes"] = [*store.supersedes(run), *({"run": other} for other in new)]
    text = store.render_run(run)
    if len(text.encode("utf-8")) > store.MAX_BYTES:
        raise BranchError(1, f"{name}: a supersedes append would take it past 20 KB; remove a run with "
                             "`proposals.py drop-run <run file>` (D30, D32); nothing was pushed")
    with worktree(root, head) as wt:
        _real_file(wt, name, may_be_missing=False).write_text(text, encoding="utf-8")
        out(wt, "add", "--", name)
        if name not in store.read_branch(wt, out(wt, "write-tree")).runs:
            raise BranchError(1, f"{name}: the supersedes append fails the read check; nothing was changed")
        commit_checked(wt, f"{name} supersedes schedule runs (D30)", tracker=tracker(root), move=False)
        return out(wt, "rev-parse", "HEAD")


def d30_stops(root: Path | str) -> list[str]:
    """Read only, no network: "<stale run> and <origin's run> both cover <changes>" for every overlap left between
    the local branch and origin's remote-tracking ref; [] with either missing (P2-A17). Plan 4's `select` refuses
    while it is non-empty."""
    root = Path(root)
    local, theirs = ref(root, REF), ref(root, ORIGIN_REF)
    if local is None or theirs is None:
        return []
    found = overlaps(root, local, theirs)
    return [f"{name} and {other} both cover {_listed(both)}"
            for name in sorted(found) for other, both in sorted(found[name].items())]


def _d30_before(root: Path, local: str, recorded: frozenset[str], note: Callable[[str], None]) -> str:
    """D30 before a merge, against origin's tip: stops found, schedule runs reverted, and a person run's append made
    when `local` already holds origin's tip. Moves the local ref from `local`, conditionally; the new tip."""
    theirs = ref(root, ORIGIN_REF)
    if theirs is None:
        return local
    new, messages = resolve_stale(root, local, ORIGIN_REF, recorded=recorded,
                                  can_append=_ancestor(root, theirs, local))
    if new != local and git(root, "update-ref", "-m", "proposals: D30", REF, new, local).returncode != 0:
        raise BranchError(1, "the local branch moved during D30's check; nothing was overwritten, run the command "
                             "again")
    for message in messages:
        note(message)
    return new


def _d30_after(root: Path, merged: str, recorded: frozenset[str], note: Callable[[str], None]) -> str:
    """D30 after a merge (a person run's `supersedes` append needs origin's run files on the tree); the commit to
    move the ref to, which the caller moves."""
    new, messages = resolve_stale(root, merged, ORIGIN_REF, recorded=recorded, can_append=True)
    for message in messages:
        note(message)
    return new


# --- K5, K8: the push ----------------------------------------------------------------------------------------

def push_once(root: Path | str) -> str:
    """One push of the local branch to origin's, never forced: "ok", "rejected" (not a fast-forward: fetch, merge,
    retry) or "refused" (the remote declined it: reported, never retried). A failed transport is BranchError(1)."""
    result = git_argv(root, "push", "--porcelain", "--no-verify", "origin", f"{REF}:{REF}", network=True)   # D35
    if result.returncode == 0:
        return "ok"
    for line in result.stdout.splitlines():
        if not line.startswith("!"):
            continue
        if "[remote rejected]" in line or "[remote failure]" in line:
            return "refused"
        if "[rejected]" in line:
            return "rejected"
    raise BranchError(1, f"push failed{_detail(result.stderr)}; the local branch keeps its commits and the next "
                         "push sends them")


def _checks_before_push(root: Path, before: str | None, local: str, recorded: frozenset[str],
                        note: Callable[[str], None]) -> str:
    """K5's rollback check of the run just recorded (when `before` is given), then the record commit shape of every
    local-only run file, then D30's before-merge stage (P2-A20); the local tip after them. A rollback after an
    earlier D30 commit in the same push drops that commit too. Runs only when origin's remote-tracking ref
    resolves: with none, every run reads as local-only and a merged-in run as "a merge adds it" (D31's recreation)."""
    if before is not None:
        _check_overlap(root, before, local, local)
    _check_record_commits(root, local)
    return _d30_before(root, local, recorded, note)


def _check_record_commits(root: Path, local: str) -> None:
    """D32, P3-A16: every run file on `local` that origin's tip lacks and that never reached origin (well-formed or
    skipped on read) must have a record commit `run_commit` finds; else its BranchError(1) stops the push, whatever
    the overlap. A run skipped for a part its `parts` doesn't count covers nothing, so no D30 check would see it."""
    on_origin = _runs_on(root, ORIGIN_REF)
    for name in sorted(n for n in _runs_on(root, local) if store.RUN_FILE.fullmatch(n) and n not in on_origin):
        if local_only(root, name):
            run_commit(root, local, name, ORIGIN_REF)


def _fetch_checked(root: Path) -> str:
    """`fetch_ref` (with D31 (d)'s purge check), then origin's marker; origin's tip."""
    theirs = fetch_ref(root)
    if not has_marker(root, ORIGIN_REF):
        raise no_marker("origin's branch")
    return theirs


def push(root: Path | str, *, before: str | None,
         report: Callable[[str], None] | None = None) -> list[str]:
    """Send the local branch to origin (K5, K8, D9); the messages, each also passed to `report` as it happens.

    The target check first, with no bypass. With `before` (the local tip before this run's commit), the overlap
    check runs against origin's tip before the push, again after a rejection's fetch, and after the merge; an
    overlap moves the local ref back to `before` and stops. A rejected push is fetched, merged (a proposal conflict
    stops, D9) and retried once; a refused one is never retried. After each K5 check, D30's before-merge stage
    resolves stale runs, and the merge runs D30's after-merge stage (P2-A20). When this clone has fetched before
    and origin's branch is present, origin is fetched and checked first, so a purge that rewound origin is refused
    before anything is pushed (D31 (d)); a deleted origin branch is recreated by the push."""
    root = Path(root)
    messages: list[str] = []

    def note(message: str) -> None:
        messages.append(message)
        if report is not None:
            report(message)

    if not changes.has_origin(root):
        note("no origin; the branch stays local")
        return messages
    note(f"target {push_target(root)}")
    remove_leftover_worktrees(root)
    local = ref(root, REF)
    if local is None:
        raise BranchError(2, "there is no local proposals branch to push; run fetch first")
    if not has_marker(root, REF):
        raise no_marker("the local branch")
    recorded = frozenset() if before is None else frozenset(
        set(store.read_branch(root, local).runs) - set(store.read_branch(root, before).runs))
    if ref(root, ORIGIN_REF) is not None:
        if remote_state(root) == "present":     # "absent": origin's branch was deleted; push_once recreates it
            _fetch_checked(root)                # D31 (d): a purge is refused before the first push (P3-A10)
        local = _checks_before_push(root, before, local, recorded, note)
    outcome = push_once(root)
    if outcome == "rejected":
        theirs = _fetch_checked(root)
        local = _checks_before_push(root, before, local, recorded, note)
        if local != theirs and _ancestor(root, local, theirs):
            if git(root, "update-ref", "-m", "proposals: fast-forward", REF, theirs, local).returncode != 0:
                raise BranchError(1, "the local branch moved during the push; nothing was overwritten, push again")
            note("fast-forwarded to origin's proposals")
        elif local != theirs and not _ancestor(root, theirs, local):
            check = None if before is None else (lambda merged: _check_overlap(root, before, merged, local))
            for message in _merge_into_local(root, local, check,
                                             then=lambda merged: _d30_after(root, merged, recorded, note)):
                note(message)
        outcome = push_once(root)
        if outcome == "rejected":
            raise BranchError(1, "origin's branch moved again during the push; it was retried once and not again. "
                                 "The local branch keeps its commits and the next push sends them")
    if outcome == "refused":
        raise BranchError(1, "origin refused the push of the proposals branch (a hook or a branch rule declined it); "
                             "it was not retried. The local branch keeps its commits")
    note("pushed the proposals branch to origin")
    return messages
