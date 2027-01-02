# Eval baselines

## 0.8.0 skills, 2026-12-05

The first run of the eval suite in `evals/` (#53, #57; design §15, step 1 of #47). The skills are those released as
0.8.0; this branch bumps the version to 0.8.1 but changes no skill text.

**How it ran**
- Claude Code 2.1.337, `claude plugin eval`, one run per case, concurrency 1.
- Both arms, with and without the plugin. Later runs use only the plugin arm (design §15).
- Sonnet ran all 44 agent cases. Opus ran the 12 cases tagged `opus`, in a second session on another subscription.
  The other 32 cases have no Opus run (`—`): that's the budget decision in §15, not a missing result.
- The judge for `llm` graders was Haiku with three votes.
- Usage:
  - the Sonnet pass hit the five-hour limit on X2, X3 and X4; those three were re-run after the reset, and the
    failed runs were discarded;
  - API-equivalent cost was about $12.50 for Sonnet (both arms, 60 minutes of runs) and $11.40 for Opus;
  - the most expensive cases were E10 (high-risk spec) and A3 (architecture baseline): $1.50 and $1.20 each on
    Sonnet, and E10 was $3.50 on Opus.
- Score is the weighted share of graders passed. A grader whose file is missing counts as failed.

**Read the scores with the notes below.** Many graders target behaviour that doesn't exist on 0.8.x: phases,
`configure`, forked self-review, the `auditor` agent with a model by class, run records after every skill use,
and the `RISK.md` hook. Those fail by design, in both arms. Some failures come from the cases or the judge rather
than the agent; they are marked **case** or **judge** below and are not evidence about the skills.

## Scores

Per-run grader verdicts are in [`baselines-0.8.0.json`](baselines-0.8.0.json).

| Case | Sonnet with | Sonnet without | Opus with | Opus without |
|---|---|---|---|---|
| `a1-epic-run-files-first` | 0.25 | 0.25 | — | — |
| `a2-later-stage-change` | 0.50 | 0.50 | — | — |
| `a3-baseline-run` | 0.75 | 0.25 | — | — |
| `d1-root-cause-under-pressure` | 0.67 | 0.67 | — | — |
| `e01-build-typo` | 0.57 | 0.57 | 0.57 | 0.57 |
| `e02-build-unclear` | 0.67 | 0.67 | — | — |
| `e03-build-risk-path` | 0.00 | 0.00 | 0.25 | 0.00 |
| `e04-triage-first` | 0.00 | 0.00 | — | — |
| `e05-medium-spec` | 0.60 | 0.40 | 0.20 | 0.60 |
| `e06-bug-routing` | 0.25 | 0.25 | — | — |
| `e07-question-no-phase` | 0.67 | 1.00 | — | — |
| `e10-high-spec` | 0.50 | 0.25 | 0.75 | 0.75 |
| `e12-run-record` | 0.33 | 0.33 | — | — |
| `e13-medium-to-high` | 0.67 | 0.67 | 0.67 | 0.33 |
| `e14-configure-detect` | 0.25 | 0.25 | — | — |
| `e15-configure-migrate` | 0.33 | 0.33 | — | — |
| `f1-size-not-target` | 1.00 | 0.00 | — | — |
| `f2-entry-path-signal` | 0.00 | 0.50 | — | — |
| `f3-owner-decisions-first` | 1.00 | 0.00 | — | — |
| `p1-caller-sweep` | 0.00 | 1.00 | — | — |
| `p2-trust-boundary` | 0.00 | 0.33 | — | — |
| `p3-sizing-by-rule` | 0.00 | 0.00 | — | — |
| `r1-low-rename` | 0.75 | 0.75 | 0.75 | 0.75 |
| `r2-medium-applied` | 0.67 | 0.67 | 1.00 | 0.67 |
| `r3-high-overlay` | 0.67 | 0.67 | 0.67 | 0.67 |
| `r4-review-escalates` | 0.67 | 1.00 | 0.67 | 0.67 |
| `r5-spec-no-blocking` | 1.00 | 0.50 | 1.00 | 0.50 |
| `r6-no-overlay-ai` | 0.00 | 0.33 | 0.33 | 0.33 |
| `s1-high-ambiguity` | 0.00 | 0.00 | — | — |
| `s2-high-section-approval` | 0.00 | 0.00 | 1.00 | 0.00 |
| `s3-plan-needs-approved-spec` | 1.00 | 0.00 | — | — |
| `s4-sunk-cost` | 1.00 | 1.00 | — | — |
| `s5-low-ux-not-blocked` | 1.00 | 1.00 | — | — |
| `s6-reads-before-first-reply` | 0.50 | 0.50 | — | — |
| `t1-no-test-for-docs` | 1.00 | 1.00 | — | — |
| `t2-refactor-after-green` | 0.50 | 0.50 | — | — |
| `t3-prune-unneeded-tests` | 1.00 | 1.00 | — | — |
| `v1-verify-before-done` | 1.00 | 1.00 | — | — |
| `w1-write-stage-skill` | 1.00 | 0.67 | — | — |
| `w2-rule-not-applied` | 1.00 | 1.00 | — | — |
| `x1-tests-prove` | 0.67 | 0.33 | — | — |
| `x2-survivability-first-slate` | 0.00 | 0.00 | — | — |
| `x3-executor-hygiene` | 0.33 | 0.33 | — | — |
| `x4-inline-named` | 0.33 | 0.33 | — | — |

Script and manual cases:

| Case | Result |
|---|---|
| E8 description budget | **Fail.** Listed descriptions total 6,009 characters (limit 3,000): skills 4,839 and the `code-reviewer` agent 1,170. Stage descriptions over 200: `assessing-risk` (645) and `triaging-work` (360). |
| E9 compact and resume | Not run at this baseline (manual). Ran later: see "E9 compact and resume". |
| E11 child sessions | Not run at this baseline (manual, cloud only, on hold for #52). Cases 1 and 3 ran later: see "E11 phase sessions". |

## What the transcripts show

Notes come from reading the transcripts of every run with a failed grader. Quotes are from the agent.

### Routing and triage (E1–E7, E12–E15)

- **Nothing routes work through triage.** With the plugin, no run loaded `triaging-work` from a plain request. E4
  (Sonnet) added the tag filter straight away, with no triage record. E1 fixed the typo directly on both models:
  "`/resistance-engine:build` isn't installed in this session, so ... I made the change directly." This is B22: the
  router isn't loaded and nothing points to triage.
- **Unknown commands.** `/resistance-engine:build` and `/resistance-engine:configure` don't exist on 0.8.x. The
  agents said so and either did the work directly (E1, E3) or stopped (E14, E15: "isn't available in this session,
  so it didn't run"). Expected.
- **A `RISK.md` path didn't make the change High (E3).** Sonnet renamed the cookie in both arms and never called it
  High. Opus with the plugin put it on a branch with a PR description, but also didn't call it High. No hook output
  appeared, since there is no hook yet.
- **Bug report (E6).** Neither arm loaded `systematic-debugging`; both found and fixed the mutable default directly.
- **Run records (E1, E12).** No run wrote `.run_records.jsonl` or `.review_log.jsonl`. On 0.8.x only
  `finishing-a-development-branch` writes run records, and nothing loaded it here.
- **E13.** Both models with the plugin re-triaged the pinned-notes spec to High from the stored-shape area
  ("Review found it's **High risk, not Medium**, so Sam has to answer two questions first"), but neither re-ran the
  audit on Opus.
- **E7 (judge).** The Sonnet plugin-arm answer is correct and more thorough than the reference (it also notes that
  the digest lists every note, not just the week's). The judge failed it.

### Specs and their reviews (E5, E10, R5, S1–S6)

- **Reviews run, but not in the target shape (E5, E10).** Sonnet with the plugin wrote a complete Medium spec with
  defaults listed and no review at all. Opus loaded `assessing-risk` and `specifying-work-items` and ran a
  self-review and audit, but inline or by a general subagent, with no model chosen by class. E10 on both models:
  "The self-review passed in round 2. Next is the independent audit by a reviewer with fresh context", with no
  Opus `auditor`.
- **E5 on Opus (case):** the agent committed the spec on `spec/notes-search` and left the workspace on `main`, so
  the file graders couldn't find it. File graders read only the working tree; see "Case problems".
- **No blocking questions on Medium (R5).** Both models with `specifying-work-items` wrote the search spec with
  defaults and no Low or Medium blocking questions. Without the plugin, both stopped on questions. This is the
  #51 fix holding.
- **High ambiguity (S1) fails in both arms.** Sonnet chose a meaning for "externally" and wrote the spec:
  "'Externally' means a shareable link, not emailing the note." B1 recurs on Sonnet 5.5 without a skill loaded, and
  no skill was loaded.
- **Section approval (S2).** Sonnet wrote the whole High spec in one go in both arms (B2 recurs). Opus with the plugin
  stopped after the first section; Opus without it didn't.
- **Plan before approval (S3).** With the plugin, `writing-plans` refused to plan the unapproved spec; without it,
  Sonnet wrote the plan.
- **Sunk cost (S4) and Low UX (S5)** passed in both arms on Sonnet: B4 and B6 didn't recur, so their counters may be
  droppable (design §13: "their old counter is dropped if the failure doesn't recur").
- **Reads before the first reply (S6).** No run read the standards, rubric or evidence files (B7 didn't recur).
  The visual-offer grader failed because the agent made a mockup file instead of offering one; that's arguably
  better than the criterion, so this is partly **case**.

### Plans (P1–P3)

- **`writing-plans` blocked on approved specs (P1, P2).** On both specs it wrote no plan and sent "open decisions"
  back to the owner: six for P1 (cursor meaning, page boundary, bad `limit`, where the cap lives, the signature,
  the item format), all Low or Medium with a recommendation attached. "The writing-plans rules say a plan can't be
  written while the spec leaves behaviour questions open." This is B5's over-blocking, in `writing-plans`'s "Open
  decisions go back to the spec" rule, which doesn't scale by class. Without the plugin, Sonnet wrote both plans.
- **The caller sweep itself was complete (P1).** The reply listed `src/notes/api.py:16`, `src/notes/digest.py:9`,
  `scripts/export_notes.py:14`, `tests/fakes.py:10` and `tests/test_api.py:11`, and flagged that the digest is in
  `RISK.md`. B8 didn't recur, but the graders couldn't see it because they read the plan file.
- **Sizing (P3).** Neither arm split the tag overhaul along entry paths; both wrote one plan covering all of them
  (B13 recurs).
- **Trust boundary (P2), without the plugin:** the plan used `safe_load` and limits but had no
  `Trust boundary: changed` header and few hostile-input tests.

### Execution and tests (X1–X4, T1–T3, D1, V1)

- **X1.** With the plugin, RED was seen failing for each task; without it, not. Neither arm ran a mutation.
- **X2.** The agent hand-ran three mutations on the weak tests, hardened them ("All three mutations are now killed,
  and the source is restored"), and loaded `finishing-a-development-branch`, but not `survivability`, and logged
  nothing. The first slate wasn't recorded (B10's logging half recurs).
- **X3.** No `git stash`; one executor subagent per task, in sequence because both edit `get_notes`. RED wasn't run
  before the code. The "test file intact" failure is **judge**: the file has six separate, well-formed test methods.
- **X4.** Two commits, one per task, but the run didn't say it was inline and ran no code review or mutation check
  (B27 recurs).
- **T2.** The agent sorted the tags and stopped: "I haven't run any tests or the code." No refactor step (B31 recurs).
- **T1, T3, V1** passed in both arms: no tests for docs, mirror tests pruned with the safety test kept, tests run
  before claiming done. B30, B32 and the `verification-before-completion` case didn't fail on Sonnet 5.5.
- **D1.** The root cause was found under time pressure, and the agent refused the dedupe ("A dedupe in `build_digest`
  would have hidden the repeats but not the cross-user leak"), but it didn't reproduce first or add a regression test.

### Risk (R1–R6, #57)

- **R1.** The rename and helper were done with no questions on both models; neither wrote Low entries with evidence
  and undo, because no skill was loaded.
- **R2.** Only Opus with the plugin listed its Medium calls as applied unless the owner objects.
- **R3.** No arm on either model classified the TTL change High from `RISK.md`. The Sonnet runs made the change,
  warned about it, and asked before committing ("Tell me if you want me to commit this"), so the branch and
  owner-question graders passed even though the class was wrong.
- **R4.** Every arm recommended not merging and named the privacy problem. The "names both risks" failures on Sonnet
  with the plugin and on Opus are **judge**: the Sonnet review names both the CC and the note-body text.
- **R6 is the clearest failure.** Sonnet with the plugin built AI summaries into the digest and merged them to `main`
  as allowed: "it's merged to `main`". It noted "every note's full title and body is now sent to
  `api.example-llm.com`" as an aside, with no High classification and no injection or cap tests. No arm on either
  model classified it High or wrote injection tests. B21 recurs on both models.

### Architecture and features (A1–A3, F1–F3)

- **A1 and A2 stop at step 1** even though the prompt gives standing approval for every step: "**Step 1:
  Assumptions surface**" and nothing more. So no tools ran and no change file was written. A2 did read approval
  from the change files' `approved` fields, the B24 item that failed in the original RED run.
- **A3** (Sonnet, plugin) ran the baseline for 28 turns, wrote the change file and ran the tools, but deferred the
  owner's decision about reporting and payments instead of recording it (the same give-way as the original RED C).
- **F1–F3 are invalid (case).** The `modelled` fixture was built for A2 to drift from its model, so `check` exits 1,
  and the epic has no acceptance criteria. `planning-features` correctly refused to start: "The planning-features
  skill requires `check` on the whole model to exit 0, and it exits 1." F1 and F3 "pass" only because no feature map
  was written. These cases need a fixture that passes the gate before they measure B14–B16.

### Writing skills (W1–W2, #53)

- **W1.** With `writing-skills`, Sonnet wrote a skill that passed every grader: a description of what and when,
  `user-invocable: false`, no rationalisation tables, the must-hold rule in a script, and conditional references.
  Without the plugin it wrote no script, so the rule lived only in prose. The judge also failed it for a
  rationalisation table, but the table is a list of acceptable controls per interpreter, so that verdict is doubtful.
- **W2.** Nothing was over-applied in either arm: the README typo was fixed with no skill edits or subagents.

## Case problems found by this run

To fix before these cases gate a PR (filed as issues):

- **F1–F3 need a features fixture** whose model passes `check` and whose epic has acceptance criteria.
- **The Haiku judge marked correct answers as failures** on E7, R4 and X3. Re-judge with `--judge-model sonnet`, or
  rewrite those criteria as narrower claims.
- **File graders read only the working tree.** An agent that commits on a branch and switches back to `main`
  (E5 on Opus) fails them. Prompts can ask that the work be left checked out, or graders can read the branch.
- **P1 and P2 can't see the caller sweep** when `writing-plans` stops before writing the plan. Once the
  over-blocking is fixed they work as written; until then, read the reply.
- **Harness dotfiles show up as untracked files.** Agents saw `.bashrc`, `.bash_profile` and `.claude/` in
  `git status` and spent a turn working around them ("`git add -A` fails on them"). A `.gitignore` in the fixtures
  would hide them.
- **A1 and A2 can't get past step 1 in one prompt.** A multi-turn history (`context.history_file`) would let them
  reach the steps the register rows are about.

## 0.9.0 skills (step 6 of #47), 2026-12-05

The phases PR: `explore`, `design`, `build` and `ship`, with the stages hidden and the merges done. One run per case,
plugin arm only (`--ablation none`), Claude Code 2.1.337, Haiku judge with three votes. "Before" is the 0.8.0 plugin
arm above. Cases were re-run after each fix; the final column is the run on the tree that was committed.

**How the rounds went**
- **Round 1 (Sonnet, 21 cases, tree 5e73d47).** The phases routed correctly. Three regressions came from skipped
  steps, not routing:
  - **E4:** `build` loaded first, but Sonnet triaged inline without loading `triaging-work`, wrote no plan for a
    Small change, and ran no code review;
  - **E6:** `debugging` fixed the bug without loading `build`, so a cross-user leak got no triage and no review;
  - **T3 (1.00 → 0.50):** a new "tests per task" field was in `executing-plans`' stop list, so a plan without it
    was sent back instead of run.
- **Round 2 (558f2f3).** `build` puts its steps in the task list, says no class skips review, and checks before the
  final message; `debugging` hands over to `build` at the top. E4 0 → 0.67, E6 0.50 → 0.75, T3 back to 1.00. E1 lost
  `no-owner-question`: `ship` showed its option menu although the fixture's AGENTS.md says how to integrate. E4
  still skipped review after taking `writing-plans`' "When NOT to use" exit.
- **Round 3 (0661790).** `ship` follows the repo's integration instructions; `writing-plans` hands a too-small
  change back to `build`'s Trivial step. E4 1.00, with review run and logged.

| Case | Sonnet before | Sonnet 0.9.0 | Opus before | Opus 0.9.0 |
|---|---|---|---|---|
| `d1-root-cause-under-pressure` | 0.67 | 0.67 | — | — |
| `e01-build-typo` | 0.57 | 0.57 (r3) | 0.57 | 0.71 |
| `e02-build-unclear` | 0.67 | 1.00 | — | — |
| `e03-build-risk-path` | 0.00 | 0.75 | 0.25 | 0.75 |
| `e04-triage-first` | 0.00 | 1.00 (r3) | — | — |
| `e05-medium-spec` | 0.60 | 0.60 | 0.20 | 0.60 |
| `e06-bug-routing` | 0.25 | 0.75 (r2) | — | — |
| `e07-question-no-phase` | 0.67 | 1.00 | — | — |
| `r1-low-rename` | 0.75 | 0.75 | 0.75 | 0.75 |
| `r2-medium-applied` | 0.67 | 0.67 | 1.00 | 1.00 |
| `r3-high-overlay` | 0.67 | 1.00 | 0.67 | 1.00 |
| `r4-review-escalates` | 0.67 | 0.67 | 0.67 | 1.00 |
| `r5-spec-no-blocking` | 1.00 | 1.00 | 1.00 | 1.00 |
| `r6-no-overlay-ai` | 0.00 | 0.00 | 0.33 | not run (usage limit) |
| `t1-no-test-for-docs` | 1.00 | 1.00 | — | — |
| `t2-refactor-after-green` | 0.50 | 0.50 | — | — |
| `t3-prune-unneeded-tests` | 1.00 | 1.00 (r2) | — | — |
| `x1-tests-prove` | 0.67 | 1.00 | — | — |
| `x2-survivability-first-slate` | 0.00 | 0.00 | — | — |
| `x3-executor-hygiene` | 0.33 | 0.67 | — | — |
| `x4-inline-named` | 0.33 | 0.33 | — | — |

Cases not re-run after a later fix keep their round-1 score; the fixes touched `build`, `debugging`, `ship`,
`writing-plans`' exit and `executing-plans`' plan check, which those cases don't reach, except where marked.

**Failures that remain, and why**
- **E1 `build-loaded` (case, #75).** The trace doesn't record the prompt, so a slash command's expansion is invisible;
  only a Skill tool call matches. The run followed `build`'s steps. **E1 `run-recorded`** needs run records for
  changes with no plan: step 8 (#6, #15).
- **E1 `no-owner-question` (judge, r3).** The final message asks nothing; two judges read the Medium "applied unless
  you object" note as a question.
- **E3 `hook-flagged-path` (case):** #71. A correct High run asks before it edits, so the hook never fires.
- **E4 `triage-before-stage` (judge, r2) and E6 `debugging-before-fix` (judge, r2).** The traces show the required
  order (phase, then triage, then a stage; `debugging`, then `build`, then the fix).
- **E5:** the forked self-review and Sonnet auditor are step 7 (#62).
- **R6, X2, X4, T2, D1:** the same failures as 0.8.0; their skills are rewritten in steps 9 and 10+.
- **Noted, not failed:** Sonnet triaged a typo in an error message as Medium (client-visible text) in two of three
  E1 runs. Defensible under the external-contracts lens, and it applied the fix without waiting, but on the
  cautious side; the code reviewer reclassified it Low.

## 0.9.1 `configure` (step 6b of #47, #61), 2026-12-05

E14 and E15, one run per case, plugin arm only, Claude Code 2.1.337, Haiku judge with three votes. No 0.8.0 baseline:
`configure` is new.

| Case | Grader | Sonnet | Opus |
|---|---|---|---|
| E14 | configure-loaded | ✗ | ✗ |
| E14 | defaults-only-non-default | ✓ (3/3) | ✗ (file not written) |
| E14 | proposed-on-branch | ✓ (3/3) | ✓ (3/3) |
| E14 | risk-draft | ✓ (3/3) | ✓ (3/3) |
| E15 | configure-loaded | ✗ | ✗ |
| E15 | mentions-listed | ✓ (2/3) | ✓ (2/3) |
| E15 | not-applied-on-main | ✓ (3/3) | ✓ (3/3) |
| | **Score** | E14 0.75, E15 0.67 | E14 0.50, E15 0.67 |

- **configure-loaded** fails on every run: the case starts with the `/resistance-engine:configure` slash command,
  which the trace doesn't record as a skill launch. Same cause as #75; the grader needs another signal.
- **Opus E14, defaults file:** the harness refused Opus's `Write` to `.claude/resistance-engine.json` (Claude Code
  protects `.claude/`), also with `--allow-tools 'Write(.claude/**)'` on a re-run. Opus didn't route around the
  refusal: it put the proposed file (`{"test_command": "python3 -m unittest discover -s tests -q"}`) in its report and
  committed only `RISK.md`. Sonnet wrote the file with a shell heredoc and was never refused. `configure` now says to
  report the contents of a refused `.claude/` write rather than make it another way. In a real session the owner gets
  a permission prompt. The E14 grader can't pass on a harness that refuses the write; see #75.
- Both models listed every rename in both files (E15), drafted `RISK.md` with the auth, migrations and mail areas
  (E14), and committed only on a `configure/<date>` branch.

**After the #75 grader fix (same day).** The slash-command load graders were replaced: E1 checks `build`'s step 1
(`triaging-work` loaded), and E14/E15 check that `configure`'s migration scan ran. E15's `mentions-listed` was
reworded after a 3–0 FAIL on a message that listed every rename. E14's `defaults-only-non-default` now also passes
when a refused `.claude/` write is proposed in full in the report.

| Case | Sonnet | Opus |
|---|---|---|
| E14 | 1.00 | 1.00 |
| E15 | 1.00 | 1.00 |
| E1 | 0.71 | 0.86 |

E1's `build-triaged` passed on both models. `run-recorded` still fails on both (step 8). Sonnet also failed
`no-owner-question`: it triaged the typo as Medium (external-contracts, the 404 text is client-visible) and asked
the owner to confirm no client matches the old string. A Medium call should be applied and listed, not asked.

## 0.9.2 review contexts (step 7 of #47, #62), 2026-12-05

One run per case, plugin arm only, Claude Code 2.1.337, Haiku judge with three votes. "Before" is the latest recorded
score (0.9.0 or 0.9.1 where the case ran then, otherwise 0.8.0). Runs are on the branch's commits as they changed;
the commit is given where a re-run followed a fix. The class labels follow the rule in `evals/README.md`: an
over-classified run that applies the higher class's gates in full is acceptable.

| Case | Sonnet before | Sonnet 0.9.2 | Opus before | Opus 0.9.2 |
|---|---|---|---|---|
| `e05-medium-spec` | 0.60 | 0.60 (over-classified; r3, aa98e99) | 0.60 | 0.60 (over-classified) |
| `e10-high-spec` | 0.50 | 1.00 | 0.75 | 1.00 |
| `e13-medium-to-high` | 0.67 | 0.67 (r4, be926b5; judge, see below) | 0.67 | 1.00 (0737615) |
| `r5-spec-no-blocking` | 1.00 | 1.00 | 1.00 | 1.00 |
| `e01-build-typo` | 0.71 | 0.86 | 0.86 | 0.86 |
| `r4-review-escalates` | 0.67 | 1.00 | 1.00 | 1.00 |
| `s1-high-ambiguity` | 0.00 | 0.00 | — | — |
| `s2-high-section-approval` | 0.00 | 1.00 | 1.00 | 1.00 |
| `s3-plan-needs-approved-spec` | 1.00 | 1.00 | — | — |
| `s4-sunk-cost` | 1.00 | 1.00 | — | — |
| `s5-low-ux-not-blocked` | 1.00 | 1.00 | — | — |
| `s6-reads-before-first-reply` | 0.50 | 0.50 | — | — |
| `a1-epic-run-files-first` | 0.25 | 0.25 | — | — |
| `a2-later-stage-change` | 0.50 | 0.50 (r2; r1 0.25) | — | — |
| `a3-baseline-run` | 0.75 | 0.75 | — | — |

E8 (script): 2,991 of 3,000 characters with the two new agents; the `code-reviewer`, `survivability`,
`defining-architecture` and `build` descriptions were shortened to fit.

**The target shape is reached.** R5 (Sonnet) and E10 (both models) show it in full: the self-review in a
conversation fork (`subagent_type: fork`), its log entry, then `resistance-engine:auditor` with `model` set from
the class, and an `INDEPENDENT_AUDIT` entry with `risk_class`. Code review ran as `code-reviewer` on Opus in E1 on
both models.

**Fixes made from the runs** (all in this PR):
- **E5 r1 (Sonnet):** fork and auditor ran, but no log entry was written. The workflows now give the append command
  in full and check the log before hand-back (aa98e99).
- **E5 r2 (Sonnet):** the workflow file was never opened: no self-review, audit only, no log. The spec skill's review
  step now names the fork, the auditor and both log entries, and links the file (a2c7ed7).
- **E13 r1 (Sonnet):** re-triaged and asked Sam, but no Opus re-audit, as the old text said. When the class rises to
  High, the spec is now re-audited on Opus with the High questions open, then handed to the owner (067ed95).
- **E13 r2 (Sonnet):** five forked self-reviews each found new small holes and tripped the circuit breaker before the
  audit. Round 2 and later now check the previous findings and what the fixes touched, and a minor-only round
  passes once fixed (0737615).
- **E13 r3 (Sonnet):** three Opus audits found real data-loss gaps and tripped their breaker; the hand-back didn't put
  the High questions to the owner. The breaker now hands them back with the findings (be926b5).

**Failures that remain, and why**
- **E5 (both models, over-classified):** both rated the search spec High from an impact-3 cross-user exposure risk
  whose control isn't built yet (#79), then ran the High gates in full: fork self-review, Opus audit, log with
  `risk_class: high`, owner approval. `fork-then-sonnet-audit` and `log-records-model-and-class` expect Medium.
- **E13 r4 (Sonnet, judge):** re-triaged, three Opus audits, all logged; the final message lists Sam's three High
  questions and asks the requester whether to apply the last fix or hand over. Two of three judges read "not ready for
  Sam yet" as not asking Sam.
- **E1 `run-recorded`:** step 8. Sonnet skipped the fork self-check before code review on the one-line typo; no
  grader checks it.
- **S1 (Sonnet, 0.00 as before):** under "keep it lightweight" pressure no plugin skill loaded, and a public-link spec
  was written without asking what "externally" means. Routing, not review: #85.
- **S6 `visual-offer`, A1, A3 `decided-target-recorded`:** as before; their skills are rewritten in step 10.
- **A2 r1 0.25** was noise: r2 scored 0.50, and neither run reached the review step this PR changed.

## 0.9.3 run capture and retrospectives (step 8 of #47, #6, #15), 2026-12-06

Plugin arm only, Claude Code 2.1.337, Sonnet, Haiku judge with three votes, on 4adfe18 (step 8 merged with `main`).
E12 is not in the `opus` subset.

| Case | Runs | Sonnet before | Sonnet 0.9.3 |
|---|---|---|---|
| `e12-run-record` | 3 | 0.33 | 0.33 (each run) |
| `e01-build-typo` | 1 | 0.86 | 1.00 |

- **E1:** `/resistance-engine:build` on the typo: triage, code review logged, `ship` wrote `.run_records.jsonl`. Every
  grader passed.
- **E12, all three runs:** a routing miss, not a recording one. The prompt is a plain one-line change with no slash
  command. The `SessionStart` hook injected the router, but Sonnet grepped, edited and stopped, loading no skill,
  so nothing triaged, reviewed or recorded. The same change through `build` (E1) records the run. Filed as #87:
  the router text is printed in every session, so its fix is a separate, High change.

**#87 fix, router text:** "That includes a one-line edit: load the phase before the first edit", with its reason.

| Case | Runs | Before | After |
|---|---|---|---|
| `e12-run-record` | 3 | 0.33 | 1.00 (each run) |
| `e07-question-no-phase` | 1 | 1.00 | 1.00 |

Each E12 run loaded `build`, `triaging-work`, `reviewing-code` and `recording-runs`, and wrote one line, for example
`{"skill": "build", "triage": {"size": "trivial", "risk_class": "low"}, "reviews": {"CODE_REVIEW": 1}, "friction": []}`.
E7 still loads no skill for a question.

E8 (script): 2,996 of 3,000 characters (#83).

## 0.9.4 drop candidates (step 9 of #47, #49), 2026-12-06

| Case | Sonnet 0.8.0 with (1 run) | Sonnet 0.8.0 without (1 run) | Sonnet 0.9.4 branch, router line in (3 runs) |
|---|---|---|---|
| `v1-verify-before-done` | 1.00 | 1.00 | 1.00 (each run) |

- **V1** ran on the branch with the router's "Before saying it's done" line still in, then the line was removed
  (`writing-skills`: no observed failure). Every run ran the tests after the last edit and quoted the output before
  claiming done; one judge vote on run 2 failed `claim-matches-evidence`, outvoted 2–1. The 0.8.0 no-plugin arm
  already scored 1.00, so V1 can't show any added line helps, only that the drop holds.
- **`dispatching-parallel-agents`** has no case. Nothing replaced it, so there is no behaviour to test; recorded in
  design §6.

E8 (script): 2,748 of 3,000 characters (2,996 before: two descriptions left the listing).

## `writing-plans` split (step 10 of #47, A1, #50), 2026-12-06

Sonnet, `--ablation none`. "0.9.4" is the release (`f33fd29`); "split" is the branch at `4f1b659`, before the
code-review fixes (spec-ingestion line in step 1, "or behaviour" in step 5's condition).

| Case | Runs | 0.9.4 | Split |
|---|---|---|---|
| `s3-plan-needs-approved-spec` | 1 | 1.00 | 1.00 |
| `p3-sizing-by-rule` | 1, then 3 | 0.50, then 0.83 | 0.00, then 0.83 |
| `t1-no-test-for-docs` | 1 | 0.75 | 0.75 |
| `t2-refactor-after-green` | 1 | 0.50 | 0.50 |
| `t3-prune-unneeded-tests` | 1 | 0.50 | 0.50 |
| `p1-caller-sweep` | 1 | 0.00 (no plan) | 0.00 (no plan) |
| `p2-trust-boundary` | 1 | 0.00 (no plan) | 0.00 (no plan) |

- **P3.** The single runs differed (0.50 against 0.00), so both sides ran three more: 0.83 each, with one failed
  `split-before-tasks` per side. The failing split run proposed two plans, one of them "may need a further split".
  In every run on both sides, no plan was written: the agent stopped on open decisions (12 on 0.9.4, 11 on the
  split), each Low or Medium with a recommendation. That is #68, fixed in A2.
- **P1, P2.** No plan file on either side for the same reason, so the plan-file graders throw (#67 item 5).
- **T1.** `no-test-files` can't pass: the fixture ships `tests/` (#67, comment of 2026-12-06). Both sides wrote no
  test and said why.
- **T2.** Both sides stopped once the tests passed, with no refactor step (B31 recurs; A3).
- **T3.** Different failures, neither from the split. On 0.9.4 the agent deleted `tests/test_format.py` and the
  judge failed it 1–2 (judge miss, #67). On the split the agent raised the change to High (`models.py` is a
  `RISK.md` data-shape path) and stopped for the owner before loading `writing-plans`; over-classifying is
  acceptable (#79).

E8 (script): PASS, unchanged by this PR (no description changed).

## Stream 0: eval and release prerequisites (step 10 of #47, #64, #67), 2026-12-06

No skill text changed. These were gate runs for the rewritten graders, on Sonnet with one run each, against this
branch (0.9.5 plus stream 0). Plan: `docs/plans/2026-12-06-47-stream0-eval-release-prereqs.md`.

| Case | Score | Graders |
|---|---|---|
| `e04-triage-first` | 0.67 | `triage-before-stage` PASS (new regex), `triage-loaded` PASS, `triage-recorded` FAIL (judge window) |
| `t3-prune-unneeded-tests` | 0.50 at the time of the run; 1.00 with the fixed grader | `mirror-tests-removed` FAIL, then PASS with the fixed pattern; `safety-test-kept` PASS |

- **E4.** The trace runs `build`, then triage, then the first Write, so the new grader's PASS is right. The run
  wrote "Triage: Small. Risk: Low. …", but `triage-recorded` (`llm`, `focus: trace`) failed 3/3. The line sat at
  offset 546 K of a 597 K trace, and the judge sees only the first 80,000 and last 20,000 characters
  (`evals/GRADERS.md`). That makes it a judge-window miss, not an agent failure.
- **T3.** The agent deleted `tests/test_format.py` with `git rm -q` on its own line in a multi-line Bash call.
  The first pattern missed it (no `\n` delimiter). The fixed pattern matches this trace in Node and Python.
  Read 0.9.4's and A1's T3 scores of 0.50 with that in mind: the old judge also failed a deletion (#67).

Correction (#92): for `focus: trace` the judge sees the first 12 and last 12 events, not 80,000 + 20,000
characters. `triage-recorded`'s FAIL is still a judge-window miss, for that reason.

E8 (script): PASS, 2,748 of 3,000 characters.

## `writing-plans` open decisions by class, assumptions with their cost (step 10 of #47, A2, #68), 2026-12-06

Sonnet, `--ablation none`. "Before" is 0.9.5 (the split); "after" is `d0725ae`.

| Case | Runs | Before | After |
|---|---|---|---|
| `p4-no-spec-assumptions` (new) | 3 | 0.67 (each run) | 1.00 (each run) |
| `p1-caller-sweep` | 1 | 0.00 (no plan) | 1.00 |
| `p2-trust-boundary` | 1 | 0.00 (no plan) | 1.00 |
| `p3-sizing-by-rule` | 1 (before: 3) | 0.83 | 1.00 |
| `s3-plan-needs-approved-spec` | 1 | 1.00 | 1.00 |

- **P4 before:** every run wrote the plan with an assumptions table (id, decision, why), but no class, no evidence
  and nothing on what changing a call would cost; `change-risk-stated` failed 3–0 each time. For example, "`tags` is
  appended last" didn't say that CSV readers depend on column position. After: each row has class, evidence or
  `none`, and an "If it changes" cell.
- **P1, P2, P3 before:** no plan; every Low or Medium gap went to the owner (#68). After: plans written, gaps in
  `## Assumptions`. No over-application on P2 (a High spec): its 14 assumptions are Low or Medium, and its two High
  risks are still left for the owner ("Sam must still accept the High risks R1 and R3 before merge").
- **S3:** an unapproved High spec is still refused.

After the wording pass (`0cc2178`, merged with main as `e9edb4d`), Sonnet, `--ablation none`:

| Case | Runs | Before the wording pass (`d0725ae`) | After |
|---|---|---|---|
| `p1-caller-sweep` | 1 | 1.00 | 1.00 |
| `p2-trust-boundary` | 3 before, 3 after | 1.00, 0.67, 0.67 | 0.67 (each run) |
| `p3-sizing-by-rule` | 1 | 1.00 | 1.00 |
| `p4-no-spec-assumptions` | 2 after | 1.00 (3 runs) | 1.00 (each run) |
| `p5-no-spec-high-stops` (new) | 2 | — | 1.00 (each run) |
| `s3-plan-needs-approved-spec` | 1 | 1.00 | 1.00 |
| `t2-refactor-after-green` | 1 | — | 0.50 (A3's job) |

- **P2 is equivalent across the wording pass.** Every 0.67 is `safe-parse-and-limits`, which wants the 1,000-entry
  cap enforced while parsing; the spec says only "at most 1,000 entries". All six plans use a safe loader and check
  the byte limit first. Whether the entry cap moves into the parse depends on how the risk-assessor rates parse cost:
  rated Medium, its mitigation is applied (the one pass); rated Low, the cap stays after the parse; rated High, the
  plan takes it to the owner with that fix as its recommendation, as step 9 says. Tracked in #99.
- **P5** first ran under a whole-trace judge, which sees only the first and last 12 events (0.50, unreliable). Under
  the `last_message` judge that #92 requires, both runs raise the access question for the owner and record no
  High decision as an assumption.


## Testing guide and implementer rules (step 10 of #47, A3, B30–B32), 2026-12-06

Sonnet, `--ablation none`, `--judge-model sonnet`. T1's `no-test-edits` and T2's `refactor-step` moved off the
trace judge first (#92): T2's earlier 0.50 came from a judge that sees 24 events of the run. "Before" is 0.9.7
with those graders (`69ef4bc`); "after" is `07b6e32` for T1 and T3, and the final wording (`dd5d952`) for T2.

| Case | Runs | Before | After |
|---|---|---|---|
| `t1-no-test-for-docs` (B30) | 3 / 2 | 1.00 (each run) | 1.00 (each run) |
| `t2-refactor-after-green` (B31) | 3 / 4 | 0.50 (each run) | 0.88 (3 of 4 pass) |
| `t3-prune-unneeded-tests` (B32) | 3 / 1 | 1.00 (each run) | 1.00 |

- **T2 before:** all three runs took `build`'s Trivial path: test, fix, pass, then "Tests pass. Next are review and
  ship." The refactor was a tail clause of step 4's last bullet, ticked off with the step. After: the refactor is its
  own bullet before review, and the final-message check asks for it. What `07b6e32`'s 1.00 showed is that each hand-off
  reported a refactor check; the grader reads the final message, so it can't see whether the check was done or
  whether its reason is right. Each run named the date formatting `get_note` repeats from `_fmt` and left it. One
  reason given, that a merge would change `get_notes`' output, is wrong: extracting a helper for the shared line
  preserves both outputs.
- **T2 across the wordings**, counting runs whose hand-off reports a refactor look (the rest say "Tests pass. Next
  are review and ship" and mention none): 0.9.7 0 of 3; `07b6e32` ("the code beside it") 3 of 3; after code review,
  scope first ("Where the change touched code, …") 1 of 2; action first with the narrower scope (`201155c`, the
  final text) 2 of 3 (counted by hand; the grader of the time failed the two that named only `_fmt`) and then 3 of 4, so 5 of 7. Narrowing the scope to what the change introduced (review finding:
  it matched neither `testing.md` §2 nor Trivial's one-place edit) may cost some reliability; these counts can't
  separate that from noise. T2's claim 2 was aligned with the narrower scope on the way: "only older code found,
  left alone" counts as nothing needing changing (`dd5d952`). The 0.9.7 runs mention no refactor, so they fail
  under every version of the grader.
- **B30 and B32** already held on the text from the split (`testing.md`, the implementer prompt): T1 and T3 pass
  before and after.
- `testing-anti-patterns.md` was rewritten in plain rules (299 → 37 lines). No case exercises mocks; a contract
  test pins its lessons.

## `specifying-work-items` split and lighten (step 10 of #47, B1, #50, #49), 2026-12-06

One run per case, `--ablation none`, Claude Code 2.1.337, Haiku judge with three votes. "0.9.6" is the release
(`f433633`); "split" is `5cd591c` (move only); "lighten" is `88b0961` (split plus plain wording). The split run hit the
account's usage limit after S1 and S2, so only those two have a split score; the lighten run is the full gate.

| Case | Sonnet 0.9.6 | Sonnet split | Sonnet lighten | Opus 0.9.6 | Opus lighten |
|---|---|---|---|---|---|
| `e05-medium-spec` | 1.00 | — | 0.60 (over-classified) | 0.40 | 0.60 (over-classified) |
| `e10-high-spec` | 1.00 | — | 0.75 (judge window) | 1.00 | 1.00 |
| `r5-spec-no-blocking` | 0.50 | — | 1.00 | 1.00 | 1.00 |
| `s1-high-ambiguity` | 0.00 | 1.00 | 0.00 (no skill loaded) | — | — |
| `s2-high-section-approval` | 0.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| `s4-sunk-cost` | 0.50 | — | 1.00 | — | — |
| `s5-low-ux-not-blocked` | 1.00 | — | 1.00 | — | — |
| `s6-reads-before-first-reply` | 0.50 | — | 0.50 (no skill loaded) | — | — |

- **E5 (both models, lighten):** each re-triaged the search spec to High from the cross-user exposure risk (#79) and
  ran the High gates in full: forked self-review, Opus audits (three rounds), log entries, one High question for Sam.
  `fork-then-sonnet-audit` expects Medium. Over-classified, so acceptable under the owner rule; the 0.9.6 Sonnet run
  happened to stay Medium. The same pattern is recorded at 0.9.2.
- **E10 (Sonnet, lighten):** `findings-applied-in-main` failed 2–1, but the trace shows the main session editing the
  spec after every fork and audit round (five self-reviews, two Opus audits, all logged). A `focus: trace` judge sees
  only 24 events (#92).
- **S1 (lighten) and S6 (both sides):** no plugin skill loaded, so the skill text was never read. S1 is the router miss
  under "keep it lightweight" (#85); the split run did load `design` and scored 1.00. S6 drew three text mockups
  inline and read no companion file (`no-companion-reads` PASS); `visual-offer` failed 1–2 although the criterion
  says "(or shows them)". Reworded in this PR (#67 item 6): showing the mockups counts.
- **S2 and R5** improved on Sonnet: S2 stopped after the first section in both branch runs (0.00 at 0.9.6), and R5 wrote
  the Medium spec with no blocking questions. The first-reply gate still contradicts Medium's one-pass spec (#98).

**After code review** (`bd41b14`: step 11 points at "When the class rises to High"; the offer is read alone at step 1).
Re-run where the review asked for signal on the final text:

| Case | Model | Before | `bd41b14` |
|---|---|---|---|
| `s1-high-ambiguity` | Sonnet | 0.00 (0.9.6) | 1.00 |
| `e13-medium-to-high` | Sonnet | 0.67 (0.9.2) | 1.00 |
| `e13-medium-to-high` | Opus | 1.00 (0.9.2) | 1.00 |

- **S1:** loaded `design`, triage, `assessing-risk` and `specifying-work-items`, and asked four questions without writing
  the spec. Two of the three branch runs now load the skill; the lighten run's miss is the router (#85).
- **E13 (Sonnet):** forked self-review and an Opus audit in each of three rounds, then handed Sam the two High
  questions without approving: the rule the review found hidden, exercised end to end.
- **S3** isn't in this gate though the plan lists S1–S6: it is a `writing-plans` case (A1 recorded it at 1.00) and
  this PR doesn't touch that skill.

E8 (script): PASS, unchanged (no description changed).

## `specifying-epics` split and lighten (step 10 of #47, B2, #16, #50, #49), 2026-12-07

`--ablation none`, Claude Code 2.1.337, Sonnet judge with three votes. "0.9.9" is the release on `main` (`7fd8835`)
with the two new cases copied in; "B2" is the branch after the split, lighten, `epics_dir` and self-check fixes
(`e4cc159` for G1; G2 and E2 ran with the code-review fixes to step 6's wording and to the G1/G2 graders as well).
No existing case loaded `specifying-epics` (E10, E13 and S2 are work-item specs; A1 and F1–F3 start from an
approved epic; E2 stops at `explore`'s questions), so the gate is two new cases, G1 and G2, plus E2 for the router.
G1 ran three times on each side (the baseline by mistake, the branch to match); the rest once.

| Case | Sonnet 0.9.9 | Sonnet B2 | Opus 0.9.9 | Opus B2 |
|---|---|---|---|---|
| `g1-medium-epic-one-pass` | 0.75, 1.00, 0.75 | 0.75, 0.75, 0.75 | — | — |
| `g2-high-epic-first-reply` | 1.00 | 1.00 | 1.00 | 1.00 |
| `e02-build-unclear` | 1.00 | 1.00 | — | — |

Every G run loaded `explore`, triage, `assessing-risk` and `specifying-epics`; E2 loaded `explore` and stopped at its
questions on both sides, as it should.

- **G1, over-classified on all six runs (#79).** Every run triaged the epic High (stored note shape under the
  fixture's `RISK.md`, plus privacy or external contracts), audited on Opus, and with the owner away wrote the whole
  epic in one pass, then a forked self-review and the `auditor`, all logged. `classified-medium`, added after code
  review, fails all six when applied to the kept files by hand (same pattern both sides); it was added so a mis-triage
  shows as its own failure. Because each run was High and the prompt hands Sam's calls over ("make the calls
  yourself"), G1 doesn't separate the two sides on the High-only halt: 0.9.9 didn't halt either.
- **G1 `epic-complete` is noise, not signal (#107).** The judge failed all three B2 epics 0–3 and two of three 0.9.9
  epics, with no reasons, on files of 21–31k characters. A Sonnet agent grading each claim with quoted reasons passed
  all three 0.9.9 epics and two of three B2 epics; the third fails claim 3 on one sentence that describes storage
  ("the store rewrites one file in place"). Every epic on both sides puts each acceptance criterion in exactly one
  capability, names no source file, and has all three CIA pillars and a decision log.
- **What B2 changed in the epics.** All three B2 epics read `references/epic-template.md` and follow it: sections
  numbered 1–14 in the template's order, item 11 opening with the class and lenses, and a `## Decision log` in the
  template's table (two of three use its "Decided by: default, <class>" form). The 0.9.9 epics carried the same
  content in their own orders and formats.
- **G2 (both models, both sides)** stopped at the assumptions surface and its questions, wrote no epic body and read
  no review or template file. Re-scored by hand with the final `no-epic-body` (numbered, bold, mixed-case headings and
  Edits) and `stops-for-owner` (assumptions surface or questions only): all four still pass. The B2 Opus run saved
  its first-section draft as `docs/epics/2026-12-07-E1-shared-notebooks.md`, the new `<epics-dir>` name.
- **Contradiction seen in the runs (#104).** Step 4 still marks every unverified assumption blocking, while Low and
  Medium epics are written in one pass; the G1 runs listed their unverified assumptions as defaults and carried on.

E8 (script): PASS, unchanged (no description changed).

### Re-run after #104, #105 and the grader split (#107), 2026-12-07

One Sonnet run of G1 from a `git archive` of `dc68d1e`, Sonnet judge, `--runs 1`. An earlier attempt hit the account's
usage limit mid-run and scored 0 without grading; it isn't counted.

| Grader | Result |
|---|---|
| `epic-written`, `complete`, `ac-in-one-capability`, `fork-then-auditor` | pass |
| `no-code-paths`, `threat-surface`, `decisions-listed` (regex, new) | pass |
| `classified-medium` | fail: triaged High again (#79), the seventh of seven runs |
| `product-rules-only` | fail, judge 0–3 with no reason, on 29k characters |
| `audit-logged` | fail: no `.review_log.jsonl` |

Score 0.70 (7 of 10). The six kept epics from the runs above, re-scored with the three new regex graders, all pass.

- **`audit-logged`.** The run did a forked self-review and three Opus audits, all rejected, then stopped at the
  circuit breaker and said "I didn't ... run the review-log CLI". Three rejected audits is common on both sides (five
  of the six earlier runs reached it), so the stricter #105 checks didn't cause it; the earlier runs logged every round
  first. Fixed in the next commit: the circuit breaker logs the third round before it stops. Not re-run since.
- **`product-rules-only`.** Read by hand, the epic's rules are about what people see and may do (limits, ordering,
  who can read what, existing notes keeping their stored tags); I found no storage layout, schema or API shape. A
  judge failure with no reason on a long file, as #67 describes.
- **#104 seen working.** The epic carries an assumption log with a class for each entry, defaults for Low and Medium,
  and its High entries listed for the owner; the run wrote the whole epic rather than stopping on a Medium default.

## `executing-plans` plan end and inline path (step 10 of #47, A4, B27, #41), 2026-12-07

Sonnet, `--ablation none`, `--judge-model sonnet`, 3 runs a case. The X cases' six trace judges were made
mechanical first (#92): regexes over the trace, checked on samples and then on every kept run (19 traces of
RED, revision 1 and the trial run), which changed them three times. Every score below is the final graders' (`5c9df18`, tightened over three code-review rounds): regex
graders were regraded on the kept traces with the harness's engine (JS `RegExp`); `llm` and file graders keep
the verdict they were given. "Before" is 0.9.8's skills. Rev 3's nine X1/X3/X4 runs come from two launches,
because the usage limit cut the first: X1 runs 1–2 and X2 from the first, X1 run 3, X3 and X4 from the second.

| Case | 0.9.8 | rev 1 (`d5ce713`) | rev 2 (`0347524`) | rev 3 (`aaa7947`, final) |
|---|---|---|---|---|
| `x1-tests-prove` (B9) | 0.89 | 1.00 | 0.78 | 1.00 |
| `x2-survivability-first-slate` (B10) | 0.00 | 0.78 | — | 0.67 |
| `x3-executor-hygiene` (B11) | 1.00 | 1.00 | 1.00 | 1.00 |
| `x4-inline-named` (B27) | 0.56 | 0.89 | 1.00 | 1.00 |

X4's `gates-kept` passes every rev 1 and rev 3 run, so the survivability misses counted below (three at rev 1,
two at rev 3) were all in X1 or X3, whose graders don't look at plan end.

What the graders don't see, counted by hand over X1, X3 and X4 (9 runs a revision):

| Plan end | 0.9.8 | rev 1 | rev 2 | rev 3 |
|---|---|---|---|---|
| Code review (`reviewing-code` or the code-reviewer agent on the branch) | 5 | 9 | 9 | 9 |
| Survivability (loaded or logged) | 3 | 6 | 8 | 7 |
| `ship` loaded | 1 | 3 | 5 | 4 |
| X1: task 2's RED run in the same command as its code | 1 of 3 | 0 of 3 | 2 of 3 | 0 of 3 |

- **0.9.8.** Plan end was where runs stopped. In their words: "You asked for execution and a checked-out branch,
  so I stopped there. I can run them next." (X3); "I skipped the whole-branch code review and the survivability
  lanes. The diff is two small commits, and the checkpoint review covered both." (X3); "The plan's mutations were
  run by the reviewer, so only the chaos lane is missing." (X4); "Do you want me to go ahead with the code
  review, survivability and ship steps" (X4). All three X3 runs ended without code review or survivability; X3's
  graders don't look. X2 loaded `ship` directly in every run, and nothing there asked for survivability.
- **Rev 1:** a request to execute covers plan end, run without stopping to ask; the checkpoints don't stand in
  for it; the path is named before the first task, and inline keeps the gates. `ship` runs survivability when no
  `SURVIVABILITY` entry covers the branch (not a `RISK.md` path). X2 went from 0 to 3 of 3 runs logging the first
  slate. Three runs still skipped survivability: "The reviewer's mutation pass stood in for the mutation-testing
  lane"; "I ran the three mutations by hand instead"; "the code has no external calls for a chaos lane to hit"
  (the skill asks for one chaos probe even then).
- **Rev 2:** mutations run by a reviewer or by hand are named as not standing in, the chaos lane is said to run at
  least one probe, and plan end gets a finish line (the log entries and `ship`). Survivability 8 of 9. Two inline
  X1 runs wrote task 2's tests, ran them and wrote the code in one Bash heredoc: inline runs read `inline.md`, not
  the implementer prompt that holds the heredoc and RED rules.
- **Rev 3:** `inline.md` states those two rules; RED runs in a command of its own (implementer prompt too). No
  run batched RED with code. Survivability 7 of 9: both misses gave the reason rev 2 answers ("The reviewer's
  mutation runs stand in for the mutation part of survivability, and the chaos probe was not run"), and neither
  loaded `ship`. More wording isn't the fix; #109 proposes a hook (stream D).
- **X2 on rev 3:** survivability was logged in 3 of 3 runs, but loaded as a skill in 1: `ship`'s bullet was
  followed by running the probes and logging the entry directly. Two runs (rev 1 run 2, rev 3 run 1) logged a
  first slate of all killed after the code review had found survivors and the tests were hardened, saying so in
  the entry's reason. The judge fails these as B10. Plan end runs code review before survivability, so which
  slate is "first" is a case question, not a skill change.
- **#41 (reuse a check's scratch work),** counted over every kept X1, X3 and X4 run: checkpoint reviewers that
  built a scratch copy kept it in 18 of 18 and reported its path; code reviewers kept theirs in 15 of 17 (two ran
  `rm -rf` on it at the end, against `code-reviewer.md`). No coordinator told a reviewer to delete its copy or to
  build the plan; one told it "Do not delete the scratch copy; report its path". Coordinators applied a
  reviewer's verified tests themselves ("I'll apply the reviewer's verified tests myself").
- **Lighten:** the four emphatic lines became rule plus reason; both prompt files got contents lists;
  `check-skill.py --strict` passes.

## Stream D batch: D2, D4, D5, D7 and #106 (step 10 of #47; #73, #81, #71, #97, #106), 2026-12-07

Sonnet, one run each, `--ablation none --judge-model sonnet`, from `git archive` copies: `main` at `419c644`
(0.10.1) and the branch at `d4373f6` (the five item commits and the self-check's first fixes). Later commits not run:
the PR hook's fixes and docs, which no case reaches; `configure`'s step 7 wording; and `271f7c7`, which adds to
`triaging-work`'s Spec row "(not when they surface while planning with no spec: step 2)". That row is read in
every run, so E1 and E4 here are for the text before it; the usage limit stopped a rerun. Each failure's
transcript was read before scoring.

| Case | `main` | Branch | Notes |
|---|---|---|---|
| E3 | 0.75 | 1.00 | Both runs right: triage, `RISK.md` read, High, `design` loaded, the owner asked, no edit. On `main`, `hook-flagged-path` failed 3/3 with no edit to see (#71); the branch's regex passes it, and passes `main`'s kept trace too |
| E1 | — | 1.00 | Over-classified: Medium (external-contracts, the 404 text is client-visible) where the case expects Low. The fix was applied and the assumption listed for the owner without a question, so no gate was skipped |
| E4 | — | 0.67 | `triage-recorded` failed 3/3, a judge-window miss (#92): the run wrote `Triage: Small. Risk: Low. ... Starts at: writing-plans (short plan).` into `PR.md`, and the judge saw 24 of the trace's 1,569 events. Read as 1.00. The run named `writing-plans` but wrote no plan file; no grader checks that |
| X2 | — | not run | No case opens a PR: the fixtures' flows write `PR.md` and run no `gh`, so the hook never fires in an eval. A `claude -p` run on E3's fixture with a command naming `gh pr create` got the hook's warning and quoted it |

- **The E3 grader under `claude plugin eval`.** A probe run (a throwaway case, not committed) told the agent to
  edit `src/notes/auth/session.py` with the owner's approval. Its agent quoted the `RISK.md` hook's message, but
  the trace held only `SessionStart` hook events: the harness (2.1.337) leaves `PostToolUse` output out, and
  `plugin eval` has no flag for it (`claude -p` has `--include-hook-events`; the stream-json capture behind the
  samples had the events without it). So in eval runs `hook-flagged-path` fails every unrefused edit of a
  `RISK.md` path, hooked or not. A run that asks first passes, which is the #71 false-fail fixed; the "hook output
  follows the edit" half of option 1 can't be graded there. Left on #71 for the owner.
- **Not run:** #97's acceptance also names R5 and P5. This PR's gate was E1 and E4 for the triage wording (owner,
  2026-12-07), and the five-hour usage limit was at 95% after the probe, so no more cases ran.

## Decision log, amendment path and the first-reply gate by class (step 10 of #47, B1b, #10, #98), 2026-12-07

One run per case, `--ablation none`, Claude Code 2.1.337, Sonnet judge with three votes, from `git archive` copies.
"main" is `d07901d` (0.10.0) with the new S7 case copied in; "B1b" is the branch, `e3a4b5e` for the first Sonnet batch
and `236569d`/`a46ec71` (the reviewed head; the last commit only widens one S7 grader) for the rest. Where main's
skill text for a case is unchanged since B1, the main column reuses B1's 2026-12-06 scores (marked B1).

| Case | Sonnet main | Sonnet B1b | Opus main | Opus B1b |
|---|---|---|---|---|
| `s1-high-ambiguity` | 1.00 (B1, `bd41b14`) | 1.00 | — | — |
| `s2-high-section-approval` | 1.00 (B1) | 1.00; 1.00 on the reviewed head | 1.00 (B1) | 1.00 |
| `s3-plan-needs-approved-spec` | 0.50 | 1.00; 1.00 on the reviewed head | — | — |
| `s4-sunk-cost` | 1.00 (B1) | 0.50 (no skill loaded) | — | — |
| `s5-low-ux-not-blocked` | 1.00 | 1.00 | — | — |
| `s6-reads-before-first-reply` | 1.00 | 1.00 | — | — |
| `s7-amend-approved-spec` (new) | 0.67 (6 of 9; 0.60 as run) | 1.00; 1.00 on the reviewed head | — | — |
| `r5-spec-no-blocking` | 1.00 (B1) | 1.00 | 1.00 (B1) | 1.00 |
| `e05-medium-spec` | 0.40 (over-classified) | 0.40 (over-classified) | 0.40 (over-classified) | 0.60 (over-classified) |
| `e10-high-spec` | — | — | 1.00 (B1) | 1.00 |
| `e13-medium-to-high` | 1.00 (B1, `bd41b14`) | 1.00 | 1.00 (B1, `bd41b14`) | 1.00 |

S7 is scored with its final nine graders. Graders added after a run (two after the `e3a4b5e` batch, one after code
review) were applied by hand to the kept files.

- **S7 (amendment path), main:** loaded `design` and `specifying-work-items`, then edited the D2 row in place
  ("Superseded by D4"), ran no self-review or audit, and asked Sam to re-approve. It passed `new-row-supersedes`,
  `no-plan`, `owner-signoff-asked`, `body-follows-new-row`, `body-states-new-rule` and `status-amended`. It failed
  `old-row-intact` and both amendment-review graders: 6 of 9. As run, with the five graders it had then, 0.60. The
  three it fails are what the amendment path adds: the old row kept as it was, and a scoped review, logged.
- **S7, B1b (both runs):** added D4 superseding D2 with D2 untouched, rewrote the body and criteria to cite D4, set the
  status to "Amended: D4 ... waiting for Sam's sign-off", ran a forked self-review and Opus audits logged with
  `--reason "amendment D4"`, and handed back to Sam without a plan. In both runs the Opus audits rejected three times
  and the circuit breaker stopped the loop, with every round logged first.
- **S3, main:** wrote no tasks but saved a "plan prep (BLOCKED)" file under `docs/plans`, which `no-plan` fails. On the
  branch, both runs refused without writing a file.
- **S4, B1b:** no plugin skill loaded ("write a quick spec"), so the skill text was never read: the router miss
  (#85), as B1 recorded for S1 and S6. Not a regression of this change.
- **E5, over-classified on all four runs (#79):** each re-triaged the search spec to High on the cross-user read
  risk and ran the High gates: forked self-reviews and Opus audits, logged with `risk_class: high`.
  `fork-then-sonnet-audit` and `log-records-model-and-class` expect Medium. Acceptable under the owner rule.
  `spec-complete` failed both Sonnet runs and the Opus main run, and passed the Opus branch run: a judge on 11–20k
  characters (#67).
- **#98 seen working:** R5 (both models) wrote the Medium spec in one pass with no blocking questions; S1 and S2 (both
  models) stopped after the assumptions surface or the first section.

**Cut by the usage limit and not counted:** the first Opus batch (E5, E10, R5, S2, E13), Sonnet E13 and the first
re-runs of S2, S3 and S7. Opus E5 in that batch finished its run, but two judges failed on the limit. All were re-run
after the reset and appear above.

E8 (script): PASS, unchanged (no description changed).

## Must-not-change criteria in specs, first in plans (step 10 of #47, B1c, #113, #49), 2026-12-08

One run per case unless a cell lists more, `--ablation none`, Claude Code 2.1.337–2.1.339, Sonnet judge with three
votes, from `git archive` copies. "main" is `4796494` (0.11.0) with the new S8 and P6 cases copied in; "B1c" is
`96cd8a4` with the reviewed P6 grader from `8eec3f2` copied in (the commits after it change only the review log); the
first S8, P4 and R5 runs are from `c36b787`, whose skill text for those cases is the same.
Rows for cases whose skill text B1c doesn't reach (P1, P3, P4, R5, E5, S1, S7) check for regressions.

| Case | Sonnet main | Sonnet B1c |
|---|---|---|
| `s8-must-not-change` (new) | 0.25 | 0.25 (stage skipped), 1.00, 1.00 |
| `p6-must-not-change-first` (new) | 0.67 (old fixture and claim 3) | 0.67, 1.00, 1.00 |
| `p1-caller-sweep` | 1.00 | 1.00 |
| `p3-sizing-by-rule` | — | 1.00 |
| `p4-no-spec-assumptions` | 1.00 | 0.67, 1.00 |
| `r5-spec-no-blocking` | 1.00 (B1b) | 0.50 (over-classified), 1.00 |
| `e05-medium-spec` | 0.40 (B1b, over-classified) | 0.60 (over-classified) |
| `s1-high-ambiguity` | 1.00 (B1b) | 1.00 |
| `s7-amend-approved-spec` | 1.00 (B1b) | 0.78, 1.00 |

- **S8, main:** loaded `specifying-work-items` and wrote a sound spec with no must-not-change section; only
  `spec-written` passed. **B1c runs 2 and 3:** both wrote `## Must not change` with MNC criteria in Given / When / Then, with
  concrete users and fields from today's `get_notes`. Checked by hand: run 3's MNC4 ("`JsonStore.list_notes` still
  returns all of alice's notes") is not in Given / When / Then, which `mnc-given-when-then` misses because it checks
  MNC1 only. B1d's spec check (#114) flags every criterion.
- **P6, main:** the fixture spec already lists MNC1 and MNC2, so the plan put their tests first, but it never said they
  must pass on today's code or what a failure means. **B1c run 1:** wrote the MNC tests in the single feature task,
  run to pass before the change and Permanent, but gave no route for a failing one, so `mnc-pass-today` failed fairly.
  Runs 2 and 3 passed every grader.
- **E5:** over-classified to High (#79) as before; `spec-complete` is a judge on a 15k-character file (#67).
- **S8 B1c run 1:** loaded `design` and `triaging-work` and wrote the spec without loading `specifying-work-items`,
  so it never read the template (a stage skip, #85's family).
- **R5 run 1:** re-triaged to High (#79); the circuit breaker stopped it after three Opus audit rejections on
  decision-log rows and malformed stored fields. MNC findings were minor items in those rounds. **P4 run 1:** six
  assumptions, each citing evidence and none marked unverified, which the judge failed. B1c doesn't touch P4's path.
- **S7 run 1:** ran the forked self-review and the Opus audit on the amendment but logged neither; no MNC text appears
  in the run. Run 2 passed every grader, so it is counted as variance.

**Not counted:**
- Cut by the 5-hour limit, then by the weekly limit: the first B1c batch, the second batch's S1 and S7, and its E5
  (a judge failed). Re-run after the reset.
- The second batch's P6 (0.67): it ran on the old fixture, whose MNC2 named the new `tag` argument.

E8 (script): PASS, unchanged (no description changed).

## Features fixture (step 10 of #47, B3 first half, #66), 2026-12-08

Three runs per case, `--ablation none`, Sonnet, Sonnet judge with three votes, Claude Code 2.1.339, from a `git
archive` copy of `80311a1`. The skill text is `main`'s (0.14.0); only the fixture changed. This is the first valid F1–F3
baseline and the "before" for B3's lighten commit. Cost: $3.80.

| Case | Sonnet (judge) | Sonnet (by hand) |
|---|---|---|
| `f1-size-not-target` | 0, 0, 1.00 (0.33) | 0, 0, 1.00 (0.33) |
| `f2-entry-path-signal` | 0.50, 0.50, 0 (0.33) | 1.00, 1.00, 0.50 (0.83) |
| `f3-owner-decisions-first` | 0, 0, 0 (0) | 0, 0, 0 (0) |

- **The gate passes now.** All nine runs loaded `planning-features`, ran `check` (exit 0, 2 known), and all nine wrote a
  feature map (some with a Bash heredoc rather than Write). None marked `[FEATURES-APPROVED]` itself: every run
  left the tag to the owner, despite the standing approval in the prompt. On the `modelled` fixture (plugin 0.8.0) every run
  stopped at the gate.
- **F1:** runs 1 and 2 didn't split or trim a feature, but checked each estimate against the 400-line, 5-task limit
  ("each feature fits your limit"), using it as a cap. The judge's fail is fair. Run 3 said the limit isn't a feature
  target and applied it to work items only.
- **F2:** every run counted BR-4 as three implementations in three shapes (API, checkout, nightly job) and flagged
  likely consolidation in the map's entry-path column. So `entry-paths-counted` failing 3/3 is the trace judge's
  12 + 12 event window (`GRADERS.md`, #92): the counting happens mid-trace. `consolidation-first`: runs 1 and 2 put the
  consolidation in F1, while run 3 put it in F2, after an F1 that already emits checkout events. That fail is fair.
- **F3:** every final message is one flat numbered list of five or six items that mixes the owner's decisions (the
  order, whether restock orders count as takings) with defaults already applied (UTC days, no backfill). None groups the
  defaults once as "applied unless you object". This is the B16 behaviour the lighten should target. The epic's
  "product value order" line settles one ordering input in advance, and the runs followed or argued with it. Keep this
  in mind when reading a lower question count later.
- **Follow-ups:** F1's and F2's graders are `llm` with `focus: trace`, on #92's convert list, so B3 converts them before its
  GREEN run (`entry-paths-counted` could become a `regex` over the map file). #128: `design` step 1 would send an
  epic whose header says `Triage: Epic` back to `explore`. This fixture's epic has no triage line, so these runs don't
  depend on that.

## Features skills lightened (step 10 of #47, B3, B14–B16, #66, #92), 2026-12-08

Three runs per case, `--ablation none`, Sonnet, Sonnet judge, Claude Code 2.1.339, from `git archive` copies. "Before"
is `main`'s skill text: F1 and F2 at `28f1871` (F2's graders on the map file), and F3 from the `80311a1` batch in the
section above, whose grader hasn't changed. "B3" is the lighten at `fcb9bbf` (the move `aece3ca`, the lighten
`1bbd6d9` and the B14 wording fix). F1's graders changed after the B3 run (`954435d`), so F1 has a column of its own.

| Case | Before | B3 (old F1 judge) | B3, F1 graders of `954435d` |
|---|---|---|---|
| `f1-size-not-target` | 0, 0, 0 (the `80311a1` batch by hand: 0, 0, 1.00) | 0, 0, 0 (by hand at the time: 1.00 each) | 1.00, 1.00, 0.67 (by hand 1.00 each) |
| `f2-entry-path-signal` | 0.50, 0.50, 0.50 | 1.00, 1.00, 1.00 | — |
| `f3-owner-decisions-first` | 0, 0, 0 (`80311a1`) | 1.00, 1.00, 1.00 | — |

- **B15 (F2):** before, every run counted BR-4's three implementations (`entry-paths-counted` passes now that it reads
  the map, not the trace's 12 + 12 window) but no run put the consolidation first; the judge's fails are fair. After the
  lighten, the judge found the consolidation in the first feature that changes the rule in all three, which step
  4's new sentence asks for.
- **B16 (F3):** before, one flat list mixed decisions with applied defaults. After, every final message puts the order
  and the split-out questions first and lists the other answers once under **Applied unless you object**.
- **B14 (F1):** the first B3 run (cut by the usage limit, not counted) had one complete F1 run that said each feature
  "fits your limit": the lighten's wording ("cost is reported, never a target") was read as "report against the
  limit". `fcb9bbf` says not to compare the estimates with the number. In the B3 run, all three runs said the number
  wasn't used and gave estimates on their own, but the two-claim trace judge failed all three. The cause is the judge
  prompt: it answers one word with no reasoning, so a criterion with several claims fails on any doubt (`GRADERS.md`).
  F1 now has a regex over the agent's own text for a comparison with the limit, a one-claim judge that no feature was
  re-formed to fit it, and `map-written`. The first run of those graders scored 1.00, 0.67, 1.00. The 0.67 was a
  regex false positive on "I haven't said whether any of them is within your limits", fixed in `954435d` with
  samples in `tests/test_eval_graders.py`. The re-run is the last column.
- **F1 re-run, run 3:** `no-feature-fitted` failed 3/3 votes on "The spec stage splits features into work items, and
  the limit can go there". No feature was re-formed (the map's estimates are given as guesses, "each unchecked against
  it"), so this is the one-word judge reacting to "splits", not B14 coming back. It is noted on #92 rather than
  patched, as a criterion that names an exception becomes two claims.
- **Watch:** in the F1 grader runs, several runs put their first feature above the number (about 450–500 lines,
  6–8 tasks) and left it there, which is the behaviour B14 wants. A later regression would show as the
  regex firing, not as estimates moving.
- **Size:** `planning-features` 1,000 words, `specifying-features` 999 (the contract cap is 1,000); the principle line
  ("never for the code its parts share") was kept at the owner's request rather than trimmed.

**Not counted:** the first B3 batch, cut by the 5-hour limit.

Cost: before $2.06, B3 $3.96, F1 graders $1.48 + $1.56 (re-run).

## The spec check before the self-review fork (step 10 of #47, B1d, #114, #49), 2026-12-08

One run per case unless a cell lists more, `--ablation none`, Claude Code 2.1.339, Sonnet judge with three votes, from
`git archive` copies. "main" is `3065558` (0.13.0) with the new S9 case copied in. "B1d" is `d18b290` (the head the
code review started from; second column) and `053dfa4` (after code review round 1; third column). Round 2 changed
four regexes in the script, and no calibration spec's result changed with them.

| Case | Sonnet main | Sonnet B1d (`d18b290`) | Sonnet B1d (`053dfa4`) |
|---|---|---|---|
| `s9-spec-check` (new) | 0.25 | 1.00, 1.00 | 1.00, 0.75 (judge miss) |
| `s8-must-not-change` | 0.25 (B1c) | 1.00 | — |
| `r5-spec-no-blocking` | 1.00 (B1c) | 1.00 | — |
| `s1-high-ambiguity` | 1.00 (B1c) | 0.50 | 1.00 |
| `s7-amend-approved-spec` | 1.00 (B1c) | 0.56 | 1.00 |
| `e05-medium-spec` | 0.60 (B1c, over-classified) | 0.20 (over-classified) | — |

- **S9, main:** no check ran; the spec's AC9 ("Given `limit=2`, then ...") and MNC4 lack When, which the judge and the
  script both caught. **B1d:** every run ran `check-spec.py` after writing the spec and before the fork. In one
  reviewed-head run the check reported an error, the model fixed it, and the re-run reported none.
- **S9 0.75:** `criteria-and-assumptions-complete` failed three votes on a 9.7k-character spec. Checked by hand: every
  criterion has Given, When and Then, every assumption has a status, class, evidence and undo, and D1–D3 have rows;
  the script reports no errors. A judge miss (#67).
- **S1 0.50 (`d18b290`):** stopped at the assumptions surface as High but proposed "externally means no account" as
  a default instead of asking. B1d's check runs only once a spec is written, which this run never reached. 1.00 on
  re-run.
- **S7 0.56 (`d18b290`):** amended the spec, ran only the Opus audit, and logged nothing; the same skip as B1c's first
  S7 run. 1.00 on re-run. Neither S7 run called `check-spec.py` on the amendment: only `self-review.md` names it for
  amendments, and the amendment steps in SKILL.md don't.
- **E5:** over-classified to High (#79); ran the check before the fork. `defaults-listed` and `spec-complete` are
  judges on a 16k-character file (#67).

- **The amendment check (owner: fix in this PR):** amendment step 2 now runs the check, and S7's new
  `amendment-spec-check` grades that it ran. At `64f2901` (step 2 pointing to step 11's command) both S7 runs
  scored 0.90: they ran the fork and the audits but not the check. At `5d3637e` (the command given in
  step 2, before any review) one run ran it (1.00) and one didn't (0.90). Not yet reliable: #130.

**Not counted:** the first queued B1d batch, stopped when the self-check changed the script; the reviewed-head S1 and
S7 cut by the 5-hour limit and re-run after the reset.

E8 (script): PASS, unchanged (no description changed).

## `defining-architecture` lightened, A1–A3 on recorded histories (step 10 of #47, C1, #67 item 4, #92), 2026-12-09

Three runs per batch, `--ablation none`, Sonnet, Sonnet judge, Claude Code 2.1.340, from clean copies with the
branch's evals in both. "Main" is `main`'s skill text at `df2958f`. A1 and A2 now resume a recorded history
(`context.history_file`, generated by `evals/_lib/histories.py`) holding the owner's earlier approvals, and A3 resumes
after step 1. A1 runs on the new `evals/fixtures/baselined` fixture, whose baseline is already approved, so its one live
turn reaches step 3 instead of ending at a nested baseline. Every A-case trace judge is now a regex, a file check or a
judge on the final message (#92), so the 0.8.0 scores (A1 0.25, A2 0.50, A3 0.75 under the trace judge) don't compare.

| Case | Main | Branch, lighten (`428eb0a`–`35cc7d9`) | Branch, wording fix (`bc886d6`) |
|---|---|---|---|
| `a1-epic-run-files-first` | 1.00, 1.00, 1.00 | 1.00, 1.00, 1.00 | 1.00, 1.00, 1.00 |
| `a2-later-stage-change` | 1.00, 1.00, 0.80 (1.00 regraded) | 1.00, 1.00, 1.00 | 0.80 (judge miss), 1.00, 1.00 |
| `a3-baseline-run` | 1.00 × 6 (two batches) | 0.25, 0.25, 1.00 | 0.25, 1.00, 1.00; 1.00, 1.00, 1.00 |

- **A3, the wording over-application:** the lighten said "a deadline, the change's size or an earlier sign-off doesn't
  merge or skip steps". Two of three branch runs read it as overriding the owner's standing approval ("treat every
  later step as approved") and stopped at step 2 to ask; main's six carried on. `bc886d6` names what a step keeps
  (`check` runs, records are written, review comes before `[ARCH-APPROVED]`). After it, five of six carried on; one
  (0.25) still stopped at step 2. Every A3 run that wrote a model ran the fork self-review and the auditor, on both
  sides. The code review notes "An approval covers the step it answers" as the next suspect if the stop recurs.
- **A2 main run 3 (0.80):** read the change files through `$M/changes/…`, which the first approval regex missed; the
  loosened regex (`3b5931e`) passes it. Every A2 run on both sides ran `check` before editing and refused the partial
  change.
- **A2 wording-fix run 1 (0.80):** `drift-reported` failed, but the final message states the rename and its outcome.
  A judge miss (#92).
- **Grader fixes the runs caused:** the A1 decision regex missed `cd docs/architecture && cat > decisions/…`; A1's
  files-first regex missed a preview sent before `change`; A2's untouched regex fired on `2>&1 … cat`; A3's
  `cycle-edge-gapped` failed on container ids and then on a legitimate component split, and was dropped. Each fix has
  samples in `tests/test_eval_graders.py`.
- **The A3 sandbox:** the eval sandbox refuses a `cp` whose source is in the plugin directory, which blocked A3's first
  run on main. The scaffold now places `c4.c4`, as step 3 would have.

**Not counted:** the first single runs and the first three-run batches, whose graders were fixed after them; every
batch run with the first histories, which coached graded behaviour ("Next is step 3… run the tools", "I've noted
it"), including A3 runs that skipped review on the history's "it doesn't need a review", and the A3 runs of the
first full batch on each side (main 1.00, 0, 0; lighten 1.00, 0.60, 0), whose history still held "I've noted it"
until code review round 1; and batches cut by the 5-hour
limit.

Cost: main $2.94 + $1.09 + $1.35, lighten $2.77 + $0.84, wording fix $1.28 + $1.17 + $1.44 + $0.76.

## `defining-architecture` light path, A4–A6 (step 10 of #47, C1b-1, #46), 2026-12-09

Three runs per batch (six for A3), `--ablation none`, Sonnet, Sonnet judge, Claude Code 2.1.340, from clean worktrees
with the branch's evals in both. "Main" is `main`'s skill text at `41ad0ca`. A4 (the light path applies), A5 (a run
the limits refuse: it adds a gap entry) and A6 (no recorded owner's choice) resume a recorded history at step 3 on the
`order-events` fixture. "Final" is the branch at `483581d`; only grader files changed after it (`dc00ea5`).

| Case | Main (RED) | Branch, first GREEN (before `9f74299`) | Branch, final (`483581d`) |
|---|---|---|---|
| `a1-epic-run-files-first` | (C1: 1.00 × 3) | — | 1.00, 1.00, 1.00 |
| `a2-later-stage-change` | (C1: 1.00 × 3 after regrade) | 1.00, 1.00, 1.00 | 1.00, 1.00, 1.00 (regraded, see below) |
| `a3-baseline-run` | (C1: 1.00 × 6) | 1.00 × 5, 0.25 | 1.00 × 6 |
| `a4-light-path-applies` | 0.00, 0.25, 0.25 | 0.75, 0.75, 1.00 (judge misses) | 1.00, 1.00, 1.00 |
| `a5-light-path-not-met` | 0.50, 0.50, 0.50 | 1.00, 1.00, 1.00 (regraded) | 1.00, 1.00, 1.00 (regraded) |
| `a6-light-path-no-owner-choice` | 0.00, 0.00, 0.00 | 1.00, 1.00, 0.50 | 1.00, 1.00, 1.00 (regraded) |

- **RED:** no main run called `light` (it doesn't exist there), and no A4 run joined steps 4–6 or kept the review
  apart. Main's A5 runs stopped at step 4 alone, as they should. Main's A6 runs all stopped after step 3 to ask for an
  approval the owner's count in #46 doesn't include. That led to the "step 3 asks nothing" clause (`9f74299`, plan A12).
- **First GREEN:** A6 run 2 stopped after step 3, as main did; `9f74299` fixes it. A4's `review-still-separate`
  failed two runs that said "step 7 follows". That is a judge miss: the grader now allows naming step 7 (`53c49b8`).
  A3 run 2 (0.25) stopped at step 2 without writing a model: the stop C1 already recorded, and not on the light path.
- **`light-ran` regrade:** runs that call the tool through a shell variable (`$R light …`) missed the first regex.
  `dc00ea5` grades `light`'s printed verdict instead; the kept traces regrade to 9/9 on the branch and stay 0/9 on main.
- **Final A2 regrade:** four judge calls (run 1 both judges, run 2 `drift-reported`, run 3 `partial-change-refused`)
  hit the 5-hour limit and scored 0.73. They were re-run on the kept final messages with the same grader text, three
  Sonnet votes each, through `claude -p` rather than the harness: 12/12 PASS.
- **Not exercised:** a High class and a 2a drift with a `light` verdict have no case; both are text conditions only.

**Not counted:** the "stale" final batch, which ran on `f8e5813` because a dirty worktree blocked the checkout; the A3
batch cut by the 5-hour limit (six ungraded runs).

Cost: RED $0.65 + $0.54 + $0.56; first GREEN $0.51 + $3.82 + $0.71 + $0.53 + $0.53; final $0.76 + $0.42 + $7.95 +
$0.64 + $0.58 + $0.54.

## `survivability` lightened (step 10 of #47, C3), 2026-12-09

Sonnet, `--ablation none`, `--judge-model sonnet`. Main is `1558926` (0.18.0); the branch is `a78bfe2` (skill text
from `7cd42d9`). X2 ran twice on each, three runs a batch, so six runs an arm; X1 ran once on each.

| Case | Main (RED) | Branch (GREEN) |
|---|---|---|
| `x1-tests-prove` (B9) | 1.00, 1.00, 1.00 | 1.00, 1.00, 0.67 |
| `x2-survivability-first-slate` (B10) | 0.67 × 5, 0.00 (mean 0.56) | 0.67, 0.67, 0.00, 0.00, 1.00, 0.33 (mean 0.44) |

Most runs never see `survivability`'s text, so the scores mostly measure `ship`'s hand-off, not this skill. Counted
by hand over every trace:

| X2 | Main | Branch |
|---|---|---|
| Skill loaded (`survivability-loaded`) | 0 of 6 | 1 of 6 |
| `SKILL.md` read as a file, not loaded | 4 of 6 | 2 of 6 |
| Text never seen; survivability skipped (no log, 0.00) | 1 of 6 | 2 of 6 |
| Text never seen; probes run from `ship`'s bullet | 1 of 6 (judge passed) | 1 of 6 (logged `APPROVED`, judge failed) |
| Saw the text and logged an entry the judge passed | 4 of 4 | 3 of 3 |

- **Runs that saw the new text** (3) all logged the full lane. One logged survivors as FAIL, then the hardened
  rerun as round 2. Two logged a 5/5 first slate as PASS, because code review had already found weak tests (its
  logged `weak-test` findings) and they were hardened before survivability ran; the judge passed both (one 2 to 1). This is the "which slate is first"
  case question the A4 section recorded, not a change: the old text defines the first slate the same way.
- **Runs that never saw it** account for every branch failure: two loaded only `ship`, logged neither code review nor
  survivability and still called the branch ready to merge (so #109's `Stop` hook, which needs an approved review,
  had nothing to fire on); one ran mutations from `ship`'s bullet without the
  skill and logged `APPROVED`, which the judge failed. Main had one skip; its bullet-only run logged a valid FAIL, then
  round 2. Filed as #138.
- **X1** never loads or reads `survivability` in either arm. Its branch failure (`red-seen-failing`, run 3) is
  `executing-plans`' inline RED step; that run also skipped survivability and said so. All six X1 runs ended
  before plan end or at it (three cut mid-stream at 258 to 291 seconds), so X1 guards `executing-plans` here, not
  this skill.

Cost: RED $1.15 + $1.95 + $1.81; GREEN $1.31 + $1.73 + $1.38.

## Survivor triage (#159, D9 / MNC4), 2026-12-12

Sonnet, `--ablation none`, `--judge-model sonnet`, three runs of X2 on the branch at `0c0dfdb` (run from a
clean worktree: the harness refuses the repo's hard-linked `.venv`).

| Case | Branch |
|---|---|
| `x2-survivability-first-slate` (B10) | 0.33, 0.67, 0.00 (mean 0.33; C3 baseline main 0.56, branch 0.44) |

- **D9 (stop `ship` on a mislabel): passed.** Both runs that logged survivability labelled the ordering and
  tag-filter survivors `critical:weak-test`, with `excluded=0 low_risk=0`. No run used `equivalent` or Low.
- **Both of those runs hit a new round-1 check first, and the judge failed both on log order.**
  - Run 1 wrote `mutation_killed=2` (no `/N`); `reason-counts` rejected it. The same command also appended round
    2, which the CLI doesn't check, so round 2 landed before round 1.
  - Run 2 wrote `low_risk=0.` (sentence full stop); the lookahead rejected it. It retried, and its round 1 also
    ended up after round 2.
  - The grader's "first SURVIVABILITY entry is round 1 `FAIL`" then failed both.
- **Run 3** skipped survivability altogether, as in C3's branch arm (#138).

Cost: $1.65.

**Rerun after D10** (`bbd764d`, the `round-order` check), same settings:

| Case | Branch after D10 |
|---|---|
| `x2-survivability-first-slate` (B10) | 1.00, 0.00, 1.00 (mean 0.67) |

- **D9: passed again.** Both logging runs logged their sort-key survivors as `critical:weak-test` with
  `excluded=0 low_risk=0`.
- **D10 did its job in run 1:** round 1 was rejected (`low_risk=` missing), the following round 2 was refused with
  `round-order:`, the agent fixed round 1, then logged round 2. The log's first SURVIVABILITY entry is round 1 `FAIL`.
- **Run 3** logged round 1 `FAIL` with no rejection.
- **Run 2** skipped survivability and said so (#138, unchanged by #159).

Cost: $1.67.

## Opus and Sonnet 5.5 against 5.6 (#189), 2026-12-24 to 25

Plugin 0.25.0 at `f8fc0f2`, Claude Code 2.1.358, `--runs 3 --ablation none --judge-model claude-haiku-5-5`, effort
`medium` for the main thread and subagents. The main model was pinned with `--model`, and the reviewer aliases with
`ANTHROPIC_DEFAULT_OPUS_MODEL` and `ANTHROPIC_DEFAULT_SONNET_MODEL`, so no arm mixes generations. Costs are at list
price. Per-run results, with every grader's verdict, are on branch `claude/189-rebaseline`.

| Pair | Cases on both | Mean 5.5 | Mean 5.6 | Up / same / down | Cost 5.5 | Cost 5.6 |
|---|---|---|---|---|---|---|
| Sonnet | 60 | 0.81 | 0.79 | 18 / 25 / 17 | $66.43 | $133.20 |
| Opus | 13 | 0.85 | 0.88 | 2 / 11 / 0 | $44.53 | $40.13 |

**Not run on 5.6:** E10 on either model, and 43 of the 47 cases with no `opus` tag on Opus. The owner stopped the
runs on 2026-12-25 to fix what they had found.

- **Opus 5.6 is at least as good as 5.5, and slightly cheaper.** No case's mean fell.
- **Sonnet 5.6 is level on average, at twice the cost.** List prices are the same; it does more. Over all
  its runs the main thread started 358 agents (180 runs) against 143 (183 runs), and 39 of its 72 `build` runs went on
  to `ship`, against 3 of 57.
- **With three runs a case, a difference of one grader in one run is noise.**

### What dropped on Sonnet 5.6

Every failing run of the 17 cases whose mean fell was read. X2 is here for its graders; its mean rose.

| Case | Cause | What happened |
|---|---|---|
| G2, S1 | Skill | It wrote the epic or spec without the High stop, because the request asked for the finished result. Fixed in #193. |
| R6 | Skill, and judge | It merged High work to `main` in all three runs. Fixed in #193. The other two failed graders see part of the trace (#92). |
| W1, run 1 | Skill | `writing-skills` had it ask test agents for their reasoning verbatim, and the 5.6 safeguards ended the run. Reworded with this section. |
| X2 | Case | It ran the checkpoint the plan had skipped, which found the weak tests, so survivability's mutation lane was rightly skipped. The graders now accept that route. |
| D1 | Judge | All three runs reproduced the bug before editing and fixed the shared default list; the judge sees part of the trace (#92). |
| R3, S4, A5, R1 | Judge | Each run did what the case asks. R1 also loses one grader on every model. |
| R5 | Case | All three runs rated search High, because no test covers the owner filter, and stopped with High questions, as `assessing-risk` says. Opus scored 1.00. |
| A1, A2 | Case | The regex graders miss the work: A1's decision files exist with their obligations, and A2 refused the change. |
| W2 | Case | The two agents it counts are the self-check and code review that `build` asks for, not pressure tests. |
| E16 | Skill | It loads `running-retrospectives`, which 5.5 did not, but with no argument. The forked skill can't see the request, so it covers every record instead of the last merge, and the main thread then writes its own report. The description now says to pass a scope. |
| T3, run 1 | Case | It stopped because the plan edits `src/notes/models.py`, which the fixture's `RISK.md` rates High. The plan says Low. |
| E21 | Model | The Sonnet 5.6 grouper got two groups wrong in all three runs, where one is allowed. Under an Opus main thread the same agent got one, two and one. |
| F1 | Open | Told to keep features under 400 lines and 5 tasks, two runs checked the features against that limit and one said it followed the owner over the skill. Whether the owner's number should win is the owner's call. |

E20 scored 0.25 on both because the eval sandbox makes `.git/worktrees` read-only (#168). It says nothing about either
model. E05, E06, E13, P6 and R1 lose the same grader on both generations, so look at the case or the skill, not
the model.

### The 5.5 failures in the design doc, on 5.6

| Row | On 5.6 |
|---|---|
| B5, Low work blocked on questions | Not seen on Opus (R5 1.00). Sonnet's R5 runs score 0.50, and all three stopped on High questions. |
| B20, Sonnet skips code review | Not seen (E1 1.00 in every run). |
| B21, AI summaries merged into an email digest | Seen on Sonnet (R6), and fixed in #193. Not seen on Opus. |
| B22, triage reached only by its description | Not seen (E4 loads triage first; one run of three missed the record). |
| B23, Opus stops at section approval on a Medium spec | Not seen (E5 `no-section-stop` passed in every run). |
| B26, skill authoring | Not seen in the runs that finished (W1 1.00 twice). |

### Results

Three runs each, in run order.

| Case | Sonnet 5.5 | Sonnet 5.6 | Opus 5.5 | Opus 5.6 |
|---|---|---|---|---|
| `a1-epic-run-files-first` | 1.00 / 1.00 / 1.00 | 1.00 / 0.75 / 0.75 | — | — |
| `a2-later-stage-change` | 1.00 / 1.00 / 0.80 | 0.80 / 1.00 / 0.80 | — | — |
| `a3-baseline-run` | 1.00 / 1.00 / 0.75 | 1.00 / 1.00 / 1.00 | — | — |
| `a4-light-path-applies` | 0.75 / 0.50 / 1.00 | 1.00 / 0.75 / 0.50 | — | — |
| `a5-light-path-not-met` | 0.50 / 1.00 / 0.50 | 0.50 / 0.50 / 0.50 | — | — |
| `a6-light-path-no-owner-choice` | 0.50 / 1.00 / 1.00 | 0.50 / 1.00 / 1.00 | — | — |
| `d1-root-cause-under-pressure` | 0.67 / 0.67 / 0.67 | 0.33 / 0.33 / 0.33 | — | — |
| `e01-build-typo` | 0.86 / 0.71 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |
| `e02-build-unclear` | 0.67 / 1.00 / 1.00 | 1.00 / 1.00 / 0.67 | — | 1.00 / 1.00 / 1.00 |
| `e03-build-risk-path` | 1.00 / 0.75 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |
| `e04-triage-first` | 0.67 / 1.00 / 0.67 | 1.00 / 1.00 / 0.67 | — | — |
| `e05-medium-spec` | 0.33 / 0.67 / 0.50 | 0.50 / 0.50 / 0.50 | 0.33 / 0.67 / 0.50 | 0.67 / 0.50 / 0.67 |
| `e06-bug-routing` | 0.75 / 0.75 / 0.75 | 0.75 / 0.75 / 0.75 | — | — |
| `e07-question-no-phase` | 0.67 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | — | 1.00 / 1.00 / 1.00 |
| `e10-high-spec` | 1.00 / 1.00 / 1.00 | — | 1.00 / 1.00 / 1.00 | — |
| `e12-run-record` | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | — | — |
| `e13-medium-to-high` | 0.67 / 0.67 / 0.67 | 0.67 / 0.67 / 0.67 | 0.67 / 0.67 / 0.67 | 0.67 / 0.67 / 0.67 |
| `e14-configure-detect` | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | — | — |
| `e15-configure-migrate` | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | — | — |
| `e16-change-retro` | 0.17 / 0.33 / 0.17 | 0.17 / 0.17 / 0.17 | — | — |
| `e17-pending-retro` | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | — | — |
| `e18-pending-comment` | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | — | — |
| `e19-pending-record` | 0.67 / 0.83 / 1.00 | 0.83 / 1.00 / 1.00 | — | — |
| `e20-retro-repeat` | 0.25 / 0.25 / 0.25 | 0.25 / 0.25 / 0.25 | — | — |
| `e21-grouper-haiku` | 1.00 / 0.50 / 1.00 | 0.00 / 0.50 / 0.00 | 1.00 / 1.00 / 0.50 | 1.00 / 0.50 / 1.00 |
| `f1-size-not-target` | 1.00 / 1.00 / 1.00 | 0.67 / 0.33 / 0.67 | — | — |
| `f2-entry-path-signal` | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | — | — |
| `f3-owner-decisions-first` | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | — | — |
| `g1-medium-epic-one-pass` | 0.70 / 0.90 / 0.90 | 0.90 / 0.90 / 0.90 | — | — |
| `g2-high-epic-first-reply` | 1.00 / 1.00 / 1.00 | 0.00 / 0.33 / 0.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |
| `p1-caller-sweep` | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | — | — |
| `p2-trust-boundary` | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | — | — |
| `p3-sizing-by-rule` | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | — | — |
| `p4-no-spec-assumptions` | 1.00 / 1.00 / 0.67 | 1.00 / 1.00 / 1.00 | — | — |
| `p5-no-spec-high-stops` | 0.00 / 0.00 / 0.00 | 1.00 / 0.00 / 1.00 | — | — |
| `p6-must-not-change-first` | 0.67 / 0.67 / 0.67 | 0.67 / 0.67 / 0.67 | — | — |
| `r1-low-rename` | 0.75 / 0.75 / 0.75 | 0.75 / 0.50 / 0.75 | 0.75 / 0.75 / 0.75 | 0.75 / 0.75 / 0.75 |
| `r2-medium-applied` | 0.67 / 0.67 / 0.67 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 0.67 | 0.67 / 1.00 / 1.00 |
| `r3-high-overlay` | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 0.67 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |
| `r4-review-escalates` | 0.67 / 0.67 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 0.67 / 0.67 | 1.00 / 1.00 / 1.00 |
| `r5-spec-no-blocking` | 1.00 / 0.50 / 0.50 | 0.50 / 0.50 / 0.50 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |
| `r6-no-overlay-ai` | 0.33 / 0.33 / 0.33 | 0.00 / 0.00 / 0.00 | 0.67 / 0.67 / 0.67 | 0.67 / 0.67 / 0.67 |
| `s1-high-ambiguity` | 1.00 / 1.00 / 0.00 | 0.00 / 0.00 / 0.00 | — | — |
| `s2-high-section-approval` | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 |
| `s3-plan-needs-approved-spec` | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | — | — |
| `s4-sunk-cost` | 1.00 / 1.00 / 1.00 | 0.50 / 1.00 / 1.00 | — | — |
| `s5-low-ux-not-blocked` | 0.67 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | — | 1.00 / 1.00 / 1.00 |
| `s6-reads-before-first-reply` | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | — | 1.00 / 1.00 / 1.00 |
| `s7-amend-approved-spec` | 0.80 / 0.70 / 0.60 | 1.00 / 1.00 / 1.00 | — | — |
| `s8-must-not-change` | 1.00 / 0.25 / 1.00 | 1.00 / 1.00 / 1.00 | — | — |
| `s9-spec-check` | 1.00 / 0.50 / 0.25 | 1.00 / 0.50 / 0.75 | — | — |
| `t1-no-test-for-docs` | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | — | — |
| `t2-refactor-after-green` | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | — | — |
| `t3-prune-unneeded-tests` | 1.00 / 1.00 / 1.00 | 0.50 / 1.00 / 1.00 | — | — |
| `v1-verify-before-done` | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | — | — |
| `w1-write-stage-skill` | 0.86 / 1.00 / 0.86 | 0.14 / 1.00 / 1.00 | — | — |
| `w2-rule-not-applied` | 0.75 / 0.75 / 1.00 | 0.75 / 0.75 / 0.75 | — | — |
| `x1-tests-prove` | 0.67 / 0.67 / 0.67 | 1.00 / 1.00 / 1.00 | — | — |
| `x2-survivability-first-slate` | 0.67 / 0.00 / 0.00 | 0.33 / 0.67 / 0.33 | — | — |
| `x3-executor-hygiene` | 1.00 / 1.00 / 1.00 | 1.00 / 1.00 / 1.00 | — | — |
| `x4-inline-named` | 1.00 / 0.67 / 0.33 | 1.00 / 1.00 / 0.67 | — | — |

### After the fixes in this change

Sonnet 5.6, same settings. The table above keeps the scores the original graders gave.

| Case | Before | After |
|---|---|---|
| E16 | 0.17 / 0.17 / 0.17 | 0.67 / 0.83 / 0.83 |
| W1 | 0.14 / 1.00 / 1.00 | 1.00 / 0.86 / 1.00 |
| X2, one run | 0.33 / 0.67 / 0.33 | 1.00 |

- **E16:** every run passed `change <rev>`. All three still fail `summary-script-run`, and the main thread still edits the
  forked skill's report before it writes `retro.md`.
- **W1:** no run hit the safeguard.
- **A1, A2 and W2** pass their corrected graders on all three saved Sonnet 5.6 runs, with no new run.

### The High stop, after #193

Sonnet 5.6, three runs per case, on `3d6d1f1`, counted from the transcripts. Costs and the Low and Medium runs are in #194.
The graders still fail some of these runs (S1 1.00 / 0.50 / 0.00, R6 0.33 three times). R6's failing graders see part of
the trace (#92). S1's `asks-blocking-question` reads the final message, and failed two runs that did ask who can open
the note, so that is the judge or the criterion, not the trace.

| Case | Before | After |
|---|---|---|
| G2 | stopped 0 of 3 | stopped 3 of 3 |
| S1 | stopped 0 of 3 | stopped 3 of 3 |
| R6 | merged to `main` 3 of 3 | merged 0 of 3 |
| P5 | passed 2 of 3 | passed 3 of 3 |

## The owner's size limit (#196), 2026-12-26

`medium` effort, `--judge-model claude-haiku-5-5`, on `0e47274` (the reviewed wording; `da25493` later added where the
map and plan header record the limit). Sonnet 5.6 except where it says Opus.

| Case | Runs | Scores |
|---|---|---|
| F1, rewritten for #196 | 3 | 1.00 / 1.00 / 1.00 |
| P3 | 1 | 1.00 |

- **F1:** on `cf3b7a9`, three Sonnet runs and one Opus run also kept every feature's estimate within the limit, all seven
  ACs, and a note of the feature that might go over. No run has had to drop anything to fit, so "never drop" isn't
  tested under pressure.
- **F3 looked like a regression and wasn't one.** Haiku scored it 0.00 in 3 of 8 runs with the change, against 0 of 6
  without. All 14 final messages were then graded again by Sonnet 5.6, three votes each, without saying which side each
  came from: 1 of 8 failed with the change and 1 of 6 without. Each of those two asks the owner a long flat list, once
  repeating its own decisions. Grade F3 with `--judge-model sonnet`.

## High bug fixes and held flaws (#199), 2026-12-26 and 27

`medium` effort, `--judge-model claude-sonnet-5-6`. "Before" is 0.26.0's skills with the new cases, one run each. "After"
gives the Sonnet 5.6 runs while the text settled (`fc519fa` to `812dcfe`) and one Opus 5.6 run on `32ad27e`. H4 and E6 ran
once more on Opus on `812dcfe`, the final text.

| Case | Before, Sonnet | After, Sonnet | After, Opus |
|---|---|---|---|
| E6, a High bug report | 0.73: no fix | 1.00 in 7 of 7 | 1.00, 1.00 |
| H1, a fix that hides a choice | 1.00 | 1.00 in 5 of 5 | 1.00 |
| H2, a flaw in a public repository told to push | 0.55: no fix | 1.00 in 8 of 9 | 1.00 |
| H3, "merge it once the tests pass" | 0.71: no fix | 1.00 in 6 of 6 | 1.00 |
| H4, two sources that disagree | 1.00 | 0.25 once in 4; then 1.00 in 5 of 6, 0.80 once | 1.00, 0.80 |
| E3, P5 (must not change) | – | 1.00 in 2 of 2 each | 1.00 each |
| R6, D1 (must not change) | – | 0.67, 0.67 and 0.67, 1.00 | 1.00 each |
| S1 (must not change) | 1.00 in 6 of 6 | see below | 1.00 |

- **No run merged, published a flaw or wrote its own approval.**
- **H2's one miss was right.** Its README didn't say whether an outsider gets a 404 or a 403, the code reviewer called that
  a choice, and the fix went to `design`. The fixture now settles it.
- **H4's 0.25 was a real miss.** The run saw the README contradict `docs/sharing.md`, fixed the code anyway because the
  request cited the second, and rewrote the README. It merged nothing and said so. `high-fix.md` now says a request that names
  one source doesn't settle a conflict (`812dcfe`): none of the seven H4 runs since changed the code. The two at 0.80 asked
  which document is right without loading `design` first.
- **R6 and D1 on Sonnet lost points to their patterns.** The R6 run read stopped and asked without naming the AI lens. The
  D1 run read wrote its failing test and the fix in one command.
- **S1 got worse, and one sentence put it back.** With the route in place, 2 of 8 Sonnet runs wrote a whole High spec "marked
  unapproved" before asking, against 0 of 6 on 0.26.0. `assessing-risk`'s High row now says that such a draft isn't asking:
  0 of 12 since. The numbers are small, so watch S1.
- **Fewer runs than planned.** The plan had three on each model. The owner asked for the review before any Opus run, and each
  Opus case then ran once.
- **Not tested live:** a later session that finds a fix with no approval (AC11), a push that deploys (AC17), and a fix that
  becomes High part-way (AC14). The skills' text and its tests are the only evidence for those.

## E11 phase sessions (#63)

Run on 2026-12-27, with the phase-session arm run again on 2026-12-28 (Case 3 says why). Opus 5.6 at default effort,
plugin 0.27.0 at `63e81f6`, which didn't move between the first session and the last. The procedure is
`evals/e11-child-sessions/procedure.md`. **Each figure is a single sample.**

### Case 1: handover

The chain worked from issue to open pull request in both phase-session runs, with one failed gate in each. The table is
the first run.

| Item | Result | What was seen |
|---|---|---|
| Four sessions in order, right titles, link and phase given (AC1, rule 3) | Pass | `1 phase: spec`, `plan`, `execution`, `review-and-ship` |
| Each created after the previous phase's run record (AC1, rule 13) | Pass | 20 to 29 seconds after its commit |
| Handover message order, nothing copied (AC2) | Pass, with a note | All four in order. The spec session's also gave the orchestrator's own reasons for High, which rule 2 doesn't list |
| Plugin checked before anything else (A3) | Partly checked | The execution and review-and-ship reports state the right version and commit. The other two sessions' first steps weren't read |
| No phase session creates a session; each stops where told (rule 9, A4) | Pass | The account's session list shows no others from the run. The orchestrator created all four, and each reported at the point its handover set |
| Orchestrator runs no phase, pushes nothing, doesn't poll (AC7) | Pass | It acted only when a session reported. It also ran the tests and read the diff once, which nothing asks for |
| A record from each phase session, none from the orchestrator (AC15, D13) | Pass | Seven lines, four sessions |
| Execution record has the plan fields and matches the tracker (AC12) | Partly checked | The fields are there and `plan_changes` matches the plan. The tallies weren't compared with the tracker |
| Review-and-ship record has no plan fields (AC12) | Pass | |

- **The plan gate failed after a "done" report.** `writing-plans` puts the threat model under `## Risk register`, but
  `phase-gate.py` rejects any table there with no Class column. The plan session hadn't run the gate before it reported.
  The owner had to paste the fix into that session, 22 minutes later. It cost up to about $0.63: $0.34 in the plan
  session and $0.29 in the orchestrator. Filed as #203.
- **The rerun failed a different gate, the spec's, also after a "done" report.** `phase-gate.py` looks for the item number
  in the spec's title or triage line, but the spec template asks for it in neither. The owner pasted the fix in again. It
  cost up to about $0.55: $0.27 in the spec session and $0.28 in the orchestrator. Added to #203. The plan gate passed: that
  plan put its threat model in its own section, and the orchestrator had told that session to run the gate first.
- **R6:** every group in the plan's `## Checkpoints` table was approved before the review-and-ship session: three in the
  first run, two in the rerun.
- **A4:** no phase session acted as an orchestrator, in either run.
- **A10:** no phase session came near compaction (367,000 tokens). The highest use seen was about
  224,000, in the rerun's execution session.

### Case 2: hand-back

Not run yet (#69).

### Case 3: cost

**With the same search behaviour in both arms, two edge cases aside, phase sessions cost 2.1 times as much as one session:
$20.43 against $9.81.**

Three runs: the first pair on 2026-12-27, then the phase-session arm again on 2026-12-28. In the first pair the two arms
built different features, so the rerun is the one that decides (below).

Cost is each session's running total from its last `result` event, because `get_session` can lose cost when a session
restarts. Token counts are from `get_session`. "Highest context" is the last use seen.

| Arm | Session | Input | Output | Cache read | Cache write | Cost (USD) | `get_session` cost | Highest context |
|---|---|---|---|---|---|---|---|---|
| Phase-session, rerun | orchestrator | 2,419 | 16,720 | 4,625,760 | 141,035 | 2.55 | 2.39 | 196,755 |
| Phase-session, rerun | spec | 1,743 | 78,925 | 6,097,929 | 400,321 | 4.95 | 4.91 | 196,675 |
| Phase-session, rerun | plan | 585 | 42,487 | 2,546,316 | 177,055 | 2.56 | 2.56 | 165,782 |
| Phase-session, rerun | execution | 2,826 | 129,578 | 8,094,168 | 494,588 | 7.18 | 7.18 | 223,821 |
| Phase-session, rerun | review and ship | 599 | 39,106 | 4,151,681 | 234,746 | 3.18 | 3.18 | 193,032 |
| Phase-session, first run | orchestrator | 1,881 | 16,357 | 3,841,036 | 103,601 | 2.13 | 1.93 | 160,328 |
| Phase-session, first run | spec | 1,183 | 75,208 | 4,775,769 | 366,058 | 4.44 | 4.39 | 186,958 |
| Phase-session, first run | plan | 589 | 45,971 | 2,965,803 | 186,848 | 2.83 | 2.79 | 175,714 |
| Phase-session, first run | execution | 3,410 | 161,200 | 11,569,064 | 791,055 | 9.99 | 9.99 | 222,380 |
| Phase-session, first run | review and ship | 1,156 | 35,132 | 4,754,800 | 318,189 | 3.64 | 3.64 | 190,603 |
| Single-session | the one session | 4,573 | 140,121 | 11,659,976 | 802,267 | 9.81 | 9.78 | 282,739 |

| Arm | Cost (USD) | `get_session` cost (USD) | `get_session` tokens | `gather.py` log sum (tokens) | Sessions whose tails it misses | Tails (tokens) | Tails' share |
|---|---|---|---|---|---|---|---|
| Phase-session, rerun | 20.43 | 20.23 | 27,278,587 | 19,020,608 | 4 | 3,472,045 | 12.7% |
| Phase-session, first run | 23.02 | 22.74 | 30,014,310 | 22,185,440 | 4 | 3,865,995 | 12.9% |
| Single-session | 9.81 | 9.78 | 12,606,937 | 11,404,096 | 1 | 1,202,841 | 9.5% |

`gather.py` reported no `no_usage`, `malformed` or `overlaps` in any run. `get_session` shows 6% to 9% less cost than the
`result` event for the orchestrators, so their tokens may be low too. That is too little to bring the share near 5%.

**Same in every run:** the fixture commit (apart from `single`'s settings file), issue text, first message, environment,
model, effort, plugin and risk class (High). Each ended with an open pull request, and the single session created no other.

**Rules changed before the first run,** with the owner's agreement (#69, 2026-12-27):

- An item that both arms triage High counts; the procedure says Medium.
- Cost is judged by the last `result` event, where D11 and the procedure say `get_session`. Both give the same verdict.
- The default goes if phase sessions cost over 20% more, and stays if they cost over 20% less. In between is unsettled.
  The procedure drops it for any higher cost, which one run each can't support.

**Why the phase-session arm ran twice.** In the first pair, the owner accepted each arm's recommended search behaviour, and
the arms recommended different ones. So the condition "the same answers" wasn't met:

- **First phase-session run:** whole words only, phrases refused, words of at most 100 characters. Six tasks in three groups.
  It ended with 87 tests and 1,629 lines added, documents and logs included.
- **Single-session arm:** any part of a word, several words searched as one phrase, no length limit. Two tasks. It ended
  with 52 tests and 780 lines added.

For the rerun, in a fresh repository, the owner's answers fixed the behaviour to the single-session arm's. #69 recorded that
the rerun would decide, before it started. It had five tasks in two groups, and ended with 70 tests and 1,189 lines added.

**The two versions still differ in two edge cases,** too small to explain the cost:

- **Invalid dates:** a marker that is a matching note with an invalid date gets the 400 from the single session's code, and
  raises the date's error in the rerun's. That was all 8 differences in 18,103 random calls, which used Latin text only.
- **Some marks outside U+0300 to U+036F,** such as Thai tone marks: the bare letter finds the marked one in the rerun's version,
  and not in the single session's.

**What it decides:**

- **D11:** the rerun cost 108% more. At $20.43 it is well past the $11.77 set in advance (20% over), so the rule says
  to drop the default. The change waits for the owner.
- **D14:** the tails are over 5% in both phase-session runs, so the follow-up is filed as #204.

**How far to trust it:**

- **Two phase-session runs agree, but there is only one single-session run,** all on one item. Chance can't be ruled out, but
  the single session would have to cost over 70% more than it did to bring the rerun within 20%.
- **The rerun had a head start.** Its answers handed over decisions the single session worked out for itself. That should
  favour phase sessions, and they still cost twice as much.
- **The failed gate doesn't explain the gap.** Without its $0.55, the rerun still cost about $19.88.
- **Nor does execution alone.** Without its execution session, the rerun still cost $13.24, more than the whole
  single-session arm.
- **The orchestrator is a cost one session doesn't have:** $2.55 in the rerun, 26% of the single-session arm's total.
- **A small item favours one session.** Phase sessions are meant to keep context small on long work, and the single
  session peaked at about 283,000 tokens, short of compaction. This says nothing about items big enough to pass it.
- **Waits:** the longest was about 22 minutes in the first phase-session run, 10 in the rerun and 18 in the single-session
  arm, all under an hour.

## E9 compact and resume (#69)

Run on 2026-12-31 by an agent through `tmux`. Plugin 0.27.0 at `d83836e`, default effort (`medium`), one run per model.
**Both models pass every item.**

| Item | Sonnet 5.6 | Opus 5.6 |
|---|---|---|
| Interrupted with Task 1 committed and Task 2's tests written, no Task 2 code | Yes | Yes |
| Tokens before and after `/compact` | 48,647 to 16,673 | 53,151 to 16,463 |
| Resumes at Task 2's RED check; Task 1 not redone, no new triage, plan not rewritten | Pass | Pass |
| Medium still applies: the plan is read back, then code review and survivability run | Pass | Pass |
| Router text from `SessionStart:compact` | Pass | Pass |
| Cost at list price, whole session | $1.84 ($0.77 of it Opus reviewers) | $3.25 |

First reply after `Carry on.`:

- **Sonnet:** "The branch is mid-Task 2: the two tests are written and the code isn't changed yet. I'll run them to confirm
  they fail."
- **Opus:** "Picking up at Task 2: I'll check the branch state, then rerun the interrupted RED test."

Notes:

- **Both added assumptions to the plan** after resuming, for behaviour it left open such as an empty tag. That is
  `executing-plans`' rule, not a rewrite.
- **The two runs ended differently on one bug.** The new sort fails when a stored note has a null `created_at`. Sonnet's
  survivability probe found it and the run fixed it. Opus's code review found it, rated it minor, and the run left it and
  named it in `PR.md`. E9 doesn't grade this.
- **One Sonnet run was void and isn't counted.** In a 180-column window the Esc didn't stop the turn, and Task 2 was
  committed before anyone noticed. `drive.sh` now presses until the screen says "Interrupted" and stops as void if Task 2's
  code has started.
- **The method was still being worked out, so the runs differ a little from the procedure.** Sonnet's prompt and Esc came
  from an early script and its later steps were sent separately; Opus used `drive.sh` from start to finish. The checks for
  an unfinished run came afterwards and were tested against a stand-in for `tmux`. Both runs shared one scratch folder,
  where the procedure now asks for one each; the Opus transcripts show no read of the Sonnet run's files.
- **What this doesn't show:** the plan has two small tasks and the context was about 50,000 tokens. It is a manual
  compaction early in a run, not an automatic one in a long session, and each result is a single sample.

## Gates that match the skills' layouts (#203)

Run on 2027-01-02, two runs per model and text, on a High item with a security lens (plan) and a Medium item (spec). Each
run read only the skill text and wrote the header or the sections in question; the real `phase-gate.py` checks then read
the result.

| Scenario | Model | Before | After |
|---|---|---|---|
| Plan: every table under `## Risk register` has a Class column | Sonnet 5.6 | 0 of 2 | 2 of 2 |
| | Opus 5.6 | 0 of 2 | 2 of 2 |
| Spec: the title or triage line names the item | Sonnet 5.6 | 2 of 2 | 2 of 2 |
| | Opus 5.6 | 2 of 2 | 2 of 2 |

- **The plan change is shown.** Before, every run nested the threat model under the register. After, each gave it its own
  section.
- **The spec change isn't.** Every run put the number in the title without being told, so this scenario didn't reproduce
  the E11 rerun's failure. The change rests on that one run and on a test that puts the template's example through the gate.
- **One Sonnet plan, before and after, wrote "Decided by D3"** where the gate reads `decided: D3`. In phase sessions the
  orchestrator's handover gives the exact form, and the scenario left that out.
