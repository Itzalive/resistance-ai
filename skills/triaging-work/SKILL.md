---
name: triaging-work
description: Classifies a change's risk, then its size, and records where it starts and which gates apply. Loaded at step 1 of every phase and stage.
user-invocable: false
---

# Triaging Work

Process exists to manage risk, so risk decides how much of it a change gets: whether a spec is written, how much the owner is asked, and whether the spec audit and survivability run. Size decides only where the work enters and how it is split. A one-line change to session handling gets more process than a hundred-line refactor.

## Steps

1. **Classify the risk.** Load `resistance-engine:assessing-risk` and classify the whole change from the code it will touch (core questions, the repo's `RISK.md`, the lenses its signals call for). Low, Medium or High.
2. **Size it.** Pick the first row that fits:

   | Size | Looks like | Phase | Enters at |
   |---|---|---|---|
   | Epic or unclear | The scope or the users aren't settled, or it spans several features | `explore` | `specifying-epics`, once the scope is settled |
   | Feature | Several work items that ship together | `design` | `specifying-features` (`planning-features` first when there are several features) |
   | Work item | One behaviour with decisions to make about it | `design` when Medium or High; `build` when Low | `specifying-work-items` when Medium or High; `writing-plans` when Low |
   | Small | One bug or one behaviour, with nothing left to decide | `build` | `writing-plans` |
   | Trivial | A mechanical edit in one place: a typo, a rename, a config value, a one-line fix | `build` | Straight to the change, no written plan |

   High work goes to `design` whatever its size, since it needs a spec. The exception is a bug fix: once `debugging` has confirmed the cause of a High one, load [high-fix.md](high-fix.md) and check its seven conditions. A fix that meets them takes the **High fix route**: it goes to `build`, and the owner approves the finished fix instead of a spec. A bug goes to `resistance-engine:debugging` first, then takes the row its fix fits. If you were loaded from a phase or stage that isn't the one named, load the named phase (`resistance-engine:explore`, `resistance-engine:design` or `resistance-engine:build`).

   **Decisions found while planning.** A behaviour decision that `writing-plans` finds in a change with no spec is handled by its *Open decisions and assumptions* rule, and the work stays in `build` unless that rule sends it back to `design`. A Low plan with a Medium assumption becomes Medium: record the new class and apply the Medium gates from there (the plan's `risk-assessor` and self-review, and survivability), without moving to `design`.
3. **Apply the class's gates** from the table below. Where the class and the size disagree, the class wins: a Trivial change that is High still gets a spec, saying who could be harmed and how (for a High security, privacy or AI lens, the attacker and their access) and what must never happen, with the controls in the design, and the owner's answer before anything irreversible. The High fix route is the one exception.
4. **Record the triage** before loading the next skill, as one line:

   `Triage: Small. Risk: Medium. Lenses: external-contracts. Starts at: writing-plans.`

   Write it where later stages read it: the work item (issue), the spec's or epic's header, or the plan's **Risk** line. Repeat it in the hand-off: the PR description, or your final message when there is no spec, plan or PR. A line that appears only in a mid-run message is lost at compaction, and nothing later can read it. A held flaw's line goes only in the hand-off (`resistance-engine:assessing-risk`, `held-flaws.md`).
5. **Tell the owner in one line and start.** Don't ask whether to proceed unless the class is High and the work isn't on the High fix route.

## Gates by class

| Step | Low | Medium | High |
|---|---|---|---|
| Spec | None | `specifying-work-items` only when the work has behaviour decisions (not when they surface while planning with no spec: step 2); written in one pass with defaults applied | None on the High fix route. Otherwise `specifying-work-items`, whatever the size, saying who could be harmed and how (for a High security, privacy or AI lens, the attacker and their access) and what must never happen; the controls go in the design |
| Owner | Reads the Low entries in the PR | Reads the *applied unless you object* list at the spec, the plan's `## Assumptions` or the PR; work doesn't wait | Answers the High questions and approves the spec before anything irreversible. On the High fix route, approves the finished fix before it merges |
| Spec review | — | Self-review in a fork, then the `auditor` on Opus (`APPROVED - INDEPENDENT AUDIT`) | The `risk-assessor` on Opus, then self-review in a fork, then the `auditor` on Opus. None on the High fix route |
| Plan | `writing-plans` unless Trivial | `writing-plans` | `writing-plans`, with the trust-boundary table when a lens found untrusted input reaching an interpreter |
| Plan review | `check-plan.py` | The `risk-assessor` on Opus, then `check-plan.py`, then one self-review pass in a fork (`writing-plans` steps 9 and 10) | The same |
| Tests | Decided per task in the plan (`writing-plans`' testing guide); for a Trivial change, `build`'s step 4. A test only where it proves behaviour; none for docs, comments or config | The same | The same |
| Code review | `reviewing-code`, every change: a fork self-check, then the `code-reviewer` on Opus | The same | The same, plus Claude Code's `security-review` where the security lens is loaded |
| Survivability | Skipped | `survivability` | `survivability`, both lanes in full |

Code review runs on every change, whatever its tier: it is where a change triaged too low is caught, because the reviewer reclassifies from the diff.

## Reviewer models

Self-review runs in a conversation fork (the Agent tool with `subagent_type: fork`) right after drafting: it reuses the cached context and returns only its findings, which you apply. If forks are unavailable, self-review in context. Independent reviews run in the plugin's read-only agents, with the model set on each call from the recorded class:

| Review | Low | Medium | High |
|---|---|---|---|
| Spec audit (`auditor`) | no spec | `opus` with a `sonnet` auditor beside it (trial) | `opus` with a `sonnet` auditor beside it (trial) |
| Spec: `risk-assessor` | not run | not run | `opus` |
| Epic, architecture, feature-map and feature audit (`auditor`) | `sonnet` | `sonnet` | `opus` |
| Plan: `risk-assessor` | not run | `opus` | `opus` |
| Code review (`code-reviewer`) | `opus` | `opus` | `opus` |

Use these aliases, never model IDs. Where `.claude/resistance-engine.json` sets `reviewer_models.<class>` (`low`, `medium` or `high`), that model replaces the audit and risk-assessor (spec and plan) model for its class, never the code reviewer's. Log every independent review with `--risk-class`, so findings can be compared by model and class.

The spec audit pair (`opus` with a `sonnet` auditor beside it) runs on every work-item spec audit as a trial, not a new default: `opus` stays the audit's model, and `specifying-work-items`' `references/audit.md` defines the trial and what decides whether the pair stays.

When an audit finds a risk above the recorded class, re-triage (below) and run the audit again with the new class's model.

## Re-triage

Triage is a first guess from what the request says. When a later stage finds the class is higher (a spec assumption turns out High, a plan touches a `RISK.md` path, the reviewer escalates from the diff), update the record and apply the higher class's gates from that point: write the spec or threat model the new class needs before the work continues. A bug fix that rises to High is checked for the High fix route first ([high-fix.md](high-fix.md)). A Medium decision found while planning with no spec is the exception in step 2: the plan's `## Assumptions` carries it, and no spec is written. A High decision found while planning a change that has a spec, that can't be undone cheaply, accepts a risk or binds other work is signed off by the owner in the design, and the plan's **Risk** line rises to High, with the threat model the new class needs in the design; only a decision that changes behaviour goes back to the spec as an amendment (`writing-plans`, "Open decisions and assumptions"). Moving a tier down needs the owner's agreement, since the higher tier's gates were the guard against a misread.

A repo can raise the floor for kinds of change in `RISK.md`: an area listed there makes any change to it High, so it never enters below the work-item tier.
