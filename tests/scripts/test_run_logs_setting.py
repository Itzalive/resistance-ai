"""The `run_logs` setting (#82 spec AC11, AC19; plan 1, Task 1)."""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SKILLS = REPO / "skills"
RECORDING = (SKILLS / "recording-runs" / "SKILL.md").read_text(encoding="utf-8")
CONFIGURE = (SKILLS / "configure" / "SKILL.md").read_text(encoding="utf-8")
SCHEMA = json.loads((SKILLS / "configure" / "schema.json").read_text(encoding="utf-8"))
CHECK = SKILLS / "configure" / "scripts" / "check-defaults.py"


def test_run_logs_is_in_the_schema_with_its_readers() -> None:
    key = SCHEMA["keys"]["run_logs"]
    assert key["type"] == "enum" and key["values"] == ["committed", "main-checkout"]
    assert key["default"] == "committed"
    assert "recording-runs" in key["description"].split("Read by", 1)[1]


@pytest.mark.parametrize(("value", "rc", "needle"), [("main-checkout", 0, "OK"), ("committed", 1, "is the default"),
                                                      ("x", 1, "is not one of committed, main-checkout")])
def test_check_defaults_reads_run_logs(tmp_path: Path, value: str, rc: int, needle: str) -> None:
    path = tmp_path / "resistance-engine.json"
    path.write_text(json.dumps({"run_logs": value}), encoding="utf-8")
    result = subprocess.run([sys.executable, str(CHECK), str(path)], capture_output=True, text=True, timeout=10)
    assert result.returncode == rc, result.stdout + result.stderr
    assert needle in result.stdout + result.stderr


def test_configure_step_4_has_the_run_logs_row() -> None:
    assert re.search(r"^\s*\| `run_logs` \| `committed` \|", CONFIGURE, re.M)


def test_recording_runs_names_the_setting() -> None:
    rules = RECORDING.split("## Rules", 1)[1]
    assert "`run_logs`" in rules and "resistance-engine.json" in rules and "`main-checkout`" in rules
