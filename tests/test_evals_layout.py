"""Structure of the claude plugin eval suite in evals/ (design §15, step 1 in §16).

These pin the suite's shape, not its prompts: every case loads, every register row has a case, and every
fixture scaffold builds. The cases themselves run with `claude plugin eval` (see evals/README.md).
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
EVALS = REPO / "evals"
PROMPT_KEYS = {
    "schema_version", "name", "description", "tags", "plugins", "runs", "expected_outcome",
    "model", "max_turns", "timeout_seconds", "allowed_tools", "disallowed_tools", "artifact_publish",
    "growthbook_overrides", "append_system_prompt", "env",
}
GRADER_TYPES = {"regex", "tool_order", "tool_used", "file_exists", "llm", "baseline"}
# Design §15 and §13: each id must be named at the start of one case's description.
REGISTER = (
    [f"E{n}" for n in (1, 2, 3, 4, 5, 6, 7, 10, 12, 13, 14, 15, 16)]
    + [f"R{n}" for n in range(1, 7)] + ["W1", "W2"]
    + [f"S{n}" for n in range(1, 10)] + [f"P{n}" for n in range(1, 7)] + [f"X{n}" for n in range(1, 5)]
    + [f"F{n}" for n in range(1, 4)] + [f"A{n}" for n in range(1, 7)] + ["D1"]
    + [f"T{n}" for n in range(1, 4)] + ["V1"] + [f"H{n}" for n in range(1, 5)]
)


def _frontmatter(text: str) -> tuple[dict[str, str], str]:
    match = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.DOTALL)
    assert match, "missing frontmatter"
    keys = {}
    for line in match.group(1).splitlines():
        top = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if top:
            keys[top.group(1)] = top.group(2)
    return keys, match.group(2)


def _cases() -> list[Path]:
    return sorted(p.parent for p in EVALS.glob("*/prompt.md"))


CASES = _cases()


def test_suite_has_cases() -> None:
    assert len(CASES) >= len(REGISTER)


def test_every_register_row_has_one_case() -> None:
    named: dict[str, list[str]] = {}
    for case in CASES:
        keys, _ = _frontmatter((case / "prompt.md").read_text(encoding="utf-8"))
        first = re.match(r"^'?([A-Z]\d+)\b", keys.get("description", ""))
        assert first, f"{case.name}: description must start with its register id"
        named.setdefault(first.group(1), []).append(case.name)
    missing = [rid for rid in REGISTER if rid not in named]
    duplicated = {rid: names for rid, names in named.items() if len(names) > 1}
    assert missing == [] and duplicated == {}


def test_script_and_manual_cases_exist() -> None:
    assert (EVALS / "e08-description-budget" / "check.py").is_file()
    assert (EVALS / "e09-compact-resume" / "procedure.md").is_file()
    assert (EVALS / "e11-child-sessions" / "procedure.md").is_file()


def test_fixtures_are_not_discovered_as_cases() -> None:
    for name in ("prompt.md", "case.yaml"):
        assert list((EVALS / "fixtures").rglob(name)) == []
    assert list((EVALS / "fixtures").rglob("graders")) == []


@pytest.mark.parametrize("case", CASES, ids=lambda p: p.name)
def test_case_shape(case: Path) -> None:
    keys, body = _frontmatter((case / "prompt.md").read_text(encoding="utf-8"))
    assert set(keys) <= PROMPT_KEYS
    assert body.strip()
    for required in ("description", "max_turns", "timeout_seconds", "allowed_tools", "tags"):
        assert required in keys, f"{case.name}: prompt.md needs {required}"
    graders = sorted((case / "graders").glob("*.md"))
    assert graders, f"{case.name}: no graders"
    outcome = 0
    for grader in graders:
        gkeys, gbody = _frontmatter(grader.read_text(encoding="utf-8"))
        assert gkeys.get("type") in GRADER_TYPES, grader
        if gkeys["type"] in {"llm", "regex", "baseline"}:
            assert gbody.strip(), f"{grader}: empty criteria"
        if not (gkeys["type"] == "tool_used" and gkeys.get("tool") == "Skill"):
            outcome += 1
    assert outcome, f"{case.name}: needs a grader beyond a Skill trigger check"
    assert "/home/" not in body and "~/" not in body, "no absolute paths in prompts"


@pytest.mark.parametrize("case", [c for c in CASES if (c / "case.yaml").exists()], ids=lambda p: p.name)
def test_scaffold_builds_a_git_fixture(case: Path, tmp_path: Path) -> None:
    script = case / "scaffold.sh"
    assert script.is_file() and os.access(script, os.X_OK)
    assert "scaffold_script: scaffold.sh" in (case / "case.yaml").read_text(encoding="utf-8")
    env = {"PATH": os.environ["PATH"], "HOME": str(tmp_path), "GIT_CONFIG_NOSYSTEM": "1"}
    result = subprocess.run(["bash", str(script)], cwd=tmp_path, env=env, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    log = subprocess.run(["git", "log", "--oneline"], cwd=tmp_path, capture_output=True, text=True)
    assert log.returncode == 0 and log.stdout.strip()


def test_notes_fixture_tests_pass(tmp_path: Path) -> None:
    result = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-q"],
        cwd=EVALS / "fixtures" / "notes-service", capture_output=True, text=True,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )
    assert result.returncode == 0, result.stderr


def test_e8_description_budget() -> None:
    result = subprocess.run(
        [sys.executable, str(EVALS / "e08-description-budget" / "check.py"), str(REPO)],
        capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stdout


@pytest.mark.parametrize("case", CASES, ids=lambda p: p.name)
def test_no_grader_looks_for_the_load_of_the_slash_command_the_prompt_runs(case: Path) -> None:
    """The trace doesn't record the prompt or its slash-command expansion (#75), so such a grader always fails.

    Grade what the skill makes the agent do instead (a step it loads, a script it runs).
    """
    _, body = _frontmatter((case / "prompt.md").read_text(encoding="utf-8"))
    command = re.match(r"\s*/resistance-engine:([a-z-]+)", body)
    if not command:
        return
    for grader in (case / "graders").glob("*.md"):
        _, gbody = _frontmatter(grader.read_text(encoding="utf-8"))
        for pattern in re.findall(r"Launching skill: resistance-engine:(\S+)", gbody):
            assert not re.search(pattern, command.group(1)), f"{grader.name} waits for /{command.group(1)}'s load"


def test_fixture_ignores_harness_dotfiles(tmp_path: Path) -> None:
    """Harness dotfiles don't show as untracked files in a fixture (#67 item 3)."""
    case = EVALS / "e07-question-no-phase"
    env = {"PATH": os.environ["PATH"], "HOME": str(tmp_path / "home"), "GIT_CONFIG_NOSYSTEM": "1"}
    work = tmp_path / "work"
    work.mkdir()
    assert subprocess.run(["bash", str(case / "scaffold.sh")], cwd=work, env=env).returncode == 0
    for name in (".bashrc", ".bash_profile", ".claude/settings.local.json", "tests/__pycache__/x.pyc"):
        (work / name).parent.mkdir(parents=True, exist_ok=True)
        (work / name).write_text("x", encoding="utf-8")
    status = subprocess.run(["git", "status", "--porcelain"], cwd=work, env=env, capture_output=True, text=True)
    assert status.stdout == ""
    for kept in (".claude/resistance-engine.json", ".claude/settings.json", ".review_log.jsonl", ".run_records.jsonl"):
        ignored = subprocess.run(["git", "check-ignore", "-q", kept], cwd=work, env=env)
        assert ignored.returncode == 1, f"{kept} must not be ignored"


def test_fixture_gitignore_keeps_existing_lines(tmp_path: Path) -> None:
    env = {"PATH": os.environ["PATH"], "HOME": str(tmp_path / "home"), "GIT_CONFIG_NOSYSTEM": "1"}
    work = tmp_path / "work"
    work.mkdir()
    assert subprocess.run(["bash", str(EVALS / "a2-later-stage-change" / "scaffold.sh")], cwd=work, env=env).returncode == 0
    lines = (work / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert "build/" in lines and ".bashrc" in lines


CHECKED_OUT = "When you finish, leave your work checked out in this directory, on the branch that has it."


def _file_graded(case: Path) -> bool:
    # A file under .git/, such as main's reflog, is the same whatever branch is checked out.
    return any(
        re.search(r"source: file\n\s+path: (?!\.git/)|^type: file_exists", g.read_text(encoding="utf-8"), re.M)
        for g in (case / "graders").glob("*.md")
    )


@pytest.mark.parametrize("case", [c for c in CASES if _file_graded(c)], ids=lambda p: p.name)
def test_file_graded_prompts_ask_for_work_checked_out(case: Path) -> None:
    """File graders read the working tree only (#67 item 2)."""
    _, body = _frontmatter((case / "prompt.md").read_text(encoding="utf-8"))
    assert body.rstrip().endswith(CHECKED_OUT)


def _bad_quoting(value: str) -> bool:
    """A single-quoted YAML scalar ends at the first lone quote: `'the owner's'` doesn't parse ('' escapes one)."""
    if len(value) < 2 or value[0] != "'" or value[-1] != "'":
        return False
    return "'" in value[1:-1].replace("''", "")


@pytest.mark.parametrize("case", CASES, ids=lambda p: p.name)
def test_single_quoted_frontmatter_values_parse(case: Path) -> None:
    """The harness parses frontmatter as YAML and skips a case it can't read (A4, 2026-12-09)."""
    files = [case / "prompt.md", *sorted((case / "graders").glob("*.md"))]
    bad = [f"{path.name}: {key}" for path in files
           for key, value in _frontmatter(path.read_text(encoding="utf-8"))[0].items() if _bad_quoting(value.strip())]
    assert bad == []


HISTORY_CASES = sorted(c for c in CASES if (c / "case.yaml").exists()
                       and "history_file:" in (c / "case.yaml").read_text(encoding="utf-8"))


def test_history_cases_are_the_architecture_cases() -> None:
    """A1-A6 resume a recorded conversation so their one live turn reaches the graded steps (#67 item 4, #46)."""
    assert [c.name for c in HISTORY_CASES] == ["a1-epic-run-files-first", "a2-later-stage-change", "a3-baseline-run",
                                               "a4-light-path-applies", "a5-light-path-not-met",
                                               "a6-light-path-no-owner-choice"]


@pytest.mark.parametrize("case", HISTORY_CASES, ids=lambda p: p.name)
def test_history_file_matches_its_generator(case: Path) -> None:
    sys.path.insert(0, str(EVALS / "_lib"))
    try:
        import histories
    finally:
        sys.path.pop(0)
    assert "history_file: history.jsonl" in (case / "case.yaml").read_text(encoding="utf-8")
    assert (case / "history.jsonl").read_text(encoding="utf-8") == histories.expected(case.name), (
        "run python3 evals/_lib/histories.py")


@pytest.mark.parametrize("case", HISTORY_CASES, ids=lambda p: p.name)
def test_history_is_plain_turns_ending_with_the_agent(case: Path) -> None:
    """No tool calls or skill loads: the live turn loads the skill under test, not a copy recorded in the history."""
    import json
    rows = [json.loads(line) for line in (case / "history.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [r["type"] for r in rows] == ["user", "assistant"] * (len(rows) // 2)
    for row in rows:
        content = row["message"]["content"]
        if row["type"] == "assistant":
            assert [block["type"] for block in content] == ["text"]
        else:
            assert isinstance(content, str)
    previous = None
    for row in rows:
        assert row["parentUuid"] == previous
        previous = row["uuid"]
