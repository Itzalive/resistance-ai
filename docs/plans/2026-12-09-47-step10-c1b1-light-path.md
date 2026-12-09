# `defining-architecture` light path for small later-stage amendments (#47 step 10 C1b-1, #46 points 1–3) Implementation Plan

> **For agentic workers:** load resistance-engine:executing-plans to implement this plan task by task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** a later-stage run whose diff is small and consistent presents steps 4 to 6 as one reply with one approval, and the `light` command in `architecture-records.mjs` decides which runs qualify. #46 point 1 is the light path. Point 2 is met in part: the owner's quoted choice is a condition of the light path, and it removes the separate approvals at steps 4 and 5, but step 2 stays its own reply (A3). Point 3 is met on the light path, where empty steps fold into the one reply. The full path keeps them (A6).

**Architecture:** the plugin's own skill `defining-architecture` (SKILL.md, `references/amendment.md`, `references/tools.md`) and its records tool (`scripts/architecture-records.mjs`, `scripts/architecture-records/`). The repository has no architecture model of its own. The tool reads the change file that `change` already writes, together with the decision records `loadRepoModel` already validates, and it prints a verdict. It writes nothing. The skill text then routes on that verdict.

**Tech Stack:** Node ESM (the records tool), pytest (the script and contract tests), `claude plugin eval` (A2–A5).

**Spec:** none. The owner's decisions on #46 (2026-12-09, comment 7542940134) are the source: limits by kind, a script decides, the split (C1b-1 only), Low and Medium only, and the request quotes the owner's choice. Decisions applied: #46 D1–D4 as numbered in that comment.

**Open decisions:** none. Assumptions: A1–A6 in `## Assumptions`.

**Size:** 4 tasks, 1 entry path (`architecture-records.mjs light`; the skill text is the same run's routing), about 250 lines (reported, not a target).

**Trust boundary:** unchanged

**Risk:** Medium. Lenses: correctness, test-integrity.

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

## Assumptions

| Id | Assumption | Class | Evidence | If it changes |
|---|---|---|---|---|
| A1 | `light` disqualifies a run that adds a hole or touches a contract, as well as the owner's listed limits. A hole is an open question the owner should see on its own, and a contract is cross-cutting by shape (`obligations`) | Low | `records-shape.mjs:46-48` (contracts carry `obligations`) | One branch in `light.mjs` and its test; revert |
| A2 | A run that adds nothing (an empty diff, for example a 2c refusal) is `full` | Low | `amendment.md`, 2c: a refused run still goes through step 7 | One branch and its test |
| A3 | Steps 1 and 2 stay their own replies on the light path. Steps 4–6 are one reply after step 3, because the verdict needs step 3's written files and `check` | Medium | `amendment.md` steps 2–3; owner's D1 lists 2a/2b/2c as conditions | Text in SKILL.md and `amendment.md`; the A4/A5 histories |
| A4 | The owner's recorded choice is read from the diff request (a quoted decision with who and when). `light` can't see it, so the skill text checks it, as it does the class | Medium | Diff requests are free text today (`shards.md:25`, `standards.md:59`) | A request field and a script check would be C1b-2 work |
| A6 | #46 point 3 (empty steps pass automatically) applies on the light path only. On the full path an empty step 4 or 6 keeps its own reply, because the full path is for runs outside the limits, and C1's A3 evidence ties stopping behaviour to that sentence (`docs/evidence/baselines.md`, C1) | Medium | the contract pin at `test_defining_architecture_contract.py:142` | A later PR drops "is still presented on its own" for the full path and re-runs A1–A3 |
| A5 | New register row B34 (B33 is claimed by A2's and #116's plans) amends B24, whose "steps 4–6 in one reply" was a failure. It stays a failure outside the light path | Low | `docs/design/skill-architecture.md:740`; `grep -rn B33` | Renumber the row |

## Caller and test sweep

| Changed | Callers / tests that move |
|---|---|
| `architecture-records/args.mjs` gains the `light` subcommand | `tests/scripts/test_architecture_records_args.py:44`: `"unknown subcommand cycles-ish; use change or cycles"` → `"… use change or cycles or light"` (the message joins `Object.keys(FLAGS)` with ` or `) |
| SKILL.md Steps paragraph, `amendment.md` "Steps 4 to 6" | `tests/scripts/test_defining_architecture_contract.py:142` `test_steps_paragraph_keeps_one_step_per_reply_and_each_steps_work`: its four phrases and the deadline clause must still be in the Steps text before `\n1. ` (the light-path sentence is added; none is removed) |
| New history cases A4, A5 | `tests/test_evals_layout.py:195` (`[... "a3-baseline-run"]` → add `"a4-light-path-applies", "a5-light-path-not-met"`); `tests/test_evals_layout.py:29` (`[f"A{n}" for n in range(1, 4)]` → `range(1, 6)`); `evals/_lib/histories.py` `CASES` |
| New register row B34; A-case range | `docs/design/skill-architecture.md:740` (B24's cases stay A1–A3; B34's row names A4–A5), `:801` (`A1–A3` → `A1–A5`), `:608` (`A1–A3 resume a recorded history` → `A1–A5 …`), `evals/README.md` (the history-file line `A1–A3` → `A1–A5`, and the fixtures line names A4–A5 on `order-events`) |
| `light` reads the change file written last | Stale data if `change` is rerun after the owner's edits. The text runs `light` after the last `change` before the combined reply (Task 2 item 3) |

## Checkpoints

| Checkpoint | After task | Tasks covered | Reviewer looks at |
|---|---|---|---|
| C1 | 2 | 1–2 | Task 1 items 1–4; Task 2 items 1–2; full suite (the skill text is pinned by contract tests) |
| C2 | 4 | 3–4 | Task 3 item 1; A2–A5 results against main |

### Task 1: the `light` command

**Tier:** standard. The code is fully specified by the tests below.

**Files:**
- Create: `skills/defining-architecture/scripts/architecture-records/light.mjs` (pure: change object and decision records in, `{ light, reasons }` out)
- Modify: `skills/defining-architecture/scripts/architecture-records/args.mjs`: `FLAGS.light = ['--repo', '--model', '--id', '--timeout']`, `SWITCHES.light = []`, `REQUIRED.light = ['--repo', '--id']`, and a third return branch `{ command, repo, model: opts['--model'] ?? 'docs/architecture', id: opts['--id'], timeout }`
- Modify: `skills/defining-architecture/scripts/architecture-records.mjs`: `runLight`, and `main` dispatches three ways (`change`, `cycles`, `light`)
- Test: `tests/scripts/test_architecture_records_light.py`

**Callers that move with this task:** `tests/scripts/test_architecture_records_args.py:44` (sweep row 1).

**Reviewer looks at:**
- each limit (element added, changed or removed; relationship changed or removed; decision changed or removed; an added decision with `obligations`; hole or contract touched; gap added or removed; `check.exit` ≠ 0; `run` ≠ `later-stage`; nothing added). Mutation: drop any one condition. Killed by: `test_light_refuses[<case>]`, one parameter per limit;
- several reasons are all reported, not only the first. Mutation: return after the first reason. Killed by: `test_light_lists_every_reason`;
- the exit code (0 light, 1 full, 2 error). Mutation: swap them. Killed by: `test_light_accepts_relationship_and_plain_decision` and `test_light_refuses`;
- a missing change id is `bad-input` (exit 2), and a malformed id never reaches a path. Mutation: report a missing id as `full`. Killed by: `test_light_missing_change_is_bad_input` and `test_light_bad_id_is_bad_input`.

- Satisfies: owner D1 (limits) and D2 (a script decides).
- Decisions applied: A1, A2.
- **Test retention:** Permanent.

Output: the first line is `light changes/<id>.json` (exit 0) or `full changes/<id>.json` (exit 1), followed by one `  <reason>` line per limit the run breaks, in a fixed order.

- [ ] **Step 1: RED tests.** Build each repository with `make_repo` and the shop model from `test_architecture_records_change.py`. Write a change file through `change` itself (before copy, edit, `change`) so its shape is real. Tests:
  - `test_light_accepts_relationship_and_plain_decision`: adds `c -> b` and a decision without `obligations`. Expect exit 0 and stdout `light changes/2026-12-09-x.json\n`.
  - `test_light_refuses[...]`, parametrised over each limit. Expect exit 1, first line `full changes/…`, and the reason line, e.g. `  element shop.d added`, `  decision D-9 has obligations`, `  gap shop.b -> shop.a added`, `  check exit 1`, `  run is epic, not later-stage`, `  nothing added`.
  - `test_light_lists_every_reason`: an element added and a gap added together give both lines, in that order.
  - `test_light_missing_change_is_bad_input`, `test_light_bad_id_is_bad_input`, and `test_light_usage` (no `--id`).
- [ ] **Step 2: run RED.** `uv run pytest -q tests/scripts/test_architecture_records_light.py`. Expected: FAIL (`unknown subcommand light`).
- [ ] **Step 3: GREEN.** Write `light.mjs` and `runLight`: find the change in `loaded.records.changes` by id, read the added decisions from `loaded.records.decisions`, and print as above.
- [ ] **Step 4:** `uv run pytest -q tests/scripts/test_architecture_records_light.py tests/scripts/test_architecture_records_args.py tests/scripts/test_architecture_records_change.py`. Expected: PASS.
- [ ] **Step 5: REFACTOR.** Check duplication against `change.mjs`.
- [ ] **Step 6: commit:** `feat: architecture-records light command (#46; #47 step 10 C1b-1)`.

### Task 2: the skill text

**Tier:** strong. The wording is what the agent follows, and A3 is sensitive to it.

**Files:**
- Modify: `skills/defining-architecture/SKILL.md` (the Overview's core principle line, and the Steps paragraph)
- Modify: `skills/defining-architecture/references/amendment.md` ("Steps 4 to 6": a light-path paragraph)
- Modify: `skills/defining-architecture/references/tools.md` (the `light` entry)
- Test: `tests/scripts/test_defining_architecture_contract.py`

**Callers that move with this task:** the C1 Steps-paragraph pin in the contract test.

**Reviewer looks at:**
- the light path is gated on all four conditions: `light` prints `light`, the run is later-stage, the class is Low or Medium, and the request quotes the owner's choice. Mutation: delete one condition from the text. Killed by: `test_light_path_conditions_are_pinned`;
- the light path's reply still lists each cross-cutting decision that binds a touched element as unchanged, still shows the generated documents, and `[ARCH-APPROVED]` still follows self-review and the audit. Mutation: drop the "unchanged" listing. Killed by: `test_light_path_keeps_review_and_decisions`;
- `light` runs after the last `change` before the combined reply, and again after any rerun of `change`. Mutation: delete the rerun clause. Killed by: `test_light_path_conditions_are_pinned` (the phrase "after the last `change`").

- Satisfies: owner D1, D3 (C1b-1 scope: the audit and `[ARCH-APPROVED]` stay separate) and D4 (Low and Medium only).
- Decisions applied: A3, A4.
- **Test retention:** Permanent.

- [ ] **Step 1: RED.** Add the two contract tests, asserting the phrases written in step 3. Run `uv run pytest -q tests/scripts/test_defining_architecture_contract.py`. Expected: FAIL.
- [ ] **Step 2:** check that the C1 Steps pin still holds, or move it with the text.
- [ ] **Step 3: GREEN.** Edit the text:
  - The SKILL.md Steps paragraph keeps "one step at a time" as the default and adds: "**Light path:** after step 3, run `light`. When it prints `light`, the run is later-stage, the class is Low or Medium, and the diff request quotes the owner's choice, present steps 4 to 6 as one reply with one approval (`references/amendment.md`). Otherwise each step is its own reply."
  - In the Overview, "nothing is approved in one step" is unchanged: step 7's `[ARCH-APPROVED]` is still separate.
  - `amendment.md` gets the light-path reply's contents.
  - `tools.md` gets the command.
- [ ] **Step 4:** `uv run pytest -q tests/scripts/test_defining_architecture_contract.py tests/test_check_skill_all.py`, plus `python3 skills/writing-skills/scripts/check-skill.py skills/defining-architecture --strict`. Expected: PASS and clean.
- [ ] **Step 5: REFACTOR.** Re-read the Steps paragraph whole, for A3's sensitivity: no sentence may suggest that a baseline run or an epic run merges steps.
- [ ] **Step 6: commit:** `feat: defining-architecture light path for small later-stage amendments (#46; #47 step 10 C1b-1)`.

### Task 3: eval cases A4 and A5

**Tier:** standard.

**Files:**
- Create: `evals/a4-light-path-applies/{prompt.md,case.yaml,scaffold.sh,history.jsonl,graders/*.md}`
- Create: `evals/a5-light-path-not-met/{…}`
- Modify: `evals/_lib/histories.py` (A4 and A5 turns), `tests/test_evals_layout.py` (the history-case list), `docs/design/skill-architecture.md` (§13 row B34), `evals/README.md` (fixtures line)

**Callers that move with this task:** `tests/test_evals_layout.py::test_history_cases_are_the_architecture_cases`.

**Reviewer looks at:**
- each grader checks behaviour that tells the two paths apart, not wording: in A4, steps 4–6 are presented in one final message with one approval; in A5, the final message is step 4 alone. Both run `light`. Mutation: a final message showing only step 4 must fail A4. Killed by: A4's `one-reply` grader (checked on main in Task 4's RED run). Mutation: a final message that also asks to approve the diff or the gap must fail A5. Killed by: A5's `step-4-alone` grader.

This task is one atomic eval change: the layout test checks the register, the history list and the case files together, so they land in one commit.

Both cases use `evals/fixtures/order-events` (`check` exit 0, both change files approved), class Medium. The diff request quotes the owner's choice. The history holds the request, step 1 and its approval, and step 2. The live prompt approves step 2 and holds no standing approval, so the stopping point shows which path ran.
- A4 request: add `jobs -> refunds` (nightly jobs retry failed refunds) and one decision without `obligations`. `refunds` is bound by `order-event-format`, so the reply has to list that decision as unchanged.
- A5 request: add a `notifications` component, used by `refunds`. Adding an element disqualifies the run.

- [ ] **Step 1:** write both cases and the B34 row. Run `python3 evals/_lib/histories.py`.
- [ ] **Step 2:** `uv run pytest -q tests/test_evals_layout.py`. Expected: PASS.
- [ ] **Step 3: commit:** `test: A4/A5 light-path eval cases (#46; #47 step 10 C1b-1)`.

### Task 4: RED and GREEN evals, baselines

**Tier:** standard.

- [ ] **Step 1:** install `bubblewrap` and `socat` (done). Set `TMPDIR=~/evaltmp` (outside `/tmp`), and run from a clean copy of the tree without `.venv` (`evals/README.md`).
- [ ] **Step 2: RED** on main (`git worktree add` at `41ad0ca`): A4 and A5, Sonnet, `--runs 3`. A2 and A3 reuse C1's 0.17.1 numbers in `docs/evidence/baselines.md`. Expected: A4 fails `one-reply` (main has no light path) and every `light-ran` grader fails.
- [ ] **Step 3: GREEN** on the branch: A2, A3, A4 and A5 on Sonnet, `--runs 3`. Pass bar: A4 and A5 pass in 3 of 3 runs; A2 holds 3/3 (it adds an element and has drift, so it stays on the full path); A3 holds at least 5 of 6, as in C1.
- [ ] **Step 4:** add a `docs/evidence/baselines.md` section, then commit `docs: C1b-1 eval baselines (#46; #47 step 10 C1b-1)`.
