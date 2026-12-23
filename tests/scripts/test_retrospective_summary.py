"""running-retrospectives' summary.py: the marker and summary block of a change report (#80, D4, D5)."""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SUMMARY = REPO / "skills" / "running-retrospectives" / "scripts" / "summary.py"
REVIEW_LOG = REPO / "skills" / "recording-runs" / "scripts" / "review-log.py"
A = "a" * 40
B = "b" * 40


def block(**fields: object) -> dict:
    base = {"version": 1, "change": A, "items": ["80-x"], "runs": 1, "friction": {"rejection": 1},
            "classes": {"procedural": 1}, "missed": [], "lens_gaps": []}
    base.update(fields)
    return base


def report(data: object, change: str = A, marker: bool = True, raw: str | None = None) -> str:
    body = raw if raw is not None else json.dumps(data, indent=2)
    head = f"<!-- resistance-engine:retrospective change={change} -->\n" if marker else ""
    return (f"{head}# Retrospective\n\nOne rejection at code review.\n\n"
            f"<!-- resistance-engine:retrospective-summary\n{body}\n-->\n")


def run(text: str, tmp_path: Path, via_stdin: bool = False) -> subprocess.CompletedProcess[str]:
    if via_stdin:
        return subprocess.run([sys.executable, str(SUMMARY), "-"], input=text, capture_output=True, text=True,
                              encoding="utf-8")
    path = tmp_path / "retro.md"
    path.write_text(text, encoding="utf-8")
    return subprocess.run([sys.executable, str(SUMMARY), str(path)], capture_output=True, text=True, encoding="utf-8")


@pytest.mark.parametrize("via_stdin", [False, True])
def test_a_valid_report_prints_its_block(tmp_path: Path, via_stdin: bool) -> None:
    result = run(report(block()), tmp_path, via_stdin)
    assert result.returncode == 0, result.stdout + result.stderr
    assert json.loads(result.stdout) == block()


def test_a_zero_count_report_is_accepted(tmp_path: Path) -> None:
    empty = block(items=[], runs=0, friction={}, classes={}, missed=[], lens_gaps=[])
    result = run(report(empty), tmp_path)
    assert result.returncode == 0, result.stdout
    assert json.loads(result.stdout)["runs"] == 0


def test_a_range_change_is_accepted(tmp_path: Path) -> None:
    pair = f"{A}...{B}"
    assert run(report(block(change=pair), change=pair), tmp_path).returncode == 0


@pytest.mark.parametrize("fields", [
    {"friction": {"rejection": 1, "other": 2}},
    {"friction": {"missed-hand-back": 1}},
    {"missed": [{"kind": "missed-caller", "caught_by": "code-review", "missed_by": "plan-review"}]},
    {"missed": [{"kind": "real-bug", "caught_by": "spec-audit", "missed_by": None}]},
    {"lens_gaps": [{"lens": "data-integrity", "question": "What happens to lines a union merge reorders?"}]},
    {"change": "c" * 64},
], ids=["other friction", "missed hand-back (#63)", "missed", "missed_by null", "lens gap", "sha256"])
def test_accepted_shapes(tmp_path: Path, fields: dict) -> None:
    change = fields.get("change", A)
    result = run(report(block(**fields), change=change), tmp_path)
    assert result.returncode == 0, result.stdout


@pytest.mark.parametrize(("text", "needle"), [
    (report(block(), marker=False), "marker"),
    (report(None, raw="{not json"), "JSON"),
    (report(block(classes={"cosmic": 1})), "cosmic"),
    (report(block(missed=[{"kind": "real-bug", "caught_by": "deploy", "missed_by": None}])), "deploy"),
    (report(block(lens_gaps=[{"lens": "security", "question": "No question mark"}])), "?"),
    (report(block(lens_gaps=[{"lens": "Security", "question": "Why?"}])), "Security"),
    (report(block(lens_gaps=[{"lens": "security", "question": "x" * 200 + "?"}])), "200"),
    (report(block(extra=1)), "extra"),
    (report(block(items=["has space"])), "has space"),
    (report(block(items=["a<b"])), "<"),
    (report(block(missed=[{"kind": "slip", "caught_by": "plan-review", "missed_by": "code-review"}])),
     "missed_by"),
    (report(block(change=B)), "marker"),
    (report(block(friction={"weather": 1})), "weather"),
    (report(block(lens_gaps=[{"lens": "security", "question": "Does --> close it?"}])), "-->"),
    (report(block(version=2)), "version"),
    (report(block(runs=-1)), "runs"),
    (report(block(change="HEAD"), change="HEAD"), "change"),
    (report(block(missed=[{"kind": "typo", "caught_by": "code-review", "missed_by": None}])), "typo"),
    (report(block(items=["a--b"])), "--"),
    (report(block(version=True)), "version"),
    (report(block(friction={"rejection": True})), "rejection"),
    (report(None, raw='{"version": 1, "version": 1}'), "duplicate"),
], ids=["no marker", "not json", "class", "layer", "question mark", "lens name", "question length",
        "unknown key", "item space", "item angle", "missed order", "change mismatch", "friction kind",
        "comment close", "version", "negative runs", "change not hex", "finding kind", "item dashes",
        "bool version", "bool count", "duplicate key"])
def test_rejected_reports_name_the_problem(tmp_path: Path, text: str, needle: str) -> None:
    result = run(text, tmp_path)
    assert result.returncode == 2
    assert needle in result.stdout + result.stderr


def test_two_blocks_are_rejected(tmp_path: Path) -> None:
    text = report(block()) + "\n<!-- resistance-engine:retrospective-summary\n{}\n-->\n"
    result = run(text, tmp_path)
    assert result.returncode == 2
    assert "one summary block" in result.stdout + result.stderr


def test_a_missing_file_exits_2(tmp_path: Path) -> None:
    result = subprocess.run([sys.executable, str(SUMMARY), str(tmp_path / "none.md")], capture_output=True, text=True)
    assert result.returncode == 2
    assert "cannot read" in result.stdout + result.stderr


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_its_kinds_and_layers_match_review_log() -> None:
    summary, review_log = load(SUMMARY, "summary_80"), load(REVIEW_LOG, "review_log_80")
    assert set(summary.FRICTION_KINDS) == set(review_log.FRICTION_KINDS) | {"other"}
    assert tuple(summary.LAYERS) == tuple(review_log.LAYERS)
    assert set(summary.KINDS) == set(review_log.KINDS)


@pytest.mark.parametrize(("fields", "needle"), [
    ({"lens_gaps": [{"lens": "security", "question": "Can a -- in a question break the block?"}]}, "--"),
    ({"missed": [{"kind": "slip", "caught_by": "code-review", "missed_by": "code-review"}]}, "missed_by"),
    ({"change": A + "z"}, "change"),
], ids=["dashes only", "missed_by equals caught_by", "change trailing junk"])
def test_rejected_blocks_the_other_checks_miss(tmp_path: Path, fields: dict, needle: str) -> None:
    result = run(report(block(**fields), change=fields.get("change", A)), tmp_path)
    assert result.returncode == 2, result.stdout
    assert needle in result.stdout + result.stderr


@pytest.mark.parametrize(("fields", "needle"), [
    ({"items": ["x\n"]}, "is not an item id"),
    ({"lens_gaps": [{"lens": "ab\n", "question": "Why?"}]}, "is not a lowercase lens name"),
    ({"lens_gaps": [{"lens": "security", "question": "Is ‮ reversed?"}]}, "control character"),
    ({"lens_gaps": [{"lens": "security", "question": "Is a​hidden?"}]}, "control character"),
    ({"lens_gaps": [{"lens": "security", "question": "Is a‏mark?"}]}, "control character"),
    ({"lens_gaps": [{"lens": "security", "question": "Is a\x85C1?"}]}, "control character"),
], ids=["item newline", "lens newline", "bidi override", "zero width", "directional mark", "C1 control"])
def test_trailing_newlines_and_control_characters_are_rejected(tmp_path: Path, fields: dict, needle: str) -> None:
    result = run(report(block(**fields)), tmp_path)
    assert result.returncode == 2, result.stdout
    assert needle in result.stdout + result.stderr


def test_a_raw_line_separator_in_a_question_is_accepted(tmp_path: Path) -> None:
    gaps = [{"lens": "security", "question": "Does a   split the block?"}]
    text = report(None, raw=json.dumps(block(lens_gaps=gaps), indent=2, ensure_ascii=False))
    assert " " in text
    result = run(text, tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr
    assert json.loads(result.stdout)["lens_gaps"] == gaps


def test_a_missing_key_is_named(tmp_path: Path) -> None:
    data = block()
    del data["lens_gaps"]
    result = run(report(data), tmp_path)
    assert result.returncode == 2
    assert "lens_gaps: missing key" in result.stdout + result.stderr


def test_a_question_of_exactly_200_characters_is_accepted(tmp_path: Path) -> None:
    gaps = [{"lens": "security", "question": "x" * 199 + "?"}]
    assert run(report(block(lens_gaps=gaps)), tmp_path).returncode == 0
