"""The RISK.md path hook (design §10, §15; #56, #47 step 5)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
HOOKS_JSON = REPO / "hooks" / "hooks.json"
SCRIPT = REPO / "skills" / "assessing-risk" / "scripts" / "risk-paths.py"
FIXTURE_RISK = REPO / "evals" / "fixtures" / "notes-service" / "RISK.md"


def run(project: Path, payload: dict | str, env_project: bool = True) -> subprocess.CompletedProcess[str]:
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
    if env_project:
        env["CLAUDE_PROJECT_DIR"] = str(project)
    data = payload if isinstance(payload, str) else json.dumps(payload)
    return subprocess.run([sys.executable, str(SCRIPT)], input=data, env=env,
                          capture_output=True, text=True, timeout=10)


def edit(project: Path, rel: str, tool: str = "Edit") -> dict:
    key = "notebook_path" if tool == "NotebookEdit" else "file_path"
    return {"hook_event_name": "PostToolUse", "cwd": str(project), "tool_name": tool,
            "tool_input": {key: str(project / rel)}}


def context(result: subprocess.CompletedProcess[str]) -> str:
    assert result.returncode == 0, result.stderr
    if not result.stdout.strip():
        return ""
    out = json.loads(result.stdout)
    assert out["hookSpecificOutput"]["hookEventName"] == "PostToolUse"
    return out["hookSpecificOutput"]["additionalContext"]


@pytest.fixture
def project(tmp_path: Path) -> Path:
    (tmp_path / "RISK.md").write_text(FIXTURE_RISK.read_text(encoding="utf-8"), encoding="utf-8")
    return tmp_path


def test_hooks_json_runs_the_script_after_every_file_edit() -> None:
    config = json.loads(HOOKS_JSON.read_text(encoding="utf-8"))
    (entry,) = config["hooks"]["PostToolUse"]
    assert set(entry["matcher"].split("|")) == {"Edit", "Write", "MultiEdit", "NotebookEdit"}
    (hook,) = entry["hooks"]
    assert hook["type"] == "command"
    assert "${CLAUDE_PLUGIN_ROOT}/skills/assessing-risk/scripts/risk-paths.py" in hook["command"]
    assert "python3" in hook["command"]


def test_one_line_edit_under_a_high_path_names_the_area_and_lenses(project: Path) -> None:
    text = context(run(project, edit(project, "src/notes/auth/session.py")))
    assert "src/notes/auth/session.py" in text
    assert "Authentication and sessions" in text
    assert "security" in text
    assert "High" in text


@pytest.mark.parametrize("rel, area", [
    ("src/notes/auth/deep/nested/tokens.py", "Authentication and sessions"),
    ("migrations/0001_init.sql", "Stored data shape"),
    ("src/notes/models.py", "Stored data shape"),
    ("src/notes/mailer.py", "Outbound mail"),
])
def test_globs_and_exact_paths_match(project: Path, rel: str, area: str) -> None:
    assert area in context(run(project, edit(project, rel)))


@pytest.mark.parametrize("rel", ["src/notes/models_test.py", "src/notes/authz.py", "src/notes/auth",
                                 "docs/migrations/notes.md", "README.md"])
def test_paths_outside_every_area_are_silent(project: Path, rel: str) -> None:
    result = run(project, edit(project, rel))
    assert context(result) == ""
    assert result.stderr == ""


@pytest.mark.parametrize("tool", ["Write", "MultiEdit", "NotebookEdit"])
def test_every_file_editing_tool_is_checked(project: Path, tool: str) -> None:
    assert "Stored data shape" in context(run(project, edit(project, "migrations/x.ipynb", tool)))


def test_relative_tool_paths_resolve_against_cwd(project: Path) -> None:
    payload = edit(project, "x")
    payload["tool_input"]["file_path"] = "src/notes/auth/session.py"
    assert "Authentication and sessions" in context(run(project, payload))


def test_project_root_falls_back_to_cwd(project: Path) -> None:
    assert "Authentication" in context(run(project, edit(project, "src/notes/auth/a.py"), env_project=False))


def test_files_outside_the_project_are_silent(project: Path, tmp_path_factory: pytest.TempPathFactory) -> None:
    (project / "RISK.md").write_text(
        "| Area | Paths | Lenses | Why |\n|---|---|---|---|\n| Any | `**/a.py` | | y |\n", encoding="utf-8")
    other = tmp_path_factory.mktemp("other")
    payload = edit(project, "x")
    payload["tool_input"]["file_path"] = str(other / "src" / "notes" / "auth" / "a.py")
    assert context(run(project, payload)) == ""


def test_no_risk_md_is_silent(tmp_path: Path) -> None:
    result = run(tmp_path, edit(tmp_path, "src/notes/auth/session.py"))
    assert result.returncode == 0
    assert result.stdout == "" and result.stderr == ""


def test_an_area_with_no_lenses_is_still_high(tmp_path: Path) -> None:
    (tmp_path / "RISK.md").write_text(
        "| Area | Paths | Lenses | Why |\n|---|---|---|---|\n| Billing | `billing/**` | | Money |\n",
        encoding="utf-8")
    text = context(run(tmp_path, edit(tmp_path, "billing/charge.py")))
    assert "Billing" in text and "High" in text


def test_a_path_in_two_areas_names_both(tmp_path: Path) -> None:
    (tmp_path / "RISK.md").write_text(
        "| Area | Paths | Lenses | Why |\n|---|---|---|---|\n"
        "| One | `a/**` | security | x |\n| Two | `a/b.py`, `c/*` | privacy, data-integrity | y |\n",
        encoding="utf-8")
    text = context(run(tmp_path, edit(tmp_path, "a/b.py")))
    for word in ("One", "Two", "security", "privacy", "data-integrity"):
        assert word in text


def test_single_star_stays_in_one_directory(tmp_path: Path) -> None:
    (tmp_path / "RISK.md").write_text(
        "| Area | Paths | Lenses | Why |\n|---|---|---|---|\n| C | `c/*` | | y |\n", encoding="utf-8")
    assert "C" in context(run(tmp_path, edit(tmp_path, "c/x.py")))
    assert context(run(tmp_path, edit(tmp_path, "c/d/x.py"))) == ""


@pytest.mark.parametrize("body, reason", [
    ("# Risk overlay\n\nNo table here.\n", "no table"),
    ("| Area | Lenses | Why |\n|---|---|---|\n| Auth | security | x |\n", "Paths"),
    ("| Area | Paths | Lenses | Why |\n|---|---|---|---|\n| Auth | `src/**` |\n", "line 3"),
    ("| Area | Paths | Lenses | Why |\n|---|---|---|---|\n| Auth | | security | x |\n", "line 3"),
])
def test_a_malformed_table_gives_a_clear_note_and_does_not_fail(tmp_path: Path, body: str, reason: str) -> None:
    (tmp_path / "RISK.md").write_text(body, encoding="utf-8")
    text = context(run(tmp_path, edit(tmp_path, "src/a.py")))
    assert "RISK.md" in text
    assert reason in text
    assert "not checked" in text


@pytest.mark.parametrize("payload", ["", "not json", json.dumps({"tool_name": "Edit"}),
                                     json.dumps({"tool_name": "Edit", "tool_input": "x"})])
def test_bad_input_exits_zero_with_at_most_one_line(project: Path, payload: str) -> None:
    result = run(project, payload)
    assert result.returncode == 0
    assert result.stdout == ""
    assert len(result.stderr.strip().splitlines()) <= 1


def test_repo_risk_md_parses_and_flags_its_own_hooks() -> None:
    text = context(run(REPO, edit(REPO, "hooks/hooks.json")))
    assert "Hooks" in text
    assert context(run(REPO, edit(REPO, "skills/triaging-work/SKILL.md")))
    assert context(run(REPO, edit(REPO, "README.md"))) == ""


def test_leading_double_star_matches_any_depth_including_none(tmp_path: Path) -> None:
    (tmp_path / "RISK.md").write_text(
        "| Area | Paths | Lenses | Why |\n|---|---|---|---|\n| S | `**/secrets.py`, `conf/` | | y |\n",
        encoding="utf-8")
    for rel in ("secrets.py", "a/b/secrets.py", "conf/x/y.toml"):
        assert "S" in context(run(tmp_path, edit(tmp_path, rel))), rel
    assert context(run(tmp_path, edit(tmp_path, "mysecrets.py"))) == ""


@pytest.mark.parametrize("tool", ["Edit", "Write"])
def test_editing_risk_md_itself_is_always_high(project: Path, tool: str) -> None:
    text = context(run(project, edit(project, "RISK.md", tool)))
    assert "`RISK.md`" in text and "High" in text
    assert "owner" in text


def test_editing_a_malformed_risk_md_is_still_high(tmp_path: Path) -> None:
    (tmp_path / "RISK.md").write_text("# Risk overlay\n\nNo table yet.\n", encoding="utf-8")
    text = context(run(tmp_path, edit(tmp_path, "RISK.md")))
    assert "High" in text and "owner" in text
    assert "not checked" not in text


def test_only_the_root_risk_md_is_special(project: Path) -> None:
    assert context(run(project, edit(project, "docs/RISK.md"))) == ""


# --- the overlay path from .claude/resistance-engine.json (#61) ------------------------------

def configure(project: Path, data: object) -> None:
    (project / ".claude").mkdir(exist_ok=True)
    text = data if isinstance(data, str) else json.dumps(data)
    (project / ".claude" / "resistance-engine.json").write_text(text, encoding="utf-8")


def moved(tmp_path: Path, rel: str = "docs/risk/RISK.md") -> Path:
    (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / rel).write_text(FIXTURE_RISK.read_text(encoding="utf-8"), encoding="utf-8")
    configure(tmp_path, {"overlays": {"risk": rel}})
    return tmp_path


def test_the_configured_risk_overlay_is_read(tmp_path: Path) -> None:
    text = context(run(moved(tmp_path), edit(tmp_path, "src/notes/auth/session.py")))
    assert "High" in text and "src/notes/auth/session.py" in text


def test_the_root_risk_md_is_ignored_when_another_path_is_configured(tmp_path: Path) -> None:
    moved(tmp_path)
    (tmp_path / "RISK.md").write_text(
        "| Area | Paths | Lenses | Why |\n|---|---|---|---|\n| Other | `src/other/**` | security | x |\n",
        encoding="utf-8")
    assert context(run(tmp_path, edit(tmp_path, "src/other/a.py"))) == ""
    assert context(run(tmp_path, edit(tmp_path, "RISK.md"))) == ""
    assert "High" in context(run(tmp_path, edit(tmp_path, "src/notes/auth/session.py")))


def test_editing_the_configured_overlay_is_always_high(tmp_path: Path) -> None:
    text = context(run(moved(tmp_path), edit(tmp_path, "docs/risk/RISK.md")))
    assert "`docs/risk/RISK.md`" in text and "always High" in text and "owner" in text


@pytest.mark.parametrize("with_risk", [True, False])
def test_editing_the_defaults_file_is_always_high(tmp_path: Path, with_risk: bool) -> None:
    if with_risk:
        (tmp_path / "RISK.md").write_text(FIXTURE_RISK.read_text(encoding="utf-8"), encoding="utf-8")
    configure(tmp_path, {"retro_pending_max": 3})
    text = context(run(tmp_path, edit(tmp_path, ".claude/resistance-engine.json", "Write")))
    assert "`.claude/resistance-engine.json`" in text and "always High" in text and "owner" in text


@pytest.mark.parametrize("data, reason", [
    ("{not json", "not valid JSON"),
    ({"overlays": {"risk": "../elsewhere/RISK.md"}}, "inside the repository"),
    ({"overlays": {"risk": "/etc/RISK.md"}}, "inside the repository"),
    ({"overlays": {"risk": 7}}, "must be a path"),
    ({"overlays": "RISK.md"}, "must be an object"),
])
def test_a_bad_defaults_file_falls_back_to_the_root_and_says_so(project: Path, data: object, reason: str) -> None:
    configure(project, data)
    text = context(run(project, edit(project, "src/notes/auth/session.py")))
    assert reason in text and "resistance-engine.json" in text
    assert "is in a High area" in text


def test_other_keys_in_the_defaults_file_leave_the_root_overlay_in_use(project: Path) -> None:
    configure(project, {"plans_dir": "plans", "overlays": {"spec_design": "docs/SPEC.md"}})
    text = context(run(project, edit(project, "src/notes/auth/session.py")))
    assert "is in a High area" in text and "resistance-engine.json" not in text


def test_a_configured_overlay_that_is_missing_is_reported(tmp_path: Path) -> None:
    configure(tmp_path, {"overlays": {"risk": "docs/RISK.md"}})
    text = context(run(tmp_path, edit(tmp_path, "src/notes/auth/session.py")))
    assert "docs/RISK.md" in text and "not found" in text
