# Callers and blast radius

Loaded by `writing-plans` at step 5 when the change alters an existing signature, return shape, default, fixture, output or behaviour.

A caller the plan misses is the most common defect at this stage, and it surfaces as a red suite mid-execution. For every changed signature, return shape, default, fixture or behaviour, search for every caller, test, fake, mock and assert in **every directory with code in it**, not only the main package. Directories outside the package are where callers get missed: scripts, tools, migrations, evals, test fixtures and conftest files, and docs that embed runnable examples.

Record the result in the plan's **Callers and blast radius** section:

```markdown
## Callers and blast radius

Searched: `src/`, `tests/`, `scripts/`, `evals/` with `rg -n "load_record\("`

| Changed | Caller, test, fake, mock or assert | Kind | Task | What changes |
|---|---|---|---|---|
| `load_record(path)` gains keyword `strict` | `src/app/reader.py:88` | caller | 2 | passes `strict=True`: it reads user uploads |
| same | `tests/fakes.py:41` `FakeStore.load_record` | fake | 2 | accepts `strict`, default off |
| `Record.default_ttl` 0 → None | `tests/conftest.py:12` fixture `record` | fixture default | 3 | keeps `ttl=0`, the meaning its tests rely on |
```

- One row per site. "Update every caller" is not a row: name each site and what it needs, with the reason where the choice isn't obvious.
- A fixture or default whose meaning changes is a row, even if no call changes.
- Every row names the task that moves it, and that task's **Callers** lists it, so each commit stays green.
- If the search finds nothing, keep the section with one line saying what was searched.
