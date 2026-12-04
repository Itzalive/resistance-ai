# Why: what Claude Opus 5.5 and Sonnet 5.5 change

Load this when writing or tuning a skill that runs on Claude Opus 5.5 or Claude Sonnet 5.5 (the models this plugin runs on), when choosing a skill's `effort`, or when deciding whether a verification, delegation or severity rule earns its place.

Contents
- Sources
- Both models: wording
- Both models: structure and verification
- Claude Opus 5.5
- Claude Sonnet 5.5
- What this means for a skill

## Sources

Anthropic's per-model migration guide and its prompt-audit guide for dated patterns. Both ship in Claude Code's bundled `claude-api` skill (`shared/model-migration.md`, sections "Migrating to Claude Opus 5.5" and "Migrating to Claude Sonnet 5.5", the Opus 5 section that Opus 5.5 starts from, and `shared/prompt-audit.md`), read here at Claude Code 2.1.336 in December 2026. Run `/claude-api prompt-audit` on a skill for a full audit against the current version; it covers skills and their reference files. The live versions win over this summary.

## Both models: wording

- **Current models follow instructions closely and literally.** The audit guide: "Current Claude models follow instructions more closely and more literally than the models much of this text was written for".
- **Emphasis over-applies, and hedges under-deliver.** Pressure language "causes over-triggering, rigid behavior, and work the task doesn't need". In the other direction, "leftover hedges ('try to', 'if possible') are now read literally as permission to under-deliver". Say "Include a summary", not "Try to include a summary if possible".
- **Register carries over.** "When several instructions are each marked critical, the markers stop carrying information - and the prompt's register becomes the output's register: an anxious prompt produces a cautious, hedging model."
- **Generic caution costs.** "Be extra cautious" makes the model think longer and leave more answers unfinished without naming a risk. Name the risk and the action instead: "Deleting records can't be undone; confirm the IDs first."
- **Emphasis is still allowed for one tested case.** "Emphasis is not banned; it is a tested, scoped fix for one demonstrably underweighted instruction, not a first-draft register."
- **The description is the exception.** "Text whose job is routing - a skill's frontmatter `description`, a trigger block - may legitimately carry calibrated urgency, because skills currently under-trigger; ideally it's tuned against a trigger eval rather than vibes. Text whose job is behavior should explain rather than shout."

## Both models: structure and verification

- **Step-by-step scripts for judgment work degrade output.** "Skills and prompts written for prior models are often too prescriptive for current ones and degrade output quality - the model's own plan usually beats a hand-written script." The fix: "State outcomes, constraints, and how to verify; keep numbered steps only where order truly matters."
- **Once is enough.** Instructions repeated on a cadence were "a retention crutch"; "current models retain a once-stated instruction".
- **Keep what only the author knows.** The audit guide's deletion test is "could the model already know this?". Context, environment facts, the quality bar, "genuinely hard judgment calls, and the *reasons* behind constraints" always stay. Removal candidates are restated defaults, behaviour the model already shows, and workarounds for failures it no longer has.
- **Checks that catch demonstrated failures stay.** "Prohibitions against current, demonstrated failures stay." Safety checks and security reviews are "a control, not a verification ritual". This is why the engine's independent spec audit and final code review stay: the 2026-10-27 retrospective found that they catch real defects.

## Claude Opus 5.5

- **Effort defaults to `medium` on the API**, one level below Claude Opus 5's `high`. "In Anthropic's testing, Claude Opus 5.5 at `medium` exceeds Claude Opus 5 at `high` on coding and knowledge-work evaluations."
- **Lower effort before prompting for less thinking.** "Lower the effort level before adding 'think less' instructions - lowering effort reduces thinking, cost, and latency more reliably than prompting does." At a given level it thinks more per turn than Opus 5, especially at `xhigh` and `max`.
- **It starts from Opus 5's tuning, so re-test Opus 5's rules rather than carrying them over:**
  - Opus 5 verifies its own work unprompted. Instructions that tell it to verify ("a final verification step", "use a subagent to verify", "double-check your answer") caused over-verification, and removing them showed "no capability regression". The audit guide applies the same removal to Opus 5.5, with a re-test.
  - It follows severity filters literally. "Only report high-severity issues" depresses measured recall. Ask for every finding with its confidence and severity, and filter in a separate pass.
  - It delegates to subagents readily. Standing mandates ("fan out by default") multiply cost; say when to delegate instead.
  - It can widen a task's scope. The guide gives a scope-discipline instruction ("Deliver what the user asked for, at the scope they intended ...") for when that shows up.
- **Gains:** it is "much less likely than Claude Opus 5 to state a figure or cite a source the inputs don't support". In code review it "catches more bugs with fewer false alarms".

## Claude Sonnet 5.5

- **Effort levels are recalibrated.** The default stays `high`, but a level doesn't produce the same amount of thinking as on Sonnet 5. The starting points are `medium` for agentic coding and multistep tool use, and `low` for chat, generation, classification, extraction and search.
- **Prompts asking for less thinking do little.** "From `medium` up, ... a system-prompt request to think less has almost no effect at those levels."
- **At `low` it may skip verification.** "Mostly at `low` effort, the model sometimes reports a code change as done without a check that exercises it." The guide gives a specific instruction for this: run the project's tests, type-checker or build before reporting a change done. A syntax-only check doesn't count, and if no real check can run, say so.
- **It follows tool discouragement literally, and may not reach for a skill.** On chat and knowledge-work tasks it "sometimes answers from its own knowledge ... when a connected tool, skill, or internal search would serve better". Remove "only use tools when strictly necessary" and "minimize tool calls".
- **Text after tool results can read as prompt injection.** A message "placed directly after a tool result, or inside a `tool_result` block, can be read as a prompt-injection attempt". Harness text added after the tool results on every step can cause this. An occasional reminder rarely does.
- **Remove workarounds for what improved.** It "uses connected tools more reliably", declines fewer benign requests and holds a role better. So "do not be lazy" and retry shims come out.

## What this means for a skill

- Write each rule at normal volume, with its reason. In the body, use no hedges and no generic caution.
- Make the `description` specific, with the words a task would contain. If tests show the skill under-triggering, firmer trigger wording in the description is legitimate. Test it with a trigger scenario.
- Number steps only where order matters. For judgment work, give the outcome, the constraints and how to check.
- Write checks as specific checks ("run the tests and read the output"), not rituals ("double-check"). Keep a review where evidence shows it catches defects.
- Ask reviewers for all findings with confidence and severity, not "only high-severity".
- Control thinking with the `effort` field, not with "think hard" or "think less" wording. A skill a Sonnet 5.5 subagent runs at `low` needs its checks spelled out.
- If a hook injects text after tool calls, keep it rare; on Sonnet 5.5, text after every tool result can be read as an injection.
- Test on both models. A skill that works on Opus 5.5 at `medium` may need its checks spelled out for Sonnet 5.5 at `low`.
