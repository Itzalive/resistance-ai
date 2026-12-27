from __future__ import annotations

import errno
import importlib.util
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import pytest

from log_support import git, init, isolated, set_mode  # noqa: F401 (isolated is autouse)
from test_session_usage import (  # noqa: F401 (transcripts is a fixture)
    MODEL,
    SHORT_HASH,
    Transcripts,
    at,
    counts,
    message,
    said,
    transcripts,
    window,
)

CLI = Path("skills/recording-runs/scripts/review-log.py").resolve()


def run(tmp_path: Path, *args: str, stdin: str | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(CLI), *args],
        cwd=tmp_path,
        input=stdin,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def append_args(**overrides: str) -> list[str]:
    fields = {
        "--item-id": "re-11",
        "--skill": "specifying-work-items",
        "--phase": "INDEPENDENT_AUDIT",
        "--round": "1",
        "--verdict": "APPROVED",
        "--orchestrator": "claude-opus-5-5",
        "--reviewer-model": "claude-sonnet-5-5",
        "--independence": "fresh-context",
        "--risk-class": "medium",
    }
    fields.update(overrides)
    fields = {flag: value for flag, value in fields.items() if value is not None}
    return ["append", *[part for pair in fields.items() for part in pair]]


def read_log(tmp_path: Path, name: str = ".review_log.jsonl") -> list[dict]:
    return [json.loads(line) for line in (tmp_path / name).read_text(encoding="utf-8").splitlines()]


def test_append_writes_one_schema_entry(tmp_path: Path) -> None:
    result = run(tmp_path, *append_args(), "--tokens", "120000", "--reason", "Approved after r1.")

    assert result.returncode == 0, result.stderr
    [entry] = read_log(tmp_path)
    assert entry["item_id"] == "re-11"
    assert entry["skill"] == "specifying-work-items"
    assert entry["phase"] == "INDEPENDENT_AUDIT"
    assert entry["round"] == 1
    assert entry["verdict"] == "APPROVED"
    assert entry["reviewer_model"] == "claude-sonnet-5-5"
    assert entry["independence"] == "fresh-context"
    assert entry["risk_class"] == "medium"
    assert entry["findings"] == []
    assert entry["tokens"] == 120000
    assert entry["reason"] == "Approved after r1."
    assert entry["ts"].endswith("Z")


SESSION_VARIABLES = ("CLAUDE_CODE_SESSION_ID", "CLAUDE_CONFIG_DIR")


@pytest.fixture(scope="module")
def leaked_session():
    with pytest.MonkeyPatch.context() as patch:
        for name in SESSION_VARIABLES:
            patch.setenv(name, "leaked")
        yield


def test_no_test_sees_a_live_session(leaked_session: None) -> None:
    """Even when a wider-scoped fixture sets the variables."""
    assert [name for name in SESSION_VARIABLES if name in os.environ] == []


def test_importing_conftest_removes_a_live_session() -> None:
    """So that no wider-scoped fixture sees it either."""
    code = "import os, conftest; print([n for n in os.environ if n in conftest.SESSION_VARIABLES])"
    result = subprocess.run([sys.executable, "-c", code], cwd=Path(__file__).parents[1], capture_output=True,
                            text=True, env={**os.environ, **dict.fromkeys(SESSION_VARIABLES, "leaked")})
    assert (result.stdout.strip(), result.stderr) == ("[]", "")


def test_usage_mnc5_append_without_a_session_writes_only_the_given_fields(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """#185 MNC5: with no session id, an entry holds these keys and no others, and nothing is said about it."""
    monkeypatch.delenv("CLAUDE_CODE_SESSION_ID", raising=False)

    result = run(tmp_path, *append_args(), "--tokens", "120000")

    assert (result.returncode, result.stderr) == (0, "")
    [entry] = read_log(tmp_path)
    assert list(entry.items())[1:] == [
        ("item_id", "re-11"), ("skill", "specifying-work-items"), ("phase", "INDEPENDENT_AUDIT"), ("round", 1),
        ("verdict", "APPROVED"), ("orchestrator", "claude-opus-5-5"), ("reviewer_model", "claude-sonnet-5-5"),
        ("independence", "fresh-context"), ("findings", []), ("risk_class", "medium"), ("tokens", 120000)]
    assert list(entry)[0] == "ts"


def test_findings_keep_colons_backslashes_and_quotes_in_text(tmp_path: Path) -> None:
    text = r'breaks stub at C:\repo\test_handler.py:531 "one-arg"'
    result = run(
        tmp_path,
        *append_args(**{"--verdict": "REJECTED"}),
        "--finding",
        f"critical:missed-caller:{text}",
        "--finding",
        "minor:wording:typo",
    )

    assert result.returncode == 0, result.stderr
    [entry] = read_log(tmp_path)
    assert entry["findings"] == [
        {"severity": "critical", "kind": "missed-caller", "text": text},
        {"severity": "minor", "kind": "wording", "text": "typo"},
    ]


def test_appends_after_existing_line_without_trailing_newline(tmp_path: Path) -> None:
    (tmp_path / ".review_log.jsonl").write_text('{"legacy": true}', encoding="utf-8")

    result = run(tmp_path, *append_args())

    assert result.returncode == 0, result.stderr
    entries = read_log(tmp_path)
    assert entries[0] == {"legacy": True}
    assert entries[1]["item_id"] == "re-11"


def test_rejects_unknown_phase_and_writes_nothing(tmp_path: Path) -> None:
    result = run(tmp_path, *append_args(**{"--phase": "SPEC2_PLAN_COHERENCE"}))

    assert result.returncode == 2
    assert "phase" in result.stderr
    assert not (tmp_path / ".review_log.jsonl").exists()


def test_rejects_legacy_skill_name(tmp_path: Path) -> None:
    result = run(tmp_path, *append_args(**{"--skill": "brainstorming"}))

    assert result.returncode == 2
    assert "skill" in result.stderr


def test_rejects_bracketed_status_string_as_verdict(tmp_path: Path) -> None:
    result = run(tmp_path, *append_args(**{"--verdict": "[APPROVED - READY FOR EXECUTION]"}))

    assert result.returncode == 2
    assert "verdict" in result.stderr


def test_rejected_verdict_requires_a_finding(tmp_path: Path) -> None:
    result = run(tmp_path, *append_args(**{"--verdict": "REJECTED"}))

    assert result.returncode == 2
    assert "finding" in result.stderr
    assert not (tmp_path / ".review_log.jsonl").exists()


def test_rejects_finding_with_unknown_kind(tmp_path: Path) -> None:
    result = run(
        tmp_path,
        *append_args(**{"--verdict": "FAIL", "--phase": "SURVIVABILITY", "--skill": "survivability"}),
        "--finding",
        "critical:style:not a kind",
    )

    assert result.returncode == 2
    assert "kind" in result.stderr


def test_rejects_round_zero(tmp_path: Path) -> None:
    result = run(tmp_path, *append_args(**{"--round": "0"}))

    assert result.returncode == 2
    assert "round" in result.stderr


def test_self_review_requires_self_independence(tmp_path: Path) -> None:
    result = run(tmp_path, *append_args(**{"--phase": "SPEC_REVIEW", "--independence": "cross-family"}))

    assert result.returncode == 2
    assert "independence" in result.stderr


def test_independent_audit_rejects_self_independence(tmp_path: Path) -> None:
    result = run(tmp_path, *append_args(**{"--independence": "self"}))

    assert result.returncode == 2
    assert "independence" in result.stderr


@pytest.mark.parametrize("phase", ["INDEPENDENT_AUDIT", "PLAN_REVIEW", "CODE_REVIEW"])
def test_reviewer_gates_require_the_risk_class(tmp_path: Path, phase: str) -> None:
    result = run(tmp_path, *append_args(**{"--phase": phase, "--risk-class": None}))

    assert result.returncode == 2
    assert "--risk-class" in result.stderr
    assert not (tmp_path / ".review_log.jsonl").exists()


def test_rejects_unknown_risk_class(tmp_path: Path) -> None:
    result = run(tmp_path, *append_args(**{"--risk-class": "critical"}))

    assert result.returncode == 2
    assert "risk_class" in result.stderr


@pytest.mark.parametrize("phase", ["SPEC_REVIEW", "CHECKPOINT_REVIEW"])
def test_risk_class_is_optional_elsewhere(tmp_path: Path, phase: str) -> None:
    independence = "self" if phase == "SPEC_REVIEW" else "fresh-context"
    result = run(tmp_path, *append_args(**{"--phase": phase, "--independence": independence, "--risk-class": None}))

    assert result.returncode == 0, result.stderr
    assert "risk_class" not in read_log(tmp_path)[0]


RUN_RECORD = {
    "item_id": "re-13",
    "skill": "build",
    "triage": {"size": "small", "risk_class": "medium"},
    "reviews": {"PLAN_SELF_REVIEW": 1, "CHECKPOINT_REVIEW": 2, "CODE_REVIEW": 1},
    "friction": [],
    "plan": "docs/plans/2026-10-27-review-log.md",
    "tasks": 4,
    "tiers": {"haiku": 2, "sonnet": 2},
    "escalations": [{"task": "2", "from": "haiku", "to": "sonnet", "reason": "failed twice"}],
    "attempts": {"1": 1, "2": 3},
    "tokens": {"planning": 300000, "execution": 600000, "code-review": 120000},
    "findings": {"checkpoint": {"weak-test": 2}, "code-review": {"real-bug": 1}},
    "plan_changes": ["Task 3 split after checkpoint"],
    "slips": ["executor skipped RED run on task 1"],
}


def test_run_record_from_stdin_appends_validated_record(tmp_path: Path) -> None:
    result = run(tmp_path, "run-record", "--from", "-", stdin=json.dumps(RUN_RECORD))

    assert result.returncode == 0, result.stderr
    [record] = read_log(tmp_path, ".run_records.jsonl")
    assert record["ts"].endswith("Z")
    assert {k: v for k, v in record.items() if k != "ts"} == RUN_RECORD


@pytest.mark.parametrize("log", [None, "given.jsonl"], ids=["default log", "--log"])
def test_usage_mnc1_the_documented_record_is_written_as_given_plus_ts(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, log: str | None) -> None:
    """#185 MNC1: with no session id, SKILL.md's example record gains `ts` and nothing else."""
    monkeypatch.delenv("CLAUDE_CODE_SESSION_ID", raising=False)
    doc = (CLI.parent.parent / "SKILL.md").read_text(encoding="utf-8")
    start = doc.index('{"item_id": "fix-title-message"')
    example = json.loads(doc[start:doc.index("```", start)])

    result = run(tmp_path, "run-record", "--from", "-", *(["--log", log] if log else []), stdin=json.dumps(example))

    assert (result.returncode, result.stderr) == (0, "")
    [record] = read_log(tmp_path, log or ".run_records.jsonl")
    assert list(record.items()) == [("ts", record["ts"]), *example.items()]


def test_run_record_rejects_unknown_finding_kind_and_writes_nothing(tmp_path: Path) -> None:
    bad = {**RUN_RECORD, "findings": {"checkpoint": {"nit": 1}}}

    result = run(tmp_path, "run-record", "--from", "-", stdin=json.dumps(bad))

    assert result.returncode == 2
    assert "kind" in result.stderr
    assert not (tmp_path / ".run_records.jsonl").exists()


def test_run_record_rejects_missing_field(tmp_path: Path) -> None:
    bad = {k: v for k, v in RUN_RECORD.items() if k != "slips"}  # a plan record needs every plan field

    result = run(tmp_path, "run-record", "--from", "-", stdin=json.dumps(bad))

    assert result.returncode == 2
    assert "slips" in result.stderr


def test_run_record_rejects_malformed_json(tmp_path: Path) -> None:
    result = run(tmp_path, "run-record", "--from", "-", stdin=r'{"item_id": "C:\query"}')

    assert result.returncode == 2
    assert "JSON" in result.stderr


def survivability_args(**overrides: str) -> list[str]:
    fields = {"--skill": "survivability", "--phase": "SURVIVABILITY", "--verdict": "PASS"}
    fields.update(overrides)
    return append_args(**fields)


def test_survivability_entry_records_first_slate_and_lane(tmp_path: Path) -> None:
    seed_round_one(tmp_path)
    result = run(
        tmp_path,
        *survivability_args(**{"--round": "2"}),
        "--mutation-lane",
        "uncovered-only",
        "--first-slate",
        "3/5",
        "--reason",
        "FAIL -> hardened",
    )

    assert result.returncode == 0, result.stderr
    [_, entry] = read_log(tmp_path)
    assert entry["mutation_lane"] == "uncovered-only"
    assert entry["first_slate"] == {"killed": 3, "total": 5}


def test_survivability_round_one_with_survivors_cannot_pass(tmp_path: Path) -> None:
    result = run(
        tmp_path,
        *survivability_args(),
        "--mutation-lane",
        "full",
        "--first-slate",
        "4/6",
        "--reason",
        "mutation_killed=4/6 chaos_passed=1/1 excluded=0 low_risk=0",
    )

    assert result.returncode == 2
    assert "review-log: slate-findings:" in result.stderr
    assert not (tmp_path / ".review_log.jsonl").exists()


def test_survivability_round_one_with_survivors_logs_fail(tmp_path: Path) -> None:
    result = run(
        tmp_path,
        *survivability_args(**{"--verdict": "FAIL"}),
        "--mutation-lane",
        "full",
        "--first-slate",
        "4/6",
        "--reason",
        "mutation_killed=4/6 chaos_passed=1/1 excluded=0 low_risk=0",
        "--finding",
        "critical:weak-test:retry boundary >= to > survived in writer.py:88",
        "--finding",
        "critical:weak-test:dropped tag filter survived in store.py:31",
    )

    assert result.returncode == 0, result.stderr
    [entry] = read_log(tmp_path)
    assert entry["verdict"] == "FAIL"
    assert entry["first_slate"] == {"killed": 4, "total": 6}


def test_survivability_requires_mutation_lane(tmp_path: Path) -> None:
    result = run(tmp_path, *survivability_args(), "--first-slate", "5/5")

    assert result.returncode == 2
    assert "mutation-lane" in result.stderr


def test_survivability_requires_first_slate_unless_lane_skipped(tmp_path: Path) -> None:
    missing = run(tmp_path, *survivability_args(), "--mutation-lane", "full")
    skipped = run(tmp_path, *survivability_args(), "--mutation-lane", "skipped")

    assert missing.returncode == 2
    assert "first-slate" in missing.stderr
    assert skipped.returncode == 0, skipped.stderr
    [entry] = read_log(tmp_path)
    assert entry["mutation_lane"] == "skipped"
    assert "first_slate" not in entry


def test_first_slate_rejects_malformed_or_impossible_counts(tmp_path: Path) -> None:
    for bad in ("5", "6/5", "a/b", "3/³", "²/3"):
        result = run(tmp_path, *survivability_args(), "--mutation-lane", "full", "--first-slate", bad)
        assert result.returncode == 2, bad
        assert "first-slate" in result.stderr, bad


def test_lane_fields_are_rejected_outside_survivability(tmp_path: Path) -> None:
    result = run(tmp_path, *append_args(), "--mutation-lane", "full", "--first-slate", "5/5")

    assert result.returncode == 2
    assert "SURVIVABILITY" in result.stderr


def test_survivability_round_one_with_all_killed_passes(tmp_path: Path) -> None:
    result = run(
        tmp_path,
        *survivability_args(),
        "--mutation-lane",
        "full",
        "--first-slate",
        "5/5",
        "--reason",
        "mutation_killed=5/5 chaos_passed=1/1 excluded=0 low_risk=0",
    )

    assert result.returncode == 0, result.stderr
    [entry] = read_log(tmp_path)
    assert entry["verdict"] == "PASS"
    assert entry["first_slate"] == {"killed": 5, "total": 5}


NEW_SKILLS = ["defining-architecture", "planning-features", "specifying-features"]
NEW_PHASES = ["ARCH_REVIEW", "FEATURES_PLAN_REVIEW", "FEATURE_REVIEW"]


@pytest.mark.parametrize("skill", NEW_SKILLS)
def test_new_skills_are_accepted(tmp_path: Path, skill: str) -> None:
    result = run(tmp_path, *append_args(**{"--skill": skill, "--phase": "SPEC_REVIEW", "--independence": "self"}))
    assert result.returncode == 0, result.stderr
    assert read_log(tmp_path)[0]["skill"] == skill


@pytest.mark.parametrize("phase", NEW_PHASES)
def test_new_phases_accept_self(tmp_path: Path, phase: str) -> None:
    result = run(tmp_path, *append_args(**{"--phase": phase, "--independence": "self"}))
    assert result.returncode == 0, result.stderr
    assert read_log(tmp_path)[0]["phase"] == phase


@pytest.mark.parametrize("phase", NEW_PHASES)
def test_new_phases_reject_other_independence(tmp_path: Path, phase: str) -> None:
    result = run(tmp_path, *append_args(**{"--phase": phase, "--independence": "fresh-context"}))
    assert result.returncode == 2
    assert f"independence must be 'self' for {phase}" in result.stderr
    assert not (tmp_path / ".review_log.jsonl").exists()


def test_near_miss_phase_is_rejected(tmp_path: Path) -> None:
    result = run(tmp_path, *append_args(**{"--phase": "FEATURES_REVIEW", "--independence": "self"}))
    assert result.returncode == 2
    assert "phase" in result.stderr
    assert not (tmp_path / ".review_log.jsonl").exists()


@pytest.mark.parametrize("present", [True, False], ids=["present", "absent"])
def test_run_record_feature_is_optional(tmp_path: Path, present: bool) -> None:
    record = {**RUN_RECORD, "feature": "F-7"} if present else dict(RUN_RECORD)
    result = run(tmp_path, "run-record", "--from", "-", stdin=json.dumps(record))
    assert result.returncode == 0, result.stderr
    [written] = read_log(tmp_path, ".run_records.jsonl")
    if present:
        assert written["feature"] == "F-7"
    else:
        assert "feature" not in written


@pytest.mark.parametrize("value", [None, "", "  ", 7], ids=["null", "empty", "blank", "number"])
def test_run_record_rejects_bad_feature(tmp_path: Path, value: object) -> None:
    result = run(tmp_path, "run-record", "--from", "-", stdin=json.dumps({**RUN_RECORD, "feature": value}))
    assert result.returncode == 2
    assert "feature must be a non-empty string" in result.stderr
    assert not (tmp_path / ".run_records.jsonl").exists()


def load_cli():
    spec = importlib.util.spec_from_file_location("review_log_cli", CLI)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_schema_doc_matches_cli() -> None:
    cli = load_cli()
    doc = (CLI.parent.parent / "SKILL.md").read_text(encoding="utf-8")
    skills_text = doc.split("**`skill`:**", 1)[1].split("\n\n", 1)[0]
    phase_text = doc.split("**`phase`:**", 1)[1].split("**`independence`:**", 1)[0]
    record_text = doc.split("## Run record", 1)[1].split("**Run record `skill`:**", 1)[0]
    row = re.compile(r"^\| `([^`]+)` \|", re.M)
    assert set(re.findall(r"`([^`]+)`", skills_text)) == set(cli.SKILLS)
    assert set(row.findall(phase_text)) == set(cli.PHASES) | {cli.OWNER_APPROVAL}
    assert set(row.findall(record_text)) == set(cli.RUN_RECORD_FIELDS) | set(cli.PLAN_RUN_FIELDS) | set(cli.OPTIONAL_RUN_RECORD_FIELDS)
    friction_text = doc.split("**`friction[].kind`:**", 1)[1].split("\n## ", 1)[0]
    assert set(row.findall(friction_text)) == set(cli.FRICTION_KINDS)
    run_skills_text = doc.split("**Run record `skill`:**", 1)[1].split("\n\n", 1)[0]
    assert set(re.findall(r"`([^`]+)`", run_skills_text)) == set(cli.RUN_SKILLS) - set(cli.SKILLS)


def test_schema_doc_describes_usage_on_a_review_entry() -> None:  # #185 R17: this table isn't tied to the CLI
    doc = (CLI.parent.parent / "SKILL.md").read_text(encoding="utf-8")
    entry_table = doc.split("## Review entry schema", 1)[1].split("**`skill`:**", 1)[0]
    assert re.search(r"^\| `usage` \| set by CLI \|", entry_table, re.M)


def test_schema_doc_independence_matches_cli() -> None:
    cli = load_cli()
    doc = (CLI.parent.parent / "SKILL.md").read_text(encoding="utf-8")
    phase_text = doc.split("**`phase`:**", 1)[1].split("**`independence`:**", 1)[0]
    self_rows = set(re.findall(r"^\| `([^`]+)` \|[^|]*\| `self` \|$", phase_text, re.M))
    assert self_rows == set(cli.SELF_PHASES)


ARCH_KINDS = ["model-drift", "deps-defect", "unsourced"]


@pytest.mark.parametrize("kind", ARCH_KINDS)
def test_architecture_kinds_are_accepted_by_append(tmp_path: Path, kind: str) -> None:  # AC-15
    result = run(
        tmp_path,
        *append_args(**{"--verdict": "REJECTED"}),
        "--finding",
        f"important:{kind}:the dependency file lacks an import",
    )
    assert result.returncode == 0, result.stderr
    [entry] = read_log(tmp_path)
    assert entry["findings"] == [{"severity": "important", "kind": kind, "text": "the dependency file lacks an import"}]


@pytest.mark.parametrize("kind", ARCH_KINDS)
def test_architecture_kinds_are_accepted_by_run_record(tmp_path: Path, kind: str) -> None:  # AC-15
    record = {**RUN_RECORD, "reviews": {"INDEPENDENT_AUDIT": 1}, "findings": {"spec-audit": {kind: 2}}}
    result = run(tmp_path, "run-record", "--from", "-", stdin=json.dumps(record))
    assert result.returncode == 0, result.stderr
    [written] = read_log(tmp_path, ".run_records.jsonl")
    assert written["findings"] == {"spec-audit": {kind: 2}}


def test_near_miss_kind_is_refused(tmp_path: Path) -> None:  # AC-15: unknown kinds refused as before
    result = run(tmp_path, *append_args(**{"--verdict": "REJECTED"}), "--finding", "minor:deps:near miss")
    assert result.returncode == 2
    assert "kind" in result.stderr
    assert not (tmp_path / ".review_log.jsonl").exists()


def test_schema_doc_kinds_match_cli() -> None:
    cli = load_cli()
    doc = (CLI.parent.parent / "SKILL.md").read_text(encoding="utf-8")
    kind_text = doc.split("**`findings[].kind`:**", 1)[1].split("**Gate strings:**", 1)[0]
    assert set(re.findall(r"^\| `([^`]+)` \|", kind_text, re.M)) == set(cli.KINDS)


# --- #106: the self-check before code review has its own phase ---------------------------------

def test_code_self_review_is_a_self_phase(tmp_path: Path) -> None:
    args = append_args(**{"--skill": "reviewing-code", "--phase": "CODE_SELF_REVIEW", "--independence": "self",
                          "--verdict": "FAIL", "--risk-class": None,
                          "--reviewer-model": "claude-opus-5-5"}) + ["--finding", "minor:slip:debug print left in"]
    result = run(tmp_path, *args)
    assert result.returncode == 0, result.stderr
    [entry] = read_log(tmp_path)
    assert entry["phase"] == "CODE_SELF_REVIEW" and entry["independence"] == "self" and "risk_class" not in entry
    cli = load_cli()
    assert "CODE_SELF_REVIEW" in cli.SELF_PHASES and "CODE_SELF_REVIEW" in cli.LAYER_PHASES["self-review"]
    assert "CODE_SELF_REVIEW" not in cli.CLASSED_PHASES


def test_code_self_review_refuses_a_fresh_context_reviewer(tmp_path: Path) -> None:
    result = run(tmp_path, *append_args(**{"--skill": "reviewing-code", "--phase": "CODE_SELF_REVIEW"}))
    assert result.returncode == 2
    assert "independence must be 'self' for CODE_SELF_REVIEW" in result.stderr
    assert not (tmp_path / ".review_log.jsonl").exists()


def test_writing_skills_can_log_a_review(tmp_path: Path) -> None:
    result = run(tmp_path, *append_args(**{"--skill": "writing-skills", "--phase": "CODE_SELF_REVIEW",
                                           "--independence": "self", "--verdict": "PASS"}))
    assert result.returncode == 0, result.stderr
    assert read_log(tmp_path)[0]["skill"] == "writing-skills"


def test_a_self_check_finding_counts_in_the_self_review_layer(tmp_path: Path) -> None:
    record = {**RUN_RECORD, "reviews": {"CODE_SELF_REVIEW": 1, "CODE_REVIEW": 1},
              "findings": {"self-review": {"slip": 1}, "code-review": {"real-bug": 1}}}
    result = run(tmp_path, "run-record", "--from", "-", stdin=json.dumps(record))
    assert result.returncode == 0, result.stderr


def test_reviewing_code_logs_its_self_check_with_the_phase() -> None:
    text = Path("skills/reviewing-code/SKILL.md").read_text(encoding="utf-8")
    step = text.split("**1d. Self-check in a fork.**", 1)[1].split("**2.", 1)[0]
    assert "`resistance-engine:recording-runs`" in step
    assert "--phase CODE_SELF_REVIEW" in step and "--independence self" in step


MARKER = {"item_id": "all", "skill": "running-retrospectives", "triage": None, "reviews": {}, "findings": {},
          "tokens": {}, "friction": []}


def test_a_retrospective_marker_carries_its_cutoff(tmp_path: Path) -> None:
    entry = {**MARKER, "cutoff": {"runs": 12, "reviews": 0}}
    result = run(tmp_path, "run-record", "--from", "-", stdin=json.dumps(entry))
    assert result.returncode == 0, result.stderr
    assert read_log(tmp_path, ".run_records.jsonl")[0]["cutoff"] == {"runs": 12, "reviews": 0}
    assert "warning" not in result.stderr  # the warning is for a marker with no cutoff only


def test_a_marker_without_cutoff_is_written_with_a_warning(tmp_path: Path) -> None:
    result = run(tmp_path, "run-record", "--from", "-", stdin=json.dumps(MARKER))
    assert result.returncode == 0 and "cutoff" in result.stderr
    assert len(read_log(tmp_path, ".run_records.jsonl")) == 1
    assert "cutoff" not in run(tmp_path, "run-record", "--from", "-", stdin=json.dumps(RUN_RECORD)).stderr


@pytest.mark.skipif(not Path("/dev/full").exists(), reason="needs /dev/full")
def test_a_marker_whose_cutoff_warning_cannot_be_printed_does_not_look_failed(tmp_path: Path) -> None:
    with open("/dev/full", "w") as full:
        result = subprocess.run([sys.executable, str(CLI), "run-record", "--from", "-"], cwd=tmp_path, text=True,
                                input=json.dumps(MARKER), stdout=subprocess.PIPE, stderr=full)
    assert (result.returncode, len(read_log(tmp_path, ".run_records.jsonl"))) == (0, 1)


@pytest.mark.parametrize("entry", [{**RUN_RECORD, "cutoff": {"runs": 1, "reviews": 1}},
                                   {**MARKER, "item_id": "re-13", "cutoff": {"runs": 1, "reviews": 1}},
                                   {**RUN_RECORD, "item_id": "all", "cutoff": {"runs": 1, "reviews": 1}}])
def test_cutoff_is_refused_outside_a_retrospective_marker(tmp_path: Path, entry: dict) -> None:
    result = run(tmp_path, "run-record", "--from", "-", stdin=json.dumps(entry))
    assert result.returncode == 2 and "cutoff" in result.stderr
    assert not (tmp_path / ".run_records.jsonl").exists()


@pytest.mark.parametrize("cutoff", [{"runs": -1, "reviews": 0}, {"runs": 1}, {"runs": 1, "reviews": "2"},
                                    {"runs": 1, "reviews": 2, "extra": 3}, {"runs": True, "reviews": 0}, [1, 2]])
def test_cutoff_needs_two_non_negative_counts(tmp_path: Path, cutoff: object) -> None:
    result = run(tmp_path, "run-record", "--from", "-", stdin=json.dumps({**MARKER, "cutoff": cutoff}))
    assert result.returncode == 2 and "cutoff" in result.stderr


def test_mnc1_round_one_pass_needs_every_mutant_killed(tmp_path: Path) -> None:
    rejected = run(tmp_path, *survivability_args(), "--mutation-lane", "full", "--first-slate", "2/3")
    accepted = run(
        tmp_path,
        *survivability_args(),
        "--mutation-lane",
        "full",
        "--first-slate",
        "3/3",
        "--reason",
        "mutation_killed=3/3 chaos_passed=0/0 excluded=0 low_risk=0",
    )

    assert rejected.returncode == 2
    assert accepted.returncode == 0, accepted.stderr
    [entry] = read_log(tmp_path)
    assert entry["first_slate"] == {"killed": 3, "total": 3}


def test_mnc2_skipped_lane_rejects_a_slate(tmp_path: Path) -> None:
    result = run(tmp_path, *survivability_args(), "--mutation-lane", "skipped", "--first-slate", "3/3")

    assert result.returncode == 2
    assert "skipped" in result.stderr


def test_mnc3_round_one_fail_with_one_finding_per_survivor(tmp_path: Path) -> None:
    findings = [arg for n in range(3) for arg in ("--finding", f"critical:weak-test:guard {n} in writer.py:{n + 10}")]
    accepted = run(
        tmp_path,
        *survivability_args(**{"--verdict": "FAIL"}),
        "--mutation-lane",
        "full",
        "--first-slate",
        "0/3",
        "--reason",
        "mutation_killed=0/3 chaos_passed=0/0 excluded=0 low_risk=0",
        *findings,
    )
    rejected = run(
        tmp_path,
        *survivability_args(**{"--verdict": "FAIL"}),
        "--mutation-lane",
        "full",
        "--first-slate",
        "4/3",
        *findings,
    )

    assert accepted.returncode == 0, accepted.stderr
    assert rejected.returncode == 2
    assert "first-slate" in rejected.stderr


def test_mnc5_every_kind_is_accepted_on_an_audit(tmp_path: Path) -> None:
    kinds = (
        "missed-caller", "weak-test", "plan-hole", "spec-hole", "real-bug",
        "slip", "wording", "model-drift", "deps-defect", "unsourced",
    )
    findings = [arg for kind in kinds for arg in ("--finding", f"important:{kind}:example")]
    result = run(tmp_path, *append_args(**{"--verdict": "REJECTED"}), *findings)

    assert result.returncode == 0, result.stderr
    [entry] = read_log(tmp_path)
    assert [f["kind"] for f in entry["findings"]] == list(kinds)


def round_one(tmp_path: Path, verdict: str, slate: str, reason: str, *findings: str, lane: str = "full"):
    finding_args = [arg for finding in findings for arg in ("--finding", finding)]
    return run(
        tmp_path,
        *survivability_args(**{"--verdict": verdict}),
        "--mutation-lane",
        lane,
        "--first-slate",
        slate,
        "--reason",
        reason,
        *finding_args,
    )


def test_round_one_rejects_non_critical_weak_test(tmp_path: Path) -> None:
    for severity in ("important", "minor"):
        result = round_one(
            tmp_path,
            "PASS",
            "3/3",
            "mutation_killed=3/4 chaos_passed=0/0 excluded=0 low_risk=1",
            f"{severity}:weak-test:retry boundary in writer.py:88",
        )
        assert result.returncode == 2, severity
        assert "review-log: severity:" in result.stderr, severity

    seed_round_one(tmp_path)
    round_two = run(
        tmp_path,
        *survivability_args(**{"--round": "2"}),
        "--mutation-lane",
        "full",
        "--first-slate",
        "3/3",
        "--finding",
        "minor:weak-test:retry boundary in writer.py:88",
    )
    assert round_two.returncode == 0, round_two.stderr


def test_round_one_pass_with_a_failing_survivor_is_rejected(tmp_path: Path) -> None:
    result = round_one(
        tmp_path,
        "PASS",
        "3/3",
        "mutation_killed=3/3 chaos_passed=0/0 excluded=0 low_risk=0",
        "critical:weak-test:retry boundary in writer.py:88",
    )

    approved = round_one(
        tmp_path,
        "APPROVED",
        "3/3",
        "mutation_killed=3/3 chaos_passed=0/0 excluded=0 low_risk=0",
        "critical:weak-test:retry boundary in writer.py:88",
    )

    assert result.returncode == 2
    assert "review-log: pass-over-failure:" in result.stderr
    assert approved.returncode == 2
    assert "review-log: pass-over-failure:" in approved.stderr
    assert not (tmp_path / ".review_log.jsonl").exists()


def test_round_one_findings_must_match_the_slate(tmp_path: Path) -> None:
    reason = "mutation_killed=3/5 chaos_passed=1/1 excluded=0 low_risk=0"
    one = "critical:weak-test:retry boundary in writer.py:88"
    two = "critical:weak-test:dropped tag filter in store.py:31"
    chaos = "critical:real-bug:timeout leaves the lock held"

    too_few = round_one(tmp_path, "FAIL", "3/5", reason, one)
    too_many = round_one(tmp_path, "FAIL", "3/5", reason, one, two, "critical:weak-test:third in store.py:40")
    exact = round_one(tmp_path, "FAIL", "3/5", reason, one, two)
    with_chaos = round_one(tmp_path, "FAIL", "3/5", reason, one, two, chaos)

    assert too_few.returncode == 2
    assert "review-log: slate-findings:" in too_few.stderr
    assert too_many.returncode == 2
    assert "review-log: slate-findings:" in too_many.stderr
    assert exact.returncode == 0, exact.stderr
    assert with_chaos.returncode == 0, with_chaos.stderr
    assert len(read_log(tmp_path)) == 2


def test_skipped_lane_rejects_a_weak_test_finding(tmp_path: Path) -> None:
    result = run(
        tmp_path,
        *survivability_args(**{"--verdict": "FAIL"}),
        "--mutation-lane",
        "skipped",
        "--finding",
        "critical:weak-test:retry boundary in writer.py:88",
    )

    assert result.returncode == 2
    assert "review-log: slate-findings:" in result.stderr

    important = run(
        tmp_path,
        *survivability_args(**{"--verdict": "FAIL"}),
        "--mutation-lane",
        "skipped",
        "--finding",
        "important:weak-test:retry boundary in writer.py:88",
    )
    assert important.returncode == 2
    assert "review-log: severity:" in important.stderr


def test_empty_slate_fail_with_a_chaos_bug_is_accepted(tmp_path: Path) -> None:
    reason = "mutation_killed=0/2 chaos_passed=0/1 excluded=2 low_risk=0"
    accepted = round_one(tmp_path, "FAIL", "0/0", reason, "critical:real-bug:timeout leaves the lock held")
    weak = round_one(tmp_path, "FAIL", "0/0", reason, "critical:weak-test:retry boundary in writer.py:88")

    assert accepted.returncode == 0, accepted.stderr
    [entry] = read_log(tmp_path)
    assert entry["first_slate"] == {"killed": 0, "total": 0}
    assert weak.returncode == 2
    assert "review-log: slate-findings:" in weak.stderr


def test_empty_slate_pass_needs_a_reason(tmp_path: Path) -> None:
    counts = "mutation_killed=0/1 chaos_passed=1/1 excluded=0 low_risk=1"
    for bad in (counts, f"{counts} empty_slate=", f"{counts} empty_slate= nothing"):
        result = round_one(tmp_path, "PASS", "0/0", bad)
        assert result.returncode == 2, bad
        assert "review-log: empty-slate:" in result.stderr, bad

    approved = round_one(tmp_path, "APPROVED", "0/0", counts)
    assert approved.returncode == 2
    assert "review-log: empty-slate:" in approved.stderr

    full = round_one(tmp_path, "PASS", "0/0", f"{counts} empty_slate=only-log-wording-changed")
    uncovered = round_one(
        tmp_path,
        "PASS",
        "0/0",
        "empty_slate=nothing changed is mutable mutation_killed=0/0 chaos_passed=1/1 excluded=0 low_risk=0",
        lane="uncovered-only",
    )
    assert full.returncode == 0, full.stderr
    assert uncovered.returncode == 0, uncovered.stderr


def test_empty_slate_is_rejected_on_the_skipped_lane(tmp_path: Path) -> None:
    result = run(tmp_path, *survivability_args(), "--mutation-lane", "skipped", "--first-slate", "0/0")

    assert result.returncode == 2
    assert "skipped" in result.stderr


def test_reason_counts_must_add_up(tmp_path: Path) -> None:
    finding = "critical:weak-test:retry boundary in writer.py:88"
    good = round_one(tmp_path, "FAIL", "3/4", "mutation_killed=3/6 chaos_passed=0/0 excluded=1 low_risk=1", finding)
    for bad in (
        "mutation_killed=3/5 chaos_passed=0/0 excluded=1 low_risk=1",
        "mutation_killed=2/6 chaos_passed=0/0 excluded=1 low_risk=1",
        "mutation_killed=3/7 chaos_passed=0/0 excluded=1 low_risk=1",
        "mutation_killed=4/6 chaos_passed=0/0 excluded=1 low_risk=1",
    ):
        result = round_one(tmp_path, "FAIL", "3/4", bad, finding)
        assert result.returncode == 2, bad
        assert "review-log: reason-counts:" in result.stderr, bad

    assert good.returncode == 0, good.stderr


def test_reason_counts_are_each_given_once(tmp_path: Path) -> None:
    finding = "critical:weak-test:retry boundary in writer.py:88"
    for bad in (
        "mutation_killed=3/6 chaos_passed=0/0 excluded=1",
        "mutation_killed=3/6 excluded=1 low_risk=1 equivalent writer.py:9: excluded=1 in a comment",
        "mutation_killed=3/6 excluded=one low_risk=1",
        "mutation_killed=3/6 myexcluded=1 low_risk=1",
        "chaos_passed=0/0 excluded=1 low_risk=1",
    ):
        result = round_one(tmp_path, "FAIL", "3/4", bad, finding)
        assert result.returncode == 2, bad
        assert "review-log: reason-counts:" in result.stderr, bad


def test_reason_counts_apply_only_to_round_one_with_a_slate(tmp_path: Path) -> None:
    seed_round_one(tmp_path)
    round_two = run(
        tmp_path,
        *survivability_args(**{"--round": "2"}),
        "--mutation-lane",
        "full",
        "--first-slate",
        "3/4",
        "--reason",
        "FAIL -> hardened",
    )
    skipped = run(
        tmp_path,
        *survivability_args(),
        "--mutation-lane",
        "skipped",
        "--reason",
        "C1 and C2 covered every decision point",
    )

    assert round_two.returncode == 0, round_two.stderr
    assert skipped.returncode == 0, skipped.stderr


def test_reason_fields_need_a_boundary_on_each_side(tmp_path: Path) -> None:
    finding = "critical:weak-test:retry boundary in writer.py:88"
    for bad in (
        "mutation_killed=3/6x excluded=1 low_risk=1",
        "mutation_killed=3/6 excluded=1x low_risk=1",
        "mutation_killed=3/6 excluded=1 low_risk=1x",
        "premutation_killed=3/6 excluded=1 low_risk=1",
        "mutation_killed=3/6 excluded=1 mylow_risk=1",
    ):
        result = round_one(tmp_path, "FAIL", "3/4", bad, finding)
        assert result.returncode == 2, bad
        assert "review-log: reason-counts:" in result.stderr, bad


def test_empty_slate_reason_needs_a_boundary_before_it(tmp_path: Path) -> None:
    counts = "mutation_killed=0/1 chaos_passed=1/1 excluded=0 low_risk=1"
    result = round_one(tmp_path, "PASS", "0/0", f"{counts} not_empty_slate=yes")

    assert result.returncode == 2
    assert "review-log: empty-slate:" in result.stderr


def test_round_one_without_a_reason_is_rejected_with_its_token(tmp_path: Path) -> None:
    full = run(tmp_path, *survivability_args(), "--mutation-lane", "full", "--first-slate", "5/5")
    empty = run(tmp_path, *survivability_args(), "--mutation-lane", "full", "--first-slate", "0/0")

    assert full.returncode == 2
    assert "review-log: reason-counts:" in full.stderr
    assert empty.returncode == 2
    assert "review-log: empty-slate:" in empty.stderr


def test_round_one_reports_the_first_failing_check_in_the_spec_order(tmp_path: Path) -> None:
    no_counts = "nothing mutable changed"
    findings = round_one(tmp_path, "FAIL", "3/5", no_counts, "critical:weak-test:retry boundary in writer.py:88")
    empty = round_one(tmp_path, "PASS", "0/0", no_counts)

    assert findings.returncode == 2
    assert "review-log: slate-findings:" in findings.stderr
    assert empty.returncode == 2
    assert "review-log: empty-slate:" in empty.stderr


def test_round_two_on_the_skipped_lane_skips_the_round_one_checks(tmp_path: Path) -> None:
    seed_round_one(tmp_path)
    result = run(
        tmp_path,
        *survivability_args(**{"--round": "2", "--verdict": "FAIL"}),
        "--mutation-lane",
        "skipped",
        "--finding",
        "important:weak-test:retry boundary in writer.py:88",
    )

    assert result.returncode == 0, result.stderr


def seed_round_one(
    tmp_path: Path, item_id: str = "re-11", phase: str = "SURVIVABILITY", round_number: int = 1
) -> None:
    entry = {"item_id": item_id, "skill": "survivability", "phase": phase, "round": round_number, "verdict": "FAIL"}
    with (tmp_path / ".review_log.jsonl").open("a", encoding="utf-8") as log:
        log.write(json.dumps(entry) + "\n")


def test_a_later_survivability_round_needs_round_one_in_the_log(tmp_path: Path) -> None:
    later = [
        *survivability_args(**{"--round": "2"}),
        "--mutation-lane",
        "full",
        "--first-slate",
        "2/4",
        "--reason",
        "FAIL -> hardened",
    ]

    alone = run(tmp_path, *later)
    assert alone.returncode == 2
    assert "review-log: round-order:" in alone.stderr
    assert not (tmp_path / ".review_log.jsonl").exists()

    seed_round_one(tmp_path, item_id="another-item")
    other_item = run(tmp_path, *later)
    assert other_item.returncode == 2
    assert "review-log: round-order:" in other_item.stderr

    seed_round_one(tmp_path, phase="CODE_REVIEW")
    other_phase = run(tmp_path, *later)
    assert other_phase.returncode == 2
    assert "review-log: round-order:" in other_phase.stderr

    seed_round_one(tmp_path, round_number=2)
    only_round_two = run(tmp_path, *later)
    assert only_round_two.returncode == 2
    assert "review-log: round-order:" in only_round_two.stderr

    seed_round_one(tmp_path)
    after = run(tmp_path, *later)
    assert after.returncode == 0, after.stderr
    assert [entry["round"] for entry in read_log(tmp_path)] == [1, 1, 2, 1, 2]


def test_round_order_refuses_cleanly_on_a_log_that_is_not_utf8(tmp_path: Path) -> None:
    (tmp_path / ".review_log.jsonl").write_bytes(b"\xff\xfe not utf-8\n")

    result = run(
        tmp_path,
        *survivability_args(**{"--round": "2"}),
        "--mutation-lane",
        "skipped",
    )

    assert result.returncode == 2
    assert "review-log: round-order:" in result.stderr


def test_usage_names_the_round_order_rule() -> None:
    assert "SURVIVABILITY round 2+ needs the item's round 1 already in the log" in CLI.read_text(encoding="utf-8")



# #144 point 6 and point 9: the checkpoint's weak-test record and must-not-change ids.
def checkpoint_args(**overrides: str) -> list[str]:
    return append_args(**{"--skill": "executing-plans", "--phase": "CHECKPOINT_REVIEW", "--risk-class": None,
                          **overrides})


def test_checkpoint_records_faults_and_must_not_change_tests(tmp_path: Path) -> None:
    result = run(tmp_path, *checkpoint_args(),
                 "--fault", "src/a.py:12 retry limit | >= to > | caught | tests/test_a.py::test_stops_at_three",
                 "--fault", "src/a.py:20 empty tag | drop the filter | added | tests/test_a.py::test_empty_tag",
                 "--fault", "src/a.py:31 log text | reword | accepted | log wording, nothing reads it | really",
                 "--mnc-test", "tests/test_a.py::test_lists_all", "--mnc-change", "tests/test_a.py | renamed helper")
    assert result.returncode == 0, result.stderr
    [entry] = read_log(tmp_path)
    assert entry["faults"] == [
        {"point": "src/a.py:12 retry limit", "fault": ">= to >", "outcome": "caught",
         "by": "tests/test_a.py::test_stops_at_three"},
        {"point": "src/a.py:20 empty tag", "fault": "drop the filter", "outcome": "added",
         "by": "tests/test_a.py::test_empty_tag"},
        {"point": "src/a.py:31 log text", "fault": "reword", "outcome": "accepted",
         "by": "log wording, nothing reads it | really"},
    ]
    assert entry["mnc_tests"] == ["tests/test_a.py::test_lists_all"]
    assert entry["mnc_changes"] == [{"test": "tests/test_a.py", "reason": "renamed helper"}]


def test_a_fault_with_an_unspaced_pipe_stays_one_field(tmp_path: Path) -> None:
    # Code review #144: a mutation such as `a || b` holds pipes; only a pipe with spaces round it separates.
    result = run(tmp_path, *checkpoint_args(), "--fault", "src/a.py:3 guard | a && b to a || b | caught | t.py::test_g")
    assert result.returncode == 0, result.stderr
    assert read_log(tmp_path)[-1]["faults"][0]["fault"] == "a && b to a || b"


@pytest.mark.parametrize("fault", ["a | b | caught", "a | b | killed | t", " | b | caught | t", "a | b | accepted | "])
def test_checkpoint_refuses_a_malformed_fault(tmp_path: Path, fault: str) -> None:
    result = run(tmp_path, *checkpoint_args(), "--fault", fault)
    assert result.returncode == 2
    assert not (tmp_path / ".review_log.jsonl").exists()


@pytest.mark.parametrize("flag, value", [("--fault", "a | b | caught | t"), ("--mnc-test", "tests/t.py")])
def test_checkpoint_fields_are_refused_on_other_phases(tmp_path: Path, flag: str, value: str) -> None:
    result = run(tmp_path, *append_args(**{"--phase": "CODE_REVIEW", "--skill": "reviewing-code"}), flag, value)
    assert result.returncode == 2
    assert "only for phase CHECKPOINT_REVIEW" in result.stderr


def test_a_must_not_change_reason_needs_its_test_and_text(tmp_path: Path) -> None:
    ok = run(tmp_path, *append_args(**{"--phase": "CODE_REVIEW", "--skill": "reviewing-code"}),
             "--mnc-change", "tests/t.py::test_x | spec amended in D4")
    assert ok.returncode == 0, ok.stderr
    bad = run(tmp_path, *append_args(**{"--phase": "CODE_REVIEW", "--skill": "reviewing-code"}),
              "--mnc-change", "tests/t.py::test_x")
    assert bad.returncode == 2
    audit = run(tmp_path, *append_args(), "--mnc-change", "tests/t.py | x")
    assert audit.returncode == 2 and "CHECKPOINT_REVIEW and CODE_REVIEW" in audit.stderr


@pytest.mark.parametrize("round_", ["1", "2"])
def test_survivability_pass_refuses_any_critical_finding(tmp_path: Path, round_: str) -> None:
    # #161, merged into #144 point 6: a chaos-lane real bug under PASS was accepted.
    if round_ == "2":
        (tmp_path / ".review_log.jsonl").write_text(json.dumps(
            {"item_id": "re-11", "phase": "SURVIVABILITY", "round": 1}) + "\n", encoding="utf-8")
    result = run(tmp_path, *append_args(**{"--skill": "survivability", "--phase": "SURVIVABILITY", "--round": round_,
                                           "--verdict": "PASS", "--risk-class": None}),
                 "--mutation-lane", "skipped", "--finding", "critical:real-bug:timeout not handled")
    assert result.returncode == 2
    assert "review-log: pass-over-failure:" in result.stderr


# The session's tokens on each line (#185).

LINES = {"append": (append_args(), None, ".review_log.jsonl"),
         "run-record": (["run-record", "--from", "-"], json.dumps(RUN_RECORD), ".run_records.jsonl")}
both_commands = pytest.mark.parametrize("command", LINES)


def write(tmp_path: Path, command: str = "append", logs: Path | None = None) -> tuple[dict | None, list[str]]:
    """Write a line through the CLI; its `usage` and what stderr said. `logs` is the log folder, when it isn't the
    working directory."""
    args, stdin, log = LINES[command]
    result = run(tmp_path, *args, stdin=stdin)
    assert result.returncode == 0, result.stderr
    line = read_log(logs or tmp_path, log)[-1]
    assert json.loads(result.stdout) == line
    assert line.get("usage", "absent") is not None  # left out, never null
    return line.get("usage"), result.stderr.splitlines()


@pytest.fixture
def cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """The CLI as a module, for a fault that only a patch can cause. It writes to the same logs as `write`."""
    monkeypatch.chdir(tmp_path)
    return load_cli()


def append_in_process(cli) -> int | str:
    """The exit code of an append, or the error that would end it."""
    try:
        return cli.main(append_args())
    except Exception as error:
        return repr(error)


def test_an_audit_entry_carries_the_main_thread_and_its_auditor(tmp_path: Path, transcripts: Transcripts) -> None:
    """AC1"""
    transcripts.say(message("m1", 1))
    write(tmp_path)
    transcripts.say(message("m2", 2, (10, 20, 30, 40)), message("m3", 5, (1, 1, 1, 1)))
    transcripts.agent("a", "resistance-engine:auditor", message("s1", 3, (5, 6, 7, 8), "claude-sub"))

    assert write(tmp_path) == ({
        "session": SHORT_HASH, "from": at(1), "through": at(5), "main": {MODEL: counts(11, 21, 31, 41)},
        "subagents": [{"agent_type": "resistance-engine:auditor", "models": {"claude-sub": counts(5, 6, 7, 8)}}],
    }, [])


def test_a_run_record_carries_what_came_after_the_last_entry(tmp_path: Path, transcripts: Transcripts) -> None:
    transcripts.say(said("m1", 1, 1))
    write(tmp_path)
    transcripts.say(said("m2", 2, 2))
    usage, _ = write(tmp_path, "run-record")
    assert window(usage) == (at(1), at(2), 2)


def test_a_run_record_with_no_entry_carries_the_whole_run(tmp_path: Path, transcripts: Transcripts) -> None:
    """AC8"""
    transcripts.say(said("m1", 1, 1), said("m2", 2, 2))
    usage, _ = write(tmp_path, "run-record")
    assert window(usage) == (None, at(2), 3)


@both_commands
def test_a_session_without_a_transcript_warns_once(tmp_path: Path, transcripts: Transcripts, command: str) -> None:
    """AC4; MNC1 and MNC5 cover a call with no session."""
    transcripts.main.unlink()
    assert write(tmp_path, command) == (
        None, ["review-log: this session has no transcript; the line has no usage"])


@pytest.mark.parametrize("usage", [None, {"session": SHORT_HASH}], ids=["null", "object"])
def test_usage_is_refused_in_a_run_records_input(tmp_path: Path, transcripts: Transcripts, usage: object) -> None:
    """AC5"""
    transcripts.say(said("m1", 1, 1))
    result = run(tmp_path, "run-record", "--from", "-", stdin=json.dumps({**RUN_RECORD, "usage": usage}))
    assert (result.returncode, result.stderr) == (
        2, "review-log: usage: the CLI writes it from the session's transcript; leave it out\n")
    assert not (tmp_path / ".run_records.jsonl").exists()
    assert not transcripts.folder.exists()


def test_a_refused_entry_leaves_its_messages_to_the_next(tmp_path: Path, transcripts: Transcripts) -> None:
    transcripts.say(said("m1", 1, 1))
    refused = run(tmp_path, *survivability_args(**{"--round": "2"}), "--mutation-lane", "full", "--first-slate", "1/1")
    assert (refused.returncode, "round-order" in refused.stderr) == (2, True)
    assert not transcripts.folder.exists()
    assert window(write(tmp_path)[0]) == (None, at(1), 1)


def test_each_of_the_readers_warnings_is_printed_and_the_line_written(tmp_path: Path, transcripts: Transcripts) -> None:
    transcripts.say(said("m1", 1, 1), "{")
    transcripts.folder.mkdir()
    transcripts.cursor.write_text("{", encoding="utf-8")
    usage, warnings = write(tmp_path)
    assert window(usage) == (None, at(1), 1)
    assert warnings == ["review-log: the session's usage cursor is damaged; using the logs instead",
                        "review-log: 1 transcript line can't be read; usage leaves them out"]


def test_an_unreadable_line_is_warned_about_on_one_line_only(tmp_path: Path, transcripts: Transcripts) -> None:
    """The cursor notes it even though the line it was warned about on has no `usage`."""
    transcripts.say(said("m1", 1, 1))
    write(tmp_path)
    transcripts.say("{")
    assert write(tmp_path) == (
        None, ["review-log: no new message can be read (1 transcript line can't be read); the line has no usage"])
    usage, warnings = write(tmp_path)
    assert (window(usage), warnings) == ((at(1), at(1), 0), [])


@both_commands
def test_a_transcript_that_cannot_be_opened_costs_only_the_usage(
        tmp_path: Path, transcripts: Transcripts, command: str) -> None:
    """R2; and the next line covers the gap."""
    transcripts.say(said("m1", 1, 1))
    write(tmp_path)
    transcripts.say(said("m2", 2, 2))
    unreadable = transcripts.folder / "subagents" / "agent-x.jsonl"
    unreadable.mkdir(parents=True)

    usage, [warning] = write(tmp_path, command)
    assert usage is None
    assert re.fullmatch(r"review-log: the session's tokens can't be read \(.*agent-x\.jsonl.*\); "
                        "the line has no usage", warning)

    unreadable.rmdir()
    assert window(write(tmp_path)[0]) == (at(1), at(2), 2)


def test_a_file_in_the_session_folders_place_costs_only_the_cursor(tmp_path: Path, transcripts: Transcripts) -> None:
    transcripts.say(said("m1", 1, 1))
    transcripts.folder.write_text("", encoding="utf-8")
    usage, [damaged, unsaved] = write(tmp_path)
    assert window(usage) == (None, at(1), 1)
    assert "cursor is damaged" in damaged
    assert "the line is written, but the session's usage cursor isn't" in unsaved


@pytest.mark.parametrize("step", ["find_session", "read_usage"])
def test_an_unexpected_reader_error_costs_only_the_usage(
        tmp_path: Path, transcripts: Transcripts, cli, monkeypatch: pytest.MonkeyPatch, capsys, step: str) -> None:
    def fail(*_: object) -> None:
        raise KeyError("a transcript's text")

    transcripts.say(said("m1", 1, 1))
    monkeypatch.setattr(cli.session_usage, step, fail)
    assert append_in_process(cli) == 0
    [line] = read_log(tmp_path)
    assert "usage" not in line
    # The error's own text could quote the transcript.
    assert capsys.readouterr().err == (
        "review-log: the session's tokens can't be read (KeyError); the line has no usage\n")


@pytest.mark.parametrize("error", [PermissionError("no"), KeyError("no")], ids=["OSError", "unexpected"])
def test_a_failed_cursor_write_costs_one_warning(tmp_path: Path, transcripts: Transcripts, cli,
                                                 monkeypatch: pytest.MonkeyPatch, capsys, error: Exception) -> None:
    def fail(*_: object) -> None:
        raise error

    transcripts.say(said("m1", 1, 1))
    monkeypatch.setattr(cli.session_usage, "save_cursor", fail)
    assert append_in_process(cli) == 0
    assert window(read_log(tmp_path)[0]["usage"]) == (None, at(1), 1)
    assert re.fullmatch(r"review-log: the line is written, but the session's usage cursor isn't \(.+\)\n",
                        capsys.readouterr().err)
    assert window(write(tmp_path)[0]) == (at(1), at(1), 0)  # the logs show it was counted


def test_a_warning_that_cannot_be_printed_does_not_cost_the_line(
        tmp_path: Path, transcripts: Transcripts, cli, monkeypatch: pytest.MonkeyPatch) -> None:
    class Closed:
        def write(self, _: str) -> None:
            raise BrokenPipeError

    transcripts.main.unlink()
    monkeypatch.setattr(sys, "stderr", Closed())
    append_in_process(cli)
    assert (tmp_path / ".review_log.jsonl").exists()


def test_a_stdout_that_cannot_encode_the_line_does_not_fail_the_command(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PYTHONIOENCODING", "ascii")
    result = run(tmp_path, *append_args(), "--reason", "Approuvé")
    assert (result.returncode, result.stderr) == (0, "")
    assert [entry["reason"] for entry in (*read_log(tmp_path), json.loads(result.stdout))] == ["Approuvé"] * 2


@pytest.mark.skipif(not Path("/dev/full").exists(), reason="needs /dev/full")
def test_a_full_stderr_does_not_make_the_line_look_failed(tmp_path: Path, transcripts: Transcripts) -> None:
    transcripts.main.unlink()  # so there is a warning to print
    with open("/dev/full", "w") as full:
        result = subprocess.run([sys.executable, str(CLI), *append_args()], cwd=tmp_path, stdout=subprocess.PIPE,
                                stderr=full, text=True)
    assert (result.returncode, result.stdout.splitlines()) == (0, [json.dumps(read_log(tmp_path)[0])])


def test_a_closed_stderr_does_not_put_the_warning_on_stdout(tmp_path: Path, transcripts: Transcripts) -> None:
    transcripts.main.unlink()
    code = "import os, sys; os.close(2); os.execv(sys.executable, [sys.executable, *sys.argv[1:]])"
    result = subprocess.run([sys.executable, "-c", code, str(CLI), *append_args()], cwd=tmp_path,
                            stdout=subprocess.PIPE, text=True)
    assert (result.returncode, result.stdout.splitlines()) == (0, [json.dumps(read_log(tmp_path)[0])])


def test_a_closed_stdout_does_not_cost_the_line(tmp_path: Path) -> None:
    code = "import os, sys; os.close(1); os.execv(sys.executable, [sys.executable, *sys.argv[1:]])"
    result = subprocess.run([sys.executable, "-c", code, str(CLI), *append_args()], cwd=tmp_path,
                            stderr=subprocess.PIPE, text=True)
    assert (result.returncode, result.stderr) == (0, "")
    assert len(read_log(tmp_path)) == 1


def test_a_late_message_is_on_the_next_line(tmp_path: Path, transcripts: Transcripts) -> None:
    """AC19, through the CLI: the cursor knows the line as it was written, so it isn't taken to be behind."""
    transcripts.say(said("m1", 5, 1))
    assert run(tmp_path, *append_args(), "--reason", "Approuvé").returncode == 0
    transcripts.agent("a", "auditor", said("s1", 3, 2))
    assert window(write(tmp_path)[0]) == (at(5), at(5), 0, 2)


def test_a_failed_append_fails_the_command_and_counts_nothing(tmp_path: Path, transcripts: Transcripts) -> None:
    """R25"""
    transcripts.say(said("m1", 1, 1))
    result = run(tmp_path, *append_args(), "--log", str(tmp_path))
    assert result.returncode != 0
    assert "IsADirectoryError" in result.stderr
    assert not transcripts.cursor.exists()
    assert window(write(tmp_path)[0]) == (None, at(1), 1)


@pytest.mark.parametrize("first, second", [("append", "run-record"), ("run-record", "append")])
def test_a_line_in_another_log_reads_the_log_folders_two(
        tmp_path: Path, transcripts: Transcripts, first: str, second: str) -> None:
    """A3; from a subfolder, where the log folder is the checkout's root."""
    init(tmp_path)
    folder, given = tmp_path / "sub", tmp_path / "elsewhere" / "given.jsonl"
    folder.mkdir()
    given.parent.mkdir()
    transcripts.say(said("m1", 1, 1))
    args, stdin, _ = LINES[first]
    assert run(folder, *args, stdin=stdin).returncode == 0
    transcripts.cursor.unlink()
    transcripts.say(said("m2", 2, 2))

    args, stdin, log = LINES[second]
    result = run(folder, *args, "--log", str(given), stdin=stdin)

    assert (result.returncode, result.stderr) == (0, "")
    assert window(read_log(given.parent, given.name)[0]["usage"]) == (at(1), at(2), 2)
    result = run(folder, *args, stdin=stdin)
    assert window(read_log(tmp_path, log)[-1]["usage"]) == (at(2), at(2), 0)


class Lock:
    """The session's lock, as another process sees it."""

    def __init__(self, transcripts: Transcripts) -> None:
        self.fcntl = pytest.importorskip("fcntl")
        self.path = transcripts.folder / "resistance-engine-usage.lock"

    def take(self):
        self.path.parent.mkdir(exist_ok=True)
        lock = self.path.open("a")
        self.fcntl.flock(lock, self.fcntl.LOCK_EX | self.fcntl.LOCK_NB)
        return lock

    def is_held(self) -> bool:
        try:
            self.take().close()
        except BlockingIOError:
            return True
        return False


@pytest.fixture
def lock(transcripts: Transcripts) -> Lock:
    return Lock(transcripts)


def test_a_second_call_waits_for_the_first_and_shares_no_message_with_it(
        tmp_path: Path, transcripts: Transcripts, lock: Lock, request: pytest.FixtureRequest) -> None:
    """R4. The first call's log is a pipe, so its append blocks until the test reads it: it has read the transcript
    and not yet moved the cursor."""
    transcripts.say(said("m1", 1, 1))
    pipe = tmp_path / "pipe"
    os.mkfifo(pipe)
    popen = dict(cwd=tmp_path, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    first = subprocess.Popen([sys.executable, str(CLI), *append_args(), "--log", str(pipe)], **popen)
    request.addfinalizer(first.kill)  # a failed test would leave it blocked on the pipe for good
    deadline = time.monotonic() + 20
    while not lock.is_held():
        assert time.monotonic() < deadline, "the first call never took the lock"
        time.sleep(0.02)
    time.sleep(0.3)  # let it reach the append
    second = subprocess.Popen([sys.executable, str(CLI), *append_args()], **popen)
    request.addfinalizer(second.kill)
    time.sleep(0.7)
    assert not (tmp_path / ".review_log.jsonl").exists()

    line = json.loads(pipe.read_text(encoding="utf-8"))
    assert [(call.communicate(timeout=20)[1], call.returncode) for call in (first, second)] == [("", 0), ("", 0)]
    assert window(line["usage"]) == (None, at(1), 1)
    assert window(read_log(tmp_path)[0]["usage"]) == (at(1), at(1), 0)


@pytest.mark.parametrize("append_fails", [False, True], ids=["written", "append fails"])
def test_the_lock_is_held_from_the_reading_to_the_cursor(tmp_path: Path, transcripts: Transcripts, lock: Lock, cli,
                                                         monkeypatch: pytest.MonkeyPatch, append_fails: bool) -> None:
    transcripts.say(said("m1", 1, 1))
    held = []
    for owner, step in ((cli.session_usage, "read_usage"), (cli, "append_line"), (cli.session_usage, "record_line")):
        def probed(*args: object, step=step, call=getattr(owner, step)) -> object:
            held.append((step, lock.is_held()))
            if append_fails and step == "append_line":
                raise PermissionError("no")
            return call(*args)
        monkeypatch.setattr(owner, step, probed)

    if append_fails:
        with pytest.raises(PermissionError):
            cli.main(append_args())
    else:
        assert cli.main(append_args()) == 0

    steps = ["read_usage", "append_line"] + ["record_line"] * (not append_fails)
    assert held == [(step, True) for step in steps]
    assert not lock.is_held()


def test_a_stuck_lock_delays_the_line_by_two_seconds_and_no_more(
        tmp_path: Path, transcripts: Transcripts, lock: Lock) -> None:
    """R25"""
    transcripts.say(said("m1", 1, 1))
    stuck = lock.take()
    began = time.monotonic()
    usage, warnings = write(tmp_path)
    took = time.monotonic() - began
    stuck.close()
    assert (window(usage), warnings) == ((None, at(1), 1), [])
    assert 2 <= took < 8


@pytest.mark.parametrize("missing", ["module", "file", "support"])
def test_where_no_lock_can_be_had_the_line_goes_on_at_once(
        tmp_path: Path, transcripts: Transcripts, monkeypatch: pytest.MonkeyPatch, capsys, missing: str) -> None:
    """R4: on Windows, with a lock file that can't be opened, and on a file system without locks."""
    def refuse(*_: object) -> None:
        raise OSError(errno.ENOLCK, "No locks available")

    transcripts.say(said("m1", 1, 1))
    if missing == "module":
        monkeypatch.setitem(sys.modules, "fcntl", None)  # importing it now fails
    elif missing == "file":
        (transcripts.folder / "resistance-engine-usage.lock").mkdir(parents=True)
    else:
        monkeypatch.setattr(pytest.importorskip("fcntl"), "flock", refuse)
    monkeypatch.chdir(tmp_path)
    cli = load_cli()
    waits = []
    monkeypatch.setattr(cli.time, "sleep", waits.append)

    assert append_in_process(cli) == 0
    assert (waits, capsys.readouterr().err) == ([], "")
    assert window(read_log(tmp_path)[0]["usage"]) == (None, at(1), 1)


def test_a_worktree_that_shares_the_main_checkouts_logs_reads_those(tmp_path: Path, transcripts: Transcripts) -> None:
    """AC20 under `run_logs: main-checkout`: with no cursor, the lines in the main checkout's logs stand in for it."""
    main, linked = init(tmp_path / "main"), tmp_path / "linked"
    git(main, "worktree", "add", "-q", "-b", "other", str(linked))
    set_mode(linked, "main-checkout")
    transcripts.say(said("m1", 1, 1))
    write(linked, logs=main)
    transcripts.cursor.unlink()
    transcripts.say(said("m2", 2, 2))
    assert window(write(linked, logs=main)[0]) == (at(1), at(2), 2)


def test_a_line_written_without_the_lock_still_moves_the_cursor(
        tmp_path: Path, transcripts: Transcripts, cli, monkeypatch: pytest.MonkeyPatch) -> None:
    """R25 with AC19: the logs alone would lose the late message."""
    monkeypatch.setattr(cli, "take_lock", lambda _: None)
    transcripts.say(said("m1", 5, 1))
    assert append_in_process(cli) == 0
    transcripts.agent("a", "auditor", said("s1", 3, 2))
    assert window(write(tmp_path)[0]) == (at(5), at(5), 0, 2)


def test_a_failed_append_without_the_lock_fails_the_command_and_counts_nothing(
        tmp_path: Path, transcripts: Transcripts, lock: Lock) -> None:
    transcripts.say(said("m1", 1, 1))
    stuck = lock.take()
    result = run(tmp_path, *append_args(), "--log", str(tmp_path))
    stuck.close()
    assert (result.returncode != 0, "IsADirectoryError" in result.stderr) == (True, True)
    assert not transcripts.cursor.exists()


def test_a_failed_cursor_write_keeps_the_readers_warning(
        tmp_path: Path, transcripts: Transcripts, cli, monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    def fail(*_: object) -> None:
        raise PermissionError("no")

    transcripts.say(said("m1", 1, 1), "{")
    monkeypatch.setattr(cli.session_usage, "save_cursor", fail)
    assert append_in_process(cli) == 0
    assert capsys.readouterr().err.splitlines() == [
        "review-log: 1 transcript line can't be read; usage leaves them out",
        "review-log: the line is written, but the session's usage cursor isn't (no)"]


@pytest.mark.parametrize("first_line", [True, False])
def test_a_session_folder_that_cannot_be_made_costs_only_the_cursor(
        tmp_path: Path, transcripts: Transcripts, cli, monkeypatch: pytest.MonkeyPatch, capsys, first_line) -> None:
    """AR10: the logs stand in for a cursor that can never be written."""
    def refuse(*_: object, **__: object) -> None:
        raise PermissionError("no")

    transcripts.say(said("m1", 1, 1))
    monkeypatch.setattr(cli.session_usage.Session, "make_folder", refuse)
    assert append_in_process(cli) == 0
    if not first_line:
        transcripts.say(said("m2", 2, 2))
        assert append_in_process(cli) == 0
    assert len(capsys.readouterr().err.splitlines()) == (1 if first_line else 2)
    assert window(read_log(tmp_path)[-1]["usage"]) == ((None, at(1), 1) if first_line else (at(1), at(2), 2))


def test_the_docs_say_what_usage_is_not() -> None:
    """#185 R5, AR6, R8"""
    doc = (CLI.parent.parent / "SKILL.md").read_text(encoding="utf-8")
    section = " ".join(doc.split("## Token usage\n", 1)[-1].split("\n## ", 1)[0].split())
    for rule in ("A run's cost is the sum of its lines in both logs", "The figures are a lower bound",
                 "means the tokens are unknown, not zero"):
        assert rule in section
