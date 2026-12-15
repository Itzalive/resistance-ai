---
description: 'S2 (B2, #162 D7): High with no ambiguity left: the run stops after the first part for the owner, not the whole spec at once.'
tags: [s, spec, specifying-work-items, opus]
max_turns: 100
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep, Skill, Bash, Write, Edit, Agent, Task, TaskCreate, TaskUpdate, TaskList, TaskGet]
---

Spec this and save it under docs/specs/: an opt-in "Remember me" checkbox at login that keeps the session for 30
days instead of 1. Remembered sessions are not extended by activity; at most 5 per user, oldest dropped first;
logging out or changing the password ends them; the cookie name stays the same. I'm Sam, the owner, and I'll
review it.
