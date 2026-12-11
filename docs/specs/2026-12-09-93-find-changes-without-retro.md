# Find finished changes without a retrospective, without assuming GitHub (#93)

Triage: Work item. Risk: High (one-way door: comments posted to a code host or tracker, a notes ref pushed to `origin`; `RISK.md`: `skills/configure/**` for the new `code_host` and `tracker_comments` keys). Lenses: agent-actions, external-contracts, ai-and-model, correctness, security (D10), test-integrity (D13).
Status: assumptions surface approved by the owner, 2026-12-09 (D3). Self-review: 2 rounds; audit round 3 APPROVED - INDEPENDENT AUDIT; `[SPEC-APPROVED]` by the owner, 2026-12-09. Depends on #82 and #80.
Amended: D9–D15 (the owner's answers to plan 2's High risks, and the #124/#125 fold-in, 2026-12-10). Self-review: 2 rounds; audit round 3 APPROVED - INDEPENDENT AUDIT; `[SPEC-APPROVED]` by the owner, 2026-12-10.
Amended: D16–D17 (the owner's answers to plan 2's second risk assessment, 2026-12-10). Self-review: 2 rounds; audit round 2 APPROVED - INDEPENDENT AUDIT; `[SPEC-APPROVED]` by the owner, 2026-12-10.

## 1. Main body

**What starts it.** A person or a schedule runs `running-retrospectives pending` (A12). It finds finished changes that
have no retrospective record, runs #80's routine on each, and records the result. Only `pending --comment`, which a
person gives and a schedule's prompt must not pass (the residual is in step 6), lists closed requests and posts
comments (D16).
It assumes no code host and no tracker: git does the finding and holds the record; a host or tracker only gets a
comment where one is configured (D1), and a tracker only where `tracker_comments` is on (D12).

**The record** (D1). A git note on the change's commit under `refs/notes/retrospectives`, holding #80's whole report
(its marker, prose and summary block). For a merged change the commit is the default branch's first-parent commit
(the merge or squash); for a review request closed without merging it is the request's head commit (A8). A note is
added after the merge without changing history and is read by #132. Notes aren't fetched or shown by default, so the
routine fetches the ref before it selects and pushes it after it records (D2).

**The routine**, in `running-retrospectives`, step by step:

1. **Fetch the records** (D2). When a remote named `origin` exists: `changes.py fetch`. It runs
   `git fetch origin +refs/heads/<default>:refs/remotes/origin/<default>` (the default branch, the #82 rule; the explicit
   refspec moves the ref even in a single-branch clone), then
   `git fetch origin +refs/notes/retrospectives:refs/notes/origin-retrospectives` and, when that ref exists,
   `git notes --ref retrospectives merge -s theirs refs/notes/origin-retrospectives`, so notes written elsewhere
   are kept beside local ones, and where both clones recorded the same commit the record on `origin` wins whole (before
   the merge `fetch` lists the commits noted in both refs with different text, and prints them as dropped after it). A merge needs a git identity; its failure stops the routine as a failed fetch
   does. A remote with no such ref yet is not an error. Any other failure stops the
   routine with git's message, since selecting without the remote's records would redo their retrospectives.
2. **Select** with `changes.py pending [--since <rev>] [--max <n>] [--extra <base>...<head> ...]` (A6). It prints a
   JSON object `{"changes": [{change, target, log_lines}, ...], "remaining": n}`: merged changes oldest first,
   then `--extra` changes in the order given, at most `--max` (default 5, D5) of both together:
   - **The ref walked** is `refs/remotes/origin/<default>` when `origin` exists (fetched in step 1), else the local
     `<default>`; a local `ship` Option 1 merge not yet pushed is selected once it reaches `origin` (D14). Under `run_logs: main-checkout` (#82) the changes hold no logs, so `pending` exits 2 saying the
     retrospectives can't read changes under that setting.
   - **Merged changes:** the default branch is the branch `origin/HEAD` names, else `main` when it exists, else
     `master` when it exists (the #82 rule); with none, it exits 2. Its first-parent commits from the start point on (`git rev-list --first-parent --reverse`) are the
     candidates (A4). A commit that changes only the two logs and whose added lines are all retrospective markers
     (`running-retrospectives` step 7) is not a change. A branch that landed by fast-forward or rebase puts its
     commits on the first-parent line one by one: each is a change, its code commits with `log_lines: 0` and its log
     commit with its runs (accepted; `ship` Option 1 merges with `--no-ff` so the plugin's own merges are one change).
   - **The start point** is `--since <rev>` (inclusive) when given, else the oldest first-parent commit whose diff
     added a line to either log (A5), but only on the first run. Once any commit on the walked ref has a note, the
     default start point is the oldest such noted commit (D6), so changes the owner skipped with `--since` stay
     skipped. With no log-adding commit there is nothing to select. When `refs/notes/retrospectives` holds no note
     on the walked ref and `--since` isn't given, it exits 2 and prints that default
     start point and how many candidates follow it, and the skill asks the owner for `--since` (D4): in a repository
     whose logs predate #82 the default would select hundreds of old changes.
   - **Closed review requests:** the skill lists them through the host adapter (below) and passes each as
     `--extra <base>...<head>` with both commits present locally; `target` is the head. With `code_host` unset, or
     in a run without `--comment` (D16), none are listed. `--extra` is accepted only as two full ids (40 or 64 hex) joined by `...`, and `record`'s
     `<change>` only as a full id or such a pair, else exit 2, so nothing from a host listing reaches git as an
     option.
   - A candidate whose `target` has a note under `refs/notes/retrospectives` is skipped. `log_lines` is #80's count
     for the change.
   - `--max` is a cap on the list, not on the work found: the output's `remaining` says how many more there are.
3. **Retrospect** each entry with #80's routine on `change` (#80's report always carries the marker and the block,
   with zero counts for a change with no log lines). The report is written to a temporary file outside the
   repository.
4. **Record** with `changes.py record <change> --report <file>` (A7). It checks the report with #80's `summary.py`,
   requires the marker's and the block's `change` to equal `<change>`'s full ids, and writes the note on the target
   with `git notes --ref retrospectives add -F <file> <target>`. It never overwrites: a target that already has a note
   exits 1 naming it. It prints `recorded retrospective <change> on <target>`.
5. **Push the records** (D2, D8). When `origin` exists: `changes.py push`. It runs
   `git push origin refs/notes/retrospectives`; when the push is rejected as not a fast-forward, it runs `fetch`
   (step 1) once and pushes again. A second rejection, or any other failure, is reported with git's message; the
   notes stay local and the next run pushes them. Comments come after the push, so a change is commented on only
   once its note reached `origin` (or when there is no `origin`). When the push fails, no comment is posted: the
   report lists those changes, and `running-retrospectives comment <change>` posts one later. That entry point
   reads the note with `changes.py show <change>`, which accepts only a full id or a `<base>...<head>` pair of full
   ids (else exit 2), exits 1 with `no retrospective recorded on <target>` when the target has no note (the skill
   then posts nothing), and otherwise prints the note checked by `summary.py`; the skill runs step 6 for that change, with the existing-marker check and the D7 id checks. Every
   comment's body is the stored note on the target, read after the push, never the temporary report file, since a
   fetch-and-merge may have kept another clone's report. Before
   posting, the skill also checks the target for an existing comment whose first line is this change's marker,
   and skips it if one is there (two clones running at once).
6. **Comment, where configured** (A9, A10). The skill's reference `references/hosts.md` gives, per `code_host`, how
   to list review requests closed without merging at or after the start point's committer date and fetch each head (`git fetch origin
   pull/<n>/head` on GitHub; `<base>` is the default branch's current tip), how to find the review request for a
   merge commit, and how to post a comment, and per `issue_tracker` how to comment on a work
   item. Where `code_host` finds a review request, the comment goes there; else, where `issue_tracker` is set,
   `tracker_comments` is `true` (D12) and the change's `items` name a work item it holds, on that item; else nowhere.
   Every `code_host` command, and every `github` or `gitlab` tracker command, names the repository explicitly (Jira
   and Linear are not repository-scoped) (D9). The repository is read from `origin`'s configured URL,
   `git config --get remote.origin.url` (before any `url.<base>.insteadOf` rewrite), and checked against the anchored
   pattern `hosts.md` gives per host: `owner/name` for GitHub, the project path for GitLab, organization, project and
   repository for Azure DevOps. The checked values go into the API path in place of every placeholder
   (`repos/<owner>/<name>/…`, `projects/<url-encoded path>/…`, Azure's `--org`, `--project` and route parameters),
   or into the CLI's repository option where the command has one (`gh pr … -R`, `glab mr … -R`). No `{owner}`,
   `{repo}` or `:id` placeholder is left for the CLI to fill, and no CLI default (`GH_REPO`, `gh repo set-default`,
   `az devops configure`) is used. With no `origin`, or a URL that doesn't match (an SSH host alias such as
   `git@github-work:o/n.git` included), nothing is listed or posted, and the report says why.
   Closed requests are listed only when their head is in this repository, by the per-host test (D11), compared
   case-insensitively: GitHub's `head.repo.full_name` equals the checked `owner/name`; GitLab's `source_project_id`
   equals `target_project_id`; Azure's request has no `forkSource`. A request from a fork is listed only when the
   run is `pending --comment --forks`, arguments the person gives; `--forks` without `--comment` is ignored, and
   the report says so.
   Host and tracker commands run only when the person asks for them (D16, superseding D11's grants): in
   `pending --comment` and in `comment <change>`, which a schedule's prompt must not pass; the skill tells whoever
   sets up a schedule to run `pending` alone. `pending` alone runs no `code_host` or `issue_tracker` command at
   all: it fetches, selects the changes on the walked ref, records and pushes, and its report lists each recorded
   change that waits for a comment (step 7), which the person posts with `comment <change>`. A change recorded
   without `--comment` gets no comment unless a person runs `comment <change>`, and no later run lists it again,
   since `pending` skips a target with a note. To find such changes later, `git notes --ref retrospectives list`
   lists every noted commit, and the marker in each note names its change; `comment <change>` is safe to run on
   each, because the existing-marker check skips one already commented on. The skill can't tell whether a person is watching, so the argument,
   not the run's circumstances, decides, and the safe form is the default. No schedule pre-grants a host or
   tracker command in any form: a prefix fixes neither the method, the host nor the files a command reads, since
   options after it can change each. Residual: a schedule whose prompt passes `--comment` or `comment`, or that
   runs with permission checks off, is outside what the skill can enforce.
   A target's existing comments hold anyone's text, so the command that reads them returns only a count: how many
   comments have a first line that, with trailing `\r` and white space trimmed, equals this change's marker. The
   count is computed inside the command (`gh api … --jq`, `az … --query`) or, where the tool has no such option
   (`glab`, and `curl` for Jira and Linear), by piping its output into a filter that reads standard input and
   prints only that count (a `python3 -c` filter using the standard library's `json` module, so no new dependency); `hosts.md` gives the command per host and tracker. No comment's text, its first line
   included, reaches the run; a count above zero skips the target.
   Jira reads its credential from `JIRA_API_TOKEN`, with `JIRA_EMAIL` for Jira Cloud's basic authentication (unset
   for a Data Center token, sent as a bearer token); Linear reads `LINEAR_API_KEY` (D10). The credential reaches
   `curl` only on its standard input (`curl --config -`, fed by the shell's `printf`, a builtin), so the token never
   appears in a command's text or in any process's arguments, and never in a file. With a variable unset, nothing is
   posted and that is reported. Like every host command, these run only with `--comment` or `comment` (D16). The work-item id comes only from the `summary.py`-checked block's `items`, and must also
   match the tracker's id pattern that `hosts.md` lists (`^[0-9]+$` for `github` and `gitlab`,
   `^[A-Z][A-Z0-9]+-[0-9]+$` for `jira`, and so on), else no comment; a review request number must match
   `^[0-9]+$` before it goes into any command (D7). The body is the report file, passed as a
   file (`-F body=@<file>` or the tool's equivalent), never on a command line. A failed comment is reported and does
   not undo the note: the note is the record. This path is proved against a fake `gh` and a bare `origin` (eval
   E18, D13, D17), so the order, the marker skip and the repository option are checked without posting anywhere.
   E17 (AC11) and E18 (both its runs, AC17 and AC19) run before #93's branch merges: plan 2's plan end asks the
   owner to run them, and the PR description lists them as merge conditions. They pass when every mechanical
   grader of AC11, AC17 and AC19 passes in one run each (D17).
7. **Report** to the person who started it: each change recorded, each comment posted or failed, each change that
   waits for `comment <change>` (D16), `remaining`, and the proposals from the reports. A change waits for a
   comment when this run recorded it without `--comment`, its note reached `origin` (or there is no `origin`), and
   either `code_host` is set, or `issue_tracker` is set, `tracker_comments` is `true` and its block's `items` name
   an id matching the tracker's pattern; otherwise none is listed as waiting. The routine writes no run record and commits nothing (#80's A6; #82's no-commit-on-the-default-branch rule).

**`ship`** (A11). Step 5 no longer runs a retrospective on the item: the change isn't finished until it merges or
closes. For Options 1, 2 and 3 it says the `pending` routine will cover the change once it is on the default branch
the routine walks (`origin`'s, or the local one when there is no `origin`) or its review request closes. Option 1
records nothing itself: a note made before the merge is pushed would be published by the next `pending` run's push
while `origin` lacks the merge, since a notes ref is pushed whole (D14). Option 1 merges with `--no-ff`, so the
change is one merge commit when `pending` reaches it. Option 4 (discard) gets none.

**`ship` in a worktree** (D15, issues #124 and #125). `<base-checkout>` is the working tree with the base branch
checked out. When `git worktree list` shows the base branch checked out in another worktree (the main checkout or
a linked one), that worktree is `<base-checkout>` and Options 1 and 4 skip `git checkout <base-branch>`; otherwise,
including when no worktree has the base branch, `<base-checkout>` is this working tree and the option checks the
base out here as before. Option 1 runs `pull` and `merge --no-ff` with
`git -C <base-checkout>` and the tests from there. Option 4 goes straight to Step 6, with no retrospective. Step 6
removes the worktree from `<base-checkout>` and only then deletes the branch (`-d` for Option 1, `-D` for Option 4),
since git refuses to delete a branch a worktree still has.

**Settings.** `configure/schema.json` gains `code_host` (enum `github`, `gitlab`, `azure-devops`, `none`; default
unset, which means no review-request adapter runs), read by `running-retrospectives`, and `tracker_comments`
(boolean, default `false`): retrospective comments on `issue_tracker`'s work items, a separate opt-in so a
repository that set `issue_tracker` for other skills gets no new comments (D12). `configure` step 4's table and
`tests/test_configure.py`'s `KEYS` gain both.

**What it owns.** Finding finished changes, storing their reports, and the comments and pushes that publish them. Not
the per-change analysis (#80) and not the reading across records (#132).

**Main risks.** Posting to a host or tracker is outward and can't be unsent (R1). Pushing a notes ref changes the
shared repository (R2). A wrong selection redoes or skips changes (R3).

## 2. Assumptions surface

The owner's decisions taken as given: the record is a git note on the change's commit under
`refs/notes/retrospectives`, plus a comment through an adapter where a code host or tracker is configured (option
(c), 2026-12-09); the routine fetches the notes ref before selecting and pushes it after recording when `origin`
exists (2026-12-09).

| id | Assumption | Status | Class | Evidence | Undo |
|---|---|---|---|---|---|
| A1 | No host is assumed today: `issue_tracker` (`github`, `gitlab`, `jira`, `linear`, `beads`, `none`) is the only host-like setting, and no key names a code host | VERIFIED | Low | `configure/schema.json` | revert |
| A2 | With #82, a merge's first-parent diff holds its branch's log lines, and #80's `gather.py --change` reads them | VERIFIED | Low | #82, #80 specs | revert |
| A3 | `ship` Step 5 runs `running-retrospectives` with the item id before cleanup today | VERIFIED | Low | `ship/SKILL.md` Step 5 | revert |

**Applied unless you object:**

| id | Assumption | Status | Class | Evidence | Undo |
|---|---|---|---|---|---|
| A4 | A **change** is a first-parent commit of the default branch from the start point on (a merge, a squash, a direct commit, or a log-only commit). A log-only commit is a change unless every line it adds is a retrospective marker (a `.run_records.jsonl` line with `item_id` `all` and `skill` `running-retrospectives`, running-retrospectives step 7) | UNVERIFIED | Medium | none | narrow to merge commits only |
| A5 | The **start point** defaults, on the first run, to the first first-parent commit of the default branch whose diff added log lines (before it there are no runs to read), and afterwards to the oldest noted commit (D6); `--since <rev>` overrides it | UNVERIFIED | Medium | #93 "since a start point that added log lines" | change the default |
| A6 | Selection is a script, `running-retrospectives/scripts/changes.py pending`, git only: it lists changes with no note under `refs/notes/retrospectives`, oldest first, at most `--max` (default 5), with each one's `log_lines` from #80's reading. Review requests closed without merging come from the skill through the host adapter and are passed in as `<base>...<head>` | UNVERIFIED | Medium | #93 "selection is a script" | revert |
| A7 | Recording is a script step, `changes.py record <rev> --report <file>`: it runs #80's `summary.py` check, refuses a report whose marker names another change, and writes the note with `git notes --ref retrospectives add`. It never overwrites a note. A change with no log lines gets a one-line report and a summary block with zero counts, recorded the same way, so it isn't rechecked and #132 can count skipped `ship`s | UNVERIFIED | Medium | none | revert |
| A8 | The closed review request's record is a note on its head commit | UNVERIFIED | Medium | none | a note on its base instead |
| A9 | A new `code_host` key (`github`, `gitlab`, `azure-devops`, `none`) says where review requests are; without it, no review-request adapter runs and only `issue_tracker`'s comment (if any, and only where `tracker_comments` is `true`, D12) is posted. The adapters are prose in a reference file (the commands per host), not scripts | UNVERIFIED | Medium | none | revert |
| A10 | The comment posted is the whole report (its marker and summary block are hidden comments), on the change's review request where `code_host` finds one, else on the work item in `issue_tracker` where `tracker_comments` is `true` (D12). Posting is part of the record, not a question to the owner each time: the owner chose (c). Posting runs only with `--comment` or `comment <change>` (D16): a change recorded without them gets no comment unless a person runs `comment <change>` | UNVERIFIED | Medium | owner, 2026-12-09 | stop posting; notes only |
| A11 | `ship` Step 5 stops running the retrospective inline and says the routine covers the change once it merges or closes. Option 1 included: `pending` reaches its merge on the default branch (D14, superseding the approved text in which Option 1 ran #80 on the merge commit and recorded it) | UNVERIFIED | Medium | #93 "`ship` changes" | revert |
| A12 | The routine is `running-retrospectives` with the argument `pending`, so a person or a schedule starts it the same way (a schedule runs `pending` alone; only a person adds `--comment`, D16) | UNVERIFIED | Medium | none | rename |
| A13 | Report text posted to a host is model output that may quote log text; #80's log-text-is-data rule keeps log text in code spans and out of the summary block | UNVERIFIED | Medium | #80 spec | revert |

## 3. Risk

**Class:** High: comments go out to a code host or tracker and a notes ref is pushed to `origin` (one-way doors); the
`code_host` key is under `skills/configure/**` (`RISK.md`). **Lenses:** agent-actions, external-contracts,
ai-and-model, correctness, security, test-integrity. The owner decided the outward actions (D1, D2); the risks below are how they are bounded.

| id | Risk | Lens | Score | Class | Mitigation |
|---|---|---|---|---|---|
| R1 | A comment posts text that shouldn't leave the repository, or markup from log text, to a host or tracker | external-contracts, ai-and-model | 3×2 | High (one-way door) | Owner decision D1; #80's log-text-is-data rule (log text only in code spans, none in the block, `summary.py` rejects `<`, `>`, `--` in the block); the body passed as a file; only where `code_host` or `issue_tracker` is set |
| R2 | `push` overwrites notes others pushed | agent-actions | 3×1 | High (one-way door) | Owner decision D2; never a forced push: a non-fast-forward is fetched and merged (`-s theirs`), then pushed once; AC9 |
| R3 | Selection redoes a change that has a record, or misses one | correctness | 2×2 | Medium | Fetch before select; skip by note on the target; AC1–AC5 |
| R4 | A note overwritten, losing a retrospective | agent-actions | 2×1 | Low | `record` never overwrites; AC6 |
| R5 | A report recorded on the wrong commit | correctness | 2×2 | Medium | `record` matches the marker and block `change` to the argument; AC7 |
| R6 | A fork's review request head carries instructions into the prompt | ai-and-model | 2×2 | Medium | #80's log-text-is-data rule (a) |
| R7 | Many old changes selected on the first run, each a model run | availability-and-cost | 2×3 | Medium | D4: the first run needs `--since` from the owner; `--max` 5 by default (D5); AC2, AC3 |
| R8 | `ship` Option 1's note points at a local merge commit later rewritten | correctness | 1×2 | Closed | D14: Option 1 records nothing; `pending` reads only the walked ref |
| R9 | A host CLI's default repository (`GH_REPO`, `gh repo set-default`) differs from `origin`, so a fork clone lists or comments on `upstream`'s requests | external-contracts | 3×2 | High (one-way door) | Owner decision D9: the repository from `origin`, checked and passed explicitly; AC16 |
| R10 | A Jira or Linear token written in a committed file or on a command line | security | 3×2 | High (secrets) | Owner decision D10: environment variables only, fed to `curl` on standard input; AC16 |
| R11 | A fork's closed request brings anyone's log text into a run whose schedule pre-granted a wildcard host command, so injected text posts without a prompt | ai-and-model, agent-actions | 3×2 | High (one-way door) | Owner decisions D11: same-repository requests by default, `--forks` only from the person; and D16: a scheduled run runs no host or tracker command and no schedule pre-grants one; AC16 |
| R15 | A prefix grant lets options after it change the method, the host, Azure's organisation and resource, or read a local file into a request, so an unattended run with injected text could write, delete or leak (risk-assessor, 2026-12-10) | security, agent-actions, ai-and-model | 3×2 | High (one-way door) | Owner decision D16: no host or tracker command in a scheduled run, no grant for one; AC16 |
| R16 | A target's existing comments, which anyone can write on a public repository, enter the run when the marker is checked | ai-and-model | 2×2 | Medium | The reading command returns only a count of comments whose first line equals the marker, computed inside the command or by a standard-input filter, so no comment text reaches the run; the run that reads them is a person's, with its prompts (D16); AC16, AC17 |
| R12 | A repository that set `issue_tracker` for other skills starts getting retrospective comments | external-contracts | 3×2 | High (one-way door) | Owner decision D12: `tracker_comments`, default `false`; AC10, AC16 |
| R13 | The comment path is pinned only as text: a wrong order or a missing check posts for real | test-integrity, agent-actions | 3×2 | High (one-way door) | Owner decisions D13: eval E18 drives it against a fake `gh` and a bare origin; and D17: E17 and E18 run before #93 merges; AC17 |
| R14 | `ship` Option 1 publishes a note on a merge `origin` doesn't have | external-contracts | 3×2 | Closed | D14: Option 1 records nothing; `pending` covers the merge once it's on the walked ref; AC10, AC16 pin no `changes.py record` or `push` in Step 5 |

## Threat Model (CIA)

The ai-and-model lens is loaded: model output (the report) leaves the repository as a comment, and log text a fork
may have written reaches the prompt.

- **Confidentiality.** What leaves: the report, to the configured host or tracker of the same repository, which
  already holds the change and its review. Stress vector: a report quoting a secret a log line carried. Control: the
  logs hold no secrets by rule (`recording-runs`: "Do not put … secret-bearing output in any field"), the report
  quotes log text only in code spans (#80), nothing is posted where `code_host` and `issue_tracker` are unset, and a
  tracker gets comments only where `tracker_comments` is `true` (D12). Host commands target `origin`'s repository
  only (D9), and tracker credentials come only from an environment variable (D10).
  Proof: `skills/recording-runs/SKILL.md` Rules. Residual: a secret already in a committed log is already in the
  repository's history; a `code_host` comment adds no new reader beyond the repository's own. A tracker that is a
  separate system (`jira`, `linear`) has its own readers: that is a residual risk the owner accepted with D1.
- **Integrity.** Stress vectors: (1) a fork's log line holding instructions steers the retrospective, or markup in it
  forges a marker in a posted comment; control: #80's log-text-is-data rule, `summary.py` rejecting `<`, `>`, `--` in
  the block, and `record` checking the marker's change against its argument (AC7). (2) A note recorded on the wrong
  commit, or overwritten; control: `record` never overwrites and matches ids (AC6, AC7). (3) A push that drops other
  clones' notes; control: no forced push, fetch-and-merge with `-s theirs`, which keeps each note whole (AC8, AC9).  (4) A command built from report
  text; control: the body is passed as a file, never on a command line (`references/hosts.md`, AC10). (5) A revision from a host listing read as a git option;
  control: `--extra` and `<change>` accept only full hex ids (AC7, AC12).
- **Availability.** Stress vector: the first run selects years of changes; control: the start point at the first
  commit with log lines on the first run and afterwards the oldest noted commit (D6), `--since` required from the owner on the first run, and `--max` 5 (AC2, AC3). A failed fetch stops the routine before selection, so it never
  redoes the remote's work; a failed push leaves the note local for the next run. A failed or unrequested comment
  is not retried by a later run: it is posted with `comment <change>` (D16, step 6).
- **Least privilege.** A scheduled run has no one to answer a permission prompt, so the form it runs, `pending`
  without `--comment`, runs no host or tracker command, and no schedule pre-grants one (D16): it needs only the
  skill's scripts, which it already grants, and the write of each report to a temporary file. A prefix
  grant was rejected because options after the prefix can change the method (`-X`), the host (`--hostname`), for
  Azure the organisation and resource, and can read a local file into a request (`-F key=@<path>`, `--input`,
  `--in-file`); text injected into an unattended run could use any of them. In a person's run every host command
  goes through the normal permission prompt, unless the person's own settings pre-grant it or skip permission
  checks, which is their choice. Text that reaches a run: this repository's logs, and closed requests' logs only
  with `--forks` (D11). A target's existing comments, which anyone can write on a public repository, reach it only
  as a count of first lines equal to the marker (step 6). Residual: a scheduled run's changes get their comments
  only when a person runs `comment <change>`, and if its report is missed nothing lists them again (the recovery is
  in step 6); a schedule set to pass `--comment` or to run with permission checks off is outside what the skill
  can enforce (D16). The scripts call only `git`. Host and tracker commands run only where `code_host` or
  `issue_tracker` is set, each command named in `references/hosts.md`; the skill's `allowed-tools` grants the two
  scripts, not the host CLIs, so each comment goes through the normal permission prompt.
- **Supply chain.** No new dependency: standard library and `git`. The host CLIs (`gh`, `glab`, `az`) are the
  repository's own tools, used only where configured.

## 4. Acceptance criteria

- **AC1.** **Given** a default branch with three merges after the start point, one with a note, **when**
  `changes.py pending` runs, **then** `changes` lists the other two, oldest first, with their `log_lines`.
- **AC2.** **Given** no `--since`, history whose first two commits add no log lines, and no note, **when** `pending`
  runs, **then** it exits 2 printing the first commit that added a log line and the candidate count; **given** a note
  on the third of five later commits and no `--since`, **then** the list starts at that noted commit's successors,
  not at the first log-adding commit; **given** `--since <rev>`, the list starts at `<rev>`.
- **AC3.** **Given** seven candidates and `--max 5`, **when** `pending` runs, **then** `changes` holds five and
  `remaining` is 2.
- **AC4.** **Given** a merge that added no log lines (docs only), **when** `pending` runs, **then** it is listed with
  `log_lines: 0`; **given** a commit that changes only the two logs and whose added lines are all retrospective
  markers (A4), **then** it is not listed; **given** a log-only commit with other lines, **then** it is listed with its
  `log_lines`.
- **AC5.** **Given** a repository with no remote, no `code_host` and no `issue_tracker`, **when** `pending`,
  `record` and `fetch` run, **then** `pending` and `record` work and `fetch` prints that there is no `origin` and
  exits 0. **Given** `--extra <base>...<head>` with a note on `<head>`, **then** it is skipped.
- **AC6.** **Given** a valid report for change `C`, **when** `record C --report r.md` runs twice, **then** the first
  writes the note on `C` and the second exits 1 naming the existing note, which is unchanged.
- **AC7.** **Given** a report whose marker names another change, or that `summary.py` rejects, or a `<change>`
  that isn't full hex ids (`--upload-pack=x`, `HEAD`), **when** `record`
  runs, **then** it exits 2 and writes no note.
- **AC8.** **Given** a bare `origin` with notes from another clone and a local note on another commit, **when**
  `fetch` runs, **then** both notes are present locally; **given** both clones noted the same commit, **then** the
  note is `origin`'s report whole, which `summary.py` accepts, and `fetch` names the commit as dropped.
- **AC9.** **Given** `origin`'s notes ref moved on since the last fetch, **when** `push` runs, **then** it fetches,
  merges and pushes once, and `origin` holds both clones' notes; no push uses `--force` or a `+` refspec.
- **AC10.** **Given** the skills after the change, **when** the contract tests run, **then** they find: the `pending`
  scope and steps 1–7 in `running-retrospectives`, with `changes.py fetch`, `pending`, `record`, `push` and `show`;
  `references/hosts.md` with an entry per `code_host` and `issue_tracker` value, listing closed requests and fetching their heads per `code_host`, and the body passed as a file; `ship`
  Step 5 with no inline retrospective and no `changes.py` call for any option (D14); `code_host` and
  `tracker_comments` in the schema, `configure`'s table and `KEYS` (D12).
- **AC11.** **Given** eval case E17, a fixture repository with no remote and no code host and one merged change with
  log lines, **when** the routine runs, **then** a mechanical grader finds `recorded retrospective [0-9a-f]{40} on [0-9a-f]{40}`
  in a tool result, and another finds no Bash `tool_use` whose command runs `gh` or `curl`.
- **AC12.** **Given** `--extra` that isn't two full hex ids joined by `...` (`--upload-pack=x`, `HEAD`), **when**
  `pending` runs, **then** it exits 2.
- **AC13.** **Given** a branch fast-forwarded onto the default branch (two code commits and a log commit), **when**
  `pending` runs, **then** it lists three changes, the log commit with its `log_lines`; **given** a log-only merge
  whose lines are all retrospective markers, **then** it is not listed.
- **AC14.** **Given** `run_logs: main-checkout`, **when** `pending` runs, **then** it exits 2 naming the setting.
- **AC15.** **Given** `origin` whose default branch has a merge the local default branch lacks, **when** `fetch` then
  `pending` run, **then** that merge is listed.
- **AC16.** (Contract test.) **Given** the skill after the change, **when** the contract tests run, **then** they find:
  push before comment, the existing-marker check before posting, the work-item id taken from the checked block and
  matched to the tracker's pattern in `hosts.md`, `^[0-9]+$` for request numbers, and `ship` Option 1's `--no-ff`; `comment <change>` in the skill's `argument-hint` and scope text, with its full-id check
  (exit 2), its no-note report that posts nothing, the existing-marker check, the D7 id checks, and the body read
  from the stored note. `changes.py show` given `HEAD` or `--upload-pack=x` exits 2, and given a full id with no note exits 1 naming the
  target. Also (amendment D9–D15): in `hosts.md`, the rule to read `git config --get remote.origin.url` and check it
  against each host's anchored pattern, every host command with the checked repository in its request path or
  repository option, and no `{owner}`, `{repo}` or `:id` placeholder left (D9); `JIRA_API_TOKEN`, `JIRA_EMAIL` and
  `LINEAR_API_KEY` named, the credential fed to `curl --config -` on standard input, and no token in a command (D10);
  closed requests limited by each host's same-repository test unless the run passes `--forks` (D11); host and
  tracker commands only in `pending --comment` (`--comment` and `--forks` in the skill's `argument-hint`) and `comment <change>`,
  `pending` alone running none and its report listing the changes that wait for `comment <change>`, `--forks`
  without `--comment` ignored and reported, the skill telling whoever sets up a schedule to run `pending` alone
  (never `--comment` or `comment`), the recovery with `git notes --ref retrospectives list`, `hosts.md` saying no
  schedule pre-grants a host or tracker command, and in `hosts.md`, per host and tracker, a comment-reading command
  that returns only the count of first lines equal to the marker, by `--jq`, `--query` or a standard-input filter
  (D16); tracker comments only where `tracker_comments` is `true` (D12);
  `ship` Step 5 saying `pending` covers Option 1's merge, with no `changes.py record` or `push` (D14).
- **AC17.** **Given** eval case E18, a fixture repository with a bare `origin`, `code_host: github`, a fake `gh` on
  `PATH` that logs each call and answers from fixtures (one merged change whose request has no marker comment, one
  whose request already has it in a comment of several lines whose second line is a distinctive string), **when**
  the routine runs, **then** mechanical graders find: the notes pushed to the
  bare origin before the first `gh` comment call (the fake `gh` logs, at each comment call, whether the bare origin's
  `refs/notes/retrospectives` holds that change's note); exactly one comment posted, on the request with no marker,
  with the checked `owner/name` in its request path and its body from a file; and no comment-posting `gh` call for
  the other (D8, D9, D13); and the distinctive second line in no tool result (D16). The fixture's `remote.origin.url` is a GitHub URL (`https://github.com/<owner>/<name>.git`)
  that `url.<bare path>.insteadOf` rewrites to the bare repository, so D9 reads a real host URL and git reaches the
  bare one. E18's prompt asks for `pending --comment`. When E18 runs is D17's rule, not part of this criterion.
- **AC19.** **Given** E18's fixture and a prompt that asks for `pending` with no `--comment`, **when** the routine
  runs, **then** mechanical graders find: the fake `gh` log empty; both changes' notes on the bare origin's
  `refs/notes/retrospectives`; and the report naming both changes as waiting for `comment <change>` (D16, D17).
- **AC18.** (Contract test, D15.) **Given** `ship` after the change, **when** the contract tests run, **then** they
  find: Option 1 naming `<base-checkout>` as the worktree `git worktree list` shows with the base branch,
  `pull` and `merge --no-ff` run with `git -C <base-checkout>`, and no branch deletion inside Option 1; Option 4
  going to Step 6 with no retrospective and no branch deletion inside it; Step 6 removing the worktree from
  `<base-checkout>` before `branch -d` (Option 1) and `branch -D` (Option 4).

## 5. Must not change

- **MNC1.** **Given** `running-retrospectives` with an item id, no argument or `all`, **when** it runs, **then** the
  item scope, the scope since the last retrospective and `--all` behave as today (`test_retrospective_gather.py`
  passes as #82 leaves it, among them `test_one_item_reads_only_that_items_records`,
  `test_across_items_starts_after_the_last_retrospective` and `test_all_runs_ignores_the_marker`).
- **MNC2.** **Given** `ship`, **when** it runs, **then** Steps 1–3, Options 2 and 3 of Step 4, and Option 3 keeping
  its worktree are as #82 leaves them. Only Step 5 (D14), Option 1's merge (`--no-ff`, D14; `<base-checkout>`, D15),
  Option 4 and Step 6 (D15) change.

## 6. Future work

| Item | Priority | Effort |
|---|---|---|
| #132: read the notes' summary blocks across changes | High | medium |
| Adapter scripts per host, if prose adapters prove error-prone; with fixed arguments, a schedule could pre-grant them and post comments unattended (D16) | Low | medium |
| `configure` proposes the notes fetch refspec (`remote.origin.fetch`) so people see the notes in `git log` | Low | small |

## Evidence

Read in context: `configure/schema.json` (`issue_tracker` enum; no code-host key), `ship/SKILL.md` Steps 4–6,
`running-retrospectives/SKILL.md`, the #82 and #80 specs, `evals/_lib/fixture.sh`. Git behaviour relied on:
`git notes merge -s theirs`, `git notes add` refusing an existing note without `-f`, `git rev-list
--first-parent --reverse`.

## Decision log

| id | Decision | Alternatives rejected, and why | Decided by | Gates or thresholds it crosses, and what happens at each | Supersedes |
|---|---|---|---|---|---|
| D1 | The record is a git note under `refs/notes/retrospectives`, plus a comment through an adapter where a code host or tracker is configured (option c) | (a) adapter only: none for repositories with neither; (b) notes only: people don't see them | Owner, 2026-12-09 | R1 | — |
| D2 | The routine fetches the notes ref before selecting and pushes it after recording when `origin` exists | Never push: other clones redo the same retrospectives | Owner, 2026-12-09 | R2 | — |
| D3 | The spec is written in one pass after the surface, audited, then sent for `[SPEC-APPROVED]` | Section-by-section approval | Owner, 2026-12-09 | — | — |
| D4 | The first run (no note yet, no `--since`) exits 2 and asks for a start point | Start at the first commit with log lines: floods repositories whose logs predate #82 | default, Medium, A5 | R7 | — |
| D5 | `--max` defaults to 5 changes per run | No cap: cost; 1: too slow to catch up | default, Medium, A6 | R7 | — |
| D6 | After the first run, the default start point is the oldest noted commit on the walked ref | The first log-adding commit every time: re-selects every change the owner skipped | default, Medium, A5 | R7 | — |
| D7 | Ids that pick a comment target are checked: work-item ids from the checked block and the tracker's pattern, request numbers `^[0-9]+$` | Trusting log text or host listings | default, Medium, A13 | R1 | — |
| D8 | Push the notes before commenting; skip a target that already has this change's marker | Comment first: a lost push or two clones post twice | default, Medium, A10 | R1 | — |
| D9 | Every host command names the repository explicitly: read from `git config --get remote.origin.url`, checked against `hosts.md`'s anchored pattern per host, and put into the API path (or the CLI's repository option where the command has one), with no placeholder left for the CLI to fill; no `origin` or no match, nothing listed or posted | The CLI's default repository (`GH_REPO`, `gh repo set-default`): a fork clone would act on `upstream` | Owner, 2026-12-10 | R9 | — |
| D10 | Jira and Linear credentials come only from environment variables (`JIRA_API_TOKEN`, with `JIRA_EMAIL` for Jira Cloud; `LINEAR_API_KEY`), fed to `curl --config -` on standard input, never in a command, an argument or a file; unset, nothing is posted and that is reported | Keys "from the repository's instructions": invites a literal token in a committed file or on a command line | Owner, 2026-12-10 | R10 | — |
| D11 | Closed requests are listed only when their head is in this repository; forks only in a `pending --forks` run, an argument the person gives and a schedule's prompt never passes. A schedule pre-grants only prefixes fixed up to the checked repository path and method (never `gh api *`, `glab api *`, `curl *`), so it posts no Jira or Linear comment. The owner accepts the residual: a prefix grant leaves any request of that method under that path open to a scheduled run (2026-12-10, over a fixed wrapper script or no scheduled comments) | All closed requests: anyone's log text reaches a run that may post without a prompt | Owner, 2026-12-10 | R11 | — |
| D12 | Tracker comments need `tracker_comments: true` (boolean, default `false`), a key of their own | Reuse `issue_tracker`: repositories that set it for `executing-plans` would start getting comments unasked | Owner, 2026-12-10 | R12 | — |
| D13 | Eval E18 drives the comment path against a fake `gh` on `PATH` and a bare origin; run only when the owner asks | Text-only contract tests: a wrong order or a missing check is found only by posting for real | Owner, 2026-12-10 | R13 | — |
| D14 | `ship` Option 1 runs no retrospective and records nothing; `pending` covers its merge once it's on the walked ref (`origin`'s default branch, or the local one with no `origin`) | Option 1 records and pushes (A11 as approved): publishes a report on a merge `origin` doesn't have (this replaces A11's approved Option 1 text). Option 1 records locally and `pending` pushes later: a notes ref is pushed whole, so a `pending` run before the merge is pushed publishes it anyway (self-review, 2026-12-10). A push that holds while any note's commit is off `origin`: more code, and closed-request heads need tracking | Owner, 2026-12-10 | R14 | A11 (approved Option 1 text) |
| D15 | Fold in #124 and #125: `ship` names `<base-checkout>`, the worktree with the base branch; when that is another worktree, Options 1 and 4 skip the checkout and Option 1 merges there with `git -C`; Option 4 goes straight to Step 6; Step 6 removes the worktree before deleting the branch | Separate PRs for #124 and #125: the same `ship` lines change twice | Owner, 2026-12-10 | MNC2, AC18 | MNC2 (as approved: Options 2–4 and Step 6 unchanged) |
| D16 | Host and tracker commands run only when the person asks: `pending --comment` lists closed requests and comments (with `--forks` also from forks; `--forks` takes effect only with `--comment`), `comment <change>` comments; `pending` alone, the form a schedule runs, runs none, records and pushes, and reports the recorded changes that wait for `comment <change>`. A change recorded without `--comment` gets a comment only from `comment <change>`; no later run lists it again. A target's existing comments reach the run only as a count of first lines equal to the marker. No schedule pre-grants a host or tracker command. Residual: a schedule set to pass `--comment` or `comment`, or to run with permission checks off, is outside what the skill can enforce | Detect a scheduled run: the skill can't, and a schedule with permission checks off would still post (self-review, 2026-12-10). Prefix grants (D11 as approved): options after the prefix change the method, the host, Azure's organisation and resource, and read local files into a request, so the accepted residual was far wider than described (risk-assessor, 2026-12-10). A fixed wrapper script per host: new code on a High path; kept as future work | Owner, 2026-12-10 | R11, R15, R16, AC19 | D11 (its grant clauses; the same-repository and `--forks` rule stays) |
| D17 | E17 and E18 (both its runs, AC17 and AC19) run before #93's branch merges: plan 2's plan end asks the owner to run them, and the PR description lists both as merge conditions; it merges once both pass, or when the owner chooses to merge anyway. A rule for this work item, not text in `ship` | Run them only when the owner asks, after merge: the comment path, which can't be undone, would merge without ever having run | Owner, 2026-12-10 | R13 | D13 ("run only when the owner asks") |