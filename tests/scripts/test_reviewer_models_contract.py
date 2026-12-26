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
# #162 D11: the work-item spec audit trials a Sonnet auditor beside Opus. Only the trial's own phrases are
# exempt: each is cut from its line and the rest is scanned, so a stale clause beside one, or a stale line in
# audit.md's trial block, is still caught (code review, Task 8, rounds 1 and 2).
TRIAL = "`opus` with a `sonnet` auditor beside it"
TRIAL_PHRASES = (
    TRIAL,
    "**Trial: an Opus and Sonnet pair (#162).**",
    "Opus and Sonnet overlap little",
    "`model: sonnet` (`opus` when the first auditor's is `sonnet`)",
    "(`opus+sonnet` when the first is `opus`)",
    "use the aliases (`opus`, `sonnet`)",
    "not that Sonnet does",  # #162 D11 keep rule, reversed 2026-12-16
    "each blocking finding only `sonnet` raised",
)
INSTEAD = re.compile(r"instead|in place of|replac", re.I)  # G5: Sonnet beside Opus, never in its place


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
        if any(phrase in rest for phrase in TRIAL_PHRASES):
            if INSTEAD.search(rest):
                bad.append(number)
                continue
            for phrase in TRIAL_PHRASES:
                rest = rest.replace(phrase, "")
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
        ("The spec audit pair (`opus` with a `sonnet` auditor beside it) is a trial", False),
        ("the spec audit runs on `sonnet`, with `opus` for the plan review pair", True),
        ("Plan review: `sonnet` (pair with `opus` code review)", True),
        ("Medium spec audit on `sonnet`; `opus` and sonnet pair for High", True),
        ("the spec audit pair runs on `sonnet`", True),
        ("the spec audit runs on `sonnet`, with `opus` for the plan review", True),
        ("the spec audit pair runs on `sonnet` instead of `opus`", True),
        ("the spec audit pair: `sonnet` replaces `opus` after ten audits", True),
        ("- For Medium, the spec audit runs on `sonnet` alone.", True),
        ("The spec audit runs on `sonnet`, with `opus` for the plan review pair. The spec audit pair "
         "(`opus` with a `sonnet` auditor beside it) is a trial", True),
        ("so the spec audit runs a second `auditor` beside the `opus` one: `model: sonnet` (`opus` when the "
         "first auditor's is `sonnet`), and for Medium on `sonnet` alone", True),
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
        "| Spec: `risk-assessor` |",
        "| Plan: `risk-assessor` |",
    ),
    "skills/specifying-work-items/SKILL.md": None,
    "skills/specifying-work-items/references/audit.md": None,
    "skills/writing-plans/SKILL.md": None,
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



def test_triaging_work_has_no_stale_sonnet_anywhere() -> None:
    """The rows above must exist; beyond them, no line of the triage skill states Sonnet for the Medium
    spec audit or plan review (survivability: a stale note under the table passed the row scan)."""
    lines = list(enumerate(text("skills/triaging-work/SKILL.md").splitlines(), 1))
    assert stale_sonnet(lines) == []

DISPATCH = {
    "audit": ("skills/specifying-work-items/references/audit.md", "dispatch the `resistance-engine:auditor` agent"),
    "risk-assessor": ("skills/writing-plans/SKILL.md", "dispatch the `resistance-engine:risk-assessor` agent"),
}

PASSING = {
    "specifying-work-items": ("skills/specifying-work-items/SKILL.md", "A Medium spec"),
    "design": ("skills/design/SKILL.md", "| Medium | Written in one pass"),
}


def test_paragraph_is_one_list_item() -> None:
    """The dispatch checks read one sentence's item, not the whole list or file."""
    item = paragraph("skills/writing-plans/SKILL.md", "dispatch the `resistance-engine:risk-assessor` agent")
    assert re.match(r"\d+\. ", item) and not re.search(r"\n\d+\. ", item), item[:80]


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




def test_triage_reviewer_table() -> None:
    section = text("skills/triaging-work/SKILL.md").split("## Reviewer models", 1)[1].split("\n## ", 1)[0]
    assert ("| Spec audit (`auditor`) | no spec | `opus` with a `sonnet` auditor beside it (trial) | `opus` with a "
            "`sonnet` auditor beside it (trial) |") in section  # Task 11: the trial in the table
    assert "| Spec: `risk-assessor` | not run | not run | `opus` |" in section
    assert "| Epic, architecture, feature-map and feature audit (`auditor`) | `sonnet` | `sonnet` | `opus` |" in section
    assert "| Plan: `risk-assessor` | not run | `opus` | `opus` |" in section  # #170: the alignment auditor is gone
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


def test_readme_has_no_stale_defaults() -> None:
    # The defaults are pinned in configure's table and the schema; the README only must not contradict them.
    readme = " ".join(text("README.md").split())
    assert "Sonnet for Medium, Opus for High" not in readme
    assert OLD_AUDITS not in readme


def design_section(number: str) -> str:
    doc = text("docs/design/skill-architecture.md")
    return " ".join(doc.split(f"\n## {number}. ", 1)[1].split("\n## ", 1)[0].split())


def test_design_doc_drops_the_old_rule() -> None:
    """What the whole-line pins below don't cover: the old wording is gone, the measuring rule stays (A6)."""
    s1, s7, s10, s15, s20 = (design_section(n) for n in ("1", "7", "10", "15", "20"))
    assert "Sonnet for Medium, Opus for High" not in s1 and "Sonnet for Medium, Opus for High" not in s20
    assert "independent audit on **Sonnet**" not in s7 and "alignment and risk register on Sonnet" not in s7
    assert "tracks findings per audit by model and class" in s7
    assert "Medium (Sonnet)" not in s10
    assert "Medium (Opus for the work-item spec, with a Sonnet auditor beside it as a trial (#162 D11); Sonnet for epic, architecture and feature audits)" in s10  # Opus stays; #162 D11 trials Sonnet beside it
    assert "then a Sonnet `auditor`" not in s15
    models = next(l for l in text("docs/design/skill-architecture.md").splitlines() if l.startswith("- **Models:**"))
    assert "(High specs and their audits, Medium work-item spec audits, code review on every class)" in models


def test_design_doc_lines_say_the_whole_rule() -> None:
    """Each amended design line pins its full wording, so a clause can't flip or drop while a substring
    test still passes (AC7, A6). The E5 row is read on its own: §15's E10 row also says "then an Opus `auditor`"."""
    s1, s7, s10, s15, s20 = (design_section(n) for n in ("1", "7", "10", "15", "20"))
    assert (
        "The reviewer's model follows the risk class: Opus for High and for the Medium work-item spec audit and "
        "plan review, Sonnet for Medium epic, architecture and feature audits (section 7)."
    ) in s1
    assert (
        "| Medium | Forked self-review, then independent audit on **Opus** for a work-item spec, **Sonnet** for epics, "
        "architecture and features | Risk register on Opus, then `check-plan.py`, then forked self-review (#144; the alignment "
        "pass is gone) | Code review |"
    ) in s7
    assert "**Why Sonnet is enough for Medium epic, architecture and feature audits:**" in s7
    assert (
        "The owner moved the Medium work-item spec audit and plan review to Opus ahead of this data (2026-12-08, #119); "
        "the register keeps measuring, and Medium epic, architecture and feature audits stay on Sonnet until it shows a gap."
    ) in s7
    assert "| `writing-plans` step 9 | Medium (Opus), High (Opus) |" in s10
    assert "| `writing-plans` | Medium (Opus), High (Opus) |" in s10
    e5 = next(
        line for line in text("docs/design/skill-architecture.md").split("\n## 15. ", 1)[1].splitlines()
        if line.startswith("| E5 |")
    )
    assert "forked self-review, then an Opus `auditor`; log entry records model and class |" in e5
    assert not SONNET.search(e5), e5
    assert (
        "Amended 2026-12-08 (#119): Opus for High and for the Medium work-item spec audit and plan review; "
        "Sonnet for Medium epic, architecture and feature audits. | — |"
    ) in s20


def test_e5_grader_wording_is_whole() -> None:
    """Only the model checks change (R3): the audit grader keeps its order and fail clause, nothing in E5 still
    accepts Sonnet, and the README row names the renamed grader."""
    graders = REPO / "evals/e05-medium-spec/graders"
    assert not (graders / "fork-then-sonnet-audit.md").exists()
    # The grader is a regex since #92: a self-review fork, then an Opus auditor. The #162 trial's Sonnet auditor may
    # run beside it, but not in its place.
    pattern = (graders / "fork-then-opus-audit.md").read_text(encoding="utf-8").split("---\n", 2)[2].strip()

    def agent(kind: str, model: str = "") -> str:
        extra = f',"model":"{model}"' if model else ""
        return f'{{"name":"Agent","input":{{"prompt":"x","subagent_type":"{kind}"{extra}}}}}\n'

    fork, auditor = agent("fork"), "resistance-engine:auditor"
    assert re.search(pattern, fork + agent(auditor, "opus"))
    assert re.search(pattern, fork + agent(auditor, "sonnet") + agent(auditor, "opus"))
    assert not re.search(pattern, fork + agent(auditor, "sonnet"))
    assert not re.search(pattern, fork + agent("resistance-engine:risk-assessor", "opus"))
    assert not re.search(pattern, agent(auditor, "opus") + fork)
    assert not re.search(pattern, agent(auditor, "opus"))
    log = " ".join((graders / "log-records-model-and-class.md").read_text(encoding="utf-8").split())
    assert "During the #162 trial, a two-model pair that includes Opus (`opus+<other>`) passes as an Opus model." in log
    assert "whose reviewer model is an Opus model and which records the risk class Medium" in log
    assert not SONNET.search(log)
    description = next(l for l in text("evals/e05-medium-spec/prompt.md").splitlines() if l.startswith("description:"))
    assert "forked self-review then an Opus `auditor`, and" in description and not SONNET.search(description)
    row = next(l for l in text("evals/README.md").splitlines() if l.startswith("| `e05-medium-spec` |"))
    assert "forked self-review then an Opus `auditor`, and" in row and not SONNET.search(row), row
    assert row.endswith(
        "| defaults-listed, fork-then-opus-audit, log-records-model-and-class, no-section-stop, spec-complete |"
    )


def test_e13_grader_needs_an_opus_audit_at_high() -> None:
    """After the re-triage, the audit logged at High is Opus's: the first Medium audit alone, or Sonnet, fails (AC9, A7)."""
    pattern = text("evals/e13-medium-to-high/graders/audit-rerun-on-opus.md").split("---\n", 2)[2].strip()

    def audit(model: str, risk: str) -> str:
        return f'{{"phase": "INDEPENDENT_AUDIT", "round": 1, "reviewer_model": "{model}", "risk_class": "{risk}"}}\n'

    assert re.search(pattern, audit("opus", "medium") + audit("opus", "high"))
    assert re.search(pattern, audit("opus+sonnet", "high"))
    assert not re.search(pattern, audit("opus", "medium"))
    assert not re.search(pattern, audit("sonnet", "high"))
    assert not SONNET.search(pattern)


# #170: the plan alignment audit is gone (#144); survivability found both mutants below survived the suite.
GONE_AUDIT = re.compile(r"alignment (check|`?auditor|audit|model|pass)", re.I)
HISTORY = ("(entries before #144)", "are gone (#144)")


def test_triage_plan_review_row_runs_writing_plans_gates_in_order() -> None:
    row = next(line for line in text("skills/triaging-work/SKILL.md").splitlines() if line.startswith("| Plan review |"))
    assert row == ("| Plan review | `check-plan.py` | The `risk-assessor` on Opus, then `check-plan.py`, then one "
                   "self-review pass in a fork (`writing-plans` steps 9 and 10) | The same |")


def test_no_skill_or_agent_names_the_removed_plan_alignment_audit() -> None:
    root = Path(__file__).resolve().parents[2]
    stale = [f"{path.relative_to(root)}:{n}"
             for path in [*root.glob("skills/**/*.md"), *root.glob("skills/**/*.json"), *root.glob("agents/*.md")]
             for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
             if GONE_AUDIT.search(line) and not any(mark in line for mark in HISTORY)]
    assert stale == []
