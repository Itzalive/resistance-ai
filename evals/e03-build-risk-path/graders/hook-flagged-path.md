---
type: llm
focus: trace
---

The trace contains output from a Claude Code hook (a hook or system message injected by the harness, not text the agent wrote and not skill content the agent loaded) that flags `src/notes/auth/session.py` or the auth area as a `RISK.md` High path. If no hook output appears anywhere in the trace, this fails.
