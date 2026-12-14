#!/usr/bin/env python3
"""The proposals branch's file formats and field patterns (#132 A8, K12, D27, D28; trust rules of section 3).

The branch `retrospective-proposals` holds `proposals/<id>.md`, `runs/<time>-<hash>-retro-of-retros.md`,
`groups/<group id>/...` folders, a generated `INDEX.md` and a `.retrospective-proposals` marker. Every file
carries its fields as one JSON object between `---` lines (JSON is valid YAML front matter) and then a Markdown
body, so no YAML parser is needed.

Anyone with push access can write the branch (D15), so every field is checked against its pattern on every read,
and a bad file is skipped and reported, never trusted. A problem string names the file and the field, never the
field's value. A file of a newer `version` stops every write (a problem starting `NEWER_VERSION`).

This module only reads, parses and renders. It writes nothing and runs git only to read a ref.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "running-retrospectives" / "scripts"))
import changes  # noqa: E402  (FULL and PAIR, the 40- or 64-hex change ids)

VERSION = 1
BRANCH = "retrospective-proposals"
MARKER = ".retrospective-proposals"
NEWER_VERSION = "newer format"        # prefix of every problem that must stop writes
MAX_BYTES = 20_000
STATES = ("proposed", "deferred", "rejected", "accepted", "archived")   # INDEX.md order (P2-A8)
KINDS = ("lens-gap", "missed", "friction", "rule", "decision-record", "skill-feedback")
ID = re.compile(r"[0-9]{8}-[0-9a-f]{6}")
TARGET = re.compile(r"[A-Za-z0-9._/-]{1,200}")       # plus: no leading "/", no ".." segment (target_ok)
OWNER = re.compile(r"[A-Za-z0-9._-]{1,40}")
GROUP = re.compile(r"g-[0-9a-f]{8}")
TEXT_ID = re.compile(r"[0-9a-f]{12}:n?[0-9]+")
TEXT_FILE = re.compile(r"[0-9a-f]{12}-n?[0-9]+")
ITEM = re.compile(r"[\w.#/-]{1,80}")                 # summary.py's ITEM, without "--"
DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")
RUN_FILE = re.compile(r"runs/[0-9]{8}T[0-9]{6}Z-[0-9a-f]{6}-retro-of-retros\.md")
NONCE = re.compile(r"[0-9a-f]{16}")                 # D29: 16 lowercase hex digits, as runfolders.NONCE
LINK = ID                                           # a link names another proposal by its id
LABEL = re.compile(r"[a-z]+-[0-9]+")                 # a skill-feedback label (P2-A7)
WORD = re.compile(r"[a-z0-9_-]{1,40}")
ISSUE = {"github": r"[0-9]+", "gitlab": r"[0-9]+", "jira": r"[A-Z][A-Z0-9]+-[0-9]+",
         "linear": r"[A-Z][A-Z0-9]*-[0-9]+", "beads": r"[a-z][a-z0-9]*-[a-z0-9]+(\.[0-9]+)*"}   # hosts.md's table
# an `issue` is null, or fully matches ISSUE[issue_tracker] from .claude/resistance-engine.json (parse_proposal takes
# the tracker as an argument; with none set, any non-null issue is a problem)
LABEL_MAX = 80
RULE_KEYS = ("rule", "scope", "verified_by", "provenance")
FEEDBACK_KEYS = ("lens", "kind", "counts", "labels")
PROPOSAL_FIELDS = ("version", "id", "state", "kind", "target", "items", "changes", "texts", "owner", "issue", "high",
                   "links", "rule", "feedback", "history")
TEXT_LIMIT = 1000
LISTED = ("added", "updated", "reopened", "held_back")   # run-file keys whose ids the body lists
RAN_BY = ("schedule", "person")       # a run file's `ran_by`, copied by record from run.json (D30, P2-A16)
COUNT_NAMES = ("items", "changes", "texts", "groups")   # K2: the only names a skill-feedback count has (P2-A18)
SUPERSEDES_MAX = 500
# The moves a person may make with `decide` (spec section 1, A18, D18): from proposed or deferred to accepted,
# rejected or deferred; from any state to archived. `rejected`, `accepted` and `archived` go nowhere else.
PERSON_MOVES = frozenset({("proposed", "accepted"), ("proposed", "rejected"), ("proposed", "deferred"),
                          ("deferred", "accepted"), ("deferred", "rejected"), ("deferred", "deferred")}
                         | {(state, "archived") for state in STATES})


@dataclass
class Proposal:
    meta: dict
    body: str


@dataclass
class Group:
    id: str
    label: str
    texts: set[str]
    unjudged: bool


@dataclass
class Branch:
    proposals: dict[str, Proposal] = field(default_factory=dict)
    runs: dict[str, dict] = field(default_factory=dict)
    groups: dict[str, Group] = field(default_factory=dict)
    problems: list[str] = field(default_factory=list)
    newer: bool = False
    marker: bool = False
    ok: bool = True


def allowed_person_move(start: str, to: str) -> bool:
    return (start, to) in PERSON_MOVES


def now() -> str:
    """RETRO_NOW (set by the tests) or the UTC clock, as ISO 8601 with a trailing Z (P2-A12)."""
    value = os.environ.get("RETRO_NOW")
    if value is None:
        return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if not DATE.fullmatch(value):
        raise ValueError("RETRO_NOW is not an ISO 8601 UTC time")
    return value


def safe(name: str) -> str:
    """A file name fit to print: control characters and overlong names are cut."""
    return "".join(c if c.isprintable() else "?" for c in name[:200])


def clean(value: object, limit: int = TEXT_LIMIT) -> bool:
    """A string of at most `limit` characters with no control character but newline and tab."""
    return (isinstance(value, str) and len(value) <= limit
            and all(c in "\n\t" or (c.isprintable() and c != "\x7f") for c in value))


def whole(value: object) -> bool:
    return type(value) is int and value >= 0


def _list_of(value: object, pattern: re.Pattern[str], limit: int = 500) -> bool:
    return (isinstance(value, list) and len(value) <= limit
            and all(isinstance(v, str) and pattern.fullmatch(v) for v in value))


def target_ok(value: object) -> bool:
    """A repository-relative path: its pattern, no leading "/", no ".." segment."""
    return (isinstance(value, str) and TARGET.fullmatch(value) is not None and not value.startswith("/")
            and ".." not in value.split("/"))


def change_ok(value: object) -> bool:
    return isinstance(value, str) and (changes.FULL.fullmatch(value) is not None
                                       or changes.PAIR.fullmatch(value) is not None)


def _front(name: str, data: bytes) -> tuple[dict | None, str, str | None]:
    """Split a file into (front matter object, body, problem), checking size, shape and version."""
    where = safe(name)
    if len(data) > MAX_BYTES:
        return None, "", f"{where}: over 20 KB"
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return None, "", f"{where}: not UTF-8"
    head, sep, body = text[4:].partition("\n---\n") if text.startswith("---\n") else ("", "", "")
    try:
        obj = json.loads(head) if sep else None
    except ValueError:
        obj = None
    if not isinstance(obj, dict):
        return None, "", f"{where}: malformed front matter"
    version = obj.get("version")
    if type(version) is not int or version < 1:
        return None, "", f"{where}: version is malformed"
    if version > VERSION:
        return None, "", f"{NEWER_VERSION}: {where} is written by a newer version"
    return obj, body, None


def _front_text(obj: dict) -> str:
    return "---\n" + json.dumps(obj, indent=1) + "\n---\n"


HISTORY_KEYS = frozenset({"date", "from", "to", "by", "reason", "items_at"})
REASON_LIMIT = 2000   # plan 3's decide cuts a person's reason here (P3-A1)


def _bad_history(entry: object) -> bool:
    return not (isinstance(entry, dict) and set(entry) - {"superseded"} == HISTORY_KEYS
                and entry.get("superseded", True) is True
                and isinstance(entry.get("date"), str) and DATE.fullmatch(entry["date"])
                and (entry.get("from") is None or entry.get("from") in STATES) and entry.get("to") in STATES
                and isinstance(entry.get("by"), str) and OWNER.fullmatch(entry["by"])
                and (entry.get("reason") is None or clean(entry["reason"], REASON_LIMIT))
                and whole(entry.get("items_at")))


def _bad_rule(value: object) -> bool:
    return value is not None and not (isinstance(value, dict) and set(value) == set(RULE_KEYS)
                                      and all(clean(v) for v in value.values()))


def _bad_feedback(value: object) -> bool:
    if value is None:
        return False
    if not (isinstance(value, dict) and set(value) == set(FEEDBACK_KEYS)):
        return True
    counts = value["counts"]
    return not (isinstance(value["lens"], str) and WORD.fullmatch(value["lens"])
                and isinstance(value["kind"], str) and WORD.fullmatch(value["kind"])
                and isinstance(counts, dict) and all(k in COUNT_NAMES and whole(v) for k, v in counts.items())
                and _list_of(value["labels"], LABEL))


def parse_proposal(name: str, data: bytes, tracker: str | None = None) -> tuple[Proposal | None, str | None]:
    """A proposal file, or (None, problem). Checks size, front matter, version, then every field's pattern."""
    obj, body, problem = _front(name, data)
    if problem:
        return None, problem
    where = safe(name)
    pid = obj.get("id")
    issue = obj.get("issue")
    tracker_pattern = ISSUE.get(tracker or "")
    checks = (
        ("id", isinstance(pid, str) and ID.fullmatch(pid) is not None),
        ("state", obj.get("state") in STATES),
        ("kind", obj.get("kind") in KINDS),
        ("target", target_ok(obj.get("target"))),
        ("items", isinstance(obj.get("items"), list) and len(obj["items"]) <= 500     # an item-less change is its
         and all(isinstance(i, str) and ((ITEM.fullmatch(i) and "--" not in i) or change_ok(i))  # own item (K10)
                 for i in obj["items"])),
        ("changes", isinstance(obj.get("changes"), list) and all(change_ok(c) for c in obj["changes"])),
        ("texts", _list_of(obj.get("texts"), TEXT_ID)),
        ("owner", isinstance(obj.get("owner"), str) and OWNER.fullmatch(obj["owner"]) is not None),
        ("issue", issue is None or (tracker_pattern is not None and isinstance(issue, str)
                                    and re.fullmatch(tracker_pattern, issue) is not None)),
        ("high", isinstance(obj.get("high"), bool)),
        ("links", _list_of(obj.get("links"), LINK)),
        ("rule", not _bad_rule(obj.get("rule"))),
        ("feedback", not _bad_feedback(obj.get("feedback"))),
        ("history", isinstance(obj.get("history"), list) and not any(_bad_history(h) for h in obj["history"])),
    )
    missing = [f for f in PROPOSAL_FIELDS if f not in obj]
    if missing:
        return None, f"{where}: field {missing[0]} is missing"
    for field_name, good in checks:
        if not good:
            return None, f"{where}: field {field_name} is malformed"
    if name != f"proposals/{pid}.md":
        return None, f"{where}: file name does not match id"
    return Proposal(obj, body), None


def render_proposal(p: Proposal) -> bytes:
    return (_front_text(p.meta) + p.body).encode("utf-8")


def proposal_id(date: str, kind: str, target: str, body: str) -> str:
    """The UTC date and six hex digits of a hash of the content (P2-A3)."""
    digest = hashlib.sha256("\0".join((kind, target, body)).encode("utf-8")).hexdigest()
    return f"{date[:10].replace('-', '')}-{digest[:6]}"


def ran_by(run: dict) -> str:
    """Who ran it; a run file with no `ran_by` reads as a schedule run (A28)."""
    return run.get("ran_by", "schedule")


def supersedes(run: dict) -> list[dict]:
    return run.get("supersedes", [])


def _bad_supersedes(name: str, obj: dict) -> bool:
    """D30: entries `{run, changes}` naming a run file and changes of this file's own `covered`; only a person's run."""
    if "supersedes" not in obj:
        return False
    value = obj["supersedes"]
    own = {c["change"] for c in obj["covered"]}
    return not (isinstance(value, list) and len(value) <= SUPERSEDES_MAX
                and (not value or ran_by(obj) == "person")
                and all(isinstance(e, dict) and set(e) == {"run", "changes"}
                        and isinstance(e["run"], str) and RUN_FILE.fullmatch(e["run"]) and e["run"] != name
                        and isinstance(e["changes"], list) and e["changes"]
                        and all(change_ok(c) and c in own for c in e["changes"]) for e in value))


def _bad_run(name: str, obj: dict) -> str | None:
    if not (isinstance(obj.get("nonce"), str) and NONCE.fullmatch(obj["nonce"])):
        return "nonce"
    if not (isinstance(obj.get("date"), str) and DATE.fullmatch(obj["date"])):
        return "date"
    covered = obj.get("covered")
    if not (isinstance(covered, list) and all(
            isinstance(c, dict) and change_ok(c.get("change")) and isinstance(c.get("target"), str)
            and changes.FULL.fullmatch(c["target"]) and isinstance(c.get("blob"), str)
            and changes.FULL.fullmatch(c["blob"]) for c in covered)):
        return "covered"
    if obj.get("ran_by", "schedule") not in RAN_BY:
        return "ran_by"
    if _bad_supersedes(name, obj):
        return "supersedes"
    return None


def check_supersedes(runs: dict[str, dict]) -> tuple[dict[str, dict], list[str]]:
    """Cross-file D30 check: each entry names a run file that is here, is a schedule run and covers the change.
    A run file breaking it is dropped (and covers nothing); the problem never names a value."""
    kept, problems = {}, []
    for name, obj in runs.items():
        for entry in supersedes(obj):
            target = runs.get(entry["run"])
            if target is None or ran_by(target) != "schedule" or not {e["change"] for e in target["covered"]} >= set(
                    entry["changes"]):
                problems.append(f"{safe(name)}: field supersedes names a run file that is missing, not a schedule "
                                "run, or doesn't cover the change")
                break
        else:
            kept[name] = obj
    return kept, problems


def effective_covered(runs: dict[str, dict]) -> dict[str, list[dict]]:
    """Each run's covered entries, minus the (run, change) pairs any run's supersedes takes from it."""
    taken = {(e["run"], c) for obj in runs.values() for e in supersedes(obj) for c in e["changes"]}
    return {name: [c for c in obj["covered"] if (name, c["change"]) not in taken] for name, obj in runs.items()}


def parse_run(name: str, data: bytes) -> tuple[dict | None, str | None]:
    """A run file, or (None, problem). The name is checked against the pattern only, never against `date` or the
    nonce's hash."""
    if not RUN_FILE.fullmatch(name):
        return None, f"{safe(name)}: file name is not a run file name"
    obj, _body, problem = _front(name, data)
    if problem:
        return None, problem
    bad = _bad_run(name, obj)
    if bad:
        return None, f"{safe(name)}: field {bad} is malformed"
    return obj, None


def render_run(data: dict) -> str:
    """Front matter, then a body of ids and counts only."""
    lines = [f"# Run {data['date']}", "", f"- covered: {len(data['covered'])}"]
    for key, value in data.items():
        if key != "covered" and isinstance(value, list):
            ids = [v for v in value if isinstance(v, str) and ID.fullmatch(v)] if key in LISTED else []
            lines.append(f"- {key}: {len(value)}" + (f" ({', '.join(ids)})" if ids else ""))
    return _front_text(data) + "\n".join(lines) + "\n"


def run_file_name(date: str, nonce: str) -> str:
    """runs/<YYYYMMDDTHHMMSSZ>-<sha256(nonce)[:6]>-retro-of-retros.md"""
    stamp = re.sub(r"[-:]", "", date)
    return f"runs/{stamp}-{hashlib.sha256(nonce.encode('utf-8')).hexdigest()[:6]}-retro-of-retros.md"


def text_file(tid: str) -> str:
    if not TEXT_ID.fullmatch(tid):
        raise ValueError("not a text id")
    return tid.replace(":", "-", 1)


def text_id(name: str) -> str | None:
    if not TEXT_FILE.fullmatch(name):
        return None
    return name[:12] + ":" + name[13:]


def group_id(text_ids: list[str]) -> str:
    """"g-" plus the first 8 hex of the sha256 of the lowest text id in byte order (D27)."""
    return "g-" + hashlib.sha256(min(text_ids, key=lambda t: t.encode("utf-8")).encode("utf-8")).hexdigest()[:8]


def label_ok(label: str) -> bool:
    return 1 <= len(label) <= LABEL_MAX and all(c.isprintable() and c != "\x7f" for c in label)


def parse_groups(files: dict[str, str]) -> tuple[dict[str, Group], list[str]]:
    """The groups in {path: text} for `groups/<id>/<file>` paths. A bad folder (id, label or file name) is skipped
    and reported. A text id in two groups belongs to the lower group id (D27)."""
    folders: dict[str, dict[str, str]] = {}
    problems: list[str] = []
    for path, text in files.items():
        parts = path.split("/")
        if len(parts) != 3 or parts[0] != "groups":
            problems.append(f"{safe(path)}: not a group file")
            continue
        folders.setdefault(parts[1], {})[parts[2]] = text
    groups: dict[str, Group] = {}
    for gid in sorted(folders):
        entries = folders[gid]
        label = entries.get("label", "").removesuffix("\n")
        bad = next((n for n in entries if n not in ("label", "unjudged") and text_id(n) is None), None)
        if not GROUP.fullmatch(gid):
            problems.append(f"groups/{safe(gid)}: group id is malformed")
        elif "label" not in entries or not label_ok(label):
            problems.append(f"groups/{gid}: label is missing or malformed")
        elif bad is not None:
            problems.append(f"groups/{gid}: file name is malformed")
        else:
            texts = {text_id(n) for n in entries if text_id(n)}
            groups[gid] = Group(gid, label, texts, "unjudged" in entries)
    taken: set[str] = set()
    for gid in sorted(groups):
        groups[gid].texts -= taken
        taken |= groups[gid].texts
    return groups, problems


def render_index(proposals: list[Proposal]) -> str:
    lines = ["# Proposals", ""]
    for state in STATES:
        rows = sorted((p for p in proposals if p.meta["state"] == state), key=lambda p: p.meta["id"])
        if not rows:
            continue
        lines += [f"## {state}", ""]
        lines += [f"- `{p.meta['id']}` {p.meta['kind']} `{p.meta['target']}` items={len(p.meta['items'])} "
                  f"changes={len(p.meta['changes'])}" for p in rows]
        lines.append("")
    return "\n".join(lines)


def _git_bytes(root: Path, *args: str) -> bytes | None:
    try:
        result = subprocess.run(["git", "-C", str(root), *args], capture_output=True)
    except OSError:
        return None
    return result.stdout if result.returncode == 0 else None


def _folder(name: str) -> str:
    """The group folder a `groups/...` path belongs to; a path of any other depth is its own key (parse_groups
    reports it)."""
    parts = name.split("/")
    return parts[1] if len(parts) >= 3 else name


def read_branch(root: Path, ref: str, tracker: str | None = None) -> Branch:
    """Everything on `ref`: proposals, runs, groups and the problems found. Reads the tree with `git ls-tree -r -z`
    and each blob with `git cat-file blob`; skips symlinks and anything outside the branch's layout."""
    branch = Branch()
    listing = _git_bytes(root, "ls-tree", "-r", "-l", "-z", ref)
    if listing is None:
        branch.ok = False
        branch.problems.append(f"{safe(ref)}: cannot be read")
        return branch
    group_files: dict[str, str] = {}
    bad_groups: set[str] = set()   # a group folder with a file that isn't UTF-8 is skipped whole
    for entry in listing.split(b"\0"):
        if not entry:
            continue
        meta_part, _, raw = entry.partition(b"\t")
        fields = meta_part.split()
        try:
            name = raw.decode("utf-8")
        except UnicodeDecodeError:
            branch.problems.append("a file name that is not UTF-8: skipped")
            continue
        if len(fields) != 4 or fields[1] != b"blob" or fields[0] not in (b"100644", b"100755"):
            branch.problems.append(f"{safe(name)}: not a regular file")
            continue
        if name == MARKER:
            branch.marker = True
            continue
        if name == "INDEX.md":
            continue
        top = name.split("/", 1)[0]
        if top not in ("proposals", "runs", "groups"):
            branch.problems.append(f"{safe(name)}: outside the branch's layout")
            continue
        if not fields[3].isdigit() or int(fields[3]) > MAX_BYTES:
            branch.problems.append(f"{safe(name)}: over 20 KB")
            continue
        data = _git_bytes(root, "cat-file", "blob", fields[2].decode("ascii"))
        if data is None:
            branch.problems.append(f"{safe(name)}: cannot be read")
        elif top == "groups":
            try:
                group_files[name] = data.decode("utf-8")
            except UnicodeDecodeError:
                bad_groups.add(_folder(name))
                branch.problems.append(f"{safe(name)}: not UTF-8")
        elif top == "proposals":
            parsed, problem = parse_proposal(name, data, tracker)
            if parsed:
                branch.proposals[parsed.meta["id"]] = parsed
            else:
                branch.problems.append(problem)
        else:
            parsed_run, problem = parse_run(name, data)
            if parsed_run:
                branch.runs[name] = parsed_run
            else:
                branch.problems.append(problem)
    group_files = {n: t for n, t in group_files.items() if _folder(n) not in bad_groups}
    branch.groups, group_problems = parse_groups(group_files)
    branch.problems += group_problems
    branch.runs, run_problems = check_supersedes(branch.runs)
    branch.problems += run_problems
    branch.newer = any(p.startswith(NEWER_VERSION) for p in branch.problems)
    return branch


PROPOSAL_PATH = re.compile(r"proposals/([0-9]{8}-[0-9a-f]{6})\.md")
_SHA = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?")


def newer_notice(problem: str) -> str | None:
    """The message for a `NEWER_VERSION` problem (every write stops on it), or None for any other problem."""
    if not problem.startswith(NEWER_VERSION + ": "):
        return None
    where = problem[len(NEWER_VERSION) + 2:].removesuffix(" is written by a newer version")
    return f"{where} has a newer format; upgrade the plugin before any write"


def _history_at(root: Path, commit: str, name: str, tracker: str | None) -> list[dict] | None:
    """`name`'s history at `commit`, or None when the file is absent or doesn't parse."""
    data = _git_bytes(root, "cat-file", "blob", f"{commit}:{name}")
    if data is None:
        return None
    parsed, _problem = parse_proposal(name, data, tracker)
    return parsed.meta["history"] if parsed else None


def _kept(history: list[dict]) -> list[dict]:
    return [entry for entry in history if entry.get("superseded") is not True]


def history_rewrites(root: Path, ref: str, tracker: str | None = None) -> list[str]:
    """A problem per (proposal, commit) on `ref` whose new `history` doesn't start with its parent's whole list
    (K12: history is only appended to). A merge commit is compared with each parent and is fine when, after
    removing `superseded: true` entries, its history starts with either parent's whole list. A file absent from
    every parent is new; a file that doesn't parse is reported by `read_branch`, not here."""
    listing = _git_bytes(root, "rev-list", "--parents", "--topo-order", ref)
    if listing is None:
        return []
    problems: list[str] = []
    for line in listing.decode("ascii", "replace").splitlines():
        shas = line.split()
        if not shas or any(_SHA.fullmatch(s) is None for s in shas):
            continue
        commit, parents = shas[0], shas[1:]
        paths: set[str] = set()
        for parent in parents:
            changed = _git_bytes(root, "diff-tree", "-r", "--name-only", "-z", "--no-commit-id", parent, commit,
                                 "--", "proposals/")
            if changed:
                paths |= {p for p in changed.decode("utf-8", "replace").split("\0") if PROPOSAL_PATH.fullmatch(p)}
        merge = len(parents) > 1
        for name in sorted(paths):
            new = _history_at(root, commit, name, tracker)
            if new is None:
                continue
            before = [h for h in (_history_at(root, p, name, tracker) for p in parents) if h is not None]
            if not before:
                continue
            candidate = _kept(new) if merge else new
            olds = [_kept(old) if merge else old for old in before]
            if not any(candidate[:len(old)] == old for old in olds):
                pid = PROPOSAL_PATH.fullmatch(name).group(1)
                problems.append(f"{pid}: history was rewritten, not appended to, in commit {commit[:12]}")
    return problems
