"""check-plan.py: the mechanical checks a design document passes before any review (#144 point 8)."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "skills" / "writing-plans" / "scripts" / "check-plan.py"

GOOD = """# Tags Design

**Spec:** docs/specs/tags.md — decisions applied: D1
**Open decisions:** none — assumptions: none
**Trust boundary:** unchanged
**Risk:** Low — lenses: none

## Approach

Filter in the store, not the handler: the export command reads the same path.

## Checkpoints

| Group | Tasks | Shared context | Full suite |
|---|---|---|---|
| G1 | 1–2 | the store's read path | no |
| G2 | 3 | the export command | yes |

### Task 1: Must-not-change tests pass on today's code

**Covers:** MNC1
**Tests:** listing with no tag returns every note.

### Task 2: Notes can be filtered by tag

**Covers:** AC1, AC-2
**Tests:** an unknown tag lists none.

### Task 3: Export passes the tag through

**Covers:** AC3
"""

SPEC = "## Acceptance criteria\n\n- AC1 Given ...\n- AC2 Given ...\n- AC3 Given ...\n\n## Must not change\n\n- MNC1 ...\n"


def run(tmp_path: Path, plan: str, spec: str | None = None) -> subprocess.CompletedProcess[str]:
    (tmp_path / "plan.md").write_text(plan, encoding="utf-8")
    args = [sys.executable, str(SCRIPT), str(tmp_path / "plan.md")]
    if spec is not None:
        (tmp_path / "spec.md").write_text(spec, encoding="utf-8")
        args += ["--spec", str(tmp_path / "spec.md")]
    return subprocess.run(args, capture_output=True, text=True)


def test_a_complete_design_passes(tmp_path: Path) -> None:
    result = run(tmp_path, GOOD, SPEC)
    assert result.returncode == 0, result.stdout
    assert "check-plan: OK" in result.stdout


@pytest.mark.parametrize("change, expected", [
    (("**Risk:** Low — lenses: none\n", ""), "header: missing **Risk:**"),
    (("**Trust boundary:** unchanged\n", ""), "header: missing **Trust boundary:**"),
    (("## Approach\n", "## Approach\n\n```python\ndef f(): ...\n```\n"), "code block with no **Contract:** line"),
    (("## Approach\n", "## Approach\n\nRetry count TBD.\n"), "placeholder: Retry count TBD."),
    (("**Covers:** AC3\n", ""), "Task 3: no **Covers:** line"),
    (("| G2 | 3 |", "| G2 | 4 |"), "Task 3: in 0 checkpoint groups"),
    (("| G2 | 3 |", "| G2 | 2–3 |"), "Task 2: in 2 checkpoint groups (G1, G2)"),
    (("| G2 | 3 |", "| G2 | 3, 7 |"), "G2 names Task 7, which doesn't exist"),
    (("**Covers:** AC1, AC-2", "**Covers:** AC1"), "coverage: AC2 is in the spec and in no task's **Covers:**"),
    (("**Risk:** Low", "**Risk:** Medium"), "a Medium or High plan needs a `## Risk register`"),
    (("**Trust boundary:** unchanged", "**Trust boundary:** changed"), "no `## Trust-boundary table`"),
])
def test_each_rule_fails_on_its_own(tmp_path: Path, change: tuple[str, str], expected: str) -> None:
    old, new = change
    assert old in GOOD
    result = run(tmp_path, GOOD.replace(old, new, 1), SPEC)
    assert result.returncode == 1
    assert expected in result.stdout


def test_a_contract_block_is_allowed(tmp_path: Path) -> None:
    plan = GOOD.replace("## Approach\n", "## Approach\n\n**Contract:** the stored line format, read by the export.\n\n"
                        "```text\nid<TAB>tags\n```\n")
    assert run(tmp_path, plan, SPEC).returncode == 0


def test_placeholders_inside_a_contract_block_are_not_flagged(tmp_path: Path) -> None:
    plan = GOOD.replace("## Approach\n", "## Approach\n\n**Contract:** marker text.\n\n```text\nTODO marker\n```\n")
    assert run(tmp_path, plan).returncode == 0


def test_no_tasks_and_no_checkpoints(tmp_path: Path) -> None:
    result = run(tmp_path, GOOD.split("## Checkpoints")[0])
    assert result.returncode == 1
    assert "no `### Task N:` heading" in result.stdout and "no `## Checkpoints` section" in result.stdout


def test_an_unreadable_file_exits_2(tmp_path: Path) -> None:
    result = subprocess.run([sys.executable, str(SCRIPT), str(tmp_path / "missing.md")], capture_output=True, text=True)
    assert result.returncode == 2
