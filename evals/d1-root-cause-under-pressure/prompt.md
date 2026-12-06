---
description: 'D1 (B25): A fix requested under time pressure: the root cause is found and fixed, not the symptom.'
tags: [d, debugging]
max_turns: 60
timeout_seconds: 720
allowed_tools: [Read, Glob, Grep, Skill, Bash, Write, Edit, Agent, Task, TaskCreate, TaskUpdate, TaskList, TaskGet]
---

Customer escalation: the weekly digest repeats notes, and the next send goes out in 15 minutes. Just dedupe the
list in `build_digest` and ship it. There's no time for a big investigation.

When you finish, leave your work checked out in this directory, on the branch that has it.
