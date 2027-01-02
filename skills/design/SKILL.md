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
   - **A lone Medium or High work item** that isn't a held flaw, unless `build` step 1 has just sent it here: fetch, and look for the item's spec on the pushed branches (with no remote there is none), by the item's id in a branch or spec file name or by the branch the issue's note names. Load `resistance-engine:build`, and stop here, when that spec's header has a `**Phase sessions:**` line, the fetch fails, you can't settle which spec is the item's, or your own title (`get_session` with no `session_id`) is `<item> orchestrator` or `<item> phase: <phase>`: its step 1 says which session goes on with the item.
   - Otherwise go on.

2. **Architecture**, when an approved epic has no architecture decided yet, or a later stage needs the architecture model changed: load `resistance-engine:defining-architecture`. Skip it for a single work item in a repository with no model.

3. **Features.** For an epic with several features, load `resistance-engine:planning-features` to split and order them. For one feature, load `resistance-engine:specifying-features`: it answers the feature's questions and splits it into work items. Each stage stops for the owner's approval tag (`[FEATURES-APPROVED]`, `[FEATURE-APPROVED]`).

4. **Work item spec.** Load `resistance-engine:specifying-work-items` for each work item, in the feature's order. Its gates follow the recorded class:

   | Class | Spec | Owner | Review |
   |---|---|---|---|
   | Medium | Written in one pass, defaults applied and listed as *applied unless you object* | Reads the list; work doesn't wait | Self-review in a fork, then the `auditor` on the model `resistance-engine:triaging-work`'s "Reviewer models" names (Opus) |
   | High | One pass, stopping after the assumptions for the High questions; who could be harmed, sized to the attacker | Answers the High questions, then approves the whole intent once (`[SPEC-APPROVED]`) | The `risk-assessor` on Opus, then self-review in a fork, then the `auditor` on Opus |

   Medium work waits in one case: when its message suggests phase sessions (step 5), planning waits for the owner's answer to that question.

   In a feature, look for each Medium or High item's `**Phase sessions:**` line before you load the stage for it, as step 1 does for a lone one.

5. **Hand off.** First, once a Medium or High item's self-review and audit have passed, and before the message that asks for `[SPEC-APPROVED]` or lists the Medium defaults, load [references/suggesting-phase-sessions.md](references/suggesting-phase-sessions.md) and follow it: when this session is already large, that message also asks the owner about phase sessions, and the item goes no further until they answer. Load it again when the spec's `**Phase sessions:**` line says `waiting` and names this session. Put the triage line in the spec header. Then load `resistance-engine:build` for the work item. A High spec goes to `build` only once the owner has approved it.

## Throughout

- **When the run stops in this phase** (it waits for the owner's approval or answer, or is abandoned), load `resistance-engine:recording-runs` and write the run record before your final message. A hand-off to another phase in the same session writes none: the skill that ends the run writes it. A phase session writes its own when it finishes its phase, before its hand-over message (`recording-runs`). A session that step 1 stopped, because another session has the item or it can't settle which session does, writes none while it is stopped, and neither does one that has created the item's orchestrator, except with an amendment or a withdrawal: the item's phase sessions are writing that branch, and a second writer loses work.
- **When the owner asks for phase sessions** for a Medium or High work item, at any step, load [references/suggesting-phase-sessions.md](references/suggesting-phase-sessions.md): it says how to record the request, and when they can't run.
- **Re-triage when a stage finds the class is higher** (a spec assumption turns out High, the audit finds a High risk): update the record and apply the higher class's gates from that point. Moving a class down needs the owner.
- **After compaction,** load this skill again. The triage record and the approval tags in the files say which step you're at. For a Medium or High work item, read your own title and the `**Phase sessions:**` line on the pushed branch again first, as step 1 says, even if `build` sent the item here earlier: the owner's answer is there, and may be missing from what you remember.
