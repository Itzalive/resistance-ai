"""phase-gate.py: whether a phase session's gate has passed, read from the pushed branch (#63 task 4).

Each test builds a bare `origin`, a phase session's clone that pushes the branch, and an orchestrator's clone made
before any of it was pushed, so every PASS proves the fetch is real. The base scenario is a High work item whose four
phases all finished; each test changes one thing.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "skills" / "build" / "scripts" / "phase-gate.py"
BRANCH = "claude/63-tags"
SPEC = "docs/specs/2026-12-01-63-tags.md"
PLAN = "docs/plans/2026-12-02-63-tags.md"
DAY = "2026-12-01T"


def at(hour: str) -> str:
    return f"{DAY}{hour}Z"


CREATOR = "session_0123"
YES = f"**Phase sessions:** accepted for #63 by the owner, 2026-12-01, in session {CREATOR}"


def spec(*, risk: str = "High", status: str = "`[SPEC-APPROVED]` by the owner, 2026-12-01.",
         title: str = "# Tags (#63)", session: bool = True, yes: str = YES) -> str:
    lines = [title, "", f"Triage: Work item. Risk: {risk}. Lenses: correctness.", f"**Status:** {status}"]
    if session:
        lines.append(f"**Spec session:** {CREATOR}")
    if yes:
        lines.append(yes)
    return "\n".join(lines) + """

## Rules

1. Notes can be tagged.

**Accepted risks:** AR2, a stale tag cache for a minute.

## Decision log

| id | Decision | Alternatives rejected, and why | Decided by |
|---|---|---|---|
| D3 | Tags are lower case. | Mixed case. | Owner, 2026-12-01 |
"""


HIGH_ROWS = [
    "| R1 | A gate is skipped | correctness | 3 × 3 | High (floor: a gate skipped) | Task 1; signed off: owner, 2026-12-22 |",
    "| R2 | Two writers | data-integrity | 3 × 2 | High | decided: D3 |",
    "| R3 | Stale cache | availability | 3 × 2 | High, accepted: AR2 | none |",
    "| R4 | A wrong default | correctness | 2 × 2 | Medium | Task 2 |",
    "| R5 | A typo | wording | 1 × 1 | Low | none |",
]


def plan(*, risk: str = "High", alignment: bool = True, rows: list[str] | None = None, spec_path: str = SPEC,
         groups: tuple[str, ...] = ("1–2", "3", "4–5"), tasks: int = 5) -> str:
    head = [
        "# Tags Design", "",
        f"**Spec:** `{spec_path}` — decisions applied: D3",
        "**Open decisions:** none", "**Trust boundary:** unchanged", f"**Risk:** {risk} — lenses: correctness",
    ]
    if alignment:
        head += ["", "**Alignment:** [APPROVED - READY FOR EXECUTION]"]
    register = ["## Risk register", "", "| id | Risk | Lens | I × L | Class | Mitigation |", "|---|---|---|---|---|---|",
                *(HIGH_ROWS if rows is None else rows)]
    checkpoints = ["## Checkpoints", "", "| Group | Tasks | Shared context | Full suite |", "|---|---|---|---|",
                   *(f"| G{n} | {cell} | context {n} | no |" for n, cell in enumerate(groups, 1))]
    body = [f"### Task {n}: step {n}\n\n**Covers:** AC{n}\n" for n in range(1, tasks + 1)]
    return "\n".join(head + [""] + register + [""] + checkpoints + [""] + body)


def entry(phase: str, verdict: str, hour: str, **extra: object) -> dict:
    return {"ts": at(hour), "item_id": "63", "skill": "build", "phase": phase, "round": 1, "verdict": verdict,
            **extra}


def record(hour: str, reviews: dict[str, int], **extra: object) -> dict:
    return {"ts": at(hour), "item_id": "63", "skill": "build", "reviews": reviews, **extra}


def base_reviews() -> list[dict]:
    return [
        entry("INDEPENDENT_AUDIT", "APPROVED", "09:00:00"),
        entry("PLAN_SELF_REVIEW", "PASS", "11:00:00"),
        entry("CHECKPOINT_REVIEW", "APPROVED", "13:00:00"),
        entry("CHECKPOINT_REVIEW", "APPROVED", "14:00:00"),
        entry("CHECKPOINT_REVIEW", "APPROVED", "15:00:00"),
        entry("CODE_REVIEW", "APPROVED", "16:00:00"),
        entry("SURVIVABILITY", "PASS", "17:00:00"),
    ]


def base_records() -> list[dict]:
    return [
        record("10:00:00", {"INDEPENDENT_AUDIT": 1}),
        record("12:00:00", {"PLAN_SELF_REVIEW": 1}),
        record("15:00:00", {"CHECKPOINT_REVIEW": 3}, plan=PLAN, tasks=5),
        record("17:00:00", {"CODE_REVIEW": 1, "SURVIVABILITY": 1}),
    ]


def jsonl(rows: list[dict]) -> str:
    return "".join(json.dumps(row) + "\n" for row in rows)


def git(cwd: Path, *args: str, when: str | None = None) -> str:
    env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@example.com"}
    if when is not None:
        env.update(GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when)
    result = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, env=env, check=True)
    return result.stdout


class Repo:
    def __init__(self, tmp: Path) -> None:
        self.origin = tmp / "origin.git"
        self.work = tmp / "work"
        self.orchestrator = tmp / "orchestrator"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(self.origin)], check=True)
        subprocess.run(["git", "clone", "-q", str(self.origin), str(self.work)], check=True, capture_output=True)
        git(self.work, "checkout", "-q", "-b", "main")
        (self.work / "README.md").write_text("notes\n", encoding="utf-8")
        self.commit("start", at("08:00:00"), push="main")
        subprocess.run(["git", "clone", "-q", str(self.origin), str(self.orchestrator)], check=True)
        git(self.work, "checkout", "-q", "-b", BRANCH)

    def write(self, files: dict[str, str]) -> None:
        for name, content in files.items():
            path = self.work / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")

    def commit(self, message: str, when: str, push: str | None = BRANCH) -> None:
        git(self.work, "add", "-A")
        git(self.work, "commit", "-q", "-m", message, when=when)
        if push:
            git(self.work, "push", "-q", "origin", f"HEAD:refs/heads/{push}")

    def build(self, *, spec_text: str | None = None, plan_text: str | None = None, reviews: list[dict] | None = None,
              records: list[dict] | None = None, extra_log: str = "", push_logs: bool = True) -> None:
        """The spec at 10:00, the plan at 12:00 and the logs at 18:00, each in its own commit."""
        self.write({SPEC: spec() if spec_text is None else spec_text})
        self.commit("spec", at("10:00:00"))
        self.write({PLAN: plan() if plan_text is None else plan_text})
        self.commit("plan", at("12:00:00"))
        self.write({".review_log.jsonl": extra_log + jsonl(base_reviews() if reviews is None else reviews),
                    ".run_records.jsonl": jsonl(base_records() if records is None else records)})
        self.commit("chore(log): run logs", at("18:00:00"), push=BRANCH if push_logs else None)

    def gate(self, phase: str, *extra: str, plan_path: str | None = PLAN, spec_path: str = SPEC, creator: str = CREATOR,
             env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
        args = [sys.executable, str(SCRIPT), phase, "--branch", BRANCH, "--item", "63", "--spec", spec_path,
                "--yes-from", creator]
        if plan_path is not None:
            args += ["--plan", plan_path]
        return subprocess.run([*args, *extra], capture_output=True, text=True, cwd=self.orchestrator,
                              env={**os.environ, **(env or {})}, timeout=60)


@pytest.fixture
def repo(tmp_path: Path) -> Repo:
    return Repo(tmp_path)


def passes(result: subprocess.CompletedProcess[str], phase: str, klass: str = "high") -> None:
    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.strip() == f"PASS {phase} class={klass}"


def fails(result: subprocess.CompletedProcess[str], phase: str, *reason: str) -> None:
    assert result.returncode == 1, result.stdout + result.stderr
    line = result.stdout.strip()
    assert line.startswith(f"FAIL {phase}: "), line
    for part in reason:
        assert part in line, line


def without(rows: list[dict], phase: str) -> list[dict]:
    return [row for row in rows if phase not in row["reviews"]]


REVIEW = {"spec": "INDEPENDENT_AUDIT", "plan": "PLAN_SELF_REVIEW", "execution": "CHECKPOINT_REVIEW",
          "ship": "CODE_REVIEW"}


# Every gate: the phase's own record, at or after its latest review entry and its marker's commit (R3, R12)


@pytest.mark.parametrize("phase", ["spec", "plan", "execution", "ship"])
def test_each_gate_passes_when_its_phase_finished(repo: Repo, phase: str) -> None:
    """The spec and plan records are written at 10:00:00 and 12:00:00, the seconds their markers were committed
    (R12). The plan's High rows cite a decision-log D3, the spec's AR2 and `owner, 2026-12-22`; its Medium and Low
    rows cite nothing and need nothing (R1)."""
    repo.build()
    passes(repo.gate(phase), phase)


@pytest.mark.parametrize("phase", ["spec", "plan", "execution", "ship"])
def test_each_gate_fails_without_its_phases_record(repo: Repo, phase: str) -> None:
    repo.build(records=without(base_records(), REVIEW[phase]))
    fails(repo.gate(phase), phase, f"no run record for the item counts {REVIEW[phase]}")


@pytest.mark.parametrize("phase", ["spec", "plan", "execution", "ship"])
def test_each_gate_fails_when_a_later_review_entry_follows_the_record(repo: Repo, phase: str) -> None:
    review = REVIEW[phase]
    verdict = {"spec": "APPROVED", "plan": "PASS", "execution": "APPROVED", "ship": "APPROVED"}[phase]
    later = {"spec": "10:00:01", "plan": "12:00:01", "execution": "15:00:01", "ship": "17:00:01"}[phase]
    repo.build(reviews=[*base_reviews(), entry(review, verdict, later)])
    fails(repo.gate(phase), phase, f"older than the latest {review} entry")


@pytest.mark.parametrize(("hour", "passed"), [("15:30:00", True), ("15:29:59", False)])
def test_a_record_in_the_same_second_as_the_latest_entry_passes(repo: Repo, hour: str, passed: bool) -> None:
    reviews = [*base_reviews(), entry("CHECKPOINT_REVIEW", "APPROVED", "15:30:00")]
    records = [*base_records()[:2], record(hour, {"CHECKPOINT_REVIEW": 4}, plan=PLAN, tasks=5)]
    repo.build(reviews=reviews, records=records)
    if passed:
        passes(repo.gate("execution"), "execution")
    else:
        fails(repo.gate("execution"), "execution", "older than the latest CHECKPOINT_REVIEW entry")


@pytest.mark.parametrize(("phase", "hour", "marker"), [
    ("spec", "09:59:59", "the commit that added [SPEC-APPROVED]"),
    ("plan", "11:59:59", "the commit that added the Alignment line"),
])
def test_a_record_from_before_the_markers_commit_fails(repo: Repo, phase: str, hour: str, marker: str) -> None:
    """A High spec session writes a record when it stops for the owner's approval, before the marker exists."""
    repo.build(records=[record(hour, {REVIEW[phase]: 1})])
    fails(repo.gate(phase), phase, marker)


@pytest.mark.parametrize(("phase", "stopped", "last"), [
    ("spec", record("09:30:00", {"INDEPENDENT_AUDIT": 1}), record("10:00:00", {})),
    ("plan", record("11:30:00", {"PLAN_SELF_REVIEW": 1}), record("12:00:00", {})),
    ("ship", record("16:30:00", {"CODE_REVIEW": 1}), record("17:00:00", {"SURVIVABILITY": 1})),
])
def test_a_session_that_stopped_for_the_owner_passes_once_it_writes_its_last_record(repo: Repo, phase: str,
                                                                                    stopped: dict, last: dict) -> None:
    """`tally` counts only what followed the session's own last record, so the record after the owner's answer doesn't
    count the review again: the first record counts the review and the last one shows the session finished."""
    repo.build(records=[stopped, last])
    passes(repo.gate(phase), phase)


def test_the_marker_time_is_its_latest_change_not_the_files_latest_commit(repo: Repo) -> None:
    """A later edit that leaves the marker alone doesn't move the time the record must follow."""
    repo.build()
    repo.write({SPEC: spec() + "\nA later note.\n"})
    repo.commit("note", at("19:00:00"))
    passes(repo.gate("spec"), "spec")


def test_a_record_from_before_a_re_approval_fails(repo: Repo) -> None:
    """An amended High spec is approved again: the record must follow the latest approval, not the first."""
    repo.build()
    amended = spec(status="`[SPEC-APPROVED]` by the owner, 2026-12-01. Amended: D4. `[SPEC-APPROVED]` again.")
    repo.write({SPEC: amended})
    repo.commit("amend", at("19:00:00"))
    fails(repo.gate("spec"), "spec", "the commit that added [SPEC-APPROVED]", "2026-12-01T19:00:00Z")


# Spec gate (R4)


@pytest.mark.parametrize(("risk", "status", "title", "klass"), [
    ("High", "`[SPEC-APPROVED]` by the owner, 2026-12-01.", "# Tags (#63)", "high"),
    ("High", "[SPEC-APPROVED] by the owner, 2026-12-01.", "# Tags, work item 63", "high"),
    ("Medium", "`APPROVED - INDEPENDENT AUDIT` round 2, 2026-12-01.", "# Tags (#63, part of #47)", "medium"),
    ("Medium", "APPROVED - INDEPENDENT AUDIT, round 2.", "# Tags (#63)", "medium"),
])
def test_the_spec_gate_passes_on_the_classs_marker(repo: Repo, risk: str, status: str, title: str,
                                                   klass: str) -> None:
    repo.build(spec_text=spec(risk=risk, status=status, title=title))
    passes(repo.gate("spec", plan_path=None), "spec", klass)


@pytest.mark.parametrize(("text", "reason"), [
    (spec(status="`APPROVED - INDEPENDENT AUDIT` round 2."), "doesn't start with [SPEC-APPROVED] (class high)"),
    (spec(status="written in one pass; `[SPEC-APPROVED]` by the owner."), "doesn't start with"),
    (spec(status="pending"), "doesn't start with"),
    (spec(session=False), "no **Spec session:** line"),
    (spec().replace("**Status:**", "Status:"), "no **Status:** line"),
    (spec(title="# Tags (#630)"), "doesn't name item 63"),
    (spec(title="# Tags (#64)"), "doesn't name item 63"),
    (spec(title="# Tags (#163)"), "doesn't name item 63"),
])
def test_the_spec_gate_fails(repo: Repo, text: str, reason: str) -> None:
    repo.build(spec_text=text)
    fails(repo.gate("spec", plan_path=None), "spec", reason)


def test_the_item_named_below_the_header_does_not_count(repo: Repo) -> None:
    repo.build(spec_text=spec(title="# Tags (#64)").replace("1. Notes can be tagged.", "1. Notes (#63) can be tagged."))
    fails(repo.gate("spec", plan_path=None), "spec", "doesn't name item 63")


def test_a_spec_with_no_class_fails(repo: Repo) -> None:
    repo.build(spec_text=spec().replace(" Risk: High.", ""))
    fails(repo.gate("spec", plan_path=None), "spec", "no class")


# Plan gate (R1, R5)


@pytest.mark.parametrize("row", [
    "| R7 | A gate is skipped | correctness | 3 × 3 | High (floor: a gate skipped) | owner decides |",
    "| R7 | A gate is skipped | correctness | 3 × 3 | High | decided: D9 |",
    "| R7 | A gate is skipped | correctness | 3 × 3 | High | accepted: AR9 |",
    "| R7 | A gate is skipped | correctness | 3 × 3 | High | Task 4 |",
    "| R7 | A gate is skipped | correctness | 3 × 3 | High | owner, someday |",
])
def test_the_plan_gate_fails_on_a_high_row_with_no_owner_decision(repo: Repo, row: str) -> None:
    repo.build(plan_text=plan(rows=[*HIGH_ROWS, row]))
    fails(repo.gate("plan"), "plan", "High row R7 cites no owner decision")


def test_the_plan_gate_names_each_undecided_row(repo: Repo) -> None:
    rows = [*HIGH_ROWS, "| R7 | x | c | 3 × 3 | High | owner decides |", "| R8 | y | c | 3 × 3 | High | Task 1 |"]
    repo.build(plan_text=plan(rows=rows))
    fails(repo.gate("plan"), "plan", "R7", "R8")


def test_the_plan_gate_fails_with_no_alignment_line(repo: Repo) -> None:
    repo.build(plan_text=plan(alignment=False))
    fails(repo.gate("plan"), "plan", "no `**Alignment:** [APPROVED - READY FOR EXECUTION]` line")


def test_the_plan_gate_fails_when_the_plan_names_another_spec(repo: Repo) -> None:
    repo.build(plan_text=plan(spec_path="docs/specs/2026-12-01-64-other.md"))
    fails(repo.gate("plan"), "plan", f"doesn't name the spec {SPEC}")


@pytest.mark.parametrize(("spec_risk", "plan_risk", "klass"), [("Medium", "High", "high"), ("High", "Medium", "high")])
def test_the_class_is_the_higher_of_the_plans_and_the_specs(repo: Repo, spec_risk: str, plan_risk: str, klass: str) -> None:
    """A re-triage in a phase session reaches the next handover through the files (R5), and an amendment
    that raised the spec's class reaches it when the plan's **Risk** line wasn't raised too."""
    status = "`[SPEC-APPROVED]` by the owner." if spec_risk == "High" else "`APPROVED - INDEPENDENT AUDIT`."
    repo.build(spec_text=spec(risk=spec_risk, status=status), plan_text=plan(risk=plan_risk))
    passes(repo.gate("plan"), "plan", klass)
    passes(repo.gate("execution"), "execution", klass)


# Execution gate (R6): three groups, five tasks


def test_the_execution_gate_fails_at_two_approvals(repo: Repo) -> None:
    reviews = [row for row in base_reviews() if row["ts"] != at("14:00:00")]
    repo.build(reviews=reviews)
    fails(repo.gate("execution"), "execution", "2 APPROVED CHECKPOINT_REVIEW entries for 3 checkpoint groups")


def test_the_execution_gate_fails_when_the_latest_checkpoint_is_rejected(repo: Repo) -> None:
    reviews = [*base_reviews(), entry("CHECKPOINT_REVIEW", "REJECTED", "15:00:00", finding="weak test")]
    repo.build(reviews=reviews)  # the same second as the last approval, but logged after it
    fails(repo.gate("execution"), "execution", "the latest CHECKPOINT_REVIEW entry is REJECTED")


@pytest.mark.parametrize(("execution_record", "reason"), [
    (record("15:00:00", {"CHECKPOINT_REVIEW": 2}, plan=PLAN, tasks=3), "the run record has tasks 3; the plan has 5"),
    (record("14:30:00", {"CHECKPOINT_REVIEW": 2}, plan=PLAN, tasks=5), "older than the latest CHECKPOINT_REVIEW"),
    (record("15:00:00", {"CHECKPOINT_REVIEW": 3}, plan="docs/plans/2026-12-02-64-other.md", tasks=5),
     f"names the plan {PLAN}"),
    (record("15:00:00", {"CHECKPOINT_REVIEW": 3}), f"names the plan {PLAN}"),
])
def test_the_execution_gate_fails_on_a_record_that_is_not_the_phases_end(repo: Repo, execution_record: dict,
                                                                         reason: str) -> None:
    records = [*base_records()[:2], execution_record, base_records()[3]]
    repo.build(records=records)
    fails(repo.gate("execution"), "execution", reason)


def test_the_execution_gate_passes_when_a_later_record_ends_the_phase(repo: Repo) -> None:
    """A record written when the session stopped mid-phase for the owner doesn't hide the one at its end."""
    records = [*base_records()[:2], record("14:30:00", {"CHECKPOINT_REVIEW": 2}, plan=PLAN, tasks=3),
               record("15:00:00", {"CHECKPOINT_REVIEW": 3}, plan=f"./{PLAN}", tasks=5)]
    repo.build(records=records)
    passes(repo.gate("execution"), "execution")


def test_the_execution_gate_passes_when_any_record_after_the_last_checkpoint_carries_the_plan(repo: Repo) -> None:
    """A record for another plan after the last checkpoint doesn't hide the one for this plan."""
    records = [*base_records()[:2], record("15:00:00", {"CHECKPOINT_REVIEW": 1}, plan="docs/plans/x.md", tasks=1),
               record("15:00:01", {"CHECKPOINT_REVIEW": 3}, plan=PLAN, tasks=5)]
    repo.build(records=records)
    passes(repo.gate("execution"), "execution")


# Ship gate (K5, AC17)


def test_the_ship_gate_fails_when_the_latest_code_review_is_rejected(repo: Repo) -> None:
    reviews = [*base_reviews(), entry("CODE_REVIEW", "REJECTED", "16:30:00", reason="was APPROVED in round 1")]
    repo.build(reviews=reviews)
    fails(repo.gate("ship"), "ship", "the latest CODE_REVIEW entry is REJECTED")


def test_the_latest_entry_is_the_latest_by_time_not_by_line(repo: Repo) -> None:
    """A merge can leave the log out of time order: an older rejection below a newer approval doesn't count."""
    reviews = [*base_reviews(), entry("CODE_REVIEW", "REJECTED", "15:30:00")]
    repo.build(reviews=reviews)
    passes(repo.gate("ship"), "ship")


def test_the_ship_gate_fails_when_the_latest_survivability_entry_fails(repo: Repo) -> None:
    reviews = [*base_reviews(), entry("SURVIVABILITY", "FAIL", "17:00:00")]
    repo.build(reviews=reviews)
    fails(repo.gate("ship"), "ship", "the latest SURVIVABILITY entry is FAIL")


def test_the_ship_gate_fails_on_a_record_before_the_latest_survivability_entry(repo: Repo) -> None:
    records = [*base_records()[:3], record("16:30:00", {"CODE_REVIEW": 1})]
    repo.build(records=records)
    fails(repo.gate("ship"), "ship", "no run record for the item counts SURVIVABILITY")


def test_the_ship_gate_fails_with_no_record_counting_code_review(repo: Repo) -> None:
    """AC17: the spec, plan and execution sessions' records are on the branch, and none counts a CODE_REVIEW."""
    repo.build(records=base_records()[:3])
    fails(repo.gate("ship"), "ship", "no run record for the item counts CODE_REVIEW")


@pytest.mark.parametrize("risk", ["High", "Medium"])
def test_the_ship_gate_needs_a_survivability_pass_for_medium_and_high(repo: Repo, risk: str) -> None:
    reviews = [row for row in base_reviews() if row["phase"] != "SURVIVABILITY"]
    repo.build(plan_text=plan(risk=risk), reviews=reviews)
    fails(repo.gate("ship"), "ship", "the latest SURVIVABILITY entry is missing")


def test_a_low_item_ships_with_no_survivability_entry(repo: Repo) -> None:
    reviews = [row for row in base_reviews() if row["phase"] != "SURVIVABILITY"]
    records = [*base_records()[:3], record("16:00:00", {"CODE_REVIEW": 1})]
    repo.build(spec_text=spec(risk="Low"), plan_text=plan(risk="Low"), reviews=reviews, records=records)
    passes(repo.gate("ship"), "ship", "low")


# G2 checkpoint: what the gates let through


def with_row(row: str) -> str:
    return plan(rows=[*HIGH_ROWS, row])


def with_decision(decided_by: str) -> str:
    return spec().replace("| D3 |", f"| D5 | A tag cap. | None. | {decided_by} |\n| D3 |")


@pytest.mark.parametrize("row", [
    "| R7 | x | c | 3 × 3 | High: owner decides | applies D3 |",
    "| R7 | x | c | 3 × 3 | High | owner decides; applies D3 |",
    "| R7 | reported by the owner, 2026-12-01 | c | 3 × 3 | High | owner decides |",
    "| R7 | x | c | 3 × 3 | **High** | owner decides |",
    "| R7 | x | c | 3 × 3 | high | owner decides |",
    "| R7 | `a \\| b` | c | 3 × 3 | High | owner decides |",
    "| R7 | x | c | 3 × 3 | High | asked the owner, 2026-12-01, awaiting an answer |",
    "| R7 | x | c | 3 × 3 | High | Task 4; asked Sam (owner), 2026-12-01 |",
])
def test_an_undecided_high_row_fails_however_it_is_written(repo: Repo, row: str) -> None:
    """An unrelated decision id or date, emphasis, case or an escaped pipe doesn't hide the missing decision (R1)."""
    repo.build(plan_text=with_row(row))
    fails(repo.gate("plan"), "plan", "High row R7 cites no owner decision")


@pytest.mark.parametrize(("decided_by", "passed"), [
    ("Owner, 2026-12-01", True), ("Sam (owner), 2026-12-01", True),
    ("default, Medium, A3", False), ("default, High, R8 (for the owner's sign-off)", False),
])
def test_only_a_decision_the_owner_made_decides_a_high_row(repo: Repo, decided_by: str, passed: bool) -> None:
    repo.build(spec_text=with_decision(decided_by), plan_text=with_row("| R7 | x | c | 3 × 3 | High | decided: D5 |"))
    if passed:
        passes(repo.gate("plan"), "plan")
    else:
        fails(repo.gate("plan"), "plan", "High row R7 cites no owner decision")


@pytest.mark.parametrize("cells", [
    "High | signed off: Sam (owner), 2026-12-01",
    "High | owner, 2026-12-01",
    "High: new; decided: owner, 2026-12-01 | Task 4",
    "High | Task 4; accepted: owner, 2026-12-01",
    "High | Task 4. **Decided: owner, 2026-12-01**",
    "High | Closes under rule 7; mitigation signed off: owner, 2026-12-01",
])
def test_an_owners_dated_decision_counts_at_a_cells_start_or_after_its_label(repo: Repo, cells: str) -> None:
    repo.build(plan_text=with_row(f"| R7 | x | c | 3 × 3 | {cells} |"))
    passes(repo.gate("plan"), "plan")


def test_a_decision_id_the_log_lacks_does_not_count_when_the_spec_mentions_it(repo: Repo) -> None:
    repo.build(spec_text=spec().replace("1. Notes can be tagged.", "1. Notes can be tagged (#12's D9)."),
               plan_text=with_row("| R7 | x | c | 3 × 3 | High | decided: D9 |"))
    fails(repo.gate("plan"), "plan", "High row R7 cites no owner decision")


@pytest.mark.parametrize(("text", "reason"), [
    (plan().replace("## Risk register", "## Risks"), "no `## Risk register`"),
    (plan().replace("| Class |", "| Level |"), "no Class column"),
    (plan(alignment=False) + "\n**Alignment:** [APPROVED - READY FOR EXECUTION]\n", "no `**Alignment:**"),
])
def test_the_plan_gate_fails_when_it_cannot_read_what_it_checks(repo: Repo, text: str, reason: str) -> None:
    repo.build(plan_text=text)
    fails(repo.gate("plan"), "plan", reason)


# The layouts the skills describe (#203): each was followed in an E11 run and failed its gate

SKILLS = SCRIPT.parents[2]
THREAT_MODEL = ("| Property | Control in place | Gap | Control and test |\n|---|---|---|---|\n"
                "| Confidentiality | the owner check | none | none |\n")


def test_a_threat_model_where_writing_plans_puts_it_passes_the_plan_gate(repo: Repo) -> None:
    skill = (SKILLS / "writing-plans" / "SKILL.md").read_text(encoding="utf-8")
    heading = re.search(r"\*\*`(## [^`]+)`\*\* under a High security, privacy or AI lens", skill)
    assert heading, "writing-plans names no section for the threat model"
    repo.build(plan_text=plan().replace("## Risk register", f"{heading[1]}\n\n{THREAT_MODEL}\n## Risk register"))
    passes(repo.gate("plan"), "plan")


def test_a_threat_model_under_the_register_still_fails_the_plan_gate(repo: Repo) -> None:
    repo.build(plan_text=plan().replace("## Risk register\n", f"## Risk register\n\n{THREAT_MODEL}"))
    fails(repo.gate("plan"), "plan", "no Class column")


def test_a_spec_titled_as_the_template_says_passes_the_spec_gate(repo: Repo) -> None:
    template = (SKILLS / "specifying-work-items" / "references" / "spec-template.md").read_text(encoding="utf-8")
    title = re.search(r"The title with the item's id \(`(# [^`]+)`\)", template)
    assert title and "#63" in title[1], "the template shows no title with an item id"
    repo.build(spec_text=spec(title=title[1]))
    passes(repo.gate("spec", plan_path=None), "spec")


def test_a_plan_with_no_risk_line_takes_the_specs_class(repo: Repo) -> None:
    repo.build(plan_text=plan().replace("**Risk:** High — lenses: correctness", ""))
    passes(repo.gate("plan"), "plan", "high")


def test_the_spec_gate_accepts_the_owners_marker_on_a_medium_spec(repo: Repo) -> None:
    """A spec that was ever High keeps `[SPEC-APPROVED]` (spec-template.md)."""
    repo.build(spec_text=spec(risk="Medium"))
    passes(repo.gate("spec", plan_path=None), "spec", "medium")


def test_the_triage_line_can_name_the_item(repo: Repo) -> None:
    repo.build(spec_text=spec(title="# Tags").replace("Triage: Work item.", "Triage: Work item #63."))
    passes(repo.gate("spec", plan_path=None), "spec")


def test_an_empty_spec_session_line_fails(repo: Repo) -> None:
    repo.build(spec_text=spec().replace("**Spec session:** session_0123", "**Spec session:** "))
    fails(repo.gate("spec", plan_path=None), "spec", "no **Spec session:** line")


def test_the_marker_time_is_when_it_was_committed_not_authored(repo: Repo) -> None:
    """An amended or cherry-picked approval keeps its old author date."""
    repo.build(records=[record("10:30:00", {"INDEPENDENT_AUDIT": 1})])
    repo.write({SPEC: spec(status="`[SPEC-APPROVED]` by the owner; `[SPEC-APPROVED]` again.")})
    git(repo.work, "add", "-A")
    git(repo.work, "commit", "-q", "-m", "approve", "--date", at("10:15:00"), when=at("19:00:00"))
    git(repo.work, "push", "-q", "origin", f"HEAD:refs/heads/{BRANCH}")
    fails(repo.gate("spec"), "spec", "2026-12-01T19:00:00Z")


def test_a_marker_whose_commit_cannot_be_found_fails(repo: Repo) -> None:
    """A marker added while resolving a merge shows in no commit's own diff: no time to compare, so no pass."""
    repo.write({SPEC: spec(status="pending")})
    repo.commit("spec", at("09:00:00"))
    git(repo.work, "checkout", "-q", "-b", "side")
    repo.write({"side.md": "side\n"})
    repo.commit("side", at("09:01:00"), push=None)
    git(repo.work, "checkout", "-q", BRANCH)
    repo.write({"other.md": "other\n"})
    repo.commit("other", at("09:02:00"))
    git(repo.work, "merge", "-q", "--no-commit", "--no-ff", "side")
    repo.write({SPEC: spec(), ".review_log.jsonl": jsonl(base_reviews()),
                ".run_records.jsonl": jsonl([record("09:30:00", {"INDEPENDENT_AUDIT": 1})])})
    repo.commit("merge", at("19:00:00"))
    fails(repo.gate("spec", plan_path=None), "spec", "can't find the time of the commit that added [SPEC-APPROVED]")


def test_another_sessions_record_does_not_finish_the_ship_phase(repo: Repo) -> None:
    """The spec session's record after an amendment comes later than survivability, but the ship session, which
    stopped for the owner after its review, hasn't written its last one."""
    records = [*base_records()[:3], record("16:30:00", {"CODE_REVIEW": 1}),
               record("17:30:00", {"INDEPENDENT_AUDIT": 3})]
    repo.build(records=records)
    fails(repo.gate("ship"), "ship", "no run record for the item counts SURVIVABILITY")


def test_the_execution_gate_passes_when_the_session_stopped_after_its_last_checkpoint(repo: Repo) -> None:
    records = [*base_records()[:3], record("15:30:00", {})]
    repo.build(records=records)
    passes(repo.gate("execution"), "execution")


def test_the_ship_gate_reads_the_default_branch_once_the_branch_is_merged_and_gone(repo: Repo) -> None:
    repo.build()
    git(repo.work, "checkout", "-q", "main")
    git(repo.work, "merge", "-q", "--squash", BRANCH)
    repo.commit("Tags (#63)", at("20:00:00"), push="main")
    git(repo.work, "push", "-q", "origin", f":refs/heads/{BRANCH}")
    fails(repo.gate("ship"), "ship", f"git fetch origin {BRANCH} failed")
    passes(repo.gate("ship", "--branch", "main"), "ship")
    # The squash commit adds `[SPEC-APPROVED]` later than every record, so an orchestrator runs only `ship` there.
    fails(repo.gate("spec", "--branch", "main"), "spec", "older than the commit that added")


def test_a_log_line_with_no_time_zone_is_skipped(repo: Repo) -> None:
    late = {**entry("CODE_REVIEW", "REJECTED", "18:00:00"), "ts": "2026-12-01T18:00:00"}
    repo.build(reviews=[*base_reviews(), late])
    passes(repo.gate("ship"), "ship")


# The pushed branch, not the working tree (R14)


def test_work_that_is_not_pushed_does_not_count(repo: Repo) -> None:
    repo.build(push_logs=False)
    for name in (".review_log.jsonl", ".run_records.jsonl"):
        (repo.orchestrator / name).write_text((repo.work / name).read_text(encoding="utf-8"), encoding="utf-8")
    fails(repo.gate("ship"), "ship", "the latest CODE_REVIEW entry is missing")


def test_a_fetch_that_fails_fails_the_gate(repo: Repo) -> None:
    repo.build()
    git(repo.orchestrator, "remote", "set-url", "origin", str(repo.origin.parent / "gone.git"))
    fails(repo.gate("spec"), "spec", f"git fetch origin {BRANCH} failed")


def test_a_fetch_that_times_out_fails_the_gate(repo: Repo, tmp_path: Path) -> None:
    repo.build()
    hang = tmp_path / "hang.sh"
    hang.write_text("#!/bin/sh\nsleep 20\n", encoding="utf-8")
    hang.chmod(0o755)
    git(repo.orchestrator, "config", "remote.origin.uploadpack", str(hang))
    started = time.monotonic()
    result = repo.gate("spec", env={"PHASE_GATE_FETCH_TIMEOUT": "1"})
    fails(result, "spec", f"git fetch origin {BRANCH} timed out after 1s")
    assert time.monotonic() - started < 10, "the gate waited for the hung fetch's child processes"


def test_a_branch_the_remote_lacks_fails_the_gate(repo: Repo) -> None:
    repo.build()
    result = subprocess.run([sys.executable, str(SCRIPT), "spec", "--branch", "claude/none", "--item", "63",
                             "--spec", SPEC, "--yes-from", CREATOR], capture_output=True, text=True,
                            cwd=repo.orchestrator)
    fails(result, "spec", "git fetch origin claude/none failed")


# The owner's recorded yes (#206 rules 6, 10 and 13)

CHECKS = ("spec", "plan", "execution", "ship", "yes")


@pytest.mark.parametrize("line", [YES, YES.replace("#63", "63")])
def test_yes_passes_on_the_owners_yes_with_or_without_a_hash(repo: Repo, line: str) -> None:
    repo.build(spec_text=spec(yes=line))
    result = repo.gate("yes", plan_path=None)
    assert (result.returncode, result.stdout) == (0, "PASS yes\n"), result.stdout + result.stderr
    passes(repo.gate("spec", plan_path=None), "spec")


@pytest.mark.parametrize("phase", CHECKS)
def test_every_check_fails_once_the_yes_is_withdrawn(repo: Repo, phase: str) -> None:
    """AC21, rule 13: the orchestrator runs one of these before it creates anything."""
    repo.build(spec_text=spec(yes=f"**Phase sessions:** withdrawn by the owner, 2026-12-02, continued in session {CREATOR}"))
    fails(repo.gate(phase), phase, "isn't the owner's yes for item 63", "withdrawn")


@pytest.mark.parametrize(("line", "reason"), [
    ("", "has no **Phase sessions:** line"),
    (f"**Phase sessions:** waiting for the owner, 2026-12-01, in session {CREATOR}", "isn't the owner's yes"),
    ("**Phase sessions:** declined by the owner, 2026-12-01", "isn't the owner's yes"),
    (YES.replace("accepted", "Not accepted"), "isn't the owner's yes"),
    (YES.replace("by the owner", "by a reviewer"), "isn't the owner's yes"),
    (YES.replace(", 2026-12-01", ""), "isn't the owner's yes"),
    (YES.replace("#63", "#630"), "isn't the owner's yes"),
    (YES.replace("#63", "#6"), "isn't the owner's yes"),
    (YES.replace("#63", "#64"), "isn't the owner's yes"),
    (YES + "4", "isn't the owner's yes"),
    (YES[:-1], "isn't the owner's yes"),
    (YES + ", withdrawn 2026-12-02", "isn't the owner's yes"),
    (YES + "\n**Phase sessions:** declined by the owner, 2026-12-02", "has 2 **Phase sessions:** lines"),
    ("**Phase sessions:** declined by the owner, 2026-12-02\n" + YES, "has 2 **Phase sessions:** lines"),
])
def test_only_the_owners_yes_for_this_item_and_session_counts(repo: Repo, line: str, reason: str) -> None:
    """AC16."""
    repo.build(spec_text=spec(yes=line))
    fails(repo.gate("yes", plan_path=None), "yes", reason)


def test_a_yes_given_in_another_session_starts_nothing(repo: Repo) -> None:
    """AC16: the orchestrator's creator isn't the session the owner answered in."""
    repo.build()
    fails(repo.gate("yes", plan_path=None, creator="session_9999"), "yes", "in session session_9999")


@pytest.mark.parametrize("phase", ["spec", "plan", "execution", "ship"])
def test_every_gate_fails_for_another_creator(repo: Repo, phase: str) -> None:
    """AC16: the orchestrator's first check is a gate, not `yes`."""
    repo.build()
    fails(repo.gate(phase, creator="session_9999"), phase, "in session session_9999")


def test_a_failure_never_shows_the_id_that_would_pass(repo: Repo) -> None:
    """R9: a caller that read it here could retry with it."""
    repo.build()
    result = repo.gate("yes", plan_path=None, creator="session_9999")
    fails(result, "yes", "(it says accepted)")
    assert CREATOR not in result.stdout + result.stderr


@pytest.mark.parametrize("line", [YES + "  ", "  " + YES, YES + "\r"])
def test_white_space_around_the_yes_does_not_matter(repo: Repo, line: str) -> None:
    repo.build(spec_text=spec(yes=line))
    assert repo.gate("yes", plan_path=None).stdout == "PASS yes\n"


@pytest.mark.parametrize("second", [YES, "  **Phase sessions:** withdrawn by the owner, 2026-12-02"])
@pytest.mark.parametrize("phase", ["plan", "yes"])
def test_a_second_line_fails_when_indented_or_the_same(repo: Repo, phase: str, second: str) -> None:
    repo.build(spec_text=spec(yes=YES + "\n" + second))
    fails(repo.gate(phase), phase, "has 2 **Phase sessions:** lines")


@pytest.mark.parametrize("second", ["- **Phase sessions:** withdrawn", "**Phase sessions**: withdrawn",
                                    "> **Phase sessions:** withdrawn", "**Phase Sessions:** withdrawn"])
def test_a_second_line_in_another_markdown_form_still_counts(repo: Repo, second: str) -> None:
    """Rule 13: a withdrawal added beside the yes, instead of replacing it, still stops it."""
    repo.build(spec_text=spec(yes=YES + "\n" + second + " by the owner, 2026-12-02"))
    fails(repo.gate("yes", plan_path=None), "yes", "has 2 **Phase sessions:** lines")


@pytest.mark.parametrize("line", [YES.replace("2026-12-01", "date unknown"), YES.replace("session_0123", "SESSION_0123")])
def test_the_yes_needs_a_real_date_and_the_ids_exact_case(repo: Repo, line: str) -> None:
    repo.build(spec_text=spec(yes=line))
    fails(repo.gate("yes", plan_path=None), "yes", "isn't the owner's yes")


@pytest.mark.parametrize("other", ["163", "#163", "x63", "##63"])
def test_a_yes_for_an_item_whose_id_ends_in_this_one_does_not_count(repo: Repo, other: str) -> None:
    repo.build(spec_text=spec(yes=YES.replace("#63", other)))
    fails(repo.gate("yes", plan_path=None), "yes", "isn't the owner's yes for item 63")


def test_a_dot_in_the_item_id_is_literal(repo: Repo) -> None:
    repo.build(spec_text=spec(title="# Tags (#6.3)", yes=YES.replace("#63", "#6x3")))
    fails(repo.gate("yes", "--item", "6.3", plan_path=None), "yes", "isn't the owner's yes for item 6.3")


def test_a_yes_below_the_header_does_not_count(repo: Repo) -> None:
    repo.build(spec_text=spec(yes="") + "\n" + YES + "\n")
    fails(repo.gate("yes", plan_path=None), "yes", "has no **Phase sessions:** line")


def test_a_yes_that_is_not_pushed_does_not_count(repo: Repo) -> None:
    repo.build(spec_text=spec(yes=""))
    repo.write({SPEC: spec()})
    repo.commit("yes", at("19:00:00"), push=None)
    (repo.orchestrator / SPEC).parent.mkdir(parents=True)
    (repo.orchestrator / SPEC).write_text(spec(), encoding="utf-8")
    fails(repo.gate("yes", plan_path=None), "yes", "has no **Phase sessions:** line")


def test_yes_needs_no_record_and_passes_while_an_amendment_waits(repo: Repo) -> None:
    """R6: the fallback session is created while no gate can pass."""
    status = "`[SPEC-APPROVED]` by the owner, 2026-12-01. Amended: D4, waits for the owner's sign-off."
    repo.build(spec_text=spec(status=status), records=[])
    fails(repo.gate("plan"), "plan", "an amendment waits for its sign-off")
    assert repo.gate("yes", plan_path=None).returncode == 0


def test_yes_checks_that_the_spec_is_the_items(repo: Repo) -> None:
    repo.build(spec_text=spec(title="# Tags (#64)"))
    fails(repo.gate("yes", plan_path=None), "yes", "doesn't name item 63")


@pytest.mark.parametrize("creator", ["", "-session", "session_0123 ", "session.*", "session/0123"])
def test_a_malformed_creator_is_a_bad_argument(repo: Repo, creator: str) -> None:
    result = repo.gate("yes", plan_path=None, creator=creator)
    assert result.returncode == 2 and result.stdout == "", result.stdout


def test_the_creator_is_required(repo: Repo) -> None:
    result = subprocess.run([sys.executable, str(SCRIPT), "yes", "--branch", BRANCH, "--item", "63", "--spec", SPEC],
                            capture_output=True, text=True, cwd=repo.orchestrator)
    assert result.returncode == 2 and "--yes-from" in result.stderr


# Input


def test_malformed_log_lines_are_skipped(repo: Repo) -> None:
    repo.build(extra_log='not json\n{"item_id": "63", "phase": \n[1, 2]\n"text"\n')
    passes(repo.gate("ship"), "ship")


def test_an_approved_inside_a_reason_does_not_count(repo: Repo) -> None:
    reviews = [row for row in base_reviews() if row["ts"] != at("14:00:00")]
    reviews.insert(3, entry("CHECKPOINT_REVIEW", "REJECTED", "14:00:00", reason="APPROVED once the test is fixed"))
    repo.build(reviews=reviews)
    fails(repo.gate("execution"), "execution", "2 APPROVED CHECKPOINT_REVIEW entries for 3 checkpoint groups")


def test_another_items_entries_and_records_do_not_count(repo: Repo) -> None:
    records = [{**row, "item_id": "630"} for row in base_records()]
    repo.build(records=records)
    fails(repo.gate("spec"), "spec", "no run record for the item counts INDEPENDENT_AUDIT")


def test_a_missing_file_fails_the_gate_with_its_path(repo: Repo) -> None:
    repo.build()
    fails(repo.gate("plan", plan_path="docs/plans/2026-12-02-63-missing.md"), "plan",
          f"docs/plans/2026-12-02-63-missing.md is not on origin/{BRANCH}")


@pytest.fixture
def fake_git(tmp_path: Path) -> tuple[dict[str, str], Path]:
    """A `git` first on PATH that records that it ran."""
    folder = tmp_path / "bin"
    folder.mkdir()
    ran = tmp_path / "git-ran"
    fake = folder / "git"
    fake.write_text(f'#!/bin/sh\necho "$@" >> {ran}\nexit 1\n', encoding="utf-8")
    fake.chmod(0o755)
    return {"PATH": f"{folder}{os.pathsep}{os.environ['PATH']}"}, ran


@pytest.mark.parametrize("args", [
    ["--spec", "notes/2026-12-01-63-tags.md"],
    ["--spec", "docs/plans/2026-12-02-63-tags.md"],
    ["--spec", "docs/specs/../plans/x.md"],
    ["--spec", "docs/specs/x..md"],
    ["--spec", "docs/specs/sub/x.md"],
    ["--spec", "docs/specs/a b.md"],
    ["--spec", "docs/specs/x;rm.md"],
    ["--spec", "docs/specs/x.txt"],
    ["--spec=-docs/specs/x.md"],
    ["--spec", SPEC, "--plan", SPEC],
    ["--spec", SPEC, "--branch=-upload-pack=x"],
    ["--spec", SPEC, "--branch", "a b"],
    ["--spec", SPEC, "--branch", "a..b"],
    ["--spec", SPEC, "--item=-63"],
    ["--spec", SPEC, "--item", "63 #64"],
    ["--spec", SPEC, "--branch=-q"],  # passes the character class: only the leading-dash check stops it
])
def test_bad_arguments_exit_2_before_git_runs(repo: Repo, fake_git: tuple[dict[str, str], Path],
                                              args: list[str]) -> None:
    env, ran = fake_git
    result = repo.gate("spec", *args, plan_path=None, env=env)
    assert result.returncode == 2, result.stdout + result.stderr
    assert result.stdout == "" and "phase-gate:" in result.stderr
    assert not ran.exists(), "git ran before the arguments were checked"


def test_good_arguments_reach_git_as_a_list(repo: Repo, fake_git: tuple[dict[str, str], Path]) -> None:
    """The control for the test above: with the same fake git, good arguments do run it."""
    env, ran = fake_git
    result = repo.gate("spec", plan_path=None, env=env)
    fails(result, "spec", "failed")
    assert ran.read_text(encoding="utf-8").split()[2:5] == [
        "fetch", "--quiet", "origin"]


def test_a_later_gate_needs_the_plan(repo: Repo) -> None:
    result = repo.gate("plan", plan_path=None)
    assert result.returncode == 2 and "needs --plan" in result.stderr


def test_a_configured_specs_dir_is_honoured(repo: Repo) -> None:
    other = "notes/specs/2026-12-01-63-tags.md"
    repo.build(plan_text=plan(spec_path=other))
    repo.write({other: spec()})
    repo.commit("move the spec", at("10:00:00"))
    (repo.orchestrator / ".claude").mkdir()
    (repo.orchestrator / ".claude" / "resistance-engine.json").write_text(json.dumps({"specs_dir": "notes/specs/"}))
    passes(repo.gate("plan", spec_path=other), "plan")
    result = repo.gate("plan")
    assert result.returncode == 2 and "notes/specs" in result.stderr


def test_a_specs_dir_set_only_on_the_branch_is_not_honoured(repo: Repo) -> None:
    other = "notes/specs/2026-12-01-63-tags.md"
    repo.write({".claude/resistance-engine.json": json.dumps({"specs_dir": "notes/specs"}), other: spec()})
    repo.build()
    result = repo.gate("spec", spec_path=other, plan_path=None)
    assert result.returncode == 2, result.stdout + result.stderr
    assert "docs/specs" in result.stderr


@pytest.mark.parametrize("value", ["../elsewhere", "-x", "/abs/specs", "a b"])
def test_a_specs_dir_that_is_not_a_plain_folder_exits_2(repo: Repo, value: str) -> None:
    (repo.orchestrator / ".claude").mkdir()
    (repo.orchestrator / ".claude" / "resistance-engine.json").write_text(json.dumps({"specs_dir": value}))
    result = repo.gate("spec", plan_path=None)
    assert result.returncode == 2 and "specs_dir" in result.stderr
