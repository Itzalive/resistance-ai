# The issue tracker as the proposals store: an option D6 rejected (#132)

Date: 2026-12-11. Scope: a design exploration for #132's retro of retros. It changes no decision in
`docs/specs/2026-12-11-132-retro-of-retros.md` (D1–D8 stand) and builds nothing.

**The question.** D6 keeps proposals and run records on an orphan branch, `retrospective-proposals`, written only by
`proposals.py`. D6 rejected the configured issue tracker as the store because it "needs a host, accepts text from
anyone, and needs an adapter per tracker". This note tests that rejection against the repository.

**Recommendation.** Keep D6. The tracker can't be the store while #93 D16 holds, because a schedule may run no
tracker command, and the routine is meant to run on a schedule. It would also move R3 from Medium to High, and it
would need a store for `none` anyway. The hybrid A19 already describes (the branch holds state and history; an
accepted proposal is filed as a tracker issue by a person) is the right split. Two refinements follow in §5.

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
- `tests/scripts/test_retrospective_pending_contract.py`: 659 lines and 51 tests pin those two commands per tracker
  and the code-host listings.
- `skills/running-retrospectives/scripts/changes.py` (448 lines) and `recording-runs/scripts/review-log.py` (572
  lines): the one-writer pattern A19 follows.
- `RISK.md`: `skills/configure/**` is High.
- This repository: public, with GitHub Issues on, no `.claude/resistance-engine.json` (so `issue_tracker` is unset
  here; AGENTS.md names GitHub Issues), and only GitHub's default labels.

## 1. Mapping states, history, D7 and A18 onto each tracker

| | `proposed` | `accepted` | `rejected` | `deferred` | `archived` | History | D7's counts at rejection |
|---|---|---|---|---|---|---|---|
| **github** | open + label `retro:proposed` | open + `retro:accepted`, or the issue itself becomes the work item | closed, `state_reason` `not_planned` + `retro:rejected` | open + `retro:deferred` | closed, `completed` | comments; label and close events in the timeline (with actor) | a comment or a body field |
| **gitlab** | open + scoped label `retro::proposed` (one scoped label at a time) | `retro::accepted` | closed + `retro::rejected` (no close reason) | `retro::deferred` | closed + `retro::archived` | notes; system notes for label changes | a note or a body field |
| **jira** | a status in the project's workflow | a status, or a link to the work item | a resolution such as Won't Do | a status | Done | comments; the changelog | a custom field or a comment |
| **linear** | a workflow state of type `triage` or `backlog` | `started` | `canceled` | `backlog` | `completed` | comments; issue history | a comment |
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

`none` and unset are the defaults (`schema.json`, default `null`), and this repository leaves the key unset. With
the tracker as the store, those repositories have nowhere to keep proposals. The choices:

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
filters, which no longer work once the routine needs the proposal's fields back. R3's likelihood rises from 2 to 3,
which makes it High. R7 is already High, but the injected text would no longer need push access, so it has more
ways in.

Both stores are public in a public repository, so R1's exposure is the same. A tracker in another system (Jira,
Linear) also sends neutral-label `skill-feedback` text to a place with a different audience, so R5 has to be
checked per tracker.

## 4. Cost

| | `proposals.py` (A19) | Tracker store |
|---|---|---|
| Code | one script: `fetch`, `add`, `decide`, `list`, `push`, an `INDEX.md` generator, A18's table, merge-and-retry. About the size of `changes.py` (448 lines) | per tracker (4 with an API, plus beads): create, set state, comment, list by label with paging, read state and the D7 fields. Each needs credentials, a JSON body and a full-page guard, as `hosts.md` writes them today. **Plus `proposals.py` for `none`** |
| Config | none (A11) | label, project or team keys per tracker, so `configure` changes (High), plus a migration when the key changes |
| Tests | unit tests on a temporary git repository, in the style of `test_retrospective_changes.py` (885 lines) | contract tests per command per tracker, in the style of `test_retrospective_pending_contract.py` (659 lines for two commands per tracker): roughly two to three times that size. None of it runs against a real tracker |
| Schedules | work | need D16 reversed for tracker writes: a High agent-actions decision |

As a rough estimate, the tracker store costs three to four times the code and tests of `proposals.py`, and it still
contains `proposals.py`.

## 5. Hybrid: is there a better split?

The split A19 already describes is the right one: the branch is the source of truth for state, history and D7's
counts. When a person runs `decide <id> accepted`, the proposal is filed as a tracker issue and its id recorded. It
uses one new `hosts.md` write command per tracker, run only by a person, which D16 allows.

Two refinements, offered for the spec body, not as changes to the surface:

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
merge-and-retry and A13's test. Its answer to visibility is `INDEX.md`, plus the issue filed on acceptance. One check
for the spec body: a ruleset that restricts branch creation on `origin` would refuse the first push of
`retrospective-proposals`. The run should report that, not retry.

## 6. Recommendation, and the risks that would change class

**Keep D6, with the hybrid in A19 and the two refinements in §5.**

If the tracker were the store instead:

| Risk | Under D6 | Tracker store | Why |
|---|---|---|---|
| R3 injected text steers a proposal | Medium (2×2) | **High** (3×2) | Anyone who can comment writes text later runs must read for D7 and state |
| R9 a rejected proposal wrongly held back | Medium | **High** | D7's stored counts are in issue text others can edit |
| R10 a `decide` lost to a concurrent write | High until A13's test | **Low to Medium** | The tracker serialises writes |
| R1 published from an unwatched schedule | High (accepted, D6) | High, and it needs D16 reversed | Every scheduled write is a tracker command |
| R7 run text becomes a standing instruction | High | High, with more ways in | The text no longer needs push access |
| New: tracker adapters and their configuration | none | **High** | `configure/**` is High, and the per-tracker workflow mapping is an external contract with no live test |
| New: no store with `issue_tracker` `none` or unset | none | **High** for those repositories | They need the branch anyway, so there are two stores to keep in step |

Under D6 nothing changes class. The two refinements remove a D16 conflict in A18's archive move that the spec body
would otherwise have to resolve.
