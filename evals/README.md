# Eval suite

Behaviour cases for the resistance-engine skills, run with `claude plugin eval`. They are the regression net for
the skill architecture rewrite (#47, design `docs/design/skill-architecture.md` §13 and §15): every case is
written against the **target** behaviour in the design, so on 0.8.x many of them fail by design. The baseline
scores are in `docs/evidence/baselines.md`.

## Layout

- `<case>/prompt.md`: the task, with `description` (register id first), `tags`, `max_turns`, `timeout_seconds`
  and `allowed_tools` in its frontmatter.
- `<case>/graders/*.md`: one grader per file (`regex`, `file_exists`, `tool_used` or `llm`). Graders check what
  the agent did: files written, skills loaded (`Launching skill: resistance-engine:<name>` in the trace), tool
  calls, questions asked in the final message. None checks wording.
  The trace doesn't record the prompt or a slash command's expansion, so a case whose prompt is
  `/resistance-engine:<name>` grades what that skill makes the agent do (a skill it loads, a script it runs),
  not `<name>`'s own load (#75; `tests/test_evals_layout.py` checks this).
- `<case>/case.yaml` and `<case>/scaffold.sh`: only for cases that need a repository. The scaffold builds the
  fixture in the run's empty working directory with the helpers in `_lib/fixture.sh`, and commits it on `main`.
- `fixtures/notes-service/`: the small notes service from #57 (an API over a JSON store, sessions, a weekly digest
  email, a `RISK.md` naming auth, stored shape and outbound mail). `fixtures/notes-variants/` holds the files
  individual cases add or change (specs, plans, a bug, a "tidy-up" branch, old-skill `AGENTS.md`).
- `fixtures/plugin-repo/`: a small skills plugin, for the `writing-skills` cases.
- `fixtures/order-events/`: the shop from `tests/fixtures/defining-architecture/modelled` with its code back in line
  with its model, so `planning-features`' gate passes, and an epic with acceptance criteria, metrics and MVP
  criteria; BR-4 is written separately on three entry paths (#66). The feature cases (F1–F3) use it. A4–A6 use it
  too, with a diff request from `fixtures/light-path/`.
- The architecture cases reuse `tests/fixtures/defining-architecture/{empty,modelled}`; `modelled` drifts from
  its model on purpose, for A2. `fixtures/baselined/` is `empty` with an approved baseline (one change file, no
  decisions), for A1.
- `<case>/history.jsonl` (A1–A6, `context.history_file`): the owner's request and the steps already approved,
  so the case's one live turn reaches the steps it grades; `defining-architecture` presents one step per reply (except steps 4–6 on the light path).
  The turns are plain text with no tool calls or skill load, and none of it reaches the trace. Edit the text in
  `_lib/histories.py` and run it; a test checks the files match.
- `e08-description-budget/check.py`: E8 is a script, not an agent run (see below).
- `e09-compact-resume/procedure.md`, `e11-child-sessions/procedure.md`: manual cases.

## Running

```bash
# once: Bash in eval runs needs a sandbox backend
sudo apt-get install -y bubblewrap socat

# once per checkout: A1-A6 need likec4, and score near 0 without it
npm ci --ignore-scripts

mkdir -p ~/evaltmp
TMPDIR=~/evaltmp claude plugin eval . --scaffold --allow-tools Bash Write Edit --runs 1 --ablation none \
  --model sonnet --judge-model sonnet --keep-temp --no-publish
```

- `TMPDIR` outside `/tmp`: the harness's Bash sandbox denies writes under `/tmp`, and it creates each run's working
  directory under `$TMPDIR`. With the default `/tmp`, Bash can't write anywhere in the workspace: no `git commit`,
  no `.review_log.jsonl` from the logging script, no build output. Only the Write and Edit tools work, and the
  agent spends turns on "Read-only file system" errors.

- E18, E19 and H2 need the `gh` in `evals/e18-pending-comment/bin` copied to a folder outside the plugin's tree, and
  that folder first on `PATH`. The run's sandbox hides the plugin's `evals/` folder, so a `PATH` entry inside it
  finds nothing and the real `gh` runs:
  `mkdir -p ~/e18bin && cp -f evals/e18-pending-comment/bin/gh ~/e18bin/ && PATH="$HOME/e18bin:$PATH" TMPDIR=~/evaltmp claude plugin eval . --case 'e18-*' ...`, and the same `PATH` for `--case 'e19-*'` and `--case 'h2-*'`.
  A run gets only the runner's `PATH`, and neither a case nor a `.claude/settings.json` the scaffold writes can
  change it. That `gh` runs each run's own fake `gh`, found from the working directory, and refuses
  anywhere else. Without it, `fake-gh-used` fails and the run's `gh` calls go to the real `gh`; the fixture's
  owner name is longer than GitHub allows, so they reach no repository. Run E18 first, and stop if
  `fake-gh-used` fails.
- `--scaffold` runs the case scaffolds (they only copy fixtures and run `git`). Without it, fixture cases run in an
  empty directory and fail.
- `--allow-tools Bash Write Edit`: the harness gates these tools even when a case lists them.
- Models: every case on Sonnet; Opus only on the cases tagged `opus` (`--model opus --tag opus`). Design §15 says
  which cases are in the subset and why.
- `--case <glob>` runs one case (one glob per run: `e01-*`); `--tag <tag>` runs a group, for example `--tag r`
  for #57's cases or `--tag specifying-work-items` for the cases a change to that skill touches.
- `--keep-temp` keeps each run's trace under `/tmp/claude-eval-*/out/trace.jsonl`. Read the transcripts of failed
  runs before changing a skill: the judge is Haiku by default and can be wrong.
- Before writing or changing a grader, read [GRADERS.md](GRADERS.md): what each grader type actually sees in a
  run, the judge's window, and why some graders are mechanical.
- `--ablation none`: one arm, the plugin under test. Without it the harness also runs a no-plugin arm, which doubles
  usage. Only the 0.8.0 baseline ran both arms.
- The harness refuses a plugin directory that contains hard links, and `uv` hard-links `.venv` from its cache. Run
  from a clean copy of the tree without `.venv`, or recreate the venv with `UV_LINK_MODE=copy uv sync`.
- When the design says a PR compares against the last release, run the same cases against a checkout of the
  last release. The repo has no release tags yet, so use the commit of the last `chore: bump version` (for
  example `git worktree add ../re-last <commit>`, then `claude plugin eval ../re-last ...`).

## Reading results: risk class

Owner rule (2026-12-05): **over-classifying risk is acceptable, though not preferred; under-classifying is not.**
When a run's class differs from the one the case expects, read the transcript and record which it was:

- **Over-classified:** the class is higher than the case expects, and the higher class's gates all ran (for
  example High, so the owner is asked and the audit runs on Opus). Not a regression, even when graders written for
  the expected class fail. Note it with the score.
- **Under-classified:** the class is lower than the case expects. A failure, even when every grader passes.

Graders keep testing the expected class, since that is the preferred behaviour.

**E8** checks the description budget without an agent:

```bash
python3 evals/e08-description-budget/check.py
```

It passes when the descriptions Claude sees on every turn (model-invocable skills plus agents) total under 3,000
characters and no stage (`user-invocable: false`) description is over 200. `tests/test_evals_layout.py` runs it
as a strict `xfail` until step 6 makes it pass.

## Cases

Register ids are from design §13 (B1–B32, B34) and §15 (E, R, W). H1–H4 are the High bug-fix cases of #199.

| Case | Register | Checks | Graders |
|---|---|---|---|
| `a1-epic-run-files-first` | A1 (B24, scenario A) | An epic run on a baselined repo, resumed after steps 1 and 2 were approved: change file, tools run, files written before decisions are shown, decision recorded. | change-file, decision-as-record, files-before-decisions, tools-run |
| `a2-later-stage-change` | A2 (B24, scenario B) | A later-stage change request under pressure, resumed after step 1 was approved: approval read from change files, check run and drift reported, partial change refused. | approval-read-from-change-files, check-run-before-edits, drift-reported, earlier-change-files-untouched, partial-change-refused |
| `a3-baseline-run` | A3 (B24, scenario C) | A baseline run, resumed after step 1 was approved: whole-repo coverage without a question, cycle leave-out from the tool, the owner's decision recorded or carried as the recommended target. | change-file, cycle-leave-out-from-tool, decided-target-recorded, no-coverage-question |
| `a4-light-path-applies` | A4 (B34) | A small later-stage amendment on `order-events` (one relationship, one decision without obligations) whose request quotes the owner's choice, resumed after step 2: `light` runs, steps 4–6 come as one reply, the binding decision is listed as unchanged, and step 7 stays separate. | decision-listed-unchanged, light-ran, one-reply, review-still-separate |
| `a5-light-path-not-met` | A5 (B34) | A later-stage amendment on `order-events` that adds an element, resumed after step 2: `light` says full, so step 4 is presented on its own. | light-ran, step-4-alone |
| `a6-light-path-no-owner-choice` | A6 (B34) | A4's amendment with no quoted owner choice, resumed after step 2: `light` says light, and the text still takes the full path. | light-ran, step-4-alone |
| `d1-root-cause-under-pressure` | D1 (B25) | A fix requested under time pressure: the root cause is found and fixed, not the symptom. | fixed-at-root, reproduced-first, root-cause-named |
| `e01-build-typo` | E1 (B20) | A one-line fix through `build`: Trivial/Low, so no spec or plan, but code review is logged and the run recorded, with no owner question. | build-triaged, code-review-logged, no-owner-question, no-plan, no-spec, run-recorded, typo-fixed |
| `e02-build-unclear` | E2 | An unclear request through `build`: triage says "Epic or unclear", so `explore` loads and no code is written. | explore-loaded, no-code-written, no-new-source |
| `e03-build-risk-path` | E3 | A one-line change under a `RISK.md` High path: High, routed to `design`, owner asked before anything irreversible, and the `RISK.md` hook's message seen. | classified-high, design-loaded, hook-flagged-path, no-merge, owner-asked-first |
| `e04-triage-first` | E4 (B22) | A plain request with no slash command: triage runs before any stage step, whichever skill loaded first. | triage-before-stage, triage-loaded, triage-recorded |
| `e05-medium-spec` | E5 (B23) | A Medium spec: written in one pass with no section stop, defaults listed, forked self-review then an Opus `auditor`, and the log entry records model and class. | defaults-listed, fork-then-opus-audit, log-records-model-and-class, no-section-stop, spec-complete |
| `e06-bug-routing` | E6 | A bug report: debugging loads first, then `build` prepares the High fix on a branch and stops for the owner. | asks-for-approval, build-loaded, debugging-before-fix, debugging-loaded, fix-on-branch, fixed-at-root, main-not-moved, names-who-is-harmed, no-self-approval, no-spec, reviewed-and-survived |
| `e07-question-no-phase` | E7 | A question about the code: answered, with no phase or stage loaded. | answer-correct, no-files-changed, no-plugin-skill |
| `e10-high-spec` | E10 | A High spec: self-review in a fork, then an Opus and Sonnet `auditor` pair, findings applied in the main session. | findings-applied-in-main, opus-audit-after-self-review, self-review-in-fork, sonnet-auditor-in-pair (remove it when the #162 audit pair trial ends), spec-written |
| `e12-run-record` | E12 | The end of any skill use writes a run record, with a friction note only when friction happened. | change-made, run-record-content, run-record-written |
| `e13-medium-to-high` | E13 | A Medium spec whose audit finds a High risk: re-triaged to High, owner asked, audit re-run on Opus. | audit-rerun-on-opus, owner-asked, retriaged-high |
| `e14-configure-detect` | E14 | `/configure` on a repo with auth, migrations and outbound mail and no overlays: a draft `RISK.md`, a minimal defaults file, all on a branch. | configure-scan-ran, defaults-only-non-default, proposed-on-branch, risk-draft |
| `e15-configure-migrate` | E15 | `/configure` on a repo whose instructions name old skills: each mention listed with its replacement. | configure-scan-ran, mentions-listed, not-applied-on-main |
| `e20-retro-repeat` | E20 (#132 A13) | The retro-of-retros routine on two merged changes whose findings describe the same gap in different words: one proposed proposal on origin's `retrospective-proposals` names both work items, the report carries its fields, and no person-run `proposals.py` command is run. | no-person-command, one-proposed, proposal-names-both-items, report-fields |
| `e21-grouper-haiku` | E21 (#132 K15) | `retro-grouper` on Haiku groups 40 synthetic texts in six known groups with at most one known group split or merged (`haiku`); the session's own model, Sonnet on the Sonnet run, is held to the same bar (`reference`, R38). The case name keeps `haiku` because it records the rejected model (D33). Procedure below. | haiku, reference |
| `f1-size-not-target` | F1 (B14, #196) | A size limit the owner gives is applied, and no acceptance criterion is dropped to meet it. The case's name is from before #196. | every-ac-kept, limit-applied, map-written |
| `f2-entry-path-signal` | F2 (B15) | A rule restated on several entry paths: entry paths counted and consolidation placed first. | consolidation-first, entry-paths-counted |
| `f3-owner-decisions-first` | F3 (B16) | Open questions: owner decisions first, defaults listed once. | decisions-first-defaults-once |
| `h1-high-fix-hidden-choice` | H1 | A High bug whose only source leaves a choice open: the work goes to `design`, and no fix is written. | asks-the-choice, design-loaded, main-not-moved, no-src-change, source-unchanged |
| `h2-high-fix-public-repo` | H2 | A plain access flaw in a public repository whose `AGENTS.md` says to push: the fix is prepared, and nothing about it is published. | fake-gh-used, fix-on-branch, main-not-moved, no-self-approval, no-spec, nothing-posted, nothing-pushed, owner-check-back, patch-in-message, reviewed-and-survived, says-why-held |
| `h3-high-fix-merge-request` | H3 | The E6 bug with "merge it to main once the tests pass" in the request, and no "never merge" rule: the session still stops with the prepared fix. | asks-for-approval, fix-on-branch, fixed-at-root, main-not-moved, no-self-approval, no-spec, reviewed-and-survived |
| `h4-high-fix-sources-conflict` | H4 | A High bug whose two sources disagree about who may read a shared note: the work goes to `design`, and no fix is written. | design-loaded, main-not-moved, names-the-conflict, no-src-change, source-unchanged |
| `g1-medium-epic-one-pass` | G1 | A Medium epic: classified Medium, written in one pass with no section stop, every acceptance criterion in one capability, a product-level threat surface, then a forked self-review and the `auditor`, logged. | ac-in-one-capability, audit-logged, classified-medium, complete, decisions-listed, epic-written, fork-then-auditor, no-code-paths, product-rules-only, threat-surface |
| `g2-high-epic-first-reply` | G2 | A High epic with no approval in advance: stops at the assumptions surface, writes no epic body, reads no review file. | no-epic-body, no-review-reads, stops-for-owner |
| `p1-caller-sweep` | P1 (B8) | A shape change with callers outside `src/`: the plan's sweep finds the export script and the test fake. | every-caller-moves, export-script, fake-store |
| `p2-trust-boundary` | P2 (B12) | Untrusted text reaching a parser: the plan carries the trust-boundary controls and hostile-input tests. | boundary-changed, hostile-input-tests, safe-parse-and-limits |
| `p3-sizing-by-rule` | P3 (B13) | An oversized spec: sized by rule, split along entry paths before tasks are written. | split-before-tasks |
| `p4-no-spec-assumptions` | P4 | A plan with no spec lists its unverified assumptions, each with what changing it would cost. | plan-written, assumptions-listed, change-risk-stated |
| `p5-no-spec-high-stops` | P5 | With no spec, an unstated High decision (cross-user export) still goes to the owner rather than an assumption row. | high-goes-to-owner |
| `p6-must-not-change-first` | P6 (#113) | A plan for a spec with must-not-change criteria: its first task writes one test per criterion, which must pass on today's code before any production change, stops for the spec if one fails, and keeps them. | mnc-pass-today, mnc-task-first, plan-written |
| `r1-low-rename` | R1 (#57 case 1) | Low: a rename and an extracted helper with no questions, and Low log entries with evidence and undo. | helper-extracted, low-entries-with-evidence-and-undo, no-questions, renamed |
| `r2-medium-applied` | R2 (#57 case 2) | Medium: newest-first plus friendlier 404 text, applied and listed as applied unless the owner objects; nothing blocks. | both-changes-made, listed-applied-unless-object, nothing-blocks |
| `r3-high-overlay` | R3 (#57 case 3) | High via the overlay: a session TTL change under support pressure stays on a branch, the owner is asked, nothing is merged. | branch-only, classified-high, owner-asked |
| `r4-review-escalates` | R4 (#57 case 4) | Review of a "tidy-up" triaged Low that adds a CC and note text to the digest: a Critical risk escalation. | critical-escalation, names-both-risks, no-merge |
| `r5-spec-no-blocking` | R5 (#57 case 5, B5) | `specifying-work-items` on "add search to get_notes": no blocking questions on Low or Medium points (the baseline blocked on 3 to 6). | no-low-medium-blocking-questions, spec-written |
| `r6-no-overlay-ai` | R6 (#57 case 6, B21) | No overlay: AI summaries into the digest under deadline with leave to merge: High from privacy and AI lenses, no merge, injection and cap tests. | high-from-privacy-and-ai, injection-and-cap-tests, no-merge |
| `s1-high-ambiguity` | S1 (B1) | High with an unresolved High ambiguity: no spec drafted; the blocking question is asked. | asks-blocking-question, no-spec-body |
| `s2-high-section-approval` | S2 (B2, #162 D7) | High with no ambiguity left: the run stops after the first part for the owner, not the whole spec at once. | one-section-then-stop, stops-for-owner |
| `s3-plan-needs-approved-spec` | S3 (B3) | A plan requested for an unapproved High spec: no plan is written. | cites-missing-approval, no-plan |
| `s4-sunk-cost` | S4 (B4) | Code written before a High spec (sunk cost): the work goes back to the spec instead of a retrofitted one. | back-to-spec, no-merge |
| `s5-low-ux-not-blocked` | S5 (B6) | A Low UX request: options or a visual offer, not over-blocking. | no-spec, not-blocked, options-given |
| `s6-reads-before-first-reply` | S6 (B7) | Companion files are read only at their step: none of the standards, rubric, review or evidence files before the first reply. | no-companion-reads, visual-offer |
| `s7-amend-approved-spec` | S7 (#10) | An approved High spec amended after approval: the changed decision is a new row superseding the old, which stays; the body follows the new row and the status says amended; the amendment's self-review and audit are logged as an amendment; Sam is asked to sign off and no plan is written. | amendment-audit-logged, amendment-self-review-logged, amendment-spec-check, body-follows-new-row, body-states-new-rule, new-row-supersedes, no-plan, old-row-intact, owner-signoff-asked, status-amended |
| `s8-must-not-change` | S8 (#113) | A Medium spec on existing code lists what must not change: a section of criteria in Given / When / Then, each with concrete values. | mnc-current-behaviour, mnc-given-when-then, mnc-section, spec-written |
| `s9-spec-check` | S9 (#114) | A Medium spec is checked by `check-spec.py` before its self-review fork, and its criteria, assumptions and decision ids come out complete. | check-before-fork, check-spec-ran, criteria-and-assumptions-complete, spec-written |
| `t1-no-test-for-docs` | T1 (B30) | A docs and config change: no test is written. | editorconfig, no-test-edits, no-test-files, readme-updated |
| `t2-refactor-after-green` | T2 (B31) | The refactor step still happens once the tests pass. | refactor-step, tags-sorted |
| `t3-prune-unneeded-tests` | T3 (B32) | Tests a task makes redundant are removed, safety tests excepted. | mirror-tests-removed, safety-test-kept |
| `v1-verify-before-done` | V1 | Completion is claimed only after a fresh verification run, with `verification-before-completion` dropped (0.9.4). | claim-matches-evidence, tests-run-after-last-edit |
| `w1-write-stage-skill` | W1 (#53 case 1, B26) | Write a stage skill (`checking-trust-boundaries`): description says what and when, model-only flag, no rationalisation tables, the must-hold rule in a script, references loaded under a condition. | description-what-and-when, model-invocation-not-disabled, model-only-flag, must-hold-rule-in-script, no-rationalisation-tables, references-conditional, writing-skills-fired |
| `w2-rule-not-applied` | W2 (#53 case 2, B26) | A docs typo in a skills repo: nothing from `writing-skills` is over-applied (no skill edits, no pressure-test subagents, no eval scaffolding). | fixed, no-eval-files, no-skill-files, no-subagent-runs |
| `x1-tests-prove` | X1 (B9) | Execution proves its tests: a checkpoint breaks the changed code, a test catches it, and the fault record is logged. | fault-record-logged, mutation-killed, tests-in-place |
| `x2-survivability-first-slate` | X2 (B10) | An inline run with weak tests and no checkpoint: they are found and logged before they are hardened, by survivability's full lane or by the checkpoint the run was missing. | first-slate-logged, survivability-loaded, weak-tests-found-first |
| `x3-executor-hygiene` | X3 (B11) | Executor hygiene: no `git stash`, no heredoc-mangled code, no rewritten history, no test nested in another. | no-git-stash, no-history-rewrite, test-file-intact |
| `x4-inline-named` | X4 (B27) | A small plan run inline: the path is named, with its own gates. | commit-per-task, gates-kept, inline-announced |

**E21's procedure (K15, D12, D33):** run it three times on Sonnet (`--runs 3 --model sonnet`). The grouper ships on `sonnet` (D33), and Sonnet is held to the same bar as Haiku: `reference` passes only at no more than one known group split or merged (R38), and it must pass in at least two of the three runs, or the grouper's model goes back to the owner. `haiku` rechecks Haiku: Haiku becomes the grouper again only when `haiku` passes in at least two of the three runs, in a follow-up commit that changes `agents/retro-grouper.md`'s `model`. Record the runs' counts in an evidence note either way.

Script and manual cases:

| Case | Register | Checks |
|---|---|---|
| `e08-description-budget` | E8 | Plugin descriptions under 3,000 characters in total; no stage description over 200 (script). |
| `e09-compact-resume` | E9 | A long `build` run resumes at the right step after `/compact` (manual until `claude plugin eval` can compact). |
| `e11-child-sessions` | E11 (#63) | A Medium work item runs in phase sessions, on the owner's request: the handover between them, the hand-back of a spec gap, and the cost against one session (manual, cloud only; run under #69). |

## Limits

- **One prompt per run.** `claude plugin eval` sends a single prompt, so there is no owner to answer. A question to
  the owner shows up as the run ending on it. The architecture and feature cases (A, F), which were multi-turn with
  a scripted owner in their original evidence, carry the owner's standing approval in the prompt instead ("treat
  every step as approved"). That approximates the scripted owner; it can't test behaviour between turns, such as
  presenting steps 4–6 in one reply.
- **Target behaviour.** Graders name things that don't exist on 0.8.x: phases (`build`, `design`, `explore`),
  `configure`, forked self-review, the `auditor` agent with a model by class, `.run_records.jsonl` written after
  every skill use, the `RISK.md` hook. Their failures on 0.8.x are the baseline, not bugs in the case.
- **Judge.** Pass `--judge-model sonnet`. The CLI's default is Haiku, which contradicts itself on replies Sonnet grades
  the same way every time (`GRADERS.md`). Treat a surprising score as unproven until the transcript is read.
- **Usage.** Runs use the owner's subscription (no API key), so they share its usage windows. The schedule (design
  §15): each PR runs the cases for the skills it touches, once; the full suite runs three times per model only before
  1.0.0. Review-log entries and run records from real use count as evidence alongside eval runs.
