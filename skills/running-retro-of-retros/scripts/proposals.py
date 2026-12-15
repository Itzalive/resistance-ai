#!/usr/bin/env python3
"""The one writer of the `retrospective-proposals` branch (#132 A19).

  proposals.py fetch
  proposals.py record (--run <nonce> | --check)
  proposals.py push

  Every git this script starts runs with no repository hooks and no fsmonitor (D35, AC63): the writing commands
  run outside the sandbox. Every command that writes through a worktree (all but list, `sync --list` and
  `file --draft`) first checks that a worktree can be created under the git common directory; when the sandbox
  makes `.git/worktrees` read-only, it exits 1 before anything else and prints this installation's exact
  `sandbox.excludedCommands` entries (D34, AC62, AC64).

  fetch    remove worktrees a killed run left; check and
           print origin's push target (K8); create the branch's orphan root when origin has none (K4), else fetch
           origin's branch and merge it into the local one, never resetting it (K5). A conflict in a
           proposal file stops and resolves nothing (D9); a group label conflict keeps origin's and INDEX.md is
           regenerated (D28)
  record   write the run's outcome as one commit on the local branch, then push it (K3, K5). It reads only the
           stored copies in the run's state folder (`run.json`, `window.json`, `judge-<n>.json`), never the replies
           folder (D29); `ran_by` comes from `run.json`, never from an argument (D30). Every string from a reply is
           checked (`recordplan`, `checks`), and the commit re-reads what it writes (P2-A14). Prints counts and ids.
           `--check` runs only the worktree check (step 1, AC64: it runs unsandboxed only through record's own
           entry), reads no run and writes nothing
  list [--state <s>]
           print one line per proposal (id, state, kind, item and change counts, target; never a body), then each
           problem and each rewritten history (K12) to stderr. Read-only
  decide <id> <state> [--reason-file F]
           a person's move of one proposal (A18, K13): only the moves in `store.PERSON_MOVES`; every move but
           `accepted` needs a reason from a file (UTF-8, LF, cut at 2,000 characters, no secret, K18), kept in
           `history`. Commits, pushes, and for `accepted` prints the issue draft's fields; files nothing
  resolve (<id> --take local|origin)+
           complete a merge a proposal conflict stopped (D9, D24, A26): fetch, redo the merge, take the chosen side
           of each conflicting proposal and append the other side's moves to its `history` as `superseded`; labels
           and INDEX.md as in fetch. Every conflicting proposal needs a choice, else nothing is committed. Commits
           with the read check of what differs from both parents (P3-A6), then pushes
  file <id> (--draft <out> | --issue <issue id>)
           file an `accepted` proposal as a tracker issue, in two person-run calls around the tracker command in
           `references/issues.md` (K6, K7, P3-A2): `--draft` writes the allowlist body (id, kind, target, counts,
           the proposal's branch path) to <out> and the title to <out>.title; `--issue` records the id the tracker
           printed (checked against its pattern), once, and pushes. Refuses with no tracker, with `tracker_comments`
           not true, for a proposal not accepted or already filed. Runs no tracker command
  sync (--list | --closed <id>...)
           archive `accepted` proposals whose filed issue is closed (A18, P3-A3), in two person-run calls around the
           state command in `references/issues.md`: `--list` prints `<proposal id> <issue id>` for each accepted
           proposal with an issue; `--closed` archives those ids (reason `issue closed`) in one commit and pushes,
           refusing the whole call naming each id that isn't accepted with an issue. Reads only ids; runs no tracker
           command. With no tracker, exits 2
  push     check and print origin's push target (K8, no bypass), then push the local branch, never forced. A
           rejected push is fetched, merged (D9 as in fetch) and retried once; a push origin refuses is reported
           and not retried. With no origin the branch stays local (A20)

Exit codes: 0 done; 1 git failed, a merge conflict, an overlap, an existing run file, or a refused push; 2 the
routine can't go on as asked (no marker, another push repository, a newer format, a bad run folder or
`window.json`, judging not done, no `ran_by`). Every message starts `proposals:`.
"""
from __future__ import annotations

import argparse
import contextlib
import json
import os
import re
import secrets
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import branchops  # noqa: E402
import changes  # noqa: E402  (default_branch; on sys.path through store)
import checks  # noqa: E402
import gather  # noqa: E402  (checkout_root; on sys.path through store)
import recordplan  # noqa: E402
import runfolders  # noqa: E402
import store  # noqa: E402

CALL = re.compile(r"[1-9][0-9]*")
HEX_ID = re.compile(r"(?<![0-9A-Fa-f])[0-9A-Fa-f]{40}(?:[0-9A-Fa-f]{24})?(?![0-9A-Fa-f])")


def say(*lines: str, err: bool = False) -> None:
    for line in lines:
        print(f"proposals: {line}", file=sys.stderr if err else sys.stdout)


# The commands that write through a temporary worktree (D34), and whether each takes arguments.
SANDBOX_EXCLUDED = (("fetch", False), ("record", True), ("push", False), ("decide", True), ("resolve", True),
                    ("sync", True), ("file", True), ("drop-run", True))


def sandbox_entries() -> list[str]:
    """This installation's `sandbox.excludedCommands` entries: the script's exact absolute path, quoted, with no
    wildcard in it (a path wildcard would match a copy a sandboxed command wrote), and ` *` only after the
    subcommand. The path is the one the skill ran, unresolved: a symlinked install must match the command text."""
    script = os.path.abspath(__file__)
    return [f'python3 "{script}" {name}' + (" *" if takes_args else "") for name, takes_args in SANDBOX_EXCLUDED]


def worktrees_writable(root: Path) -> bool:
    """Whether a worktree can be created: make and remove an empty `<common>/worktrees/retro-probe-<hex>`. A missing
    `worktrees` is created and left, as git itself creates and keeps it."""
    worktrees = branchops.common_dir(root) / "worktrees"
    probe = worktrees / f"retro-probe-{secrets.token_hex(8)}"
    try:
        worktrees.mkdir(exist_ok=True)
        probe.mkdir()
    except OSError:
        return False
    finally:
        with contextlib.suppress(FileNotFoundError):
            probe.rmdir()
    return True


def writable_place(path: str | Path, tree: str | Path | None) -> str | None:
    """Which place the sandbox can write holds `path` (unresolved or resolved), or None: the working tree `tree`,
    the temporary directory, or /tmp (TMPDIR may point elsewhere; /tmp stays writable)."""
    places = [("the working tree", tree)] if tree else []
    places += [("the temporary directory", tempfile.gettempdir()), ("the temporary directory", "/tmp")]
    path = Path(os.path.abspath(path))
    for name, place in places:
        place = Path(os.path.abspath(place))
        if any(p.is_relative_to(place) or p.is_relative_to(place.resolve()) for p in (path, path.resolve())):
            return name
    return None


def writable_install(root: Path) -> str | None:
    """Where the sandbox could rewrite this script, or None. An exact-path entry would then run whatever a sandboxed
    command wrote there, unsandboxed: the working tree (`--plugin-dir .`, evals) or the temporary directory."""
    return writable_place(os.path.abspath(__file__), branchops.out(root, "rev-parse", "--show-toplevel"))


def _tree_without_git(cwd: Path) -> Path | None:
    """The working tree holding `cwd`, found by its `.git` entry: no git runs before git itself is checked."""
    for folder in (cwd, *cwd.parents):
        if os.path.lexists(folder / ".git"):
            return folder
    return None


def _rev_parse(cwd: Path, *args: str) -> str | None:
    result = subprocess.run(["git", "rev-parse", "--path-format=absolute", *args], cwd=cwd, capture_output=True,
                            text=True, encoding="utf-8", errors="replace", check=False)
    return result.stdout.strip() or None if result.returncode == 0 else None


def _config_files(cwd: Path) -> list[str]:
    """Every config file git reads here (`--includes`), absolute. A relative origin is relative to the directory git
    works in: the top of the working tree, or the git directory of a bare repository."""
    result = subprocess.run(["git", "config", "--list", "--show-origin", "--includes", "-z"], cwd=cwd,
                            capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    base = _rev_parse(cwd, "--show-toplevel") or _rev_parse(cwd, "--absolute-git-dir") or str(cwd)
    fields = result.stdout.split("\0")
    files = {field[len("file:"):] for field in fields[0::2] if field.startswith("file:")}
    return sorted(os.path.join(base, f) for f in files)


def unsafe_tools(cwd: Path) -> list[str]:
    """D35, AC65: what a sandboxed command could have written that this unsandboxed process would run or read: the
    interpreter (`sys.executable`, `sys.prefix`), the `git` and `ssh` on PATH, and every config file git reads, when
    one is in the working tree, the temporary directory or /tmp. The repository's own `config` and `config.worktree`
    in its git and common directories are allowed (the sandbox denies writes there), and so are the files that
    GIT_CONFIG_GLOBAL and GIT_CONFIG_SYSTEM name (the person's environment, which a sandboxed command can't set).
    The tools are checked first, so a planted git never runs."""
    tree = _tree_without_git(cwd)
    found = []
    for what, path in (("the Python interpreter", sys.executable), ("the Python prefix", sys.prefix),
                       ("git", shutil.which("git")), ("ssh", shutil.which("ssh"))):
        place = writable_place(path, tree) if path else None
        if place is not None:
            found.append(f"{what} ({path}) is in {place}")
    if found:
        return found
    own = [d for d in (_rev_parse(cwd, "--absolute-git-dir"), _rev_parse(cwd, "--git-common-dir")) if d]
    allowed = {os.path.realpath(os.path.join(d, name)) for d in own for name in ("config", "config.worktree")}
    allowed |= {os.path.realpath(os.environ[name]) for name in ("GIT_CONFIG_GLOBAL", "GIT_CONFIG_SYSTEM")
                if os.environ.get(name)}
    for path in _config_files(cwd):
        if os.path.realpath(path) in allowed:
            continue
        place = writable_place(path, tree)
        if place is not None:
            found.append(f"the git config file {path} is in {place}")
    return found


def sandbox_refused(root: Path) -> bool:
    """D34, AC62, AC64: True, after printing why and this installation's entries (or why it gets none), when the
    sandbox stops a worktree from being made. Every writing command runs it first, before any fetch, merge, read of
    a run or other write."""
    if worktrees_writable(root):
        return False
    first = ("D34: the Bash sandbox makes `.git/worktrees` read-only, so no write to the proposals branch can run; "
             "nothing was fetched or written")
    place = writable_install(root)
    if place is not None:
        say(first, f"this proposals.py is in {place}, which the sandbox can write, so it gets no entries: an "
                   "exact-path entry would run unsandboxed whatever a sandboxed command wrote there; run the routine "
                   "from an installed plugin", err=True)
        return True
    say(first, "a person adds these sandbox.excludedCommands entries (this installation's exact path; a plugin update "
               "changes it), then runs the routine again:", json.dumps(sandbox_entries()), err=True)
    return True


def writes(args: argparse.Namespace) -> bool:
    """Whether the command writes through a worktree, so probes first: every command in SANDBOX_EXCLUDED but
    `sync --list` and `file --draft`, which only read the local branch."""
    if args.command == "sync":
        return not args.list
    if args.command == "file":
        return args.draft is None
    return args.command in dict(SANDBOX_EXCLUDED)


def cmd_fetch(root: Path) -> int:
    say(*branchops.fetch(root))
    return 0


def cmd_record_check(root: Path) -> int:
    """AC64: step 1's check that record's own entry is in place (the probe ran in `main`); reads no run."""
    say("record: the sandbox lets proposals.py record write")
    return 0


def cmd_push(root: Path) -> int:
    """A person's push after a failed run: there is no run commit to drop, so no overlap rollback."""
    branchops.push(root, before=None, report=say)
    return 0


# ---- record: inputs ----------------------------------------------------------------------------------------------

_MISSING = object()


def _stored(run: runfolders.Run, name: str) -> object:
    """A JSON file of the run's state folder (never the replies folder): its value, _MISSING, or None when it isn't
    JSON. A symlink or a non-regular file is a RunError."""
    text = runfolders.read_regular(run.state / name, name)
    if text is None:
        return _MISSING
    try:
        return json.loads(text)
    except ValueError:
        return None


def _judges(run: runfolders.Run, state: dict) -> tuple[list[object], list[str]]:
    """The stored judge replies in call order (an unreadable one stands as None, which `plan` refuses), and notes."""
    calls = state.get("calls", {}).get("judge", {}) if isinstance(state.get("calls"), dict) else {}
    calls = calls if isinstance(calls, dict) else {}
    replies: list[object] = []
    notes: list[str] = []
    for key in sorted((k for k in calls if isinstance(k, str) and CALL.fullmatch(k)), key=int):
        reply = _stored(run, f"judge-{key}.json")
        if reply is _MISSING:
            notes.append(f"judge {key}: no stored reply")
            continue
        replies.append(reply)
    return replies, notes


def _tree(root: Path) -> set[str]:
    """The paths in the default branch's tree (K1 and K18's exemption); empty when there is none."""
    default = changes.default_branch(root)
    if default is None:
        return set()
    result = branchops.git(root, "ls-tree", "-r", "--name-only", "-z", f"{default}^{{tree}}")
    return {p for p in result.stdout.split("\0") if p} if result.returncode == 0 else set()


def _commits(root: Path, texts: list[str]) -> set[str]:
    """The full commit ids written in `texts` that exist in the repository (K18's exemption), lowercased."""
    wanted = sorted({m.lower() for t in texts for m in HEX_ID.findall(t)})
    if not wanted:
        return set()
    result = branchops.git(root, "cat-file", "--batch-check", input="".join(f"{w}\n" for w in wanted))
    found = set()
    for line in result.stdout.splitlines():
        parts = line.split()
        if len(parts) == 3 and parts[1] == "commit":
            found.add(parts[0])
    return found & set(wanted)


def _risk(root: Path) -> tuple[list[str], str]:
    """(every path glob of the risk overlay's rows, the overlay's path) with risk-paths.py's own reader (P2-A10). A
    missing or malformed overlay has no rows; the overlay itself and the defaults file stay High."""
    module = recordplan.risk_paths()
    overlay, _note = module.overlay_path(root)
    try:
        rows = module.parse((root / overlay).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, module.Malformed):
        rows = []
    return [glob for _area, globs, _lenses in rows for glob in globs], overlay


# ---- record: writing in the worktree -----------------------------------------------------------------------------

def _safe_parent(wt: Path, rel: str) -> Path:
    """wt/rel, after making each folder on the way a real directory: a symlink or a file there (a branch anyone can
    push to may hold one) stops the run before anything outside the worktree is touched."""
    parts = rel.split("/")
    here = wt
    for part in parts[:-1]:
        here = here / part
        try:
            mode = os.lstat(here).st_mode
        except FileNotFoundError:
            os.mkdir(here)
            continue
        if not stat.S_ISDIR(mode):
            raise branchops.BranchError(1, f"{store.safe(rel)}: a folder on its path is a symlink or a file; "
                                           "nothing was written")
    path = wt / rel
    if path.is_symlink() or (os.path.lexists(path) and not path.is_file()):
        raise branchops.BranchError(1, f"{store.safe(rel)}: a symlink or not a regular file; nothing was written")
    return path


def _write(wt: Path, rel: str, data: bytes | str) -> None:
    path = _safe_parent(wt, rel)
    path.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))


def _exists(wt: Path, rel: str) -> bool:
    return os.path.lexists(wt / rel)


def _groups(wt: Path, window: dict, outcome: recordplan.Outcome, *, inputs: list[str], tree: set[str],
            commits: set[str]) -> tuple[list[tuple[str, list[str]]], list[str]]:
    """Group folders (D27): a label for a folder that has none, after `checks.label_problems`; the text-id files of
    new and changed groups (only added); `unjudged` markers added for `window["unjudged"]` and removed for the
    groups in `outcome.judged`. A group whose label is refused isn't created; (its id, its problems) and its texts
    (unsent) are returned."""
    refused: list[tuple[str, list[str]]] = []
    unsent: list[str] = []
    for gid, group in sorted(window["groups"].items()):
        folder = f"groups/{gid}"
        if not _exists(wt, f"{folder}/label"):
            problems = checks.label_problems(group["label"], inputs=inputs, tree=tree, commits=commits)
            if problems:
                refused.append((gid, problems))
                unsent += group["texts"]
                continue
            _write(wt, f"{folder}/label", group["label"] + "\n")
        if group["new"] or group["changed"]:
            for tid in group["texts"]:
                name = f"{folder}/{store.text_file(tid)}"
                if not _exists(wt, name):
                    _write(wt, name, "")
    for gid in window["unjudged"]:
        if _exists(wt, f"groups/{gid}/label") and not _exists(wt, f"groups/{gid}/unjudged"):
            _write(wt, f"groups/{gid}/unjudged", "")
    for gid in outcome.judged:
        if _exists(wt, f"groups/{gid}/unjudged"):
            _safe_parent(wt, f"groups/{gid}/unjudged").unlink()
    return refused, unsent


def _summary(outcome: recordplan.Outcome, window: dict, added: list[store.Proposal], refused: list[str],
             labels: list[tuple[str, list[str]]]) -> dict:
    """The one dict both the printed report and the run file's front matter list (ids and counts only)."""
    return {"added": [p.meta["id"] for p in added], "updated": [p.meta["id"] for p in outcome.updated],
            "reopened": [p.meta["id"] for p in outcome.reopened], "held_back": outcome.held_back,
            "fix_did_not_hold": outcome.fix_did_not_hold, "unchecked_accepted": outcome.unchecked_accepted,
            "over_cap": outcome.over_cap, "refused": len(refused), "labels_refused": [gid for gid, _ in labels],
            "unjudged": window["unjudged"]}


def _report(summary: dict, refused: list[str], labels: list[tuple[str, list[str]]], notes: list[str]) -> list[str]:
    held = ", ".join(f"{h['proposal']} (items {h['items']}, items_at {h['items_at']})" for h in summary["held_back"])
    lines = [f"added {len(summary['added'])}", f"updated {len(summary['updated'])}",
             f"reopened {len(summary['reopened'])}",
             f"held back {len(summary['held_back'])}" + (f": {held}" if held else ""),
             f"refused {summary['refused']}" + (f" ({'; '.join(refused)})" if refused else ""),
             f"unjudged {len(summary['unjudged'])}"]
    lines += [f"group {gid}: label refused ({'; '.join(problems)})" for gid, problems in labels]
    if summary["fix_did_not_hold"]:
        lines.append("the fix didn't hold: " + ", ".join(summary["fix_did_not_hold"]))
    if summary["unchecked_accepted"]:
        lines.append("accepted, not yet checked: " + ", ".join(summary["unchecked_accepted"]))
    if summary["over_cap"]:
        lines.append(f"over the first run's cap of {recordplan.FIRST_RUN_CAP}: {len(summary['over_cap'])}")
    return lines + notes


# ---- record ------------------------------------------------------------------------------------------------------

def cmd_record(root: Path, nonce: str) -> int:
    """K3, K5, D27, D28, D29, D30: the run's outcome as one commit, then the push; the run folders go on success."""
    run = runfolders.open_run(root, nonce)
    state = runfolders.load_state(run)
    if state.get("judging_done") is not True:
        raise branchops.BranchError(2, "judging isn't done: record runs after the last judge call")
    ran_by = state.get("ran_by")
    if ran_by not in store.RAN_BY:
        raise branchops.BranchError(2, "run.json holds no ran_by of schedule or person: start the run with "
                                       "window.py select")
    window = _stored(run, "window.json")
    if window is _MISSING or window is None:
        raise branchops.BranchError(2, "window.json: " + ("missing from the run's state folder" if window is _MISSING
                                                           else "not JSON"))
    judges, notes = _judges(run, state)
    tracker = branchops.tracker(root)
    before = branchops.ref(root, branchops.REF)
    if before is None:
        raise branchops.BranchError(2, "there is no local proposals branch; run fetch first")
    if not branchops.has_marker(root, before):
        raise branchops.no_marker("the local branch")
    branch = store.read_branch(root, before, tracker)
    if not branch.ok:
        raise branchops.BranchError(1, "the local proposals branch cannot be read; nothing was written")
    if branch.newer:
        raise branchops.BranchError(2, "\n".join([*filter(None, map(store.newer_notice, branch.problems)),
                                                  "nothing was written"]))
    tree, commits = _tree(root), _commits(root, [json.dumps([judges, window])])
    risk_paths, overlay = _risk(root)
    now = store.now()
    try:
        outcome = recordplan.plan(window, judges, branch.proposals, tree=tree, commits=commits,
                                  risk_paths=risk_paths, overlay=overlay, now=now)
    except ValueError as error:
        raise branchops.BranchError(2, f"{error}; nothing was written") from None
    if window["nonce"] != run.nonce:
        raise branchops.BranchError(2, "window.json: nonce: not this run's; nothing was written")
    run_name = store.run_file_name(now, run.nonce)
    refused = list(outcome.refused)
    with branchops.worktree(root, before) as wt:
        if _exists(wt, run_name):
            raise branchops.BranchError(1, f"{run_name}: exists; nothing was written")
        added = []
        for proposal in outcome.added:
            name = f"proposals/{proposal.meta['id']}.md"
            if _exists(wt, name):    # a file the read skipped: left as it is
                refused.append(f"{proposal.meta['id']}: exists with different content")
                continue
            _write(wt, name, store.render_proposal(proposal))
            added.append(proposal)
        for proposal in [*outcome.updated, *outcome.reopened]:
            _write(wt, f"proposals/{proposal.meta['id']}.md", store.render_proposal(proposal))
        inputs = [*window["texts"].values(), *window["questions"]]
        label_refusals, unsent = _groups(wt, window, outcome, inputs=inputs, tree=tree, commits=commits)
        summary = _summary(outcome, window, added, refused, label_refusals)
        run_data = {"version": store.VERSION, "nonce": run.nonce, "date": now, "ran_by": ran_by, "supersedes": [],
                    "covered": window["covered"], "previous": window["previous"], "counts": window["counts"],
                    "rates": window["rates"], "trends": window["trends"], **summary,
                    "failed_blocks": window["failed_blocks"], "changed_notes": window["changed_notes"],
                    "left_out": window["left_out"], "unsent": [*window["unsent"], *unsent]}
        try:                                  # D32: past 16 KB the covered entries go to part files
            run_text, part_texts = store.split_covered(run_data, window["covered"])
        except ValueError as error:
            raise branchops.BranchError(2, f"{error}; nothing was written") from None
        if len(run_text.encode("utf-8")) > store.MAX_BYTES:   # the reader skips it (K12); never commit one (C4)
            raise branchops.BranchError(2, f"{run_name}: the run file would be over 20 KB "
                                           f"({len(window['covered'])} covered changes); a field other than covered "
                                           "is too long; nothing was written")
        part_names = [store.part_file_name(run_name, n) for n in range(1, len(part_texts) + 1)]
        for name in part_names:
            if _exists(wt, name):
                raise branchops.BranchError(1, f"{name}: exists; nothing was written")
        _write(wt, run_name, run_text)
        for name, text in zip(part_names, part_texts):
            _write(wt, name, text)
        branchops.out(wt, "add", "-A")
        branchops.regenerate_index(root, wt)
        branchops.commit_checked(wt, f"record {run_name}", tracker=tracker)
    say(*_report(summary, refused, label_refusals, notes), *(f"skipped {p}" for p in branch.problems))
    branchops.push(root, before=before, report=say)
    runfolders.finish(run)
    return 0


# ---- list --------------------------------------------------------------------------------------------------------

def cmd_list(root: Path, state: str | None) -> int:
    """Read-only (D15, K12): one line per proposal with its id, state, kind, counts and target, never a body; every
    problem and every rewritten history to stderr. A newer format is reported (every write stops on it, AC28) and
    the rest is still listed."""
    ref = branchops.ref(root, branchops.REF)
    if ref is None:
        raise branchops.BranchError(2, "there is no local proposals branch; run fetch first")
    if not branchops.has_marker(root, ref):
        raise branchops.no_marker("the local branch")
    tracker = branchops.tracker(root)
    branch = store.read_branch(root, ref, tracker)
    for pid, proposal in sorted(branch.proposals.items()):
        m = proposal.meta
        if state is None or m["state"] == state:
            print(f"{pid} {m['state']} {m['kind']} items={len(m['items'])} changes={len(m['changes'])} {m['target']}")
    for problem in branch.problems:
        say(store.newer_notice(problem) or problem, err=True)
    for problem in store.history_rewrites(root, ref, tracker):
        say(problem, err=True)
    return 0


# ---- decide ------------------------------------------------------------------------------------------------------

def proposal_id(value: str) -> str:
    """An argparse type: a proposal id, checked before the command finds the checkout or reads anything."""
    if not store.ID.fullmatch(value):
        raise argparse.ArgumentTypeError("not a proposal id (8 digits, a dash, 6 lowercase hex digits)")
    return value


def _reason(root: Path, path: str) -> str:
    """A person's reason from a file (A19, P3-A1, P3-A6): UTF-8, CRLF and lone CR as LF, cut at REASON_LIMIT, and
    refused if it holds a secret-shaped token (K18; the token is never printed)."""
    try:
        raw = Path(path).read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise branchops.BranchError(2, f"the reason file can't be read as UTF-8 text ({type(error).__name__})") from None
    text = raw.replace("\r\n", "\n").replace("\r", "\n")[:store.REASON_LIMIT]
    if not text.strip():
        raise branchops.BranchError(2, "the reason is blank: every move but accepted needs a reason (A18); "
                                       "nothing was written")
    if not store.clean(text, store.REASON_LIMIT):
        raise branchops.BranchError(2, "the reason holds a control character other than newline and tab")
    if checks.secret_tokens(text, _tree(root), _commits(root, [text])):
        raise branchops.BranchError(2, "the reason holds a secret-shaped token (K18); nothing was written")
    return text


def _local_branch(root: Path) -> tuple[str, store.Branch]:
    """The local branch's tip and its read, after the marker and newer-format checks every writer makes (AC28)."""
    tip = branchops.ref(root, branchops.REF)
    if tip is None:
        raise branchops.BranchError(2, "there is no local proposals branch; run fetch first")
    if not branchops.has_marker(root, tip):
        raise branchops.no_marker("the local branch")
    branch = store.read_branch(root, tip, branchops.tracker(root))
    if branch.newer:
        raise branchops.BranchError(2, "\n".join([*filter(None, map(store.newer_notice, branch.problems)),
                                                  "nothing was written"]))
    return tip, branch


def cmd_decide(root: Path, pid: str, to: str, reason_file: str | None) -> int:
    """A18, K13, D18: a person's move of one proposal, with a reason from a file (every state but `accepted`)."""
    if to != "accepted" and reason_file is None:
        raise branchops.BranchError(2, f"a move to {to} needs --reason-file <path>: its reason stays in history")
    tip, branch = _local_branch(root)
    found = branch.proposals.get(pid)
    if found is None:
        raise branchops.BranchError(2, f"no proposal {pid} on the local branch")
    start = found.meta["state"]
    if not store.allowed_person_move(start, to):
        raise branchops.BranchError(2, f"{pid}: a move from {start} to {to} is not one a person can make")
    text = _reason(root, reason_file) if reason_file is not None and to != "accepted" else None
    meta = {**found.meta, "state": to,
            "history": [*found.meta["history"], {"date": store.now(), "from": start, "to": to, "by": "person",
                                                 "reason": text, "items_at": len(found.meta["items"])}]}
    branchops.commit_proposals(root, [store.Proposal(meta, found.body)], f"decide {pid} {to}", before=tip)
    say(f"{pid} {start} -> {to}")
    branchops.push(root, before=None, report=say)
    if to == "accepted":
        say(f"issue draft: {pid} {meta['kind']} {meta['target']} items={len(meta['items'])} "
            f"changes={len(meta['changes'])} branch path {branchops.BRANCH}:proposals/{pid}.md")
    return 0


# ---- resolve -----------------------------------------------------------------------------------------------------

RESOLVE_USAGE = "resolve takes (<id> --take local|origin)+, one pair per conflicting proposal"


class _Choices(argparse.Action):
    """`(<id> --take local|origin)+`, paired in order, into {id: side}; each id checked against `store.ID` before the
    command finds the checkout or reads anything. A bad shape exits 2 and never echoes the argument."""

    def __call__(self, parser, namespace, values, option_string=None) -> None:
        if not values or len(values) % 3:
            parser.error(RESOLVE_USAGE)
        choices: dict[str, str] = {}
        for pid, flag, side in zip(values[0::3], values[1::3], values[2::3]):
            if flag != "--take" or side not in branchops.SIDES:
                parser.error(RESOLVE_USAGE)
            if not store.ID.fullmatch(pid):
                parser.error("not a proposal id (8 digits, a dash, 6 lowercase hex digits)")
            if pid in choices:
                parser.error(f"proposal {pid} is named twice")
            choices[pid] = side
        setattr(namespace, self.dest, choices)


def cmd_resolve(root: Path, choices: dict[str, str]) -> int:
    """D9, D24, A26: complete the merge a proposal conflict stopped, with the chosen side of each conflicting
    proposal and the other side's moves kept in `history` as `superseded`; commit it with `commit_checked` (which
    reads only what differs from both parents, P3-A6) and push it. Every conflicting proposal needs a choice."""
    if not changes.has_origin(root):
        raise branchops.BranchError(2, "there is no origin, so no conflict to resolve")
    say(f"target {branchops.push_target(root)}")
    branchops.remove_leftover_worktrees(root)
    tip, _branch = _local_branch(root)
    branchops.fetch_ref(root)
    if not branchops.has_marker(root, branchops.ORIGIN_REF):
        raise branchops.no_marker("origin's branch")
    with branchops.worktree(root, tip) as wt:
        messages = branchops.merge_with_choices(root, wt, choices)
        branchops.commit_checked(wt, f"resolve {' '.join(choices)}", tracker=branchops.tracker(root))
    say(*messages)
    branchops.push(root, before=None, report=say)
    return 0


# ---- file --------------------------------------------------------------------------------------------------------

FILING_TRACKERS = ("github", "gitlab", "jira", "linear")   # the trackers `references/issues.md` files to


def _filing(root: Path, pid: str) -> tuple[str, str, store.Proposal]:
    """K6, K7, P3-A2: (the tracker, the local tip, the proposal) when `pid` may be filed: a tracker that takes issues
    and `tracker_comments` true in the main checkout's config, an `accepted` proposal with no `issue` yet."""
    config = gather.read_config(root)
    tracker = config.get("issue_tracker")
    if tracker not in FILING_TRACKERS:
        raise branchops.BranchError(2, "issue_tracker in .claude/resistance-engine.json is unset, none or a tracker "
                                       "that takes no filed issue; nothing is filed")
    if config.get("tracker_comments") is not True:
        raise branchops.BranchError(2, "tracker_comments is not true in .claude/resistance-engine.json; "
                                       "nothing is filed")
    tip, branch = _local_branch(root)
    found = branch.proposals.get(pid)
    if found is None:
        raise branchops.BranchError(2, f"no proposal {pid} on the local branch")
    if found.meta["issue"] is not None:
        raise branchops.BranchError(2, f"{pid} is already filed as issue {found.meta['issue']}")
    if found.meta["state"] != "accepted":
        raise branchops.BranchError(2, f"{pid} is {found.meta['state']}; only an accepted proposal is filed")
    return tracker, tip, found


def issue_title(meta: dict) -> str:
    return f"retro proposal {meta['id']}: {meta['kind']} for {meta['target']}"


def issue_body(meta: dict) -> str:
    """The allowlist (K6): the id, kind, target, counts and the proposal file's branch path; never a body or a name."""
    return "".join(f"{line}\n" for line in (
        f"id: {meta['id']}", f"kind: {meta['kind']}", f"target: {meta['target']}", f"items: {len(meta['items'])}",
        f"changes: {len(meta['changes'])}", f"proposal: {branchops.BRANCH}:proposals/{meta['id']}.md"))


def cmd_file(root: Path, pid: str, draft: str | None, issue: str | None) -> int:
    """K6, K7, A19, P3-A2: `--draft <out>` writes the issue's title and body (the allowlist) for the person to file
    with `references/issues.md`; `--issue <id>` records the id the tracker printed, once, and pushes. Neither runs a
    tracker command."""
    tracker, tip, found = _filing(root, pid)
    if draft is not None:
        for path in (Path(draft), Path(draft + ".title")):
            if path.is_symlink():
                raise branchops.BranchError(2, "the draft path is a symlink; nothing was written")
        try:
            Path(draft).write_text(issue_body(found.meta), encoding="utf-8")
            Path(draft + ".title").write_text(issue_title(found.meta) + "\n", encoding="utf-8")
        except OSError as error:
            raise branchops.BranchError(2, f"the draft can't be written ({type(error).__name__})") from None
        say(f"title: {issue_title(found.meta)}", f"body: {draft}")
        return 0
    if not re.fullmatch(store.ISSUE[tracker], issue or ""):
        raise branchops.BranchError(2, f"not an issue id for {tracker}: it must match the pattern "
                                       f"^{store.ISSUE[tracker]}$ (hosts.md); nothing was written")
    branchops.commit_proposals(root, [store.Proposal({**found.meta, "issue": issue}, found.body)],
                               f"file {pid} {issue}", before=tip)
    say(f"{pid} filed as {issue}")
    branchops.push(root, before=None, report=say)
    return 0


# ---- sync --------------------------------------------------------------------------------------------------------

def cmd_sync(root: Path, listing: bool, closed: list[str]) -> int:
    """A18, P3-A3: `--list` prints `<proposal id> <issue id>` per accepted proposal with an issue; `--closed` archives
    the named ones (all checked first) in one commit with reason `issue closed`, then pushes."""
    if branchops.tracker(root) in (None, "none"):
        raise branchops.BranchError(2, "no tracker: archive with decide <id> archived")
    tip, branch = _local_branch(root)
    filed = {pid: found for pid, found in sorted(branch.proposals.items())
             if found.meta["state"] == "accepted" and found.meta["issue"] is not None}
    if listing:
        for pid, found in filed.items():   # bare lines, so the person can feed each pair to issues.md
            print(f"{pid} {found.meta['issue']}")
        return 0
    bad = [pid for pid in closed if pid not in filed]
    if bad:
        raise branchops.BranchError(2, "\n".join(f"{pid} is not an accepted proposal with a filed issue; "
                                                 "nothing was archived" for pid in bad))
    moved = []
    for pid in dict.fromkeys(closed):
        meta = filed[pid].meta
        moved.append(store.Proposal(
            {**meta, "state": "archived",
             "history": [*meta["history"], {"date": store.now(), "from": "accepted", "to": "archived",
                                            "by": "person", "reason": "issue closed",
                                            "items_at": len(meta["items"])}]}, filed[pid].body))
    branchops.commit_proposals(root, moved, f"sync {' '.join(p.meta['id'] for p in moved)} archived", before=tip)
    say(*(f"{p.meta['id']} accepted -> archived" for p in moved))
    branchops.push(root, before=None, report=say)
    return 0


# ---- drop-run ----------------------------------------------------------------------------------------------------

def run_file_arg(value: str) -> str:
    """An argparse type: a run file name, checked before the command finds the checkout or runs any git command
    (P3-A7). A bad name exits 2 and is never echoed."""
    if not store.RUN_FILE.fullmatch(value):
        raise argparse.ArgumentTypeError(
            "drop-run takes a run file name runs/<YYYYMMDDTHHMMSSZ>-<6 hex>-retro-of-retros.md")
    return value


def cmd_drop_run(root: Path, run_file: str) -> int:
    """D30, AC59: a person's way out of a stop: remove a run file origin lacks from the local branch. Never pushes
    and never granted to the routine (D18)."""
    say(*branchops.drop_run(root, run_file))
    return 0


def parser_for() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="proposals.py", description="The proposals branch's one writer (#132).")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("fetch", help="create, recognise and merge the proposals branch")
    record = sub.add_parser("record", help="write the run's outcome as one commit and push it",
                            usage="proposals.py record (--run NONCE | --check)")
    run_or_check = record.add_mutually_exclusive_group(required=True)
    run_or_check.add_argument("--run", metavar="NONCE", help="the run's nonce (16 lowercase hex digits)")
    run_or_check.add_argument("--check", action="store_true",
                              help="only check that the sandbox lets record write (D34, AC64); reads no run")
    sub.add_parser("push", help="check the target and push the proposals branch, retrying once")
    listing = sub.add_parser("list", help="print each proposal's id, state, kind, counts and target")
    listing.add_argument("--state", choices=store.STATES, help="only proposals in this state")
    decide = sub.add_parser("decide", help="move a proposal: accepted, rejected, deferred or archived")
    decide.add_argument("id", type=proposal_id, help="the proposal's id")
    decide.add_argument("state", choices=store.STATES, help="the state to move it to")
    decide.add_argument("--reason-file", metavar="PATH", help="a file holding the reason (every move but accepted)")
    resolve = sub.add_parser("resolve", help="complete a merge a proposal conflict stopped, keeping both moves",
                             usage="proposals.py resolve (<id> --take local|origin)+")
    resolve.add_argument("choices", nargs=argparse.REMAINDER, action=_Choices,
                         metavar="<id> --take local|origin", help="one pair per conflicting proposal")
    file = sub.add_parser("file", help="draft an accepted proposal's issue, or record the id the tracker printed",
                          usage="proposals.py file <id> (--draft <out> | --issue <issue id>)")
    file.add_argument("id", type=proposal_id, help="the proposal's id")
    which = file.add_mutually_exclusive_group(required=True)
    which.add_argument("--draft", metavar="OUT", help="write the issue body to OUT and its title to OUT.title")
    which.add_argument("--issue", metavar="ID", help="record the new issue's id (the tracker's own pattern)")
    sync = sub.add_parser("sync", help="archive accepted proposals whose filed issue is closed",
                          usage="proposals.py sync (--list | --closed <proposal id>...)")
    mode = sync.add_mutually_exclusive_group(required=True)
    mode.add_argument("--list", action="store_true", help="print each accepted proposal's id and issue id")
    mode.add_argument("--closed", nargs="+", type=proposal_id, metavar="ID", help="proposal ids whose issue is closed")
    drop = sub.add_parser("drop-run", help="remove a run file origin lacks from the local branch (D30's way out)")
    drop.add_argument("run_file", type=run_file_arg, metavar="RUN_FILE", help="runs/<name>.md, as the stop named it")
    return parser


def main(argv: list[str] | None = None) -> int:
    branchops.no_hooks_env()            # D35, AC63: before any git, so every child git inherits it
    args = parser_for().parse_args(argv)
    unsafe = unsafe_tools(Path.cwd())   # AC65: before any other git, for every command
    if unsafe:
        say(f"D35: {unsafe[0]}, which the sandbox can write; this unsandboxed script would run or read it, so "
            "nothing was run or written", *unsafe[1:],
            "the way out: move it outside the working tree and the temporary directory (for a global git config, "
            "set GIT_CONFIG_GLOBAL to a file elsewhere), or start the session with a Python and git from outside "
            "the repository", err=True)
        return 1
    root = gather.checkout_root(Path.cwd())
    if root is None:
        say("not inside a git checkout", err=True)
        return 2
    try:
        if writes(args) and sandbox_refused(root):     # AC62, AC64: before any other step
            return 1
        if args.command == "fetch":
            return cmd_fetch(root)
        if args.command == "record":
            return cmd_record_check(root) if args.check else cmd_record(root, args.run)
        if args.command == "push":
            return cmd_push(root)
        if args.command == "list":
            return cmd_list(root, args.state)
        if args.command == "decide":
            return cmd_decide(root, args.id, args.state, args.reason_file)
        if args.command == "resolve":
            return cmd_resolve(root, args.choices)
        if args.command == "file":
            return cmd_file(root, args.id, args.draft, args.issue)
        if args.command == "sync":
            return cmd_sync(root, args.list, args.closed or [])
        if args.command == "drop-run":
            return cmd_drop_run(root, args.run_file)
    except branchops.BranchError as error:
        say(*error.message.splitlines(), err=True)
        return error.code
    except runfolders.RunError as error:
        say(str(error), err=True)
        return 2
    return 2


if __name__ == "__main__":
    sys.exit(main())
