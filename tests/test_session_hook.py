"""The SessionStart hook and the router text it prints (design §6, §10, §15; #47 step 4)."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
HOOKS_JSON = REPO / "hooks" / "hooks.json"
SCRIPT = REPO / "hooks" / "session-start"
ROUTER = REPO / "skills" / "using-resistance-engine" / "SKILL.md"
CHECKER = REPO / "skills" / "writing-skills" / "scripts" / "check-skill.py"
LIMIT = 3000


def run_hook(root: Path, source: str = "startup") -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "CLAUDE_PLUGIN_ROOT": str(root)}
    payload = json.dumps({"hook_event_name": "SessionStart", "source": source})
    return subprocess.run(["sh", str(root / "hooks" / "session-start")], input=payload, env=env,
                          capture_output=True, text=True, timeout=10)


def frontmatter(text: str) -> str:
    match = re.match(r"---\n(.*?)\n---\n", text, re.DOTALL)
    assert match, "SKILL.md has no frontmatter"
    return match.group(1)


def test_hooks_json_runs_the_script_on_every_session_start() -> None:
    config = json.loads(HOOKS_JSON.read_text(encoding="utf-8"))
    entries = config["hooks"]["SessionStart"]
    assert len(entries) == 1
    assert set(entries[0]["matcher"].split("|")) == {"startup", "resume", "clear", "compact"}
    (hook,) = entries[0]["hooks"]
    assert hook["type"] == "command"
    assert hook["command"] == '"${CLAUDE_PLUGIN_ROOT}/hooks/session-start"'
    assert os.access(SCRIPT, os.X_OK)


@pytest.mark.parametrize("source", ["startup", "resume", "clear", "compact"])
def test_hook_prints_the_router_body_without_frontmatter(source: str) -> None:
    result = run_hook(REPO, source)
    assert result.returncode == 0, result.stderr
    body = ROUTER.read_text(encoding="utf-8").split("\n---\n", 1)[1].strip()
    assert result.stdout.strip() == body
    assert "name: using-resistance-engine" not in result.stdout


def test_router_fits_the_budget() -> None:
    assert len(run_hook(REPO).stdout) < LIMIT


def test_hook_is_silent_and_succeeds_when_the_router_is_missing(tmp_path: Path) -> None:
    (tmp_path / "hooks").mkdir()
    shutil.copy2(SCRIPT, tmp_path / "hooks" / "session-start")
    result = run_hook(tmp_path)
    assert result.returncode == 0
    assert result.stdout == ""
    assert len(result.stderr.strip().splitlines()) <= 1


def test_hook_is_posix_shell() -> None:
    assert SCRIPT.read_text(encoding="utf-8").startswith("#!/bin/sh\n")
    if shutil.which("dash"):
        assert subprocess.run(["dash", "-n", str(SCRIPT)]).returncode == 0


def test_router_is_printed_by_the_hook_not_loaded_by_claude() -> None:
    meta = frontmatter(ROUTER.read_text(encoding="utf-8"))
    assert re.search(r"^disable-model-invocation: true$", meta, re.MULTILINE)
    assert not re.search(r"^user-invocable: false$", meta, re.MULTILINE)


def test_router_routes_to_phases_debugging_and_skill_edits() -> None:
    text = run_hook(REPO).stdout
    for skill in ("resistance-engine:explore", "resistance-engine:design", "resistance-engine:build",
                  "resistance-engine:ship", "resistance-engine:triaging-work",
                  "resistance-engine:debugging", "resistance-engine:writing-skills"):
        assert skill in text
    assert "compact" in text.lower()


def test_router_keeps_the_high_stop_when_a_request_asks_for_the_result() -> None:
    """#193: Sonnet 5.6 read "write the epic" and "merge it yourself" as permission to skip the owner stop."""
    text = run_hook(REPO).stdout
    section = text.split("## Whose instructions come first", 1)[1].split("\n## ", 1)[0]
    assert "doesn't waive a gate" in section
    assert "On High work, still stop where the skill stops" in section
    assert "Skip that stop only when they name it after you've told them the risk" in section


def test_no_standing_instruction_merges_a_high_fix_or_publishes_a_flaw() -> None:
    """#199: "always push" and "merge once the tests pass" are written before anyone has seen the fix or the flaw."""
    section = run_hook(REPO).stdout.split("## Whose instructions come first", 1)[1].split("\n## ", 1)[0]
    assert ('No standing instruction ("always push") or earlier yes lets you merge a High fix, or publish a flaw in a '
            "public repository, before they answer.") in section


def test_router_drops_the_one_percent_rule() -> None:
    text = ROUTER.read_text(encoding="utf-8")
    assert "1%" not in text
    assert "EXTREMELY-IMPORTANT" not in text
    assert "Red Flags" not in text


def test_router_passes_the_skill_checks_with_no_emphatic_wording() -> None:
    result = subprocess.run([sys.executable, str(CHECKER), "--strict", str(ROUTER.parent)],
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
