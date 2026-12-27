---
name: design
description: "Designs a change that needs decisions first: a feature or a Medium or High work item. Runs the architecture, feature and spec stages to an approved spec."
---

# Design

Turn a change that needs decisions into a spec `build` can plan from. The stages and their gates scale with the risk class triage recorded.

## Steps

1. **Triage.** If the work has no triage record (the epic, feature or spec header, the work item, or the PR description), load `resistance-engine:triaging-work`. Then:
   - **Epic or unclear:** load `resistance-engine:explore`, and stop here.
   - **Small, Trivial, or a Low work item**, and not High, or a bug fix on the High fix route: load `resistance-engine:build`, and stop here.
   - **A lone Medium or High work item, when phase sessions apply** (this session has `create_session`, `run_logs` in `.claude/resistance-engine.json` isn't `main-checkout`, and its own title, from `get_session` with no `session_id`, isn't a phase title `<item> phase: <phase>`), and the work isn't a held flaw: load `resistance-engine:build`, and stop here. Its orchestrator runs the spec stage in a spec session.
   - Otherwise go on.

2. **Architecture**, when an approved epic has no architecture decided yet, or a later stage needs the architecture model changed: load `resistance-engine:defining-architecture`. Skip it for a single work item in a repository with no model.

3. **Features.** For an epic with several features, load `resistance-engine:planning-features` to split and order them. For one feature, load `resistance-engine:specifying-features`: it answers the feature's questions and splits it into work items. Each stage stops for the owner's approval tag (`[FEATURES-APPROVED]`, `[FEATURE-APPROVED]`).

4. **Work item spec.** Load `resistance-engine:specifying-work-items` for each work item, in the feature's order. Its gates follow the recorded class:

   | Class | Spec | Owner | Review |
   |---|---|---|---|
   | Medium | Written in one pass, defaults applied and listed as *applied unless you object* | Reads the list; work doesn't wait | Self-review in a fork, then the `auditor` on the model `resistance-engine:triaging-work`'s "Reviewer models" names (Opus) |
   | High | One pass, stopping after the assumptions for the High questions; who could be harmed, sized to the attacker | Answers the High questions, then approves the whole intent once (`[SPEC-APPROVED]`) | The `risk-assessor` on Opus, then self-review in a fork, then the `auditor` on Opus |

   When phase sessions apply (step 1), load `resistance-engine:build` for each Medium or High work item instead, one at a time in the feature's order: its orchestrator runs the item's spec in a spec session, and comes back here for the next item once the item has shipped.

5. **Hand off.** Put the triage line in the spec header. Then load `resistance-engine:build` for the work item. A High spec goes to `build` only once the owner has approved it. A spec phase session (its title `<item> phase: spec`) stops at the spec's gate instead and doesn't load `build`: it writes and pushes its run record and reports to the orchestrator, as its handover says.

## Throughout

- **When the run stops in this phase** (it waits for the owner's approval or answer, or is abandoned), load `resistance-engine:recording-runs` and write the run record before your final message. A hand-off to another phase in the same session writes none: the skill that ends the run writes it. A phase session writes its own when it finishes its phase, before its hand-over message (`recording-runs`).
- **Re-triage when a stage finds the class is higher** (a spec assumption turns out High, the audit finds a High risk): update the record and apply the higher class's gates from that point. Moving a class down needs the owner.
- **After compaction,** load this skill again. The triage record and the approval tags in the files say which step you're at.
