"""The spec audit pair's trial is measured from the log (#162 D11, Task 8).

A pair's entry names both models (`--reviewer-model opus+sonnet`) and each finding the models that raised it,
so `gather.py` can count overlap and the blocking findings each model alone raised.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
from log_support import isolated  # noqa: F401 (autouse)

CLI = Path("skills/recording-runs/scripts/review-log.py").resolve()
GATHER = Path("skills/running-retrospectives/scripts/gather.py").resolve()


def append(tmp_path: Path, *findings: str, model: str = "opus+sonnet", phase: str = "INDEPENDENT_AUDIT",
           round_: str = "1", verdict: str = "REJECTED", item: str = "s") -> subprocess.CompletedProcess[str]:
    args = ["append", "--item-id", item, "--skill", "specifying-work-items", "--phase", phase, "--round", round_,
            "--verdict", verdict, "--orchestrator", "opus", "--reviewer-model", model,
            "--independence", "fresh-context", "--risk-class", "high"]
    for finding in findings:
        args += ["--finding", finding]
    return subprocess.run([sys.executable, str(CLI), *args], cwd=tmp_path, capture_output=True, text=True,
                          encoding="utf-8")


def log(tmp_path: Path) -> list[dict]:
    return [json.loads(line) for line in (tmp_path / ".review_log.jsonl").read_text(encoding="utf-8").splitlines()]


def test_a_pair_entry_records_who_raised_each_finding(tmp_path: Path) -> None:
    result = append(tmp_path, "important:spec-hole:opus:a gap: with a colon", "critical:spec-hole:sonnet+opus:both",
                    "minor:slip:sonnet:wording")
    assert result.returncode == 0, result.stderr
    [entry] = log(tmp_path)
    assert entry["reviewer_model"] == "opus+sonnet"
    assert entry["pair"] == ["opus", "sonnet"]
    assert entry["findings"] == [
        {"severity": "important", "kind": "spec-hole", "text": "a gap: with a colon", "raised_by": ["opus"]},
        {"severity": "critical", "kind": "spec-hole", "text": "both", "raised_by": ["opus", "sonnet"]},
        {"severity": "minor", "kind": "slip", "text": "wording", "raised_by": ["sonnet"]},
    ]


@pytest.mark.parametrize(("finding", "model", "message"), [
    ("important:spec-hole:a gap", "opus+sonnet", "raised-by"),          # no models named
    ("important:spec-hole:haiku:a gap", "opus+sonnet", "raised-by"),    # a model outside the pair
    ("important:spec-hole:opus+opus:a gap", "opus+sonnet", "raised-by"),
    ("important:spec-hole:opus:", "opus+sonnet", "finding text"),
    ("important:spec-hole:opus:a gap", "opus+opus", "pair"),            # one model twice is no pair
    ("important:spec-hole:opus:a gap", "opus+sonnet+haiku", "pair"),
    ("important:spec-hole:opus:a gap", "opus+", "pair"),
    ("important:spec-hole:opus:a gap", " opus+sonnet", "pair"),          # G5 F8: whitespace in a model name
    ("important:spec-hole:opus:a gap", "opus+ sonnet", "pair"),
    ("important:spec-hole:opus :a gap", "opus+sonnet", "raised-by"),
    ("important:spec-hole:opus:a gap", "claude-opus-5-5+claude-sonnet-5-5", "aliases"),  # code review: ids split counts
    ("important:spec-hole:Opus:a gap", "Opus+Sonnet", "aliases"),
    ("important:spec-hole:opus:a gap", "opus+both", "aliases"),                          # collides with the "both" key
])
def test_a_pair_entry_without_valid_models_is_refused(tmp_path: Path, finding: str, model: str, message: str) -> None:
    result = append(tmp_path, finding, model=model)
    assert result.returncode == 2
    assert message in result.stderr
    assert not (tmp_path / ".review_log.jsonl").exists()


def test_only_an_independent_audit_can_be_a_pair(tmp_path: Path) -> None:
    result = append(tmp_path, "important:real-bug:opus:x", model="opus+sonnet", phase="CODE_REVIEW")
    assert result.returncode == 2 and "pair" in result.stderr


def test_a_single_auditor_entry_is_unchanged(tmp_path: Path) -> None:
    assert append(tmp_path, "important:spec-hole:opus:x", model="opus").returncode == 0
    [entry] = log(tmp_path)
    assert "pair" not in entry
    assert entry["findings"] == [{"severity": "important", "kind": "spec-hole", "text": "opus:x"}]


def gather(tmp_path: Path) -> dict:
    result = subprocess.run([sys.executable, str(GATHER)], cwd=tmp_path, capture_output=True, text=True,
                            encoding="utf-8")
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def test_gather_counts_the_pairs_audits_overlap_and_unique_blocking_findings(tmp_path: Path) -> None:
    assert append(tmp_path, "important:spec-hole:opus:a", "critical:spec-hole:opus+sonnet:b",
                  "minor:slip:sonnet:c", item="s1").returncode == 0
    assert append(tmp_path, "important:spec-hole:sonnet:d", "important:spec-hole:sonnet:e",
                  item="s2").returncode == 0
    # A confirmation is not a new audit, and a single-auditor entry is not the pair's.
    assert append(tmp_path, "important:spec-hole:sonnet:d", round_="2", item="s2").returncode == 0
    assert append(tmp_path, "important:spec-hole:x", model="opus", item="s3").returncode == 0
    assert append(tmp_path, model="opus+sonnet", verdict="APPROVED", item="s4").returncode == 0
    assert gather(tmp_path)["counts"]["audit_pair"] == {
        "opus+sonnet": {"audits": 3, "blocking": {"opus": 1, "sonnet": 2, "both": 1}},
    }


def test_gather_skips_raised_by_outside_the_pair(tmp_path: Path) -> None:
    # G5: a hand-edited log naming another model is not counted as "both" or as either model's.
    entry = {"ts": "2026-12-01T00:00:00Z", "item_id": "s", "skill": "specifying-work-items",
             "phase": "INDEPENDENT_AUDIT", "round": 1, "verdict": "REJECTED", "orchestrator": "opus",
             "reviewer_model": "opus+sonnet", "independence": "fresh-context", "risk_class": "high",
             "pair": ["opus", "sonnet"],
             "findings": [{"severity": "important", "kind": "spec-hole", "text": "a", "raised_by": ["opus", "haiku"]},
                          {"severity": "important", "kind": "spec-hole", "text": "b", "raised_by": ["haiku"]},
                          {"severity": "important", "kind": "spec-hole", "text": "c", "raised_by": "opus"},
                          {"severity": "critical", "kind": "spec-hole", "text": "d", "raised_by": ["sonnet", "opus"]}]}
    (tmp_path / ".review_log.jsonl").write_text(json.dumps(entry) + "\n", encoding="utf-8")
    assert gather(tmp_path)["counts"]["audit_pair"] == {
        "opus+sonnet": {"audits": 1, "blocking": {"opus": 0, "sonnet": 0, "both": 1}},
    }


def test_gather_counts_only_well_formed_first_round_pair_audits(tmp_path: Path) -> None:
    # Survivability M5 and chaos C1: hand-edited entries the CLI would refuse are not counted.
    base = {"ts": "2026-12-01T00:00:00Z", "item_id": "s", "skill": "specifying-work-items", "round": 1,
            "verdict": "REJECTED", "orchestrator": "opus", "reviewer_model": "opus+sonnet",
            "independence": "fresh-context", "risk_class": "high",
            "findings": [{"severity": "important", "kind": "spec-hole", "text": "a", "raised_by": ["opus"]}]}
    rows = [{**base, "phase": "CHECKPOINT_REVIEW", "pair": ["opus", "sonnet"]},
            {**base, "phase": "INDEPENDENT_AUDIT", "pair": ["opus", None]},
            {**base, "phase": "INDEPENDENT_AUDIT", "pair": ["opus", "opus"]},
            {**base, "phase": "INDEPENDENT_AUDIT", "pair": {"opus": 1, "sonnet": 2}}]
    (tmp_path / ".review_log.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    assert gather(tmp_path)["counts"]["audit_pair"] == {}


def test_gather_leaves_amendment_audits_out_of_the_trial(tmp_path: Path) -> None:
    # Code review, Task 8: an amendment's scoped audit is not one of the trial's ten.
    base = {"ts": "2026-12-01T00:00:00Z", "item_id": "s", "skill": "specifying-work-items",
            "phase": "INDEPENDENT_AUDIT", "round": 1, "verdict": "REJECTED", "orchestrator": "opus",
            "reviewer_model": "opus+sonnet", "independence": "fresh-context", "risk_class": "high",
            "pair": ["opus", "sonnet"],
            "findings": [{"severity": "important", "kind": "spec-hole", "text": "a", "raised_by": ["sonnet"]}]}
    rows = [base, {**base, "reason": "amendment D4"}, {**base, "reason": "rise to High"}]
    (tmp_path / ".review_log.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    assert gather(tmp_path)["counts"]["audit_pair"] == {
        "opus+sonnet": {"audits": 2, "blocking": {"opus": 0, "sonnet": 2, "both": 0}},
    }


def test_gather_leaves_the_pair_out_when_none_ran(tmp_path: Path) -> None:
    assert append(tmp_path, "important:spec-hole:x", model="opus").returncode == 0
    assert gather(tmp_path)["counts"]["audit_pair"] == {}


def test_the_skills_document_the_pair_entry() -> None:
    recording = " ".join(Path("skills/recording-runs/SKILL.md").read_text(encoding="utf-8").split())
    assert ("An `INDEPENDENT_AUDIT` by a pair names both models, `--reviewer-model opus+sonnet`, and each finding "
            "the models that raised it: `<severity>:<kind>:<models>:<text>`") in recording
    assert "The entry then carries `pair`, and each finding `raised_by`." in recording  # G5 T14
    retro = " ".join(Path("skills/running-retrospectives/SKILL.md").read_text(encoding="utf-8").split())
    assert "the spec audit pair's audits and the blocking findings each model alone raised (#162 trial)" in retro
