# Mutation tools configured per language (#27, #47 step 10 C3b)

Triage: Work item. Risk: High. Lenses: test-integrity, supply-chain, agent-actions. Starts at: specifying-work-items.
Status: draft. Assumptions surface presented; waiting for the owner's answers to Q1–Q3 and approval of this section.

## Assumptions surface

**Request.** `survivability`'s mutation lane runs a mutation tool the repository has configured, scoped to the changed files and capped, and maps the tool's results to the first slate. `configure` detects the repository's languages, proposes a tool for each and records the choice in `.claude/resistance-engine.json`. Where no tool applies, the hand-applied slate stays. A configured tool that isn't installed fails loudly (#27 and its 2026-12-09 comment).

**Why it is High.** `skills/configure/**` (including `schema.json` and `check-defaults.py`) is a `RISK.md` area. The change also alters what the survivability gate measures (test-integrity).

### Blocking questions (High)

- **Q1. Do automated mutants replace the hand slate or add to it?** This changes what the gate proves, so it's yours to decide.
  - (a) Replace: for files a tool covers, the tool's run is the slate.
  - (b) Add (**recommended**): the tool runs, and the hand probes still target each changed decision point. A tool reports many mutants per file, but it doesn't aim at the decisions this diff changed, and a project's tool config often excludes code.

  The first slate then needs one meaning. The recommendation: `--first-slate` stays the hand slate, the tool's killed/total goes in `--reason` as `tool_killed=k/n`, and any tool survivor in a changed line fails round 1 the same way a hand survivor does.
- **Q2. Shards and #135.** The request touches two skills, and both halves land in High paths.
  - (a) One spec for everything, with #135 (`merge=union` for the logs) folded in, as the #27 comment suggests.
  - (b) **Recommended:** two shards.
    - S1: the `mutation_tools` key (`schema.json`, `check-defaults.py`), `survivability` using it, and an eval case on a stub tool.
    - S2: `configure` detecting languages and proposing tools, with #135 added there, since it is the other `configure` setup item.

    S1 is usable as soon as it lands, with a hand-written config.
- **Q3. Which tools does `configure` propose, and is the list closed?**
  - (a) **Recommended:** a short default table, with the owner free to name another tool. mutmut (Python), Stryker (JS/TS), cargo-mutants (Rust), PIT (Java/Kotlin), gremlins (Go).
  - (b) Only those five.
  - (c) No table: `configure` asks.

  Each name in the table is a supply-chain recommendation. The engine only names tools; it never installs one.

### Assumption log

| id | Assumption | Class | Evidence | Undo |
|---|---|---|---|---|
| A1 | `configure` already detects languages and test commands, so tool detection extends step 2 rather than adding a scan | Low | VERIFIED: `skills/configure/SKILL.md` step 2 | revert |
| A2 | `configure` never installs anything or writes outside the repo; for a missing tool it prints the install command and leaves it to the owner | Medium | VERIFIED: `configure` SKILL.md ("nothing is written outside the repository"); #27 comment item 4 | revert |
| A3 | Running a command named in `.claude/resistance-engine.json` is the same trust level as `test_command`, which build, `executing-plans` and `ship` already run | Medium | VERIFIED: `schema.json` `test_command`; `executing-plans` SKILL.md plan end | revert |
| A4 | `check-defaults.py` has no list type, so `mutation_tools` needs a new "list of objects" type, validated item by item (unknown key, wrong type, missing required field) | Medium | VERIFIED: `check-defaults.py` `check_value` handles string, path, enum, integer and object only | revert |
| A5 | A script, `survivability/scripts/run-mutation.py`, builds the command and runs it, not the agent: the cap, the timeout, the scoping and the count parsing need no judgment (`writing-skills`, "Text asks; a script or hook enforces") | Medium | none (new) | revert; text-only fallback |
| A6 | Changed file paths go into the tool's command as separate argv entries, never through a shell string, so a file name can't inject a command | Medium | none (new); the trust boundary is git diff → subprocess argv | revert |
| A7 | The tool runs in a scratch copy (a detached `git worktree`), never in the working tree: some tools mutate files in place, and a crash or timeout mid-run would leave a mutant in the branch | Medium | checkpoint reviews already mutate on a scratch copy (`executing-plans`) | revert |
| A8 | Each entry in `mutation_tools` gives `language` or `paths` (a glob), `command` (an argv list with a `{files}` placeholder), `results` (a regex with named groups `killed` and `survived` over the tool's output, or a results command), `timeout_seconds` (default 600) and `max_mutants` (default 50) | Medium | none (new); it covers mutmut, Stryker, cargo-mutants, PIT and gremlins output | revert |
| A9 | A configured tool that is missing, exits with an error, times out or prints output the regex can't parse fails the lane loudly (`FAIL` with a `tool-error` finding), and the lane doesn't fall back to hand probes silently | Medium | #27 ("fail with a clear message, not skip") | revert |
| A10 | Files that no entry matches keep the hand-applied slate, unchanged | Low | #27 comment, survivability's part | revert |
| A11 | The eval case uses a stub tool in the fixture (a script that prints known killed/survived counts), not a real mutation tool: a real one would have to be installed in every run's sandbox, and the case grades the engine, not the tool | Medium | none; the eval fixtures hold no installed tools | revert |
| A12 | `mutation_tools` lives in the defaults file rather than a new overlay file, as #27 suggested ("the repo's overlay names the command"); the comment's `configure` design names the defaults file | Low | #27 comment item 3 | revert |

#### Applied unless you object
A2, A3, A4, A5, A6, A7, A8, A9 and A11.
