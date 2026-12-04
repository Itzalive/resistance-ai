# Why: some rules belong in scripts and hooks

Load this when deciding whether a rule should be text, a script the skill runs, or a hook.

- **Code is deterministic.** The Agent Skills post says code gives "the deterministic reliability that only code can provide", and a bundled script runs "without loading either the script or the PDF into context". A check done by a script costs no context and gives the same answer every time.
- **Hooks run regardless.** The Claude Code docs, under "Claude stops following a skill", give the fix for "a rule that must hold every time": "move the rule into a hook in a settings file or a plugin's hooks/hooks.json. Claude Code runs that hook when its event occurs, such as before a file edit, whether or not Claude is following the skill."
- **Guidance that needs judgment stays as text.** For guidance Claude "should apply with judgment", the fix is to word it "so it applies to the whole task", because the skill "doesn't re-read the file on later turns".
- **Match freedom to fragility.** The best practices: "Match the level of specificity to the task's fragility and variability". Use exact scripts where "operations are fragile and error-prone", and write scripts that "solve, don't punt", handling errors rather than leaving them to Claude.

The reasoning: a rule stated in text depends on the model reading it, keeping it after compaction and choosing to apply it. A rule that needs no judgment, put in a script or hook, depends on none of these. Text is for what needs judgment.

Sources:
- [Equipping agents for the real world with Agent Skills](https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills), Anthropic engineering, October 2025.
- [Claude Code: skills](https://code.claude.com/docs/en/skills).
- [Skill authoring best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices), Anthropic.
