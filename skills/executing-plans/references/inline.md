# Executing a plan without subagents

## Overview

Load plan, review critically, execute all tasks, report when complete.

**Note:** Tell your human partner that Resistance Engine works much better with access to subagents. The quality of its work will be significantly higher if run on a platform with subagent support (such as Claude Code or Codex). If subagents are available, use the process in `executing-plans`' SKILL.md instead of this file.

## The Process

### Step 1: Load and Review Plan
1. Read plan file
2. Review critically - identify any questions or concerns about the plan
3. If concerns: Raise them with your human partner before starting
4. If no concerns: Track the plan's tasks in the project tracker and proceed

### Step 2: Execute Tasks

For each task:
1. Mark as in_progress
2. Follow each step exactly (plan has bite-sized steps)
3. Run verifications as specified
4. Mark as completed

### Step 3: Complete Development

After all tasks complete and verified, run plan end as `executing-plans`' SKILL.md describes it:
- Run the full suites
- Use resistance-engine:reviewing-code for the whole branch diff
- Use resistance-engine:survivability, unless triage recorded the work as Low risk
- Return to the build phase, which hands the branch to `resistance-engine:ship`

## When to Stop and Ask for Help

**STOP executing immediately when:**
- Hit a blocker (missing dependency, test fails, instruction unclear)
- Plan has critical gaps preventing starting
- You don't understand an instruction
- Verification fails repeatedly

**Ask for clarification rather than guessing.**

## When to Revisit Earlier Steps

**Return to Review (Step 1) when:**
- Partner updates the plan based on your feedback
- Fundamental approach needs rethinking

**Don't force through blockers** - stop and ask.

## Remember
- Review plan critically first
- Follow plan steps exactly
- Don't skip verifications
- Reference skills when plan says to
- Stop when blocked, don't guess
- Never start implementation on main/master branch without explicit user consent

## Integration

- **resistance-engine:writing-plans** - Creates the plan this file executes
- **resistance-engine:survivability** - Run before finishing, unless triage recorded the work as Low risk
- **resistance-engine:ship** - Complete development after all tasks
