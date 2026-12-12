from __future__ import annotations

from pathlib import Path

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
