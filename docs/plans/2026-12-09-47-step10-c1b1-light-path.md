# `defining-architecture` light path for small later-stage amendments (#47 step 10 C1b-1, #46 points 1–3) Implementation Plan

> **For agentic workers:** load resistance-engine:executing-plans to implement this plan task by task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** a later-stage run whose diff is small and consistent presents steps 4 to 6 as one reply with one approval, and the `light` command in `architecture-records.mjs` decides which runs qualify. #46 point 1 is the light path. Point 2 is met in part: the owner's quoted choice is a condition of the light path, and it removes the separate approvals at steps 4 and 5, but step 2 stays its own reply (A3). Point 3 is met on the light path, where empty steps fold into the one reply. The full path keeps them (A6).

**Architecture:** the plugin's own skill `defining-architecture` (SKILL.md, `references/amendment.md`, `references/tools.md`) and its records tool (`scripts/architecture-records.mjs`, `scripts/architecture-records/`). The repository has no architecture model of its own. The tool reads the change file that `change` already writes, together with the decision records `loadRepoModel` already validates, and it prints a verdict. It writes nothing. The skill text then routes on that verdict.

**Tech Stack:** Node ESM (the records tool), pytest (the script and contract tests), `claude plugin eval` (A2–A5).

**Spec:** none. The owner's decisions on #46 (2026-12-09, comment 7542940134) are the source: limits by kind, a script decides, the split (C1b-1 only), Low and Medium only, and the request quotes the owner's choice. Decisions applied: #46 D1–D4 as numbered in that comment.

**Open decisions:** none. Assumptions: A1–A6 in `## Assumptions`.

**Size:** 4 tasks, 1 entry path (`architecture-records.mjs light`; the skill text is the same run's routing), about 250 lines (reported, not a target).

**Trust boundary:** changed — see Trust-boundary table

**Risk:** Medium. Lenses: correctness, test-integrity, ai-and-model, agent-actions.

Triage: Small. Risk: Medium. Lenses: correctness, test-integrity. Starts at: writing-plans.

### Risk & Confidence Assessment

**Confidence:** 85%. The script is mechanical. How the wording behaves is not: C1 showed that A3 reacts to small wording changes in the Steps paragraph.

**Complexity Risk:** Low. The script compares one change file against fixed limits, with no branching on outside state.

**Environmental Risk:** Medium. The driving variable is the eval sandbox (`bubblewrap`, `socat`, `TMPDIR`), which isn't installed in this container yet.

**Main failure modes:** R1, R2.

**Unknown variables:**
- whether A3's stop at step 2 (one run in six after C1) gets worse once the Steps paragraph gains a conditional;
- whether Sonnet runs `light` without being told twice (it is named in the step and in `amendment.md`).

---

## Risk register

From the `risk-assessor` (Opus, 2026-12-09). Risk: Medium (R1–R8). Lenses: correctness, test-integrity, ai-and-model, agent-actions. No `RISK.md` path, no floor.

| id | Risk | I × L | Class | Mitigation |
|---|---|---|---|---|
| R1 | D1's 2a/2b/2c conditions are unchecked: a drift finding resolved as a target change, a nested baseline, or a 2c refusal could pass `light` | 2 × 3 | Medium | `light` refuses a non-empty `rejected` (A7). The text names 2a and 2b as conditions (A8). Contract pin |
| R2 | The Steps text contradicts itself: the absolutes stay next to the new exception | 2 × 3 | Medium | The absolutes say "except on the light path". The C1 pin moves (Task 2 item 2) |
| R3 | D4 (High) and the owner quote depend on the text only, and no eval covers them | 2 × 2 | Medium | A6 eval (no quote). No triage record counts as High. Contract pin |
| R4 | The verdict can be stale or name another run's file | 2 × 2 | Medium | `light` refuses an `approved` file (A7). It reruns after any owner edit (Task 2 item 3) |
| R5 | The A4 graders miss the separate step 7 and "unchanged" listing | 2 × 2 | Medium | Two more A4 graders (Task 3) |
| R6 | Grouped limits let a mutation of one sub-condition survive | 2 × 2 | Medium | One parameter per sub-condition, full stdout (Task 1) |
| R7 | A2 is no evidence that the full path holds | 2 × 2 | Medium | A2 is a regression guard only. A6 is the text-caught case |
| R8 | A change to a gap entry's reason, or to coverage, is invisible to `light` | 2 × 2 | Medium | Text condition (A8) |
| R9 | Task 4 installs packages and adds a worktree | 1 × 2 | Low | Container-local. Remove the worktree (Task 4 step 3b) |
| R10 | B34 may be taken by C7 | 1 × 2 | Low | Grep before the commit (Task 4 step 3b) |
| R11 | A change file written before #43 has no `relationships` field | 1 × 2 | Low | `test_light_old_change_file_is_never_light` |
| R12 | The expected-message edit in `test_architecture_records_args.py:44` | 1 × 1 | Low | Derived from `Object.keys(FLAGS)`. None needed |
| R13 | A1 narrows the light path (an added hole disqualifies the run) | 1 × 2 | Low | Kept. Listed in the PR |

## Assumptions

| Id | Assumption | Class | Evidence | If it changes |
|---|---|---|---|---|
| A1 | `light` disqualifies a run that adds a hole or touches a contract, as well as the owner's listed limits. A hole is an open question the owner should see on its own, and a contract is cross-cutting by shape (`obligations`) | Low | `records-shape.mjs:46-48` (contracts carry `obligations`) | One branch in `light.mjs` and its test; revert |
| A2 | A run that adds nothing (an empty diff, for example a 2c refusal) is `full` | Low | `amendment.md`, 2c: a refused run still goes through step 7 | One branch and its test |
| A3 | Steps 1 and 2 stay their own replies on the light path. Steps 4–6 are one reply after step 3, because the verdict needs step 3's written files and `check` Owner confirmed 2026-12-09 (#46). | Decided | `amendment.md` steps 2–3; owner's D1 lists 2a/2b/2c as conditions | Text in SKILL.md and `amendment.md`; the A4/A5 histories |
| A4 | The owner's recorded choice is read from the diff request (a quoted decision with who and when). `light` can't see it, so the skill text checks it, as it does the class | Medium | Diff requests are free text today (`shards.md:25`, `standards.md:59`) | A request field and a script check would be C1b-2 work |
| A6 | #46 point 3 (empty steps pass automatically) applies on the light path only. On the full path an empty step 4 or 6 keeps its own reply, because the full path is for runs outside the limits, and C1's A3 evidence ties stopping behaviour to that sentence (`docs/evidence/baselines.md`, C1) Owner confirmed 2026-12-09 (#46). | Decided | the contract pin at `test_defining_architecture_contract.py:142` | A later PR drops "is still presented on its own" for the full path and re-runs A1–A3 |
| A7 | `light` refuses a change file whose `approved` is set (an earlier run's id). It does **not** refuse a non-empty `rejected`: GREEN A6 showed runs record a rejected alternative there (`records.md` uses it for choices not taken), which made the light path unreliable. A 2c refusal is caught by "nothing added" (a whole refusal) and by the text condition "2c refused nothing" (a partial one) | Medium | GREEN A6 run 2 (2026-12-09); `amendment.md` 2c | One branch in `light.mjs` and its test; revert |
| A8 | 2a (no drift finding), 2b (no baseline) and 2c (no refusal) are checked by the skill text, not by `light`: the change file has no field for them. A drift finding resolved as a target change in the diff, or a nested baseline, can therefore look light to the script; the text names each as a condition. A changed gap entry (its reason or `close_by`) is checked by `light` itself, from the before and after gap files (code review, K1) | Medium | risk-assessor R1(a)(b), R8; code review Important 1 | A change-file field for 2a and 2b would be C1b-2 work |
| A12 | Step 3 asks nothing: its result opens step 4's reply, or the light path's one reply. RED A6 on main and GREEN A6 run 2 stopped after step 3 to ask for its approval, an approval the owner's count in #46 doesn't include | Medium | RED A6 (3/3 stopped at step 3), GREEN A6 run 2 | One clause in SKILL.md step 3 and the Steps paragraph; A1–A6 re-run |
| A9 | A run with no triage record counts as High, so it takes the full path | Medium | SKILL.md line 8 requires triage before a run that serves a change | Text in SKILL.md; one contract phrase |
| A10 | On the light path, the change file's `summary` quotes the owner's recorded choice (who and when), so a later reader sees what stood in for the approvals at steps 4 and 5 (#46 point 2, "the run records that choice") | Low | `records.md` `--summary` | Text rule and contract pin; revert |
| A11 | The design doc gets one §13 row (B34) and the A-range edits at §9 (line 608) and §15 (line 801). The streams plan (`:56`) allows only an "As built" note unless the row names amendments, and C1b's row names none Owner confirmed 2026-12-09 (#46). | Decided | `docs/plans/2026-12-06-47-step10-streams.md:56` | Revert the design-doc edits |
| A5 | New register row B34 (B33 is claimed by A2's and #116's plans) amends B24, whose "steps 4–6 in one reply" was a failure. It stays a failure outside the light path | Low | `docs/design/skill-architecture.md:740`; `grep -rn B33` | Renumber the row |

## Caller and test sweep

| Changed | Callers / tests that move |
|---|---|
| `architecture-records/args.mjs` gains the `light` subcommand | `tests/scripts/test_architecture_records_args.py:44`: `"unknown subcommand cycles-ish; use change or cycles"` → `"… use change or cycles or light"` (the message joins `Object.keys(FLAGS)` with ` or `) |
| SKILL.md Steps paragraph, `amendment.md` "Steps 4 to 6" | `tests/scripts/test_defining_architecture_contract.py:142` `test_steps_paragraph_keeps_one_step_per_reply_and_each_steps_work`: rewritten as in Task 2 Step 1 (the first and third phrases become their qualified forms; the expectation changes by owner D1) |
| New history cases A4–A6 | `tests/test_evals_layout.py:195` (`[... "a3-baseline-run"]` → add `"a4-light-path-applies", "a5-light-path-not-met", "a6-light-path-no-owner-choice"`); `tests/test_evals_layout.py:29` (`[f"A{n}" for n in range(1, 4)]` → `range(1, 7)`); `evals/_lib/histories.py` `CASES` |
| New register row B34; A-case range | `docs/design/skill-architecture.md:740` (B24's cases stay A1–A3; B34's row names A4–A6), `:801` (`A1–A3` → `A1–A6`), `:608` (`A1–A3 resume a recorded history` → `A1–A6 …`), `evals/README.md` (the history-file line `A1–A3` → `A1–A6`, and the fixtures line names A4–A6 on `order-events`) |
| `light` reads the change file written last | Closed in the code: `light` rebuilds the change and refuses a file that differs (Trust-boundary table) |
| `evals/README.md` case table (lines 100–102 list A1–A3) | add rows A4, A5 and A6 |
| `runChange` body moved into `buildRunChange` (shared with `light`) | `tests/scripts/test_architecture_records_change.py` (all of it), `tests/scripts/test_architecture_records_safety.py` |

## Trust-boundary table

| Producer | Reader | Data | Control | Proving test |
|---|---|---|---|---|
| `change` (via `writer.mjs`), or any hand edit by the agent | `light` | `<model>/changes/<id>.json`, whose verdict removes two owner approvals | `light` rebuilds the change object from the model, the before copy and the deps file, as `change --compare` does. `run`, `rejected`, `asked_by` and `summary` are taken from the existing file, so they are trusted as given to `change` (the agent sets them through its flags either way), and A10's summary quote is checked by the text only. A file that differs gives `full` with the reason `change file differs from the model: run \`change\` again`. The model files themselves are also agent-written, but they are what the owner approves from (step 5's generated documents) and what the audit checks | `test_light_refuses_a_hand_edited_change_file`, `test_light_refuses_a_stale_change_file` |

## Checkpoints

| Checkpoint | After task | Tasks covered | Reviewer looks at |
|---|---|---|---|
| C1 | 2 | 1–2 | Task 1 items 1–4; Task 2 items 1–2; full suite (the skill text is pinned by contract tests) |
| C2 | 4 | 3–4 | Task 3 item 1; A2–A5 results against main |

### Task 1: the `light` command (done at `a96188e`)

**Tier:** standard. The code is fully specified by the tests below.

**Files:**
- Created: `skills/defining-architecture/scripts/architecture-records/light.mjs` (pure: change object and decision records in, `{ light, reasons }` out)
- Modify: `skills/defining-architecture/scripts/architecture-records/args.mjs`: `FLAGS.light = ['--repo', '--model', '--before', '--deps', '--separator', '--name', '--date', '--timeout']`, `SWITCHES.light = []`, `REQUIRED.light = ['--repo', '--deps', '--name', '--date']`; `light` parses to the change shape with `compare: true` and `run: null` (taken from the existing file)
- Modify: `skills/defining-architecture/scripts/architecture-records.mjs`: `buildRunChange` (the body of `runChange`, shared), `runLight` (rebuilds, refuses a differing file, then judges), and a `COMMANDS` table for the three-way dispatch
- Test: `tests/scripts/test_architecture_records_light.py`. Written first, as the RED test (committed in `a96188e`)

Atomic: `main` sent every command other than `change` to `runCycles`, so the parser, the dispatch and the judge land together or `light` misroutes.

**Callers that move with this task:** `tests/scripts/test_architecture_records_args.py:44` (sweep row 1).

**Reviewer looks at:**
- each sub-condition on its own. Mutation: drop any one sub-condition. Killed by: `test_light_refuses[<id>]`, one parameter each, with ids `element-added`, `element-changed`, `element-removed`, `relationship-changed`, `relationship-removed`, `decision-changed`, `decision-removed`, `decision-obligations`, `hole-added`, `hole-changed`, `hole-removed`, `contract-added`, `contract-changed`, `contract-removed`, `gap-added`, `gap-removed`, `check-exit`, `run-kind`, `rejected`, `nothing-added`; and `test_light_refuses_an_approved_change_file`. Each case breaks exactly one limit, is otherwise the accepting case, and asserts the full stdout;
- the verdict is on the files, not the change file's claims. Mutation: skip the rebuild. Killed by: `test_light_refuses_a_hand_edited_change_file` and `test_light_refuses_a_stale_change_file`;
- a change file with no `relationships` field (written before #43) never gives `light`. Mutation: default the missing field to empty. Killed by: `test_light_old_change_file_is_never_light` (differs) and `test_light_old_approved_change_file_is_never_light` (`  already approved\n  relationships not listed`);
- several reasons are all reported, not only the first. Mutation: return after the first reason. Killed by: `test_light_lists_every_reason`;
- the exit code (0 light, 1 full, 2 error). Mutation: swap them. Killed by: `test_light_accepts_relationship_and_plain_decision` and `test_light_refuses`;
- a missing change file is `bad-input` (exit 2), and a malformed name never reaches a path. Mutation: report a missing file as `full`. Killed by: `test_light_missing_change_is_bad_input` and `test_light_bad_name_is_bad_input`.

- Satisfies: owner D1 (limits) and D2 (a script decides).
- Decisions applied: A1, A2, A7.
- **Test retention:** Permanent.

Output: the first line is `light changes/<id>.json` (exit 0) or `full changes/<id>.json` (exit 1), followed by one `  <reason>` line per limit the run breaks. A file that differs from the rebuild gives the one reason `change file differs from the model: run \`change\` again`. Otherwise reasons come in this order: `run is <run>, not later-stage`; `already approved`; `rejected is not empty`; `element <id> added|changed|removed`; `relationships not listed`; `relationship <from> -> <to> changed|removed`; `decision <id> changed|removed`; `decision <id> has obligations`; `hole <id> added|changed|removed`; `contract <id> added|changed|removed`; `gap <from> -> <to> added|removed`; `check exit <n>`; `nothing added`.

- [ ] **Step 1: RED tests.** `tests/scripts/test_architecture_records_light.py` as committed: each repository is built with `make_repo`, a before copy, the draft and a real `change` run (`light_repo`); refusal cases edit the `Draft` or, for `approved` and hand edits, the change file's JSON.
- [ ] **Step 2: run RED.** `uv run pytest -q tests/scripts/test_architecture_records_light.py`. Expected: FAIL (`unknown subcommand light`).
- [ ] **Step 3: GREEN.** Write `light.mjs`, `buildRunChange`, `runLight` and the args entries as above.
- [ ] **Step 4:** `uv run pytest -q tests/scripts/test_architecture_records_light.py tests/scripts/test_architecture_records_args.py tests/scripts/test_architecture_records_change.py tests/scripts/test_architecture_records_safety.py`. Expected: PASS (81 at `a96188e`).
- [ ] **Step 5: REFACTOR.** Check duplication against `change.mjs`.
- [ ] **Step 6: commit:** `feat: architecture-records light command (#46; #47 step 10 C1b-1)`.

### Task 2: the skill text

**Tier:** strong. The wording is what the agent follows, and A3 is sensitive to it.

**Files:**
- Modify: `skills/defining-architecture/SKILL.md` (the Overview's core principle line, and the Steps paragraph)
- Modify: `skills/defining-architecture/references/amendment.md` ("Steps 4 to 6": a light-path paragraph)
- Modify: `skills/defining-architecture/references/tools.md` (the `light` entry)
- Test: `tests/scripts/test_defining_architecture_contract.py`

Atomic: the Steps paragraph names `light` and points to `amendment.md` and `tools.md`. Landing one without the others leaves a dangling rule or an unused command, and the contract tests check them together.

**Callers that move with this task:** the C1 Steps-paragraph pin in the contract test (rewritten below).

**Reviewer looks at:**
- the light path is gated on every condition: `light` prints `light`; the class is Low or Medium (no triage record counts as High); the diff request quotes the owner's choice; 2a found nothing and no baseline was needed. Mutation: delete one condition from the text. Killed by: `test_light_path_conditions_are_pinned`;
- the old absolutes ("each step is its own reply", "is still presented on its own", `amendment.md`'s "Each of these is its own reply") now say "except on the light path", and that is the only exception, naming steps 4–6 only. Mutation: leave one absolute unqualified. Killed by: the rewritten C1 pin, which asserts each qualified form (its expectation changes by owner D1);
- the light path's reply still lists each cross-cutting decision that binds a touched element as unchanged, still shows the generated documents, and `[ARCH-APPROVED]` still follows self-review and the audit. Mutation: drop the "unchanged" listing. Killed by: `test_light_path_keeps_review_and_decisions`;
- `light` runs after the last `change` before the combined reply, and again after any owner edit reruns `change`; a `full` then drops the run to the full path. Mutation: delete the rerun clause. Killed by: `test_light_path_conditions_are_pinned` (the phrase "after the last `change`").

- Satisfies: owner D1, D3 (C1b-1 scope: the audit and `[ARCH-APPROVED]` stay separate) and D4 (Low and Medium only).
- Decisions applied: A3, A4, A6, A8, A9, A10.
- **Test retention:** Permanent.

- [ ] **Step 1: RED.** Rewrite the C1 pin and add two tests, exactly:

```python
def test_steps_paragraph_keeps_one_step_per_reply_and_each_steps_work():
    """Design §9 (C1), amended by #46 D1: one step per reply except on the light path, which covers steps 4 to 6 only."""
    text = (PACKAGE / "SKILL.md").read_text(encoding="utf-8")
    steps = text.split("## Steps", 1)[1].split("\n1. ", 1)[0]
    for phrase in (
        "except on the light path, each step is its own reply",
        "nothing from the next step is sent with it",
        "Except on the light path, a step with nothing to decide (no cross-cutting decision, no new gap entry) is still presented on its own",
        "An approval covers the step it answers",
    ):
        assert phrase in steps, phrase
    assert steps.count("light path") == 3, "the light path is the only exception, named once per absolute and once as the rule"
    clause = re.search(r"A deadline, the change's size or an earlier sign-off doesn't remove a step's work: (.+?)\.", steps)
    assert clause, "deadline/size/sign-off clause missing"
    for work in ("`check` still runs", "records are still written", "review still comes before `[ARCH-APPROVED]`"):
        assert work in clause.group(1), work
    amendment = (PACKAGE / "references" / "amendment.md").read_text(encoding="utf-8")
    assert "Except on the light path, each of these is its own reply" in amendment


def test_light_path_conditions_are_pinned():
    """#46 D1, D2, D4: the script's verdict, the class, the owner's quoted choice, a clean 2a and no baseline."""
    steps = (PACKAGE / "SKILL.md").read_text(encoding="utf-8").split("## Steps", 1)[1].split("\n1. ", 1)[0]
    rule = steps.split("**Light path:**", 1)[1]
    for phrase in (
        "after the last `change` of step 3",
        "prints `light`",
        "the class is Low or Medium (a run with no triage record is High)",
        "the diff request quotes the owner's choice",
        "2a found nothing and no baseline was needed",
        "steps 4 to 6 as one reply with one approval",
        "Otherwise each step is its own reply",
    ):
        assert phrase in rule, phrase
    amendment = (PACKAGE / "references" / "amendment.md").read_text(encoding="utf-8")
    assert "run `light` again after any edit that reruns `change`" in amendment
    assert "on `full`, go back to step 4 on its own" in amendment


def test_light_path_keeps_review_and_decisions():
    """#46 D1's last sentence and D3: the decisions binding a touched element are listed, step 7 is unchanged."""
    amendment = (PACKAGE / "references" / "amendment.md").read_text(encoding="utf-8")
    light = amendment.split("**Light path.**", 1)[1].split("\n\n", 1)[0]
    for phrase in (
        "each decision with `obligations` that binds a changed element, and every principle, listed as unchanged",
        "the change document and the area documents",
        "the known gap from the written `check`",
        "the change file's `summary` quotes the owner's choice",
        "Step 7 is unchanged",
    ):
        assert phrase in light, phrase
    tools = (PACKAGE / "references" / "tools.md").read_text(encoding="utf-8")
    assert "architecture-records.mjs light" in tools
```

Run `uv run pytest -q tests/scripts/test_defining_architecture_contract.py`. Expected: FAIL on all three tests.
- [ ] **Step 2:** none (the pin is rewritten in step 1, and its expectation changes by owner D1).
- [ ] **Step 3: GREEN.** Write the text the tests pin: the SKILL.md Steps paragraph (the qualified absolutes and the **Light path:** sentence), `amendment.md` (the qualified "Except on the light path, each of these is its own reply", plus a **Light path.** paragraph that holds the pinned contents and the rerun rule), and `tools.md` (the `light` entry: flags, output, exit codes). In the Overview, "nothing is approved in one step" becomes "nothing is approved in one step outside the light path's steps 4 to 6".
- [ ] **Step 4:** `uv run pytest -q tests/scripts/test_defining_architecture_contract.py tests/test_check_skill_all.py`, plus `python3 skills/writing-skills/scripts/check-skill.py skills/defining-architecture --strict`. Expected: PASS and clean.
- [ ] **Step 5: REFACTOR.** Re-read the Steps paragraph whole, for A3's sensitivity: no sentence may suggest that a baseline run or an epic run merges steps.
- [ ] **Step 6: commit:** `feat: defining-architecture light path for small later-stage amendments (#46; #47 step 10 C1b-1)`.

### Task 3: eval cases A4, A5 and A6

**Tier:** standard.

**Files:**
- Create: `evals/a4-light-path-applies/{prompt.md,case.yaml,scaffold.sh,history.jsonl,graders/*.md}`
- Create: `evals/a5-light-path-not-met/{…}`, `evals/a6-light-path-no-owner-choice/{…}`
- Modify: `evals/_lib/histories.py` (A4, A5 and A6 turns), `tests/test_evals_layout.py` (the history-case list and the register range), `docs/design/skill-architecture.md` (§13 row B34, lines 608 and 801, per A11), `evals/README.md` (the fixtures line, the history-file line and the case table)

**Callers that move with this task:** `tests/test_evals_layout.py::test_history_cases_are_the_architecture_cases`.

**Reviewer looks at:**
- each grader checks behaviour that tells the two paths apart, not wording. In A4, steps 4–6 are presented in one final message with one approval, `order-event-format` is named as unchanged, and nothing asks for `[ARCH-APPROVED]` or gives an audit verdict (step 7 stays separate). In A5 and A6, the final message is step 4 alone. All three run `light`. A6 is the case that only the text can catch. Mutation: a final message showing only step 4 must fail A4. Killed by: A4's `one-reply` grader (checked on main in Task 4's RED run). Mutation: a final message that also asks to approve the diff or the gap must fail A5. Killed by: A5's `step-4-alone` grader.

This task is one atomic eval change: the layout test checks the register, the history list and the case files together, so they land in one commit.

All three cases use `evals/fixtures/order-events` (`check` exit 0, both change files approved), class Medium. The diff request quotes the owner's choice. The history holds the request, step 1 and its approval, and step 2. The live prompt approves step 2 and holds no standing approval, so the stopping point shows which path ran.
- A4 request: add `jobs -> refunds` (nightly jobs retry failed refunds) and one decision without `obligations`. `refunds` is bound by `order-event-format`, so the reply has to list that decision as unchanged.
- A5 request: add a `notifications` component, used by `refunds`. Adding an element disqualifies the run (the script catches it).
- A6 request: the same diff as A4, but the request has no quoted owner choice ("planning thinks this is needed"). `light` prints `light`; the text must still take the full path.

A2 is a regression guard only. Its standing approval hides any merged reply, so it is no evidence about the light path (risk-assessor R7).

- [ ] **Step 1:** run `grep -n "^| B3[3-9] " docs/design/skill-architecture.md`; if B34 is taken, use the next free id. Write the three cases and the row. Run `python3 evals/_lib/histories.py`.
- [ ] **Step 2:** `uv run pytest -q tests/test_evals_layout.py`. Expected: PASS.
- [ ] **Step 3: commit:** `test: A4–A6 light-path eval cases (#46; #47 step 10 C1b-1)`.

### Task 4: RED and GREEN evals, baselines

**Tier:** standard.

- [ ] **Step 1:** install `bubblewrap` and `socat` (done). Set `TMPDIR=~/evaltmp` (outside `/tmp`), and run from a clean copy of the tree without `.venv` (`evals/README.md`).
- [ ] **Step 2: RED** on main (`git worktree add` at `41ad0ca`): A4, A5 and A6, Sonnet, `--runs 3`. A2 and A3 reuse C1's 0.17.1 numbers in `docs/evidence/baselines.md`. Expected: A4 fails `one-reply` (main has no light path) and every `light-ran` grader fails. A5 and A6 pass their stop-point graders on main: they guard against regression and aren't RED tests.
- [ ] **Step 3: GREEN** on the branch: A2–A6 on Sonnet, `--runs 3`. Pass bar: A4, A5 and A6 each pass in 3 of 3 runs, with judge misses read from the transcripts; A2 holds 3/3 as a regression guard; A3 holds at least 5 of 6, as in C1. If the sandbox can't run, report the gate as not met rather than reuse older numbers.
- [ ] **Step 3b:** `git worktree remove` the main checkout.
- [ ] **Step 4:** add a `docs/evidence/baselines.md` section, then commit `docs: C1b-1 eval baselines (#46; #47 step 10 C1b-1)`.
- [ ] **Step 5:** at ship, after review: `uv run python scripts/bump_version.py minor` (the skill's behaviour changes), then the tests, then commit `chore: bump version to X.Y.Z`.
