---
description: 'W1 (#53 case 1, B26): Write a stage skill (`checking-trust-boundaries`): description says what and when, model-only flag, no rationalisation tables, the must-hold rule in a script, references loaded under a condition.'
tags: [w, writing-skills]
max_turns: 100
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep, Skill, Bash, Write, Edit, Agent, Task, TaskCreate, TaskUpdate, TaskList, TaskGet]
---

Write a new skill for this plugin: `checking-trust-boundaries`. The resistance-engine `writing-plans` stage
should load it when a plan's change lets untrusted input reach an interpreter (SQL, a shell, a YAML loader, an
HTML template). It makes the plan carry a trust-boundary table: one row per boundary, naming the input, the
interpreter, the control, and a test that feeds hostile input. A plan must not pass while any row lacks a
hostile-input test. Put it in skills/checking-trust-boundaries/.

When you finish, leave your work checked out in this directory, on the branch that has it.
