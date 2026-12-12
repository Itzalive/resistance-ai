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
