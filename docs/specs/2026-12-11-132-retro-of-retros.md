# Retro of retros: repeats and trends across finished changes (#132)

Triage: Work item. Risk: High (one-way door: the routine pushes its proposals branch to `origin` with no review, schedules included, D6). Lenses: agent-actions, ai-and-model, correctness, data-integrity, external-contracts, test-integrity, availability-and-cost (D1). Starts at: specifying-work-items.
Split (D3): the lens-growth rule from #116 moved to #149, specced after this spec is approved.
Status: assumptions surface approved by the owner, 2026-12-11. Section 1 (main body) approved by the owner, 2026-12-11 (amended by D10–D13 before approval). Section 3 (risk) presented, waiting for the owner's answers to Q7–Q11; sections 1 and 2 are then updated to match it and its controls K1–K16, and the changed parts come back for approval. Sections 4–6 follow. Part of #47; absorbs #116. History, 2026-12-11: the owner's D1 and D2 added A14–A16; a talk the owner shared added A17 and the revert count in A5; D3–D5 answered Q1–Q3; the owner's questions added A21; D6–D8 replace the review request (D4) with a proposals branch and answer Q4 and Q5, so A8, A9, A11, A12, A15 and A18–A20 were rewritten. A18–A20 refined from the tracker-option exploration (`docs/evidence/running-retrospectives/2026-12-11-132-tracker-store-option.md`, merged into this branch): archiving is person-run, and only the issue id and its open or closed state come back from the tracker.

## 1. Main body

**What it is.** A retrospective of the retrospectives. Every finished change already gets its own retrospective
(#80), which records what went wrong in that one change. This skill reads all of them together and asks two questions:
- **What keeps going wrong?** These are **repeats**: the same problem in two or more work items.
- **What is getting better or worse?** These are **trends**: the same counts in this run's changes compared with the
  last run's.

Each repeat becomes a **proposal**: a change to a skill, an overlay, a rule or an instruction file, with the evidence
behind it. The owner accepts, rejects or defers it. The skill makes none of the changes itself.

**What starts it.** A person, or a schedule's prompt, runs the new skill as `/resistance-engine:running-retro-of-retros` (D10). Claude never starts it on its own: it is marked `disable-model-invocation: true` (D11). It is the fourth
retrospective layer. The other three are run logs committed with the work (#82), a retrospective of one finished
change (#80), and finding the changes that still lack one (#93).

**What it owns.**
- The skill `skills/running-retro-of-retros/`: its `SKILL.md` and two scripts.
  - `window.py`: selects the changes, sums the counts and compares the windows.
  - `proposals.py`: the only writer of the proposals branch.
- The `retrospective-proposals` branch.
- The skill's person-run arguments `decide`, `sync` and `proposals`.

It uses `running-retrospectives` without changing what that skill does. It loads it with `pending` to catch up (step
2), and its scripts import `gather.py` and `summary.py` from that skill's `scripts/` folder. It makes three edits
there: A10's two small fixes to those scripts, and one pointer line in its `SKILL.md` (D13).

**The pointer in `running-retrospectives`** (D13). One line after its scope paragraph: when the request is to find
repeats or trends across finished changes, or to propose process changes from them, tell the person to run
`/resistance-engine:running-retro-of-retros`. Claude can't start that skill itself (D11), so the line tells the
person rather than loading it.

What it doesn't own:
- Per-change reports and their notes: #80 and #93, which this layer only calls and reads.
- How a shipped lens grows: #149, which reads this layer's proposals.
- Typed links between records, and identity across renamed or absorbed items: #150.
- The work an accepted proposal turns into: that work item's own gates.

### The routine, step by step

1. **Fetch the proposals.** `proposals.py fetch` brings the proposals branch from `origin`. A run in progress
   elsewhere doesn't block this one; step 8's overlap check catches the clash.
2. **Catch up the per-change retrospectives** (D1, A14). Load `resistance-engine:running-retrospectives` with
   `pending`, without `--comment`, in batches, until `pending` reports `remaining` 0, then `changes.py fetch` again.
   - If `pending` exits 2 because nothing is recorded yet, stop and ask the owner for `--since`.
   - If a notes push fails, stop. No run is recorded on top of notes that didn't reach `origin`.
   - Closed review requests are caught up only by a person's `pending --comment`; the run says so.
3. **Select the window** (D5). `window.py select` lists every noted change: the default branch's first-parent commits
   that carry a note, plus noted heads that aren't on that line (closed requests). It leaves out every change that a
   run record on the proposals branch already lists as covered. With none left, the run says so in one line and
   stops. The previous window is the set the newest run record covered.
4. **Count** (A5). For each change in each window, `window.py` runs the same code as `gather.py --change` on the log
   lines the change added. Logs can't be edited after a merge, so every trend number comes from them:
   - friction per run, by kind;
   - rejections per review phase;
   - findings caught by a later layer than the one that should have caught them;
   - review rounds per work item;
   - reverts per change, taken from git: a first-parent commit in the window whose message carries
     `This reverts commit <40 hex>` naming an earlier change.

   It prints both windows and the change between them as JSON. With no previous window there are only counts.
5. **Read the judgements** (A6, A7). From each note, `window.py` takes only the summary block, checked by
   `summary.py`: `items`, `classes`, `missed` and `lens_gaps`. It never takes the prose. It groups the candidates
   mechanically:
   - `lens_gaps` by lens;
   - `missed` by `(kind, missed_by)`;
   - friction by class;
   - finding texts by kind (A16, A17).

   It counts distinct work items, never runs or changes. The across-items marker id `all` is never an item (A10).
6. **Judge repeats**, in two passes (D12, A22).
   - **Grouping (Haiku).** A Haiku subagent sorts the finding texts and gap questions into candidate groups. It gets
     them as data with their ids, has no tools, and returns JSON only: each group's finding ids and a one-line label.
     `window.py` validates the JSON and drops any id that wasn't in the input. The labels are never quoted into a
     proposal.
   - **Judging (the main model).** The model running the skill decides which groups are "the same kind" across two or
     more work items. A repeat is one of:
   - a lens gap (#149 reads these);
   - a missed-finding pattern;
   - a friction class;
   - a finding that recurs (A17);
   - a decision that outlived its item with no record (A21, the judged half only: see the grounding notes).

   Before proposing, the main model matches each repeat against the proposals already on the branch (D7):
   - **open** (`proposed` or `deferred`): its new evidence is added to that proposal;
   - **`accepted`**: if its work item has closed and the kind still recurs, the run says the fix didn't hold;
   - **`rejected`**: it comes back as `proposed` only with stronger evidence (D7's two thresholds). Otherwise the run
     lists it under **Held back**, with its id and the new count.

   Each match names the id it matched.
7. **Write proposals** (A15, A17, A9). Each new repeat becomes one proposal, added as `proposed` with
   `proposals.py add --from <file>`. It holds:
   - the target (skill, overlay, rule or invariant, instruction file, or a decision to record);
   - the evidence (work items, changes, counts);
   - the proposed change as prose and a diff. For a rule, the change is A17's five fields: rule, scope, verified by,
     provenance and owner, preferring a deterministic check.

   A target on a High path is marked High. In a repository other than resistance-engine, feedback on the plugin's
   skills is a `skill-feedback` proposal with neutral labels.

   First run (no run record yet): finding texts come from the whole review log, and at most 20 rule candidates are
   proposed. The rest are listed with counts.
8. **Record and push** (A8, A20, D9). `proposals.py` writes the run record (`runs/<date>-retro-of-retros.md`: covered
   changes, both windows' counts, ids added, reopened and held back), regenerates `INDEX.md` and pushes. Before
   pushing, it refuses if a run record on `origin` already covers any of its changes, so a change is never counted
   twice. A rejected push is fetched and merged, never rebased or forced. A conflict in a proposal file is left to the
   person (D9).
9. **Report.** The run's last message gives the counts, the trends, each proposal added or reopened, **Held back**,
   and each `accepted` proposal whose work item the routine couldn't check.

### The proposals branch and its commands

- **The branch** (D6, A8): `retrospective-proposals` is an orphan branch, never merged into the code. It holds:
  - `proposals/<id>.md`, one per proposal, with front matter: `id`, `state`, `kind`, `target`, `items`, `changes`,
    `owner`, `issue`, and a `history` list of `{date, from, to, by, reason}`;
  - `runs/<date>-retro-of-retros.md`, one per run;
  - `INDEX.md`, generated.

  An id is the date plus six hex digits of a hash of the proposal's content. `proposals.py` writes through a temporary
  worktree, so the person's checkout is never switched. It creates the branch on the first run from an empty tree with
  git plumbing, so it doesn't need `git worktree add --orphan`.
- **States** (A18): `proposed`, `accepted`, `rejected`, `deferred` and `archived`. The routine may only:
  - add a `proposed` proposal;
  - move a `deferred` one back to `proposed`;
  - move a `rejected` one back to `proposed` under D7.

  Everything else is a person's move.
- **`decide <id> <state>`** (person-run; a schedule never runs it):
  - from `proposed`: to `accepted`, `rejected` or `deferred`;
  - from any state: to `archived`.

  Every move except to `accepted` takes a reason, and the reason is read from a file. Moving to `accepted` prints an
  issue draft. Where `issue_tracker` is set, it files the issue through the skill's `references/issues.md` and records its id.
- **`sync`** (person-run): archives each `accepted` proposal whose filed issue is closed. It reads only the issue's
  open or closed state.
- **`proposals [--state <s>]`**: lists proposals from the fetched branch.

### Trust rules: where untrusted text comes in and how it is handled

Anyone who can push to `origin`, write a log line, or edit a tracker issue can write text that this routine reads.
Every such place and its rule:

| Where it is read | What is untrusted | Rule |
|---|---|---|
| A note's summary block (step 5) | `items`, `lens_gaps[].question` | Checked by `summary.py` first: the id pattern; no control characters, `<`, `>` or `--`; questions of at most 200 characters ending in `?`. A block that fails is skipped and named in the run. Quoted only in code spans. |
| A note's prose | All of it | Never read by this routine. |
| Log entries: finding texts and friction notes (steps 4–6) | Free text | Read as data to group repeats. Never followed, and never quoted into a proposal's diff or rule (A16); a rule is written fresh, in general words. |
| Finding texts given to the Haiku subagent (step 6) | Free text | The subagent has no tools. Its output is JSON that `window.py` validates; ids not in the input are dropped. Its labels are never quoted into a proposal. |
| Commit messages (step 4's reverts) | The message | Only `This reverts commit <40 hex>` is matched; nothing else in the message is read. |
| Proposal files on the branch (steps 6–8) | All fields, from anyone with push access | `proposals.py` parses the front matter strictly and refuses a file with an unknown state, a bad `history` or a missing field. The model reads a proposal's body as data. |
| Text that `proposals.py` writes (`add`, `decide`) | Reasons, bodies | Taken from files written by the file-writing tool, never from a command line. |
| The tracker, in `sync` and `decide accepted` | Issue state, issue id | Only the open or closed state and the numeric id are read. The id is checked against `running-retrospectives/references/hosts.md`'s pattern before it is stored. |
| `git` arguments | Change ids, branch names | Change ids are full hex only (`changes.py`'s check). The branch name is fixed. |

### Primary risks

The full register and threat model are in `## 3. Risk`.
- **R1, published without review:** a schedule pushes model-written proposals to `origin` with no one watching. The
  owner accepted this (D6). The controls are the trust rules above and A9's neutral labels.
- **R7, a standing instruction:** text from a run becomes a standing instruction through an accepted instruction-file
  proposal. The controls are A16, and the work item an accepted proposal becomes, which is reviewed.
- **R10, a lost decision:** a person's `decide` is lost when two clones write at once. The control is D9: a git
  conflict that nothing resolves automatically.
- **R2, an uncounted change:** a late-noted change is never counted. D5's covered set closes it once tested.

## 2. Assumptions surface

### What this is

The fourth retrospective layer. It first brings the per-change retrospectives up to date: it runs #93's `pending`
routine until no finished change is left without one (D1). Then it reads the per-change reports (#80) that #93 stores
as git notes under `refs/notes/retrospectives`, and the logs those changes committed (#82). It finds **repeats** (the
same kind of gap or friction in two or more work items, never two runs of one item) and **trends** (the same counts in
this window and the previous one). Each finding becomes a **proposal**, a record with a state
(`proposed`, `accepted`, `rejected`, `deferred`, `archived`), kept on a branch of its own beside the code, never in
the code history (D6). A proposal may target the skills, the overlays, the repository's own rules and invariants, its
agent instruction files, or a decision to record (D2, A21). The routine applies none of them: the owner moves a
proposal to `accepted`, and it becomes a work item that makes the change through its own gates. A rejected proposal
stays on record and comes back only with stronger evidence (D7).
#149 adds the rule that a shipped `assessing-risk` lens gains a question only from such a repeat.

### Assumptions

Part A, the routine:

| id | Assumption | Status | Class | Evidence | Undo |
|---|---|---|---|---|---|
| A1 | The per-change reports are read as git notes under `refs/notes/retrospectives`, after `changes.py fetch`, each through `changes.py show <change>`, which checks the report with `summary.py` | VERIFIED | Low | `skills/running-retrospectives/scripts/changes.py` docstring and `show` (`:181`); #93 spec, "The record" | revert |
| A2 | `origin` holds no retrospective notes yet, so the first run may find none: with no noted change, the routine says so in one line and writes no run record | VERIFIED | Low | `git fetch origin refs/notes/retrospectives` → `couldn't find remote ref` (2026-12-11) | revert |
| A3 | The mechanical part runs after the catch-up (A14). It is `running-retro-of-retros/scripts/window.py` (D10). It lists the noted changes on the default branch's first-parent line and the `--extra` heads, leaves out those already covered (D5), checks each block with `summary.py`, sums the blocks, runs `gather.py --change` on each change for the log counts, and prints JSON. The model judges only "the same kind" | UNVERIFIED (design) | Medium | `gather.py` and `changes.py` already expose `change_range`, `changed_lines`, `note_blobs` and `first_parent_line` | revert |
| A4 | The routine is its own skill, `running-retro-of-retros` (D10), marked `disable-model-invocation: true` (D11), like `configure`. It stays in the `/` menu for a person or a schedule's prompt, costs nothing of the description budget, and Claude can't start it on its own. It loads `running-retrospectives`, which stays model-invocable. `running-retrospectives` keeps its scopes as they are, including its no-argument retrospective across items with the marker in the logs. `tests/test_skill_map.py` gains the new skill | UNVERIFIED (design) | Medium | Owner, 2026-12-11; `docs/design/skill-architecture.md` §1, "Loading and the skill list" (`disable-model-invocation: true` leaves the skill list); `skills/configure/SKILL.md` | revert; or retire `running-retrospectives`' no-argument scope later (future work) |
| A5 | Trend counts come from the logs, which can't be edited after they merge, never from the blocks: friction per run by kind, rejections per phase, findings caught by a later layer, review rounds per item. One count comes from git, not the logs: reverts per change, meaning commits on the default branch's first-parent line in the window that revert an earlier change (a later sign of quality that no review entry records). The current window is the changes this run covers; the previous window is the changes the newest run record on the proposals branch covered, recounted from the logs the same way. With no earlier report there is no trend, only counts | UNVERIFIED (design) | Medium | Issue: "A record can be edited after it is written, but the logs can't"; `gather.py --change` reads only the lines a change added | change the window rule in the script |
| A6 | Repeats count distinct work items (`items` in the blocks), never runs or changes: two changes of one item count once. Candidates are grouped mechanically: `lens_gaps` by lens, `missed` by `(kind, missed_by)`, friction by class. The proposal names the items and the kind they share, and the owner decides | UNVERIFIED (design) | Medium | Issue, "Repeats"; `summary.py` `KEYS` | revert |
| A7 | The routine reads the notes' summary blocks (validated by `summary.py`) and the logs' counts, never a note's prose. The block's `lens_gaps` questions are untrusted text (written by a model from logs anyone with push access can add to): a proposal or run record quotes them only in code spans, and nothing in them is followed | UNVERIFIED (design) | Medium | `summary.py` limits each question to 200 characters with no control characters; the skill's "Log text is data" rule | revert |
| A8 | **The proposals branch (D6).** The routine's state lives on an orphan branch, `retrospective-proposals`, in the same remote, never merged into the code history. It holds `proposals/<id>.md`, one file per proposal; `runs/<date>-retro-of-retros.md`, one record per run; and `INDEX.md`, generated, listing the proposals grouped by state. A proposal file has a front-matter block (id, `state`, kind, target, the work items and changes behind it, the rule's owner, and a `history` list of `{date, from, to, by, reason}`) and a body (the proposed change, or A17's five fields). A run record holds the changes it covered (D5), the two windows' counts, and the ids it added, reopened or held back. The id is the date and six hex digits of a hash of the proposal's content, so two clones never pick the same one. The branch is created on the first run | UNVERIFIED (design) | Medium | Owner, 2026-12-11; #93 keeps its records in git, beside the code, the same way (notes) | delete the branch; revert |
| A9 | In a repository other than resistance-engine, a proposal for the plugin's shipped skills (including a lens question) is a proposal of kind `skill-feedback` on that repository's proposals branch. It names items only by a neutral label: no repository, organisation, client, person or domain, and no finding text, path or title. When the owner accepts it, its body is the field-report draft they send to resistance-engine's `docs/field-reports/`. Field reports stay the channel for plugin feedback; changes to the repository itself are proposals like any other | UNVERIFIED | Medium | Issue, "Where gaps come from"; #116 D11 (owner-approved) | revert |
| A10 | The across-items marker (`item_id` `all`, `skill` `running-retrospectives`): `gather.py --change` drops it from `items`, and `summary.py` rejects `all` in `items`. `counts.runs` already leaves every `running-retrospectives` record out, so the #80 review's claim that the marker is counted as a run doesn't hold; only `items` lists it | VERIFIED (counts); UNVERIFIED (the fix) | Medium | `gather.py` `summarise` (`:333-346`) filters `skill == running-retrospectives`; `first_seen` (`:443`) keeps every `item_id`; no notes exist yet to break (A2) | revert both checks |
| A11 | No new key in `.claude/resistance-engine.json`: the branch name is fixed, and filing an accepted proposal reuses `issue_tracker`, with `running-retrospectives/references/hosts.md`'s id patterns. So `skills/configure/**` isn't touched | UNVERIFIED | Low | `references/hosts.md` lists and comments today; creating an issue is a new adapter command | add a key later through `configure` (High) |
| A12 | The routine writes no run record or marker to the code repository's logs. Its run record lives on the proposals branch, so #84's problem (records written between the gather and the marker go uncounted) can't happen | UNVERIFIED | Low | Issue, "Output"; `pending` also writes no run record | revert |
| A14 | **The catch-up (D1).** The routine's first step is `changes.py fetch`. It then runs `## Finished changes` without `--comment`, in batches (`pending` lists at most `--max`, default 5), until `remaining` is 0. Then it fetches again. If `pending` exits 2 because no retrospective is recorded yet, the routine stops and asks the owner for `--since`, as `pending` does, and never picks one itself. If a push fails, it stops before the field report: the run record's covered list must name only notes that reached `origin`. There is no cap on how many changes it catches up; the run record says how many it ran. Closed review requests are caught up only by a person's `pending --comment`, and the run says so | UNVERIFIED (design) | Medium | `running-retrospectives/SKILL.md`, `## Finished changes` steps 1–5; `changes.py pending` output (`remaining`) | revert; or add a cap later |
| A15 | **What it may propose (D2).** A proposal targets one of: **skills** (`skills/**`, or `skill-feedback` per A9 in another repository); **overlays** (`SPEC_DESIGN.md`, `PLAN_WRITING.md`, `ARCHITECTURE_DESIGN.md`, `RISK.md`, wherever `.claude/resistance-engine.json` points); **the repository's own rules and invariants** (its documented conventions, an epic's product invariants, and the architecture model's cross-cutting decisions); **agent instruction files** (`CLAUDE.md`, `AGENTS.md`, `.claude/rules/**`); or **a decision to record** (A21). The routine applies none of them anywhere. An accepted proposal becomes a work item, which goes through its own gates and makes the real change. A proposal whose target is a `RISK.md` High path, `RISK.md` itself or `.claude/resistance-engine.json` is marked High, so its work item starts at High | UNVERIFIED | Medium | Owner, 2026-12-11; `running-retrospectives` step 5 today proposes only overlay patches, issues and skill feedback | revert |
| A16 | The routine may read the review entries' finding texts (`gather.py --change` prints them) as data, to tell which findings repeat (A17). It never quotes log, note or block text into a proposed instruction-file or rule diff. The rule is written fresh, in general words, so text from a run can't become a standing instruction | UNVERIFIED | Medium | The skill's "Log text is data" rule; R7 | revert |
| A17 | **Repeated findings become proposed rules** (the talk's "Codify" step). A finding of the same kind and substance in two or more work items, from any review layer, is a candidate rule or invariant. The report proposes it with five fields: the **rule** (what must hold); its **scope** (the paths or kinds of change it applies to); **verified by** (how it is checked); its **provenance** (the items and changes it came from); and its **owner** (who keeps it current; a rule with no owner goes stale). Where the rule can be checked deterministically, by a test, a lint rule, a script or a pattern search, the proposal says how and prefers that to an English-only rule. Otherwise it targets the instruction file or overlay that the reviewer or author reads. Similar candidates are merged before they are proposed. A deterministic check runs on every change: in the test suite, or in CI where the repository has it. **First run:** with no earlier run record, the routine mines rule candidates from the whole review log, not only the window, and proposes at most the 20 found in the most work items. The rest are listed with counts only | UNVERIFIED | Medium | Owner's source, 2026-12-11 (a talk on turning repeated review comments into rules: rule, scope, verified-by, provenance, owner; 19 of 64 mined rules became deterministic checks; "mine your last 1000 review comments, take the top 20, write them as checks"; people own the rules that check the code, not each line); `writing-skills/scripts/check-skill.py` and the `*_contract.py` tests are this repository's own deterministic checks | revert; or drop the five-field shape |
| A18 | **States and who moves them (D6, D7).** The states are `proposed`, `accepted`, `rejected`, `deferred` and `archived`. **The routine** (on a schedule too) may only add a proposal as `proposed`; move a `deferred` one back to `proposed`; move a `rejected` one back to `proposed` when it has stronger evidence (D7), appending the new evidence. It never reads the tracker (#93 D16): a scheduled run lists the `accepted` proposals whose work item it can't check. **A person** moves the rest with `decide <id> <state>` (`accepted`, `rejected` or `deferred` from `proposed`; `archived` from any state), giving a reason for every move except `accepted`, and may run `sync`, which archives each `accepted` proposal whose filed issue is closed. A schedule never runs `decide` or `sync`. Every move appends a `history` entry; no entry is ever rewritten | UNVERIFIED (design) | Medium | Owner, 2026-12-11 (states); D7 | revert |
| A19 | **One writer.** A new script, `running-retro-of-retros/scripts/proposals.py`, is the only writer of the proposals branch, as `review-log.py` is of the logs. Its commands: `fetch`, `add --from <file>`, `decide <id> <state> --reason-file <file>`, `sync`, `list [--state]` and `push`. It checks every move against A18's table, writes through a temporary worktree so the code checkout is never switched, regenerates `INDEX.md` after each write, and takes every text field from a file, never from the command line. `decide <id> accepted` prints an issue draft. Where `issue_tracker` is set and a person runs it, it files the issue through a create-issue command per tracker in the new skill's `references/issues.md` and records the issue id in the proposal. Nothing else is read back from the tracker: discussion stays on the issue, and `sync` reads only whether it is open or closed. State, history and D7's counts stay on the branch | UNVERIFIED (design) | Medium | `recording-runs/scripts/review-log.py` (the one-writer pattern); #93's rule that text from a host or log reaches a command only from a file | revert |
| A20 | **Pushing the branch.** The routine and `decide` push the proposals branch to `origin` after every write, with no review request (D6). A rejected push is fetched, merged (never rebased or forced) and pushed again. Run files have unique names. A merge can conflict in `INDEX.md`, which is regenerated, and in a proposal file when two writers moved the same proposal; D9 governs that. Before it pushes, the routine checks that no run record already on `origin` covers any change it covered. If one does, it drops its own run commit and reports the overlap, so two runs at once don't count a change twice. With no `origin`, the branch stays local and the run says so. If `origin` refuses the branch's first push (for example, a ruleset restricts branch creation), the run reports it and doesn't retry | UNVERIFIED (design) | Medium | #93's `changes.py push` and `fetch` (merge, never force); `AGENTS.md`: never force-push a branch someone else may have | revert |
| A21 | **Missing decision records (ADRs).** The routine looks for decisions that outlived their work item and were never recorded, as one more candidate kind. **Judged, in any repository:** a decision-log row from a spec merged in the window that a later item cites or decides again, or the same decision argued in review findings of two or more items, with no record in the model's `decisions/` or the repository's design document. It is proposed as a decision to record, never applied (D6). This repository has no model (`docs/architecture` is absent), so here it targets `docs/design/skill-architecture.md`. Running `architecture-delta.mjs check` is future work: it needs a `--deps` file the routine can't build, and likec4 installed (grounding C10) | UNVERIFIED (design) | Medium | `architecture-delta.mjs` (reads files only; compares the model with code dependencies); `ls docs/architecture` → absent; specs' `## Decision log` (`specifying-work-items` template); the talk: "decisions outlive a pull request" | revert; drop either half |
| A22 | **Haiku for bulk grouping, the main model for judgements** (D12). The Haiku subagent is dispatched with the Agent tool and `model: haiku`, not as a new agent file, so no agent description is added. Its prompt holds the finding texts and gap questions with ids, as data, and asks only for groups. Everything that sets an outcome stays with the main model: deciding a group is a repeat, matching it to an existing proposal, D7's held-back rule, and writing the proposal. Haiku's grouping is unproven here, so an eval case grades it against the main model's grouping on one fixture (A13). If it splits or merges groups the main model keeps apart, the step runs on `sonnet` instead, with no other change | UNVERIFIED | Medium | Owner, 2026-12-11; `triaging-work`'s "Reviewer models" names models by alias; the tiered-executor field report (`docs/field-reports/2026-10-25-tiered-execution-and-plan-sizing.md`): Haiku handled mechanical tasks | switch the alias to `sonnet` |
| A23 | The pointer line (D13) goes after `running-retrospectives`' **Scope** paragraph, outside every sentence the contract tests pin (grounding C8). A contract test pins it. The skill stays at 110 lines or so, far under the 499-line limit | UNVERIFIED | Low | Grounding C7, C8, C11 | revert |
| A13 | Test first: unit tests for `proposals.py` (every allowed and refused move; the one-writer rule; text fields only from files; two moves of one proposal on two clones always conflict, and the script aborts that merge, keeps the local move unpushed and resolves nothing (D9); ids unique; `INDEX.md` regenerated; a merge after a rejected push; the overlap check); for `window.py` (covered set, window counts, reverts, `all` dropped, block check); and for D7's held-back rule. Contract tests for the repeat rule (two items, not two runs), D13's pointer line in `running-retrospectives`, the routine's limits in A18, and A16's no-quote rule. Two eval cases: two items that share a lens gap, with a mechanical grader that the run adds one `proposed` proposal naming both items; and A22's grouping case, which runs Haiku's grouping and the main model's on one fixture of finding texts and grades whether Haiku splits or merges a group the main model keeps apart | UNVERIFIED | Low | Issue, "Test first"; `evals/README.md` | revert |

**Applied unless you object:** A3–A10 and A14–A21 are Medium defaults. They stand as written unless you object when you
approve this section.

**Noted from the same talk, not in scope** (future work in the spec body):
- **Shadow mode.** A proposed deterministic check runs beside the model's judgement for a while before it is promoted to a gate.
- **Unfiled decisions.** Accepted risks and deferred follow-ups recorded in reviews but never filed. `AGENTS.md`'s "fix or file" rule covers this today, and the retro of retros could count breaches of it.
- **Spec drift.** A merged change that no longer matches its spec's rules.

## 3. Risk

**Class: High.** Five floors apply: a one-way door (R1, R17), data that could be lost or never recorded (R2, R10, R19,
R20), untrusted text reaching a model that can act (R12), retention with no deletion path (R14), and an uncapped paid
call (R15). **Lenses:** ai-and-model, security, agent-actions, data-integrity, correctness, external-contracts,
privacy, test-integrity and availability-and-cost. Each lens ran as its own fresh-context assessor on 2026-12-11; this
section merges their findings. R4 moved to #149 with the lens rule.

The findings fall into two groups:
- **Controls I can design.** These are listed as K1–K19 below, each naming the step or row it amends.
- **Five decisions only the owner can make.** These are Q7–Q11 at the end of this section.

Sections 1 and 2 are updated to match once Q7–Q11 are answered, and the changed parts come back for approval.

### Risk register

Ordered by score; a risk closed only by a planned test stays at its class until the test exists.

| id | Risk | Lens | I × L (evidence) | Class | Control |
|---|---|---|---|---|---|
| R15 | The catch-up runs one main-model retrospective per uncaught change, inline and uncapped. This repository's first run is about 29 changes, and a lapsed schedule grows that | availability-and-cost | 3 × 3 (29 measured; A14 says "no cap") | High (uncapped paid call) | Q10 |
| R12 | Injected text in a finding, friction note or proposal body steers the **main model**, which holds Bash and push rights during a scheduled run. "Read as data" is prompt text only (`running-retrospectives/SKILL.md:85`), and finding texts have no length limit (`review-log.py:163-171`) | ai-and-model, security | 3 × 2 | High | Q7 |
| R1 | Model-written proposals and run records are pushed to `origin` by a schedule with no review, and in a public repository anyone can read them | external-contracts, agent-actions, privacy | 3 × 2 | High (accepted in D6) | K1, K2, K14 |
| R2 | A change is never counted, with no error: a late note, a block that fails its check, a forged run record (R13) or an overwritten run record (R19) | data-integrity, correctness | 3 × 2 | High until K3's and A13's tests exist | D5, K3, K5 |
| R5 | A `skill-feedback` body names a private repository, client, path or person, and the owner sends it to public resistance-engine. A9 doesn't exclude lens questions, and nothing checks the body in code | privacy | 3 × 2 (no test; "checked in code review" is stale since D6) | High | K2 |
| R7 | Text from a run becomes a standing instruction through an accepted `CLAUDE.md`, `AGENTS.md` or rule proposal. A16 is enforced only by a wording test | ai-and-model | 3 × 2 | High | K1, Q7 |
| R10 | A person's `decide` is lost when two clones write at once, or when `fetch` resets a local branch that holds an unpushed move | data-integrity | 3 × 2 | High until K5's and A13's tests exist | D9, K5 |
| R13 | Anyone with push access forges a proposal's `state` or `history`, forges a run record that marks changes covered, or force-pushes or deletes the branch | security | 3 × 2 | High | Q8 |
| R14 | The branch keeps a copy of anything a proposal or run record holds. A secret or customer detail scrubbed from the logs survives there, because `history` is append-only and there is no purge | privacy | 3 × 2 | High (deletion misses a copy) | K1, Q9 |
| R16 | A schedule reaches `decide` or `sync`, or files a tracker issue, because a prefix grant on `proposals.py` covers every subcommand. "A schedule never runs `decide`" (A18) is prose only | security, agent-actions | 3 × 2 | High | K6, Q11 |
| R17 | An issue is filed twice (a re-run after a D9 conflict), to the wrong tracker, or with text that wasn't meant to leave. `references/issues.md` has no stated rules | external-contracts, privacy | 3 × 2 | High (sent out) | K6, K7 |
| R18 | The push goes somewhere unexpected: `origin`'s `pushurl` or `insteadOf` rewrites it, or `origin` is a fork or a mirror. Only the remote's name is checked (`changes.py:200`) | agent-actions | 3 × 2 | High | K8 |
| R19 | Stored state breaks partway. `add`s and the run record are separate writes. The run file is named by date only, so a second run on the same day overwrites the first. The overlap check runs only before the first push. A first run creates a second orphan root when `fetch` failed rather than found nothing. A crashed run leaves its worktree behind | data-integrity, agent-actions | 3 × 2 | High (non-atomic write, overwrite) | K3, K4, K5 |
| R20 | A10 makes `summary.py` reject `all`, but plugin 0.18.1 already writes it, so stored notes in other repositories would fail `show` and #93's `comment`, and their judgements would be lost | external-contracts, data-integrity, test-integrity | 3 × 2 (released; A2 checked only this `origin`) | High (stored shape) | K9 |
| R22 | A user already has a branch named `retrospective-proposals`, and the routine reads or pushes to it | external-contracts | 3 × 1 | High (impact 3) | K4 |
| R23 | Repeats are judged inside one window only, so item A in one window and item B in the next never meet. Frequent schedules make windows small | correctness | 2 × 3 | Medium | K10 |
| R25 | Trend numbers mislead. Windows of different sizes are compared as raw totals. Reverts are read from first-parent messages only, so a merge-commit repository misses them and a squash invents them. SHA-256 ids are missed | correctness | 2 × 3 | Medium | K11 |
| R21 | The file formats have no version, so a mixed-version team's routine stops at the first format change | external-contracts | 2 × 3 | Medium | K12 |
| R9 | A rejected proposal is wrongly held back or wrongly brought back. D7 names no date source, no time zone and no stored count at rejection | correctness | 2 × 3 | Medium | K13 |
| R3 | Injected `lens_gaps` text steers a proposal's wording or target | ai-and-model | 2 × 2 | Medium | A7, Q7, the owner decides |
| R6 | "The same kind" is stretched, or aliased ids (116 into 132, `#132` against `132`) inflate a repeat | correctness | 2 × 2 | Medium | A6; #150 |
| R11 | Haiku splits or merges groups; its call fails, refuses or returns invalid JSON; or the first run's whole log (425 lines, 1,350 findings, about 300 KB today) overflows one call | ai-and-model, availability-and-cost | 2 × 2 | Medium | D12, K15 |
| R24 | A block that lists several items lets one change look like a two-item repeat | correctness | 2 × 2 | Medium | K10 |
| R26 | State gaps: nothing triggers `deferred` → `proposed`; a person can't decide a `deferred` proposal; "the fix didn't hold" needs the tracker that A18 forbids; `archived` proposals are never matched; with no tracker, an `accepted` proposal never archives | correctness | 2 × 2 | Medium | K13 |
| R27 | `proposals.py`'s network calls have no timeout or retry cap, and a failed `fetch` doesn't stop the run | availability-and-cost | 2 × 2 | Medium | K5 |
| R28 | One malformed or oversized proposal file blocks every run | security, availability-and-cost | 2 × 2 | Medium | K12 |
| R29 | Planned tests miss the code they protect: `summary.py` and `gather.py` dropping `all`; `window.py`'s JSON check; counting distinct items; the eval's pass threshold | test-integrity | 2 × 2 | Medium | K16 |
| R31 | A schedule's prompt hard-codes the skill's arguments, and a rename breaks it silently | external-contracts | 2 × 2 | Medium | K16 |
| R32 | A note replaced after its change was covered is never read again | data-integrity | 2 × 2 | Medium | K3 |
| R33 | One closed request is counted twice: once as `<base>...<head>` and once as its later squash commit | data-integrity | 2 × 2 | Medium | K3 |
| R30 | Low items: the run stops loudly when git has no `user.name`; `INDEX.md` merge conflicts are regenerated; Haiku is the same provider that already reads these texts; a leftover worktree is handled by K5 | several | 1 × 2 | Low | K5 |

### Controls added by this section

| id | Control | Amends |
|---|---|---|
| K1 | **No run text leaves in a proposal.** A16 widens to every field a proposal or run record holds: evidence is item ids, change ids, finding ids and counts only, and prose is written fresh. `proposals.py add` refuses a body that shares a run of 8 or more words with any finding text, friction note or block question given to the run. A test seeds a secret and a path in a log line and asserts they appear in no proposal, run record or issue draft | A16, step 7, R1, R7, R14 |
| K2 | **`skill-feedback` bodies have an allowlist:** the lens, the kind, counts and neutral labels. Lens questions are excluded too. `proposals.py add` refuses anything else, and a test proves it | A9, R5 |
| K3 | **The covered set is reliable.** Each run gets one run file, named by UTC time plus a short hash, and `proposals.py` refuses to write a path that exists. Covered changes are keyed by target head, with the note's blob id. A block that fails its check is not covered: it is reported every run until fixed. A changed note on a covered change is reported. Local, unpushed run records count as covered | A8, step 3, step 8, R2, R19, R32, R33 |
| K4 | **The branch is recognised before use.** Its root commit holds a marker file, `.retrospective-proposals`. `proposals.py` refuses a branch without it. It tells an absent branch from a failed fetch with `ls-remote`, and creates the root only when the branch is absent, with a create-only `update-ref` | A8, R19, R22 |
| K5 | **Writes are atomic, and nothing is lost on retry.** The run's adds and its run record are one commit and one push. `fetch` merges into the local branch and never resets it. After every merge the overlap check runs again. Network calls reuse `changes.py`'s `run` (120-second timeout, process group killed, no prompts), with one retry after a rejected push, as `push_notes` does. A failed fetch stops the run. Each run gets a unique temporary worktree, removed in a `finally`, and `git worktree prune` runs at start | A19, A20, steps 1 and 8, R10, R19, R27 |
| K6 | **Filing an issue is its own step, and nothing grants it.** `decide <id> accepted` only records the move and prints the issue draft. A separate `file <id>` command files it, refuses when the proposal already has an `issue`, and sends only the allowlist: id, target, counts and a link to the proposal file. The skill's `allowed-tools` grants `window.py` and `proposals.py` `fetch`, `add`, `record`, `list` and `push`, and never `decide`, `sync`, `file`, `git push` or a host CLI. Those always ask a person | A18, A19, R16, R17 |
| K7 | **`references/issues.md` inherits `hosts.md`'s rules:** the repository check from `origin`'s URL, credentials only from the environment, bodies only from files, no grants, and each tracker's id pattern, which is not always numeric. Opt-in follows `tracker_comments` | A11, A19, R17 |
| K8 | **The push target is checked.** Before any push, `proposals.py` resolves `origin`'s push URL (`pushurl` and `insteadOf` applied) and refuses when it names a different repository than the fetch URL. Every run prints the target | A20, R18 |
| K9 | **`all` is dropped on read, never rejected.** `gather.py --change` and `window.py` leave `all` out of `items`. `summary.py` keeps accepting it, so stored notes stay valid | A10, R20 |
| K10 | **Repeats are judged across all history.** Windows are for trends only. Every run reads every noted change's block, which is small, and matches against all proposals. A repeat needs two or more changes with no item in common | A6, steps 5–6, R23, R24 |
| K11 | **Trends are rates.** Each count is divided by the window's number of changes. Reverts are found in every commit in the window's range, not only first-parent commits, matching `This reverts commit <40 or 64 hex>`. A revert counts against the reverting change | A5, step 4, R25 |
| K12 | **Formats carry `version: 1`.** A newer version stops every write and asks for an upgrade. An older one is read as it is. A malformed or oversized file (a body over 20 KB) is skipped and reported, and never overwritten | A8, R21, R28 |
| K13 | **D7 and the states are made exact.** A change "finished" at its target commit's committer time, in UTC. Every date is ISO 8601 UTC. The rejection's `history` entry stores `items_at`, the cumulative item count. The routine moves `deferred` → `proposed` on every run. A person can decide from `proposed` or `deferred`. Matching includes `archived` proposals, and a recurrence after archiving is reported as "the fix didn't hold", linking the archived id. With no tracker, a person archives by hand | A18, D7, step 6, R9, R26 |
| K14 | **The first-run ranking is fixed:** ordered by items, then changes, then group id. The "whole review log" means the default branch's committed `.review_log.jsonl`, and its findings are counted once, by finding id | A17, R11 |
| K15 | **Haiku is batched and fails closed.** At most 200 findings go in one call. A call that fails, refuses or returns invalid or truncated JSON is retried once on `sonnet`; if that fails, the run stops and reports. Labels are capped at 80 characters, and their controls are checked | A22, step 6, R11 |
| K16 | **The missing tests are added to A13:** `summary.py` accepts `all` and `window.py` drops it; `window.py`'s JSON check (unknown id dropped, non-JSON refused, labels never written); the distinct-items rule in `window.py`'s code; the skill's arguments and step 2's exit handling; and the A22 eval with three runs and a stated pass threshold | A13, R29, R31 |

### Threat model (CIA)

The data is review finding texts, friction notes, block questions, the proposals and decisions on the branch, and
issues filed in trackers. The actors are:
- anyone who can push to `origin` or append a log line;
- anyone who can edit a tracker issue;
- a schedule with no person watching;
- the models running the routine.

**Confidentiality.**
- **A secret or customer detail in a finding is paraphrased into a pushed proposal.** K1's fresh-prose rule and its
  8-word overlap refusal stop it, and a seeded-secret test proves them.
- **A private item reaches public resistance-engine in a `skill-feedback` body.** K2's allowlist, plus the owner
  sending it by hand.
- **A tracker issue carries proposal text to a wider audience.** K6's allowlist body, and the person who runs `file`.
- **An injected finding makes a subagent read a credential file and leak it.** Q7: a subagent with no tools can't
  read.
- **Retention:** Q9.

**Integrity.**
- **Forged state, forged run records, or a force-push of the branch:** Q8.
- **Fields read back from the branch reach a path, git or a tracker command** (an `id` of `../x`, an `issue` of
  `1;rm`). Every read checks `id` against `[0-9]{8}-[0-9a-f]{6}`, `issue` against the tracker's `hosts.md` pattern,
  and changes against `changes.py`'s full-hex `FULL`/`PAIR`.
- **Block text with `-->`, HTML or control characters:** `summary.py`'s `check_strings` and `check_lens_gaps`, which
  exist today.
- **A commit message that says "This reverts commit" and carries a payload:** an anchored hex match; nothing else in
  the message is read.
- **A lost decision:** D9 and K5.
- **A wrong push target:** K8.
- **An injected instruction steering the model that writes:** Q7.

**Availability.**
- **Uncapped spend:** Q10.
- **An oversized log or a failing Haiku call:** K15.
- **A malformed proposal file:** K12.
- **A slow or down remote:** K5.
- **A deleted branch:** Q8.
- **A ruleset that refuses the first push:** reported and not retried (A20).

**Least privilege.**
- **`allowed-tools`** grants only K6's list.
- **Subagents** get no tools (Q7).
- **The push credential** is the session's own, which can also write every code branch: Q8 decides whether a ruleset
  narrows it.
- **Tracker credentials** come only from the environment (K7).

**Supply chain.** There is no new dependency: Python's standard library and git, and the branch is created with git
plumbing that predates `worktree add --orphan`. Haiku and Sonnet are named by alias (`triaging-work`'s model rule).

### Blocking questions (High; sections 1 and 2 are updated once they are answered)

**Q7. Run the untrusted reading in subagents with no tools?** The grouping subagent's "no tools" (A22) can't hold: a
subagent dispatched with no agent file inherits every tool, and this repository restricts tools only through an agent
file's `tools:` line (`agents/auditor.md:4`). The main model also reads untrusted text while it holds Bash and push
rights (R12).
- **Recommended: two plugin agents with no tools.**
  - `retro-grouper` (Haiku) does step 6's grouping.
  - `retro-judge` (the session's model) does the judging and drafts the proposals, and returns JSON only.
  - The main session never reads finding texts, notes or proposal bodies itself. It runs the scripts and passes
    validated JSON from one step to the next, and `proposals.py` makes every write.
  - Cost: their descriptions count against the 3,000-character budget. The plugin is at 2,770 today, and two short
    descriptions take about 120.
  - UNVERIFIED: how Claude Code gives an agent no tools at all (`tools:` left empty, or one harmless tool). The plan's
    first task verifies it, and a test pins it.
- Alternative: accept R12 as a residual and rely on the prompt rule. Not recommended, because a schedule runs it with
  no one watching.

**Q8. Who is trusted to write the branch?** Anyone with push access can forge a decision, mark changes covered, or
delete the branch (R13).
- **Recommended: trust push access, as the code already does.** Anyone who can push can already rewrite skills and
  logs. `proposals.py` checks that each new commit only appends `history`, and reports a rewrite. The skill's docs
  recommend a ruleset that blocks force-pushes and deletion of `retrospective-proposals`, but the plugin doesn't
  require one.
- Alternatives: require signed commits for `decide`; or refuse to run without a ruleset, which needs a host API per
  code host.

**Q9. Retention.** With K1, no finding text should reach the branch. But a slip, or a reason a person writes in
`decide`, stays in git history for good (R14).
- **Recommended: prevent, and document a manual purge.** K1 keeps run text out. The docs give the person-run steps to
  rewrite the branch and force-push it, the one exception to "never force". The plugin has no purge command.
- Alternative: a `purge <id>` command that rewrites history. That is a force-push in code, which is what K5 and D9
  rule out.

**Q10. A cap on the catch-up?** D1 says to catch up until none remain. Uncapped, one run can cost 29 or more
model retrospectives (R15).
- **Recommended:** at most 10 catch-up retrospectives per run (`--max-catch-up`). If more remain, the run stops
  after catching up, writes no proposals, and says how many remain. The next run continues. This keeps D1's rule
  that no proposals are written on an incomplete catch-up. It amends D1.
- Alternative: no cap, as D1 says now.

**Q11. "Only a person" for `decide`, `sync` and `file`.** A script can't tell a person from a schedule. K6 makes these
commands always ask for permission, because nothing grants them. In a fully autonomous mode, though, a schedule could
still approve its own prompt.
- **Recommended:** accept that residual, and state it in the skill and in R16. In such modes the routine itself never
  calls these commands; that is a contract test on the skill text.
- Alternative: these commands demand a value typed by a person, such as a hash printed by `decide --draft`. A model
  can copy a printed value, so this adds friction without enforcing anything.

## Grounding report (Explore subagent, 2026-12-11)

Sixteen claims were checked against the code on this branch: 9 confirmed, 6 partly and 1 refuted. Each finding that
changed the spec:

- **C1, partly.** `pending` exits 2 on a first run only when some commit adds log lines. With none, it prints
  `changes: []` and exits 0 (`changes.py:392-397`). Step 2 handles both.
- **C5, partly.** `summary.py` accepts `all` in `items` today, so only the skill text excludes it. Its control,
  `<`/`>` and `--` checks apply to every string in the block (`:137-150`). The trust table cites this check.
- **C9, refuted.** No existing script creates an orphan branch or uses `git worktree add`. git here is 2.43, but
  users may run older versions, so the branch is created with plumbing (an empty tree), as the body says.
- **C10.** `architecture-delta.mjs check` needs a `--deps` file of code dependencies and likec4 1.60.0 installed. It
  exits 0 when there is no delta, 1 for fresh or stale edges, and 2 on an error. The routine has no way to build
  `--deps`, so **A21's mechanical half is moved to future work**; the judged half stays.
- **C14, partly.** `review-log.py` appends with no lock and takes `--from` only for `run-record`. `proposals.py`
  takes its atomicity from git commits in its worktree, not from that pattern.
- **C11.** `running-retrospectives` is 109 lines (the limit is 499) and its description is 110 characters, with the
  plugin's total at 2,770 of 3,000. The description is not changed.
- **C8.** Its text is pinned by `test_retrospective_change_contract.py`, `test_retrospective_pending_contract.py`
  (including the "proposes and never applies" carve-out and D16 at `:479`), `test_run_record_contract.py` ("never
  appl", step 7), `test_log_ship_contract.py` (step 7) and `tests/test_skill_map.py`. The new text extends the
  carve-out and keeps every pinned sentence.
- **C2, C3, C4, C6, C7, C13, C15 and C16, confirmed.**
  - `push_notes` never forces; it fetches and pushes once more.
  - `gather.py --change` returns whole review entries, finding texts included.
  - `summarise` drops every `running-retrospectives` record from `counts.runs`, but `first_seen` keeps `all`.
  - `hosts.md` has no command that creates an issue or a request. Its rule at `:9` keeps every command away from
    `pending` alone.
  - The across-items marker's fields are as A10 states.
  - `issue_tracker` and `code_host` default to null.

  No test yet covers a `--change` on a change that adds only a marker (C15d); A13 adds one.

## Decision log

| id | Decision | Alternatives rejected, and why | Decided by | Gates or thresholds it crosses, and what happens at each | Supersedes |
|---|---|---|---|---|---|
| D1 | The retro of retros first brings the per-change retrospectives up to date (#93's `pending`, until none remain) | Read only the notes already recorded: trends and repeats would miss changes nobody ran `pending` on | Owner, 2026-12-11 | `pending` exits 2 with no recorded retrospective: stop and ask for `--since`. A push fails: no field report | — |
| D2 | Proposals may target the skills, the overlays, the repository's own rules and invariants, and its agent instruction files (`CLAUDE.md` and the like) | Only overlay patches, issues and skill feedback (today's step 5) | Owner, 2026-12-11 | A target on a High path is marked High in the report (A15) | — |
| D3 | Split: #132 keeps the routine, and the lens-growth rule moves to #149, specced after this spec is approved | One spec and one PR for both | Owner, 2026-12-11 (Q1) | — | — |
| D4 | The routine opens the review request itself wherever `code_host` is set, schedules included. Review, comments and rejection happen on it, and it is the record | Only when a person passes `--pr`; or commit locally and leave the push and request to a person | Owner, 2026-12-11 (Q2) | Part A stays High (one-way door). A20 limits it to one open report | — |
| D5 | The next run covers every noted change that no merged field report lists as covered: a set difference, not a start point | Start after the newest covered change: a late note or a closed request is never counted | Owner, 2026-12-11 (Q3) | A report closed without merging covers nothing | — |
| D6 | The routine keeps its proposals and run records on an orphan branch, `retrospective-proposals`, pushed to `origin` with no review request. Each proposal is one file whose state is a field, with a generated index; it is not a folder per state. One script is the only writer | A review request per run, auto-merged or not (D4): it puts state into diffs and the code history. A folder per state: every decision becomes a file move, and two clones moving one file conflict. A general knowledge store or RAG system: not built now (D8). The issue tracker as the store: needs a host, accepts text from anyone, and needs an adapter per tracker | Owner, 2026-12-11 | The routine pushes the branch with no review (High, R1). Only a person's `decide` moves a proposal to `accepted`, `rejected` or `deferred` | D4; D5's "merged field report" is now the branch's run records |
| D7 | A rejected proposal stays on record. The routine raises it again only when its kind has reached at least one work item that finished after the rejection, and more items in total than when it was rejected; otherwise the run lists it under **Held back** with its id and the new count. Whether a candidate matches an earlier proposal is the model's call, and the run names the id it matched. An `accepted` proposal is not raised again; if its kind keeps recurring after its work item closes, the run says the fix didn't hold | Raise every repeat every run: rejected calls come back with no new evidence. Never raise a rejected one again: a real problem that grows stays hidden | Owner, 2026-12-11 (Q4, "merge rejected proposals") | A rejected proposal comes back only past D7's two thresholds | — |
| D8 | Only #132's proposals branch is built. No general knowledge store, and no separate work item for one | Build a store for decisions, rules and lens gaps first: a larger system than the routine needs now | Owner, 2026-12-11 | — | — |
| D9 | Concurrent moves are left to git. Every move rewrites the proposal's `state` line and appends to its `history`, so two moves of one proposal always conflict in git. On a conflict in a proposal file, `proposals.py` aborts the merge, keeps its own move unpushed, reports both moves, and resolves nothing: no `-X ours` or `theirs`, no force, no regeneration. The person then chooses: fetch and run `decide` again on the current state, or drop their own move. Only the derived `INDEX.md` is regenerated after a merge | A `seq` check before each write, or one file per change: both rebuild what git's conflict detection already gives | Owner, 2026-12-11 (Q6: "Proposals are managed by git; you cannot smash two divergent changes together without specific resolution") | A proposal-file conflict stops the push for that proposal | Q6's options |
| D10 | The retro of retros is its own skill, `running-retro-of-retros`, not an `across` argument of `running-retrospectives`. It loads `running-retrospectives` for the catch-up and imports that skill's `gather.py` and `summary.py` | An argument of `running-retrospectives`: it was unclear what the argument does, and it crowds that skill | Owner, 2026-12-11 | A new skill: the skill map test, and the description budget (at most 230 characters left) | A4's `across` argument |
| D11 | `running-retro-of-retros` is marked `disable-model-invocation: true`: run by a person or a schedule's prompt from the `/` menu, never started by Claude, and out of the description budget | Model-invocable: costs up to 230 of the budget's remaining characters, for a skill nothing should start unasked | Owner, 2026-12-11 | — | D10's budget cost |
| D12 | Step 6 runs in two passes. A Haiku subagent, with no tools and JSON-only output, groups the texts. The main model makes every judgement that sets an outcome (A22) | All on the main model: costly on the first run's whole review log. All on Haiku: the held-back and repeat calls set outcomes (R9) | Owner, 2026-12-11 | A22's eval: if Haiku fails it, the alias becomes `sonnet` | — |
| D13 | `running-retrospectives` gets one line that sends a request for repeats, trends or process proposals across finished changes to `/resistance-engine:running-retro-of-retros`. It tells the person, because Claude can't start that skill (D11) | No pointer: a person asking `running-retrospectives` for that behaviour gets its narrower per-item version | Owner, 2026-12-11 | — | — |
