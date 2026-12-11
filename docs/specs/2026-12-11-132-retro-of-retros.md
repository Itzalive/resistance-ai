# Retro of retros: repeats and trends across finished changes; lens questions grow only from repeats (#132)

Triage (part A, the routine): Work item. Risk: High (one-way door: the routine publishes a review request on the code host, Q2). Lenses: agent-actions, ai-and-model, correctness, external-contracts, test-integrity, availability-and-cost (D1). Starts at: specifying-work-items.
Triage (part B, the lens rule, from #116): Work item. Risk: High (`RISK.md`: `skills/assessing-risk/**`). Lenses: test-integrity, correctness, privacy. Starts at: specifying-work-items.
Status: assumptions surface only, waiting for the owner's answers to Q1–Q3 and approval of this section. No spec body yet (High gate, `specifying-work-items` step 9). Part of #47; absorbs #116. Revised 2026-12-11 for the owner's D1 (catch up first) and D2 (what it may propose): A14, A15 and A16 added, and A3, A9 and Q3 changed. Revised again the same day from a talk the owner shared: A17 added (with a first-run mining cap), A16 changed, and a revert count added to A5.

## 2. Assumptions surface

### What this is

The fourth retrospective layer. It first brings the per-change retrospectives up to date: it runs #93's `pending`
routine until no finished change is left without one (D1). Then it reads the per-change reports (#80) that #93 stores
as git notes under `refs/notes/retrospectives`, and the logs those changes committed (#82). It finds **repeats** (the
same kind of gap or friction in two or more work items, never two runs of one item) and **trends** (the same counts in
this window and the previous one). It writes one field report under `docs/field-reports/` on a branch for the owner to
review. The report's proposals may target the skills, the overlays, the repository's own rules and invariants, and
its agent instruction files (D2). It applies none of them. Part B adds the rule that a shipped `assessing-risk` lens
gains a question only from such a repeat.

### Blocking questions (High; the spec body waits for these)

**Q1. Split into two work items?** The request touches two independent subsystems: `running-retrospectives` (part A)
and `assessing-risk` (part B, a `RISK.md` High path). Each can be reviewed, tested and reverted alone, which is
`specifying-work-items`' sharding trigger.
- **Recommended:** split. #132 keeps part A. A new child issue takes part B, linked to #132 and #47, and specced after
  part A's spec is approved, since its rule cites A's repeat finding. B is small: a rule in one section, a contract
  test, an evidence file.
- Alternative: one spec and one PR for both, with B's section under the High gates either way.

**Q2. Who pushes the branch and opens the review request?** The issue asks for "a branch with a PR". A review request
opened on the code host is published, notifies people and can't be unpublished; #93 classed its comments the same way
(one-way door, High).
- **(a) Recommended:** the routine commits the report on a new branch and pushes the branch where `origin` exists. It
  opens the review request only when a person passes `--pr`, through the `code_host` adapter in
  `running-retrospectives/references/hosts.md`. A schedule's prompt must not pass `--pr`, as #93 D16 rules for
  `--comment`. Without `--pr`, the report ends with the command that opens it. Part A stays High.
- (b) The routine always opens the review request where `code_host` is set, schedules included. Part A stays High.
- (c) The routine commits the report on a local branch and stops; the person pushes and opens the request. Part A would
  drop to Medium, which needs your agreement. A scheduled run in a fresh container would lose the branch.

**Q3. What starts the next run?** The issue says the merged field report lists the changes it covered, and "the next
run starts after those". A note can be added to an older change after a report merges: `pending` starts from the
oldest noted commit (#93 D6), and a closed review request's head is not on the first-parent line at all. "After the
last covered change" would skip those changes for good.
- **Recommended:** the next run covers every noted change that no field report on the default branch lists as
  covered (a set difference, not a start point). A report that closes without merging covers nothing, so its changes
  come back in the next run.
- Alternative: a start point after the newest covered change, as the issue words it, accepting that a late note is
  never counted.

Q3 is High because the wrong choice loses retrospective data for good with no error (a data-integrity floor: a write
path that fails to record what it should). It also sets what part A's script computes. D1 makes the gap rarer:
after the catch-up, every merged change from `pending`'s start point has a note. It doesn't close the gap. Another
clone's notes arrive with the fetch, and a closed request is noted only by a person's `pending --comment`.

### Assumptions

Part A, the routine:

| id | Assumption | Status | Class | Evidence | Undo |
|---|---|---|---|---|---|
| A1 | The per-change reports are read as git notes under `refs/notes/retrospectives`, after `changes.py fetch`, each through `changes.py show <change>`, which checks the report with `summary.py` | VERIFIED | Low | `skills/running-retrospectives/scripts/changes.py` docstring and `show` (`:181`); #93 spec, "The record" | revert |
| A2 | `origin` holds no retrospective notes yet, so the first run may find none: with no noted change, the routine says so in one line and writes no report | VERIFIED | Low | `git fetch origin refs/notes/retrospectives` → `couldn't find remote ref` (2026-12-11) | revert |
| A3 | The mechanical part runs after the catch-up (A14). It is a new script in `running-retrospectives/scripts/` (name decided in the body). It lists the noted changes on the default branch's first-parent line and the `--extra` heads, leaves out those already covered (Q3), checks each block with `summary.py`, sums the blocks, runs `gather.py --change` on each change for the log counts, and prints JSON. The model judges only "the same kind" | UNVERIFIED (design) | Medium | `gather.py` and `changes.py` already expose `change_range`, `changed_lines`, `note_blobs` and `first_parent_line` | revert |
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
| A13 | Test first: script unit tests (covered set, window counts, `all` dropped, block check), contract tests for the repeat rule (two items, not two runs) and the outward-action rule of Q2, and one eval case: two items that share a lens gap, with a mechanical grader that the report proposes the question and names both items | UNVERIFIED | Low | Issue, "Test first"; `evals/README.md` | revert |

Part B, the lens rule (carried from #116's approved decisions D1–D3 and D11, cut down as the issue says):

| id | Assumption | Status | Class | Evidence | Undo |
|---|---|---|---|---|---|
| B1 | A per-change report already records each lens gap as `{lens, question}` in `lens_gaps`, so lens gaps need no new writer: #116's `gaps.md`, `gaps.py`, `ship` step 5 commits and `rejection` notes naming the gap kind are not built | VERIFIED | Low | `summary.py` `KEYS`; issue, "Considered and not taken" | revert |
| B2 | `assessing-risk`'s Lenses section states the rule: a shipped lens gains a question only when the retro of retros finds the same kind of lens gap in two or more work items (#116 D1: runs of one item count once; synthetic checks and evals don't count); the impact-3 exception after one item with the owner's decision, the item and its score recorded in the change that adds the question (D3); questions stay general; a repository's own `RISK.md` lenses are outside the rule; and the definition of a lens gap from the issue | UNVERIFIED (text) | Medium | Issue, "Lens questions grow only from repeats"; #116 spec D1, D3 (on `main`) | revert |
| B3 | Only the retro of retros proposes a lens question. A per-change retrospective records the gap in `lens_gaps` and proposes none. The impact-3 exception comes from the owner reading a single-item gap the report lists, so the block gains no impact field and its format stays version 1 | UNVERIFIED | Medium | `summary.py` `version` 1; #80's block | add an impact field in a version 2 later |
| B4 | A contract test in `tests/scripts/test_assessing_risk_contract.py` pins each shipped lens's question names (the bold lead-ins under `## Questions`, 4–9 per file). Its failure message asks for the two-item evidence or the impact-3 decision in the change | UNVERIFIED | Medium | `skills/assessing-risk/lenses/*.md`, 11 files | revert |
| B5 | The lens-check evidence file `docs/evidence/assessing-risk/2026-12-07-lens-check.md` is written from the Evidence section of #116's spec, with its caveats. The agent's raw report was never committed: no commit on any branch touches `docs/evidence/assessing-risk/` | VERIFIED (absence) | Medium | `git log --all -- 'docs/evidence/assessing-risk/*'` is empty; `docs/specs/2026-12-07-116-lenses-grow-from-repeats.md`, "Evidence" | revert |
| B6 | No lens question changes in this item (#116 D2): the check found today's lenses raise all four of the field comparison's gaps. Nothing from the comparison's real item is added | VERIFIED | Low | #116 spec, D2 and Evidence | — |

**Applied unless you object:** A3–A10, A14–A17 and B2–B5 are Medium defaults. They stand as written unless you object when you
answer Q1–Q3.

**Noted from the same talk, not in scope** (future work in the spec body):
- **Shadow mode.** A proposed deterministic check runs beside the model's judgement for a while before it is promoted to a gate.
- **Unfiled decisions.** Accepted risks and deferred follow-ups recorded in reviews but never filed. `AGENTS.md`'s "fix or file" rule covers this today, and the retro of retros could count breaches of it.
- **Spec drift.** A merged change that no longer matches its spec's rules.

### Risks found at triage (the full register and threat model come with the spec body)

| id | Risk | Lens | Score | Class |
|---|---|---|---|---|
| R1 | A review request with model-written text is published on the code host, from a schedule no person watches | external-contracts, agent-actions | 3 × 2 | High (one-way door; Q2) |
| R2 | A late note or a closed review request is never counted, with no error | correctness, data-integrity | 3 × 2 | High (floor: a record not made; Q3) |
| R3 | Injected text in a block's `lens_gaps` steers the report's proposals or the review request's text | ai-and-model | 2 × 2 | Medium (A7; the owner decides every proposal) |
| R4 | A lens question added later without the two-item evidence | test-integrity | 2 × 2 | Medium (B4's pin) |
| R5 | Skill feedback from another repository names a private item | privacy | 3 × 1 | High (A9's neutral labels, #116 D11; checked in code review) |
| R6 | "The same kind" is stretched to make a repeat, or a real one is missed | correctness | 2 × 2 | Medium (A6: the report names the items; the owner decides) |
| R7 | Text from a run (an injected log line or block question) becomes a standing instruction through a proposed `CLAUDE.md`, `AGENTS.md` or rule diff the owner merges | ai-and-model | 3 × 1 | High (D2 widens the targets; A16 and the owner's review of each diff are the controls. The threat model in the body must cover it) |
| R8 | The catch-up runs one model retrospective per uncaught change, with no cap: a large backlog costs many runs | availability-and-cost | 2 × 2 | Medium (A14: the report counts them; `pending`'s first-run start point is the owner's) |

## Decision log

| id | Decision | Alternatives rejected, and why | Decided by | Gates or thresholds it crosses, and what happens at each | Supersedes |
|---|---|---|---|---|---|
| D1 | The retro of retros first brings the per-change retrospectives up to date (#93's `pending`, until none remain) | Read only the notes already recorded: trends and repeats would miss changes nobody ran `pending` on | Owner, 2026-12-11 | `pending` exits 2 with no recorded retrospective: stop and ask for `--since`. A push fails: no field report | — |
| D2 | Proposals may target the skills, the overlays, the repository's own rules and invariants, and its agent instruction files (`CLAUDE.md` and the like) | Only overlay patches, issues and skill feedback (today's step 5) | Owner, 2026-12-11 | A target on a High path is marked High in the report (A15) | — |
