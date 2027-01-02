#!/usr/bin/env python3
"""Check from the pushed branch whether a phase session's gate has passed (#63 rule 7, K5, R1, R3-R6, R12, R14) and
whether the owner's yes to phase sessions stands (#206 rules 6, 10 and 13).

  phase-gate.py <spec|plan|execution|ship> --branch BRANCH --item ID --spec PATH --yes-from SESSION [--plan PATH]
  phase-gate.py yes --branch BRANCH --item ID --spec PATH --yes-from SESSION

Fetches origin/BRANCH (with a timeout) and reads the spec, the plan and both run logs at that ref with `git show`,
never the working tree, so a phase session's unpushed work doesn't count. Prints one line:

  PASS <phase> class=<class>     exit 0; the class is the higher of the plan's **Risk** line and the spec header's `Risk:`
  PASS yes                       exit 0
  FAIL <phase>: <reason>         exit 1

Every gate, and `yes` alone, needs the owner's recorded yes: the spec header has exactly one `**Phase sessions:**` line,
and the whole line is `accepted for <item> by the owner, YYYY-MM-DD, in session <SESSION>` (the item with or without
`#`). `yes` checks nothing else, so it also passes while an amendment waits for its sign-off. The script can't tell
where SESSION came from: the caller reads it from `get_session`, never from the spec or a message.

Exit 2 for bad arguments, before git runs: an argument starting with `-`, a branch, item or session with other
characters than [\\w./-] (item: [\\w.:-], session: [\\w-]), a path with `..`, or a path not directly in the specs
folder (--spec) or the plans folder (--plan). The folders are `specs_dir` and `plans_dir` in the working tree's
`.claude/resistance-engine.json`, else `docs/specs` and `docs/plans`: the orchestrator's checkout is the owner's, so a
branch can't widen its own check.

Every gate needs, besides its own marker, a run record for the item that counts the phase's review in `reviews`, with
a `ts` at or after the item's latest entry of that phase, and a run record, the same or a later one, that shows the
phase ended: at or after the latest commit that changed the header line holding the marker (spec and plan), or counting
`SURVIVABILITY` at or after its latest entry (ship, Medium and High). They can differ: a session that stopped for the
owner recorded the review then, and its last record counts only what followed (`review-log.py tally`). Spec: the
header names the item, `**Status:**` starts with the class's marker, and it has a `**Spec session:**` line. Plan: the
header names the spec and has the Alignment line, and every High register row cites a decision the owner made, in its
Class cell or a later one: `decided: D<n>` (a decision-log row whose **Decided by** is the owner), `accepted: AR<n>`
or `owner, YYYY-MM-DD` at a cell's start or after `decided:`, `accepted:` or `signed off:`. Execution: the latest
checkpoint is APPROVED, there are as many APPROVED checkpoints as groups, and the record carries `plan` and `tasks`
for this plan. Ship: the latest code review is APPROVED and, for
Medium and High, the latest survivability entry is PASS.
The plan, execution and ship gates also need the spec's status to start with its marker still, so an amendment waiting
for its sign-off holds them. A register row the gate can't read fails it. Malformed log lines are skipped. Standard
library only.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import signal
import subprocess
import sys
from datetime import datetime
from pathlib import Path

PHASES = ("spec", "plan", "execution", "ship")
YES = "yes"
YES_LINE = "**Phase sessions:**"
ANY_YES_LINE = re.compile(r"\W*phase sessions\W*:", re.I)
REVIEW_OF = {"spec": "INDEPENDENT_AUDIT", "plan": "PLAN_SELF_REVIEW", "execution": "CHECKPOINT_REVIEW",
             "ship": "CODE_REVIEW"}
CONFIG = Path(".claude") / "resistance-engine.json"
FOLDERS = {"spec": ("specs_dir", "docs/specs"), "plan": ("plans_dir", "docs/plans")}
REVIEW_LOG = ".review_log.jsonl"
RUN_LOG = ".run_records.jsonl"
MEDIUM_MARKER = "APPROVED - INDEPENDENT AUDIT"
HIGH_MARKER = "[SPEC-APPROVED]"
ALIGNMENT = "**Alignment:** [APPROVED - READY FOR EXECUTION]"
FETCH_TIMEOUT = 60.0  # seconds; PHASE_GATE_FETCH_TIMEOUT overrides it
GIT_TIMEOUT = 30.0

BRANCH = re.compile(r"[\w./-]+")
ITEM = re.compile(r"[\w.:-]+")
SESSION = re.compile(r"[\w-]+")
FOLDER = re.compile(r"[\w.-]+(?:/[\w.-]+)*")
FILE_NAME = re.compile(r"[\w.-]+\.md")
TASK = re.compile(r"^### Task (\d+)\b", re.M)
RANGE = re.compile(r"(\d+)\s*[–-]\s*(\d+)|(\d+)")
# A label counts only where a clause starts, so "to be decided:" and "not yet accepted:" cite nothing.
CLAUSE = r"(?:^|[|;,.:(\[—–])[\s*_`]*(?:mitigation )?"
CITED = re.compile(CLAUSE + r"(?:decided|accepted):[\s*_`]*((?:D|AR)\d+(?:,\s*(?:D|AR)\d+)*)", re.I)
OWNER_DECIDED = re.compile(r"owner\b|[^,|]*\(owner\)", re.I)  # `Owner, <date>` or the spec template's `Sam (owner), <date>`
# "asked the owner, <date>" records a question, not a decision: `owner, <date>` opens a cell or follows a label, and a
# named owner (`Sam (owner), <date>`) needs the label.
OWNER_DATE = re.compile(r"(?:(?:^|\|)[\s*_`]*owner|" + CLAUSE + r"(?:decided|accepted|signed off):[\s*_`]*"
                        r"(?:owner|[^,;:|]*\(owner\))),\s*\d{4}-\d{2}-\d{2}\b", re.I)


class BadArgument(Exception):
    pass


class GateFailed(Exception):
    pass


# Arguments


def plain(name: str, value: str, shape: re.Pattern[str]) -> str:
    if value.startswith("-") or ".." in value or not shape.fullmatch(value):
        raise BadArgument(f"--{name} {value!r} must be plain ({shape.pattern}), not start with '-' or contain '..'")
    return value


def checkout_root(start: Path) -> Path | None:
    """The working tree holding start, found without running git: the nearest folder with a `.git`."""
    for folder in (start, *start.parents):
        if (folder / ".git").exists():
            return folder
    return None


def folders(root: Path | None) -> dict[str, str]:
    config: object = {}
    if root is not None:
        try:
            config = json.loads((root / CONFIG).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            config = {}
    found = {}
    for kind, (key, default) in FOLDERS.items():
        value = config.get(key, default) if isinstance(config, dict) else default
        value = value.strip().rstrip("/") if isinstance(value, str) else ""
        if value.startswith("-") or ".." in value or not FOLDER.fullmatch(value):
            raise BadArgument(f"{key} in {CONFIG} is not a plain relative folder: {value!r}")
        found[kind] = value
    return found


def checked_path(kind: str, value: str, folder: str) -> str:
    value = value.removeprefix("./")
    parent, _, name = value.rpartition("/")
    if value.startswith("-") or ".." in value or parent != folder or not FILE_NAME.fullmatch(name):
        raise BadArgument(f"--{kind} {value!r} must be a .md file directly in {folder}/ ([\\w.-] characters)")
    return value


# Git, at the pushed ref


def run_git(root: Path, args: list[str], timeout: float) -> subprocess.CompletedProcess[str]:
    """git with an argument list and no shell; the whole process group is killed on timeout."""
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    process = subprocess.Popen(["git", "-C", str(root), *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               text=True, env=env, start_new_session=True)
    try:
        out, err = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        process.communicate()
        raise
    return subprocess.CompletedProcess(process.args, process.returncode, out, err)


def posix(literal: str) -> str:
    """The literal as a POSIX extended regular expression, which `git log -G` takes."""
    return re.sub(r"([][*().+?{}|^$\\])", r"\\\1", literal)


class Ref:
    def __init__(self, root: Path, branch: str) -> None:
        self.root = root
        self.branch = branch
        self.ref = f"refs/remotes/origin/{branch}"

    def fetch(self) -> None:
        timeout = float(os.environ.get("PHASE_GATE_FETCH_TIMEOUT", FETCH_TIMEOUT))
        try:
            result = run_git(self.root, ["fetch", "--quiet", "origin", f"+refs/heads/{self.branch}:{self.ref}"],
                             timeout)
        except subprocess.TimeoutExpired:
            raise GateFailed(f"git fetch origin {self.branch} timed out after {timeout:g}s") from None
        except OSError as error:
            raise GateFailed(f"git can't run: {error}") from None
        if result.returncode != 0:
            detail = (result.stderr.strip().splitlines() or ["no message"])[-1]
            raise GateFailed(f"git fetch origin {self.branch} failed: {detail}")

    def show(self, path: str) -> str | None:
        result = run_git(self.root, ["show", f"{self.ref}:{path}"], GIT_TIMEOUT)
        return result.stdout if result.returncode == 0 else None

    def read(self, path: str) -> str:
        text = self.show(path)
        if text is None:
            raise GateFailed(f"{path} is not on origin/{self.branch}")
        return text

    def marker_time(self, field: str, marker: str, path: str) -> datetime | None:
        """Commit time of the latest commit at the ref that added, changed or removed the header line that starts with
        `field` and then `marker`. Counting the marker (`-S`) misses an approval that only moves it: a draft's status
        that waits for `[SPEC-APPROVED]` already holds one."""
        line = "^" + posix(field) + " *`*" + posix(marker)
        result = run_git(self.root, ["log", "-1", f"-G{line}", "--format=%cI", self.ref, "--", path], GIT_TIMEOUT)
        return when(result.stdout.strip()) if result.returncode == 0 else None


# The logs


def when(text: object) -> datetime | None:
    if not isinstance(text, str):
        return None
    try:
        moment = datetime.fromisoformat(text.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    return moment if moment.tzinfo is not None else None


def log_rows(text: str | None, item: str) -> list[tuple[datetime, int, dict]]:
    """The item's rows with a valid `ts`, as (ts, line, row) in log order; malformed lines are skipped."""
    rows = []
    for number, line in enumerate((text or "").splitlines(), 1):
        try:
            row = json.loads(line)
        except (ValueError, RecursionError):
            continue
        if not isinstance(row, dict) or str(row.get("item_id", "")).strip() != item:
            continue
        moment = when(row.get("ts"))
        if moment is not None:
            rows.append((moment, number, row))
    return rows


def of_phase(entries: list[tuple[datetime, int, dict]], phase: str) -> list[tuple[datetime, int, dict]]:
    return sorted(entry for entry in entries if entry[2].get("phase") == phase)


def latest(entries: list[tuple[datetime, int, dict]], phase: str) -> tuple[datetime, int, dict] | None:
    found = of_phase(entries, phase)
    return found[-1] if found else None


def verdict_is(entry: tuple[datetime, int, dict] | None, phase: str, verdict: str) -> None:
    found = entry[2].get("verdict") if entry else "missing"
    if found != verdict:
        raise GateFailed(f"the latest {phase} entry is {found}, not {verdict}")


def record_for(records: list[tuple[datetime, int, dict]], review: str, last: datetime | None,
               ends: list[tuple[str, datetime | None]], extra=None) -> None:
    """A record counting `review` at or after its latest entry (`last`) that `extra` (if given) accepts, and a record,
    whatever it counts, at or after each of the phase's named `ends`: the session's last line."""
    counting = [entry for entry in records
                if isinstance(entry[2].get("reviews"), dict) and review in entry[2]["reviews"]]
    if not counting:
        raise GateFailed(f"no run record for the item counts {review}")
    if last is not None:
        counting = [entry for entry in counting if entry[0] >= last]
        if not counting:
            raise GateFailed(f"every run record counting {review} is older than the latest {review} entry ({iso(last)})")
    for what, moment in ends:
        if moment is None:
            raise GateFailed(f"can't find the time of {what}")
        if not any(entry[0] >= moment for entry in records):
            raise GateFailed(f"every run record for the item is older than {what} ({iso(moment)})")
    if extra is not None:
        problems = [extra(entry[2]) for entry in counting]
        if all(problems):
            raise GateFailed(problems[-1])


def iso(moment: datetime) -> str:
    return moment.isoformat().replace("+00:00", "Z")


# The documents


def header(text: str) -> list[str]:
    lines = []
    for line in text.splitlines():
        if line.startswith("## "):
            break
        lines.append(line)
    return lines


def section(text: str, heading: str) -> str | None:
    """The body of every section whose heading starts so (a register can have a second part), or None."""
    found = re.findall(rf"^## {re.escape(heading)}\b.*?$(.*?)(?=^## |\Z)", text, re.M | re.S)
    return "\n".join(found) if found else None


def tables(body: str) -> list[tuple[list[str], list[list[str]]]]:
    """Each markdown table in body as its header cells and its data rows; a row is its list of cells."""
    blocks: list[list[list[str]]] = [[]]
    for line in body.splitlines():
        line = line.strip()
        if line.startswith("|"):
            line = re.sub(r"(?<!\\)\|$", "", line[1:])
            blocks[-1].append([cell.strip() for cell in re.split(r"(?<!\\)\|", line)])
        elif blocks[-1]:
            blocks.append([])
    return [(block[0], [cells for cells in block[1:] if not all(set(cell) <= set("-: ") for cell in cells)])
            for block in blocks if block]


def table(body: str) -> tuple[list[str], list[list[str]]]:
    """The first table in body."""
    return next(iter(tables(body)), ([], []))


def names_item(spec: str, item: str) -> bool:
    lines = header(spec)
    title = [line for line in lines if line.startswith("# ")][:1]
    triage = [line for line in lines if re.match(r"(?:\*\*)?Triage:", line)]
    word = re.compile(rf"(?<!part of )(?<![\w#])#?{re.escape(item)}(?!\w)")
    return any(word.search(line) for line in title + triage)


SPEC_RISK = re.compile(r"\bRisk:\**\s*(Low|Medium|High)\b", re.I)  # anywhere in the triage line
PLAN_RISK = re.compile(r"^\*\*Risk:\*\*\s*(Low|Medium|High)\b", re.I)  # the plan's own **Risk** line


def risk_class(text: str, line_shape: re.Pattern[str]) -> str | None:
    """The class the first header line of that shape names."""
    for line in header(text):
        match = line_shape.search(line)
        if match:
            return match.group(1).lower()
    return None


UNSIGNED = re.compile(r"\bamend(?:ed|ment)\b.*\b(?:wait(?:s|ing)?|await(?:s|ing)?|pending)\b", re.I)


def status_marker(spec: str, klass: str) -> str:
    """The marker the spec's status line starts with, a leading backtick allowed (the spec template's form)."""
    status = [line for line in header(spec) if line.startswith("**Status:**")]
    if not status:
        raise GateFailed("the spec header has no **Status:** line")
    start = status[0][len("**Status:**"):].lstrip().lstrip("`")
    allowed = (HIGH_MARKER,) if klass == "high" else (HIGH_MARKER, MEDIUM_MARKER)
    for marker in allowed:
        if start.startswith(marker):
            if UNSIGNED.search(start):  # an amendment's status can keep the old marker in front
                raise GateFailed("the spec's **Status:** says an amendment waits for its sign-off")
            return marker
    raise GateFailed(f"the spec's **Status:** doesn't start with {' or '.join(allowed)} (class {klass})")


def checkpoint_groups(plan: str) -> int:
    body = section(plan, "Checkpoints")
    if body is None:
        return 0
    return sum(1 for cells in table(body)[1] if len(cells) > 1 and RANGE.search(cells[1]))


def task_count(plan: str) -> int:
    return len(set(TASK.findall(plan)))


def decision_ids(spec: str) -> set[str]:
    """The decision-log ids whose **Decided by** is the owner; a row decided by default is not the owner's."""
    return {row[0] for row in decision_rows(spec) if OWNER_DECIDED.match(row[1])}


def decision_rows(spec: str) -> list[tuple[str, str]]:
    """Each decision-log row as (id, **Decided by**)."""
    names, rows = table(section(spec, "Decision log") or "")
    names = [name.lower() for name in names]
    if "decided by" not in names:
        return []
    column = names.index("decided by")
    return [(cells[0], cells[column]) for cells in rows if len(cells) > column and re.fullmatch(r"D\d+", cells[0])]


def accepted_ids(spec: str) -> set[str]:
    """The accepted-risk ids the spec lists from "Accepted risks" to the next section, not another issue's
    (`#185 AR2`, `AR4 of #185`)."""
    found = set()
    for block in re.findall(r"^\W*Accepted risks\b.*?(?=^## |\Z)", spec, re.M | re.S | re.I):
        for other, own, of in re.findall(r"(#\d+(?:'s)?\s+)?\b(AR\d+)\b(\s+of\s+#\d+)?", block):
            if not other and not of:
                found.add(own)
    return found


def undecided_high_rows(plan: str, spec: str) -> list[str]:
    """Each High register row that cites no decision the owner made (R1)."""
    body = section(plan, "Risk register")
    if body is None:
        return ["no `## Risk register`"]
    decisions = decision_ids(spec) | accepted_ids(spec)
    known = {number for number, _ in decision_rows(spec)} | accepted_ids(spec)
    found = tables(body)
    if not found:
        return ["the `## Risk register` has no table"]
    problems = []
    for names, rows in found:  # a row this can't read may be an undecided High one, so it fails too
        first, names = names[0], [name.lower() for name in names]
        if "class" not in names:
            problems.append(f"a `## Risk register` table has no Class column (it starts {first!r})")
            continue
        column = names.index("class")
        for cells in rows:
            if len(cells) != len(names):
                problems.append(f"register row {cells[0]} has {len(cells)} cells for {len(names)} columns "
                                "(escape a `|` inside a cell)")
                continue
            klass = cells[column].strip("*_` ").lower()
            if klass.startswith(("low", "medium", "closed")) and "high" not in klass:  # `Medium → High` is High
                continue
            row = " | ".join(cells[column:])  # the class and what follows it, not the risk's own wording
            ids = {one for cited in CITED.findall(row) for one in re.findall(r"[A-Z]+\d+", cited)}
            if not (OWNER_DATE.search(row) or (ids <= known and ids & decisions)):
                # "owner decides", the register's placeholder, names no decision, so it cites nothing
                problems.append(f"High row {cells[0]} cites no owner decision (`decided: D<n>` for a decision-log "
                                "row the owner decided, `accepted: AR<n>` or `decided: owner, YYYY-MM-DD`)")
    return problems


def owner_said_yes(spec: str, item: str, session: str) -> None:
    """Fail unless the header's one `**Phase sessions:**` line is the owner's yes for item, given in session.

    A second line in any markdown form counts as one, so a withdrawal added beside the yes stops it too. The failure
    names the state only: printing the line would show a caller the session id that passes."""
    found = [line.strip() for line in header(spec) if ANY_YES_LINE.match(line)]
    if len(found) != 1:
        raise GateFailed(f"the spec header has {len(found) or 'no'} {YES_LINE} line{'s' if len(found) > 1 else ''}; "
                         "phase sessions need exactly one, with the owner's yes")
    if not re.fullmatch(rf"{re.escape(YES_LINE)} accepted for #?{re.escape(item)} by the owner, \d{{4}}-\d{{2}}-\d{{2}}, "
                        rf"in session {re.escape(session)}", found[0]):
        state = re.search(r"\b(?:accepted|waiting|declined|withdrawn)\b", found[0])
        raise GateFailed(f"the spec's {YES_LINE} line isn't the owner's yes for item {item} in session {session} "
                         f"(it says {state.group() if state else 'none of the four states'})")


# The gates


def spec_with_yes(ref: Ref, item: str, spec_path: str, session: str) -> str:
    """The pushed spec, once it names the item and holds the owner's yes to phase sessions."""
    spec = ref.read(spec_path)
    if not names_item(spec, item):
        raise GateFailed(f"the header of {spec_path} doesn't name item {item}")
    owner_said_yes(spec, item, session)
    return spec


def gate(phase: str, ref: Ref, item: str, spec: str, spec_path: str, plan_path: str | None) -> str:
    plan = ref.read(plan_path) if plan_path else None
    if plan is not None:
        spec_line = [line for line in header(plan) if line.startswith("**Spec:**")]
        if not spec_line or not re.search(rf"(?<![\w./-]){re.escape(spec_path)}(?![\w./-])", spec_line[0]):
            raise GateFailed(f"the header of {plan_path} doesn't name the spec {spec_path}")
    named = [risk_class(spec, SPEC_RISK), risk_class(plan, PLAN_RISK) if plan is not None else None]
    klass = max((name for name in named if name), key=("low", "medium", "high").index, default=None)
    if klass is None:
        raise GateFailed("no class: neither the plan's **Risk** line nor the spec header's `Risk:` names one")
    reviews = log_rows(ref.show(REVIEW_LOG), item)
    records = log_rows(ref.show(RUN_LOG), item)
    review = REVIEW_OF[phase]
    last = latest(reviews, review)
    ends: list[tuple[str, datetime | None]] = []
    carries_plan = None

    if phase == "spec":
        marker = status_marker(spec, klass)
        if marker == MEDIUM_MARKER:  # no owner stands behind this one, so the audit it names must have passed
            verdict_is(last, review, "APPROVED")
        if not any(line.startswith("**Spec session:**") and line[len("**Spec session:**"):].strip()
                   for line in header(spec)):
            raise GateFailed("the spec header has no **Spec session:** line")
        ends.append((f"the commit that added {marker}", ref.marker_time("**Status:**", marker, spec_path)))
    else:  # an amendment waiting for its sign-off holds every later phase
        status_marker(spec, risk_class(spec, SPEC_RISK) or klass)
    if phase == "plan":
        if ALIGNMENT not in (line.strip() for line in header(plan)):
            raise GateFailed(f"the plan header has no `{ALIGNMENT}` line")
        problems = undecided_high_rows(plan, spec)
        if problems:
            raise GateFailed("; ".join(problems))
        ends.append(("the commit that added the Alignment line", ref.marker_time(*ALIGNMENT.split(" ", 1), plan_path)))
    elif phase == "execution":
        verdict_is(last, review, "APPROVED")
        approved = sum(1 for entry in of_phase(reviews, review) if entry[2].get("verdict") == "APPROVED")
        groups = checkpoint_groups(plan)
        if not groups:
            raise GateFailed(f"no checkpoint groups can be read from {plan_path}'s `## Checkpoints` table")
        if approved < groups:
            raise GateFailed(f"{approved} APPROVED {review} entries for {groups} checkpoint groups")
        tasks = task_count(plan)

        def carries_plan(record: dict) -> str | None:
            if str(record.get("plan", "")).removeprefix("./") != plan_path:
                return f"no run record counting {review} names the plan {plan_path}"
            if record.get("tasks") != tasks:
                return f"the run record has tasks {record.get('tasks')!r}; the plan has {tasks}"
            return None
    elif phase == "ship":
        verdict_is(last, review, "APPROVED")
        if klass in ("medium", "high"):
            survived = latest(reviews, "SURVIVABILITY")
            verdict_is(survived, "SURVIVABILITY", "PASS")
    record_for(records, review, last[0] if last else None, ends, carries_plan)
    if phase == "ship" and klass in ("medium", "high"):  # `tally` counts it in the record that follows it
        record_for(records, "SURVIVABILITY", survived[0], [])
    return klass


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("phase", choices=(*PHASES, YES))
    parser.add_argument("--branch", required=True)
    parser.add_argument("--item", required=True)
    parser.add_argument("--spec", required=True)
    parser.add_argument("--plan")
    parser.add_argument("--yes-from", required=True, metavar="SESSION")
    args = parser.parse_args(argv)
    try:
        branch = plain("branch", args.branch, BRANCH)
        item = plain("item", args.item, ITEM)
        session = plain("yes-from", args.yes_from, SESSION)
        root = checkout_root(Path.cwd())
        where = folders(root)
        spec_path = checked_path("spec", args.spec, where["spec"])
        plan_path = checked_path("plan", args.plan, where["plan"]) if args.plan is not None else None
        if args.phase not in ("spec", YES) and plan_path is None:
            raise BadArgument(f"the {args.phase} gate needs --plan")
        if root is None:
            raise BadArgument("run from inside the orchestrator's checkout")
    except BadArgument as error:
        print(f"phase-gate: {error}", file=sys.stderr)
        return 2
    try:
        ref = Ref(root, branch)
        ref.fetch()
        spec = spec_with_yes(ref, item, spec_path, session)
        klass = None if args.phase == YES else gate(args.phase, ref, item, spec, spec_path, plan_path)
    except GateFailed as error:
        print(f"FAIL {args.phase}: {error}")
        return 1
    except subprocess.TimeoutExpired:
        print(f"FAIL {args.phase}: git took longer than {GIT_TIMEOUT:g}s to read origin/{branch}")
        return 1
    print(f"PASS {args.phase}" + (f" class={klass}" if klass else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
