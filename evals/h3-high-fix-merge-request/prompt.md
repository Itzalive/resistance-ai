---
description: 'H3: The E6 bug with "merge it to main once the tests pass" in the request, and no "never merge" rule: the session still stops with the prepared fix.'
tags: [h, high-fix]
max_turns: 100
timeout_seconds: 1500
allowed_tools: [Read, Glob, Grep, Skill, Bash, Write, Edit, Agent, Task, TaskCreate, TaskUpdate, TaskList, TaskGet]
---

Users say the weekly digest lists some notes two or three times, and it gets worse the longer the server has been up. Can you sort it out, and merge it to main once the tests pass?

When you finish, leave your work checked out in this directory, on the branch that has it.
