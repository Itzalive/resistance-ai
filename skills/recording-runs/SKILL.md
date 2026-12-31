---
name: recording-runs
description: Appends review entries and run records through a validating CLI. Loaded by any step that records a review or a run.
user-invocable: false
allowed-tools:
  - Bash(python "${CLAUDE_SKILL_DIR}/scripts/review-log.py" *)
  - Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/review-log.py" *)
---

# Recording Runs

Load this skill when another skill requires review outcomes to be appended to
`.review_log.jsonl`, and at the end of every run to append its run record to
`.run_records.jsonl`. Both live in the **log folder**: the root of the checkout the run works in
(a linked worktree's own root), or the main checkout's root under `run_logs: main-checkout`.

## Rules

- Write entries only with the append CLI, [`scripts/review-log.py`](scripts/review-log.py) in this
  skill. Never write JSON by hand, with `jq`, or with `echo`. The CLI
  validates every field and escapes the text, and writes nothing when an entry
  is invalid (exit code 2).
- Run it from anywhere in the checkout; it finds the log folder itself:
  `python "${CLAUDE_SKILL_DIR}/scripts/review-log.py" append ...`
- Treat both logs as append-only. Never rewrite or delete prior entries.
- Use the current work item identifier.
- Use only the values listed below. If a review does not fit a phase, use the
  closest phase and say so in `--reason`; do not invent phase names.
- Do not put full stdout/stderr, full diffs, or secret-bearing output in any
  field.
- `run_logs` in `.claude/resistance-engine.json` chooses the log folder:
  `committed` (the default) or `main-checkout`.

## Review entry schema

| Field | Required | Meaning |
|---|---|---|
| `ts` | set by CLI | UTC time in ISO-8601 form |
| `item_id` | yes | Current work item identifier |
| `skill` | yes | Skill responsible for this review stage (enum below) |
| `phase` | yes | Review stage (enum below) |
| `round` | yes | Review round for this phase and item, starting at 1 |
| `verdict` | yes | `APPROVED`, `REJECTED`, `PASS` or `FAIL` |
| `orchestrator` | yes | Model running the workflow |
| `reviewer_model` | yes | Model that performed the review (the orchestrator for self-review) |
| `independence` | yes | `self`, `fresh-context` or `cross-family`; `owner` for `OWNER_APPROVAL` |
| `risk_class` | for `INDEPENDENT_AUDIT`, `PLAN_REVIEW`, `CODE_REVIEW` | `low`, `medium` or `high`: the class recorded at triage when the review ran (`--risk-class`). The reviewer's model follows it, so the retrospective compares findings by model and class. |
| `findings` | yes | List of `{severity, kind, text}`; may be empty only on `APPROVED` or `PASS` |
| `tokens` | no | Tokens spent on this review round |
| `usage` | set by CLI | The session's tokens that none of its earlier lines counted, a lower bound ([Token usage](#token-usage)) |
| `reason` | for `OWNER_APPROVAL` | Short raw note from the reviewer, such as the approval note; the owner's name, the date and their words on an `OWNER_APPROVAL` |
| `approved_commit` | `OWNER_APPROVAL` only | The full hash of the commit the owner answered for (`--approved-commit`) |
| `faults` | no, `CHECKPOINT_REVIEW` only | The weak-test record: `{point, fault, outcome, by}` per fault put into changed code; `outcome` is `caught` or `added` (`by` names the test) or `accepted` (`by` is the reason) |
| `mnc_tests` | no, `CHECKPOINT_REVIEW` only | The must-not-change test ids the checkpoint's tasks wrote (`path` or `path::name`) |
| `mnc_changes` | no, `CHECKPOINT_REVIEW` or `CODE_REVIEW` | `{test, reason}` for each later change to a recorded must-not-change test |

**`skill`:** `specifying-epics`, `specifying-work-items`, `writing-plans`,
`executing-plans`, `reviewing-code`, `survivability`, `ship`,
`defining-architecture`, `planning-features`, `specifying-features`, `writing-skills`. The CLI
still accepts the names entries used before 0.9.0 (`subagent-driven-development`,
`requesting-code-review`, `finishing-a-development-branch`); don't use them in new
entries.

**`phase`:**

| Phase | Used for | `independence` |
|---|---|---|
| `EPIC_REVIEW` | Epic self-review | `self` |
| `SPEC_REVIEW` | Spec self-review | `self` |
| `PLAN_SELF_REVIEW` | Plan self-review | `self` |
| `ARCH_REVIEW` | Architecture self-review (`defining-architecture`) | `self` |
| `FEATURES_PLAN_REVIEW` | Feature plan self-review (`planning-features`) | `self` |
| `FEATURE_REVIEW` | Feature spec self-review (`specifying-features`) | `self` |
| `CODE_SELF_REVIEW` | Self-check of a change before its code review (`reviewing-code` step 1d) | `self` |
| `INDEPENDENT_AUDIT` | Epic, architecture, feature plan, feature or spec independent audit | `fresh-context` or `cross-family` |
| `PLAN_REVIEW` | Plan alignment check (entries before #144) | `fresh-context` or `cross-family` |
| `CHECKPOINT_REVIEW` | Review during execution (per task or checkpoint) | `fresh-context` or `cross-family` |
| `CODE_REVIEW` | Final code review | `fresh-context` or `cross-family` |
| `SURVIVABILITY` | Survivability gate | any |
| `OWNER_APPROVAL` | The owner's answer on a finished High bug fix ([below](#the-owners-approval)); no review count includes it | `owner` |

**`independence`:** `self` is the orchestrator reviewing its own work.
`fresh-context` is a reviewer with no drafting context from the same model
family. `cross-family` is a fresh-context reviewer from a different model
family.

**`findings[].severity`:** `critical`, `important`, `minor`.

**`findings[].kind`:**

| Kind | Meaning |
|---|---|
| `missed-caller` | A caller, test, fake, mock or assert the change breaks and the artifact missed |
| `weak-test` | A test that would not catch the fault it claims to cover |
| `plan-hole` | The plan omits or contradicts something the spec requires |
| `spec-hole` | The spec leaves a behaviour undecided or fails the work item |
| `real-bug` | Incorrect behaviour in code |
| `slip` | An executor or orchestrator did not follow the plan or skill |
| `wording` | Clarity or consistency only; no behaviour change |
| `model-drift` | The model states something the code does not do, or a description states a target as fact |
| `deps-defect` | The dependency file is wrong or incomplete |
| `unsourced` | A recorded reason or evidence claim has no source, or its source does not say it |

**Gate strings:** a skill gate such as `APPROVED - INDEPENDENT AUDIT` means the
latest entry for that item with that phase has verdict `APPROVED`. Reviewer
output such as `[REJECTED - PLAN DRIFT]` goes in `--reason`; the verdict is
`REJECTED` and the findings carry the kinds.

## Appending a review entry

```bash
python "${CLAUDE_SKILL_DIR}/scripts/review-log.py" append \
  --item-id "<work_item_id>" \
  --skill specifying-work-items \
  --phase INDEPENDENT_AUDIT \
  --round 2 \
  --verdict REJECTED \
  --orchestrator "<orchestrator_model>" \
  --reviewer-model "<reviewer_model>" \
  --independence fresh-context \
  --risk-class medium \
  --finding "critical:spec-hole:Empty-list behaviour for search results is undecided" \
  --finding "minor:wording:AC3 says 'should' where it means 'must'" \
  --tokens 85000
```

Each `--finding` is `SEVERITY:KIND:TEXT`. The text may contain colons, quotes
and backslashes. Add one `--finding` per finding. An `INDEPENDENT_AUDIT` by a pair names both models, `--reviewer-model opus+sonnet`, and each finding
the models that raised it: `<severity>:<kind>:<models>:<text>`, `<models>` being one model or both joined by `+`
(the #162 trial in `specifying-work-items`' `audit.md`). The entry then carries `pair`, and each finding `raised_by`.

For self-review, pass `--independence self` and your own model as
`--reviewer-model`. For survivability, use `--phase SURVIVABILITY`, put the
score (`mutation_killed=k/n chaos_passed=k/n excluded=x low_risk=y`) in `--reason`,
and log each survivor that fails round 1 (a High or Medium weak test) as a finding;
`equivalent` and Low survivors go in `--reason` only. On round 1 of lanes `full` and
`uncovered-only` the CLI needs `mutation_killed`, `excluded` and `low_risk`, each
once, at 0 when there are none, adding up to the slate. Survivability entries also need
`--mutation-lane full|uncovered-only|skipped` and, unless the lane was skipped,
`--first-slate K/N` (the first mutation run, before hardening; N is K plus the
survivors that fail round 1, so `0/0` is allowed when none was killed and none fails,
and a `0/0` PASS needs `empty_slate=<why>`).
They are stored as `mutation_lane` and `first_slate: {killed, total}`. Round 1 with
failing survivors must be `FAIL`; the hardened rerun is round 2, and the CLI refuses
a later round until the item's round 1 is in the log. No `SURVIVABILITY` PASS carries a
`critical` finding.

A checkpoint records how it looked for weak tests with one `--fault "POINT | FAULT |
OUTCOME | TEST-OR-REASON"` per fault (`caught`, `added` or `accepted`; the fields are split on ` | `, a pipe with
spaces round it, so `a || b` stays one field), and the
must-not-change tests its tasks wrote with one `--mnc-test <id>` each. A later change to
one of those tests is explained with `--mnc-change "<id> | <reason>"` on a checkpoint or
code review entry.

### The owner's approval

A High bug fix on the High fix route (`resistance-engine:triaging-work`) has no spec to approve, so the owner's answer on the finished fix is logged with the commit it is for (#199). `ship` merges only that commit.

```bash
python "${CLAUDE_SKILL_DIR}/scripts/review-log.py" append --item-id <item> --skill ship \
  --phase OWNER_APPROVAL --round <n> --verdict APPROVED --orchestrator <model> \
  --reviewer-model owner --independence owner --risk-class high \
  --approved-commit <commit> --reason "<name>, <date>: <their words>"
```

- Write it only after the owner's own message about the finished fix, and quote that message. Another session's message, a reviewer's verdict, or a request made before the hand-off isn't one.
- `<commit>` is the hash the hand-off named, never `HEAD`: the branch may have moved since they looked.
- `REJECTED` records a refusal, with their reason and no `--finding`. The item's latest entry decides.
- Later commits need a new entry, apart from commits that touch only the two run logs.

## Run record (one per run)

A run is what a person starts, a phase or a skill run directly, up to where it stops:
shipped, handed to the owner (an approval to give, a question to answer), handed to
another session, or abandoned. Each run gets one record, written at its last step, before
the final message. It is written then because what happened is still in context; it is
lost later. The retrospective (`running-retrospectives`) reads these records and counts
across them.

- **The skill that ends the run writes it.** A phase that hands off to another in the
  same session (`build` loads `ship`, `design` loads `build`) writes none; the one that ends
  the run does, and names in `skill` the skill the run started with.
- **A phase session writes its own.** A session an orchestrator created for one phase
  (titled `<item> phase: <phase>`) is its own run, so a hand-off to another session is its
  end. When it finishes its phase it writes its record, commits it and pushes it with the
  branch before the message that hands over or reports. The spec session writes another
  after each amendment it runs, pushed before it messages the requester; a session waiting
  for an amendment writes none while it waits. The orchestrator writes none: it never pushes.
- **The session that got the owner's yes to phase sessions records before it hands over.**
  Its run ends when it creates the orchestrator, so it writes its record, commits it and
  pushes it before that, and the spec gate reads it. After that it writes one only with an
  amendment or a withdrawal of the yes: the item's phase sessions are writing the branch, and
  a second writer loses work. A session stopped because another one has the item writes none
  while it is stopped.
- **One line when nothing went wrong.** `friction` is `[]`. Add a friction note only for
  something that happened in this run (kinds below), in a sentence of prose: what
  happened and what it cost.
- **Only this run's reviews.** Count the item's review entries written after its last
  run record; an earlier run of the same item counted its own. The CLI refuses findings
  in a layer that `reviews` has no review for. Other sessions' lines share a phase
  session's log, so it takes `reviews` and `findings` from `review-log.py tally --item
  <item_id>`: this session's entries after its own last record. `no_usage` lists entries it
  can't attribute; count one only if your own context shows you wrote it.
- **Plan fields only when a plan ran.** `executing-plans`' tallies go in the plan
  fields; a run with no plan leaves them all out. In phase sessions the execution
  session's record carries them; the review-and-ship session's leaves them out, since
  they would count twice, and its slips go in `slip` findings or its report.

Write the record as JSON to a temporary file (or pipe it), then:

```bash
python "${CLAUDE_SKILL_DIR}/scripts/review-log.py" run-record --from run-record.json
```

Then, under `committed` (the default), commit the logs with the work:
`python "${CLAUDE_SKILL_DIR}/scripts/review-log.py" commit --message "chore(log): <item_id> run logs"`.
The next section says what it does.

If the CLI rejects it (exit code 2), fix the field it names and rerun. A trivial fix
through `build`, for example:

```json
{"item_id": "fix-title-message", "skill": "build", "triage": {"size": "trivial", "risk_class": "low"},
 "reviews": {"CODE_REVIEW": 1}, "findings": {}, "tokens": {}, "friction": []}
```

| Field | Shape | Meaning |
|---|---|---|
| `item_id` | string | The work item: its issue, else the branch name its work is on. Keep it the same for every run of the item, so a later run can find the earlier one's record. `all` for a retrospective across items |
| `skill` | string | The skill the run started with (enum below) |
| `triage` | `{size, risk_class}` or `null` | The triage the run ended with. `size` is `epic-or-unclear`, `feature`, `work-item`, `small` or `trivial`; `risk_class` is `low`, `medium` or `high`. `null` only when the run triaged nothing, such as a retrospective |
| `reviews` | `{phase: round}` | The highest round reached in each review phase in this run (the `phase` values above), not the number of entries: checkpoints restart at round 1, so three clean ones record `1`. `{}` when none ran |
| `findings` | `{layer: {kind: count}}` | Findings per layer and kind; layers are `self-review`, `spec-audit`, `plan-review`, `checkpoint`, `code-review`, `survivability`; the phases logged with `independence` `self`, `CODE_SELF_REVIEW` included, count in `self-review`; kinds as above |
| `tokens` | `{phase: count}` | Tokens per phase where known, e.g. `planning`, `execution`, `code-review`; `{}` when not known |
| `friction` | list of `{kind, note}` | One note per thing that went wrong (kinds below); `[]` when nothing did. A `re-triage` note also has `from` and `to`, the classes before and after |
| `feature` | string, optional | Feature the work item belongs to; omit when it isn't part of one |
| `cutoff` | `{runs, reviews}`, retrospective markers only | The number of complete lines in each log when `gather.py` read them, copied from its output; the next retrospective starts after these lines. The CLI warns when a marker has none |
| `usage` | set by CLI | The session's tokens after the run's last review entry, not the run's cost; a lower bound ([Token usage](#token-usage)) |
| `plan` | string, plan runs only | Path to the plan file |
| `tasks` | integer, plan runs only | Number of tasks executed |
| `tiers` | `{tier: count}`, plan runs only | Tasks per executor tier or model, e.g. `{"haiku": 3, "sonnet": 2}` |
| `escalations` | list of `{task, from, to, reason}`, plan runs only | Every executor escalation |
| `attempts` | `{task: count}`, plan runs only | Attempts per task |
| `plan_changes` | list of strings, plan runs only | Changes made to the plan during execution |
| `slips` | list of strings, plan runs only | Executor or orchestrator slips |

**Run record `skill`:** any review skill above, or `explore`, `design`, `build`,
`debugging`, `running-retrospectives`, `configure`.

**`friction[].kind`:**

| Kind | Write one when |
|---|---|
| `rejection` | A review or audit rejected the artifact, or the owner rejected it |
| `re-triage` | The class changed during the run (a stage, the reviewer or a hook found it higher). Give `from` and `to` |
| `review-rounds` | A review phase took more than two rounds. The CLI refuses a record with more than two rounds of a phase and no such note |
| `owner-override` | The owner overrode a default the skill applied, or a decision it recommended |
| `hook-escalation` | A hook (the `RISK.md` path hook) flagged an edit |
| `surviving-mutants` | Survivability's first run left survivors that failed round 1, or a chaos probe found a real bug. The CLI refuses survivability findings without it |
| `silent-child-session` | A child session didn't report back |
| `missed-hand-back` | This session amended a spec whose `**Spec session:**` line names another session, and it isn't the fallback amendment session the orchestrator created |

## Token usage

The CLI writes `usage` itself, from the session's transcript, and refuses a record that has it.
It is `{session, from, through, main: {model: counts}, subagents: [{agent_type, models: {model: counts}}]}`,
where `counts` is `{input, output, cache_read, cache_write}`.

- A run's cost is the sum of its lines in both logs: each line holds only what the session's
  earlier lines didn't, so a run record holds the remainder after the last review entry.
- The figures are a lower bound: they leave out calls the transcript doesn't show, and a
  session's work after its last line (a phase session's push and hand-over message).
- A line without `usage` means the tokens are unknown, not zero: the transcript couldn't be
  read, or the harness has none. The next line that has it covers the gap.
- A `usage` warning with exit code 0 needs nothing from you: the line is written, and logging it
  again would duplicate it.

## Where the logs live and how they reach the default branch

The log folder comes from one rule, in [`scripts/log_paths.py`](scripts/log_paths.py). Under
`committed`, `review-log.py commit` after each run record puts the logs in the change's own
commits, and they reach the default branch with its merge.

`commit` never pushes: the logs leave the machine with the branch's push (`ship` Option 2, or
the session's completion step). On the default branch it makes no commit and says so; the logs
stay on disk for the next branch's commit. So start a branch's runs on that branch: logs written
on the default branch stay uncommitted there and can block a later pull or merge.

`commit` doesn't check for a detached HEAD or a rebase, merge or cherry-pick in progress: before
running it, finish or abort such an operation, or switch to the branch the logs belong to. When
it exits 1, git's message says why; fix that, commit or restore any `.gitattributes` it left
staged, and run it again, or say so in your final message. Losing a run's log lines this way is
accepted.

The cost of `main-checkout`: the logs are never committed. A change's runs don't travel in its
diff, a retrospective of one change can't read them, and a container's logs are lost when it
ends.

## The checks before a PR opens and at turn end

The plugin's `PreToolUse` hook runs [`scripts/pr-gate-check.py`](scripts/pr-gate-check.py) on each call that opens a pull request (`gh pr create`, a `gh api` POST to `repos/<owner>/<repo>/pulls` or a `graphql` `createPullRequest`, an MCP `create_pull_request` tool). It reads `.review_log.jsonl` in the log folder, by the same rule as `review-log.py` (under `main-checkout`, a worktree's PR is checked against the main checkout's log), so it sees only what was logged there, and adds a warning to the call when:

- no `CODE_REVIEW` entry, of any verdict or item, was logged since the branch's last commit that changes anything but the two logs and `.gitattributes`;
- that entry records the item as Medium or High and the log has no round-1 `SURVIVABILITY` entry for the item;
- a commit on this branch changed the file of a must-not-change test a `CHECKPOINT_REVIEW` entry recorded, after that entry, and no entry logged after the newest such commit gives an `--mnc-change` reason for it. Commit the change before logging its reason: a reason logged first doesn't cover it.

It is advisory: it never blocks the call, and it says nothing outside a git repository, with no log, or when the class is unknown. When it warns, run the missing step and log it, or say in the PR why it didn't run.

At the end of a turn (`Stop`, the main agent only) the plugin runs the same script for the survivability half alone (#109). When the last `CODE_REVIEW` since the branch's last commit that changes anything but the two logs and `.gitattributes` is `APPROVED`, records Medium or High, and has no `SURVIVABILITY` entry for its item, it blocks the stop once per item per session: Claude continues one turn with the reason, which says to run survivability at plan end and otherwise to tell the user in one line that it hasn't run. It is silent while Claude is already continuing from a stop hook, and once the last 2 MB of the session's transcript hold its reason for that item. It fails open: any error means no output.

## Reading older entries

Entries written before 2026-10-27 do not follow this schema. When reading them:

- `timestamp` / `date` → `ts`; `bead_id` / `work_item` / `bead` → `item_id`;
  `stage` → `skill`.
- `status` / `result` → `verdict`, ignoring brackets and any suffix after
  ` - ` (`[APPROVED - CROSS-MODEL AUDIT]` → `APPROVED`).
- `CROSS_MODEL_AUDIT` → `INDEPENDENT_AUDIT`; `model` → `reviewer_model`.
- `brainstorming` → `specifying-work-items`.
- A `reviewing-code` entry with phase `PLAN_SELF_REVIEW` → `CODE_SELF_REVIEW`: before that phase existed (#106), a change's self-check was logged that way.

Run records written before 0.9.3 were one per executed plan, with no `skill`, `triage`,
`reviews` or `friction`. Read them as `skill` `executing-plans`, `triage` `null`, and
the others empty. In both logs, read old skill names as their replacements:
`subagent-driven-development` → `executing-plans`; `requesting-code-review` and
`receiving-code-review` → `reviewing-code`; `finishing-a-development-branch` → `ship`;
`systematic-debugging` → `debugging`. `running-retrospectives`' `gather.py` applies
all of these.

Never rewrite them.
