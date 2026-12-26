---
name: assessing-risk
description: Lists a change's risks and scores them, with floors for one-way doors and only the lenses needed. Loaded by triage, code review and before risky commands.
user-invocable: false
---

# Assessing Risk

Gate work by what it costs to be wrong, not by how much is unknown. A wrong name costs a rename; a leaked record or a sent email can't be taken back. This skill lists the risks, scores each one, and turns the highest score into a class that says what to do, so the owner is asked about the calls that need them and no others.

## Score each risk

List each thing that could go wrong as its own risk, then score it.

**Impact if it happens:**

| Score | Impact |
|---|---|
| 1 | Internal: code structure, naming, a default only developers see |
| 2 | Users notice: behaviour, wording, ordering, a slower page, a recoverable error |
| 3 | Harm: data lost or exposed, money, security, people outside the system, an outage |

**Likelihood, from evidence:**

| Score | Likelihood | Needs |
|---|---|---|
| 1 | Unlikely | A test, a type, or code you can cite that shows it can't happen |
| 2 | Possible | The default. Use it whenever you can't cite such evidence |
| 3 | Likely | The code, the plan or the diff already does it, or it happens on a common input |

Likelihood is the chance the harm happens, not the chance the change ships: an intended change to what users see, whose default might be wrong, is Possible. Models are overconfident in their own estimates, so "Unlikely" needs evidence you can point to, not a feeling. Complexity raises likelihood: many moving parts, code you haven't run, an environment you can't test in, or your own confidence below about 90%.

**Score = impact × likelihood.** 1–2 is **Low**, 3–4 is **Medium**, 6–9 is **High**, with two adjustments:
- An impact-3 risk is **High** whatever its likelihood. Likelihood estimates run optimistic, and wrongly calling harm Medium lets it happen unasked, while wrongly calling it High costs one question.
- An impact-2 risk is at most **Medium**: users notice it, and a revert undoes it.

When you are unsure between two impacts or two likelihoods, use the higher one.

Score each risk as the work leaves it. A risk the work itself closes, with a control you can point to in the code and a test that fails without it, is recorded as **Closed** with that test, and doesn't set the class. A control already in the code closes a risk the same way once one mutant shows its test fails without it, at the spec or plan stage; at code review, only a closure by an existing control carried from the spec or plan counts. A risk closed only by a later task, a plan step or a promise is still open: at spec time, a control the spec plans to add stays open. Before you count a risk Closed by an existing control, offer a preparatory test for one, or carry a Closed risk forward, load [closed.md](closed.md).

**Floors.** These are High whatever the score, because a revert doesn't undo them or the repo has said so:
- the change touches an area the repo's `RISK.md` names, or changes `RISK.md` itself or `.claude/resistance-engine.json` (which can move it), since that sets which work is High;
- anything that could lose or corrupt data, whether the data is stored already or should have been: deletion, overwrite or truncation, a migration or a change to a stored shape, a reset, a retention change, a write that isn't atomic, and a write path that fails to record what it should (a dropped or partial write, a field or event not saved, a save error swallowed). Lost data can't be recovered by a revert, and data never recorded can't be recovered at all;
- a one-way door: a breaking change to an external contract (a public API's fields, types, status codes or response shape, a webhook, a message format), anything sent out of the system (email, a third party, a model provider), secrets, auth or permissions;
- weakening, skipping or deleting a test of a security, privacy or data rule.

**The class of the whole change is the highest class of any risk in it.** A one-line diff can be High; a large refactor can be Low.

## What each class means

| Class | What you do |
|---|---|
| **Low** | Decide. Log it with its evidence. Carry on. |
| **Medium** | Pick the default you'd defend, apply it, log it, and list it for the owner as *applied unless you object* at the next checkpoint (the spec, the PR, the hand-off). Don't wait for an answer. |
| **High** | Stop and ask the owner, with the risks you found, before you write a spec body or any code (a bug fix on the High fix route asks once the fix is ready). A draft with your own answers filled in, marked unapproved, isn't asking, also when they are away or asked for the whole thing. Until they answer, nothing irreversible happens: no merge, deploy, migration run, message sent or data deleted. Code goes on, on an unmerged branch, only with an approved spec or for a bug fix on the High fix route (`resistance-engine:triaging-work`). |

**Found a flaw?** When someone could use a bug to read, change or destroy what they shouldn't, to gain access, or to take the service down, load [held-flaws.md](held-flaws.md) before you push, file or comment on anything. A held flaw stays in the session until the owner says where it goes.

## Core: run on every assessment

Answer these from the code, not from the request's or the plan's description of itself:

1. **Blast radius.** Who and what is affected if this is wrong: one function, every user, other tenants, people outside the system?
2. **Reversibility.** What does a revert not undo? Stored data, sent messages, deleted records, published versions, clients built against a contract, logged or cached copies.
3. **Evidence and tests.** What shows the current behaviour (file, symbol, test), and which tests would catch this going wrong?
4. **Overlay match.** If the repo has a `RISK.md` (at the root, or at `overlays.risk` in `.claude/resistance-engine.json`), match every path the work touches against its areas.
5. **Commonly missed.** Check the list below; these are the risks a model reviewing its own work tends to pass over.

### Commonly missed by AI

Studies of model-written code and agent incidents keep finding the same gaps. Check each one that the work could contain:

- **The wrong requirement.** Misreading the task is the largest class of bugs in generated code. Restate what the change must do and check it against the code and the request, not against the plan's summary.
- **Edge cases.** Empty, null, zero, negative, very large, duplicate, concurrent, and time-zone inputs.
- **The insecure option.** Given two ways to write something, models pick the insecure one about 45% of the time. Look for missing authorisation checks, hard-coded secrets, unvalidated input reaching a query, shell or path, and weak randomness.
- **Packages that don't exist.** 5–22% of suggested package names are hallucinated. Check each new one in its registry.
- **Tests that pass without proving anything.** A test edited, skipped or marked expected-to-fail to get a green run, a hard-coded special case for a test's input, or a mock of the thing under test.
- **The agent's own actions.** A command run against a shared or production resource: deletion, a reset, a migration, a force-push. Check where a URL or credential actually points before running anything that writes.
- **Overconfidence.** A likelihood or a "this is safe" with no evidence behind it.

For the studies behind each item, load [why.md](why.md).

## Lenses

Each lens is a reference file with the questions for one kind of risk and what makes it High. Load a lens when any of its signals is present, and only then: a lens that doesn't apply costs tokens and invents findings. Signals come from the overlay's mapping, the paths touched, the kind of change, and the words in the request.

| Lens | Load when the work touches | Matters most at | File |
|---|---|---|---|
| Security | auth, sessions, tokens, permissions, secrets, crypto, input that reaches SQL, a shell, a template, a path or `eval` | spec, plan, diff | [lenses/security.md](lenses/security.md) |
| Privacy and data handling | personal data, user content, logging of request data, retention, anything shared with a third party | spec, diff | [lenses/privacy.md](lenses/privacy.md) |
| AI and model | a prompt, model output used as input to anything, agent tools or permissions, model cost or quota | spec, plan, diff | [lenses/ai-and-model.md](lenses/ai-and-model.md) |
| Data integrity and migration | stored shapes, schemas, migrations, backfills, deletion, idempotency, writes that must be atomic | plan, diff | [lenses/data-integrity.md](lenses/data-integrity.md) |
| External contracts | a public API, client-visible fields or errors, webhooks, events, file or message formats, emails or other messages sent out | spec, diff | [lenses/external-contracts.md](lenses/external-contracts.md) |
| Availability and cost | loops over unbounded input, network calls, timeouts and retries, rate limits, paid APIs, background jobs | plan, diff | [lenses/availability-and-cost.md](lenses/availability-and-cost.md) |
| Supply chain | new or upgraded dependencies, lockfiles, build scripts, CI configuration, downloaded tools | plan, diff | [lenses/supply-chain.md](lenses/supply-chain.md) |
| Deployment and operations | deploy, infrastructure, configuration, environment variables, feature flags, scheduled jobs, deferred actions, rollback | plan | [lenses/deployment-and-operations.md](lenses/deployment-and-operations.md) |
| Correctness | behaviour with decisions in it: business rules, boundaries, dates and times, ordering, concurrency | spec, plan | [lenses/correctness.md](lenses/correctness.md) |
| Test integrity | any change to a test file, test configuration, fixtures or mocks, and any plan task that edits a test | plan, diff | [lenses/test-integrity.md](lenses/test-integrity.md) |
| Agent actions | a command the agent will run that writes outside the working tree: databases, cloud resources, git history, deploys, messages | before running it | [lenses/agent-actions.md](lenses/agent-actions.md) |

A repo's `RISK.md` can add lenses of its own; load those the same way.

Depth follows the class. For Low and Medium, one line per lens question that applies is enough. For High, write the full analysis the lens asks for (for the security lens, a threat model), and for a High diff under the security lens also run Claude Code's `security-review` skill where available.

## The risk register

Write every risk you find, whatever its score, so the owner sees what was considered and the plan or the tests can cite it:

| Field | Content |
|---|---|
| `id` | `R1`, `R2`, … unique in the work item |
| Risk | What could go wrong, in one line, with where: "Task 4 changes the cross-user delete test from 404 to 403 (`tests/test_api.py:22`)" |
| Lens | The lens or core question that found it |
| Impact × likelihood | `3 × 3 = 9`, with the evidence for the likelihood |
| Class | Low, Medium or High, and the floor if one applied; or Closed, with the control and the test that proves it (`Closed: MNC<n> @ <commit>` for a control already in the code, as [closed.md](closed.md) says) |
| Mitigation | The control, the default or the test that answers it, or "owner decides" for High |

Order the register by score, highest first. The class of the whole change goes above it with the lenses loaded: `Risk: High (R1, R3). Lenses: security, test-integrity.`

## The assumption log

Record every decision you make in place of the owner, so they can scan them and the retrospective can count which were overturned:

| Field | Content |
|---|---|
| `id` | `A1`, `A2`, … |
| Assumption | The call, in one line: "Search matches title only, case-insensitive" |
| Class | Low, Medium or High |
| Evidence | The file, symbol, test or command output it rests on, or "none" |
| Undo | How to reverse it: "revert", "change the default in `api.py:12`", or for High what can't be undone. In a plan's `## Assumptions` table the **If it changes** column carries it: the tasks and tests affected, and what can't be taken back |

Group Medium entries under **Applied unless you object**, so the owner can find them without reading the Low ones.

In a spec, the log is the assumptions section (`## Assumptions surface` in `specifying-work-items`); a spec keeps no register, only `## Closed risks`, and the register is the plan's `## Risk register`. With no spec, the log is the plan's `## Assumptions` table (`writing-plans`), whose Medium rows `ship` copies into the PR body. With no plan either (a Trivial change), both go in the PR description or the hand-off note.

## Where this runs

| Point | What is assessed | Lenses | Who runs it |
|---|---|---|---|
| Triage (`resistance-engine:triaging-work`) | The request | From its words and the paths it will touch | Inline |
| Specifying | Each assumption and the intent | Those triage loaded, plus any the design adds | Inline; for a High spec, also the `resistance-engine:risk-assessor` agent once the spec is written (`specifying-work-items` step 11) |
| After the plan is written, before it is reviewed | The plan's tasks, commands and tests | Plan-stage lenses, plus those the spec loaded | The `resistance-engine:risk-assessor` agent, for Medium and High (`writing-plans` step 9) |
| Code review, on every change with or without a plan | The actual diff | All whose signals the diff shows; test integrity whenever a test file changed | The code reviewer, given the Closed risks carried from the spec and plan, which it compares with their first approval and puts through the reopen check |
| Before running a command that writes outside the working tree | The command and its target | Agent actions | Inline, before the command runs |

At each point after triage, compare the new class with the recorded one. If it is higher, record the new class and apply its gates from that point: the work goes back to the owner, and the higher tier's steps run before it continues. A bug fix that rises to High is checked for the High fix route first (`resistance-engine:triaging-work`).

**Subagents.** Assess inline by default: a subagent starts cold and re-reads the code. Use a subagent where independence or depth pays for that:
- the plan-stage assessor is always the fresh-context `risk-assessor` agent, because the author of a plan is the worst-placed to see what it skips; a High spec gets the same agent, for the same reason;
- for High work with three or more lenses loaded, run each lens as its own subagent in parallel, each given the work, the core answers and one lens file, then merge their risks into one register. Only the main session can do this: a subagent can't start subagents, so an assessor that is itself a subagent runs its lenses one after another.

## The repo overlay: `RISK.md`

A repo names its own High areas in `RISK.md`, so a one-line change there is never waved through on size:

```markdown
# Risk overlay

| Area | Paths | Lenses | Why |
|---|---|---|---|
| Authentication and sessions | `src/notes/auth/**` | security | Account takeover, cross-user access |
| Stored data shape | `migrations/**`, `src/notes/models.py` | data-integrity | A revert doesn't undo production data |

## Lenses

- **billing**: any change to how amounts are calculated or charged. Ask: who is charged, how much, and how a wrong charge is refunded.
```

An area with no Lenses entry still makes the change High; pick lenses from the signals.

The plugin's `PostToolUse` hook (`scripts/risk-paths.py`) reads this table from the repo root (or `overlays.risk`) and flags every edit under an area's paths, every edit to `RISK.md` itself and every edit to `.claude/resistance-engine.json`, whatever tier triage chose. It sees only files already edited, so still match the paths the work will touch at triage.

## Calibration

The retrospective counts register entries that happened and assumptions that were overturned, by class. Many overturned Low calls mean the bar for Low is too loose: name that kind of change in `RISK.md`. Medium calls never overturned over several retrospectives can be scored with likelihood 1.
