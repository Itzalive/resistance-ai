# The proposals store: the issue tracker, graph-rag, and files first (#132)

§1–6 test the issue tracker, the option D6 rejected. §7 tests graph-rag over a git-backed adapter. §8 holds the current
recommendation: files first.

Date: 2026-12-11. Scope: a design exploration for #132's retro of retros. It changes no decision in
`docs/specs/2026-12-11-132-retro-of-retros.md` (D1–D8 stand) and builds nothing.

**The question.** D6 keeps proposals and run records on an orphan branch, `retrospective-proposals`, written only by
`proposals.py`. D6 rejected the configured issue tracker as the store because it "needs a host, accepts text from
anyone, and needs an adapter per tracker". This note tests that rejection against the repository.

**Recommendation.** Keep D6. The tracker can't be the store while #93 D16 holds, because a schedule may run no
tracker command, and the routine is meant to run on a schedule. It would also raise the likelihood of R3 and R9 (both stay Medium at the impact-2 cap), and it
would need a store for `none` anyway. The hybrid A19 already describes (the branch holds state and history; an
accepted proposal is filed as a tracker issue by a person) is the right split. §5's two refinements were adopted into A18–A20 on the spec branch (92dd012).

§7 looks at a different store: `graph-rag` over a git-backed adapter, with proposals as one record type in a wider
knowledge store for code. §8 replaces §7's recommendation with files first:
- adopt graph-rag's four useful ideas directly in plain files;
- give product concepts and decisions ids, with typed references in the prose and a linter (#150);
- keep graph-rag only as an optional query engine for later (Itzalive/graph-rag#1).

§8 also recommends that `proposals.py` write one file per change `seq`. That would amend A8 and A20, which is the
owner's call; D6's one file per proposal, holding its state, stays.

## Evidence used

- `skills/configure/schema.json`: `issue_tracker` is one of `github`, `gitlab`, `jira`, `linear`, `beads`, `none`,
  default `null`, "Read by executing-plans". `tracker_comments` defaults to `false` "so a repository that set
  `issue_tracker` for other skills gets no new comments".
- `skills/running-retrospectives/references/hosts.md`: the only tracker commands today are **count comments with a
  marker** and **post a comment** on an existing work item. `jira` and `linear` are "Not repository-scoped". `beads`
  posts nothing ("the note under `refs/notes/retrospectives` is the record"). Its first rule: "`pending` alone, the
  form a schedule runs, runs none of them (#93 D16)", and "No schedule pre-grants a command from this file".
- `docs/specs/2026-12-09-93-find-changes-without-retro.md` lines 102–105: D16, host and tracker commands run only
  when a person asks.
- `tests/scripts/test_retrospective_pending_contract.py`: 659 lines and 51 tests pin the code-host and tracker
  comment commands and their shared rules. About four of the tests are about trackers.
- `skills/running-retrospectives/scripts/changes.py` (448 lines) and `recording-runs/scripts/review-log.py` (572
  lines): the one-writer pattern A19 follows.
- `RISK.md`: `skills/configure/**` is High.
- This repository: public, with GitHub Issues on, no `.claude/resistance-engine.json` (so `issue_tracker` is unset
  here; AGENTS.md names GitHub Issues), and only GitHub's default labels.

## 1. Mapping states, history, D7 and A18 onto each tracker

| | `proposed` | `accepted` | `rejected` | `deferred` | `archived` | History | D7's counts at rejection |
|---|---|---|---|---|---|---|---|
| **github** | open + label `retro:proposed` | open + `retro:accepted`, or the issue itself becomes the work item | closed, `state_reason` `not_planned` + `retro:rejected` | open + `retro:deferred` | closed, `completed` | comments; label and close events in the timeline (with actor) | a comment or a body field |
| **gitlab** | open + scoped label `retro::proposed` (one scoped label at a time, a paid-tier feature; on Free a plain label with no exclusivity) | `retro::accepted` | closed + `retro::rejected` (no close reason) | `retro::deferred` | closed + `retro::archived` | notes; system notes for label changes | a note or a body field |
| **jira** | a status in the project's workflow | a status, or a link to the work item | a resolution such as Won't Do | a status | Done | comments; the changelog | a custom field or a comment |
| **linear** | a workflow state of type `triage`, or `backlog` plus a label | `started` | `canceled` | `backlog` plus a label (`backlog` alone can't tell it from `proposed`) | `completed` | comments; issue history | a comment |
| **beads** | open | in progress, or a dependency link to the work item | closed with a reason | open with a label or priority | closed | comments in git | a field in the issue |
| **none** | no store: see §2 | | | | | | |

What the mapping shows:

- **Five states don't fit any tracker's own model.** Each needs labels, or a workflow the routine must create or the
  owner must configure. Jira's statuses and resolutions and Linear's states are per project or team, so the mapping
  is configuration, not code. That means new keys: a Jira project key, a Linear team, label names. New keys go
  through `configure`, which is a High path (`RISK.md`). A11's "no new key" would no longer hold.
- **Creating an issue needs more than `hosts.md` has.** Today's tracker entries only comment on an existing work
  item. Jira and Linear aren't repository-scoped, so creating an issue needs a project or team that no key names.
- **History is not append-only.** Comments can be edited or deleted by their author and by maintainers. Label
  events are kept, but they are not a record the routine writes and checks. A18's "no entry is ever rewritten"
  can't be enforced. On the branch, `proposals.py` checks every move, and git keeps every version.
- **D7 needs structured data that is trusted.** The held-back rule compares a candidate's count of items with the
  count when the proposal was rejected, and the finish date of its newest item with the rejection date. In a tracker
  that count lives in issue text, which anyone who can comment or edit can change. A person, or injected text,
  could raise the stored count and keep a real repeat held back for good (R9). On the branch it is a front-matter
  field that only `proposals.py` writes.
- **A18 can't be enforced.** A18 lets only a person's `decide` move a proposal to `accepted`, `rejected` or
  `deferred`. In a tracker, anyone with triage rights can change a label or close an issue, and the routine
  typically uses the same token as the person. The routine would see a state it didn't check and couldn't tell who
  set it. On the branch the same gap exists for anyone with push access, but every move goes through one script
  that checks A18's table, and a hand edit shows in the diff.

## 2. `issue_tracker: none`, and unset

Unset is the default (`schema.json`, default `null`), and this repository leaves the key unset. With the key unset,
`executing-plans` uses the tracker AGENTS.md or CLAUDE.md names (GitHub here), while `hosts.md` runs nothing; `none`
runs nothing anywhere. With the tracker as the store, repositories with `none`, or unset where `hosts.md` decides,
have nowhere to keep proposals. The choices:

- **No retro of retros without a tracker.** That excludes the default setup, and `beads` too, unless it gets an
  adapter for creating and labelling issues that it doesn't have today.
- **A fallback store.** That is the data branch, so both stores get built: `proposals.py` and the adapters, with a
  migration path when a repository later sets `issue_tracker`.

So yes: the tracker option needs the data branch as a fallback, and the branch alone serves every value.

**beads** keeps its issues in git, so it comes closest to the branch. But it is a tool the user installs, with its
own format and sync behaviour. `hosts.md` gives it no write command today. Using it adds an external format
dependency for no gain over files that `proposals.py` owns.

## 3. Trust (R3, R7)

| | Data branch (D6) | Tracker |
|---|---|---|
| Who can write the text later runs read | people with push access to `origin` | GitHub and GitLab: anyone who can open or comment on an issue (in a public repository, any signed-in user); Jira and Linear: anyone in the site or workspace |
| Can the routine tell its own text from others' | yes: one writer, a known file shape, and git history | only by author checks per comment, per tracker |
| What a later run reads back | front matter checked by `proposals.py`, and bodies it wrote | issue bodies, comments and labels, any of which may be another person's |
| Schedules (#93 D16) | git only, so the schedule can write | every read and write is a `hosts.md` command, which a schedule may not run |

The tracker is worse on trust. With the branch, the text that later runs read back comes from push-access users and
`proposals.py`. With the tracker, it comes from the public. Raising D7's evidence would mean reading comments.
Today's rules forbid that: "never print a comment", and listings print only ids. Every read would need new count-only
filters, which no longer work once the routine needs the proposal's fields back. R3's likelihood rises from 2 to 3, giving 2 × 3, which
stays Medium under `assessing-risk`'s impact-2 cap. R7 is already High, but the injected text would no longer need push access, so it has more
ways in.

Both stores are public in a public repository, so R1's exposure is the same. A tracker in another system (Jira,
Linear) also sends neutral-label `skill-feedback` text to a place with a different audience, so R5 has to be
checked per tracker.

## 4. Cost

| | `proposals.py` (A19) | Tracker store |
|---|---|---|
| Code | one script: `fetch`, `add`, `decide`, `list`, `push`, an `INDEX.md` generator, A18's table, merge-and-retry. About the size of `changes.py` (448 lines) | per tracker (4 with an API, plus beads): create, set state, comment, list by label with paging, read state and the D7 fields. Each needs credentials, a JSON body and a full-page guard, as `hosts.md` writes them today. **Plus `proposals.py` for `none`** |
| Config | none (A11) | label, project or team keys per tracker, so `configure` changes (High), plus a migration when the key changes |
| Tests | unit tests on a temporary git repository, in the style of `test_retrospective_changes.py` (885 lines) | contract tests per command per tracker, in the style of `test_retrospective_pending_contract.py`: about four tests per command per tracker, for five commands and four trackers (about 80 tests), against today's handful of tracker tests. None of it runs against a real tracker |
| Schedules | work | need D16 reversed for tracker writes: a High agent-actions decision |

As a rough estimate, the tracker store costs three to four times the code and tests of `proposals.py`, and it still
contains `proposals.py`.

## 5. Hybrid: is there a better split?

The split A19 already describes is the right one: the branch is the source of truth for state, history and D7's
counts. When a person runs `decide <id> accepted`, the proposal is filed as a tracker issue and its id recorded. It
uses one new `hosts.md` write command per tracker, run only by a person, which D16 allows.

Two refinements, since adopted into A18–A20 on the spec branch (92dd012):

1. **Archiving runs only when a person asks.** A18 has the routine move an `accepted` proposal to `archived` "when
   its work item is closed". Finding that out means a tracker read, which a schedule may not run (D16). Either
   `proposals.py` gets a person-run command (for example `sync`) that reads only the issue's open or closed state
   through a count-style filter, or a person archives with `decide <id> archived`. A scheduled run should list
   accepted proposals whose state it can't check, and not read the tracker.
2. **Tracker text never comes back.** Apart from the issue id `decide` records and the issue's open or closed state
   from refinement 1, nothing is read back from the tracker into a proposal. Discussion on the filed issue stays
   there. D7's counts and every state stay on the branch.

**Rejected splits:**
- Decisions taken in the tracker (a label meaning "reject") and synced to the branch. That puts the trust problem
  in §3 back into the state field, and A18's "only a person" with it.
- A tracker "inbox" issue per run, listing new proposals. It is easy to see, but it is a write from a schedule
  (D16), and it duplicates `INDEX.md`.

**What the tracker does better.** The tracker serialises writes on its server, so R10 (a lost `decide`) mostly goes
away. The owner also gets notifications and a familiar interface. The branch's answer to R10 is A20's
merge-and-retry and A13's test. Its answer to visibility is `INDEX.md`, plus the issue filed on acceptance. One check,
also adopted (92dd012): a ruleset that restricts branch creation on `origin` would refuse the first push of
`retrospective-proposals`. The run reports that and doesn't retry.

## 6. Recommendation, and the risks that would change class

**Keep D6, with the hybrid in A19 and the two refinements in §5.**

If the tracker were the store instead:

| Risk | Under D6 | Tracker store | Why |
|---|---|---|---|
| R3 injected text steers a proposal | Medium (2×2) | Medium (2×3, at the impact-2 cap) | Anyone who can comment writes text later runs must read for D7 and state |
| R9 a rejected proposal wrongly held back | Medium (2×2) | Medium (2×3, at the impact-2 cap) | D7's stored counts are in issue text others can edit |
| R10 a `decide` lost to a concurrent write | High until A13's test | High until a test proves the tracker adapter loses no write (the data-integrity floor); the tracker serialises writes, so the test is easier to pass | The tracker serialises writes |
| R1 published from an unwatched schedule | High (accepted, D6) | High, and it needs D16 reversed | Every scheduled write is a tracker command |
| R7 run text becomes a standing instruction | High | High, with more ways in | The text no longer needs push access |
| New: tracker adapters and their configuration | none | **High** | `configure/**` is High, and the per-tracker workflow mapping is an external contract with no live test |
| New: no store with `issue_tracker` `none` or unset | none | **High** for those repositories | They need the branch anyway, so there are two stores to keep in step |

Under D6 nothing changes class. R3 and R9 stay Medium either way, but the tracker raises their likelihood. The two
refinements, now in A18–A20 (92dd012), removed a D16 conflict in A18's archive move.

## 7. Addendum: proposals as one record type in a git-backed graph-rag store

> **Replaced by §8.** The JSON-layout git adapter described below is not the direction taken: §8 adopts graph-rag's
> ideas in plain files, and Itzalive/graph-rag#1's R1 is now a read-only markdown index, not a JSON git store. The
> rest of §7 is kept as the record of the option.

The owner asked whether `graph-rag` could be the store instead, wrapped differently, with proposals as one record type
in a wider knowledge store for code. The owner confirmed on 2026-12-11 that storing a code knowledge store in git is
acceptable. This section takes that as given. Adopting the store at all means revisiting D8, which is the owner's call;
this section only says what it would take and how to get there without a migration.

### What graph-rag gives

`graph-rag` is the owner's public memory library (`Itzalive/graph-rag`). This section reads version 0.8.0, commit
`0040747`, which is the tip of a feature branch: `main` is still at 0.3.0. The library is about 1,850 lines of Python
with 241 tests.

- **Records.** `FactRecord` has an id, a body, a `kind`, `topics`, `about` and `mentions` (entity ids), `seq`,
  validity dates, `holder`, `situation` and `extras`.
- **The record of changes.** `RecordedFactBackend.write_change` appends `FactChange` entries. Each holds `seq`,
  `kind`, `at`, `source` (a `ChangeSource(kind, actor, ref)`), `reason`, `op_id`, `approved_by`, and an `after`
  snapshot of the record. Entities get their own `EntityChange` history.
- **Concurrency and retries.** A write that takes a `seq` someone else already took raises `StaleWriteError`, and
  nothing is written. An `op-<op_id>` marker makes a repeated request a no-op. Write checks run before anything is
  stored.
- **Reads.** `by_kind`, `situational`, `topic_counts`, `history`, entity lookup by alias, and vector search.
- **Adapters.** Two recorded backends: Cosmos, and an in-memory adapter that does exact cosine search in Python. A
  SQLite fact store (`adapters/sqlite.py`) has no change records. There is no git adapter.

### The record types a code knowledge store would hold

| Record (`kind`) | Today, or planned | Entities it links (`about`) | Where its fields go |
|---|---|---|---|
| `proposal` | #132 | work items, changes | its state in `extras`; each `decide` is a `FactChange`, and its `source.actor` says whether a person or the routine moved it |
| `run` (a retro-of-retros run record) | #132 (A8) | the changes it covered | `extras` holds the window counts |
| `lens-gap` | #149, from #80's blocks | work items, the lens | the question is the body; the lens is a topic |
| `rule` (A17's five fields) | #132 (A17) | the items it came from | scope, verified-by and owner in `extras`; `holder` is the owner |
| `decision` | #45, A21 | the decisions it builds on, the items that cite it | #45's "a parent decision" fits `about` and the entity graph |
| `retrospective` (#93's per-change note) | stays a git note | the change | not moved: the notes are #93's record, and this store would only index them |

Work items, changes, lenses and skills become entities, with their ids as aliases. Counting distinct work items for a
repeat (A6) or for D7 becomes an entity count, not text matching.

### The git adapter

The wrapper is a `GitFactBackend` that implements `RecordedFactBackend` over files on one orphan branch. That branch
generalises `retrospective-proposals` into something like `knowledge`. Its layout follows graph-rag's stored forms:

```
records/<id>.json            fact_state(record)
changes/<id>/<seq>.json      change_to_state(change)   one file per seq, created, never edited
ops/<op_id>.json             the op marker and the seq it left
entities/<id>.json           the entity
entity_changes/<id>/<seq>.json
INDEX.md                     generated, for people
```

- **Writes** are one commit per `write_change`, made in a temporary worktree, as A19 already plans.
- **Reads** load the files into the existing `InMemoryFactBackend`, which graph-rag documents as for tests and evals,
  and run its queries. So `by_kind`, `situational`,
  `history` and the entity lookups don't need writing again, and neither does exact vector search if vectors are ever
  stored.
- **Concurrency is better than A20's design.** Under A20, a proposal's whole history lives in one file. Two clones
  that each `decide` the same proposal edit the same file, and the merge has to reconcile them. A20 says a merge
  conflicts only in `INDEX.md`, but two `decide`s on the same proposal also conflict in `proposals/<id>.md`. With one
  file per `seq`, both clones create `changes/<id>/3.json`. The second push is refused as a non-fast-forward. The
  fetch and merge then hit an add/add conflict on that path when the two files differ (identical content merges
  cleanly, which is harmless), and the adapter maps that to `StaleWriteError`: re-read and decide again. R10's silent loss becomes a
  conflict the person sees. Different proposals never touch the same files.
- **Trust** is as D6 has it: only people with push access and the adapter write the branch, so §3's comparison with
  a tracker still holds.
- **Size.** The adapter is the file mapping and the commit and push logic, on top of reads that already exist: a few
  hundred lines. It is tested against the same protocol contract tests the Cosmos and in-memory adapters already pass.

### What graph-rag would need first

- **Importable with no dependencies.** `graph_rag/__init__.py` imports `config.py`, which imports `python-dotenv`,
  and `azure-cosmos` is a required dependency. resistance-engine's scripts use only the standard library and install
  nothing: `pyproject.toml` has `dependencies = []`. graph-rag would need a lazy config import and `azure-cosmos` as
  an optional extra (`graph-rag[cosmos]`). Then the plugin could vendor it or run it with `uv run --with`. Both
  projects need Python 3.12 or later, so there is no conflict there.
- **A released version on `main`.** Consumers would pin a tag, not the tip of a feature branch.
- **A status for records.** `proposed`, `accepted` and the other states are workflow, not validity. They can live in
  `extras`, but a small generic `status` field, with its transitions written as `FactChange`s, would let `by_kind`
  filter on it.
- **Vectors stay optional.** Retrieval for proposals, rules and decisions can start with `by_kind`, topics and the
  entity graph. Embeddings need a model provider and add cost on every write, so they are a later choice.

### Recommendation for graph-rag (replaced by §8)

- **For #132 as D8 stands:** build `proposals.py` with the git adapter's layout and field names, one file per change
  `seq` included. That costs nothing extra and fixes R10 better than one history file per proposal does. `decide`
  refuses a move when the `seq` it read has been taken, and `op_id` makes a retried `decide` safe.
- **If D8 is revisited:** use graph-rag with a `GitFactBackend` and a `knowledge` branch, with proposals as one
  record type, and lens gaps (#149), rules (A17) and decision records (#45, A21) after it. `proposals.py` then
  becomes a thin command line over graph-rag, and the branch's files need no migration because they are already in
  graph-rag's stored form.

How the risks would change under the git-backed graph-rag store:

| Risk | Under D6 | Git-backed graph-rag |
|---|---|---|
| R10 a `decide` lost to a concurrent write | High until A13's test | High until A13's test, as under D6 (the data-integrity floor); a per-`seq` add/add conflict makes the race visible, and the test then closes it (the same holds if `proposals.py` adopts the layout) |
| R1 published from an unwatched schedule | High (accepted) | the same, since the branch is still public in a public repository |
| R3, R7 text from runs | Medium, High | the same, since the writers are the same |
| New: a runtime dependency on graph-rag | none | **High** until graph-rag imports with no dependencies and is pinned to a release; then Medium |
| New: one store for several record types | none | **Medium**: a change to graph-rag's stored form affects every record type, so its contract tests become a gate for this plugin too |

## 8. Files first: graph-rag's ideas without graph-rag

§8 replaces §7's recommendation. It records the owner's discussion of 2026-12-11: whether graph-rag's code or only
its ideas are worth having, and where the investment is best placed even if every graph-rag requirement were done.

### What of graph-rag is useful here

| Part of graph-rag 0.8.0 | Lines | Code reused | Idea reused | The files version |
|---|---|---|---|---|
| `facts.py`: typed records | 379 | no | yes | front matter: `id`, `kind`, `status`, `about` |
| `record.py`: change records, `seq`, `StaleWriteError`, `op_id` | 248 | no | yes, for proposals | git commits carry the actor, reason and diff; one file per change `seq`, or the `seq` read checked before a write, catches races (R10); content-hash ids make retries safe |
| `entities.py`: aliases, identifiers, merges | 135 | no | yes, the most useful | concept files with `aliases` and `merged_into`, and one resolver |
| `in_memory_facts.py`: queries | 227 | no | no | a short walk over parsed files |
| `cosmos.py`, `sqlite.py`, `in_memory.py`, `contracts.py`, clock, events, config, CLI; and vectors, validity, holders and situations inside the modules above | ~850 | no | no | — |

### Relationships, and "everything about persona X"

graph-rag's real advantage for relationships is identity: aliases and merges, so that repeats count distinct work
items. The logs already hold `item_id`s such as `23-24`, `47-step10-B1` to `B1d`, and `116`, which was absorbed into
`132`. Its advantage for retrieval is precision: following links instead of grepping.

Following links finds what grep can't. A finding on a work item that implements a capability serving persona X never
mentions X, but a walk over the links reaches it.

0.8.0 has no typed links between records, no query by entity and no walk. The files design gets all three from
declared references:
- concept files with ids (`docs/concepts/<type>/<slug>.md`);
- global ids for decisions and assumptions (`132/D6`);
- repo-root links in the prose;
- a linter that fails on dangling, mistyped or merged references and warns on bare aliases;
- a generated backlink index and a breadth-first walk that prints the paths.

This is #150.

### Even if every graph-rag requirement were done

Files still win, for three reasons:
- **The truth stays reviewed markdown.** A graph-rag store would hold a second copy, or graph-rag would only index the
  markdown. In the second case its write machinery goes unused, and what remains is a short walk.
- **The parts that matter aren't in graph-rag.** The convention, the linter and the skills that write references
  are needed in both designs.
- **Its costs remain:** a dependency in a plugin that uses only the standard library, version coupling between two
  repositories, and a library shaped by its other users.

graph-rag earns its place only when one of these fires:

| Need | Trigger |
|---|---|
| Semantic matching (D7's "same kind", A17's repeats) | the tokens a run reads to mine findings pass a set budget; log the count in the run record |
| Several repositories feeding one store | a second repository sends proposals or field reports regularly |
| Scale | about 10,000 or more records |

Then its work belongs in a read-only adapter that indexes the markdown, plus the relationship reads and vectors, not
in a JSON store. Itzalive/graph-rag#1 now says that.

### Where the investment goes, in order

1. **The convention and the linter** (#150), with the backlink index and the walk. These are the lasting assets.
2. **The writing skills, one change each:** `specifying-epics` (persona and capability ids), the spec and plan
   templates (concept references and global decision ids, covering #45), and `review-log.py` with the retro summary
   block (references validated, `items` resolved through merges, which fixes A6's count).
3. **`proposals.py`, with graph-rag's ideas:**
   - one file per change `seq`;
   - a `seq` check before each write;
   - content-hash ids;
   - the actor and reason on every move;
   - references to ids on the default branch, checked by the linter.
4. **graph-rag, only when a trigger fires.**

D6–D8 stand: nothing here builds a general store. #150 is a convention and a linter over the documents that already
exist.
