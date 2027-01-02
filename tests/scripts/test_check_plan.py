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


REGISTER = ("## Risk register\n\n| id | Risk | Class | Mitigation |\n|---|---|---|---|\n| R1 | Slow list | Low | none |\n\n")
THREATS = "| Property | Control in place | Gap |\n|---|---|---|\n| Integrity | the owner check | none |\n\n"


@pytest.mark.parametrize("risk", ["Low", "High"])
@pytest.mark.parametrize("body, fails", [
    (REGISTER, False),
    ("## Threat model\n\n" + THREATS + REGISTER, False),
    (REGISTER + THREATS, True),
    ("## Risk register\n\n" + THREATS, True),
    (REGISTER + "## Risk register (part 2)\n\n" + THREATS, True),
    (REGISTER + THREATS.replace("Gap", "Classification"), True),
    (REGISTER + THREATS.replace("Gap", "Gap \\| Class"), True),
])
def test_every_table_under_the_register_has_a_class_column(tmp_path: Path, body: str, fails: bool, risk: str) -> None:
    # #203: phase-gate.py can't read one without it, and this runs while the plan is still being written.
    result = run(tmp_path, GOOD.replace("**Risk:** Low", f"**Risk:** {risk}").replace("## Checkpoints", body + "## Checkpoints"))
    assert result.returncode == int(fails), result.stdout
    assert ("the table under `## Risk register` that starts 'Property' has no Class column" in result.stdout) is fails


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


def test_ids_cited_outside_the_criteria_sections_are_not_required(tmp_path: Path) -> None:
    # Code review #144: an id in the decision log or prose isn't a criterion of this spec.
    spec = SPEC + "\n## Decision log\n\nD1 drops AC9 from the earlier draft; see MNC7 of the epic.\n"
    assert run(tmp_path, GOOD, spec).returncode == 0


def test_a_spec_with_no_criteria_section_is_read_whole(tmp_path: Path) -> None:
    result = run(tmp_path, GOOD, "AC1 AC2 AC3 AC4 MNC1\n")
    assert result.returncode == 1 and "coverage: AC4" in result.stdout


def test_a_second_design_for_one_spec_is_a_missed_shard(tmp_path: Path) -> None:
    # #162 point 3 reverses #144's `**Covered elsewhere:**`: a spec that needs more than one design document is a
    # missed shard, and goes back to the shard step instead of splitting into plans.
    spec = SPEC.replace("- AC3 Given ...\n", "- AC3 Given ...\n- AC4 Given ...\n")
    assert "coverage: AC4" in run(tmp_path, GOOD, spec).stdout
    plan = GOOD.replace("## Approach\n", "**Covered elsewhere:** AC4 (plan 2 of this spec)\n\n## Approach\n")
    result = run(tmp_path, plan, spec)
    assert result.returncode == 1
    assert "shard step" in result.stdout and "coverage: AC4" not in result.stdout, result.stdout


KNOWN = SPEC + "\n## Known issues\n\n- K1: the audit found the export's column order unstated (minor).\n- K2: wording.\n"


def test_each_known_issue_the_spec_hands_down_is_named_in_the_design(tmp_path: Path) -> None:
    # #162 Audit rule 2: findings that don't touch intent are recorded and settled in the design.
    result = run(tmp_path, GOOD, KNOWN)
    assert result.returncode == 1
    assert "known issue: K1" in result.stdout and "known issue: K2" in result.stdout, result.stdout
    plan = GOOD.replace("## Checkpoints", "## Known issues\n\n- K1: fixed in Task 3.\n- K2: kept: wording only.\n\n## Checkpoints")
    assert run(tmp_path, plan, KNOWN).returncode == 0


def test_a_known_issue_id_cited_outside_its_section_is_not_one(tmp_path: Path) -> None:
    spec = SPEC.replace("- MNC1 ...", "- MNC1 ... (see K7 in another spec)")
    assert run(tmp_path, GOOD, spec).returncode == 0


def test_a_table_inside_a_task_is_not_a_checkpoint_group(tmp_path: Path) -> None:
    plan = GOOD.replace("**Covers:** AC3\n", "**Covers:** AC3\n\n| Caller | What changes |\n|---|---|\n| G9 | 1 |\n")
    assert run(tmp_path, plan, SPEC).returncode == 0


def test_a_plan_with_no_spec_needs_assumptions(tmp_path: Path) -> None:
    plan = GOOD.replace("**Spec:** docs/specs/tags.md — decisions applied: D1", "**Spec:** none")
    result = run(tmp_path, plan)
    assert result.returncode == 1 and "needs a `## Assumptions` table" in result.stdout
    plan = plan.replace("## Checkpoints", "## Assumptions\n\n| Id | Assumption |\n|---|---|\n| A1 | x |\n\n## Checkpoints")
    assert run(tmp_path, plan).returncode == 0


def test_suffixed_ids_and_subheadings_are_criteria(tmp_path: Path) -> None:
    # Code review round 2: `AC5a` ids and criteria under a `###` subheading were silently not required.
    spec = SPEC.replace("- AC3 Given ...\n", "- AC3 Given ...\n\n### Errors\n\n- AC3a Given ...\n")
    assert "coverage: AC3a" in run(tmp_path, GOOD, spec).stdout
    assert run(tmp_path, GOOD.replace("**Covers:** AC3\n", "**Covers:** AC3, AC3a\n"), spec).returncode == 0


def test_a_known_issue_is_matched_as_a_whole_id(tmp_path: Path) -> None:
    # Naming K10 does not name K1 (fault: substring match).
    spec = SPEC + "\n## Known issues\n\n" + "".join(f"- K{n}: finding {n}.\n" for n in range(1, 11))
    named = "".join(f"- K{n}: kept.\n" for n in range(2, 11))
    plan = GOOD.replace("## Checkpoints", f"## Known issues\n\n{named}\n## Checkpoints")
    result = run(tmp_path, plan, spec)
    assert "known issue: K1 " in result.stdout and "known issue: K10" not in result.stdout, result.stdout


@pytest.mark.parametrize("heading", ["## 12. Known issues", "## Known Issues", "## 12. `Known issues`"])
def test_a_numbered_or_capitalised_known_issues_heading_is_read(tmp_path: Path, heading: str) -> None:
    # Spec headings are numbered in this repo's specs ("## 5. Future work"); check-spec.py matches them, so
    # check-plan.py must too, or the known-issues check silently passes.
    result = run(tmp_path, GOOD, SPEC + f"\n{heading}\n\n- K1: wording.\n")
    assert result.returncode == 1 and "known issue: K1" in result.stdout, result.stdout


def test_known_issues_under_a_third_level_heading_are_read(tmp_path: Path) -> None:
    # Code review of #162: a spec that nests `### Known issues` under another section still hands its K ids down.
    spec = SPEC + "\n## Review\n\n### Known issues\n\n- K1: the export name is long.\n\n## Decision log\n"
    result = run(tmp_path, GOOD, spec)
    assert "known issue: K1 " in result.stdout, result.stdout


def test_known_issues_written_as_subheadings_are_read(tmp_path: Path) -> None:
    spec = SPEC + "\n## Known issues\n\n### K1: the export name is long\n\nKept.\n\n## Decision log\n"
    assert "known issue: K1 " in run(tmp_path, GOOD, spec).stdout
