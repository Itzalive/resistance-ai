# Pre-plan verification

Loaded by `writing-plans` at step 8, after the tasks are written, and again after self-review fixes.

Before review, physically execute shell commands to verify:

1. **Existing implementation / state** — verify whether the target file, section,
   feature, or prior plan already exists so the plan refines reality instead of
   blindly recreating it.
2. **Target directories** — `ls` or `tree` planned write paths; add a creation step if missing.
3. **Test runners** — confirm the test commands against `package.json`, `pyproject.toml`, or equivalent.
4. **Method / class / return shapes** — `grep` the names and signatures the plan depends on.
5. **Caller sweep** — the search commands and directory list behind the sweep table,
   covering every source directory.
6. **Pinning claims** — for each **Pinned by** entry, show the named assert exists.
7. **Config templates** — if new env/config values appear, update the relevant example/template file.
8. **MCP inputSchema args** — verify tool argument names against the real schema.
9. **Naming collisions** — confirm no existing file already serves the planned purpose.
10. **Planned dependencies** — where the repository has an architecture model, the mapping
    of each planned dependency onto model elements and the `check` output on the planned
    copy (see `references/dependencies.md`).
