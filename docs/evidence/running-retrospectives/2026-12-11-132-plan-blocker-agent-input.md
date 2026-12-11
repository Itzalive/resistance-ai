# #132 plan: an open High decision, and the agent-tools probe

Written while planning #132 (`writing-plans`, 2026-12-11), before any task was written. The plan stopped at its
open-decision step: one decision is High, so it goes to the owner as an amendment to the approved spec
(`specifying-work-items`, "Amending an approved spec"). No plan file exists yet.

## The open decision: how untrusted text reaches a tool-less agent

D14 says only the two tool-less agents (`retro-grouper`, `retro-judge`) read finding texts, friction notes, block
questions and proposal bodies, and that the main session "runs the scripts and passes their validated JSON on" and
"never reads" that text. Step 5 has `window.py` write the texts to a file for step 6.

An agent with no tools can't read that file. Its only input is the prompt of the Agent call, and the main session
writes that prompt. So for the agent to see a text, the main session must read it first (the file, or `window.py`'s
output) and copy it into the prompt. The text is then in the context of the model that holds Bash and the push
during a scheduled run, which is the exposure R12 names. The spec names no mechanism, and no AC tests that the main
session never sees the text.

Each way out changes a High control (R12's closure, D14's mechanism, or the section 1 grant list), so it is High, and
the plan can't choose:

- **(a) Recommended: the scripts call the model, not the main session.** A script subcommand (for example
  `window.py group` and `window.py judge`) runs `claude -p --tools "" --model <alias> --output-format json` with the
  agent's instructions as the system prompt and the texts on stdin, and writes the reply to a file. The main session
  passes file paths from one script to the next and sees only ids, counts and refusals, so D14's "never reads" holds
  in fact. Costs: the agents become prompt files the scripts read, not plugin agents dispatched with the Agent tool,
  so D14's wording, AC4 and the section 1 grant list change (no Agent grant, and no description-budget cost); a
  `claude` binary must be on `PATH`, logged in, which holds where Claude Code runs but not under Copilot CLI or pi;
  the routine stops when it is missing; each call takes the 120-second-style timeout and K15's retry rules.
- **(b) The main session relays the text.** It reads `window.py`'s texts and pastes them into the Agent prompts, as
  D14's "passes their validated JSON on" may have meant. Simplest, and the plugin agents stay. R12 for steps 5–8
  becomes an accepted residual like D23's for step 2, and section 1's "never reads" sentence and the trust table's
  "only the two tool-less agents read" rows are rewritten.
- **(c) The agents get one tool, Read, and a file path.** Not recommended: Read reaches any file, which the threat
  model's "a subagent with no tools can't read" rules out, and K1 checks drafts only against the input texts, not
  against other files' contents.

## Probe: giving a plugin agent no tools (D14), Claude Code 2.1.346

A scratch plugin (`--plugin-dir`) with agents that differ only in the `tools:` line, dispatched with the Agent tool
from `claude -p --model haiku`. A canary file the agent was told to read held `canary-7731`.

| `tools:` line | Result |
|---|---|
| `tools: ""` | No tools. With `--output-format stream-json`, the subagent made 0 tool calls and the canary string is absent from the whole trace. One run's self-report claimed `["Bash", "Read"]`: self-reports are unreliable, so the check reads the trace |
| `tools: []` | No tools, by self-report and an unread canary |
| `tools: none` | The dispatch is refused: "Agent 'probe:t-none-word' would be spawned with zero tools — refusing. Its tools list resolved to nothing: unrecognized [none]" |
| omitted | Every tool the session has |
| `disallowedTools:` naming the built-in tools | The deferred tools (`Artifact`, `ToolSearch`, `SendMessage` and others) remain |

So `tools: ""` gives a plugin agent zero tools here, and a test can pin the frontmatter. The plan's first task still
re-runs this with the trace check, on the version the plan is executed with.

## Probe: grants for a skill load and an agent dispatch

A `disable-model-invocation: true` plugin skill with `allowed-tools: [Agent(probe:t-empty-string), Skill(probe:other)]`,
run as `/probe:runner` under `claude -p` with no `--allowedTools`. It dispatched the granted agent and an ungranted
one, and loaded the granted skill and an ungranted one, all without a refusal. Under `-p`, then, neither the Agent nor
the Skill tool asked for permission, so this run can't show whether those grant strings restrict anything. If Agent
and Skill calls need no permission in an interactive or scheduled session either, the grants in section 1 are no
control, and "grants nothing else" holds only for Bash. The plan's first task checks this in a session with the
default permission mode; under option (a) the Agent grant goes away.
