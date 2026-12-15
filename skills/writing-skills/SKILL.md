---
name: writing-skills
description: Writes and edits agent skills test-first. Use when creating or changing a skill, or checking one works before release.
allowed-tools: Bash(python3 "${CLAUDE_SKILL_DIR}/scripts/check-skill.py" *)
---

# Writing Skills

A skill is instructions another Claude instance loads when its task calls for it. Writing one is test-driven: run the task without the skill, see what goes wrong, write the smallest text that fixes it, and run it again (red, green, refactor, as for code).

The reason for testing first: a skill written from imagination teaches what you expect to go wrong, not what does. Rules nobody needed still cost tokens on every load, and they make the rules that matter harder to find. If someone questions the baseline run, load [why/test-first.md](why/test-first.md).

Skills live in:
- a plugin: `skills/<name>/SKILL.md`, loaded as `<plugin>:<name>`;
- a project: `.claude/skills/<name>/SKILL.md`;
- personal: `~/.claude/skills/` (Claude Code), `~/.pi/agent/skills/` or `~/.agents/skills/` (pi), `~/.agents/skills/` (Codex).

This skill builds on Anthropic's [skill authoring best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices) and the [Claude Code skills reference](https://code.claude.com/docs/en/skills). Read the live pages when a question isn't answered here.

## When a skill is the right tool

Write a skill for a technique, process or reference that:
- an agent would not reliably do well on its own (the baseline run shows this);
- applies across tasks, not only to one fix;
- needs judgment, so it can't be a script.

Put it somewhere else when it is:
- a one-off solution: the commit message or the issue;
- a project convention every session needs: `CLAUDE.md` or `AGENTS.md`;
- a check that a regex, schema or script can decide: a script the skill runs, or a hook. Text asks; a script or hook enforces.

## The cycle

### RED: run the task without the skill

1. Write two or three scenarios that make the agent do the real task. For a skill that asks for discipline (tests first, a review before a PR), add the pressures that make skipping it tempting: time, sunk cost, an authority telling it to skip.
2. Run each with a fresh agent that does not have the skill. For an edit, run it with the current version of the skill: that is the behaviour you are changing. Run on each model the skill will run on, at its effort level; this plugin runs on Opus 5.5 and Sonnet 5.5, and a skill that works on one can fail on the other.
3. Record what the agent did and the reasons it gave, word for word.

How to write scenarios, run them and grade them: [testing-skills-with-subagents.md](testing-skills-with-subagents.md). Load it before the first RED run.

### GREEN: write the smallest skill that fixes what failed

Address the failures you recorded. Don't add rules for failures you didn't see, except the steps the skill exists to carry. Then run the same scenarios with the skill and check the agent now does the task right.

### REFACTOR: when a run still fails

Ask the agent why before adding text, then fix the cause: see [When an agent doesn't follow a rule](#when-an-agent-doesnt-follow-a-rule). Re-run the scenarios after each fix, including the ones that already passed: a new rule can over-apply.

Edits follow the same cycle. A change that doesn't alter what an agent does, such as a typo, a broken link or a moved file, needs the contract tests, not a run.

### Repeatable suites

Once you know what to check, turn the scenarios into a `claude plugin eval` suite, so anyone can re-run RED and GREEN together and compare an edit with the released skill; the testing reference says how.

## Frontmatter

In Claude Code every field is optional. Set `description`, and set `name` to the directory name.

```markdown
---
name: checking-trust-boundaries
description: Builds a trust-boundary table (each untrusted input, the interpreter it reaches, the control and the test) before code is written. Use when a change lets untrusted input such as request bodies, uploads, webhook payloads or model output reach SQL, a shell, a template, eval or a prompt.
user-invocable: false
---
```

### `name`

Lowercase letters, numbers and hyphens; at most 64 characters; not `anthropic` or `claude`. Match the directory name. Name by what the skill does, verb first: `checking-trust-boundaries`, not `trust-boundary-helper`.

### `description` and `when_to_use`

`description` says what the skill does and when to use it, in the third person, key use case first. Claude reads it, among every other skill's, to decide whether to load this one, so use the words a task would contain: the problem, the symptoms, the file types or tools.

- Say what it does in a phrase, not its steps. Claude can act on a description without loading the body; a description that lists the steps invites that, and the body's detail is lost.
- Routing text is the one place firmer wording can belong: skills tend to under-trigger, so if a trigger scenario shows the skill being skipped, name the situations it was skipped in. Rules about when a step can be skipped belong in the body, not the description.
- `when_to_use` adds trigger phrases or example requests. It is appended to `description` in the listing.
- The listing is in context on every turn, and `description` plus `when_to_use` is cut at 1,536 characters. Keep both short. Other tools cap `description` at 1,024 characters.

For the sources, and why the older "only when, never what" rule changed, load [why/descriptions.md](why/descriptions.md).

### Invocation and execution fields

| Field | What it does | Set it when |
|---|---|---|
| `user-invocable: false` | Hides the skill from the `/` menu. Claude can still load it, and its description stays in the listing. | The skill is a stage another skill loads, or a shared part (see [Composing skills](#composing-skills)). |
| `disable-model-invocation: true` | Only the person can run it, with `/name`. Its description leaves the listing, Claude can't load it, and it isn't preloaded into subagents. | The skill has effects the person must choose to start, such as a release or a deploy. Leave it unset on any skill another skill loads, or the load fails. |
| `context: fork` | Runs the skill in a forked subagent. The skill's text is the subagent's task; it doesn't see the conversation. Set `background: false` to wait for the result in the same turn. | The work is self-contained and its working would crowd the main context, such as an independent audit. |
| `agent` | The subagent type for `context: fork`. | A subagent definition fits the work (its tools, its model). |
| `paths` | Globs, as a YAML list or a comma-separated string. Claude loads the skill automatically only while working with matching files. | The skill applies to one area of the repo, such as a risk lens for `migrations/**`. |
| `allowed-tools` | Tools used unprompted; auto mode still reviews Bash. | It runs its own scripts: `Bash("${CLAUDE_SKILL_DIR}/scripts/check.py" *)`. Grant only those ([why/grants.md](why/grants.md)). |
| `hooks` | Hooks that run while the skill is active, keyed by event (`PreToolUse` and so on). | A check must run every time while the skill is in use. Checks that must always run go in the plugin's `hooks/hooks.json`. |
| `model` | The model for the turn when the skill runs with `/name`, or for its forked subagent. | The skill needs a stronger or a cheaper model than the session's. |
| `effort` | The effort level for the rest of the turn (`low` to `max`). | The skill is deep reasoning (raise it) or mechanical (lower it). A skill another skill loads leaves both unset, as they'd change its caller's turn; set them where a subagent is dispatched. |
| `argument-hint`, `arguments` | Autocomplete hint and named `$arguments` for `/name args`. | The person passes arguments. |

Claude Code silently ignores a field it doesn't recognise; `scripts/check-skill.py` catches misspellings. A claude.ai upload or the Skills API accepts only `name`, `description`, `license`, `compatibility`, `metadata` and `allowed-tools`, and fails on others. pi and Codex read `name` and `description`.

## Writing the body

Claude is already capable. Add only what it doesn't know: this project's process and decisions, and the failures the RED runs showed.

**State each rule plainly, with its reason.** "Write the test first, so you see it fail for the right reason" works better than the same rule in capitals with "no exceptions". The reason lets the agent apply the rule to cases you didn't foresee, and to see when it doesn't apply. Recent models follow instructions closely; wording written to push weaker models (capitals, "critical", "you must") now makes them over-apply a rule. Anthropic's [prompting guidance](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices) gives both points.

**Write at normal volume, without hedges.** Current models read "try to" and "if possible" as permission to do less, and generic caution ("be extra careful") as a reason to think longer without naming a risk. Say "Include a summary"; name the risk and the action ("deletion can't be undone; confirm the IDs first").

**Number steps only where order matters.** For judgment work, state the outcome, the constraints and how to check; a hand-written script for judgment work degrades the output of current models.

**Make checks specific.** "Run the tests and read the output" is a check; "double-check your work" is a ritual that current Opus models over-apply. Ask reviewers for every finding with its confidence and severity, not "only high-severity", which is followed literally. Control thinking depth with the `effort` field, not "think hard" wording.

For what changes on Opus 5.5 and Sonnet 5.5, and when a verification or delegation rule earns its place, load [why/models.md](why/models.md). `/claude-api prompt-audit` audits a skill for dated patterns against the current models.

**Say when a rule applies and when it doesn't.** "For any change to code, write a test first; a docs-only change needs none" is followed better than an absolute rule that the agent then has to argue with.

**Don't write rationalisation tables, red-flag lists, "no exceptions" lists or "the letter is the spirit" lines.** They were written to stop weaker models arguing their way out of a rule. They load on every use, they list excuses the model may not have had, and they make a rule read as absolute where it shouldn't be. If a run shows an agent arguing past a rule, fix it as the next section says.

Before wording a rule more firmly than this, or to explain why these devices were removed, load [why/wording.md](why/wording.md).

**Match the freedom to the risk.** Where many approaches work, describe the goal. Where one wrong step breaks something (a migration, a release), give the exact command or a script, and say "Run", not "See".

**Keep the terms consistent.** One word for each concept, forward slashes in paths, nothing that goes stale on a date.

**One example beats several.** Make it real, complete and in the most relevant language. Don't write the same example in five languages or a fill-in-the-blanks template.

**Use a flowchart only for a decision that isn't obvious** or a loop where an agent might stop early; use a numbered list for steps and a table for reference. Diagrams follow [graphviz-conventions.dot](graphviz-conventions.dot); to show one to a person, run `node "${CLAUDE_SKILL_DIR}/scripts/render-graphs.mjs" <skill-dir>` (`--combine` for one SVG).

## When an agent doesn't follow a rule

Ask the agent that failed: "You had the skill and did X. What in it would have led you to Y?" Its answer usually names one of these causes. Fix them in this order:

1. **It didn't see the rule.** Move the rule into the step it governs, or earlier.
2. **The rule was unclear or had no reason.** State the condition and the reason.
3. **The rule was worded for one moment but governs the whole task.** "Run the tests after every edit", not "Run the tests".
4. **The rule must hold every time and needs no judgment**, such as a log entry, a file's shape, or a check before a PR opens. Move it to a script the skill runs, or to a hook. A hook runs whether or not Claude follows the skill.
5. **It saw, understood and still skipped the rule under a pressure you can name.** Only now, word that one rule more firmly, and re-run every scenario to check it isn't over-applied.

When deciding between text, a script and a hook, load [why/enforcement.md](why/enforcement.md).

## Size and progressive disclosure

Three levels load at different times:
- **The listing** (name and description) is in context on every turn, for every skill.
- **SKILL.md** loads when the skill is used and stays in context after that. It isn't re-read, so a rule for the whole task is written as a standing instruction.
- **Reference files and scripts** load only when SKILL.md sends Claude to them. Scripts run without being read.

Two limits:
- **Under 500 lines** is the documented ceiling for SKILL.md.
- **About 5,000 tokens (roughly 20 KB, `wc -c`) is what survives compaction.** After a long session is compacted, Claude Code keeps only the first 5,000 tokens of each skill. Aim for SKILL.md to fit, and put the steps and the rules that matter most first, so they are what's kept.

Rules for references:
- **One level deep.** SKILL.md links each reference. A reference doesn't send Claude on to another one; Claude may read a nested file only in part.
- **Each reference has a condition in SKILL.md**: "Load `lenses/data.md` when the change alters a stored shape." A reference with no condition is either always needed (put it in SKILL.md) or never needed (delete it). A step counts as a condition: a template used on every run, but only when the plan file is written, can load at that step.
- **Tie conditions to something that outlasts compaction**: a step in SKILL.md's list, or a field the skill writes to a file ("when the plan header says `Trust boundary: changed`"). An earlier turn that set the condition may be gone.
- **A reference over 100 lines starts with a contents list**, so a partial read still shows what's in it.
- Keep reference files inside the skill's directory: beside SKILL.md or in a subfolder (`references/`, or one per topic as this skill's `why/`). Don't point into another skill's directory: load that skill, or make the shared part a skill of its own (see [Composing skills](#composing-skills)).

Saving tokens:
- Point to `--help` rather than listing a tool's flags.
- Name another skill rather than repeating its steps.
- Cut what is obvious from the command or the code.

Run `python3 "${CLAUDE_SKILL_DIR}/scripts/check-skill.py" <skill-dir>` to check these limits and the other mechanical rules in this skill: name, description length, unknown frontmatter fields, broken links, nested references, unlinked files, missing contents lists and emphatic wording. Errors exit 1; `--strict` fails on warnings too. A contract test can run it over the skills it covers.

When a placement decision depends on what is in context and when (the listing, compaction, subagents), load [why/loading.md](why/loading.md). When someone argues a longer, more complete skill is safer, load [why/size.md](why/size.md).

## Splitting a skill

When a skill passes either limit above, or parts of it apply only some of the time, load [splitting.md](splitting.md): where each part goes (SKILL.md, a reference, a skill of its own, a script, a hook, or nowhere) and how to split without changing behaviour. For the sources, and the costs of splitting too far, load [why/splitting.md](why/splitting.md).

## Composing skills

A large process is a small skill that loads others.

- **Phase skills load stage skills.** A phase (`build`) says which stage skill to load and under what condition: "Small: load `resistance-engine:writing-plans`; Trivial: skip it." Stage skills set `user-invocable: false` and leave `disable-model-invocation` unset, so they're out of the `/` menu but the phase skill can load them.
- **A stage's description names what loads it**, in under about 200 characters ("Loaded by the build phase at its plan step").
- **Every phase and stage checks for triage before its first step.** A stage Claude loads from its description then does no harm.
- **Load each stage skill at the step that needs it, not all at the start.** After compaction, all invoked skills share 25,000 tokens, filled from the most recent, so a skill loaded early can be dropped entirely. A phase skill says to load a stage skill again when its step comes after a compaction.
- **Shared parts become small model-only skills.** When two skills need the same procedure (a review log entry, a caller sweep), write it once as a `user-invocable: false` skill and have both load it. Copies drift apart, and a file reached through `../` from another skill depends on the plugin's layout and sits outside both skills' one-level rule. The shared skill's description names what uses it.
- **Shared scripts and data belong to a skill too.** Put them in the `scripts/` of the skill that documents them, and call them as `${CLAUDE_SKILL_DIR}/scripts/<tool>` from that skill, with an `allowed-tools` grant. A shared folder outside any skill has no way to be loaded, no frontmatter to grant its scripts, and leaves each caller to work out its path.
- **Reference a skill by its full name, and say whether it's needed:** "Load `resistance-engine:assessing-risk` before classifying the change" or "For background, see …". Don't @-link a file: that loads it at once, whether it's needed or not.
- **Don't restate what a loaded skill says.** Two copies disagree after the first edit.
- **Use `context: fork` for one-shot work** that should run apart from the conversation, such as an independent audit that returns a verdict. When later rounds have to go back to the same reviewer with its context, have the skill dispatch a subagent instead, so the rounds share it.
- **Use `paths`** for a skill that only matters for some files.

## Checklist

Copy it into a task list for each skill you write or change; finish one skill before starting the next: an untested batch hides which change broke it.

RED
- [ ] Two or three scenarios, with pressures if the skill asks for discipline
- [ ] Run without the skill (for an edit, with the current version); failures and reasons recorded word for word

GREEN
- [ ] `scripts/check-skill.py <skill-dir>` reports no errors, and each warning is fixed or has a reason
- [ ] `name` is lowercase-hyphenated and matches the directory
- [ ] `description` says what and when, key use case first, no step list
- [ ] Invocation fields set for the skill's role (stage, shared part, person-only)
- [ ] Each rule plain and with its reason; mechanical rules in scripts or hooks
- [ ] SKILL.md under 500 lines and about 5,000 tokens, most important first; each reference linked one level deep with its condition
- [ ] Same scenarios run with the skill, and they pass

REFACTOR
- [ ] Each remaining failure asked about and fixed in the order above
- [ ] All scenarios re-run after the last fix

Release
- [ ] `uv run pytest -q` passes, including the contract tests that pin skill text
- [ ] Committed and pushed; run record written (`resistance-engine:recording-runs`); version bumped per `AGENTS.md` if releasing

## Further reading

- `why/`: the evidence behind these rules, one file per topic, each linked above from the section it explains. Load the one for a rule when a case isn't covered here, when the rule seems wrong for your skill, or when you need to explain it.
- [testing-skills-with-subagents.md](testing-skills-with-subagents.md): load before running RED or GREEN scenarios, or when building a `claude plugin eval` suite.
- [examples/CLAUDE_MD_TESTING.md](examples/CLAUDE_MD_TESTING.md): load when comparing versions of one instruction set: a worked campaign.
