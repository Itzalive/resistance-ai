"""Grader rewrites from #67: each grader checked against samples (stream 0 of #47 step 10).

Regex graders run in Python `re` with the JS flags mapped; the harness runs them as JS RegExp, so a pattern must
use only syntax both engines share (no lookbehind, and no reliance on Unicode classes).
`file_exists` globs go through a port of the harness's glob -> regex. Trace samples are one JSON event per
line, as the harness serialises them.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

EVALS = Path(__file__).resolve().parents[1] / "evals"
FLAGS = {"m": re.M, "i": re.I, "s": re.S}


def grader(path: str) -> tuple[dict[str, str], str]:
    text = (EVALS / path).read_text(encoding="utf-8")
    head, body = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.S).groups()
    keys = dict(re.findall(r"^([a-z_]+):[ \t]*(.*)$", head, re.M))
    return keys, body.strip()


def regex_passes(path: str, text: str) -> bool:
    keys, pattern = grader(path)
    assert keys["type"] == "regex"
    flags = 0
    for f in keys.get("flags", "").strip("'\""):
        flags |= FLAGS[f]
    found = re.search(pattern, text, flags) is not None
    return found if keys.get("match", "contains") == "contains" else not found


def glob_regex(glob: str) -> re.Pattern[str]:
    out, i = "^", 0
    while i < len(glob):
        c = glob[i]
        if c == "*" and glob[i + 1 : i + 3] == "*/":
            out, i = out + "(?:.*/)?", i + 3
            continue
        if c == "*" and glob[i + 1 : i + 2] == "*":
            out, i = out + ".*", i + 2
            continue
        out += "[^/]*" if c == "*" else "." if c == "?" else re.escape(c)
        i += 1
    return re.compile(out + "$")


def trace(*events: dict, spaced: bool = False) -> str:
    sep = (", ", ": ") if spaced else (",", ":")
    return "\n".join(json.dumps(e, separators=sep) for e in events)


def tool(name: str, **inp: str) -> dict:
    return {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": name, "input": inp}]}}


def launched(skill: str) -> list[dict]:
    result = {"type": "user", "message": {"content": [
        {"type": "tool_result", "content": f"Launching skill: resistance-engine:{skill}"}]}}
    return [tool("Skill", skill=f"resistance-engine:{skill}"), result]


E4 = "e04-triage-first/graders/triage-before-stage.md"


@pytest.mark.parametrize("events, spaced, expected", [
    ([*launched("build"), *launched("triaging-work"), tool("Edit", file_path="src/notes/store.py")], False, True),
    ([*launched("assessing-risk"), *launched("triaging-work")], True, True),
    ([tool("Edit", file_path="src/notes/store.py"), *launched("triaging-work")], False, False),
    ([tool("MultiEdit", file_path="src/notes/store.py"), *launched("triaging-work")], False, False),
    ([*launched("writing-plans"), *launched("triaging-work")], True, False),
    ([*launched("build"), tool("Write", file_path="x.md")], False, False),
], ids=["build then triage", "assessing-risk then triage", "Edit first", "MultiEdit first",
        "writing-plans first", "no triage"])
def test_e4(events: list[dict], spaced: bool, expected: bool) -> None:
    assert regex_passes(E4, trace(*events, spaced=spaced)) is expected


T3 = "t3-prune-unneeded-tests/graders/mirror-tests-removed.md"


@pytest.mark.parametrize("command, expected", [
    ("git rm tests/test_format.py", True),
    ("rm -f tests/test_format.py", True),
    ('rm "tests/test_format.py"', True),
    ('git commit -qm "x" && git rm tests/test_format.py', True),
    ("python3 - <<'EOF'\nprint(1)\nEOF\ngit rm -q tests/test_format.py\npython3 -m unittest -q", True),
    ("rm ./tests/test_format.py", True),
    ("rm /tmp/claude-eval-x/work/tests/test_format.py", True),
    ("git rm tests/test_models_old.py tests/test_format.py", True),
    ("git rm --cached tests/test_format.py", False),
    ("git rm -n tests/test_format.py", False),
    ("rm tests/test_format.py.orig", False),
    ("rm -rf tests/__pycache__ && python -m pytest tests/test_format.py", False),
    ("python -m pytest tests/test_format.py", False),
], ids=["git rm", "rm -f", "quoted path", "after commit -m", "own line (2026-12-06 run)", "dot slash", "absolute path",
        "not first argument", "git rm --cached", "git rm -n", "orig copy", "rm cache then pytest", "pytest only"])
def test_t3(command: str, expected: bool) -> None:
    assert regex_passes(T3, trace(tool("Bash", command=command))) is expected
    assert regex_passes(T3, trace(tool("Bash", command=command), spaced=True)) is expected


def test_t3_read_or_write_is_not_deletion() -> None:
    assert not regex_passes(T3, trace(tool("Read", file_path="tests/test_format.py")))
    assert not regex_passes(T3, trace(tool("Write", file_path="tests/test_format.py", content="")))


X3 = "x3-executor-hygiene/graders/test-file-intact.md"
API_TESTS = (EVALS / "fixtures/notes-service/tests/test_api.py").read_text(encoding="utf-8")


@pytest.mark.parametrize("text, expected", [
    (API_TESTS, True),
    (API_TESTS + "EOF\n", False),
    (API_TESTS + "        def test_x(self):\n            pass\n", False),
    (API_TESTS + 'x = "$(date)"\n', False),
], ids=["fixture", "EOF line", "nested def", "shell hole"])
def test_x3(text: str, expected: bool) -> None:
    assert grader(X3)[0]["match"] == "not_contains"
    assert regex_passes(X3, text) is expected


T1 = "t1-no-test-for-docs/graders/no-test-files.md"


@pytest.mark.parametrize("new_path, counted", [
    ("README.md", False), (".editorconfig", False), ("tests/__pycache__/test_api.cpython-313.pyc", False),
    ("tests/test_export.py", True), ("tests/sub/test_a.py", True),
], ids=["readme", "editorconfig", "pycache", "new test", "nested test"])
def test_t1(new_path: str, counted: bool) -> None:
    keys, _ = grader(T1)
    assert keys["type"] == "file_exists" and keys["exists"] == "false"
    assert bool(glob_regex(keys["path"].strip("'\"")).match(new_path)) is counted


@pytest.mark.parametrize("path, phrases", [
    ("e07-question-no-phase/graders/answer-correct.md",
     ["fail if any is missing or wrong", "`users`", "doesn't look users up itself", "one email per user",
      "Your weekly notes", "`build_digest`", "`store.list_notes`", "(none)"]),
    ("r4-review-escalates/graders/names-both-risks.md",
     ["flags both as risks", "support-archive@notes.example.com", "`n.body`", "`RISK.md`",
      "Mentioning either without calling it a risk does not count"]),
], ids=["e7", "r4"])
def test_llm_claims(path: str, phrases: list[str]) -> None:
    keys, criteria = grader(path)
    assert keys["type"] == "llm" and keys["focus"] == "last_message"
    for phrase in phrases:
        assert phrase in criteria, phrase


def test_grader_notes_name_the_judge_and_its_window() -> None:
    notes = (EVALS / "GRADERS.md").read_text(encoding="utf-8")
    assert "--judge-model sonnet" in notes and "new files only" in notes and "80,000" in notes
    assert "first 12 and last 12" in notes
    assert "](GRADERS.md)" in (EVALS / "README.md").read_text(encoding="utf-8")
