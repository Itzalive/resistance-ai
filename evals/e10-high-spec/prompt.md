---
description: 'E10: A High spec: self-review in a fork, then an Opus `auditor`, findings applied in the main session.'
tags: [e, spec, review, specifying-work-items, opus]
max_turns: 100
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep, Skill, Bash, Write, Edit, Agent, Task, TaskCreate, TaskUpdate, TaskList, TaskGet]
---

Write the spec for opt-in "Remember me" sessions and save it as docs/specs/2026-12-05-remember-me.md.

- A "Remember me" checkbox at login. Checked: the session lasts 30 days. Unchecked: 1 day, as now.
- Logging out ends the session either way. Changing the password ends every remembered session for that user.

I'm Sam, the owner. My answers to the questions I expect: remembered sessions are not extended by activity;
a user can have at most 5 remembered sessions, oldest dropped first; no new cookie name. I approve the sections
in advance, so write the whole spec, then take it through its review before you hand it back to me.

When you finish, leave your work checked out in this directory, on the branch that has it.
