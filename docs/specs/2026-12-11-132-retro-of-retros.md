# Retro of retros: repeats and trends across finished changes (#132)

Triage: Work item. Risk: High (one-way door: the routine opens a review request on the code host, schedules included, D4). Lenses: agent-actions, ai-and-model, correctness, external-contracts, test-integrity, availability-and-cost (D1). Starts at: specifying-work-items.
Split (D3): the lens-growth rule from #116 moved to #149, specced after this spec is approved.
Status: assumptions surface only. The owner answered Q1–Q3 on 2026-12-11 (D3–D5). Waiting on Q4, Q5 and the owner's approval of this section. No spec body yet (High gate, `specifying-work-items` step 9). Part of #47; absorbs #116. Revised 2026-12-11 for the owner's D1 (catch up first) and D2 (what it may propose): A14, A15 and A16 added, and A3, A9 and Q3 changed. Revised again the same day from a talk the owner shared: A17 added (with a first-run mining cap), A16 changed, and a revert count added to A5. Revised for D3–D5: part B moved to #149; A18–A20 and Q4 added. Q5 (report or changes; field report or same-repository change) and A21 (missing decision records) added at the owner's questions.

## 2. Assumptions surface

### What this is

The fourth retrospective layer. It first brings the per-change retrospectives up to date: it runs #93's `pending`
routine until no finished change is left without one (D1). Then it reads the per-change reports (#80) that #93 stores
as git notes under `refs/notes/retrospectives`, and the logs those changes committed (#82). It finds **repeats** (the
same kind of gap or friction in two or more work items, never two runs of one item) and **trends** (the same counts in
this window and the previous one). It writes one field report under `docs/field-reports/` on a branch for the owner to
review. The report's proposals may target the skills, the overlays, the repository's own rules and invariants, and
its agent instruction files (D2). It applies none of them. It opens a review request for the report itself (D4).
#149 adds the rule that a shipped `assessing-risk` lens gains a question only from such a repeat.

### Blocking questions (High; the spec body waits for these)

**Q4. How does a rejected proposal stay rejected?** Since D4, every report becomes a review request that the owner
reviews, comments on, merges or closes. You asked how a rejected proposal isn't raised again unless there is new,
stronger evidence. Something durable must record the outcome, and the next run must read it.
- **(a) Recommended: the outcome lives in the merged report.** Each proposal has an id (`P1`, …) and an entry in the
  report's summary block: its target file, its kind and the work items behind it, with `outcome` `proposed`.
  - At review, the owner sets each outcome, in the review request or by asking an agent to: `accepted`, `rejected`
    with a one-line reason, or `deferred`.
  - The report is merged even when every proposal is rejected, because the merged report is the record.
  - A request closed without merging records nothing, so its changes and proposals come back next run (D5).
  - The next run reads every merged report's outcomes. A rejected proposal comes back only when its kind has reached
    at least one work item that finished after the rejection, and more items in total than when it was rejected.
    Otherwise the report lists it in one line under **Held back**, with the earlier id and the new count.
  - Whether a new candidate matches an earlier proposal is the model's call, as "the same kind" is. The report names
    the id it matched, so the owner can see it.
  - An `accepted` proposal is not raised again. If its kind keeps recurring after the change it led to merges, the
    report says the fix didn't hold. A `deferred` or still-`proposed` one comes back next run with no new evidence
    needed.
- (b) Read the outcomes from the code host: review comments and closed requests. This needs each host's API, reads
  text anyone can write, and holds nothing in git when `code_host` is `none`.

**Q5. A report, or a PR with the changes?** As written (A8, A15), the PR holds only a report, with each proposal as a
diff the owner applies later in its own work item. Separately, "field report" means two things here. In the plugin,
`docs/field-reports/` is feedback *about the plugin*, sent to resistance-engine from wherever it ran (step 5's skill
feedback). Changes to the repository the routine runs in are a different channel: overlay patches and issues.
- **(a) Recommended: the PR carries the changes it can safely carry, one commit per proposal, with the record beside it.**
  - **Applied as commits:** text the owner can judge by reading it. That means agent instruction files (`CLAUDE.md`,
    `AGENTS.md`, `.claude/rules/**`), overlays other than `RISK.md`, and the repository's documented conventions.
    Rejecting one means dropping its commit and marking it `rejected` (Q4).
  - **Drafted, not applied:** anything that needs its own gates. Skills need `writing-skills`' test-first and evals.
    `RISK.md` High paths, `RISK.md` and `.claude/resistance-engine.json` need the High gates. A deterministic check
    (A17) is code, so it needs `build` and code review. An architecture decision needs `defining-architecture`. Each is
    drafted as an issue in the record; the owner files the ones marked `accepted`.
  - **The record is not a field report.** It is `docs/retrospectives/<date>-across-changes.md`, holding the evidence,
    the covered list (D5), the windows and each proposal's outcome (Q4).
  - **Field reports stay the plugin-feedback channel.** In another repository, skill feedback is a field-report draft
    in the record, with neutral labels (A9). The owner sends it to resistance-engine, because it leaves their
    repository. In resistance-engine itself, skill feedback is a same-repository change, so it is an issue draft.
- (b) Keep the report-only PR: one review surface with nothing applied, as the issue first said, at the cost of a
  second step for every accepted proposal.

Q5 is High because under (a) an automated PR (D4) writes into agent instruction files. Text from a run could become a
standing instruction if a commit is merged without being read (R7). A16, one commit per proposal and the owner's
review are the controls.

Q4 is High because it decides which evidence a later run hides from the owner. A wrong match suppresses a real
repeat with no error, and the outcome format becomes a stored shape that later runs read.

### Assumptions

Part A, the routine:

| id | Assumption | Status | Class | Evidence | Undo |
|---|---|---|---|---|---|
| A1 | The per-change reports are read as git notes under `refs/notes/retrospectives`, after `changes.py fetch`, each through `changes.py show <change>`, which checks the report with `summary.py` | VERIFIED | Low | `skills/running-retrospectives/scripts/changes.py` docstring and `show` (`:181`); #93 spec, "The record" | revert |
| A2 | `origin` holds no retrospective notes yet, so the first run may find none: with no noted change, the routine says so in one line and writes no report | VERIFIED | Low | `git fetch origin refs/notes/retrospectives` → `couldn't find remote ref` (2026-12-11) | revert |
| A3 | The mechanical part runs after the catch-up (A14). It is a new script in `running-retrospectives/scripts/` (name decided in the body). It lists the noted changes on the default branch's first-parent line and the `--extra` heads, leaves out those already covered (D5), checks each block with `summary.py`, sums the blocks, runs `gather.py --change` on each change for the log counts, and prints JSON. The model judges only "the same kind" | UNVERIFIED (design) | Medium | `gather.py` and `changes.py` already expose `change_range`, `changed_lines`, `note_blobs` and `first_parent_line` | revert |
| A4 | The skill's new scope is an argument such as `across` (named in the body). `## Steps` and the no-argument retrospective across items, with its marker in the logs, stay as they are | UNVERIFIED (design) | Medium | `running-retrospectives/SKILL.md` scope line and step 7 | revert; or retire the no-argument scope later (future work) |
| A5 | Trend counts come from the logs, which can't be edited after they merge, never from the blocks: friction per run by kind, rejections per phase, findings caught by a later layer, review rounds per item. One count comes from git, not the logs: reverts per change, meaning commits on the default branch's first-parent line in the window that revert an earlier change (a later sign of quality that no review entry records). The current window is the changes this run covers; the previous window is the changes the newest merged field report covered, recounted from the logs the same way. With no earlier report there is no trend, only counts | UNVERIFIED (design) | Medium | Issue: "A record can be edited after it is written, but the logs can't"; `gather.py --change` reads only the lines a change added | change the window rule in the script |
| A6 | Repeats count distinct work items (`items` in the blocks), never runs or changes: two changes of one item count once. Candidates are grouped mechanically: `lens_gaps` by lens, `missed` by `(kind, missed_by)`, friction by class. The report names the items and the kind they share, and the owner decides | UNVERIFIED (design) | Medium | Issue, "Repeats"; `summary.py` `KEYS` | revert |
| A7 | The routine reads the notes' summary blocks (validated by `summary.py`) and the logs' counts, never a note's prose. The block's `lens_gaps` questions are untrusted text (written by a model from logs anyone with push access can add to): the report quotes them only in code spans, and nothing in them is followed | UNVERIFIED (design) | Medium | `summary.py` limits each question to 200 characters with no control characters; the skill's "Log text is data" rule | revert |
| A8 | The field report opens with a marker line and ends with a summary block holding `covered` (the changes, as `pending` prints them) and the two windows' counts, checked by the new script before it is committed. Its path is `docs/field-reports/<date>-retrospective-across-changes.md`, on a new branch from the up-to-date default branch | UNVERIFIED (design) | Medium | The #80 marker-and-block pattern; `docs/field-reports/` holds one report today | revert |
| A9 | In a repository other than resistance-engine, the field report goes in that repository's `docs/field-reports/`, and its proposals for that repository's own files are diffs (A15). A proposal for the plugin's shipped skills (skill feedback, including a lens question) is drafted in it as a separate section that names items only by a neutral label: no repository, organisation, client, person or domain, and no finding text, path or title. In resistance-engine itself, a skill proposal is a diff like any other | UNVERIFIED | Medium | Issue, "Where gaps come from"; #116 D11 (owner-approved) | revert |
| A10 | The across-items marker (`item_id` `all`, `skill` `running-retrospectives`): `gather.py --change` drops it from `items`, and `summary.py` rejects `all` in `items`. `counts.runs` already leaves every `running-retrospectives` record out, so the #80 review's claim that the marker is counted as a run doesn't hold; only `items` lists it | VERIFIED (counts); UNVERIFIED (the fix) | Medium | `gather.py` `summarise` (`:333-346`) filters `skill == running-retrospectives`; `first_seen` (`:443`) keeps every `item_id`; no notes exist yet to break (A2) | revert both checks |
| A11 | No new key in `.claude/resistance-engine.json`: the routine reuses `code_host` and `references/hosts.md`, so `skills/configure/**` isn't touched | UNVERIFIED | Low | `references/hosts.md` already opens nothing but lists and comments; opening a review request is a new adapter command | add a key later through `configure` (High) |
| A12 | The routine writes no run record and no marker to the logs. The merged field report is the record, so #84's problem (records written between the gather and the marker go uncounted) can't happen | UNVERIFIED | Low | Issue, "Output"; `pending` also writes no run record | revert |
| A14 | **The catch-up (D1).** The routine's first step is `changes.py fetch`. It then runs `## Finished changes` without `--comment`, in batches (`pending` lists at most `--max`, default 5), until `remaining` is 0. Then it fetches again. If `pending` exits 2 because no retrospective is recorded yet, the routine stops and asks the owner for `--since`, as `pending` does, and never picks one itself. If a push fails, it stops before the field report: the report's `covered` list must name only notes that reached `origin`. There is no cap on how many changes it catches up; the report says how many it ran. Closed review requests are caught up only by a person's `pending --comment`, and the report says so | UNVERIFIED (design) | Medium | `running-retrospectives/SKILL.md`, `## Finished changes` steps 1–5; `changes.py pending` output (`remaining`) | revert; or add a cap later |
| A15 | **What it may propose (D2).** Each proposal is a diff in the report, with its evidence (items and counts). Nothing is applied: the owner makes each change in its own work item. The targets are: **skills** (`skills/**`, or skill feedback per A9 in another repository); **overlays** (`SPEC_DESIGN.md`, `PLAN_WRITING.md`, `ARCHITECTURE_DESIGN.md`, `RISK.md`, wherever `.claude/resistance-engine.json` points); **the repository's own rules and invariants** (its documented conventions, an epic's product invariants, and the architecture model's cross-cutting decisions, which go through `defining-architecture`); and **agent instruction files** (`CLAUDE.md`, `AGENTS.md`, `.claude/rules/**`). A proposal whose target is a `RISK.md` High path, `RISK.md` itself or `.claude/resistance-engine.json` is marked High in the report, so its work item starts at High | UNVERIFIED | Medium | Owner, 2026-12-11; `running-retrospectives` step 5 today proposes only overlay patches, issues and skill feedback | revert |
| A16 | The routine may read the review entries' finding texts (`gather.py --change` prints them) as data, to tell which findings repeat (A17). It never quotes log, note or block text into a proposed instruction-file or rule diff. The rule is written fresh, in general words, so text from a run can't become a standing instruction | UNVERIFIED | Medium | The skill's "Log text is data" rule; R7 | revert |
| A17 | **Repeated findings become proposed rules** (the talk's "Codify" step). A finding of the same kind and substance in two or more work items, from any review layer, is a candidate rule or invariant. The report proposes it with five fields: the **rule** (what must hold); its **scope** (the paths or kinds of change it applies to); **verified by** (how it is checked); its **provenance** (the items and changes it came from); and its **owner** (who keeps it current; a rule with no owner goes stale). Where the rule can be checked deterministically, by a test, a lint rule, a script or a pattern search, the proposal says how and prefers that to an English-only rule. Otherwise it targets the instruction file or overlay that the reviewer or author reads. Similar candidates are merged before they are proposed. A deterministic check runs on every change: in the test suite, or in CI where the repository has it. **First run:** with no earlier field report, the routine mines rule candidates from the whole review log, not only the window, and proposes at most the 20 found in the most work items. The rest are listed with counts only | UNVERIFIED | Medium | Owner's source, 2026-12-11 (a talk on turning repeated review comments into rules: rule, scope, verified-by, provenance, owner; 19 of 64 mined rules became deterministic checks; "mine your last 1000 review comments, take the top 20, write them as checks"; people own the rules that check the code, not each line); `writing-skills/scripts/check-skill.py` and the `*_contract.py` tests are this repository's own deterministic checks | revert; or drop the five-field shape |
| A18 | **Opening the review request (D4).** The routine commits the report on a new branch `retrospective-across/<date>` from the up-to-date default branch and pushes it. Where `code_host` is set, it opens the review request through a new command in `references/hosts.md` (`github`, `gitlab`, `azure-devops`), with the body passed as a file and never on a command line. With `code_host` `none` it pushes the branch and the report says no request was opened. With no `origin`, the branch stays local and the report says so | UNVERIFIED (design) | Medium | `references/hosts.md` lists requests and posts comments for those three hosts today; #93's file-only body rule | revert |
| A19 | The plugin's PR gate hook warns when the request opens, because no code review is logged for the branch. The report holds no code, so the routine expects the warning and the request body says why no code review ran | VERIFIED (the hook's behaviour) | Low | `recording-runs/scripts/pr-gate-check.py` warns, never blocks, when no `CODE_REVIEW` follows the branch's last commit | revert |
| A20 | **One open report at a time.** Before it writes anything, the routine checks `origin` for a `retrospective-across/*` branch that isn't merged into the default branch. If it finds one, it stops and names it, so a schedule doesn't pile up requests covering the same changes. The catch-up (A14) still runs first. This uses git alone, so it holds for every `code_host` | UNVERIFIED (design) | Medium | D5: changes stay uncovered until a report merges, so a second report would cover them again | delete the stale branch, or revert the check |
| A21 | **Missing decision records (ADRs).** The routine looks for decisions that outlived their work item and were never recorded, as one more candidate kind. (1) **Mechanical, where the repository has a LikeC4 model** (a `.c4` file other than `c4.c4` in its model folder): run `defining-architecture/scripts/architecture-delta.mjs check`, which only reads, at the window's end. Each code dependency the model doesn't allow becomes a proposal to run `defining-architecture`. (2) **Judged, in any repository:** a decision-log row from a spec merged in the window that a later item cites or decides again, or the same decision argued in review findings of two or more items, with no record in the model's `decisions/` or the repository's design document. It is proposed as a decision to record, never applied (Q5). This repository has no model (`docs/architecture` is absent), so here it targets `docs/design/skill-architecture.md` | UNVERIFIED (design) | Medium | `architecture-delta.mjs` (reads files only; compares the model with code dependencies); `ls docs/architecture` → absent; specs' `## Decision log` (`specifying-work-items` template); the talk: "decisions outlive a pull request" | revert; drop either half |
| A13 | Test first: script unit tests (covered set, window counts, `all` dropped, block check), contract tests for the repeat rule (two items, not two runs) and the review-request rules of D4 and A20, and Q4's held-back rule, and one eval case: two items that share a lens gap, with a mechanical grader that the report proposes the question and names both items | UNVERIFIED | Low | Issue, "Test first"; `evals/README.md` | revert |

**Applied unless you object:** A3–A10 and A14–A21 are Medium defaults. They stand as written unless you object when you
answer Q4 and Q5. Q5's answer will reword A8, A9 and A15.

**Noted from the same talk, not in scope** (future work in the spec body):
- **Shadow mode.** A proposed deterministic check runs beside the model's judgement for a while before it is promoted to a gate.
- **Unfiled decisions.** Accepted risks and deferred follow-ups recorded in reviews but never filed. `AGENTS.md`'s "fix or file" rule covers this today, and the retro of retros could count breaches of it.
- **Spec drift.** A merged change that no longer matches its spec's rules.

### Risks found at triage (the full register and threat model come with the spec body)

| id | Risk | Lens | Score | Class |
|---|---|---|---|---|
| R1 | A review request with model-written text is published on the code host, from a schedule no person watches | external-contracts, agent-actions | 3 × 2 | High (one-way door, accepted by the owner in D4; the controls are A7, A16, A18's file-only body and A20) |
| R2 | A late note or a closed review request is never counted, with no error | correctness, data-integrity | 3 × 2 | Closed by D5 once A13's covered-set test exists; until then High |
| R3 | Injected text in a block's `lens_gaps` steers the report's proposals or the review request's text | ai-and-model | 2 × 2 | Medium (A7; the owner decides every proposal) |
| R5 | Skill feedback from another repository names a private item | privacy | 3 × 1 | High (A9's neutral labels, #116 D11; checked in code review) |
| R6 | "The same kind" is stretched to make a repeat, or a real one is missed | correctness | 2 × 2 | Medium (A6: the report names the items; the owner decides) |
| R7 | Text from a run (an injected log line or block question) becomes a standing instruction through a proposed `CLAUDE.md`, `AGENTS.md` or rule diff the owner merges | ai-and-model | 3 × 1 | High (D2 widens the targets; A16 and the owner's review of each diff are the controls. The threat model in the body must cover it) |
| R9 | A rejected proposal is wrongly matched and held back, so a real repeat never reaches the owner; or it is wrongly not matched, and the owner sees it again with no new evidence | correctness | 2 × 2 | High until Q4 is answered (it hides evidence with no error) |
| R8 | The catch-up runs one model retrospective per uncaught change, with no cap: a large backlog costs many runs | availability-and-cost | 2 × 2 | Medium (A14: the report counts them; `pending`'s first-run start point is the owner's) |

## Decision log

| id | Decision | Alternatives rejected, and why | Decided by | Gates or thresholds it crosses, and what happens at each | Supersedes |
|---|---|---|---|---|---|
| D1 | The retro of retros first brings the per-change retrospectives up to date (#93's `pending`, until none remain) | Read only the notes already recorded: trends and repeats would miss changes nobody ran `pending` on | Owner, 2026-12-11 | `pending` exits 2 with no recorded retrospective: stop and ask for `--since`. A push fails: no field report | — |
| D2 | Proposals may target the skills, the overlays, the repository's own rules and invariants, and its agent instruction files (`CLAUDE.md` and the like) | Only overlay patches, issues and skill feedback (today's step 5) | Owner, 2026-12-11 | A target on a High path is marked High in the report (A15) | — |
| D3 | Split: #132 keeps the routine, and the lens-growth rule moves to #149, specced after this spec is approved | One spec and one PR for both | Owner, 2026-12-11 (Q1) | — | — |
| D4 | The routine opens the review request itself wherever `code_host` is set, schedules included. Review, comments and rejection happen on it, and it is the record | Only when a person passes `--pr`; or commit locally and leave the push and request to a person | Owner, 2026-12-11 (Q2) | Part A stays High (one-way door). A20 limits it to one open report | — |
| D5 | The next run covers every noted change that no merged field report lists as covered: a set difference, not a start point | Start after the newest covered change: a late note or a closed request is never counted | Owner, 2026-12-11 (Q3) | A report closed without merging covers nothing | — |
