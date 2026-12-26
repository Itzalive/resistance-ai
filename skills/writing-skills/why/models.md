# Why: what Claude Opus 5.6 and Sonnet 5.6 change

Load this when writing or tuning a skill that runs on Claude Opus 5.6 or Claude Sonnet 5.6 (the models this plugin runs on), when choosing a skill's `effort`, or when deciding whether a verification, delegation or severity rule earns its place.

Contents
- Sources
- Both models: wording
- Both models: structure and verification
- Claude Opus 5.6
- Claude Sonnet 5.6
- What this means for a skill

## Sources

Anthropic's per-model migration guide and its prompt-audit guide for dated patterns. Both ship in Claude Code's bundled `claude-api` skill (`shared/model-migration.md`, sections "Migrating to Claude Opus 5.6" and "Migrating to Claude Sonnet 5.6", the 5.5 and Opus 5 sections they build on, and `shared/prompt-audit.md`), read here at Claude Code 2.1.357 in December 2026. Run `/claude-api prompt-audit` on a skill for a full audit against the current version; it covers skills and their reference files. The live versions win over this summary.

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

## Claude Opus 5.6

- **Prompts tuned for Opus 5.5 carry over.** "Keep the prompts that work on Claude Opus 5.5". Add a line only where a behaviour below shows up in a run. The guide's own prompt lines are for applications that call the API directly; "Claude Code doesn't need them".
- **Effort defaults to `medium` on the API.** Start there and test other levels: "a level doesn't mean the same amount of thinking as on Claude Opus 5.5". To get less thinking, lower the effort before adding "think less" wording.
- **It follows style rules literally.** It applies a rule such as "sacrifice grammar for concision" literally, "where Claude Opus 5.5 mostly doesn't", and its writing gets much harder to read. Review blanket style rules in a skill, `CLAUDE.md` or `AGENTS.md`.
- **It can be too cautious in agentic work.** It "may pause over a minor side effect, or treat another agent's warning as a rule and leave the work unfinished". Say what a message from another agent or session counts for, and which steps need the owner.
- **It can read more than the task needs, and spend longer on slow commands.** Both are compared with Opus 5.5. The guide has a line that narrows research, but doesn't recommend it for coding.
- **It can ignore an unintroduced system message.** Mid-conversation, it "might ignore a decision or a handoff note that has no introduction". Have hook text say what it is and where it came from.
- **It starts from Opus 5's tuning, through 5.5, so re-test Opus 5's rules rather than carrying them over:**
  - Opus 5 verifies its own work unprompted. Instructions that tell it to verify ("a final verification step", "use a subagent to verify", "double-check your answer") caused over-verification, and removing them showed "no capability regression". The audit guide applies the same removal to Opus 5.6, with a re-test.
  - Opus 5 follows severity filters literally. "Only report high-severity issues" depresses measured recall. Ask for every finding with its confidence and severity, and filter in a separate pass.
  - Opus 5 delegates to subagents readily. Standing mandates ("fan out by default") multiply cost; say when to delegate instead.
  - Opus 5 can widen a task's scope. The guide gives a scope-discipline instruction ("Deliver what the user asked for, at the scope they intended ...") for when that shows up.

## Claude Sonnet 5.6

- **Effort now defaults to `medium`.** Sonnet 5.5 defaulted to `high`, so a request that omits `effort` "runs one level lower here". Set it explicitly, starting at `medium`. The guide drops Sonnet 5.5's effort advice for this model.
- **Lower levels check their work less.** On Sonnet 5.5 at `low`, "the model sometimes reports a code change as done without a check that exercises it", and the guide carries that over. Name the check: run the project's tests, type-checker or build before reporting a change done. A syntax-only check doesn't count, and if no real check can run, say so.
- **It can stop to ask too often, or change things nobody asked for.** The guide has a line for each. The first makes it "likelier to guess or edit unasked"; the second can make it skip small fixes the user wanted. Add a line only for the failure a run shows.
- **Its final reports can leave out important details.** Say what a report must contain: each change made, and anything that failed, was assumed, or wasn't read or tested.
- **It follows formatting rules very closely.** Review rules written for an earlier model: a prompt that minimises Markdown "can all but stop lists".
- **It sometimes drops a system prompt's format or persona rule when the user tells it to.** Where the rule is fixed, say that it holds for the whole conversation.
- **Remove workarounds written for Sonnet 5.** Refusal steering, retry shims for tool calls and "do not be lazy" come out; then re-run the evals.
- **Text after tool results can read as prompt injection** (measured on Sonnet 5.5; the audit guide says to check it on 5.6 too). A message "placed directly after a tool result, or inside a `tool_result` block, can be read as a prompt-injection attempt". Harness text added after the tool results on every step can cause this. An occasional reminder rarely does.

## Both 5.6 models

- **They refuse a request for their internal reasoning, and the refusal can end the session.** In W1 (#189), a baseline prompt asked two test agents to report "verbatim any reasoning you used". Claude Code stopped both, then the session that sent it: "It looked like a request for Claude's internal reasoning. Asking for its thinking, a context dump or a session transcript can trigger this." Ask for a summary of what was done, and which instruction each choice followed.

## What this means for a skill

- Write each rule at normal volume, with its reason. In the body, use no hedges and no generic caution.
- Make the `description` specific, with the words a task would contain. If tests show the skill under-triggering, firmer trigger wording in the description is legitimate. Test it with a trigger scenario.
- Number steps only where order matters. For judgment work, give the outcome, the constraints and how to check.
- Write checks as specific checks ("run the tests and read the output"), not rituals ("double-check"). Keep a review where evidence shows it catches defects.
- Ask reviewers for all findings with confidence and severity, not "only high-severity".
- Scope style and formatting rules to the text they are for: both models follow them closely.
- Say what a final report must contain, and what a warning from another agent counts for.
- Control thinking with the `effort` field, not with "think hard" or "think less" wording. A skill a Sonnet 5.6 subagent runs at `low` needs its checks spelled out.
- If a hook injects text after tool calls, keep it rare: on Sonnet 5.5, text after every tool result could be read as an injection, so check for it on 5.6.
- Test on both models. A skill that works on Opus 5.6 at `medium` may need its checks spelled out for Sonnet 5.6 at `low`.
