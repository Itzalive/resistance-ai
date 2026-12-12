# Mutation tools, part A: the key, its check and `mutation.py plan` Implementation Plan

> **For agentic workers:** load resistance-engine:executing-plans to implement this plan task by task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A repository can declare `mutation_tools` in `.claude/resistance-engine.json`, `check-defaults.py` validates every entry, and `survivability/scripts/mutation.py plan` prints, for each unchanged entry, the exact shell lines that run the tool on the branch's changed files, without executing any of them.

**Architecture:** No architecture model in this repository (no `docs/architecture`). Two entry paths: `skills/configure/scripts/check-defaults.py` (a `RISK.md` High area) gains a `list` type and one entry validator; a new `skills/survivability/scripts/mutation.py` gains its `plan` subcommand. Nothing reads either yet: plan 140-B adds `parse` and the CLI cross-check, plan 140-C the skill text, its grant and the evals (spec D40).

**Tech Stack:** Python 3 standard library (`argparse`, `json`, `re`, `shlex`, `subprocess`, `hashlib`, `secrets`), git, pytest.

**Spec:** `docs/specs/2026-12-10-27-mutation-tools.md` — decisions applied: D17 (A24), D21, D23, D25 (`ok_exit_codes`), D26, D27, D29 (run id, tracked run folder), D30, D31, D35 (plan's half), D40 (the split), D41 (regular files only), D42 (no placeholder as the program)

**Open decisions:** none (R23 and R24 decided by the owner as spec D41 and D42) — assumptions: A1–A9 in `## Assumptions`

**Size:** 7 tasks, 2 entry paths (`check-defaults.py`; `mutation.py plan`), 1452 lines (reported, not a target)

**Trust boundary:** changed — repository config (`command`, `paths`, patterns, `results_file`) and changed file names reach a printed shell line, git and the file system; see the Trust-boundary table.

**Risk:** High — lenses: security (integrity), agent-actions, supply-chain, data-integrity, test-integrity

### Risk & Confidence Assessment

**Confidence:** 85% — the spec fixes every rule; the unknowns are git's diff output on unusual names and the timeout wrapper's behaviour on forked children.

**Complexity Risk:** High — the printed line is the command boundary: one quoting slip runs a file name as shell syntax (R9).

**Environmental Risk:** Medium — tests build real git repositories and run real `bash` and GNU `timeout`; a host without `timeout` skips nothing, it fails AC9.

**Main failure modes:** R9 (a file name escapes its quotes), R14/R15 and R30 (a write or delete outside the run folder), R8 and R26 (the wrong base, or an entry added on the branch is planned), R22 (tests writing to the real repository).

**Unknown variables:**
- Whether `git diff` quotes a name despite `core.quotePath=false` (it does for `"`, `\`, tab and newline): A4 handles it.
- Whether GNU `timeout -k` kills a child that keeps the process group: AC9 tests it.

---

## Assumptions

| Id | Assumption | Class | Evidence | If it changes |
|---|---|---|---|---|
| A1 | The schema gets a generic `list` type with an `items` object schema, and `check-defaults.py` runs one extra validator, `mutation_tool_problems`, for `mutation_tools` entries, named in the key's schema entry as `"check": "mutation_tool"` | Low | `check_value` dispatches on `spec["type"]` (`check-defaults.py:33-58`) | Task 1–2's GREEN moves; tests unchanged |
| A2 | Until plan 140-C, the key's description says no skill reads it yet, so `test_keys_with_no_reader_yet_say_so` lists it and the readers set is unchanged; 140-C adds "Read by survivability" (MNC7's reader clause lands there) | Low | `tests/test_configure.py:69-71`, `:233-237` | Plan 140-C edits the description and both tests |
| A3 | An entry's status is decided in this order: `changed-on-branch`, then `skipped`, then `no-files`, then `planned` | Low | none | Task 3's status test changes; no stored data |
| A4 | Changed lines are read from one `git diff -U0` and its `+++ b/` headers; a header git quotes (`"b/..."` with C escapes) is unquoted, and a file whose header can't be read gets no changed lines | Medium | `git diff` quotes names with `"`, `\`, control characters even with `core.quotePath=false` (git docs, `core.quotePath`) | Task 4's parser changes; survivors on such a file are outside-diff in 140-B, never dropped |
| A5 | With no `mutation_tools` key, or no defaults file, `plan` exits 2 saying there is nothing to plan; survivability only runs it when the key exists (140-C) | Low | spec "What wakes it up" | Task 3's message |
| A6 | `plan` runs `check-defaults.py` with the same interpreter (`sys.executable`) at `<skills>/configure/scripts/check-defaults.py`, found relative to its own file | Low | D30 | Task 3's GREEN |
| A7 | The state file is `<run folder>/state.json`; its mtime is the run's start time that 140-B's `parse` compares against | Medium | spec step 5 ("older than the run's state file") | 140-B reads the same name |
| A9 | Every mutation test runs under `log_support.isolated` (autouse: no `GIT_*` variable, no global or system git config, a ceiling directory), and `make_repo` sets `commit.gpgsign false`, so no test can reach the real repository (R22) | Low | `tests/scripts/log_support.py:18-26` | tests only |
| A8 | Tests build repositories with `git init -b main` and run `mutation.py` as a subprocess from the repository root; pure helpers (`glob_regex`, `changed_lines`, `quote_word`) are also imported with `importlib` | Low | the review-log tests run the CLI as a subprocess (`tests/scripts/test_review_log_cli.py`) | tests only |

## Caller and test sweep

| Caller or test | What it relies on | Moves with |
|---|---|---|
| `tests/test_configure.py::test_schema_lists_every_key_with_type_default_and_description` (`KEYS`) | the schema's key set | Task 1 |
| `tests/test_configure.py::test_the_about_line_and_the_table_name_every_key_and_type` | every type named in `about`; every key in `configure`'s SKILL.md table | Task 1 |
| `tests/test_configure.py::test_keys_with_no_reader_yet_say_so` | keys without a reader | Task 1 (A2) |
| `skills/configure/SKILL.md` key table (line 53 area) | lists every key | Task 1 |
| `skills/configure/scripts/check-defaults.py::check_value` | the types it knows | Task 1 |
| Every other caller of `check-defaults.py` (`configure` SKILL.md step text) | prints `OK`/problems, exit 0/1 | unchanged (MNC1) |
| `tests/test_check_skill_all.py`, `check-skill.py` | a skill's `scripts/` files are named in its SKILL.md | not affected: `survivability` names `mutation.py` in 140-C; `check-skill.py` warns only on unreferenced files a skill links, verified in Task 3 Step 4 |

## Trust-boundary table

| Input | Source | Reaches | Guard | Task |
|---|---|---|---|---|
| `command`, `results_command` | defaults file | a printed shell line | `check-defaults.py` (D30, A16 guard); only entries equal to `<rev>`'s are planned (A24); every word `shlex.quote`d | 2, 3, 6 |
| changed file names | `git diff -z` | the printed line, the plan JSON | `-z`; `shlex.quote`; a leading `-` becomes `./` | 4, 6 |
| `paths` globs | defaults file | a regex | `glob_regex` escapes every literal character; only `*`, `**`, `?` are special | 4 |
| `results_file` | defaults file | `lstat`, `realpath`, a read of at most 10 MB, `git check-ignore` | relative, no `..`, not under `.git`/`.claude` (Task 2); regular file whose real path stays in the repository (Task 6); never deleted (D26) | 2, 6 |
| `.resistance-mutation` | the working tree (a branch may commit it) | `plan`'s writes and the purge | refused when a symlink, not a directory, or tracked; purge deletes only run-id-named real directories older than 7 days and follows no symlink | 5 |
| `<rev>` | computed from `origin/main`, `origin/master`, `main`, `master` | git, A24, `{base}` | never an argument (`--base` is an unknown argument) | 3 |

## Risk register

From the plan-time `risk-assessor` (Opus, 2026-12-12). The spec's R1–R21 stand; these are the plan's own. R23 and R24 went to the owner and are spec D41 and D42; the rest are applied below.

| id | Risk | Lens | I × L | Class | Mitigation (task) |
|---|---|---|---|---|---|
| R22 | Tests without git isolation commit, move refs or add worktrees in the real repository when `GIT_DIR` is set | agent-actions | 3 × 2 | High | A9: `isolated` fixture, `commit.gpgsign false`, `run_line` from `tmp_path` (Task 3) |
| R23 | A committed symlink or submodule in `{files}` lets an in-place tool write outside the repository | data-integrity, security | 3 × 2 | High | D41: only regular files in HEAD and by `lstat`; others unmatched (Task 6) |
| R24 | `{files}` as argv[0] runs a branch-controlled file as the program | security | 3 × 1 | High | D42: `check-defaults.py` refuses it (Task 2) |
| R26 | The `origin/main` test can't tell the ref order apart | test-integrity | 3 × 3 | High | Rebuilt with a commit between the refs, plus the on-`main` case (Task 3) |
| R30 | The purge test can't kill its mutations (age threshold, followed links) | test-integrity, data-integrity | 3 × 2 | High | A 6-day folder that survives; an old `state.json` behind a symlinked child; an old folder holding a directory symlink (Task 5) |
| R25 | The AC9 test never checks the processes and doesn't need `-k` | test-integrity | 2 × 3 | Medium | The tool ignores TERM, pids are checked in `/proc` (Task 6); the grandchild residual is in spec R5 |
| R27 | A refused run has already purged, written the exclude entry or made a run folder | data-integrity | 2 × 3 | Medium | Every exit-2 check runs before the first write; each refusal test asserts nothing was written (Tasks 3, 5, 6) |
| R28 | `check-ignore` failing with 128 counts as ignored | security | 2 × 2 | Medium | Any non-zero status refuses (Task 6) |
| R29 | Git calls run from a subdirectory miss a tracked run folder or see relative names | security | 2 × 2 | Medium | Every git call with `cwd=root`, `--no-relative` (Tasks 3, 5) |
| R31 | Control characters in a name make the printed line look different from what runs | security | 2 × 2 | Medium | Non-printable names unmatched (Task 6, D41) |
| R32 | An unexpected exception exits 1, which means "run the rest" | correctness | 2 × 2 | Medium | `main` maps it to exit 2; git output decoded with `surrogateescape` (Tasks 3, 6) |
| R34 | Untested branches of A5, `gtimeout`, AC31 through `plan`, AC34 after a step, refusal reasons | test-integrity | 2 × 2 | Medium | Cases added (Tasks 3, 5, 6) |
| R36 | A partial `state.json`; an exclude line merged into the user's last pattern | data-integrity | 2 × 2 | Medium | Temp file and `os.replace`; newline before the entry when missing (Task 5) |
| R33 | The byte limit's `<=` and the byte count aren't killed | test-integrity | 1 × 2 | Low | A pure `split_files` tested at exactly 8,000 and 8,001 bytes, with non-ASCII names (Task 7) |
| R35 | `git commit -am` stages the run logs | agent-actions | 1 × 2 | Low | Explicit paths in every commit |
| R37 | `configure` offers `mutation_tools` before any reader exists | correctness | 1 × 2 | Low | The table row says no skill reads it yet (Task 1) |
| R38 | `python -m pip install` and `npm --prefix x exec` pass the guard | supply-chain | 1 × 2 | Low | Accepted under spec R6; noted on #141 |
| R39 | A symlink swapped in between `lstat` and `open` of `results_file` | security | 1 × 2 | Low | `os.open` with `O_NOFOLLOW` (Task 6) |

## Checkpoints

| Checkpoint | After task | Tasks covered | Reviewer looks at |
|---|---|---|---|
| C1 | 2 | 1–2 | Task 1 items 1–3, Task 2 items 1–7; full suite (Task 1 changes a shared checker) |
| C2 | 5 | 3–5 | Task 3 items 1–5, Task 4 items 1–4, Task 5 items 1–6 (strong); trust-boundary rows `<rev>`, `paths`, `.resistance-mutation`; focused tests |
| C3 | 7 | 6–7 | Task 6 items 1–7 (strong), Task 7 items 1–3; trust-boundary rows `command`, changed file names, `results_file`; full suite |

---

### Task 1: The `mutation_tools` key, a `list` type, and the entry's basic shape

**Tier:** standard — a `RISK.md` High file, but every edit is written out.

**Files:**
- Modify: `skills/configure/schema.json` (new key; `about` names the `list` type)
- Modify: `skills/configure/scripts/check-defaults.py` (`check_value` handles `list`; new `mutation_tool_problems`)
- Modify: `skills/configure/SKILL.md` (one table row)
- Test: `tests/test_configure.py`

**Callers that move with this task:** sweep rows 1–5.

**Reviewer looks at:**
- an empty list — mutation: drop the `[]` default check — killed by: `tests/test_configure.py::test_an_empty_mutation_tools_list_is_the_default`
- unique names — mutation: compare names case-insensitively, or skip the check — killed by: `test_mutation_tool_entry_shape_faults[dup-name]`
- unknown field — mutation: skip unknown-field detection — killed by: `test_mutation_tool_entry_shape_faults[unknown]`

- Satisfies Spec AC: AC1; AC2 (missing `command`, duplicate `name`, unknown field, empty `paths`, absolute or `..` glob, `[]`); MNC1; MNC7 (key set)
- Decisions applied: A1, A2
- **Test retention:** **Permanent**

- [ ] **Step 1: must-not-change tests.** Confirm `test_configure.py` passes on today's code (`uv run pytest -q tests/test_configure.py`), then add MNC1 (it may already be covered; add it explicitly):

```python
def test_run_logs_alone_still_passes(tmp_path: Path) -> None:  # #140 MNC1
    result = check(tmp_path, {"run_logs": "main-checkout"})
    assert (result.returncode, result.stdout.strip()) == (0, "OK")
```

- [ ] **Step 2: RED tests.** Change `KEYS` to add `"mutation_tools"`, add `"mutation_tools"` to the `test_keys_with_no_reader_yet_say_so` parametrize list (A2), and append:

```python
# --- mutation_tools (#140) -----------------------------------------------------------------------

TOOL = {"name": "example-mutator", "paths": ["src/**/*.py"],
        "command": ["example-mutator", "run", "--since={base}", "{files}"],
        "ok_exit_codes": [0, 2], "results_command": ["example-mutator", "report"],
        "results_file": "reports/mutation.json",
        "killed_pattern": "Killed: (\\d+), Timeout: (\\d+)",
        "survived_pattern": "Survived: (\\d+), NoCoverage: (\\d+)",
        "survivor_pattern": "SURVIVED (?P<file>\\S+):(?P<line>\\d+) (?P<mutant>.*)"}


def tool(**changes: object) -> dict:
    entry = {k: v for k, v in TOOL.items() if k not in changes or changes[k] is not None}
    entry.update({k: v for k, v in changes.items() if v is not None})
    return entry


def test_the_spec_example_entry_passes(tmp_path: Path) -> None:  # AC1
    result = check(tmp_path, {"mutation_tools": [TOOL]})
    assert (result.returncode, result.stdout.strip()) == (0, "OK"), result.stdout


def test_the_schema_types_mutation_tools_as_a_list_defaulting_to_null() -> None:  # MNC7
    spec = schema()["keys"]["mutation_tools"]
    assert (spec["type"], spec["default"]) == ("list", None)


def test_an_empty_mutation_tools_list_is_the_default(tmp_path: Path) -> None:  # AC2 last line
    result = check(tmp_path, {"mutation_tools": []})
    assert result.returncode == 1 and "mutation_tools" in result.stdout and "leave it out" in result.stdout


def _without(field: str) -> dict:
    return {k: v for k, v in TOOL.items() if k != field}


@pytest.mark.parametrize("entries, field", [
    pytest.param([_without("command")], "command", id="no-command"),
    pytest.param([TOOL, dict(TOOL)], "name", id="dup-name"),
    pytest.param([tool(colour="red")], "colour", id="unknown"),
    pytest.param([tool(paths=[])], "paths", id="empty-paths"),
    pytest.param([tool(paths=["/src/*.py"])], "paths", id="absolute-glob"),
    pytest.param([tool(paths=["../src/*.py"])], "paths", id="dotdot-glob"),
    pytest.param([tool(paths="src/*.py")], "paths", id="paths-not-list"),
    pytest.param(["not-an-object"], "mutation_tools[0]", id="not-object"),
])
def test_mutation_tool_entry_shape_faults(tmp_path: Path, entries: list, field: str) -> None:  # AC2
    result = check(tmp_path, {"mutation_tools": entries})
    assert result.returncode == 1, result.stdout
    lines = [line for line in result.stdout.splitlines() if "mutation_tools[" in line]
    assert lines and all(re.search(r"mutation_tools\[\d+\]", line) for line in lines)
    assert any(field in line for line in lines), result.stdout


def test_one_fault_prints_one_line(tmp_path: Path) -> None:  # AC2
    result = check(tmp_path, {"mutation_tools": [_without("command")]})
    assert [line for line in result.stdout.splitlines() if "mutation_tools[" in line] == [
        line for line in result.stdout.splitlines() if "mutation_tools[0].command" in line]
    assert result.stdout.count("mutation_tools[0].command") == 1


def test_a_non_list_mutation_tools_is_an_error(tmp_path: Path) -> None:
    result = check(tmp_path, {"mutation_tools": {"name": "x"}})
    assert result.returncode == 1 and "mutation_tools: must be a list" in result.stdout
```

- [ ] **Step 3: run RED.** `uv run pytest -q tests/test_configure.py` — expected: the new tests fail (`KeyError: 'mutation_tools'`, unknown key), and the `KEYS` and table tests fail.

- [ ] **Step 4: GREEN.**
  - `schema.json`: add, after `overlays`:

```json
"mutation_tools": {
  "type": "list",
  "check": "mutation_tool",
  "default": null,
  "description": "Mutation tools for the survivability lane: a list of entries, each naming one tool for one set of files (name, paths, command, ok_exit_codes, results_command, results_file, killed_pattern, survived_pattern, survivor_pattern, timeout_seconds). No skill reads it yet; survivability will (#140)."
}
```

    and replace `about` with:

```json
"about": "Repo defaults for resistance-engine. Write only values that differ from the defaults below. Check a file with scripts/check-defaults.py. Types: string, path (relative, inside the repository), integer (0 or more), boolean (true or false), enum (one of `values`), object (only the keys in `properties`), list (a JSON list; `mutation_tools` entries are checked field by field).",
```
  - `check-defaults.py`: add the `list` branch to `check_value` before the `else`:

```python
    elif kind == "list":
        if not isinstance(value, list):
            return [f"{name}: must be a list, not {type(value).__name__}"]
        if not value:
            return [f"{name}: an empty list is the default; leave it out"]
        return CHECKS[spec["check"]](name, value)
```

    and a module-level validator (Task 2 extends it):

```python
TOOL_FIELDS = ("name", "paths", "command", "ok_exit_codes", "results_command", "results_file",
               "killed_pattern", "survived_pattern", "survivor_pattern", "timeout_seconds")
TOOL_REQUIRED = ("name", "paths", "command", "killed_pattern", "survived_pattern")


def mutation_tool_problems(name: str, entries: list) -> list[str]:
    problems: list[str] = []
    seen: set[str] = set()
    for index, entry in enumerate(entries):
        where = f"{name}[{index}]"
        if not isinstance(entry, dict):
            problems.append(f"{where}: must be an object, not {type(entry).__name__}")
            continue
        problems += [f"{where}.{field}: unknown field (known: {', '.join(TOOL_FIELDS)})"
                     for field in entry if field not in TOOL_FIELDS]
        problems += [f"{where}.{field}: missing" for field in TOOL_REQUIRED if field not in entry]
        entry_name = entry.get("name")
        if isinstance(entry_name, str):
            if entry_name in seen:
                problems.append(f"{where}.name: {entry_name!r} is used by an earlier entry")
            seen.add(entry_name)
        paths = entry.get("paths")
        if "paths" in entry:
            if not isinstance(paths, list) or not paths or not all(isinstance(p, str) for p in paths):
                problems.append(f"{where}.paths: must be a non-empty list of globs")
            else:
                problems += [f"{where}.paths: {problem}" for p in paths if (problem := path_problem(p))]
    return problems


CHECKS = {"mutation_tool": mutation_tool_problems}
```

    (`path_problem` already refuses absolute, backslash, drive and `..` paths.)
  - `skills/configure/SKILL.md`: after the `run_logs` row add:

```markdown
   | `mutation_tools` | none | no skill reads it yet: survivability will (#140), and shard 2 (#141) proposes entries |
```

- [ ] **Step 5: run GREEN.** `uv run pytest -q tests/test_configure.py tests/test_check_skill_all.py` — expected: PASS. Then `python3 skills/writing-skills/scripts/check-skill.py skills/configure` — 0 errors.

- [ ] **Step 6: REFACTOR, then commit.**

```bash
git add skills/configure/schema.json skills/configure/scripts/check-defaults.py skills/configure/SKILL.md tests/test_configure.py
git commit -m "feat(configure): mutation_tools key and entry shape check (#140 A Task 1, #47 step 10 C3b)"
```

---

### Task 2: The entry's field rules and the downloading-launcher guard

**Tier:** standard — complete tests; each rule is a small pure check.

**Files:**
- Modify: `skills/configure/scripts/check-defaults.py` (`mutation_tool_problems` and helpers)
- Test: `tests/test_configure.py`

**Callers that move with this task:** none.

**Reviewer looks at:**
- no placeholder in argv[0] (D42) — mutation: drop the check — killed by: `[files-argv0]`, `[base-argv0]`
- `{files}` must be a whole element, at most once — mutation: count only `== "{files}"` elements and allow 2 — killed by: `test_mutation_tool_field_faults[files-twice]`
- `timeout_seconds` bounds 1..570 — mutation: `<= 570` to `< 570`, or `>= 1` to `>= 0` — killed by: `[timeout-0]`, `[timeout-571]`, `test_timeout_bounds_pass[1]`, `[570]`
- `ok_exit_codes` 0..123 — mutation: allow 124 — killed by: `[exit-124]`
- `results_command` needs `ok_exit_codes` and `results_file`, and no placeholder — mutation: drop either requirement — killed by: `[results-no-ok]`, `[results-no-file]`, `[results-placeholder]`
- `npx` allowed only with `--no-install`/`--no` before the package — mutation: accept any `npx` — killed by: `[npx]`, `test_guard_allows[npx-no-install]`
- argv[0] judged by basename — mutation: compare the whole argv[0] — killed by: `[npx-path]`

- Satisfies Spec AC: AC2 (every remaining bullet)
- Decisions applied: D25 (`ok_exit_codes`), D26 (`results_file` shape), D42, A16 guard (spec "What `check-defaults.py` checks")
- **Test retention:** **Permanent**

- [ ] **Step 1: RED tests.** Append:

```python
@pytest.mark.parametrize("changes, field", [
    pytest.param({"command": ["t", "run"]}, "command", id="no-placeholder"),
    pytest.param({"command": ["t", "{files}", "{files}"]}, "command", id="files-twice"),
    pytest.param({"command": ["t", "--x={files}"]}, "command", id="files-inside"),
    pytest.param({"command": []}, "command", id="empty-command"),
    pytest.param({"command": ["{files}", "run"]}, "command", id="files-argv0"),
    pytest.param({"command": ["{base}/bin/t", "{files}"]}, "command", id="base-argv0"),
    pytest.param({"command": ["t", 3, "{files}"]}, "command", id="non-string"),
    pytest.param({"killed_pattern": "Killed: \\d+"}, "killed_pattern", id="no-group"),
    pytest.param({"killed_pattern": "Killed: (\\d+"}, "killed_pattern", id="no-compile"),
    pytest.param({"survivor_pattern": "S (?P<file>\\S+)"}, "survivor_pattern", id="no-line-group"),
    pytest.param({"timeout_seconds": 0}, "timeout_seconds", id="timeout-0"),
    pytest.param({"timeout_seconds": 571}, "timeout_seconds", id="timeout-571"),
    pytest.param({"timeout_seconds": 540}, "timeout_seconds", id="timeout-default"),
    pytest.param({"timeout_seconds": True}, "timeout_seconds", id="timeout-bool"),
    pytest.param({"ok_exit_codes": [0, "2"]}, "ok_exit_codes", id="exit-non-int"),
    pytest.param({"ok_exit_codes": [0, 124]}, "ok_exit_codes", id="exit-124"),
    pytest.param({"ok_exit_codes": [127]}, "ok_exit_codes", id="exit-127"),
    pytest.param({"ok_exit_codes": [130]}, "ok_exit_codes", id="exit-130"),
    pytest.param({"ok_exit_codes": None}, "ok_exit_codes", id="results-no-ok"),
    pytest.param({"results_file": None}, "results_file", id="results-no-file"),
    pytest.param({"results_command": ["t", "report", "{files}"]}, "results_command", id="results-placeholder"),
    pytest.param({"results_command": ["t", "--since={base}"]}, "results_command", id="results-base"),
    pytest.param({"name": "a b"}, "name", id="name-space"),
    pytest.param({"name": "../x"}, "name", id="name-path"),
    pytest.param({"name": "parse"}, "name", id="name-reserved"),
    pytest.param({"name": "x" * 65}, "name", id="name-long"),
    pytest.param({"results_file": "/tmp/r.json"}, "results_file", id="rf-absolute"),
    pytest.param({"results_file": "reports/../r.json"}, "results_file", id="rf-dotdot"),
    pytest.param({"results_file": ".git/r.json"}, "results_file", id="rf-git"),
    pytest.param({"results_file": ".claude/r.json"}, "results_file", id="rf-claude"),
    pytest.param({"command": ["pip", "install", "x", "{files}"]}, "command", id="pip-install"),
    pytest.param({"command": ["npm", "i", "x", "{files}"]}, "command", id="npm-i"),
    pytest.param({"command": ["npm", "install", "{files}"]}, "command", id="npm-install"),
    pytest.param({"command": ["cargo", "install", "{files}"]}, "command", id="cargo-install"),
    pytest.param({"command": ["go", "install", "{files}"]}, "command", id="go-install"),
    pytest.param({"command": ["npx", "stryker", "{files}"]}, "command", id="npx"),
    pytest.param({"command": ["/usr/bin/npx", "stryker", "{files}"]}, "command", id="npx-path"),
    pytest.param({"command": ["npx", "stryker", "--no-install", "{files}"]}, "command", id="npx-flag-after"),
    pytest.param({"command": ["uvx", "mutmut", "{files}"]}, "command", id="uvx"),
    pytest.param({"command": ["pnpx", "x", "{files}"]}, "command", id="pnpx"),
    pytest.param({"command": ["bunx", "x", "{files}"]}, "command", id="bunx"),
    pytest.param({"command": ["npm", "exec", "x", "{files}"]}, "command", id="npm-exec"),
    pytest.param({"command": ["npm", "x", "x", "{files}"]}, "command", id="npm-x"),
    pytest.param({"command": ["pnpm", "dlx", "x", "{files}"]}, "command", id="pnpm-dlx"),
    pytest.param({"command": ["yarn", "dlx", "x", "{files}"]}, "command", id="yarn-dlx"),
    pytest.param({"command": ["bun", "x", "y", "{files}"]}, "command", id="bun-x"),
    pytest.param({"command": ["pipx", "run", "x", "{files}"]}, "command", id="pipx-run"),
    pytest.param({"command": ["uv", "tool", "run", "x", "{files}"]}, "command", id="uv-tool-run"),
    pytest.param({"command": ["dotnet", "tool", "restore", "{files}"]}, "command", id="dotnet-restore"),
    pytest.param({"command": ["go", "run", "x@v1", "{files}"]}, "command", id="go-run-version"),
    pytest.param({"command": ["sh", "-c", "x {files}"]}, "command", id="sh"),
    pytest.param({"command": ["bash", "-c", "{files}"]}, "command", id="bash"),
    pytest.param({"command": ["env", "X=1", "t", "{files}"]}, "command", id="env"),
    pytest.param({"results_command": ["npx", "stryker", "report"]}, "results_command", id="results-npx"),
])
def test_mutation_tool_field_faults(tmp_path: Path, changes: dict, field: str) -> None:  # AC2
    result = check(tmp_path, {"mutation_tools": [tool(**changes)]})
    assert result.returncode == 1, result.stdout
    assert any(re.search(rf"mutation_tools\[0\]\.{field}\b", line) for line in result.stdout.splitlines()), result.stdout


@pytest.mark.parametrize("seconds", [1, 570])
def test_timeout_bounds_pass(tmp_path: Path, seconds: int) -> None:
    assert check(tmp_path, {"mutation_tools": [tool(timeout_seconds=seconds)]}).returncode == 0


@pytest.mark.parametrize("command", [
    pytest.param(["npx", "--no-install", "stryker", "run", "{files}"], id="npx-no-install"),
    pytest.param(["npx", "--no", "stryker", "{files}"], id="npx-no"),
    pytest.param(["go", "run", "./cmd/mut", "{files}"], id="go-run-local"),
    pytest.param(["mutmut", "run", "--paths-to-mutate={base}", "{files}"], id="base-inside"),
    pytest.param(["cargo", "mutants", "{files}"], id="cargo-mutants"),
])
def test_guard_allows(tmp_path: Path, command: list) -> None:
    result = check(tmp_path, {"mutation_tools": [tool(command=command)]})
    assert result.returncode == 0, result.stdout


def test_an_entry_without_results_command_needs_neither_ok_codes_nor_results_file(tmp_path: Path) -> None:
    entry = {k: v for k, v in TOOL.items() if k not in ("results_command", "results_file", "ok_exit_codes")}
    assert check(tmp_path, {"mutation_tools": [entry]}).returncode == 0
```

- [ ] **Step 2: run RED.** `uv run pytest -q tests/test_configure.py -k "mutation_tool or guard or timeout_bounds or results_command"` — expected: most `test_mutation_tool_field_faults` cases fail (exit 0).

- [ ] **Step 3: GREEN.** Extend `mutation_tool_problems` with a call per entry to `entry_rules(where, entry)` returning a list, built from these rules (one problem line per failed rule, each starting `{where}.{field}: `):
  - `name`: a string matching `[A-Za-z0-9._-]{1,64}\Z` and not `parse`.
  - `command`: a non-empty list of strings; its first element contains neither `{files}` nor `{base}` (D42); `{files}` appears only as a whole element and at most once; at least one element contains `{files}` or `{base}`; and `launcher_problem(command)` is `None`.
  - `results_command` (when present): a non-empty list of strings; no element contains `{files}` or `{base}`; `launcher_problem` is `None`; and `ok_exit_codes` and `results_file` are both present (report the missing one under its own field name).
  - `ok_exit_codes` (when present): a non-empty list of integers (not `bool`), each `0 <= code <= 123`.
  - `results_file` (when present): a string; `path_problem` is `None`; no `..` component (`".." in value.split("/")`); not equal to or under `.git` or `.claude` (first component).
  - `killed_pattern`, `survived_pattern`: compile with `re.compile`; `pattern.groups >= 1`.
  - `survivor_pattern` (when present): compiles; `{"file", "line"} <= set(pattern.groupindex)`.
  - `timeout_seconds` (when present): an `int`, not `bool`; `540` is "the default; leave it out"; else `1 <= value <= 570`.

  `launcher_problem(argv)`:

```python
SHELLS = {"sh", "bash", "zsh", "dash", "env"}
ALWAYS = {"pnpx", "bunx", "uvx"}
SUBCOMMANDS = {("npm", "exec"), ("npm", "x"), ("pnpm", "dlx"), ("yarn", "dlx"), ("bun", "x"), ("pipx", "run"),
               ("pip", "install"), ("pip3", "install"), ("npm", "install"), ("npm", "i"), ("cargo", "install"),
               ("go", "install")}


def launcher_problem(argv: list[str]) -> str | None:
    head = posixpath.basename(argv[0])
    rest = argv[1:]
    if head in SHELLS:
        return f"{head!r} wraps the command; give the tool's own argv"
    if head in ALWAYS:
        return f"{head!r} downloads and runs a package"
    if rest and (head, rest[0]) in SUBCOMMANDS:
        return f"'{head} {rest[0]}' downloads or installs code"
    if head == "uv" and rest[:2] == ["tool", "run"]:
        return "'uv tool run' downloads and runs a package"
    if head == "dotnet" and rest[:2] == ["tool", "restore"]:
        return "'dotnet tool restore' downloads tools"
    if head == "go" and rest[:1] == ["run"] and any("@" in arg for arg in rest[1:]):
        return "'go run pkg@version' downloads code"
    if head == "npx":
        for arg in rest:
            if arg in ("--no-install", "--no"):
                return None
            if not arg.startswith("-"):
                return "'npx' without --no-install before the package may download it"
        return "'npx' without --no-install before the package may download it"
    return None
```

- [ ] **Step 4: run GREEN.** `uv run pytest -q tests/test_configure.py` — PASS.
- [ ] **Step 5: REFACTOR** (keep each rule a separate line; no shared regex that would hide a field name). Rerun Step 4.
- [ ] **Step 6: commit.** `git add skills/configure/scripts/check-defaults.py tests/test_configure.py && git commit -m "feat(configure): mutation_tools field rules and launcher guard (#140 A Task 2)"`

---

### Task 3: `mutation.py plan`: arguments, the defaults check, the base and each entry's status

**Tier:** strong — the base and the A24 filter decide whether an unreviewed command can be printed.

**Files:**
- Create: `skills/survivability/scripts/mutation.py`
- Create: `tests/scripts/mutation_support.py`
- Test: `tests/scripts/test_mutation_plan.py`

**Callers that move with this task:** none (new).

**Reviewer looks at:**
- base ref order — mutation: try local `main` before `origin/main` — killed by: `test_base_prefers_origin_main`, `test_on_main_with_unpushed_commits_origin_main_is_the_base`
- A24 equality — mutation: compare only `name` (or only `command`) — killed by: `test_an_entry_edited_on_the_branch_is_changed_on_branch[timeout]`
- no defaults file at `<rev>` — mutation: treat as "every entry unchanged" — killed by: `test_no_defaults_file_at_the_base_means_every_entry_is_changed`
- `--skip` of an unknown name — mutation: ignore it, or check it after the run folder is made — killed by: `test_an_unknown_skip_name_is_exit_2`
- unexpected errors — mutation: let the exception escape — killed by: `test_an_unexpected_error_is_exit_2_not_1` (written in Task 5, where the exclude write gives it a real exception; C2 covers both)

- Satisfies Spec AC: AC11; AC25; AC33 (second half); AC36; AC16 (`plan`'s half); AC30 (`no-files`)
- Decisions applied: D17/A24, D27, D30, A3, A5, A6, A8, A9
- **Test retention:** **Permanent**

- [ ] **Step 1: support module.** Create `tests/scripts/mutation_support.py`:

```python
"""Git repositories with mutation_tools entries, for the mutation.py tests (#140)."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from log_support import isolated  # noqa: F401  (autouse in every module that imports it, A9)

REPO = Path(__file__).resolve().parents[2]
MUTATION = REPO / "skills" / "survivability" / "scripts" / "mutation.py"
RUN_ID_RE = re.compile(r"\d{8}T\d{6}Z-[0-9a-f]{8}\Z")
STUB = "import sys\nprint('Killed: 1')\nprint('Survived: 0')\n"
ENTRY = {"name": "stub", "paths": ["src/**/*.py"], "command": [sys.executable, "stub.py", "{files}"],
         "killed_pattern": "Killed: (\\d+)", "survived_pattern": "Survived: (\\d+)"}
NOTES = "".join(f"line{i} = {i}\n" for i in range(1, 21))


def git(root: Path, *args: str) -> str:
    env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"}
    return subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, text=True, env=env).stdout


def write(root: Path, files: dict[str, str]) -> None:
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def commit(root: Path, files: dict[str, str], message: str = "change") -> None:
    write(root, files)
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", message)


def make_repo(root: Path, entries: list[dict] | None = None, extra: dict[str, str] | None = None,
              branch: str = "main") -> Path:
    """A repository whose base commit on `branch` holds the defaults file, then a `work` branch."""
    root.mkdir(parents=True, exist_ok=True)
    git(root, "init", "-q", "-b", branch)
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "test")
    git(root, "config", "commit.gpgsign", "false")
    files = {"src/api.py": "x = 1\n", "src/notes/api.py": NOTES, "docs/x.md": "doc\n",
             "stub.py": STUB, ".gitignore": "reports/\n"}
    if entries is not None:
        files[".claude/resistance-engine.json"] = json.dumps({"mutation_tools": entries}, indent=1)
    files.update(extra or {})
    commit(root, files, "base")
    git(root, "checkout", "-q", "-b", "work")
    return root


def plan(root: Path, *args: str, cwd: Path | None = None, env: dict | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(MUTATION), "plan", *args], cwd=cwd or root, env=env,
                          capture_output=True, text=True, timeout=120)


def run_folders(root: Path) -> set[str]:
    folder = root / ".resistance-mutation"
    if folder.is_symlink() or not folder.is_dir():
        return set()
    return {name for name in os.listdir(folder) if RUN_ID_RE.match(name)}


def assert_untouched(root: Path, before: frozenset[str] = frozenset()) -> None:
    """A refused plan wrote nothing: no new run folder, no exclude entry (R27)."""
    assert run_folders(root) <= before
    exclude = Path(git(root, "rev-parse", "--path-format=absolute", "--git-path", "info/exclude").strip())
    assert not exclude.exists() or "/.resistance-mutation/" not in exclude.read_text().splitlines()


def plan_json(root: Path, *args: str) -> dict:
    result = plan(root, *args)
    assert result.returncode in (0, 1), result.stdout + result.stderr
    return json.loads(result.stdout)


def entry(data: dict, name: str = "stub") -> dict:
    return next(e for e in data["entries"] if e["name"] == name)


def run_line(line: str, timeout: float = 700) -> subprocess.CompletedProcess[str]:
    # From the filesystem root, so the line's own `cd` is what puts the tool in the repository.
    return subprocess.run(["bash", "-c", line], cwd="/", capture_output=True, text=True, timeout=timeout)


def path_with(tmp_path: Path, **tools: str | None) -> dict:
    """A PATH holding git and python plus the named tools (a name mapped to None is left out)."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    for name in ("git", Path(sys.executable).name):
        found = shutil.which(name) or sys.executable
        (bin_dir / name).symlink_to(found)
    for alias, real in tools.items():
        if real:
            (bin_dir / alias).symlink_to(shutil.which(real))
    return dict(os.environ, PATH=str(bin_dir))


```

- [ ] **Step 2: RED tests.** Create `tests/scripts/test_mutation_plan.py`:

```python
"""mutation.py plan: what it plans and refuses (#140 spec, plan 140-A)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from mutation_support import ENTRY, assert_untouched, commit, entry, git, isolated, make_repo, plan, plan_json  # noqa: F401


def test_an_unchanged_entry_is_planned_and_unmatched_files_are_listed(tmp_path: Path) -> None:  # AC3 (statuses)
    root = make_repo(tmp_path / "r", [ENTRY])
    commit(root, {"src/api.py": "x = 2\n", "docs/x.md": "doc 2\n"})
    data = plan_json(root)
    assert entry(data)["status"] == "planned"
    assert entry(data)["files"] == ["src/api.py"]
    assert data["unmatched"] == ["docs/x.md"]


@pytest.mark.parametrize("change", ["command", "timeout", "new"])
def test_an_entry_edited_on_the_branch_is_changed_on_branch(tmp_path: Path, change: str) -> None:  # AC25
    root = make_repo(tmp_path / "r", [ENTRY])
    edited = dict(ENTRY)
    if change == "command":
        edited["command"] = [*ENTRY["command"], "--fast"]
    elif change == "timeout":
        edited["timeout_seconds"] = 100
    else:
        edited["name"] = "other"
    commit(root, {".claude/resistance-engine.json": json.dumps({"mutation_tools": [edited]}),
                  "src/api.py": "x = 2\n"})
    result = plan(root)
    assert result.returncode == 0, result.stderr
    data = json.loads(result.stdout)
    item = entry(data, edited["name"])
    assert (item["status"], item["steps"], item["files"]) == ("changed-on-branch", [], ["src/api.py"])


def test_no_defaults_file_at_the_base_means_every_entry_is_changed(tmp_path: Path) -> None:  # AC25
    root = make_repo(tmp_path / "r", None)
    commit(root, {".claude/resistance-engine.json": json.dumps({"mutation_tools": [ENTRY]}), "src/api.py": "y\n"})
    assert entry(plan_json(root))["status"] == "changed-on-branch"


def test_an_entry_matching_no_changed_file_is_no_files(tmp_path: Path) -> None:  # AC30
    root = make_repo(tmp_path / "r", [ENTRY])
    commit(root, {"docs/x.md": "doc 2\n"})
    result = plan(root)
    assert result.returncode == 0
    item = entry(json.loads(result.stdout))
    assert (item["status"], item["steps"]) == ("no-files", [])


def test_skip_marks_the_entry_skipped(tmp_path: Path) -> None:  # AC16 (plan)
    second = dict(ENTRY, name="second")
    root = make_repo(tmp_path / "r", [ENTRY, second])
    commit(root, {"src/api.py": "x = 2\n"})
    data = plan_json(root, "--skip", "second")
    assert (entry(data, "second")["status"], entry(data, "second")["steps"]) == ("skipped", [])
    assert entry(data, "second")["files"] == ["src/api.py"]
    assert entry(data)["status"] == "planned"


def test_an_unknown_skip_name_is_exit_2(tmp_path: Path) -> None:  # AC16
    root = make_repo(tmp_path / "r", [ENTRY])
    commit(root, {"src/api.py": "x = 2\n"})
    result = plan(root, "--skip", "nosuch")
    assert result.returncode == 2 and "nosuch" in result.stderr and result.stdout == ""
    assert_untouched(root)


def test_base_is_an_unknown_argument(tmp_path: Path) -> None:  # AC11
    root = make_repo(tmp_path / "r", [ENTRY])
    assert plan(root, "--base", "HEAD").returncode == 2


def test_base_is_the_merge_base_with_local_main(tmp_path: Path) -> None:  # AC11, AC33
    root = make_repo(tmp_path / "r", [dict(ENTRY, command=[*ENTRY["command"], "--since={base}"])])
    base = git(root, "rev-parse", "HEAD").strip()
    commit(root, {"src/api.py": "x = 2\n"})
    data = plan_json(root)
    assert data["base"] == base and len(base) == 40


def test_base_prefers_origin_main(tmp_path: Path) -> None:  # AC33, D27, R26
    root = make_repo(tmp_path / "r", [ENTRY])
    commit(root, {"src/api.py": "x = 2\n"}, "w1")
    w1 = git(root, "rev-parse", "HEAD").strip()
    git(root, "update-ref", "refs/remotes/origin/main", w1)
    commit(root, {"src/api.py": "x = 3\n"}, "w2")
    assert plan_json(root)["base"] == w1  # local main would give the base commit


def test_on_main_with_unpushed_commits_origin_main_is_the_base(tmp_path: Path) -> None:  # D27
    root = make_repo(tmp_path / "r", [ENTRY])
    pushed = git(root, "rev-parse", "HEAD").strip()
    git(root, "checkout", "-q", "main")
    git(root, "update-ref", "refs/remotes/origin/main", pushed)
    commit(root, {"src/api.py": "x = 2\n"})
    data = plan_json(root)
    assert data["base"] == pushed and entry(data)["files"] == ["src/api.py"]


def test_master_is_used_when_there_is_no_main(tmp_path: Path) -> None:
    root = make_repo(tmp_path / "r", [ENTRY], branch="master")
    commit(root, {"src/api.py": "x = 2\n"})
    assert entry(plan_json(root))["status"] == "planned"


def test_no_base_ref_is_exit_2_naming_the_refs(tmp_path: Path) -> None:  # AC11
    root = make_repo(tmp_path / "r", [ENTRY], branch="trunk")
    result = plan(root)
    assert result.returncode == 2
    for ref in ("origin/main", "origin/master", "main", "master"):
        assert ref in result.stderr
    assert_untouched(root)


@pytest.mark.parametrize("bad", [
    {"command": ["bash", "-c", "x {files}"]},
    {"timeout_seconds": 100000},
])
def test_a_defaults_file_that_fails_its_check_stops_plan(tmp_path: Path, bad: dict) -> None:  # AC36, D30
    root = make_repo(tmp_path / "r", [dict(ENTRY, **bad)])
    commit(root, {"src/api.py": "x = 2\n"})
    result = plan(root)
    assert result.returncode == 2 and result.stdout == ""
    assert "mutation_tools[0]" in result.stderr
    assert_untouched(root)


def test_no_mutation_tools_key_is_exit_2(tmp_path: Path) -> None:  # A5
    root = make_repo(tmp_path / "r", None)
    result = plan(root)
    assert result.returncode == 2 and "mutation_tools" in result.stderr


def test_a_defaults_file_without_the_key_is_exit_2(tmp_path: Path) -> None:  # A5, R34
    root = make_repo(tmp_path / "r", None, extra={".claude/resistance-engine.json": '{"run_logs": "main-checkout"}'})
    result = plan(root)
    assert result.returncode == 2 and "mutation_tools" in result.stderr and result.stdout == ""
    assert_untouched(root)
```

- [ ] **Step 3: run RED.** `uv run pytest -q tests/scripts/test_mutation_plan.py` — expected: every test fails (`mutation.py` doesn't exist).

- [ ] **Step 4: GREEN.** Create `mutation.py` (shebang, docstring naming `plan` and `parse` and saying neither executes a configured command, D21). Interfaces the tests fix:
  - `main(argv)`: `argparse` with subcommand `plan` taking `--skip NAME` (repeatable); `parse` is added in 140-B. Errors print `mutation: <message>` to stderr and return 2; argparse's own errors exit 2. Any other exception is caught in `main` and becomes `mutation: unexpected error: <type>: <message>` with exit 2, never a traceback with exit 1 (R32). The JSON is printed once, at the end; stdout and `state.json` use `json.dumps(..., ensure_ascii=True)`, so a surrogate-escaped name never fails to encode.
  - Every git call goes through one helper `run_git(root, *args) -> bytes` with `cwd=root`; text is decoded as UTF-8 with `surrogateescape` (R29, R32).
  - All exit-2 checks of Tasks 3, 5 and 6 (defaults, `--skip`, base, `timeout`, dirty tree, run folder, `check-ignore`) run before the first write (R27).
  - `repo_root() -> Path`: `git rev-parse --show-toplevel`.
  - `check_defaults(root)`: runs `[sys.executable, <scripts>/../../configure/scripts/check-defaults.py, root/.claude/resistance-engine.json]`; non-zero → exit 2 with its stdout and "any problem in the file stops the lane until it is fixed". First, before running it: a missing file, or one with no `mutation_tools` key, → exit 2 with `mutation: no mutation_tools in .claude/resistance-engine.json; nothing to plan` (A5).
  - `resolve_base(root) -> str`: first of `refs/remotes/origin/main`, `refs/remotes/origin/master`, `refs/heads/main`, `refs/heads/master` that `git rev-parse --verify -q` finds; then `git merge-base HEAD <ref>`; none or a failing merge base → exit 2 naming `origin/main, origin/master, main, master`.
  - `base_entries(root, rev) -> list[dict] | None`: `git show <rev>:.claude/resistance-engine.json`, parsed; `None` when absent, unparsable, or `mutation_tools` not a list.
  - `changed_files(root, rev) -> list[str]`: `git -c core.quotePath=false diff -z -M --no-relative --name-only --diff-filter=d <rev> HEAD`, split on `\0`, empty names dropped.
  - `glob_regex(pattern)`: a verbatim copy of `skills/assessing-risk/scripts/risk-paths.py:88-106` (the spec forbids importing it from a High path); a file matches an entry when any of its `paths` regexes `fullmatch`es it.
  - Status per entry in A3's order: `changed-on-branch` when no entry in `base_entries` equals it (`==` on the parsed dicts); `skipped` when named by `--skip`; `no-files` when no file matches; else `planned`. Every entry lists its matched `files`; `steps` is `[]` in this task.
  - Output: `{"run": null, "base": <rev>, "entries": [...], "unmatched": [changed files no entry matches]}` as JSON on stdout, exit 0 (the run id and steps arrive in Tasks 5–6).

- [ ] **Step 5: run GREEN.** `uv run pytest -q tests/scripts/test_mutation_plan.py` — PASS. Then `python3 skills/writing-skills/scripts/check-skill.py skills/survivability` — confirm no new error (an unreferenced script is at most a warning; 140-C references it).

- [ ] **Step 6: REFACTOR, then commit.** `git add skills/survivability/scripts/mutation.py tests/scripts/mutation_support.py tests/scripts/test_mutation_plan.py && git commit -m "feat(survivability): mutation.py plan statuses, base and A24 filter (#140 A Task 3)"`

---

### Task 4: Changed lines from the diff

**Tier:** standard — a parser with complete tests; no command boundary.

**Files:**
- Modify: `skills/survivability/scripts/mutation.py` (`changed_lines`)
- Test: `tests/scripts/test_mutation_plan.py`

**Callers that move with this task:** none.

**Reviewer looks at:**
- a pure-deletion hunk marks the lines before and after — mutation: mark only the line before — killed by: `test_a_deletion_marks_the_lines_around_it`
- line numbers are HEAD's — mutation: use the `-` side of the hunk header — killed by: `test_changed_lines_are_numbered_as_in_head`
- rename counts only content changes — mutation: drop `-M` — killed by: `test_a_rename_counts_only_its_changed_line`
- user diff config can't change parsing — mutation: drop `--src-prefix/--dst-prefix` — killed by: `test_user_diff_settings_do_not_change_the_result`

- Satisfies Spec AC: AC31; AC21 (the lines half; placement is 140-B)
- Decisions applied: A4, A21 (spec)
- **Test retention:** **Permanent**

- [ ] **Step 1: RED tests.** Append:

```python
import importlib.util

from mutation_support import MUTATION, NOTES


def module():
    spec = importlib.util.spec_from_file_location("mutation_under_test", MUTATION)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


def lines_for(root: Path) -> dict[str, list[int]]:
    mutation = module()
    rev = git(root, "merge-base", "HEAD", "main").strip()
    return {name: sorted(lines) for name, lines in mutation.changed_lines(root, rev).items()}


def test_changed_lines_are_numbered_as_in_head(tmp_path: Path) -> None:
    root = make_repo(tmp_path / "r", [ENTRY])
    text = NOTES.splitlines(keepends=True)
    text[4] = "line5 = 50\n"
    commit(root, {"src/notes/api.py": "new = 0\n" + "".join(text)})
    assert lines_for(root)["src/notes/api.py"] == [1, 6]


def test_a_deletion_marks_the_lines_around_it(tmp_path: Path) -> None:  # AC21
    root = make_repo(tmp_path / "r", [ENTRY])
    text = NOTES.splitlines(keepends=True)
    commit(root, {"src/notes/api.py": "".join(text[:10] + text[12:])})
    assert lines_for(root)["src/notes/api.py"] == [10, 11]


def test_a_rename_counts_only_its_changed_line(tmp_path: Path) -> None:  # AC31
    root = make_repo(tmp_path / "r", [ENTRY])
    git(root, "mv", "src/notes/api.py", "src/notes/b.py")
    text = NOTES.splitlines(keepends=True)
    text[7] = "line8 = 80\n"
    commit(root, {"src/notes/b.py": "".join(text)})
    result = lines_for(root)
    assert result == {"src/notes/b.py": [8]}


def test_user_diff_settings_do_not_change_the_result(tmp_path: Path) -> None:  # AC31
    root = make_repo(tmp_path / "r", [ENTRY], extra={".gitattributes": "*.py diff=upper\n"})
    for key, value in (("diff.noprefix", "true"), ("diff.relative", "true"), ("diff.mnemonicPrefix", "true"),
                       ("diff.upper.textconv", "tr a-z A-Z"), ("diff.external", "false")):
        git(root, "config", key, value)
    commit(root, {"src/a b.py": "a = 1\n", "src/é.py": "e = 1\n", "src/notes/api.py": NOTES + "tail = 1\n"})
    assert lines_for(root) == {"src/a b.py": [1], "src/notes/api.py": [21], "src/é.py": [1]}


def test_a_name_git_quotes_is_still_read(tmp_path: Path) -> None:  # A4
    root = make_repo(tmp_path / "r", [ENTRY])
    commit(root, {'src/q"uote.py': "q = 1\n", "src/tab\tname.py": "t = 1\n"})
    assert lines_for(root) == {'src/q"uote.py': [1], "src/tab\tname.py": [1]}
```

- [ ] **Step 2: run RED.** `uv run pytest -q tests/scripts/test_mutation_plan.py -k "lines or deletion or rename or diff_settings or quotes"` — fails (`changed_lines` missing).

- [ ] **Step 3: GREEN.** `changed_lines(root, rev) -> dict[str, set[int]]`: run `git -c core.quotePath=false diff -M -U0 --no-color --no-ext-diff --no-textconv --no-relative --src-prefix=a/ --dst-prefix=b/ <rev> HEAD` with `cwd=root` and `text=False`; decode as UTF-8 with `surrogateescape`. For each line:
  - `+++ b/<path>` → current file (git ends the header with a TAB when the name has a space: strip one trailing TAB); `+++ "b/..."` → C-unquote (`\\`, `\"`, `\t`, `\n`, and `\ooo` octal bytes, decoded as UTF-8) then strip `b/`; `+++ /dev/null` → no current file.
  - `@@ -a[,b] +c[,d] @@` (regex `^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@`): with `d` absent meaning 1; `d > 0` adds `c .. c+d-1`; `d == 0` adds `c` (when `c >= 1`) and `c + 1`.
  Files with no hunks (pure renames, mode changes) don't appear.

- [ ] **Step 4: run GREEN.** `uv run pytest -q tests/scripts/test_mutation_plan.py` — PASS.
- [ ] **Step 5: REFACTOR,** rerun.
- [ ] **Step 6: commit.** `git add skills/survivability/scripts/mutation.py tests/scripts/test_mutation_plan.py && git commit -m "feat(survivability): mutation.py changed lines from the diff (#140 A Task 4)"`

---

### Task 5: The run folder: preflight refusals, exclude entry, purge and state file

**Tier:** strong — every file-system write and delete `plan` makes is here (R14, R15).

**Files:**
- Modify: `skills/survivability/scripts/mutation.py`
- Test: `tests/scripts/test_mutation_plan.py`

**Callers that move with this task:** none.

**Reviewer looks at:**
- dirty-tree exemption covers exactly the two logs — mutation: exempt any `.jsonl` — killed by: `test_a_dirty_tracked_file_is_refused[other-jsonl]`
- symlinked run folder refused before any write — mutation: drop the `is_symlink` check — killed by: `test_a_symlinked_run_folder_is_refused`
- tracked run folder refused — mutation: drop the `ls-files` check — killed by: `test_a_tracked_run_folder_is_refused`
- purge age threshold 7 days — mutation: 7 days to 1 day — killed by: `test_purge_removes_only_old_run_folders` (the 6-day folder survives)
- purge never follows links — mutation: `os.walk(followlinks=True)`, or `os.rmdir` on a directory symlink — killed by: `test_purge_removes_only_old_run_folders` (the targets and the symlinked child's old run survive)
- exclude entry in the worktree's exclude file — mutation: write `.git/info/exclude` literally — killed by: `test_a_linked_worktree_uses_its_git_path_exclude`

- Satisfies Spec AC: AC4 (first half); AC23; AC31 (through `plan`); AC33 (first half); AC34 (exclude); AC38; AC39 (`plan`'s half); the `timeout` refusal (spec `plan` step 1)
- Decisions applied: D23, D26 (purge, symlink refusal), D29 (run id, tracked folder), A7, A22 (spec)
- **Test retention:** **Permanent**

- [ ] **Step 1: RED tests.** Append:

```python
import os
import shutil
import time

from mutation_support import NOTES, RUN_ID_RE, path_with, run_folders  # noqa: F401


@pytest.mark.parametrize("dirty", ["staged", "unstaged", "other-jsonl"])
def test_a_dirty_tracked_file_is_refused(tmp_path: Path, dirty: str) -> None:  # AC4
    root = make_repo(tmp_path / "r", [ENTRY], extra={"notes.jsonl": "{}\n"})
    commit(root, {"src/api.py": "x = 2\n"})
    if dirty == "other-jsonl":
        (root / "notes.jsonl").write_text("{}\n{}\n")
        name = "notes.jsonl"
    else:
        (root / "src/api.py").write_text("x = 3\n")
        name = "src/api.py"
        if dirty == "staged":
            git(root, "add", "src/api.py")
    result = plan(root)
    assert result.returncode == 2 and name in result.stderr and result.stdout == ""
    assert_untouched(root)


def test_the_two_logs_may_be_dirty(tmp_path: Path) -> None:  # AC23
    root = make_repo(tmp_path / "r", [ENTRY], extra={".review_log.jsonl": "", ".run_records.jsonl": ""})
    commit(root, {"src/api.py": "x = 2\n"})
    (root / ".review_log.jsonl").write_text("{}\n")
    (root / ".run_records.jsonl").write_text("{}\n")
    assert plan(root).returncode == 0


def test_the_plan_writes_a_state_file_in_a_run_folder(tmp_path: Path) -> None:
    root = make_repo(tmp_path / "r", [ENTRY])
    commit(root, {"src/api.py": "x = 2\n"})
    (root / "scratch.txt").write_text("untracked\n")
    data = plan_json(root)
    assert RUN_ID_RE.match(data["run"])
    run = root / ".resistance-mutation" / data["run"]
    state = json.loads((run / "state.json").read_text())
    assert state["base"] == data["base"] and state["head"] == git(root, "rev-parse", "HEAD").strip()
    assert state["untracked"] == ["scratch.txt"]
    assert state["changed_lines"] == {"src/api.py": [1]}
    assert [p.name for p in run.iterdir() if p.name.startswith("state")] == ["state.json"]  # no temp file left
    assert git(root, "status", "--porcelain", "--untracked-files=all").splitlines() == ["?? scratch.txt"]


def test_plan_reads_changed_lines_from_a_subdirectory_despite_diff_settings(tmp_path: Path) -> None:  # AC31, R29
    root = make_repo(tmp_path / "r", [ENTRY])
    for key, value in (("diff.relative", "true"), ("diff.noprefix", "true")):
        git(root, "config", key, value)
    commit(root, {"src/api.py": "x = 2\n", "src/notes/api.py": NOTES + "tail = 1\n", "src/é.py": "e = 1\n"})
    data = json.loads(plan(root, cwd=root / "src").stdout)
    assert entry(data)["files"] == ["src/api.py", "src/notes/api.py", "src/é.py"]
    state = json.loads((root / ".resistance-mutation" / data["run"] / "state.json").read_text())
    assert state["changed_lines"] == {"src/api.py": [1], "src/notes/api.py": [21], "src/é.py": [1]}


def test_a_symlinked_run_folder_is_refused(tmp_path: Path) -> None:  # AC33
    root = make_repo(tmp_path / "r", [ENTRY])
    commit(root, {"src/api.py": "x = 2\n"})
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "keep.txt").write_text("keep\n")
    (root / ".resistance-mutation").symlink_to(outside, target_is_directory=True)
    result = plan(root)
    assert result.returncode == 2 and "symlink" in result.stderr
    assert sorted(p.name for p in outside.iterdir()) == ["keep.txt"]
    assert_untouched(root)


def test_a_run_folder_that_is_a_file_is_refused(tmp_path: Path) -> None:
    root = make_repo(tmp_path / "r", [ENTRY])
    commit(root, {"src/api.py": "x = 2\n"})
    (root / ".resistance-mutation").write_text("x\n")
    result = plan(root)
    assert result.returncode == 2 and "not a directory" in result.stderr
    assert_untouched(root)


@pytest.mark.parametrize("where", ["root", "subdirectory"])
def test_a_tracked_run_folder_is_refused(tmp_path: Path, where: str) -> None:  # AC39, R29
    root = make_repo(tmp_path / "r", [ENTRY])
    commit(root, {".resistance-mutation/20260101T000000Z-deadbeef/summary.json": "{}\n", "src/api.py": "x = 2\n"})
    result = plan(root, cwd=root if where == "root" else root / "src")
    assert result.returncode == 2 and ".resistance-mutation" in result.stderr and "tracked" in result.stderr
    assert_untouched(root, frozenset({"20260101T000000Z-deadbeef"}))


def test_no_timeout_on_the_path_is_exit_2(tmp_path: Path) -> None:
    root = make_repo(tmp_path / "r", [ENTRY])
    commit(root, {"src/api.py": "x = 2\n"})
    result = plan(root, env=path_with(tmp_path))
    assert result.returncode == 2 and "GNU timeout" in result.stderr
    assert_untouched(root)


def age(path: Path, days: float) -> None:
    stamp = time.time() - days * 86400
    os.utime(path, (stamp, stamp), follow_symlinks=False)


def test_purge_removes_only_old_run_folders(tmp_path: Path) -> None:  # AC38, R30
    root = make_repo(tmp_path / "r", [ENTRY])
    commit(root, {"src/api.py": "x = 2\n"})
    folder = root / ".resistance-mutation"
    target = tmp_path / "target.txt"
    target.write_text("keep\n")
    target_dir = tmp_path / "target-dir"
    target_dir.mkdir()
    (target_dir / "inside.txt").write_text("keep\n")
    linked_target = tmp_path / "linked-run"
    linked_target.mkdir()
    (linked_target / "state.json").write_text("{}\n")
    (linked_target / "data.txt").write_text("keep\n")
    old, six_days, fresh, file_link, dir_link = (folder / f"2026010{i}T000000Z-0000000{i}" for i in range(1, 6))
    for run in (old, six_days, fresh, file_link, dir_link):
        run.mkdir(parents=True)
        (run / "state.json").write_text("{}\n")
    (file_link / "link").symlink_to(target)
    (dir_link / "dirlink").symlink_to(target_dir, target_is_directory=True)
    keep = folder / "keep-me"
    keep.mkdir()
    (keep / "state.json").write_text("{}\n")
    child_link = folder / "20260106T000000Z-00000006"
    child_link.symlink_to(linked_target, target_is_directory=True)
    for path in (old, file_link, dir_link, keep):
        age(path / "state.json", 8)
    age(six_days / "state.json", 6)
    age(linked_target / "state.json", 8)
    data = plan_json(root)
    assert not old.exists() and not file_link.exists() and not dir_link.exists()
    assert target.read_text() == "keep\n" and (target_dir / "inside.txt").read_text() == "keep\n"
    assert six_days.exists() and fresh.exists() and keep.exists() and child_link.is_symlink()
    assert sorted(p.name for p in linked_target.iterdir()) == ["data.txt", "state.json"]
    assert (folder / data["run"]).is_dir()


def test_an_unexpected_error_is_exit_2_not_1(tmp_path: Path) -> None:  # R32
    root = make_repo(tmp_path / "r", [ENTRY])
    commit(root, {"src/api.py": "x = 2\n"})
    shutil.rmtree(root / ".git" / "info")
    (root / ".git" / "info").write_text("not a folder\n")  # creating the exclude file's parent raises
    result = plan(root)
    assert result.returncode == 2 and "Traceback" not in result.stderr and "unexpected error" in result.stderr


def exclude_file(root: Path) -> Path:
    return Path(git(root, "rev-parse", "--path-format=absolute", "--git-path", "info/exclude").strip())


def test_the_exclude_entry_goes_on_its_own_line(tmp_path: Path) -> None:  # R36
    root = make_repo(tmp_path / "r", [ENTRY])
    commit(root, {"src/api.py": "x = 2\n"})
    exclude_file(root).write_text("*.tmp")  # no trailing newline
    plan_json(root)
    plan_json(root)
    assert exclude_file(root).read_text().splitlines() == ["*.tmp", "/.resistance-mutation/"]


def test_a_linked_worktree_uses_its_git_path_exclude(tmp_path: Path) -> None:  # AC34
    root = make_repo(tmp_path / "r", [ENTRY])
    git(root, "checkout", "-q", "main")
    tree = tmp_path / "wt"
    git(root, "worktree", "add", "-q", "-b", "wt-branch", str(tree))
    commit(tree, {"src/api.py": "x = 2\n"})
    data = plan_json(tree)
    assert "/.resistance-mutation/" in exclude_file(tree).read_text().splitlines()
    assert (tree / ".resistance-mutation" / data["run"]).is_dir()
    assert not (root / ".resistance-mutation").exists()
    assert git(tree, "status", "--porcelain").strip() == ""
```


- [ ] **Step 2: run RED.** `uv run pytest -q tests/scripts/test_mutation_plan.py` — the new tests fail.

- [ ] **Step 3: GREEN.** In `plan`, after the defaults check and before computing statuses, in this order:
  Every check below that can exit 2 (steps 1, 2 and 4, and Task 6's `check-ignore`) runs before step 5, the first write (R27).
  1. `timeout = shutil.which("timeout") or shutil.which("gtimeout")`; none → exit 2 ("needs GNU timeout (coreutils); stop and tell the owner"). The step lines use the path found.
  2. Dirty tree: `git status --porcelain=v1 -z --untracked-files=no`; every path except `.review_log.jsonl` and `.run_records.jsonl` (exact names at the root) is dirty; any → exit 2 naming them.
  3. Untracked snapshot: `git ls-files -z --others --exclude-standard`.
  4. `folder = root / ".resistance-mutation"`: if it is a symlink → exit 2 saying "is a symlink"; if it exists and isn't a directory → exit 2 saying "is not a directory". `git ls-files -z -- .resistance-mutation` (from `root`) non-empty → exit 2 saying the folder is tracked.
  5. Exclude: `git rev-parse --path-format=absolute --git-path info/exclude` (run in `root`); create its parent; append `/.resistance-mutation/` on its own line if no line equals it, writing a newline first when the file doesn't end in one (R36).
  6. Purge: for each direct child of `folder` (by `os.scandir`, `follow_symlinks=False`) whose name matches `^\d{8}T\d{6}Z-[0-9a-f]{8}$`, that is a real directory, and whose `state.json` (by `os.lstat`, a regular file) has `st_mtime` older than 7 × 86400 s: delete bottom-up with `os.walk(child, topdown=False, followlinks=False)`: for every name in both `filenames` and `dirnames`, `os.unlink` it when `lstat` says it isn't a real directory (files and symlinks, including symlinks to directories, which `os.walk` lists in `dirnames`), else `os.rmdir`; then `os.rmdir(child)`. The age is read from the run folder's own `state.json`, so a symlinked child is skipped before any age is read.
  7. Run id `time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()) + "-" + secrets.token_hex(4)`; `os.makedirs(folder / run, exist_ok=False)`.
  8. Write `state.json` last, atomically (a temp file in the run folder, then `os.replace`; R36); its mtime marks the start (A7): `{"run", "base", "head", "changed_lines": {file: sorted list}, "untracked": sorted list, "entries": [the plan's entries], "results_files": {}}` (Task 6 fills steps and results hashes; write the state after all steps are known).
  The run id goes in the output's `"run"`.

  The `run_id` format check (`^\d{8}T\d{6}Z-[0-9a-f]{8}$`) becomes a module constant `RUN_ID` that 140-B's `parse` reuses.

- [ ] **Step 4: run GREEN.** `uv run pytest -q tests/scripts/test_mutation_plan.py` — PASS.
- [ ] **Step 5: REFACTOR:** move the new imports to the top of the test file; rerun.
- [ ] **Step 6: commit.** `git add skills/survivability/scripts/mutation.py tests/scripts/test_mutation_plan.py && git commit -m "feat(survivability): mutation.py run folder, refusals, purge and state (#140 A Task 5)"`

---

### Task 6: The printed step lines

**Tier:** strong — the command boundary (R9): quoting, the argv record and the timeout wrapper.

**Files:**
- Modify: `skills/survivability/scripts/mutation.py`
- Test: `tests/scripts/test_mutation_steps.py` (new; reuses `mutation_support`)

**Callers that move with this task:** none.

**Reviewer looks at:**
- every word quoted — mutation: leave file names unquoted — killed by: `test_hostile_file_names_stay_single_arguments`
- leading `-` becomes `./` — mutation: drop the prefix — killed by: same test (`./-x.py`)
- the argv is written once and run from `"$@"` — mutation: print the argv twice (in `printf` and in the command) — killed by: `test_the_argv_record_equals_the_planned_argv`
- `timeout -k 10 <seconds>` — mutation: drop `-k 10` — killed by: `test_a_forking_command_is_killed_within_the_grace` (the tool ignores TERM)
- only regular files reach `{files}` (D41) — mutation: drop the HEAD-mode or the `lstat` check — killed by: `test_only_regular_files_reach_the_tool`
- results step only after the command step, with its `results_file` hash recorded — mutation: record no hash — killed by: `test_results_file_is_hashed_and_must_be_ignored`
- an unignored `results_file` refused — mutation: skip `check-ignore`, or refuse only on status 1 — killed by: same test, `test_a_symlinked_reports_folder_is_refused`

- Satisfies Spec AC: AC3; AC6; AC9 (the line's half; `parse`'s `timeout` is 140-B); AC27; AC28; AC35 (`plan`'s half); AC37 (second half)
- Decisions applied: D21, D26, D31, D35, D41, A6/A27/A28 (spec)
- **Test retention:** **Permanent**

- [ ] **Step 1: RED tests.** Create `tests/scripts/test_mutation_steps.py`:

```python
"""mutation.py plan: the printed step lines (#140 spec AC3, AC6, AC9, AC27, AC28, AC35, AC37)."""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from pathlib import Path

from mutation_support import (ENTRY, assert_untouched, commit, entry, git, isolated, make_repo, path_with,  # noqa: F401
                              plan, plan_json, run_line)

ECHO = ("import json, sys\n"
        "open(sys.argv[1], 'w').write(json.dumps(sys.argv[2:]))\n"
        "print('Killed: 1')\nprint('Survived: 0')\n")


def echo_entry(**changes: object) -> dict:
    return dict(ENTRY, command=[sys.executable, "echo_args.py", "args.json", "{files}"], **changes)


def test_one_step_runs_the_command_on_the_matched_files(tmp_path: Path) -> None:  # AC3
    root = make_repo(tmp_path / "r", [echo_entry()], extra={"echo_args.py": ECHO, ".gitignore": "args.json\n"})
    commit(root, {"src/api.py": "x = 2\n", "src/notes/api.py": "n = 1\n", "docs/x.md": "d\n"})
    data = plan_json(root)
    steps = entry(data)["steps"]
    assert [s["step"] for s in steps] == ["0-1"]
    assert "timeout" in steps[0]["line"] and "-k 10 540" in steps[0]["line"]
    run_line(steps[0]["line"])
    assert json.loads((root / "args.json").read_text()) == ["src/api.py", "src/notes/api.py"]
    run_folder = root / ".resistance-mutation" / data["run"]
    assert (run_folder / "0-1.rc").read_text().strip() == "0"
    assert "Killed: 1" in (run_folder / "0-1.out").read_text()
    assert data["unmatched"] == ["docs/x.md"]

```

  Then append:

```python
def test_hostile_file_names_stay_single_arguments(tmp_path: Path) -> None:  # AC6, R9
    root = make_repo(tmp_path / "r", [echo_entry(paths=["*.py", "src/**/*.py"])],
                     extra={"echo_args.py": ECHO, ".gitignore": "args.json\n"})
    commit(root, {"-x.py": "v = 1\n", "a;touch pwned.py": "v = 1\n", "$(touch x).py": "v = 1\n"})
    data = plan_json(root)
    run_line(entry(data)["steps"][0]["line"])
    args = json.loads((root / "args.json").read_text())
    assert sorted(args) == sorted(["./-x.py", "a;touch pwned.py", "$(touch x).py"])
    assert not (root / "pwned.py").exists() and not (root / "x").exists()
```

  Then append:

```python
def test_base_placeholder_gets_the_full_merge_base(tmp_path: Path) -> None:  # AC11
    root = make_repo(tmp_path / "r", [echo_entry(command=[sys.executable, "echo_args.py", "args.json",
                                                          "--since={base}", "{files}"])],
                     extra={"echo_args.py": ECHO, ".gitignore": "args.json\n"})
    base = git(root, "rev-parse", "HEAD").strip()
    commit(root, {"src/api.py": "x = 2\n"})
    run_line(entry(plan_json(root))["steps"][0]["line"])
    assert json.loads((root / "args.json").read_text()) == [f"--since={base}", "src/api.py"]


def test_plan_executes_nothing(tmp_path: Path) -> None:  # AC27, D21
    root = make_repo(tmp_path / "r", [echo_entry()], extra={"echo_args.py": ECHO, ".gitignore": "args.json\n"})
    commit(root, {"src/api.py": "x = 2\n"})
    data = plan_json(root)
    assert not (root / "args.json").exists()
    assert not any((root / ".resistance-mutation" / data["run"]).glob("*.rc"))


def test_the_argv_record_equals_the_planned_argv(tmp_path: Path) -> None:  # AC37, D31
    root = make_repo(tmp_path / "r", [echo_entry()], extra={"echo_args.py": ECHO, ".gitignore": "args.json\n"})
    commit(root, {"src/api.py": "x = 2\n", "src/b c.py": "y = 1\n"})
    data = plan_json(root)
    step = entry(data)["steps"][0]
    run_line(step["line"])
    recorded = (root / ".resistance-mutation" / data["run"] / "0-1.argv").read_bytes()
    assert recorded == b"".join(arg.encode() + b"\0" for arg in step["argv"])
    state = json.loads((root / ".resistance-mutation" / data["run"] / "state.json").read_text())
    assert entry(state)["steps"][0]["argv"] == step["argv"]
    assert step["line"].count("echo_args.py") == 1


def test_a_root_with_a_space_and_a_quote(tmp_path: Path) -> None:  # AC28
    root = make_repo(tmp_path / "my repo's" / "r", [echo_entry()],
                     extra={"echo_args.py": ECHO, ".gitignore": "args.json\n"})
    commit(root, {"src/api.py": "x = 2\n"})
    data = plan_json(root)
    line = entry(data)["steps"][0]["line"]
    result = run_line(line)
    assert result.returncode == 0, result.stderr
    run_folder = root / ".resistance-mutation" / data["run"]
    assert (run_folder / "0-1.rc").exists() and (run_folder / "0-1.out").exists()
    assert ".git/" not in line and ".claude/" not in line
    assert git(root, "status", "--porcelain").strip() == ""


FORK = ("import os, signal, time\n"
        "signal.signal(signal.SIGTERM, signal.SIG_IGN)\n"
        "child = os.fork()\n"
        "if child == 0:\n    time.sleep(60)\n    os._exit(0)\n"
        "open('pids.txt', 'w').write(f'{os.getpid()} {child}')\n"
        "time.sleep(60)\n")


def alive(pid: int) -> bool:
    try:
        state = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0]
    except FileNotFoundError:
        return False
    return state != "Z"


def test_a_forking_command_is_killed_within_the_grace(tmp_path: Path) -> None:  # AC9, A27, R25
    root = make_repo(tmp_path / "r", [dict(ENTRY, command=[sys.executable, "fork.py", "{files}"], timeout_seconds=2)],
                     extra={"fork.py": FORK, ".gitignore": "pids.txt\n"})
    commit(root, {"src/api.py": "x = 2\n"})
    data = plan_json(root)
    started = time.monotonic()
    run_line(entry(data)["steps"][0]["line"], timeout=30)  # without -k the TERM-ignoring tool outlives this
    assert time.monotonic() - started < 2 + 10 + 3
    assert (root / ".resistance-mutation" / data["run"] / "0-1.rc").read_text().strip() == "137"
    pids = [int(pid) for pid in (root / "pids.txt").read_text().split()]
    deadline = time.monotonic() + 5
    while any(alive(pid) for pid in pids) and time.monotonic() < deadline:
        time.sleep(0.1)
    assert not any(alive(pid) for pid in pids)


def test_results_step_follows_the_command_step(tmp_path: Path) -> None:
    results = dict(echo_entry(), ok_exit_codes=[0], results_command=[sys.executable, "echo_args.py", "r.json"],
                   results_file="reports/mutation.json")
    root = make_repo(tmp_path / "r", [results], extra={"echo_args.py": ECHO, ".gitignore": "args.json\nr.json\nreports/\n"})
    commit(root, {"src/api.py": "x = 2\n"})
    steps = entry(plan_json(root))["steps"]
    assert [s["step"] for s in steps] == ["0-1", "0-2"]
    assert steps[1]["argv"] == [sys.executable, "echo_args.py", "r.json"]


def test_results_file_is_hashed_and_must_be_ignored(tmp_path: Path) -> None:  # AC35, D35
    results = dict(echo_entry(), ok_exit_codes=[0], results_command=[sys.executable, "echo_args.py", "r.json"],
                   results_file="reports/mutation.json")
    root = make_repo(tmp_path / "r", [results], extra={"echo_args.py": ECHO, ".gitignore": "args.json\nreports/\n"})
    commit(root, {"src/api.py": "x = 2\n"})
    (root / "reports").mkdir()
    (root / "reports/mutation.json").write_text("{\"old\": 1}\n")
    data = plan_json(root)
    state = json.loads((root / ".resistance-mutation" / data["run"] / "state.json").read_text())
    assert state["results_files"]["0"] == hashlib.sha256(b"{\"old\": 1}\n").hexdigest()
    assert (root / "reports/mutation.json").exists()

    unignored = make_repo(tmp_path / "u", [results], extra={"echo_args.py": ECHO, ".gitignore": "args.json\n"})
    commit(unignored, {"src/api.py": "x = 2\n"})
    result = plan(unignored)
    assert result.returncode == 2 and "stub" in result.stderr
    assert_untouched(unignored)


def test_a_symlinked_results_file_has_no_hash(tmp_path: Path) -> None:  # AC29 (plan's half)
    results = dict(echo_entry(), ok_exit_codes=[0], results_command=[sys.executable, "echo_args.py", "r.json"],
                   results_file="reports/mutation.json")
    root = make_repo(tmp_path / "r", [results], extra={"echo_args.py": ECHO, ".gitignore": "args.json\nreports/\n"})
    commit(root, {"src/api.py": "x = 2\n"})
    outside = tmp_path / "secret.json"
    outside.write_text("{}\n")
    (root / "reports").mkdir()
    (root / "reports/mutation.json").symlink_to(outside)
    data = plan_json(root)
    state = json.loads((root / ".resistance-mutation" / data["run"] / "state.json").read_text())
    assert state["results_files"]["0"] is None
    assert outside.read_text() == "{}\n"


def test_gtimeout_is_used_when_timeout_is_missing(tmp_path: Path) -> None:  # R34
    root = make_repo(tmp_path / "r", [ENTRY])
    commit(root, {"src/api.py": "x = 2\n"})
    result = plan(root, env=path_with(tmp_path, gtimeout="timeout"))
    assert result.returncode == 0, result.stderr
    assert "gtimeout" in entry(json.loads(result.stdout))["steps"][0]["line"]


def test_a_symlinked_reports_folder_is_refused(tmp_path: Path) -> None:  # R28
    results = dict(echo_entry(), ok_exit_codes=[0], results_command=[sys.executable, "echo_args.py", "r.json"],
                   results_file="reports/mutation.json")
    root = make_repo(tmp_path / "r", [results], extra={"echo_args.py": ECHO, ".gitignore": "args.json\nreports/\n"})
    commit(root, {"src/api.py": "x = 2\n"})
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (root / "reports").symlink_to(elsewhere, target_is_directory=True)
    result = plan(root)
    assert result.returncode == 2 and "stub" in result.stderr
    assert_untouched(root)


def test_only_regular_files_reach_the_tool(tmp_path: Path) -> None:  # D41, R23, R31
    root = make_repo(tmp_path / "r", [echo_entry()], extra={"echo_args.py": ECHO, ".gitignore": "args.json\n"})
    outside = tmp_path / "outside.py"
    outside.write_text("secret = 1\n")
    (root / "src/link.py").symlink_to(outside)
    (root / "src/notes/api.py").unlink()
    (root / "src/notes/api.py").symlink_to(root / "src/api.py")  # a tracked file turned into a symlink
    commit(root, {"src/api.py": "x = 2\n", "src/cr\r.py": "c = 1\n", "src/esc\x1b[2K.py": "e = 1\n",
                  "src/nl\n.py": "n = 1\n"})
    data = plan_json(root)
    assert entry(data)["files"] == ["src/api.py"]
    for name in ("src/link.py", "src/notes/api.py", "src/cr\r.py", "src/esc\x1b[2K.py", "src/nl\n.py"):
        assert name in data["unmatched"]
    line = entry(data)["steps"][0]["line"]
    assert not any(ch in line for ch in "\r\n\x1b")
    run_line(line)
    assert json.loads((root / "args.json").read_text()) == ["src/api.py"]
    assert outside.read_text() == "secret = 1\n"


def test_a_name_that_is_not_utf8_is_unmatched_not_a_crash(tmp_path: Path) -> None:  # R32
    root = make_repo(tmp_path / "r", [echo_entry()], extra={"echo_args.py": ECHO, ".gitignore": "args.json\n"})
    with open(os.path.join(os.fsencode(root), b"src", b"caf\xe9.py"), "w") as handle:
        handle.write("c = 1\n")
    commit(root, {"src/api.py": "x = 2\n"})
    result = plan(root)
    assert result.returncode == 0, result.stderr
    data = json.loads(result.stdout)
    assert entry(data)["files"] == ["src/api.py"] and len(data["unmatched"]) == 1


def test_running_a_step_in_a_linked_worktree_leaves_it_clean(tmp_path: Path) -> None:  # AC34, R34
    root = make_repo(tmp_path / "r", [echo_entry()], extra={"echo_args.py": ECHO, ".gitignore": "args.json\n"})
    git(root, "checkout", "-q", "main")
    tree = tmp_path / "wt"
    git(root, "worktree", "add", "-q", "-b", "wt-branch", str(tree))
    commit(tree, {"src/api.py": "x = 2\n"})
    data = plan_json(tree)
    run_line(entry(data)["steps"][0]["line"])
    assert (tree / ".resistance-mutation" / data["run"] / "0-1.rc").exists()
    assert git(tree, "status", "--porcelain").strip() == ""
```

- [ ] **Step 2: run RED.** `uv run pytest -q tests/scripts/test_mutation_steps.py` — fails (`steps` empty).

- [ ] **Step 3: GREEN.** For each `planned` entry at index `i`:
  - **Files the tool may receive (D41):** a changed file reaches `{files}` only when its HEAD mode (`git ls-tree -z HEAD -- <name>`, or one `git ls-tree -r -z HEAD` read) is `100644` or `100755`, `os.lstat` in the working tree says it is a regular file, and its name decodes as UTF-8 and `str.isprintable()`. Every other changed file goes to `unmatched`, whatever its glob. (This filter runs before matching, so Task 3's `files` lists already exclude them; Task 3's tests use only regular files.)
  - `argv`: the entry's `command` with each `{base}` substring replaced by the full `<rev>`, and the `{files}` element replaced by the matched files, each written `./<name>` when it starts with `-`.
  - `line(step_id, argv) -> str`: with `q = shlex.quote` and `run = root/.resistance-mutation/<run>`:
    `cd {q(root)} && set -- {' '.join(map(q, argv))} && printf '%s\0' "$@" > {q(run/f'{id}.argv')} && {q(timeout)} -k 10 {seconds} "$@" > {q(run/f'{id}.out')} 2>&1; echo $? > {q(run/f'{id}.rc')}`
    where `seconds` is the entry's `timeout_seconds`, default 540.
  - Step ids `f"{i}-{n}"`, `n` from 1; each step in the output and the state is `{"step", "argv", "line"}`.
  - With `results_command`: one more step after the command step, its argv the `results_command` as written.
  - `results_file`: before the first write (R27), `git check-ignore -q -- <results_file>` (from `root`); any non-zero status → exit 2 with `mutation: entry <name>: results_file <path> is not ignored by git (or check-ignore failed); add it to .gitignore` (R28). Then `lstat`: a regular file (not a symlink) whose `os.path.realpath` is inside `root`, opened with `os.open(path, os.O_RDONLY | os.O_NOFOLLOW)` (R39) and read at most 10 MB (`read(10 * 2**20 + 1)`; longer → no hash) → `sha256` hex; otherwise `None`. Store under `state["results_files"][str(i)]`.

- [ ] **Step 4: run GREEN.** `uv run pytest -q tests/scripts/test_mutation_plan.py tests/scripts/test_mutation_steps.py` — PASS.
- [ ] **Step 5: REFACTOR,** rerun.
- [ ] **Step 6: commit.** `git add skills/survivability/scripts/mutation.py tests/scripts/test_mutation_steps.py && git commit -m "feat(survivability): mutation.py printed step lines (#140 A Task 6)"`

---

### Task 7: Splitting long lines, and `too-long`

**Tier:** standard — arithmetic on a list with complete tests.

**Files:**
- Modify: `skills/survivability/scripts/mutation.py`
- Test: `tests/scripts/test_mutation_steps.py`

**Callers that move with this task:** none.

**Reviewer looks at:**
- the 8,000-byte limit — mutation: `<=` to `<`, or count characters instead of UTF-8 bytes — killed by: `test_split_files_counts_utf8_bytes_and_allows_exactly_the_limit`
- a `results_command` entry is never split — mutation: split it anyway — killed by: `test_an_entry_with_results_command_is_too_long`
- exit 1 on `too-long` — mutation: exit 0 — killed by: same test

- Satisfies Spec AC: AC17 (`plan`'s half; `parse` sums counts in 140-B)
- Decisions applied: D31, R33
- **Test retention:** **Permanent**

- [ ] **Step 1: RED tests.** Append to `test_mutation_steps.py`:

```python
LIMIT = 8000


def many_files(count: int) -> dict[str, str]:
    return {f"src/pkg/module_with_a_long_name_{index:04d}.py": "v = 1\n" for index in range(count)}


def test_long_file_lists_are_split_under_the_limit(tmp_path: Path) -> None:  # AC17
    root = make_repo(tmp_path / "r", [echo_entry()], extra={"echo_args.py": ECHO, ".gitignore": "args.json\n"})
    files = many_files(500)
    commit(root, files)
    result = plan(root)
    assert result.returncode == 0, result.stderr
    steps = entry(json.loads(result.stdout))["steps"]
    assert len(steps) > 1
    assert all(len(step["line"].encode()) <= LIMIT for step in steps)
    planned = [arg for step in steps for arg in step["argv"][3:]]
    assert sorted(planned) == sorted(files)


def test_an_entry_with_results_command_is_too_long(tmp_path: Path) -> None:  # AC17
    results = dict(echo_entry(), ok_exit_codes=[0], results_command=[sys.executable, "echo_args.py", "r.json"],
                   results_file="reports/mutation.json")
    root = make_repo(tmp_path / "r", [results], extra={"echo_args.py": ECHO, ".gitignore": "args.json\nreports/\n"})
    commit(root, many_files(500))
    result = plan(root)
    assert result.returncode == 1
    item = entry(json.loads(result.stdout))
    assert (item["status"], item["steps"]) == ("too-long", [])


def load_mutation():
    import importlib.util
    from mutation_support import MUTATION
    spec = importlib.util.spec_from_file_location("mutation_split", MUTATION)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def byte_line(files: list[str]) -> str:
    return "".join(files)


def test_split_files_counts_utf8_bytes_and_allows_exactly_the_limit() -> None:  # R33
    split_files = load_mutation().split_files
    exact = ["a" * 4000, "b" * 4000]
    assert split_files(byte_line, exact, LIMIT) == [exact]
    assert split_files(byte_line, ["a" * 4000, "b" * 4001], LIMIT) == [["a" * 4000], ["b" * 4001]]
    accented = ["é" * 2000, "e" * 4001]  # 4,000 bytes + 4,001 bytes, but 6,001 characters
    assert split_files(byte_line, accented, LIMIT) == [["é" * 2000], ["e" * 4001]]
    assert split_files(byte_line, ["x" * 8001], LIMIT) is None  # one file alone over the limit


def test_a_short_list_stays_one_step(tmp_path: Path) -> None:
    root = make_repo(tmp_path / "r", [echo_entry()], extra={"echo_args.py": ECHO, ".gitignore": "args.json\n"})
    commit(root, many_files(3))
    assert len(entry(plan_json(root))["steps"]) == 1
```

- [ ] **Step 2: run RED.** `uv run pytest -q tests/scripts/test_mutation_steps.py -k "split or too_long or short_list"` — the split test fails (one long step), the `too-long` test fails (exit 0).

- [ ] **Step 3: GREEN.** When the single command line is over 8,000 bytes (UTF-8):
  - with a `results_command`, or no `{files}` element: status `too-long`, no steps;
  - otherwise `split_files(make_line, files, limit) -> list[list[str]] | None` fills chunks greedily in file order: it adds the next file to the current chunk while `len(make_line(chunk).encode()) <= limit`, else starts a new chunk; it returns `None` when one file alone makes a line over the limit, which makes the entry `too-long`. `make_line` builds the step's whole printed line for a chunk.
  `plan` exits 1 when any entry is `too-long`, 0 otherwise.

- [ ] **Step 4: run GREEN.** `uv run pytest -q tests/scripts/test_mutation_plan.py tests/scripts/test_mutation_steps.py` — PASS.
- [ ] **Step 5: REFACTOR,** rerun. Then the full suite: `uv run pytest -q`.
- [ ] **Step 6: commit.** `git add skills/survivability/scripts/mutation.py tests/scripts/test_mutation_steps.py && git commit -m "feat(survivability): mutation.py splits long file lists (#140 A Task 7)"`

---

## Plan end

Full suite; `reviewing-code` on the branch diff (Opus); survivability (High); `ship` with its own PR for 140-A (D40). No eval runs in this plan: X5 and X6 are 140-C's.
