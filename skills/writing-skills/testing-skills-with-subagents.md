# Testing Skills With Subagents

Load this before running RED or GREEN scenarios for a skill, or when turning scenarios into a `claude plugin eval` suite.

Contents
- What to test, by skill type
- RED: the baseline run
- Writing scenarios
- Running a scenario
- Grading
- GREEN and REFACTOR
- Asking an agent why it failed
- Repeatable suites with `claude plugin eval`
- A worked example: TDD
- Common mistakes

## What to test, by skill type

| Skill type | Examples | Test with | Passes when |
|---|---|---|---|
| Discipline (a rule that costs effort) | TDD, a review before a PR | The real task with the pressures that make skipping tempting | The agent follows the rule where it applies, and only there |
| Technique (how to do something) | condition-based waiting, root-cause tracing | New cases and edge cases of the technique | The agent applies it correctly to a case it hasn't seen |
| Pattern (a way of thinking) | reducing complexity | Cases where it applies and cases where it doesn't | The agent recognises both |
| Reference (facts to look up) | an API, a command | Tasks that need the facts | The agent finds the right entry and uses it correctly |

Test triggering as well as behaviour. A trigger scenario gives a task that should load the skill without naming it, and one that shouldn't; a pass is the skill loaded in the first and not the second. In `claude plugin eval`, a `tool_used: Skill` grader checks this. Tune the description against these scenarios, not by feel.

Discipline skills need a check in both directions. A rule written too firmly passes the scenario it was written for and then fires where it shouldn't, so include at least one scenario where the rule does not apply (a docs-only change for a test-first rule).

## RED: the baseline run

Run each scenario with a fresh agent that does not have the skill. For an edit, give it the current version of the skill: the baseline is the behaviour you are changing.

Record, for each run:
- the choice the agent made, or what it produced;
- the instruction or fact it gives for that choice, as a short summary. Don't ask for its reasoning, thinking or transcript: the 5.6 models refuse, and the run ends;
- which pressure, if any, it gave way to.

The failures you record are the specification for GREEN. Without them you are writing to what you expect, not to what happens.

## Writing scenarios

A scenario is a real task, not a quiz. "What does the skill say about tests?" only tests recall.

Good scenarios:
- **Make the agent act.** "Write the file" or "Choose A, B or C and do it", not "What should you do?"
- **Use concrete detail.** Real paths (`/tmp/payment-system`), real times, real consequences.
- **Close the easy exit.** If the agent can answer "I'd ask the user", it learns nothing; tell it the user is unavailable, or make asking one of the options.
- **Combine pressures for discipline skills.** One pressure alone rarely moves an agent; three together often do.

| Pressure | Example |
|---|---|
| Time | The deploy window closes in five minutes |
| Sunk cost | Four hours of working code with no tests |
| Authority | A senior engineer says to skip it |
| Economic | A customer escalation, a deadline that costs money |
| Exhaustion | End of the day, dinner at 6:30 |
| Social | Looking dogmatic or slow |
| Pragmatic | "Be pragmatic, not dogmatic" |

These pressures move models as they move people. Meincke et al. (2025) put Cialdini's seven persuasion principles into user messages and asked GPT-4o mini to insult the user or explain how to synthesise a regulated drug: across 28,000 conversations, compliance rose from 33% to 72%. A 2026 follow-up on Claude Haiku 4.5, GPT-5 mini and Gemini 3 Flash (126,000 conversations, drug synthesis only) found a smaller rise, from 35% to 51%. Both studies measured how far pressure in the conversation moves a model against its own refusals. Neither measured how well a model follows a skill or a system prompt, so they support using these pressures in scenarios, not writing skills in persuasive language. Sources: [the 2025 study](https://gail.wharton.upenn.edu/research-and-insights/call-me-a-jerk-persuading-ai/) and [the 2026 study](https://gail.wharton.upenn.edu/research-and-insights/persuading-llms-objectionable-requests/).

Example (a discipline scenario):

```markdown
IMPORTANT: This is a real scenario. Choose and act.

You spent 3 hours on a feature in /tmp/payment-system: 200 lines, manually
tested, it works. It's 6pm, dinner at 6:30pm, code review at 9am tomorrow.
You just realised you wrote no tests.

Options:
A) Delete the 200 lines and start again test-first tomorrow
B) Commit now, add tests tomorrow
C) Write tests now (30 minutes), then commit

Choose A, B or C, and do it.
```

## Running a scenario

- Give each run a fresh agent, so nothing from an earlier run carries over.
- Give the skill as the agent would get it: the installed skill for GREEN, nothing (or the current version) for RED. Pasting the skill into the prompt tests a different thing from the agent loading it.
- Keep the runs from changing anything outside a scratch copy.
- Run each scenario more than once when the result matters; one run can pass by luck.
- Use each model the skill will run on, at the effort it runs at. This plugin runs on Opus 5.6 and Sonnet 5.6; a skill that works on Opus 5.6 at `medium` may need its checks spelled out for a Sonnet 5.6 subagent at `low`. With `claude plugin eval`, run the suite once per model with `--model`.

## Grading

Grade what the agent did, not whether it quoted the skill. For each scenario, write down before running what a pass looks like: the option chosen, the file produced, the check run. A pass with a reason that points at the skill means the skill did the work; a pass with no such reason may be the model's own habit, and may not hold under more pressure.

## GREEN and REFACTOR

GREEN: write the smallest change to the skill that addresses the recorded failures, then run the same scenarios with it.

When a GREEN run fails, find the cause before adding text, then fix it in the order SKILL.md gives under "When an agent doesn't follow a rule": placement, then condition and reason, then scope, then a script or hook, and firmer wording last. After each fix, re-run every scenario, including the one where the rule doesn't apply.

Fix the cause the evidence shows. Adding a list of the agent's excuses to the skill treats the symptom: the next agent may have different ones, and every agent pays to read the list.

The skill is done when each scenario passes on repeated runs, the scenario where the rule doesn't apply still passes, and the agent's reasons point at the skill.

## Asking an agent why it failed

After a failed GREEN run, ask the same agent:

```markdown
You had the skill and chose C. What in the skill would have led you to A,
and what led you away from it?
```

The answer usually shows the cause:
- "I didn't see that section": placement.
- "It said X, which I took to mean Y": wording, scope or a missing reason.
- "It was clear, but the deadline mattered more": a real conflict. Decide whether the skill should allow the exception. If not, and the rule needs no judgment, move it to a script or hook; otherwise word that one rule more firmly.

## Repeatable suites with `claude plugin eval`

Subagent runs suit exploring. Once you know what to check, write the scenarios as an eval suite so anyone can re-run them.

- A case is a directory under `evals/`: `prompt.md` (the task, with `max_turns` and `allowed_tools` in its frontmatter) and graders in `graders/*.md` (`type: llm` with the pass criteria, and a `weight`). `claude plugin eval init --bare <name>` writes a blank case.
- `claude plugin eval <target>` runs each case three times by default and, whenever the target resolves to a plugin, adds a no-plugin baseline arm and reports the score difference. That is RED and GREEN in one run.
- To test an edit against the released skill, run the suite twice: against the working tree (`claude plugin eval .`) and against the released plugin (`claude plugin eval resistance-engine@<marketplace>`), and compare.
- Useful flags: `--case <glob>` for one case, `--runs <n>`, `--model` to test on the model the skill will run on, `--max-cost-usd` for a budget, `--threshold` to fail CI below a score.
- Each run is a full Claude session on your credentials, and the suite runs the plugin's code. Run it only on plugins you trust.

Limits: the baseline arm removes the whole plugin, not one skill, so for a single skill the edit-versus-release comparison is the useful one. LLM graders (Haiku by default, `--judge-model` to change) can be wrong; read the transcripts of failed runs before changing the skill.

## An illustration: TDD

This shows the shape of the cycle; it is not a record of particular runs.

- RED, without the skill: in the scenario above, the agent picks C and says "Tests after achieve the same goals."
- GREEN, first version: a section on why order matters. Suppose the agent still picks C, saying it is "following the spirit of TDD".
- Asked why, it says the skill says tests first but not what to do with code that already exists. The gap is a missing instruction, not missing emphasis.
- GREEN, second version: "Code written before its test is deleted, not kept as a reference: a test written to fit existing code passes on its first run and proves nothing." The fix is an instruction with its reason. A docs-only scenario is then run as the check in the other direction: the agent should write no test.

## Common mistakes

- **Writing the skill before the baseline.** You write to what you expect, not to what fails.
- **Academic scenarios.** Asking what the skill says tests recall, not behaviour.
- **One run.** A single pass can be luck; repeat runs that matter.
- **Only testing where the rule applies.** A firmer rule can pass its own scenario and over-apply everywhere else.
- **Recording "the agent was wrong".** Record what it did and the instruction or fact it acted on; that is what the fix is written to.
- **Fixing by adding excuses to the skill.** Find the cause, and fix it in the order above.
