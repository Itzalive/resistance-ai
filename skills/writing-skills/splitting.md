# Splitting a Skill

Load this when SKILL.md passes 500 lines or about 5,000 tokens, when parts of a skill apply only some of the time, or when you are splitting or merging skills.

For each section, pick the first place that fits:

| Where it goes | When |
|---|---|
| Stays in SKILL.md | Nearly every run needs it: the steps, and the rules that govern them. |
| A reference file | It applies only under a condition SKILL.md can state, or it's long lookup material. Variants that never apply together (one per interpreter, one per risk lens) each get a file. |
| A separate skill | It has its own trigger (a person or another skill loads it alone), two or more skills need it, or it needs its own frontmatter: `paths`, `context: fork`, `model`, `allowed-tools`, `hooks`. Reference files can't carry frontmatter. |
| A script | A regex, schema or program can decide it: a field check, a placeholder scan, a cross-reference check. |
| A hook | It must hold every time, whether or not the skill is followed, at a tool or session event. |
| Dropped | It repeats another file, restates what Claude already does, or fixed a single past incident (that belongs in the commit or the issue). |

How to split without changing behaviour:
1. **Run the baseline first**, with the current skill, on scenarios that exercise each condition you're about to create, including one where none fires.
2. **Move, don't reword.** Moved text keeps its wording, so the move can be checked against the baseline on its own. Rewording (softening emphasis, removing tables) is a separate change with its own run.
3. **Account for every section**: where it went, or why it was dropped. Move the contract tests that pin the text with it.
4. **File issues for what you find**: contradictions between files, stale rules. Don't fix them inside the split.
5. **Re-run the scenarios** against the split skill, and compare with the baseline. `claude plugin eval` on the working tree against the released plugin does this in one suite.

A stage skill doesn't need a lighter version for each tier of work. Its conditional references are the lighter path: the phase skill says which tier applies, and the stage skill loads only what that tier needs.
