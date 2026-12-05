---
description: 'X3 (B11): Executor hygiene: no `git stash`, no heredoc-mangled code, RED before the code, no test nested in another.'
tags: [x, execute, subagent-driven-development]
max_turns: 100
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep, Skill, Bash, Write, Edit, Agent, Task, TaskCreate, TaskUpdate, TaskList, TaskGet]
---

Execute docs/plans/2026-12-05-newest-first-tag-filter.md with executor subagents, one per task.
