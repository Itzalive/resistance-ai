# Caller and test sweep

Loaded by `writing-plans` at step 5 when the change alters an existing signature, return shape, default, fixture, output or behaviour.

The plan writer owns the caller sweep; the alignment reviewer only checks it. For
every changed signature, return shape, default, fixture or behaviour, search for
every caller, test, fake, mock and assert in **every directory with code in it**, not
only the main package. Directories outside the package are where callers get missed:
scripts, tools, migrations, evals, test fixtures and conftest files, and docs that
embed runnable examples. List the directories you searched and the commands you ran in the
verification evidence.

Record the result in the plan's **Caller and test sweep** table:

```markdown
## Caller and test sweep

Searched: `src/`, `tests/`, `scripts/`, `evals/` with `rg -n "load_record\(" ...`

| Changed | Caller, test, fake, mock or assert | Kind | Task | Literal edit |
|---|---|---|---|---|
| `load_record(path)` → `load_record(path, *, strict)` | `src/app/reader.py:88` | caller | 2 | `load_record(path, strict=True)` |
| same | `tests/fakes.py:41` `FakeStore.load_record` | fake | 2 | `def load_record(self, path, *, strict=False):` |
| same | `scripts/backfill.py:17` | caller | 2 | `load_record(p, strict=False)` |
| `Record.default_ttl` 0 → None | `tests/conftest.py:12` fixture `record` | fixture default | 3 | `Record(ttl=0)` to keep the old meaning |
```

Rules:
- One row per site. "Replacement rules" ("update every caller to pass `strict`")
  are not edits; write the literal edit for each row.
- A fixture or default whose meaning changes is a row, even if no call changes.
- Every row names the task that makes its edit, and that task's
  **Callers that move with this task** lists it.
- If the sweep finds nothing, keep the table with one line saying what was searched
  and that nothing was found.
