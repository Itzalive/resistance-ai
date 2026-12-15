"""The configure skill's schema, defaults checker and migration scan (design §5, Q10; #61)."""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
SKILL = REPO / "skills" / "configure"
SCHEMA = SKILL / "schema.json"
CHECK = SKILL / "scripts" / "check-defaults.py"
SCAN = SKILL / "scripts" / "find-old-names.py"

KEYS = {"test_command", "issue_tracker", "code_host", "tracker_comments", "epics_dir", "specs_dir", "plans_dir", "reviewer_models",
        "friction_threshold", "run_logs", "overlays",
        "retro_catch_up_max", "retro_pending_max"}
OVERLAY_DEFAULTS = {"risk": "RISK.md", "spec_design": "SPEC_DESIGN.md", "plan_writing": "PLAN_WRITING.md",
                    "architecture_design": "ARCHITECTURE_DESIGN.md"}


def schema() -> dict:
    return json.loads(SCHEMA.read_text(encoding="utf-8"))


def check(tmp_path: Path, data: object) -> subprocess.CompletedProcess[str]:
    path = tmp_path / "resistance-engine.json"
    path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
    return subprocess.run([sys.executable, str(CHECK), str(path)], capture_output=True, text=True, timeout=10)


# --- schema ---------------------------------------------------------------------------------

def test_schema_lists_every_key_with_type_default_and_description() -> None:
    keys = schema()["keys"]
    assert set(keys) == KEYS
    for name, spec in keys.items():
        assert {"type", "default", "description"} <= set(spec), name
        assert len(spec["description"]) > 20, name


def test_the_about_line_and_the_table_name_every_key_and_type() -> None:
    data = schema()
    types = data["about"].split("Types:", 1)[1]
    for kind in {spec["type"] for spec in data["keys"].values()}:
        assert re.search(rf"\b{kind} \(|\b{kind},", types), kind
    rows = [line for line in (SKILL / "SKILL.md").read_text(encoding="utf-8").splitlines() if line.startswith("   | `")]
    for key in KEYS:
        assert any(f"`{key}`" in row or f"`{key}." in row for row in rows), key


def test_overlay_paths_default_to_the_root_files() -> None:
    overlays = schema()["keys"]["overlays"]
    assert overlays["type"] == "object"
    assert {k: v["default"] for k, v in overlays["properties"].items()} == OVERLAY_DEFAULTS


def test_defaults_match_what_the_skills_say_today() -> None:
    keys = schema()["keys"]
    assert keys["epics_dir"]["default"] == "docs/epics"
    assert keys["specs_dir"]["default"] == "docs/specs"
    assert keys["plans_dir"]["default"] == "docs/plans"
    assert keys["tracker_comments"]["default"] is False
    assert keys["code_host"]["default"] is None  # no review-request command runs until the owner sets one


@pytest.mark.parametrize("name", ["friction_threshold"])
def test_keys_with_no_reader_yet_say_so(name: str) -> None:
    assert "no skill reads" in schema()["keys"][name]["description"].lower()


def test_reviewer_models_is_read_by_triage() -> None:
    assert "no skill reads" not in schema()["keys"]["reviewer_models"]["description"].lower()
    assert "reviewer_models" in (Path(__file__).resolve().parents[1] / "skills" / "triaging-work" / "SKILL.md").read_text(encoding="utf-8")


# --- checker --------------------------------------------------------------------------------

def test_a_file_of_non_default_values_passes(tmp_path: Path) -> None:
    result = check(tmp_path, {"test_command": "python3 -m unittest discover -s tests -q",
                              "issue_tracker": "github", "code_host": "azure-devops", "tracker_comments": True,
                              "retro_pending_max": 3,
                              "overlays": {"risk": "docs/RISK.md"},
                              "reviewer_models": {"high": "opus"}})
    assert result.returncode == 0, result.stdout + result.stderr


def test_an_empty_object_passes(tmp_path: Path) -> None:
    assert check(tmp_path, {}).returncode == 0


@pytest.mark.parametrize("data, needle", [
    ({"test_cmd": "make test"}, "test_cmd"),
    ({"overlays": {"architecture": "ARCH.md"}}, "overlays.architecture:"),
    ({"reviewer_models": {"critical": "opus"}}, "reviewer_models.critical"),
])
def test_unknown_keys_are_errors(tmp_path: Path, data: dict, needle: str) -> None:
    result = check(tmp_path, data)
    assert result.returncode == 1
    assert needle in result.stdout and "unknown" in result.stdout


@pytest.mark.parametrize("data, needle", [
    ({"test_command": ["make", "test"]}, "test_command"),
    ({"friction_threshold": "3"}, "friction_threshold"),
    ({"friction_threshold": True}, "friction_threshold"),
    ({"friction_threshold": -1}, "friction_threshold"),
    ({"friction_threshold": 2.5}, "friction_threshold"),
    ({"overlays": "RISK.md"}, "overlays"),
    ({"overlays": {"risk": 3}}, "overlays.risk"),
    ({"reviewer_models": {"high": ""}}, "reviewer_models.high"),
    ({"issue_tracker": "trello"}, "issue_tracker"),
    ({"code_host": "bitbucket"}, "code_host: 'bitbucket' is not one of"),
    ({"tracker_comments": "yes"}, "tracker_comments: must be true or false"),
    ({"tracker_comments": 1}, "tracker_comments: must be true or false"),
])
def test_wrong_types_are_errors(tmp_path: Path, data: dict, needle: str) -> None:
    result = check(tmp_path, data)
    assert result.returncode == 1
    assert needle in result.stdout


@pytest.mark.parametrize("path", ["/etc/RISK.md", "../RISK.md", "docs/../../RISK.md", "C:\\RISK.md"])
def test_paths_must_stay_inside_the_repo(tmp_path: Path, path: str) -> None:
    for data in ({"overlays": {"risk": path}}, {"plans_dir": path}):
        result = check(tmp_path, data)
        assert result.returncode == 1, data
        assert "inside the repository" in result.stdout


@pytest.mark.parametrize("data", [{"specs_dir": "docs/specs"}, {"retro_pending_max": 5},
                                  {"overlays": {"risk": "RISK.md"}}, {"overlays": {}},
                                  {"tracker_comments": False}])
def test_values_equal_to_the_default_are_errors(tmp_path: Path, data: dict) -> None:
    result = check(tmp_path, data)
    assert result.returncode == 1
    assert "default" in result.stdout


def test_retro_keys_default_and_name_their_reader() -> None:
    keys = schema()["keys"]
    assert keys["retro_catch_up_max"]["type"] == "integer" and keys["retro_catch_up_max"]["default"] == 25
    assert keys["retro_pending_max"]["type"] == "integer" and keys["retro_pending_max"]["default"] == 5
    assert keys["retro_catch_up_max"]["minimum"] == 1 and keys["retro_pending_max"]["minimum"] == 1
    assert "running-retro-of-retros" in keys["retro_catch_up_max"]["description"]
    assert "running-retrospectives" in keys["retro_pending_max"]["description"]


@pytest.mark.parametrize("key", ["retro_catch_up_max", "retro_pending_max"])
@pytest.mark.parametrize("value", [0, -1, "5", True, 2.5])
def test_retro_keys_must_be_at_least_one(tmp_path: Path, key: str, value: object) -> None:
    result = check(tmp_path, {key: value})
    assert result.returncode == 1
    assert key in result.stdout


@pytest.mark.parametrize("data", [{"retro_catch_up_max": 1}, {"retro_catch_up_max": 10}, {"retro_pending_max": 12}])
def test_retro_keys_accept_one_or_more(tmp_path: Path, data: dict) -> None:
    assert check(tmp_path, data).returncode == 0


@pytest.mark.parametrize("data", [{"retro_catch_up_max": 25}, {"retro_pending_max": 5}])
def test_retro_keys_at_their_default_are_errors(tmp_path: Path, data: dict) -> None:
    result = check(tmp_path, data)
    assert result.returncode == 1 and "default" in result.stdout


def test_integer_keys_without_a_minimum_still_take_0(tmp_path: Path) -> None:
    assert check(tmp_path, {"friction_threshold": 0}).returncode == 0


def test_the_integer_message_names_the_key_minimum(tmp_path: Path) -> None:
    assert "retro_pending_max: must be a whole number, 1 or more, not 0" in check(tmp_path, {"retro_pending_max": 0}).stdout
    assert "friction_threshold: must be a whole number, 0 or more, not -1" in check(tmp_path, {"friction_threshold": -1}).stdout


def test_the_about_line_says_an_integer_key_can_set_a_minimum() -> None:
    assert "integer (0 or more, or the key's minimum)" in schema()["about"]


def test_existing_keys_keep_their_types_and_defaults() -> None:
    keys = schema()["keys"]
    assert {k: (v["type"], v["default"]) for k, v in keys.items() if not k.startswith("retro_")} == {
        "test_command": ("string", None), "issue_tracker": ("enum", None), "code_host": ("enum", None),
        "tracker_comments": ("boolean", False), "epics_dir": ("path", "docs/epics"),
        "specs_dir": ("path", "docs/specs"), "plans_dir": ("path", "docs/plans"),
        "reviewer_models": ("object", {}),
        "friction_threshold": ("integer", None), "run_logs": ("enum", "committed"), "overlays": ("object", {})}


@pytest.mark.parametrize("text", ["{", "[]", '"x"', ""])
def test_a_file_that_is_not_a_json_object_is_an_error(tmp_path: Path, text: str) -> None:
    result = check(tmp_path, text)
    assert result.returncode == 1
    assert result.stdout.strip()


def test_a_missing_file_is_an_error(tmp_path: Path) -> None:
    result = subprocess.run([sys.executable, str(CHECK), str(tmp_path / "none.json")],
                            capture_output=True, text=True, timeout=10)
    assert result.returncode == 1


# --- migration scan -------------------------------------------------------------------------

def scan(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(SCAN), str(root), *args],
                          capture_output=True, text=True, timeout=10)


def test_mentions_in_agents_and_claude_md_are_listed_with_replacements(tmp_path: Path) -> None:
    (tmp_path / "AGENTS.md").write_text(
        "1. Plan.\n2. Execute with `resistance-engine:subagent-driven-development`.\n"
        "3. Finish with `resistance-engine:finishing-a-development-branch`.\n", encoding="utf-8")
    (tmp_path / "CLAUDE.md").write_text("Use systematic-debugging for bugs.\n", encoding="utf-8")
    found = json.loads(scan(tmp_path, "--json").stdout)
    got = {(f["file"], f["line"], f["old"], f["new"].split(" ")[0]) for f in found}
    assert got == {("AGENTS.md", 2, "subagent-driven-development", "executing-plans"),
                   ("AGENTS.md", 3, "finishing-a-development-branch", "ship"),
                   ("CLAUDE.md", 1, "systematic-debugging", "debugging")}


def test_overlays_are_scanned_at_their_configured_paths(tmp_path: Path) -> None:
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude" / "resistance-engine.json").write_text(
        json.dumps({"overlays": {"plan_writing": "docs/PLAN_WRITING.md"}}), encoding="utf-8")
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "PLAN_WRITING.md").write_text("Follow test-driven-development.\n", encoding="utf-8")
    (tmp_path / "SPEC_DESIGN.md").write_text("Request review with requesting-code-review.\n", encoding="utf-8")
    (tmp_path / "docs" / "ARCH.md").write_text("Then systematic-debugging.\n", encoding="utf-8")
    (tmp_path / "ARCHITECTURE_DESIGN.md").write_text("Then systematic-debugging.\n", encoding="utf-8")
    data = {"overlays": {"plan_writing": "docs/PLAN_WRITING.md", "architecture_design": "docs/ARCH.md"}}
    (tmp_path / ".claude" / "resistance-engine.json").write_text(json.dumps(data), encoding="utf-8")
    files = {f["file"] for f in json.loads(scan(tmp_path, "--json").stdout)}
    assert files == {"docs/PLAN_WRITING.md", "SPEC_DESIGN.md", "docs/ARCH.md"}


def test_stage_slash_commands_are_listed_but_stage_loads_are_not(tmp_path: Path) -> None:
    (tmp_path / "CLAUDE.md").write_text(
        "Run /resistance-engine:writing-plans first.\nThen load `resistance-engine:writing-plans`.\n",
        encoding="utf-8")
    found = json.loads(scan(tmp_path, "--json").stdout)
    assert [(f["line"], f["old"]) for f in found] == [(1, "/resistance-engine:writing-plans")]


def test_text_output_names_file_line_and_replacement(tmp_path: Path) -> None:
    (tmp_path / "AGENTS.md").write_text("Use receiving-code-review.\n", encoding="utf-8")
    result = scan(tmp_path)
    assert result.returncode == 0
    assert "AGENTS.md:1: receiving-code-review -> reviewing-code" in result.stdout


def test_a_clean_repo_says_so(tmp_path: Path) -> None:
    (tmp_path / "AGENTS.md").write_text("Run the tests.\n", encoding="utf-8")
    result = scan(tmp_path)
    assert result.returncode == 0 and "No mentions" in result.stdout


def test_every_gone_skill_has_a_replacement() -> None:
    from test_skill_map import GONE  # noqa: PLC0415
    text = SCAN.read_text(encoding="utf-8")
    for name in GONE:
        assert f'"{name}"' in text, name


# --- readers ------------------------------------------------------------------------------------

def _readers() -> list[tuple[str, str]]:
    skills = {p.name for p in (REPO / "skills").iterdir() if p.is_dir()}
    pairs = []
    for key, spec in schema()["keys"].items():
        entries = [(f"overlays.{k}", v) for k, v in spec["properties"].items()] if key == "overlays" else [(key, spec)]
        for name, entry in entries:
            if "Read by" not in entry["description"]:
                continue
            said = entry["description"].split("Read by", 1)[1]
            pairs += [(name, s) for s in sorted(skills) if re.search(rf"(?<![\w-]){s}(?![\w-])", said)]
    return pairs


def test_every_key_with_a_reader_names_one() -> None:
    keyed = {k for k, _ in _readers()}
    assert keyed == {"test_command", "issue_tracker", "code_host", "tracker_comments", "epics_dir", "specs_dir", "plans_dir",
                     "retro_catch_up_max", "retro_pending_max", "run_logs", "overlays.risk", "overlays.spec_design", "overlays.plan_writing",
                     "overlays.architecture_design"}


@pytest.mark.parametrize("key, skill", _readers())
def test_each_named_reader_reads_the_key_from_the_defaults_file(key: str, skill: str) -> None:
    texts = [p.read_text(encoding="utf-8") for p in (REPO / "skills" / skill).rglob("*.md")]
    assert any("resistance-engine.json" in t and f"`{key}`" in t for t in texts), (key, skill)


def test_the_retired_inline_max_tasks_key_is_unknown(tmp_path: Path) -> None:
    # #170, the owner's choice: removed outright, so a file that still sets it fails until the line is deleted.
    result = check(tmp_path, {"inline_max_tasks": 2})
    assert result.returncode == 1
    assert "inline_max_tasks: unknown key" in result.stdout
