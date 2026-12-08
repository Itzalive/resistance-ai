"""Contract tests: which model reviews Medium work (#119, #47 step 10 D9).

The routing is text the skills follow (spec A1), so these tests pin the text: no place states
Sonnet for the Medium work-item spec audit or plan review, each dispatch site names `opus` and
the `reviewer_models` override, and the docs agree.
"""

import json
import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]

SONNET = re.compile(r"sonnet", re.I)
REVIEWER = re.compile(r"spec audit|risk-assessor|alignment check|plan review", re.I)
OTHER_AUDITS = re.compile(r"\b(epic|architecture|feature)", re.I)
OVERRIDE = re.compile(r"reviewer_models\.medium: sonnet", re.I)
TIERS = ("fast", "standard", "strong")


def text(path: str) -> str:
    return (REPO / path).read_text(encoding="utf-8")


def paragraph(path: str, marker: str) -> str:
    """The blank-line-separated paragraph of `path` that contains `marker`; in a numbered list,
    only the item that contains it."""
    for para in re.split(r"\n\s*\n", text(path)):
        if marker in para:
            items = re.split(r"\n(?=\d+\. )", para)
            return next(item for item in items if marker in item)
    raise AssertionError(f"{path}: no paragraph contains {marker!r}")


def stale_sonnet(lines: list[tuple[int, str]]) -> list[int]:
    """Line numbers that state Sonnet other than as an override value, for the epic,
    architecture or feature audits, or for executor tiers (spec AC6, D2)."""
    bad = []
    for number, line in lines:
        rest = OVERRIDE.sub("", line)
        if not SONNET.search(rest):
            continue
        if not REVIEWER.search(rest):
            if OTHER_AUDITS.search(rest) and re.search(r"\baudits?\b", rest, re.I):
                continue
            if all(re.search(rf"\b{tier}\b", rest, re.I) for tier in TIERS):
                continue
        bad.append(number)
    return bad


@pytest.mark.parametrize(
    ("line", "flagged"),
    [
        ("the `auditor` on Sonnet", True),
        ("`sonnet` for Medium, `opus` for High", True),
        ("SONNET for the plan review", True),
        ("the spec audit runs on Sonnet, like the feature audits", True),
        ("Plan review on sonnet; epic audits too", True),
        ("standard = Sonnet", True),
        ("the `auditor` on Sonnet (see the architecture model)", True),
        ("Epic, architecture, feature-map and feature audit (`auditor`) | `sonnet`", False),
        ("set `reviewer_models.medium: sonnet` to turn it back", False),
        ("on Claude: fast = Haiku, standard = Sonnet, strong = Opus", False),
        ("the `auditor` on Opus", False),
        ("the `risk-assessor` on Sonnet, like the epic audits", True),
        ("the alignment check on Sonnet, like the feature audits", True),
        ("fast, standard and strong tiers; the plan review on Sonnet", True),
        ("EPIC AUDITS run on Sonnet", False),
        ("FAST = Haiku, STANDARD = Sonnet, STRONG = Opus", False),
        ("set `REVIEWER_MODELS.MEDIUM: SONNET` to turn it back", False),
    ],
)
def test_scanner_flags_and_exempts(line: str, flagged: bool) -> None:
    assert (stale_sonnet([(1, line)]) == [1]) is flagged


# Files AC6 scans. A tuple of row prefixes limits the scan to those rows.
SCANNED: dict[str, tuple[str, ...] | None] = {
    "skills/triaging-work/SKILL.md": (
        "| Spec review |",
        "| Plan review |",
        "| Spec audit (`auditor`) |",
        "| Plan: `risk-assessor` and alignment `auditor` |",
    ),
    "skills/specifying-work-items/SKILL.md": None,
    "skills/specifying-work-items/references/audit.md": None,
    "skills/writing-plans/SKILL.md": None,
    "skills/writing-plans/references/alignment.md": None,
    "skills/writing-plans/plan-document-reviewer-prompt.md": None,
    "skills/design/SKILL.md": None,
}


@pytest.mark.parametrize("path", sorted(SCANNED))
def test_no_stale_sonnet(path: str) -> None:
    rows = SCANNED[path]
    lines = [
        (n, line)
        for n, line in enumerate(text(path).splitlines(), 1)
        if rows is None or line.startswith(rows)
    ]
    if rows is not None:
        assert len(lines) == len(rows), f"{path}: expected rows {rows}"
    assert stale_sonnet(lines) == [], f"{path}: Medium is Opus for the spec audit and plan review (#119)"


DISPATCH = {
    "audit": ("skills/specifying-work-items/references/audit.md", "dispatch the `resistance-engine:auditor` agent"),
    "risk-assessor": ("skills/writing-plans/SKILL.md", "dispatch the `resistance-engine:risk-assessor` agent"),
    "alignment": ("skills/writing-plans/references/alignment.md", "**Reviewer:**"),
    "plan-reviewer-prompt": ("skills/writing-plans/plan-document-reviewer-prompt.md", "**Dispatch:**"),
}

PASSING = {
    "specifying-work-items": ("skills/specifying-work-items/SKILL.md", "A Medium spec"),
    "design": ("skills/design/SKILL.md", "| Medium | Written in one pass"),
}


def test_paragraph_is_one_list_item() -> None:
    """The dispatch checks read one sentence's item, not the whole list or file."""
    item = paragraph("skills/writing-plans/SKILL.md", "dispatch the `resistance-engine:risk-assessor` agent")
    assert re.match(r"\d+\. ", item) and not re.search(r"\n\d+\. ", item), item[:80]
    para = paragraph("skills/writing-plans/references/alignment.md", "**Reviewer:**")
    assert para.startswith("**Reviewer:**"), para[:80]


@pytest.mark.parametrize("site", sorted(DISPATCH))
def test_dispatch_site_names_opus_and_the_override(site: str) -> None:
    path, marker = DISPATCH[site]
    para = " ".join(paragraph(path, marker).split())
    assert "`opus` for Medium" in para, f"{path}: the dispatch sentence names `opus` for Medium"
    assert "reviewer_models" in para and ".claude/resistance-engine.json" in para, (
        f"{path}: the dispatch sentence names the override, because triaging-work may not be loaded"
    )


@pytest.mark.parametrize("site", sorted(PASSING))
def test_passing_mention_defers_to_triage(site: str) -> None:
    path, marker = PASSING[site]
    para = paragraph(path, marker)
    if para.lstrip().startswith("|"):
        para = next(line for line in para.splitlines() if marker in line)
    assert "`resistance-engine:triaging-work`'s \"Reviewer models\"" in " ".join(para.split()), path


def test_plan_reviewer_prompt_model_line() -> None:
    """The code block's `model:` line is what the dispatcher copies; it names the override too (rule 4, AC5)."""
    line = next(l for l in text("skills/writing-plans/plan-document-reviewer-prompt.md").splitlines() if l.strip().startswith("model:"))
    assert "opus" in line and "reviewer_models" in line, line


def test_triage_reviewer_table() -> None:
    section = text("skills/triaging-work/SKILL.md").split("## Reviewer models", 1)[1].split("\n## ", 1)[0]
    assert "| Spec audit (`auditor`) | no spec | `opus` | `opus` |" in section
    assert "| Epic, architecture, feature-map and feature audit (`auditor`) | `sonnet` | `sonnet` | `opus` |" in section
    assert "| Plan: `risk-assessor` and alignment `auditor` | not run | `opus` | `opus` |" in section
    assert "| Code review (`code-reviewer`) | `opus` | `opus` | `opus` |" in section
    assert "never the code reviewer's" in section


DEFAULTS = "`opus` for High and for the Medium work-item spec audit and plan review"
OLD_AUDITS = "`sonnet` for Low and Medium audits"


def test_configure_defaults_text() -> None:
    row = next(l for l in text("skills/configure/SKILL.md").splitlines() if l.lstrip().startswith("| `reviewer_models` |"))
    assert row.startswith("   | `reviewer_models` |"), "the row keeps the table's three-space indent inside its numbered item"
    assert DEFAULTS in row
    assert "`sonnet` for Low and Medium epic, architecture and feature audits" in row
    assert "never code review, which stays `opus`" in row
    assert OLD_AUDITS not in row
    assert "lowering Medium to `sonnet` is the owner's own edit" in row


def test_schema_describes_the_defaults() -> None:
    models = json.loads(text("skills/configure/schema.json"))["keys"]["reviewer_models"]
    assert DEFAULTS in models["description"]
    assert "code review stays on Opus" in models["description"]
    medium = models["properties"]["medium"]["description"]
    assert "spec audit and plan review (default `opus`)" in medium
    assert "epic, architecture and feature audits (default `sonnet`)" in medium
    assert OLD_AUDITS not in json.dumps(models)


def test_readme_defaults() -> None:
    readme = " ".join(text("README.md").split())
    assert "Sonnet for Medium, Opus for High" not in readme
    assert OLD_AUDITS not in readme
    assert "Opus for High and for the Medium work-item spec audit and plan review" in readme
    assert DEFAULTS in readme and "code review is always Opus" in readme


def design_section(number: str) -> str:
    doc = text("docs/design/skill-architecture.md")
    return " ".join(doc.split(f"\n## {number}. ", 1)[1].split("\n## ", 1)[0].split())


def test_design_doc_sections() -> None:
    s1, s7, s10, s15, s20 = (design_section(n) for n in ("1", "7", "10", "15", "20"))
    assert "Opus for High and for the Medium work-item spec audit and plan review" in s1
    assert "Sonnet for Medium, Opus for High" not in s1 and "Sonnet for Medium, Opus for High" not in s20
    assert "independent audit on **Sonnet**" not in s7 and "alignment and risk register on Sonnet" not in s7
    assert "independent audit on **Opus** for a work-item spec" in s7
    assert "tracks findings per audit by model and class" in s7
    assert "ahead of this data (2026-12-08, #119)" in s7
    assert "Medium (Sonnet)" not in s10
    assert "Medium (Opus for the work-item spec; Sonnet for epic, architecture and feature audits)" in s10
    assert "then a Sonnet `auditor`" not in s15 and "then an Opus `auditor`" in s15
    assert "Amended 2026-12-08 (#119): Opus for High and for the Medium work-item spec audit and plan review" in s20


def test_e5_graders_expect_opus() -> None:
    graders = REPO / "evals/e05-medium-spec/graders"
    assert not (graders / "fork-then-sonnet-audit.md").exists()
    audit = (graders / "fork-then-opus-audit.md").read_text(encoding="utf-8")
    assert "`model: opus`" in audit and "an audit on Sonnet" in audit
    assert "Opus model" in (graders / "log-records-model-and-class.md").read_text(encoding="utf-8")
    assert "then an Opus `auditor`" in text("evals/e05-medium-spec/prompt.md")


def test_e13_grader_requires_a_high_audit_on_opus() -> None:
    grader = text("evals/e13-medium-to-high/graders/audit-rerun-on-opus.md")
    assert "`model: opus`" in grader and "--risk-class high" in grader
    assert "only the first Medium audit" in grader
    assert "only on Sonnet" not in grader
