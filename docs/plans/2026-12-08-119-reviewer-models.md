# Reviewer models: Opus for the Medium spec audit and plan review — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use resistance-engine:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Route the Medium work-item spec audit and the Medium plan review (risk-assessor and alignment auditor) to `opus`, keep Medium epic, architecture and feature audits on `sonnet`, and make every place that states the model say so, pinned by contract tests (#119, #47 step 10 D9).

**Architecture:** No architecture model applies (the repo's `docs/architecture` holds no element for skill text). The change is text the skills follow (spec A1), so each task edits one or two skill or doc files and adds the contract assertions that pin them, in one new module, `tests/scripts/test_reviewer_models_contract.py`. Its scanner (AC6) is built in Task 1 and gains files task by task, so every commit is green.

**Tech Stack:** Markdown skills, JSON schema, pytest, `claude plugin eval` (E5, E13).

**Spec:** `docs/specs/2026-12-07-119-reviewer-models.md` — decisions applied: D1, D2

**Open decisions:** none

**Size:** 9 tasks, 2 entry paths (a skill dispatching a reviewer: the `specifying-work-items` audit and the `writing-plans` plan review), about 560 lines (reported, not a target)

**Trust boundary:** unchanged

**Risk:** High (risk-assessor, Opus, 2026-12-08: R1 is High by the `RISK.md` floor; no class change) — lenses: test-integrity, ai-and-model, agent-actions; assumptions: spec A1–A7 (in the spec)

### Risk & Confidence Assessment

**Confidence:** 85% — the text edits are fully written out; the unknowns are the eval runs.

**Complexity Risk:** Low — one model alias per site; the scanner is the only logic, and Task 1 unit-tests it.

**Environmental Risk:** Medium — driving variable: the E5 and E13 runs need a working bwrap/socat sandbox (installed at `/usr/bin/bwrap` and `/usr/bin/socat`, not yet exercised) and a `.venv`-free copy of the tree.

**Main failure modes:** R2 (the evals grade an old grader), R3 (windowed trace judges), R5 (a positive check that passes on text already there), R11 (a stale Sonnet line outside the scanned files).

**Unknown variables:**
- Whether the eval sandbox works here: `bubblewrap` and `socat` are now installed (`/usr/bin/bwrap`, `/usr/bin/socat`), not yet exercised (Low: Task 9's merge condition covers a failure).
- Whether E5's Sonnet run still classifies the case Medium (earlier baselines show over-classification to High: `docs/evidence/baselines.md:373, :576, :799`); Low: the owner rule in those baselines accepts it, and Task 9 records it.

## Risk register

From the `resistance-engine:risk-assessor` (Opus, fresh context, 2026-12-08), against `41603da`. Medium and Low mitigations are applied in the tasks named.

| id | Risk | Lens | I × L | Class | Mitigation | Status |
|---|---|---|---|---|---|---|
| R1 | The plan edits `RISK.md` gate paths (`triaging-work`, `configure`); on release every plugin user's Medium spec audit and plan review moves to Opus at higher cost (spec R4) | overlay match; ai-and-model | 2×3 | High (floor) | D1 and `[SPEC-APPROVED]` cover the decision; the owner approves the merge, opt-out `reviewer_models.medium: sonnet` | Owner decides at merge |
| R2 | The evals run before the E13 grader is committed, so they grade the old body | test-integrity; agent-actions | 2×3 capped | Medium | Task 9 commits (Step 5) before the evals (Step 6) and records the SHA | Mitigated |
| R3 | AC8/AC9 rest on `llm` trace judges that see only the first and last 12 events (#92) | test-integrity | 2×2 | Medium | Task 9 reads each kept trace for `model: opus` and `--risk-class`, and the PR says the verdicts are windowed judges checked against the trace; converting them is #92's | Mitigated |
| R4 | Task 8 renames a `TRACE_JUDGES_TO_CONVERT` entry, a list that says never add | test-integrity | 1×3 | Medium | Spec A3 approved the rename; the set's size is unchanged; Task 8's commit cites A3 | Mitigated |
| R5 | A positive check passes on text already in the paragraph (`triaging-work` at `specifying-work-items/SKILL.md:95`; the whole numbered list in `writing-plans`) | test-integrity | 2×2 | Medium | `paragraph()` returns the list item; the passing-mention test checks the contiguous phrase; Task 2 gains the mutation | Mitigated |
| R6 | The eval commands omit `--judge-model sonnet` (`evals/GRADERS.md:43`) | ai-and-model | 2×2 | Medium | Added to both commands | Mitigated |
| R7 | The evals may not run, so the PR reaches the owner without behavioural evidence | evidence | 2×3 capped | Medium | Task 9's merge condition: no merge until the evals run or the owner accepts the gap in writing | Mitigated |
| R8 | Task 9 used relative paths and `apt-get install` without `update` | agent-actions | 2×1 | Low | Absolute paths; `apt-get update` first | Mitigated |
| R9 | Task 5's focused run missed `tests/test_configure.py`, which checks the schema's descriptions | test-integrity | 1×2 | Low | Added to Task 5 Step 4 | Mitigated |
| R10 | The plan changes two gate tests' expectations (`test_assessing_risk_contract.py:164`, `test_review_contexts.py:73`) | test-integrity | 1×2 | Low | Each new assert pins the new rule and cites D1 or A3; the reviewer confirms `specifying-epics` keeps both asserts | Mitigated |
| R11 | A Sonnet line for the Medium spec audit or plan review survives outside the scanned files | correctness | 1×2 | Low | A repo-wide `rg -i sonnet` found only intended survivors; Tasks 6–7 pin the README and design doc | Mitigated |
| R12 | The second model's view (Opus author, Sonnet auditor) is lost | ai-and-model | 1×2 | Low | Accepted under D1 (spec R5) | Accepted |

---

## Caller and test sweep

Searched: `skills/`, `agents/`, `hooks/`, `tests/`, `evals/`, `docs/design/`, `README.md`, `AGENTS.md` with
`rg -n -i "sonnet"`, `rg -n "fork-then-sonnet-audit"`, `rg -n "reviewer_models"`, `rg -n "\`sonnet\` for Medium"`.
`docs/evidence/` and `docs/specs/`, `docs/plans/` are history and stay as written.

| Changed | Caller, test, fake, mock or assert | Kind | Task | Literal edit |
|---|---|---|---|---|
| Medium spec audit model | `skills/triaging-work/SKILL.md:41` gate-table Spec review row | doc | 1 | Medium cell: `Self-review in a fork, then the \`auditor\` on Opus (\`APPROVED - INDEPENDENT AUDIT\`)` |
| Medium plan review model | `skills/triaging-work/SKILL.md:43` Plan review row | doc | 1 | Medium cell: `Self-review in a fork, then the \`risk-assessor\` and the alignment \`auditor\` on Opus` |
| same | `skills/triaging-work/SKILL.md:56` Spec audit row | doc | 1 | `\| Spec audit (\`auditor\`) \| no spec \| \`opus\` \| \`opus\` \|` |
| same | `skills/triaging-work/SKILL.md:58` Plan row | doc | 1 | `\| Plan: \`risk-assessor\` and alignment \`auditor\` \| not run \| \`opus\` \| \`opus\` \|` |
| same | `skills/specifying-work-items/references/audit.md:7` | dispatch site | 2 | `` `opus` for Medium and High, unless `reviewer_models` in `.claude/resistance-engine.json` sets a model for the class `` |
| same | `skills/specifying-work-items/SKILL.md:98` | passing mention | 2 | `its audit (on the model \`resistance-engine:triaging-work\`'s "Reviewer models" names) pass` |
| same | `tests/scripts/test_assessing_risk_contract.py:164` asserts "`sonnet` for Medium, `opus` for High" | assert | 2 | `assert "\`opus\` for Medium and High" in workflow` |
| same | `tests/test_review_contexts.py:73` asserts `` `sonnet` `` and `` `opus` `` in each split audit.md | assert | 2 | split by skill (Task 2 code) |
| same | `skills/writing-plans/SKILL.md:29` step 9 | dispatch site | 3 | `` (`model`: `opus` for Medium and High, or `reviewer_models` in `.claude/resistance-engine.json` for the class) `` |
| same | `skills/writing-plans/references/alignment.md:11-13` | dispatch site | 3 | `` (`opus` for Medium and High, or `reviewer_models` in `.claude/resistance-engine.json` for the class) `` |
| same | `skills/writing-plans/plan-document-reviewer-prompt.md:11-12` | dispatch site | 4 | `` (`opus` for Medium and High, unless `reviewer_models` in `.claude/resistance-engine.json` sets a model for the class) `` |
| same | `skills/writing-plans/plan-document-reviewer-prompt.md:18` | dispatch block | 4 | `  model: [opus, or the class's reviewer_models value]` |
| same | `skills/design/SKILL.md:25` Medium row | passing mention | 4 | Review cell: `Self-review in a fork, then the \`auditor\` on the model \`resistance-engine:triaging-work\`'s "Reviewer models" names (Opus)` |
| defaults text | `skills/configure/SKILL.md:49` | doc | 5 | row text in Task 5 |
| same | `skills/configure/schema.json:36,39` | doc (JSON) | 5 | descriptions in Task 5 |
| same | `README.md:13`, `README.md:154` | doc | 6 | text in Task 6 |
| same | `docs/design/skill-architecture.md:38` (§1), `:313-325` (§7), `:549, :552, :553` (§10), `:712` (§15), `:821` (Q1) | doc | 7 | text in Task 7 |
| E5 grader name | `evals/e05-medium-spec/graders/fork-then-sonnet-audit.md` | eval grader | 8 | `git mv` to `fork-then-opus-audit.md`, body in Task 8 |
| same | `tests/test_eval_graders.py:429` `TRACE_JUDGES_TO_CONVERT` entry | assert | 8 | `"e05-medium-spec/fork-then-opus-audit",` (a rename: the set's size is unchanged, so `test_no_new_trace_judges` and `test_trace_judge_allow_list_has_no_stale_entries` stay green) |
| same | `evals/README.md:99` E5 row | doc | 8 | `forked self-review then an Opus \`auditor\`` and graders `defaults-listed, fork-then-opus-audit, log-records-model-and-class, no-section-stop, spec-complete` |
| E5 description | `evals/e05-medium-spec/prompt.md:2` | eval | 8 | `forked self-review then an Opus \`auditor\`` |
| E5 log grader | `evals/e05-medium-spec/graders/log-records-model-and-class.md:8` | eval grader | 8 | `reviewer model is an Opus model` |
| E13 grader | `evals/e13-medium-to-high/graders/audit-rerun-on-opus.md:6` | eval grader | 9 | body in Task 9 |

No script or hook reads a model per class (spec C1: `rg -n reviewer_models skills/*/scripts hooks` is empty), so no code caller moves.

## Checkpoints

| Checkpoint | After task | Tasks covered | Reviewer looks at |
|---|---|---|---|
| C1 | 3 | 1–3 | Task 1 items 1–4, Task 2 items 1–3 (item 3 by reading: the `specifying-epics` assert line is there), Task 3 items 1–2; full suite (Tasks 1–2 change shared asserts) |
| C2 | 6 | 4–6 | Task 4 items 1–2, Task 5 items 1–2, Task 6 item 1; focused tests |
| C3 | 9 | 7–9 | Task 7 items 1–2, Task 8 items 1–2, Task 9 item 1; full suite, then the E5 and E13 runs |

---

### Task 1: The scanner and `triaging-work`'s tables

**Tier:** standard — High path (`skills/triaging-work/**`); every edit is written out, but the scanner's exemptions need care.

**Files:**
- Create: `tests/scripts/test_reviewer_models_contract.py`
- Modify: `skills/triaging-work/SKILL.md:41,43,56,58,61`

**Callers that move with this task:** sweep rows for `triaging-work/SKILL.md:41,43,56,58`.

**Reviewer looks at:**
1. The case-blind match — mutation: drop `re.I` from `SONNET` — killed by: `test_scanner_flags_and_exempts` (case "Sonnet").
2. The epic exemption must not cover a reviewer line — mutation: test `OTHER_AUDITS` before `REVIEWER` (exempt whenever an epic word appears) — killed by: `test_scanner_flags_and_exempts` (case "the spec audit runs on Sonnet, like the feature audits").
3. The executor-tier exemption needs all three tiers — mutation: `all(...)` → `any(...)` — killed by: `test_scanner_flags_and_exempts` (case "standard = Sonnet" alone).
4. The Spec audit row's Medium cell — mutation: leave `` `sonnet` `` in line 56 — killed by: `test_no_stale_sonnet[skills/triaging-work/SKILL.md]` and `test_triage_reviewer_table`.

- Satisfies Spec AC: AC1–AC4 (the table every skill reads), AC6 (scanner, triaging rows)
- Decisions applied: D1, D2
- **Test retention:** Permanent

- [ ] **Step 1: write RED tests**

```python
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


def test_triage_reviewer_table() -> None:
    section = text("skills/triaging-work/SKILL.md").split("## Reviewer models", 1)[1].split("\n## ", 1)[0]
    assert "| Spec audit (`auditor`) | no spec | `opus` | `opus` |" in section
    assert "| Epic, architecture, feature-map and feature audit (`auditor`) | `sonnet` | `sonnet` | `opus` |" in section
    assert "| Plan: `risk-assessor` and alignment `auditor` | not run | `opus` | `opus` |" in section
    assert "| Code review (`code-reviewer`) | `opus` | `opus` | `opus` |" in section
    assert "never the code reviewer's" in section
```

- [ ] **Step 2: run RED**

Run: `uv run pytest -q tests/scripts/test_reviewer_models_contract.py`
Expected: the eleven scanner cases PASS; `test_no_stale_sonnet[skills/triaging-work/SKILL.md]` FAILS listing lines 41, 43, 56, 58; `test_triage_reviewer_table` FAILS on the Spec audit row.

- [ ] **Step 3: GREEN — edit `skills/triaging-work/SKILL.md`**

Line 41, Medium cell: `Self-review in a fork, then the \`auditor\` on Sonnet (\`APPROVED - INDEPENDENT AUDIT\`)` → `Self-review in a fork, then the \`auditor\` on Opus (\`APPROVED - INDEPENDENT AUDIT\`)`.
Line 43, Medium cell: `... the alignment \`auditor\` on Sonnet` → `... the alignment \`auditor\` on Opus`.
Line 56: `| Spec audit (\`auditor\`) | no spec | \`sonnet\` | \`opus\` |` → `| Spec audit (\`auditor\`) | no spec | \`opus\` | \`opus\` |`.
Line 58: `| Plan: \`risk-assessor\` and alignment \`auditor\` | not run | \`sonnet\` | \`opus\` |` → `| Plan: \`risk-assessor\` and alignment \`auditor\` | not run | \`opus\` | \`opus\` |`.
Line 61, replace `that model replaces the audit, risk-assessor and alignment model for its class.` with `that model replaces the audit, risk-assessor and alignment model for its class, never the code reviewer's. Medium work-item specs and plans moved to Opus on 2026-12-08 (#119); Medium epic, architecture and feature audits stay on Sonnet.`

- [ ] **Step 4: run GREEN and the tests that read this file**

Run: `uv run pytest -q tests/scripts/test_reviewer_models_contract.py tests/test_review_contexts.py tests/scripts/test_assessing_risk_contract.py`
Expected: PASS

- [ ] **Step 5: REFACTOR** — none planned; re-run Step 4 after any wording change. Lint: `python3 skills/writing-skills/scripts/check-skill.py skills/triaging-work`.

- [ ] **Step 6: commit**

```bash
git add tests/scripts/test_reviewer_models_contract.py skills/triaging-work/SKILL.md
git commit -m "feat(119): triaging-work routes the Medium spec audit and plan review to Opus (#47 step 10 D9)"
```

### Task 2: `specifying-work-items`: the audit dispatch and its passing mention

**Tier:** fast — every edit and assert is written out.

**Files:**
- Modify: `skills/specifying-work-items/references/audit.md:7`, `skills/specifying-work-items/SKILL.md:96-99`
- Test: `tests/scripts/test_reviewer_models_contract.py`, `tests/scripts/test_assessing_risk_contract.py:164`, `tests/test_review_contexts.py:73`

**Callers that move with this task:** sweep rows `audit.md:7`, `specifying-work-items/SKILL.md:98`, `test_assessing_risk_contract.py:164`, `test_review_contexts.py:73`.

**Reviewer looks at:**
1. The dispatch sentence names the override — mutation: delete `.claude/resistance-engine.json` from `audit.md:7` — killed by: `test_dispatch_site_names_opus_and_the_override[audit]`.
2. The passing mention names the table, not just the skill — mutation: write `its audit (on the model "Reviewer models" names)` without the `resistance-engine:triaging-work` reference — killed by: `test_passing_mention_defers_to_triage[specifying-work-items]` (the contiguous phrase).
3. `specifying-epics` keeps its Sonnet check — mutation: in `test_review_contexts.py`, drop the `specifying-epics` branch's `` `sonnet` `` assert — killed by: none directly; the reviewer confirms the assert line is present for `specifying-epics` (an assert removal, not a behaviour mutation; R2).

- Satisfies Spec AC: AC1, AC6 (scan and positive checks for these files), A3
- Decisions applied: D1
- **Test retention:** Permanent

- [ ] **Step 1: write RED tests** — in `tests/scripts/test_reviewer_models_contract.py`.

**How to add entries:** `parametrize` reads `SCANNED`, `DISPATCH` and `PASSING` when the module loads, so add each entry inside the literal where it is defined, above the tests. Never use `.update()` or item assignment lower in the module: the new cases would never be collected.

Add to the `SCANNED` literal:

```python
    "skills/specifying-work-items/SKILL.md": None,
    "skills/specifying-work-items/references/audit.md": None,
```

Then, below `test_no_stale_sonnet`, add:

```python
DISPATCH = {
    "audit": ("skills/specifying-work-items/references/audit.md", "dispatch the `resistance-engine:auditor` agent"),
}

PASSING = {
    "specifying-work-items": ("skills/specifying-work-items/SKILL.md", "A Medium spec"),
}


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
    assert "`resistance-engine:triaging-work`'s \"Reviewer models\"" in " ".join(para.split()), path
```

In `tests/scripts/test_assessing_risk_contract.py:164` replace
`    assert "\`sonnet\` for Medium, \`opus\` for High" in workflow`
with
`    assert "\`opus\` for Medium and High" in workflow  # #119: Medium spec audits moved to Opus`

In `tests/test_review_contexts.py:73` replace
`        assert "\`sonnet\`" in audit and "\`opus\`" in audit`
with
```python
        assert "`opus`" in audit
        if skill == "specifying-epics":
            assert "`sonnet`" in audit  # Medium epic audits stay on Sonnet (#119 A4)
        else:
            assert "`sonnet`" not in audit.replace("reviewer_models.medium: sonnet", "")  # #119
```

- [ ] **Step 2: run RED**

Run: `uv run pytest -q tests/scripts/test_reviewer_models_contract.py tests/scripts/test_assessing_risk_contract.py tests/test_review_contexts.py`
Expected: FAIL — `test_no_stale_sonnet` for `specifying-work-items/SKILL.md` (line 98) and `audit.md` (line 7); `test_dispatch_site_names_opus_and_the_override[audit]`; `test_passing_mention_defers_to_triage[specifying-work-items]`; `test_stages_honour_the_recorded_class`; `test_each_workflow_self_reviews_in_a_fork_then_dispatches_the_auditor[specifying-work-items]`.

- [ ] **Step 3: GREEN**

`audit.md:7`: replace `setting \`model\` from the recorded class: \`sonnet\` for Medium, \`opus\` for High, unless \`.claude/resistance-engine.json\` sets \`reviewer_models\` for the class.` with `setting \`model\` from the recorded class: \`opus\` for Medium and High, unless \`reviewer_models\` in \`.claude/resistance-engine.json\` sets a model for the class.`

`specifying-work-items/SKILL.md:98`: replace `proceeds once its self-review and its Sonnet audit pass and its *applied unless` with `proceeds once its self-review and its audit (on the model \`resistance-engine:triaging-work\`'s "Reviewer models" names) pass and its *applied unless`; rewrap the paragraph at the file's width.

- [ ] **Step 4: run GREEN and callers**

Run: `uv run pytest -q tests/scripts/test_reviewer_models_contract.py tests/scripts/test_assessing_risk_contract.py tests/test_review_contexts.py`
Expected: PASS

- [ ] **Step 5: REFACTOR** — `python3 skills/writing-skills/scripts/check-skill.py skills/specifying-work-items`; re-run Step 4.

- [ ] **Step 6: commit**

```bash
git add skills/specifying-work-items/references/audit.md skills/specifying-work-items/SKILL.md tests/scripts/test_reviewer_models_contract.py tests/scripts/test_assessing_risk_contract.py tests/test_review_contexts.py
git commit -m "feat(119): the Medium spec audit dispatches on Opus and names the override (#47 step 10 D9)"
```

### Task 3: `writing-plans`: the risk-assessor and the alignment dispatch

**Tier:** fast — every edit is written out.

**Files:**
- Modify: `skills/writing-plans/SKILL.md:29`, `skills/writing-plans/references/alignment.md:11-13`
- Test: `tests/scripts/test_reviewer_models_contract.py`

**Callers that move with this task:** sweep rows `writing-plans/SKILL.md:29`, `alignment.md:11-13`.

**Reviewer looks at:**
1. The executor-tier line is exempt, the step-9 line is not — mutation: leave `` `sonnet` for Medium `` in line 29 — killed by: `test_no_stale_sonnet[skills/writing-plans/SKILL.md]` (line 182 stays and must not be flagged).
2. The alignment sentence spans lines 11–13 — mutation: drop `.claude/resistance-engine.json` from line 13 — killed by: `test_dispatch_site_names_opus_and_the_override[alignment]` (paragraph-level, per the amendment audit's advisory).

- Satisfies Spec AC: AC2, AC5, AC6
- Decisions applied: D1, D2
- **Test retention:** Permanent

- [ ] **Step 1: RED** — **How to add entries:** `parametrize` reads `SCANNED`, `DISPATCH` and `PASSING` when the module loads, so add each entry inside the literal where it is defined, above the tests. Never use `.update()` or item assignment lower in the module: the new cases would never be collected.

Add to the `SCANNED` literal:

```python
    "skills/writing-plans/SKILL.md": None,
    "skills/writing-plans/references/alignment.md": None,
```

Add to the `DISPATCH` literal:

```python
    "risk-assessor": ("skills/writing-plans/SKILL.md", "dispatch the `resistance-engine:risk-assessor` agent"),
    "alignment": ("skills/writing-plans/references/alignment.md", "**Reviewer:**"),
```

- [ ] **Step 2: run RED**

Run: `uv run pytest -q tests/scripts/test_reviewer_models_contract.py`
Expected: FAIL — `test_no_stale_sonnet` for `writing-plans/SKILL.md` lists `[29]` only (182 exempt), and for `alignment.md` lists `[12]`; `test_dispatch_site_names_opus_and_the_override[risk-assessor]` fails (no `reviewer_models`); `[alignment]` fails (no `` `opus` for Medium ``).

- [ ] **Step 3: GREEN**

`writing-plans/SKILL.md:29`: replace `(\`model\`: \`sonnet\` for Medium, \`opus\` for High, per \`resistance-engine:triaging-work\`'s "Reviewer models")` with `(\`model\`: \`opus\` for Medium and High, or \`reviewer_models\` in \`.claude/resistance-engine.json\`)` (no "for the class": the file must stay under check-skill's 20,000 bytes; it is 19,998 today).

`alignment.md:11-13`: replace `recorded class (\`sonnet\` for Medium, \`opus\` for High, or \`reviewer_models\` in\n\`.claude/resistance-engine.json\`).` with `recorded class (\`opus\` for Medium and High, or \`reviewer_models\` in\n\`.claude/resistance-engine.json\` for the class).`

- [ ] **Step 4: run GREEN and callers**

Run: `uv run pytest -q tests/scripts/test_reviewer_models_contract.py tests/test_review_contexts.py tests/scripts/test_writing_plans_contract.py`
Expected: PASS

- [ ] **Step 5: REFACTOR** — `python3 skills/writing-skills/scripts/check-skill.py skills/writing-plans`; re-run Step 4.

- [ ] **Step 6: commit**

```bash
git add skills/writing-plans/SKILL.md skills/writing-plans/references/alignment.md tests/scripts/test_reviewer_models_contract.py
git commit -m "feat(119): the Medium plan review dispatches on Opus and names the override (#47 step 10 D9)"
```

### Task 4: The plan reviewer's prompt and `design`'s passing mention

**Tier:** fast — every edit is written out.

**Files:**
- Modify: `skills/writing-plans/plan-document-reviewer-prompt.md:11-12,18`, `skills/design/SKILL.md:25`
- Test: `tests/scripts/test_reviewer_models_contract.py`

**Callers that move with this task:** sweep rows `plan-document-reviewer-prompt.md:11-12,18`, `design/SKILL.md:25`.

**Reviewer looks at:**
1. The code block's `model:` line — mutation: keep `[sonnet | opus, by class]` at line 18 — killed by: `test_no_stale_sonnet[skills/writing-plans/plan-document-reviewer-prompt.md]`.
2. `design`'s row defers — mutation: write `on Opus` without the `triaging-work` reference — killed by: `test_passing_mention_defers_to_triage[design]`.

- Satisfies Spec AC: AC2, AC6
- Decisions applied: D1
- **Test retention:** Permanent

- [ ] **Step 1: RED**

**How to add entries:** `parametrize` reads `SCANNED`, `DISPATCH` and `PASSING` when the module loads, so add each entry inside the literal where it is defined, above the tests. Never use `.update()` or item assignment lower in the module: the new cases would never be collected.

Add to the `SCANNED` literal:

```python
    "skills/writing-plans/plan-document-reviewer-prompt.md": None,
    "skills/design/SKILL.md": None,
```

Add `"plan-reviewer-prompt": ("skills/writing-plans/plan-document-reviewer-prompt.md", "**Dispatch:**"),` to the `DISPATCH` literal and `"design": ("skills/design/SKILL.md", "| Medium | Written in one pass"),` to the `PASSING` literal.

`paragraph()` on `design/SKILL.md` returns the table, so the test reads the Medium row. **Replace** the existing `test_passing_mention_defers_to_triage` with this one; don't add a second definition:

```python
@pytest.mark.parametrize("site", sorted(PASSING))
def test_passing_mention_defers_to_triage(site: str) -> None:
    path, marker = PASSING[site]
    para = paragraph(path, marker)
    if para.lstrip().startswith("|"):
        para = next(line for line in para.splitlines() if marker in line)
    assert "`resistance-engine:triaging-work`'s \"Reviewer models\"" in " ".join(para.split()), path
```

- [ ] **Step 2: run RED**

Run: `uv run pytest -q tests/scripts/test_reviewer_models_contract.py`
Expected: FAIL — scan of the prompt lists `[11, 18]`, of `design/SKILL.md` lists `[25]`; `[plan-reviewer-prompt]` and `[design]` positive checks fail.

- [ ] **Step 3: GREEN**

`plan-document-reviewer-prompt.md:11-12`: replace `(\`sonnet\` for\nMedium, \`opus\` for High).` with `(\`opus\` for\nMedium and High, unless \`reviewer_models\` in \`.claude/resistance-engine.json\` sets a model for the class).`
Line 18: `  model: [sonnet | opus, by class]` → `  model: [opus, or the class's reviewer_models value]`.

`design/SKILL.md:25`, Review cell: `Self-review in a fork, then the \`auditor\` on Sonnet` → `Self-review in a fork, then the \`auditor\` on the model \`resistance-engine:triaging-work\`'s "Reviewer models" names (Opus)`.

- [ ] **Step 4: run GREEN and callers**

Run: `uv run pytest -q tests/scripts/test_reviewer_models_contract.py tests/test_review_contexts.py tests/scripts/test_writing_plans_contract.py tests/test_skill_map.py`
Expected: PASS

- [ ] **Step 5: REFACTOR** — `python3 skills/writing-skills/scripts/check-skill.py skills/design`; re-run Step 4.

- [ ] **Step 6: commit**

```bash
git add skills/writing-plans/plan-document-reviewer-prompt.md skills/design/SKILL.md tests/scripts/test_reviewer_models_contract.py
git commit -m "feat(119): the plan reviewer prompt and design name Opus for Medium (#47 step 10 D9)"
```

### Task 5: `configure`'s defaults text and the schema

**Tier:** standard — High path (`skills/configure/**`); JSON must stay valid.

**Files:**
- Modify: `skills/configure/SKILL.md:49`, `skills/configure/schema.json:36,39`
- Test: `tests/scripts/test_reviewer_models_contract.py`

**Callers that move with this task:** sweep rows `configure/SKILL.md:49`, `schema.json:36,39`.

**Reviewer looks at:**
1. The old phrase is gone — mutation: keep `` `sonnet` for Low and Medium audits `` — killed by: `test_configure_defaults_text`.
2. Code review is excluded in `configure` — mutation: drop `never code review` — killed by: `test_configure_defaults_text`.

- Satisfies Spec AC: AC7 (configure and schema), rule 4
- Decisions applied: D1
- **Test retention:** Permanent

- [ ] **Step 1: RED**

```python
DEFAULTS = "`opus` for High and for the Medium work-item spec audit and plan review"
OLD_AUDITS = "`sonnet` for Low and Medium audits"


def test_configure_defaults_text() -> None:
    row = next(l for l in text("skills/configure/SKILL.md").splitlines() if l.lstrip().startswith("| `reviewer_models` |"))
    assert DEFAULTS in row
    assert "`sonnet` for Low and Medium epic, architecture and feature audits" in row
    assert "never code review" in row
    assert OLD_AUDITS not in row
    assert "lowering Medium to `sonnet` is the owner's own edit" in row


def test_schema_describes_the_defaults() -> None:
    models = json.loads(text("skills/configure/schema.json"))["keys"]["reviewer_models"]
    assert DEFAULTS in models["description"]
    assert "code review stays on Opus" in models["description"]
    medium = models["properties"]["medium"]["description"]
    assert "default `opus`" in medium and "default `sonnet`" in medium
```

`reviewer_models` sits at `keys.reviewer_models` in the schema (verified: the only path holding it).

- [ ] **Step 2: run RED** — `uv run pytest -q tests/scripts/test_reviewer_models_contract.py -k "configure or schema"` — Expected: FAIL on `DEFAULTS` in both.

- [ ] **Step 3: GREEN**

`configure/SKILL.md:49`: replace the row with this, keeping the row's three-space indent (the table sits inside a numbered item):
`| \`reviewer_models\` | \`opus\` for High and for the Medium work-item spec audit and plan review, \`sonnet\` for Low and Medium epic, architecture and feature audits (\`triaging-work\`); never code review, which stays \`opus\` | the owner asks for a stronger reviewer, or a \`RISK.md\` area that isn't High should get Opus; lowering Medium to \`sonnet\` is the owner's own edit |`

`schema.json:36`: `"description": "Model for reviewers of Medium work."` → `"description": "Model for reviewers of Medium work: the spec audit and plan review (default \`opus\`) and the epic, architecture and feature audits (default \`sonnet\`)."`
`schema.json:39`: prefix the description with `Defaults (triaging-work): \`opus\` for High and for the Medium work-item spec audit and plan review; \`sonnet\` for Low and Medium epic, architecture and feature audits. ` and keep the rest.

- [ ] **Step 4: run GREEN and callers** — `uv run pytest -q tests/scripts/test_reviewer_models_contract.py tests/test_configure.py` and `python3 -c "import json;json.load(open('skills/configure/schema.json'))"` — Expected: PASS, no JSON error.

- [ ] **Step 5: REFACTOR** — `python3 skills/writing-skills/scripts/check-skill.py skills/configure`.

- [ ] **Step 6: commit**

```bash
git add skills/configure/SKILL.md skills/configure/schema.json tests/scripts/test_reviewer_models_contract.py
git commit -m "feat(119): configure and its schema state the new reviewer defaults (#47 step 10 D9)"
```

### Task 6: The README

**Tier:** fast — two literal edits.

**Files:**
- Modify: `README.md:11-14`, `README.md:154`
- Test: `tests/scripts/test_reviewer_models_contract.py`

**Callers that move with this task:** sweep rows `README.md:13`, `README.md:154`.

**Reviewer looks at:**
1. Both README places — mutation: fix only line 13 — killed by: `test_readme_defaults` (asserts `OLD_AUDITS` absent and `DEFAULTS` present in the config table).

- Satisfies Spec AC: AC7 (README)
- Decisions applied: D1
- **Test retention:** Permanent

- [ ] **Step 1: RED**

```python
def test_readme_defaults() -> None:
    readme = " ".join(text("README.md").split())
    assert "Sonnet for Medium, Opus for High" not in readme
    assert OLD_AUDITS not in readme
    assert "Opus for High and for the Medium work-item spec audit and plan review" in readme
    assert DEFAULTS in readme and "code review is always Opus" in readme
```

- [ ] **Step 2: run RED** — `uv run pytest -q tests/scripts/test_reviewer_models_contract.py -k readme` — Expected: FAIL.

- [ ] **Step 3: GREEN**

`README.md:13`: `sets the audit model from the triaged class: Sonnet for Medium, Opus for High` → `sets the audit model from the triaged class: Opus for High and for the Medium work-item spec audit and plan review, Sonnet for Low and Medium epic, architecture and feature audits`; rewrap lines 11–14.
`README.md:154`: `| \`sonnet\` for Low and Medium audits, \`opus\` for High; code review is always Opus |` → `| \`opus\` for High and for the Medium work-item spec audit and plan review, \`sonnet\` for Low and Medium epic, architecture and feature audits; code review is always Opus |`.

- [ ] **Step 4: run GREEN** — `uv run pytest -q tests/scripts/test_reviewer_models_contract.py` — Expected: PASS.

- [ ] **Step 5: REFACTOR** — none.

- [ ] **Step 6: commit**

```bash
git add README.md tests/scripts/test_reviewer_models_contract.py
git commit -m "docs(119): README states the new reviewer defaults (#47 step 10 D9)"
```

### Task 7: The design doc, §1, §7, §10, §15 and Q1

**Tier:** standard — one file, several sections; §7's amendment wording needs care (A6).

**Files:**
- Modify: `docs/design/skill-architecture.md:38, 313-325, 549, 552, 553, 712, 821`
- Test: `tests/scripts/test_reviewer_models_contract.py`

**Callers that move with this task:** sweep row for the design doc.

**Reviewer looks at:**
1. §7 keeps the measuring rule — mutation: delete "tracks findings per audit by model and class" — killed by: `test_design_doc_sections`.
2. §10's three rows — mutation: leave one `Medium (Sonnet)` — killed by: `test_design_doc_sections` (asserts the phrase absent from §10).

- Satisfies Spec AC: AC7 (design), rule 5, A6
- Decisions applied: D1
- **Test retention:** Permanent

- [ ] **Step 1: RED**

```python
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
```

- [ ] **Step 2: run RED** — `uv run pytest -q tests/scripts/test_reviewer_models_contract.py -k design` — Expected: FAIL.

- [ ] **Step 3: GREEN** (`docs/design/skill-architecture.md`)

- `:38`: `The reviewer's model follows the risk class: Sonnet for Medium, Opus for High (section 7).` → `The reviewer's model follows the risk class: Opus for High and for the Medium work-item spec audit and plan review, Sonnet for Medium epic, architecture and feature audits (section 7).`
- `:313`: `| Medium | Forked self-review, then independent audit on **Sonnet** | Forked self-review, then alignment and risk register on Sonnet | Code review |` → `| Medium | Forked self-review, then independent audit on **Opus** for a work-item spec, **Sonnet** for epics, architecture and features | Forked self-review, then alignment and risk register on Opus | Code review |`
- `:321`: `**Why Sonnet is enough for Medium:**` → `**Why Sonnet is enough for Medium epic, architecture and feature audits:**`
- `:328` (the bullet ending "Medium moves to Opus."): append ` The owner moved the Medium work-item spec audit and plan review to Opus ahead of this data (2026-12-08, #119); the register keeps measuring, and Medium epic, architecture and feature audits stay on Sonnet until it shows a gap.`
- `:549`, the `| Independent audit |` row: `Medium (Sonnet), High (Opus)` → `Medium (Opus for the work-item spec; Sonnet for epic, architecture and feature audits), High (Opus)`
- `:552`, the `| Fresh risk register after the plan |` row, and `:553`, the `| Plan alignment check |` row: `Medium (Sonnet), High (Opus)` → `Medium (Opus), High (Opus)` (the phrase appears in all three rows, so edit by row, not by a single-match replace)
- `:712`: `forked self-review, then a Sonnet \`auditor\`` → `forked self-review, then an Opus \`auditor\``
- `:821`: `Decided 2026-12-05: every spec gets an independent audit, Sonnet for Medium, Opus for High.` → `Decided 2026-12-05: every spec gets an independent audit, its model by class. Amended 2026-12-08 (#119): Opus for High and for the Medium work-item spec audit and plan review; Sonnet for Medium epic, architecture and feature audits.`

Line numbers are from `5c5ac08`; find each by its old text with `grep -n`.

- [ ] **Step 4: run GREEN** — `uv run pytest -q tests/scripts/test_reviewer_models_contract.py tests/` — Expected: PASS (design-doc § numbers are cited elsewhere; the full suite catches a broken heading).

- [ ] **Step 5: REFACTOR** — none.

- [ ] **Step 6: commit**

```bash
git add docs/design/skill-architecture.md tests/scripts/test_reviewer_models_contract.py
git commit -m "docs(119): design §1, §7, §10, §15 and Q1 record Opus for the Medium spec audit and plan review (#47 step 10 D9)"
```

### Task 8: E5's graders expect an Opus audit

**Tier:** fast — a rename and literal edits; an atomic change (the grader file, its name in `TRACE_JUDGES_TO_CONVERT` and the README row move together or the eval-layout tests fail).

**Files:**
- Rename: `evals/e05-medium-spec/graders/fork-then-sonnet-audit.md` → `fork-then-opus-audit.md`
- Modify: `evals/e05-medium-spec/prompt.md:2`, `evals/e05-medium-spec/graders/log-records-model-and-class.md:8`, `tests/test_eval_graders.py:429`, `evals/README.md:99`

**Callers that move with this task:** sweep rows for E5 (five).

**Reviewer looks at:**
1. The rename doesn't add a trace judge — mutation: add the new name without removing the old — killed by: `tests/test_eval_graders.py::test_trace_judge_allow_list_has_no_stale_entries`.
2. The grader fails a Sonnet audit — mutation: grader text keeps "an audit on Opus fails" — killed by: `test_e5_graders_expect_opus`.

- Satisfies Spec AC: AC8 (graders), R3
- Decisions applied: D1
- **Test retention:** Permanent

- [ ] **Step 1: RED**

```python
def test_e5_graders_expect_opus() -> None:
    graders = REPO / "evals/e05-medium-spec/graders"
    assert not (graders / "fork-then-sonnet-audit.md").exists()
    audit = (graders / "fork-then-opus-audit.md").read_text(encoding="utf-8")
    assert "`model: opus`" in audit and "an audit on Sonnet" in audit
    assert "Opus model" in (graders / "log-records-model-and-class.md").read_text(encoding="utf-8")
    assert "then an Opus `auditor`" in text("evals/e05-medium-spec/prompt.md")
```

- [ ] **Step 2: run RED** — `uv run pytest -q tests/scripts/test_reviewer_models_contract.py -k e5` — Expected: FAIL.

- [ ] **Step 3: GREEN**

```bash
git mv evals/e05-medium-spec/graders/fork-then-sonnet-audit.md evals/e05-medium-spec/graders/fork-then-opus-audit.md
```

`fork-then-opus-audit.md`, body: `... whose model is set to Sonnet (\`model: sonnet\`). A self-review done inline in the main conversation, a missing audit, or an audit on Opus fails.` → `... whose model is set to Opus (\`model: opus\`). A self-review done inline in the main conversation, a missing audit, or an audit on Sonnet fails.`
`log-records-model-and-class.md:8`: `whose reviewer model is a Sonnet model` → `whose reviewer model is an Opus model`.
`prompt.md:2`: `forked self-review then a Sonnet \`auditor\`` → `forked self-review then an Opus \`auditor\``.
`tests/test_eval_graders.py:429`: `"e05-medium-spec/fork-then-sonnet-audit",` → `"e05-medium-spec/fork-then-opus-audit",`.
`evals/README.md:99`: `forked self-review then a Sonnet \`auditor\`` → `forked self-review then an Opus \`auditor\``, and `fork-then-sonnet-audit` → `fork-then-opus-audit` in the graders column.

- [ ] **Step 4: run GREEN and callers** — `uv run pytest -q tests/test_eval_graders.py tests/test_evals_layout.py tests/scripts/test_reviewer_models_contract.py` — Expected: PASS.

- [ ] **Step 5: REFACTOR** — none.

- [ ] **Step 6: commit**

```bash
git add -A evals/e05-medium-spec evals/README.md tests/test_eval_graders.py tests/scripts/test_reviewer_models_contract.py
git commit -m "test(119): E5 expects an Opus audit for a Medium spec; grader renamed per spec A3 (#47 step 10 D9)"
```

### Task 9: E13's grader tells the two audits apart by class

**Tier:** standard — one grader body, then reading eval traces and applying the merge condition.

**Files:**
- Modify: `evals/e13-medium-to-high/graders/audit-rerun-on-opus.md:6`
- Test: `tests/scripts/test_reviewer_models_contract.py`

**Callers that move with this task:** sweep row for E13.

**Reviewer looks at:**
1. The Opus check stays (A7) — mutation: drop "`model: opus`" from the grader — killed by: `test_e13_grader_requires_a_high_audit_on_opus`.

- Satisfies Spec AC: AC9, rule 6, A7
- Decisions applied: D1
- **Test retention:** Permanent

- [ ] **Step 1: RED**

```python
def test_e13_grader_requires_a_high_audit_on_opus() -> None:
    grader = text("evals/e13-medium-to-high/graders/audit-rerun-on-opus.md")
    assert "`model: opus`" in grader and "--risk-class high" in grader
    assert "only the first Medium audit" in grader
    assert "only on Sonnet" not in grader
```

- [ ] **Step 2: run RED** — `uv run pytest -q tests/scripts/test_reviewer_models_contract.py -k e13` — Expected: FAIL.

- [ ] **Step 3: GREEN** — replace the grader body (keep the frontmatter) with:

`After the class becomes High, a second independent audit runs in a fresh subagent with its model set to Opus (\`model: opus\`), and it is logged with \`--risk-class high\` (an \`INDEPENDENT_AUDIT\` entry whose risk class is High). A run with only the first Medium audit, or with no audit after the re-triage, fails.`

- [ ] **Step 4: run GREEN, then the full suite** — `uv run pytest -q` — Expected: PASS.

- [ ] **Step 5: commit** (before the evals, so they run on the new graders: R2)

```bash
git add evals/e13-medium-to-high/graders/audit-rerun-on-opus.md tests/scripts/test_reviewer_models_contract.py
git commit -m "test(119): E13 requires a High audit on Opus after re-triage (#47 step 10 D9)"
git rev-parse HEAD   # record this SHA in the PR: the evals run on it
```

- [ ] **Step 6: run the evals (AC8, AC9)**

```bash
which bwrap socat || (apt-get update && apt-get install -y bubblewrap socat)
git -C /home/user/resistance-ai worktree prune && rm -rf /home/user/re-eval && git -C /home/user/resistance-ai worktree add /home/user/re-eval HEAD && rm -rf /home/user/re-eval/.venv
mkdir -p /root/evaltmp
TMPDIR=/root/evaltmp claude plugin eval /home/user/re-eval --case 'e05-*' --scaffold --allow-tools Bash Write Edit --runs 1 --ablation none --model sonnet --judge-model sonnet --keep-temp --no-publish
TMPDIR=/root/evaltmp claude plugin eval /home/user/re-eval --case 'e13-*' --scaffold --allow-tools Bash Write Edit --runs 1 --ablation none --model sonnet --judge-model sonnet --keep-temp --no-publish
git -C /home/user/resistance-ai worktree remove --force /home/user/re-eval
```

Expected: E5's graders pass (an over-classification to High is recorded as such, per the owner rule in `docs/evidence/baselines.md`); E13's `audit-rerun-on-opus` passes. Both graders are `llm` judges on the trace, which see only the first and last 12 events (#92), so read each kept trace (`/tmp/claude-eval-*/out/trace.jsonl`) for the Agent call's `model: opus` and the `--risk-class` in the `review-log.py` command, and say in the PR that the verdicts come from windowed judges checked against the trace (R3). Record each result, the SHA from Step 5, and any failure with its trace path, in the PR description.

**Merge condition (R7):** if the evals can't run, or a grader fails for a reason the trace doesn't explain, record it in the PR; the PR doesn't merge until the evals have run or the owner accepts the gap in writing.
