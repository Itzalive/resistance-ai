# Why: skills are split, and how far

Load this when planning a split, when unsure whether a part should be a reference file or a skill of its own, or when someone argues against splitting.

**Why split.**
- The Agent Skills post, "Structure for scale": "When the SKILL.md file becomes unwieldy, split its content into separate files and reference them. If certain contexts are mutually exclusive or rarely used together, keeping the paths separate will reduce the token usage."
- The post's own example is a PDF skill that moved its form-filling instructions to `forms.md`, "trusting that Claude will read forms.md only when filling out a form". The condition is the task, not a keyword.
- The Claude Code docs and the Agent Skills specification both put the SKILL.md ceiling at 500 lines. The specification recommends under 5,000 tokens for the instructions.

**Why 5,000 tokens matters more than 500 lines.**
- After compaction, Claude Code "re-attaches the most recent invocation of each skill after the summary, keeping the first 5,000 tokens of each". A 470-line SKILL.md passes the line limit and still loses its tail in a long session.
- Each skill gets its own 5,000 tokens, within a 25,000-token total. So a short phase skill that loads stage skills keeps the start of each part, where one long skill keeps only its own start.
- The docs' advice follows from this: "put the most important instructions near the top of SKILL.md".

**Why some parts must be skills, not references.**
- A reference file is plain Markdown: it has no frontmatter. Anything that needs its own trigger, `paths`, `context: fork`, `model`, `allowed-tools` or `hooks` has to be a skill.
- Anything a person or another skill should load on its own also has to be a skill.
- A part shared by two skills is safer as a skill than as a file reached through `../`. The relative path depends on how the plugin is laid out when installed, and nothing loads it in a known way.

**Why conditions are tied to steps and files.**
- SKILL.md is not re-read on later turns, and compaction summarises earlier turns.
- A condition like "if the user mentioned X earlier" may no longer be visible when the step comes.
- A step in SKILL.md's list, or a field the skill wrote to a file, is still there to check.

**Why move first and reword later.**
- A split changes where text loads. Rewording changes what the text asks. If both happen in one change and behaviour shifts, the baseline can't say which caused it.
- This is the same reason refactoring and behaviour changes are kept apart in code.

**The costs of splitting too far.**
- Each extra skill adds a listing entry, on every turn, in every session. When the listing overflows its budget (1% of the context window), Claude Code drops descriptions, the least-used skills first.
- Each extra hop is a chance for Claude not to load the part it needs. The best practices warn that Claude may read referenced files only in part, which is why references stay one level deep.
- A part that nearly every run needs gains nothing from moving out. It still loads every time, now through an extra step.

Splitting is worth it when a part is needed only some of the time, or needs its own frontmatter or trigger. It isn't worth it just to make SKILL.md look smaller.

Sources:
- [Equipping agents for the real world with Agent Skills](https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills), Anthropic engineering, October 2025.
- [Claude Code: skills](https://code.claude.com/docs/en/skills).
- [Agent Skills specification](https://agentskills.io/specification).
- [Skill authoring best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices), Anthropic.
