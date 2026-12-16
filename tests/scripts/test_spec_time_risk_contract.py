"""Contract tests for spec-time risk assessment and Closed risks (#142, #79).

The spec is docs/specs/2026-12-10-142-spec-time-risk-assessment.md. The MNC tests pin
today's behaviour the change must keep; the AC tests pin the new rules.
"""

import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def text(path: str) -> str:
    return (REPO / path).read_text(encoding="utf-8")


def flat(s: str) -> str:
    return " ".join(s.split())


def step(path: str, number: int) -> str:
    """Numbered checklist item `number` of `path`, up to the next item or heading."""
    body = text(path)
    start = body.index(f"\n{number}. ")
    rest = body[start + 1:]
    end = re.search(rf"\n(?:{number + 1}\. |## )", rest)
    return rest[: end.start()] if end else rest


def section(path: str, heading: str) -> str:
    body = text(path)
    start = body.index(heading)
    rest = body[start + len(heading):]
    end = re.search(r"\n## ", rest)
    return rest[: end.start()] if end else rest


SWI = "skills/specifying-work-items/SKILL.md"
AUDIT = "skills/specifying-work-items/references/audit.md"
RISK = "skills/assessing-risk/SKILL.md"
PLANS = "skills/writing-plans/SKILL.md"
SELF_REVIEW = "skills/writing-plans/references/self-review.md"
REVIEW = "skills/reviewing-code/SKILL.md"
REVIEWER = "skills/reviewing-code/code-reviewer.md"


# --- Must not change ---------------------------------------------------------------

def test_mnc1_medium_step_11_has_no_risk_assessor() -> None:
    """MNC1: a Medium spec's step 11 is check-spec, self-review, audit; any risk-assessor
    dispatch in step 11 is conditioned on High."""
    s = flat(step(SWI, 11))
    assert "check-spec.py" in s and "references/self-review.md" in s and "references/audit.md" in s
    assert s.count("risk-assessor") <= 1, "step 11 names the risk-assessor more than once"
    for match in re.finditer(r"risk-assessor", s):
        before = s[max(0, match.start() - 120): match.start()]
        assert "For High" in before, f"step 11 names the risk-assessor outside a High clause: {before!r}"
        clause = before[before.rindex("For High"):]
        assert "Medium" not in clause, f"step 11's risk-assessor clause reaches Medium: {clause!r}"


def test_mnc3_closed_by_the_work_still_counts() -> None:
    """MNC3: a control the work adds, with a test that fails without it, is Closed."""
    s = flat(text(RISK))
    assert "A risk the work itself closes, with a control you can point to in the code and a test that fails without it" in s
    assert "is recorded as **Closed** with that test, and doesn't set the class" in s


def test_mnc4_plan_class_rise_stops_for_the_owner() -> None:
    """MNC4: step 9 stops for the owner when the plan's class is higher than triage."""
    assert "If the class is higher than triage recorded, stop for the owner on the High risks before review." in flat(text(PLANS))


def test_mnc5_plan_reviewer_rejects_missing_register_or_undecided_high() -> None:
    """MNC5: a missing register fails check-plan.py, and the one-pass self-review flags an undecided High row
    (#144 point 8 moved both out of the dropped alignment rubric)."""
    assert "a Medium or High plan needs a `## Risk register`" in text("skills/writing-plans/scripts/check-plan.py")
    assert "a High row with no owner decision recorded" in flat(text(SELF_REVIEW))


def test_mnc6_plan_with_no_spec_gets_a_full_assessment() -> None:
    """MNC6: step 9 gives the assessor the spec's path or "none"."""
    assert 'the spec\'s path or "none"' in text(PLANS)


def test_mnc8_rise_to_high_does_not_wait_for_the_owner() -> None:
    """MNC8: when a Medium spec rises to High, the review goes on without waiting."""
    s = flat(section(AUDIT, "## When the class rises to High"))
    assert "doesn't wait for the owner" in s
    assert "the owner then answers against an audited spec" in s


def test_mnc9_code_review_escalation_stops_the_merge() -> None:
    """MNC9: a diff above its triaged class is a Critical escalation that stops the merge."""
    assert "**Risk escalation: triaged <class>, diff is <class>**" in text(REVIEWER)
    assert "stops the merge until the owner" in flat(text(REVIEW))


CLOSED = "skills/assessing-risk/closed.md"


# --- AC1–AC3: the Closed-risk rules (assessing-risk) -------------------------------

def test_ac1_closed_paragraph_by_stage() -> None:
    s = flat(text(RISK))
    assert "is recorded as **Closed** with that test, and doesn't set the class" in s
    assert "A control already in the code closes a risk the same way once one mutant shows its test fails without it, at the spec or plan stage" in s
    assert "at code review, only a closure by an existing control carried from the spec or plan counts" in s
    assert "at spec time, a control the spec plans to add stays open" in s
    assert "Before you count a risk Closed by an existing control, offer a preparatory test for one, or carry a Closed risk forward, load [closed.md](closed.md)" in s
    assert "or Closed, with the control and the test that proves it (`Closed: MNC<n> @ <commit>` for a control already in the code" in s


def test_ac1_closed_md_proof_per_stage() -> None:
    s = flat(text(CLOSED))
    assert "Only a control already in the code can close a risk: cite its file and lines, and the existing test." in s
    assert "run the test, see it fail" in s
    assert "The plan's must-not-change tests run first on the code as it is then, which re-checks the test." in s
    assert "A control the spec plans to add stays open." in s
    assert "is carried by reference: the spec's `## Closed risks` row is the evidence" in s
    assert "needs the same mutant from the session writing the plan, with the output in the plan and a must-not-change row in the plan" in s
    assert "No new closure by an existing control: a read-only reviewer can't make a mutant." in s


def test_ac2_preparatory_test_rules() -> None:
    s = flat(text(CLOSED))
    assert "one test per control, adding no behaviour" in s
    assert "the outermost function, command or endpoint that callers outside the change reach, from which the code the work will change is reached through calls. With several, one test per entry point." in s
    assert "A risk in a path the work adds doesn't qualify" in s
    assert "It never lowers a class set by a floor or a `RISK.md` path." in s
    assert "Offer it with the High questions at the first gate, or, for a High risk the spec's `risk-assessor` raises later, with the `[SPEC-APPROVED]` request." in s
    assert "Commit it only after the owner accepts: it is the one exception to \"No implementation before the gate\"" in s
    assert "as Low, unless a floor or `RISK.md` path sets it higher" in s
    assert "Each test is shown by one mutant to fail without its control, recorded in its code review, which passes before the spec's class is settled." in s
    assert "The owner may agree to move the spec to Medium" in s
    assert "When a spec's only open High risks are each answered by a control already in the code that has no test" in s
    assert "It is the first commit on the work item's branch" not in s


def test_ac2_d18_preparatory_test_precedes_approval() -> None:
    s = flat(text(CLOSED))
    assert "Commit it on the work item's branch; it need not be the branch's first commit." in s
    assert "The commit that records the spec's `[SPEC-APPROVED]` status line comes only after the test's commit and its passed code review, with the mutant recorded, even when the owner approves in the same reply" in s
    assert "If the review fails or the mutant survives, the risk stays open, the spec stays High, and the owner is asked for approval again." in s
    assert "and the spec's `Closed: MNC<n> @ <commit>` row is in that commit, so the spec's baseline holds it." in s


def test_ac2_d19_moved_down_spec_keeps_owner_approval() -> None:
    s = flat(text(CLOSED))
    assert "A spec that was ever High (a committed triage line reads `Risk: High`) and is moved down still ends with the owner's `[SPEC-APPROVED]` after its audit, which code review takes as its baseline." in s
    assert "A spec moved down before its file is first committed has its High triage line committed before the downgrade." in s


def test_ac2_gate_exception_and_first_gate_offer() -> None:
    s = flat(text(SWI))
    assert "The one exception is a test-only preparatory change the owner accepts (`resistance-engine:assessing-risk`, closed risks)." in s
    assert "Where an existing control with no test answers one, offer a preparatory test with them" in flat(step(SWI, 4))


def test_ac3_recording_and_reopen_check() -> None:
    s = flat(text(CLOSED))
    assert "With no mutant, or a mutant the test survives, the risk stays open." in s
    assert "the test file, the entry point (the outermost function, command or endpoint that callers outside the change reach, even where the test enters below it), and the control's file and lines. A row with no entry point leaves its risk open." in s
    assert "remove the control in a scratch worktree (`git worktree add" in s and "`git worktree remove --force <path>`" in s
    assert "The command and the failing output go in the spec's `## Closed risks`." in s  # #162 D24
    assert "the test's body or its fixtures" in s and "the work re-triages" in s
    assert "the test's body or its fixtures; - the control's cited lines; - the call path from the entry point to the control" in s
    assert "for a preparatory test, its own commit" in s
    assert "the behaviour the control gives, in Given/When/Then form with concrete values" in s
    assert "any row added or changed since goes to the owner" in s
    assert "`Closed: MNC<n> @ <commit>`" in s
    assert "`git merge-base HEAD <default branch>`" in s
    assert "after a rebase, re-record the row with the new commit" in s
    assert "A spec that closes a risk by existing code has `## Closed risks`, whatever its class; it is the only register a spec keeps (#162)." in s
    assert "A row in the spec's `## Closed risks` (the plan's `## Must not change` for a risk the plan closes)" in s
    assert "the call path from the entry point to the control" in s
    assert "This is a judgment, not a fixed set of files or lines." in s
    assert "`git diff <commit> HEAD -- <test file> <control file>`" in s
    assert "A touch you can't rule out, or an unreachable `<commit>`, reopens the risk." in s
    assert "someone else's edit can reopen a risk" in s
    assert "at code review that is a risk escalation" in s


def test_no_spec_register_in_the_risk_skill() -> None:
    """#162 D24: a spec keeps no register, only `## Closed risks`; the register is the plan's."""
    for rel in (RISK, CLOSED):
        s = flat(text(rel))
        assert not re.search(r"in a spec, under `## Risk`", s), rel
        assert not re.search(r"spec's `## Risk` (table|register)", s), rel
        assert not re.search(r"register in `## Risk`", s), rel  # G7 round 2, F11
        assert "The register row's class reads" not in s, rel
    assert ("a spec keeps no register, only `## Closed risks`, and the register is the plan's "
            "`## Risk register`") in flat(text(RISK))
    closed = flat(text(CLOSED))
    assert "on a spec's `## Closed risks` row and a plan's register row" in closed
    assert "`MNC<n>` is the `## Must not change` row for the behaviour the control gives" in closed


def test_the_entry_point_is_named_with_the_offer_not_the_assumptions() -> None:
    """G6: code assumptions go to the design, so the entry point isn't kept in the spec's assumptions (#162 D22)."""
    s = flat(text(CLOSED))
    assert "named in the spec's assumptions surface" not in s
    assert "The entry point is named in the offer and then in the `## Closed risks` row" in s


# Code review, Task 10: every sentence in the risk skill that gives a spec a register or a score is one of these.
SPEC_REGISTER_SENTENCES = {
    "In a spec, the log is the assumptions section (`## Assumptions surface` in `specifying-work-items`); a spec keeps no register, only `## Closed risks`, and the register is the plan's `## Risk register`.",
    "- The class reads `Closed: MNC<n> @ <commit>`, on a spec's `## Closed risks` row and a plan's register row.",
    "- A spec that closes a risk by existing code has `## Closed risks`, whatever its class; it is the only register a spec keeps (#162).",
}


def test_every_spec_register_sentence_is_known() -> None:
    for rel in (RISK, CLOSED):
        for line in text(rel).splitlines():
            for sentence in re.split(r"(?<=[.])\s+(?=[A-Z`-])", line.strip()):
                if re.search(r"\bspecs?\b", sentence) and re.search(r"register|scor", sentence, re.I):
                    assert sentence in SPEC_REGISTER_SENTENCES, (rel, sentence)


def test_a_spec_closed_row_cites_its_mnc_row() -> None:
    s = flat(text(CLOSED))
    assert "a spec's row cites its `MNC<n>` without restating it" in s
    assert "the spec's evidence" not in s and "the spec's `## Closed risks` row is the evidence" in s


def test_closed_rule_is_stated_once() -> None:
    """P2: the recording format lives in closed.md; other files point to it."""
    allowed = {CLOSED, RISK, "skills/specifying-work-items/references/spec-template.md"}
    for path in sorted((REPO / "skills").rglob("*.md")):
        rel = path.relative_to(REPO).as_posix()
        if rel in allowed:
            continue
        assert "Closed: MNC<n> @ <commit>" not in path.read_text(encoding="utf-8"), rel


TEMPLATE = "skills/specifying-work-items/references/spec-template.md"


def test_ac6_template_register_and_closed_rows() -> None:
    s = flat(text(TEMPLATE))
    # #162 D22 (owner, 2026-12-16): the scored register is the design's; a closure by existing code, which sets the
    # class at spec time, keeps its evidence in `## Closed risks`, and the entry point is defined in closed.md.
    assert "holds the risk register as a table" not in s
    assert ("**`## Closed risks`** — only for a risk closed by a control already in the code, which sets the class before "
            "any design exists: the `MNC` row it keeps (cited, not restated), the test file, the entry point, the control's file and lines, the "
            "mutant output, and `Closed: MNC<n> @ <commit>`") in s
    assert ("the entry point (the outermost function, command or endpoint that callers outside the change reach, even "
            "where the test enters below it)") in flat(text(CLOSED))
    header = flat(section(TEMPLATE, "## Header"))
    assert "A Medium spec's status line starts `**Status:** `APPROVED - INDEPENDENT AUDIT`` once its gate passes, and a High spec's starts `**Status:** `[SPEC-APPROVED]``." in header
    assert "Code review takes the first commit that adds that line as the spec's baseline" in header
    assert "a spec that was ever High uses the `[SPEC-APPROVED]` line" in header
    assert "A spec that was ever High and is moved to Medium still ends with the owner's `[SPEC-APPROVED]` after its audit, and its status line starts `**Status:** `[SPEC-APPROVED]``, not the Medium marker." in header
    assert "`Closed: MNC<n> @ <commit>`" in s


SPEC_RISK = "skills/specifying-work-items/references/spec-risk.md"


def test_ac4_step_11_dispatch_order_and_model() -> None:
    s = flat(step(SWI, 11))
    marker = "dispatch the `resistance-engine:risk-assessor` agent"
    assert marker in s
    assert s.index("check-spec.py") < s.index(marker) < s.index("references/self-review.md") < s.index("references/audit.md")
    around = s[s.index("For High, dispatch"): s.index("references/self-review.md")]
    assert "`opus`" in around and "reviewer_models" in around and ".claude/resistance-engine.json" in around
    assert "references/spec-risk.md" in around


def test_ac4_spec_risk_reference() -> None:
    s = flat(text(SPEC_RISK))
    assert "Once `check-spec.py` passes and before the self-review fork, dispatch the `resistance-engine:risk-assessor` agent" in s
    assert "Medium specs get no assessor at spec time" in s
    assert "Put its register in `## Risk`" not in s  # #162 D23 (owner, 2026-12-16): the spec keeps no register
    assert "Its job is to find the risks that should change the intent." in s
    assert "list the Medium ones as *applied unless you object*" in s
    assert "They go to the owner with the `[SPEC-APPROVED]` request, once the self-review and the audit have checked them." in s
    assert "offer a preparatory test with that request" in s
    assert "make the mutant yourself" in s
    assert "If a Medium spec's class rises to High during review, run the assessor before the self-review runs again." in s


def test_ac5b_amendment_reruns_the_assessor() -> None:
    s = flat(text(SPEC_RISK))
    assert "Before the amendment's self-review, run the assessor again, scoped like the amendment's audit: the amended sections and every section that cites a superseded decision id." in s
    assert "A new High risk goes to the owner with the amendment's sign-off request." in s  # #162 D22: no register in a spec
    amend = flat(section(SWI, "## Amending an approved spec"))
    assert "For High, run the `risk-assessor` on it before its self-review" in amend and "references/spec-risk.md" in amend


def test_ac5_rise_to_high_runs_the_assessor() -> None:
    s = flat(section(AUDIT, "## When the class rises to High"))
    assert "3. Dispatch the `risk-assessor` on the spec as SKILL.md step 11 says, then run the self-review again, then a new audit on `opus`" in s


def test_ac5b_amendment_audit_checks_the_new_rows() -> None:
    s = flat(section(AUDIT, "## Auditing an amendment"))
    assert "for a High spec, the `risk-assessor`'s new or changed answers in the spec" in s  # #162 D22


def test_specifying_work_items_fits_compaction() -> None:
    """P3: compaction keeps about the first 5,000 tokens (20,000 bytes) of a skill."""
    assert len((REPO / SWI).read_bytes()) <= 20_000


def test_ac11_where_this_runs_names_the_spec_stage_assessor() -> None:
    table = section(RISK, "## Where this runs")
    row = next(line for line in table.splitlines() if line.startswith("| Specifying |"))
    assert "`resistance-engine:risk-assessor`" in row and "High" in row and "step 11" in row


AGENT = "agents/risk-assessor.md"


def test_ac7_agent_spec_and_plan_modes() -> None:
    s = flat(text(AGENT))
    assert "description: Fresh-context, read-only risk register for a written spec or plan." in text(AGENT)
    assert "a spec's path (`specifying-work-items` step 11, or an amendment with its scope)" in s
    assert "and the spec's `## Closed risks` when it has one (`writing-plans` step 9)" in s  # #162 D23 (owner, 2026-12-16): the spec keeps no register
    # #162 D3: the spec holds intent, so the mechanics went to the design document.
    assert "**A spec:** read its slices, behaviour rules, decisions and acceptance criteria, and check each against the code" in s
    assert "Count a risk Closed by an existing control only where the spec's `## Closed risks` holds the mutant's command and failing output" in s
    assert "Score every risk; for the spec's closed risks, report those whose control, test or call path from the entry point the plan changes or drops" in s
    assert "only with the spec's carried evidence, or with the plan writer's mutant output and a must-not-change row in the plan" in s
    assert "the change to the spec, the plan or a test that answers it" in s
    assert "Don't apply the spec or the plan, or run its tests, even in a copy: check its text against the code by reading." in s
    assert "tools: Read, Grep, Glob, Bash, Skill" in text(AGENT) and "model: inherit" in text(AGENT)


TRIAGE = "skills/triaging-work/SKILL.md"
DESIGN = "skills/design/SKILL.md"


def test_ac10_triage_tables() -> None:
    body = text(TRIAGE)
    row = next(line for line in body.splitlines() if line.startswith("| Spec review |"))
    high = row.rstrip(" |").split(" | ")[-1]
    assert high.index("`risk-assessor` on Opus") < high.index("self-review") < high.index("`auditor` on Opus")
    assert "| Spec: `risk-assessor` | not run | not run | `opus` |" in body
    assert "the audit and risk-assessor (spec and plan) model for its class" in flat(body)  # #170: no alignment model


def test_ac11_design_high_row() -> None:
    row = next(line for line in text(DESIGN).splitlines() if line.strip().startswith("| High |"))
    assert row.rstrip(" |").split(" | ")[-1] == "The `risk-assessor` on Opus, then self-review in a fork, then the `auditor` on Opus"


def test_ac11_schema_and_readme() -> None:
    schema = json.loads(text("skills/configure/schema.json"))
    blob = json.dumps(schema)
    assert "that class's audits and its spec and plan risk-assessor" in blob  # #170: no alignment check
    assert "`risk-assessor` (the risk register for a High spec and after a plan)" in flat(text("README.md"))


def test_ac11_design_doc() -> None:
    doc = text("docs/design/skill-architecture.md")
    assert "| `specifying-work-items` | Stage | No | `design` | Explore (grounding), `risk-assessor` for High, fork, `auditor` |" in doc
    assert "The fresh-context risk register for a High spec and after a plan" in doc
    assert "| Risk register on a High spec | **`risk-assessor` plugin agent** | Fresh context, as for the plan (#142) |" in doc
    assert "| High | `risk-assessor` on Opus, then forked self-review, then independent audit on **Opus** |" in doc
    assert "| Fresh risk register on a High spec | `specifying-work-items` step 11 | High (Opus) | `risk-assessor` agent | Judgment, independent |" in doc


E10 = "evals/e10-high-spec/graders"


def test_ac13_e10_and_e05_graders_are_regex() -> None:
    for path in (f"{E10}/opus-audit-after-self-review.md", f"{E10}/risk-assessor-before-fork.md"):
        assert text(path).startswith("---\ntype: regex\ntarget: trace\nmatch: contains\n---"), path
    assert "risk-assessor" in text(f"{E10}/risk-assessor-before-fork.md")
    e05 = text("evals/e05-medium-spec/graders/no-risk-assessor.md")
    assert e05.startswith("---\ntype: regex\ntarget: trace\nmatch: not_contains\n---") and "risk-assessor" in e05


SPEC_REGISTER = "skills/writing-plans/references/spec-register.md"


def test_ac8_step_9_passes_the_register() -> None:
    s = flat(step(PLANS, 9))
    assert "dispatch the `resistance-engine:risk-assessor` agent" in s
    assert "`opus` for Medium" in s and "reviewer_models" in s and ".claude/resistance-engine.json" in s
    assert "assess the written plan's risk before any review" in s
    assert 'the spec\'s path or "none", the spec\'s `## Risk`, known issues and `## Closed risks`, the triage line and the repository path' in s  # #162 D23 (owner, 2026-12-16): the spec keeps no register
    assert "references/spec-register.md" in s


def test_ac8_spec_register_reference() -> None:
    s = flat(text(SPEC_REGISTER))
    # #162 D23: the spec keeps no register, so the plan's assessor scores every risk; only closures carry.
    assert "Loaded at step 9 when the spec has `## Closed risks`." in s
    assert "The plan's assessor scores every risk again; the spec's known issues and accepted risks are its input" in s
    # Code review, Task 9: the decided-High-row rule moved to step 9, for every plan.
    assert "It also reports each one whose control, test or call path from the entry point the plan changes or drops" in s
    assert "The plan's `## Risk register` carries each closed risk by its `MNC` id as Closed." in s
    assert "needs your own mutant, with its output in the plan, and a must-not-change row in the plan" in s
    assert "A risk the spec already closed is carried by reference" in s
    assert "A must-not-change row the plan adds goes in a `## Must not change` section after the header, or after `## Assumptions` when there is one, numbered on from the spec's last `MNC` id." in s


def test_ac8_testing_md_runs_the_plans_own_mnc_rows() -> None:
    assert "The same task writes a test for each must-not-change row in the plan's own `## Must not change` section, after the spec's." in flat(section("skills/writing-plans/references/testing.md", "## 4. Must-not-change tests come first, and pass"))


def test_docstring_rule_moves_to_testing_md() -> None:
    """N5: the rule cut from SKILL.md for bytes survives in references/testing.md."""
    assert "Docstrings and comments the plan writes describe the code in the present tense, not the change history." in flat(text("skills/writing-plans/references/testing.md"))


def test_writing_plans_fits_compaction() -> None:
    """Q1: compaction keeps about the first 20,000 bytes of a skill."""
    assert len((REPO / PLANS).read_bytes()) <= 20_000


def test_ac9_reviewer_accepts_carried_rows() -> None:
    # #162 D23: the spec keeps no register; its decision log and accepted risks decide a High row.
    assert "one the spec's decision log or accepted risks already decide counts as decided" in flat(text(SELF_REVIEW))


def test_ac14_closed_risks_placeholder() -> None:
    s = flat(text(REVIEW))
    assert "- A risk escalation (the diff is above its triaged class, or a carried Closed risk reopened), or a row under the reviewer's **Closed rows since approval** heading, stops the merge until the owner" in s
    assert "has seen it, or, for a listed row, confirmed it; for an escalation, the higher class's steps" in s
    assert "- `{CLOSED_RISKS}` - The spec's and each plan's paths, then each risk the spec's `## Closed risks` and each plan's `## Risk register` record as Closed by a control already in the code, copied with its must-not-change row, entry point and commit, values quoted as written (`resistance-engine:assessing-risk`, closed risks), or \"none\"" in s


def test_ac14_code_reviewer_runs_the_reopen_check() -> None:
    s = flat(section(REVIEWER, "## Risk"))
    assert "**Closed risks carried from the spec and plan:** {CLOSED_RISKS}" in s
    assert "First find each file's baseline from git history" in s
    assert "for each plan, the first commit that adds a line starting `**Alignment:** [APPROVED - READY FOR EXECUTION]`" in s
    assert "(`git log -G'^Triage:.*Risk: High' -- <spec>` finds nothing)" in s
    assert "take each row's test file, entry point and control lines from there, not from the copy" in s
    assert "under a **Closed rows since approval** heading in your review; it stops the merge until the owner confirms it" in s
    assert "With no baseline, or the file absent at it, list every Closed row from that file." in s
    assert "Don't judge sign-offs." in s
    assert "start from `git diff <commit> {HEAD_SHA} -- <test file> <control file>`, then read this diff's changes on the call path from the row's entry point to the control" in s
    assert "A touch to the test, its fixtures, the control's cited lines or that path, a touch you can't rule out, or an unreachable commit makes the risk open: score it in your register, and report it under the **Risk escalation** heading below, which stops the merge, whatever the class, naming the reopened row." in s
    assert "A carried risk that passes stays Closed and doesn't set the class." in s
    assert "Don't accept a new closure by an existing control: you can't make a mutant." in s


def test_ac11_where_this_runs_code_review_row() -> None:
    table = section(RISK, "## Where this runs")
    review = next(line for line in table.splitlines() if line.startswith("| Code review"))
    assert "Closed risks carried from the spec and plan" in review and "reopen check" in review


# --- C2 checkpoint: survivors (#142 plan 1 C2) -------------------------------------

def test_c2_gate_exception_sits_in_the_gate_paragraph() -> None:
    """AC2/D11: the exception is stated as part of "No implementation before the gate"."""
    body = text(SWI)
    gate = body[body.index("**No implementation before the gate.**"): body.index("\n## Writing the intent")]  # #162: renamed from "Writing the work item body"
    assert "The one exception is a test-only preparatory change the owner accepts" in flat(gate)


def test_c2_spec_risk_dispatch_inputs_and_register() -> None:
    """Spec §1 point 2, AC4, AC6, D14: model, inputs, register form, what is applied and what goes to the owner."""
    s = flat(text(SPEC_RISK))
    assert "Loaded at step 11 for a High spec, and when a High spec is amended." in s
    assert "dispatch the `resistance-engine:risk-assessor` agent (`model`: `opus`, or `reviewer_models.high` in `.claude/resistance-engine.json`) with the spec's path, the triage line and the repository path." in s
    assert "For each risk it reports the rule, non-goal, criterion or accepted risk that answers it, or that it is the design's." in s  # #162 D23 (owner, 2026-12-16): the spec keeps no register
    assert "Apply its Low and Medium answers to the spec, and list the Medium ones as *applied unless you object*" in s
    assert "Write its High risks into the spec as open questions." in s
    assert "Where controls already in the code with no test answer them, as the closed-risks file's preparatory-test conditions say, offer a preparatory test with that request" in s
    assert "make the mutant yourself and record it in `## Closed risks`, as `assessing-risk` says: the assessor is read-only and only checks that the evidence is there." in s
    assert "The self-review and the audit then read the spec with those answers in it." in s


def test_c2_spec_risk_amendment_rows_update_and_are_audited() -> None:
    """AC5b, with #162 D23: the amendment's new or changed answers update the spec and its audit checks them."""
    s = flat(section(SPEC_RISK, "## When a High spec is amended"))
    assert "Its new or changed answers update the spec, and the amendment's audit checks them." in s


def test_c2_where_this_runs_row_is_high_only_and_after_the_spec() -> None:
    """AC11: the Specifying row names the assessor for a High spec, once the spec is written."""
    table = section(RISK, "## Where this runs")
    row = next(line for line in table.splitlines() if line.startswith("| Specifying |"))
    assert "for a High spec, also the `resistance-engine:risk-assessor` agent once the spec is written" in row
    assert "Medium" not in row


def test_c2_agent_inputs_closed_rule_and_read_only() -> None:
    """AC7, MNC6, MNC7, D8: inputs (triage line, "none"), the closed-risks read, open by default,
    the read-only rule covering the spec, and the return items the gates read."""
    s = flat(text(AGENT))
    assert "The dispatching skill gives you the recorded triage line, the repository path, and one of:" in s
    assert "a plan's path, its spec's path or \"none\"," in s
    assert "Before you accept a risk as Closed by a control already in the code, read its closed-risks file." in s
    assert "the spec's `## Closed risks` holds the mutant's command and failing output; otherwise it is open." in s
    assert "Always load test-integrity if it edits a test, and agent-actions if it runs a command that writes outside the working tree." in s
    assert "You are read-only. Use Bash only for commands that read (`grep`, `ls`, `cat`, `git log`/`diff`/`show`, the repo's `RISK.md` path check). Don't change the spec, the plan or any code, and don't run anything that writes." in s
    assert "`Risk: <class> (<risk ids>). Lenses: <names>.`, and whether that is higher than the recorded triage." in s
    assert "3. For each High risk, what the owner has to decide." in s


def test_ac15_alignment_marker() -> None:
    # #144 point 7: no alignment audit, but step 10 still writes the marker code review takes as the baseline.
    s = flat(step(PLANS, 10))
    assert "add `**Alignment:** [APPROVED - READY FOR EXECUTION]` to the header, on a line of its own, in a commit of its own" in s
    assert "code review takes the first commit that adds it as the plan's baseline for Closed risks, so don't add it earlier or edit it later" in s


# --- C1 checkpoint of plan 2: survivors (#142 plan 2 C1) ------------------------------

def test_c1p2_baseline_lookup_is_anchored_and_escaped() -> None:
    """AC14, D16: each baseline is the first commit adding a header line, matched at the start
    of a line with `*`, `[` and `]` escaped; only `[SPEC-APPROVED]` counts for a spec ever High;
    the must-not-change rows are compared too, and a row missing from the copy is carried."""
    s = flat(section(REVIEWER, "## Risk"))
    assert "for the spec, the first commit that adds a status line starting `**Status:** `[SPEC-APPROVED]`` (`git log --reverse --format=%H -G'^\\*\\*Status:\\*\\* .\\[SPEC-APPROVED\\]' -- <spec>`, first result, where `.` stands for the backtick)" in s
    assert "or, for a spec never triaged High (`git log -G'^Triage:.*Risk: High' -- <spec>` finds nothing), one starting `**Status:** `APPROVED - INDEPENDENT AUDIT`` (`-G'^\\*\\*Status:\\*\\* .APPROVED - INDEPENDENT AUDIT'`)" in s
    assert "(`-G'^\\*\\*Alignment:\\*\\* \\[APPROVED - READY FOR EXECUTION\\]'`)" in s
    assert "Compare the Closed rows, and the must-not-change rows behind them, with the file at its baseline (`git show <baseline>:<path>`)" in s
    assert "List every Closed row or must-not-change row added or changed since the baseline" in s
    assert "A baseline row missing from the copy is carried too: put it through the reopen check." in s
    assert "Run those two patterns with the spec command's flags (`git log --reverse --format=%H -G'…' -- <path>`, first result)." in s
    assert "For each carried Closed risk, run the reopen check in `assessing-risk`'s closed-risks file" in s


def test_c1p2_where_this_runs_names_the_baseline() -> None:
    """AC11, D16: the Code review row says the carried rows are compared with their first approval."""
    table = section(RISK, "## Where this runs")
    review = next(line for line in table.splitlines() if line.startswith("| Code review"))
    assert "which it compares with their first approval and puts through the reopen check" in review


def test_c1p2_spec_register_changed_rows_reopen_and_new_high() -> None:
    """AC8, AC9, D4, D12, R3: a changed or dropped row gets a new id, a reopened Closed row
    re-triages, a new High row stops for the owner, and a carried closure's MNC test runs first."""
    s = flat(text(SPEC_REGISTER))
    assert "A Closed row it reopens re-triages the work." in s
    # Code review, Task 9: the owner stop for a new High row is step 9's, for every Medium and High plan (#162).
    assert "A new High row stops for the owner" not in s and "already decide is decided" not in s
    assert ("A new High row stops for the owner and needs a recorded owner decision before execution starts, unless "
            "the spec's decision log or accepted risks already decide it.") in flat(step(PLANS, 9))
    assert "A risk the spec already closed is carried by reference: its must-not-change test runs first, like every other." in s


def test_survivability_shallow_clone_has_no_baseline() -> None:
    """Chaos probe (#142 survivability): in a shallow clone the lookup returns the cut-off commit, not the approval."""
    s = flat(section(REVIEWER, "## Risk"))
    assert "In a shallow clone (`git rev-parse --is-shallow-repository` prints `true`), the first commit found may be where the history was cut, not the approval: treat the file as having no baseline." in s
