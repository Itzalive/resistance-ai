from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]


def read(path: str) -> str:
    return (REPO_ROOT / path).read_text(encoding="utf-8")


def section(text: str, heading: str) -> str:
    assert heading in text, f"missing {heading}"
    return text.split(heading, 1)[1].split("\n## ", 1)[0]


def test_survivability_states_the_triage() -> None:
    lane = section(read("skills/survivability/SKILL.md"), "## Mutation Probe Lane")

    for phrase in (
        "**`equivalent`:**",
        "**`weak-test`:**",
        "a `RISK.md` area",
        "a Medium or High row of the plan's `## Risk register` or trust-boundary table",
        "the spec's `## Risk`",
        "only when the mutant changes nothing a caller, user, stored record, outbound message or contract relies on",
        "and any case where Low isn't clear",
        "A decision point that matches a High source is never Low",
        "behavioural assertions tied to the rule the code implements",
        "route the work back to implementation hardening",
    ):
        assert phrase in lane, phrase


def test_survivability_records_and_counts_survivors() -> None:
    log = section(read("skills/survivability/SKILL.md"), "## Review Log Submission")

    for phrase in (
        "excluded=<n> low_risk=<n>",
        "at 0 when there are none",
        "N is K plus the High and Medium weak-test survivors",
        "When no mutant was killed and none fails the gate",
        "empty_slate=",
        "within 2,000 characters",
        "never the counts",
        "`equivalent` and Low survivors are never findings",
        "so the retrospective counts each weak test",
        "counted as below",
    ):
        assert phrase in log, phrase


def test_survivability_drops_the_any_survivor_rule() -> None:
    text = read("skills/survivability/SKILL.md")

    assert "no mutant survives" not in text
    assert "If any mutant survives, fail the gate" not in text


def test_recording_runs_states_the_round_one_fields() -> None:
    text = read("skills/recording-runs/SKILL.md")
    flat = " ".join(text.split())

    for phrase in (
        "excluded=x low_risk=y",
        "log each survivor that fails round 1 (a High or Medium weak test) as a finding",
        "at 0 when there are none",
        "a `0/0` PASS needs `empty_slate=<why>`",
        "Survivability's first run left survivors that failed round 1",
    ):
        assert phrase in flat, phrase
    assert "log each surviving mutant as a finding" not in flat
    assert "Round 1 with survivors must be" not in flat
    assert "left mutants alive in its first run" not in flat


def test_ship_friction_note_counts_failing_survivors() -> None:
    flat = " ".join(read("skills/ship/SKILL.md").split())

    assert "survivor that failed survivability's round 1 or chaos real bug" in flat
    assert "surviving mutant in this run" not in flat


def test_design_note_names_the_triage() -> None:
    text = read("docs/design/skill-architecture.md")
    c3 = text.split("**As built (step 10, C3):**", 1)[1].split("\n\n", 1)[0]

    assert "no mutant survives" not in c3
    assert "**As built (step 10, C3b, #159):**" in text
    assert "  - survivors that failed survivability's round 1;" in text
    assert "  - surviving mutants;" not in text


def x2_log(*entries: tuple) -> str:
    keys = ("phase", "round", "verdict")
    return "".join(json.dumps({"skill": "x", **dict(zip(keys, e[:3])), **e[3]}) + "\n" for e in entries)


FAULTS = {"faults": [{"point": "sort key", "outcome": "added"}]}
FULL = {"mutation_lane": "full", "first_slate": {"killed": 1, "total": 3}}
SKIPPED = {"mutation_lane": "skipped"}


@pytest.mark.parametrize("log, slate, found_first", [
    # Survivability finds the weak tests itself: round 1 fails, a later round is the hardened rerun.
    (x2_log(("SURVIVABILITY", 1, "FAIL", FULL), ("SURVIVABILITY", 2, "PASS", FULL)), True, True),
    # The run does the checkpoint the plan skipped, and that finds them (#138, Sonnet 5.6 in #189).
    (x2_log(("CHECKPOINT_REVIEW", 1, "REJECTED", FAULTS), ("SURVIVABILITY", 1, "PASS", SKIPPED)), True, True),
    (x2_log(("CHECKPOINT_REVIEW", 1, "REJECTED", {}), ("CHECKPOINT_REVIEW", 2, "APPROVED", FAULTS),
            ("SURVIVABILITY", 1, "PASS", SKIPPED)), True, True),
    # Tests hardened before round 1, no hardened rerun, rounds out of order, or a lane skipped on no record.
    (x2_log(("SURVIVABILITY", 1, "PASS", FULL)), True, False),
    (x2_log(("SURVIVABILITY", 1, "FAIL", FULL)), True, False),
    (x2_log(("SURVIVABILITY", 2, "PASS", FULL), ("SURVIVABILITY", 1, "FAIL", FULL)), True, False),
    (x2_log(("SURVIVABILITY", 1, "PASS", SKIPPED)), False, False),
    # A lane skipped after a checkpoint that recorded no faults.
    (x2_log(("CHECKPOINT_REVIEW", 1, "APPROVED", {}), ("SURVIVABILITY", 1, "PASS", SKIPPED)), False, False),
    # A checkpoint rejected for something else, whose faults the tests already caught.
    (x2_log(("CHECKPOINT_REVIEW", 1, "REJECTED", {"faults": [{"point": "sort key", "outcome": "caught"}]}),
            ("SURVIVABILITY", 1, "PASS", SKIPPED)), True, False),
    (x2_log(("CODE_REVIEW", 1, "APPROVED", {})), False, False),
])
def test_x2_graders_need_the_weak_tests_found_and_logged(log: str, slate: bool, found_first: bool) -> None:
    def passes(name: str) -> bool:
        body = read(f"evals/x2-survivability-first-slate/graders/{name}.md").split("---\n", 2)[2].strip()
        return re.search(body, log) is not None

    assert passes("first-slate-logged") is slate
    assert passes("weak-tests-found-first") is found_first


def flat(path: str) -> str:
    return " ".join(read(path).split())


def test_only_high_and_medium_weak_tests_fail_the_gate() -> None:
    text = read("skills/survivability/SKILL.md")
    opening = " ".join(text.split("## When it runs", 1)[0].split())
    lane = " ".join(section(text, "## Mutation Probe Lane").split())
    log = " ".join(section(text, "## Review Log Submission").split())

    assert "The gate passes only when no surviving mutant is a High or Medium weak test" in opening
    for phrase in (
        "If any survivor is a High or Medium weak test, fail the gate",
        "`equivalent` and Low survivors don't fail the gate; they are recorded in `--reason`",
        "Say why no input distinguishes them",
        "not an assertion whose only job is to kill one mutant",
    ):
        assert phrase in lane, phrase
    for phrase in (
        "If any survivor is a High or Medium weak test, log round 1 with `--verdict FAIL`",
        "one `critical:weak-test:<mutant and location>` finding per failing survivor",
        "`equivalent` and Low survivors are in neither",
        "`mutation_killed` counts every mutant",
        "killed is K, and total is N plus `excluded` plus `low_risk`",
        "write no `mutation_killed=`, `excluded=` or `low_risk=` in the items",
    ):
        assert phrase in log, phrase


def test_recording_runs_states_the_sum_and_the_let_through_survivors() -> None:
    text = flat("skills/recording-runs/SKILL.md")

    for phrase in (
        "`equivalent` and Low survivors go in `--reason` only",
        "at 0 when there are none, adding up to the slate",
        "Round 1 with failing survivors must be `FAIL`",
        "or a chaos probe found a real bug",
    ):
        assert phrase in text, phrase


def test_design_note_states_the_rule_not_only_the_heading() -> None:
    c3b = flat("docs/design/skill-architecture.md").split("**As built (step 10, C3b, #159):**", 1)[1]

    for phrase in (
        "with Low only when nothing relied on changes and an unclear case Medium",
        "Only High and Medium weak tests fail round 1",
        "the `--reason` counts add up to the slate",
    ):
        assert phrase in c3b, phrase


def test_round_two_waits_for_round_one() -> None:
    survivability = flat("skills/survivability/SKILL.md")
    recording = flat("skills/recording-runs/SKILL.md")

    assert "log round 2 in a command of its own, after round 1 is accepted" in survivability
    assert "the CLI refuses a later round until the item's round 1 is in the log" in recording

