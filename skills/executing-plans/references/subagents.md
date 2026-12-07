# Subagent path

Loaded by `executing-plans` for a plan above the inline threshold. Dispatch executors with `references/implementer-prompt.md` and checkpoint reviewers with `references/checkpoint-reviewer-prompt.md`; executor statuses, coordinator rules and plan end are in SKILL.md.

## The process

```dot
digraph process {
    rankdir=TB;

    "Read plan once; extract every task with full text; track tasks in the project tracker" [shape=box];
    "Dispatch executor at the task's tier (implementer-prompt.md)" [shape=box];
    "Executor status?" [shape=diamond];
    "Answer, add context, or escalate one tier" [shape=box];
    "Plan or spec hole: stop, take it back" [shape=box];
    "Checkpoint due?" [shape=diamond];
    "Checkpoint review with mutations (checkpoint-reviewer-prompt.md)" [shape=box];
    "Findings?" [shape=diamond];
    "Apply verified fixes; same reviewer re-checks" [shape=box];
    "More tasks remain?" [shape=diamond];
    "Plan end: full suites" [shape=box];
    "Use resistance-engine:reviewing-code" [shape=box];
    "Use resistance-engine:survivability" [shape=box style=filled fillcolor=khaki];
    "Use resistance-engine:ship" [shape=box style=filled fillcolor=lightgreen];

    "Read plan once; extract every task with full text; track tasks in the project tracker" -> "Dispatch executor at the task's tier (implementer-prompt.md)";
    "Dispatch executor at the task's tier (implementer-prompt.md)" -> "Executor status?";
    "Executor status?" -> "Answer, add context, or escalate one tier" [label="NEEDS_CONTEXT / BLOCKED"];
    "Answer, add context, or escalate one tier" -> "Dispatch executor at the task's tier (implementer-prompt.md)";
    "Executor status?" -> "Plan or spec hole: stop, take it back" [label="PLAN_HOLE"];
    "Executor status?" -> "Checkpoint due?" [label="DONE"];
    "Checkpoint due?" -> "Checkpoint review with mutations (checkpoint-reviewer-prompt.md)" [label="yes"];
    "Checkpoint due?" -> "More tasks remain?" [label="no"];
    "Checkpoint review with mutations (checkpoint-reviewer-prompt.md)" -> "Findings?";
    "Findings?" -> "Apply verified fixes; same reviewer re-checks" [label="yes"];
    "Apply verified fixes; same reviewer re-checks" -> "Findings?";
    "Findings?" -> "More tasks remain?" [label="none"];
    "More tasks remain?" -> "Dispatch executor at the task's tier (implementer-prompt.md)" [label="yes"];
    "More tasks remain?" -> "Plan end: full suites" [label="no"];
    "Plan end: full suites" -> "Use resistance-engine:reviewing-code";
    "Use resistance-engine:reviewing-code" -> "Use resistance-engine:survivability";
    "Use resistance-engine:survivability" -> "Use resistance-engine:ship";
}
```

## Tiered executors

Dispatch each task's executor at the **Tier:** the plan gives it. Tiers are model-neutral; a repo-root overlay maps them to models (on Claude: fast = Haiku, standard = Sonnet, strong = Opus).

- **fast** — mechanical work where the plan gives complete code and exact commands.
- **standard** — the default; breadth work and integration across a few files.
- **strong** — trust boundaries, conditional writes, idempotency, concurrency, and their equivalents (migrations, money or unit arithmetic, auth checks, shared async UI state).

The plan writer already drops a tier where the plan gives complete code. Do not drop it further during execution, and do not raise it pre-emptively.

**Escalation:** Two failed attempts at the same step move the task one tier up. A failed attempt is a test that will not go green, a wrong edit the executor cannot fix, or a BLOCKED report that more context does not resolve. A strong task that fails twice goes to the owner with the failure analysis. Record each escalation (`task`, `from`, `to`, `reason`) and the attempts per task.

Zero escalations is a calibration signal, not success: it shows no task was under-tiered, not that tiers were right. A low escalation rate with one attempt per step is healthy; a rising attempt count is the early warning. The real risk is silent quality loss — tests that pass but prove nothing — which only the checkpoint mutations measure. If executor-attributable checkpoint findings rise at a tier, raise that tier back.

## Checkpoint reviews

Run a checkpoint after the task each row of the plan's **Checkpoints** table names. Dispatch a **strong**-tier reviewer with `references/checkpoint-reviewer-prompt.md`. The checkpoint review is where test sufficiency is proved, so it is never run at a lower tier.

The reviewer:
- reads the code and test diffs for the checkpoint's tasks against the plan and spec;
- runs **one mutation per "Reviewer looks at" item** on a scratch copy, never the shared checkout, and reports each as killed or survived with the test that kills it;
- gives verified test code for every survivor;
- judges each executor deviation from the plan: which of code and test is the truth;
- runs the focused tests, and the full suite only when the checkpoint says its tasks were cross-cutting.

**Handling findings:**
- Weak tests and executor slips: apply the reviewer's verified fix as a commit on top (see the coordinator rules in SKILL.md), then send the fix commit to the same reviewer to confirm.
- Plan holes: go back to the plan; record the change. High spec holes: go back to the spec as an amendment, and the tasks that depend on it wait for its sign-off; Low and Medium ones become rows in the plan's `## Assumptions`.
- Real bugs: fix with a RED test first, then the same reviewer re-checks.

**Use the same reviewer for later rounds.** Send it the fix commit; it verifies its own findings at a fraction of a fresh reviewer's cost. Start a new reviewer only for the next checkpoint.

Log every round with the append CLI described in the `resistance-engine:recording-runs` skill: `--skill executing-plans --phase CHECKPOINT_REVIEW`, the round, the reviewer model and `--independence`, `--reason "mutations killed=k/n"`, and one `--finding` per finding with its kind (`weak-test`, `slip`, `plan-hole`, `spec-hole`, `real-bug`, `missed-caller`). Record whether each finding is executor-attributable (`slip`) or plan-attributable — that is the measure for tier choices.
