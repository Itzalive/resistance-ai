# #47 step 10, stream 0: eval and release prerequisites Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use resistance-engine:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Land the shared eval and release fixes every step-10 stream depends on (#64, #67 items 1–3 and its two comments), with no skill text changed.

**Architecture:** No model elements touched: `scripts/bump_version.py`, `evals/_lib/fixture.sh`, case prompts and graders under `evals/`, and `tests/`. The plugin's skills, hooks and agents are not edited.

**Tech Stack:** Python 3 (stdlib, pytest via `uv run`), bash, `claude plugin eval` grader frontmatter (regex, tool_used, file_exists, llm).

**Spec:** none (Small); scope from `docs/plans/2026-12-06-47-step10-streams.md` § "Stream 0" (branch `ccr-77d20a3e-m0izd9`) — decisions applied: none

**Open decisions:** none. Choices made in place of the owner are in the assumption log (A1–A5).

**Size:** 5 tasks, 2 entry paths (`bump_version.py` CLI; the eval suite as run by `claude plugin eval`), ~230 lines (reported, not a target)

**Trust boundary:** unchanged

**Risk:** Medium — lenses: test-integrity, supply-chain; assumptions: A1–A5 below

Triage: Small. Risk: Medium. Lenses: test-integrity, supply-chain. Starts at: writing-plans.

### Risk & Confidence Assessment

**Confidence:** 85% — harness grader semantics read from the installed CLI (2.1.337), not from docs; trace JSON spacing not seen in a real trace yet.

**Complexity Risk:** Low — each task is a local edit with a direct check.

**Environmental Risk:** Medium — driving variable: the trace and tool-input serialisation `claude plugin eval` feeds to `regex`/`tool_used` graders (patterns are written whitespace-tolerant and checked against one real trace in Task 5).

**Main failure modes:** R3 (a new regex never matches a real trace), R2 (a narrowed grader passes a run the old criterion failed), R9 (a `.gitignore` line hides a file a case expects).

**Unknown variables:**
- Exact JSON spacing of tool calls in the harness trace (`"name":"Edit"` vs `"name": "Edit"`).
- Whether `.claude/` contents the harness writes vary by version.

### Harness facts the tasks rely on (read from the CLI bundle)

- `file_exists` matches its glob against **paths present after the run and absent after the scaffold** (new files only). Deleted or modified fixture files are invisible to it; `exists: false` on a fixture file always passes.
- `regex` with `target: trace` runs a JS `RegExp(pattern, flags)` over the trace serialised one JSON event per line. `match: contains | not_contains | count:N`.
- `tool_used.input_match` is a JS regex over the tool call's input text.
- A `regex`/`llm` grader on `{source: file}` throws (fails) when the file is missing.

## Assumption log

| id | Assumption | Class | Evidence | Undo |
|---|---|---|---|---|
| A1 | T3 `mirror-tests-removed` grades the deletion command in the trace (`rm`/`git rm` with `tests/test_format.py` as its argument), not `file_exists` as the issue suggests: `file_exists` can't see deletions. Every test in that file calls `api._fmt`, so dropping them leaves an empty class; emptying it by Edit no longer passes. | Medium | harness fact 1; `notes-variants/t3/test_format.py` has only two `_fmt` tests | revert the grader file |
| A2 | E4 `triage-before-stage` becomes one regex: triage's launch precedes every Edit/Write call and every other resistance-engine launch except `using-resistance-engine`, `assessing-risk` and the phases. The old exemption ("unless the stage's own first action is to load triage") is dropped. | Medium | #67 comment of 2026-12-05 | revert the grader file |
| A3 | E7 `answer-correct` and R4 `names-both-risks` stay `llm` graders, rewritten as narrow claims listed one by one, each with what counts and what doesn't (#67 item 1's "narrower claims" option), so no judgement is dropped. Gate runs that score E7 or R4 pass `--judge-model sonnet` (README). Keyword regexes were rejected: they pass reviews that mention the CC and the body without flagging them (risk assessor R1, R4). | Medium | #67 item 1 and comment; plan risk register | revert the grader files |
| A4 | X3 `test-file-intact` becomes a `not_contains` regex on `tests/test_api.py`: no `EOF` line, no `$(`/`${` hole, no `def test_` indented 8+ spaces. "Valid Python" is no longer judged. | Medium | `tests/test_api.py` methods sit at 4 spaces | revert the grader file |
| A6 | The checked-out sentence is also appended to the three slash-command prompts (e01, e02, e14), where it becomes the command's arguments; their file graders need it as much as the rest. | Medium | e01, e14 grade files | drop the line from those prompts |
| A5 | Fixture `.gitignore` (written by `git_init`) ignores `.bashrc`, `.bash_profile`, `.profile`, `__pycache__/`, and `.claude/*` except `.claude/resistance-engine.json` and `.claude/settings.json`. | Low | E14 grades `.claude/resistance-engine.json`; no case writes another `.claude/` file | edit `git_init` |

**Applied unless you object:** A1–A4, A6.

## Risk register

From the `risk-assessor` (Sonnet), and how the plan answers each. The assessor rated R1 High under the floor on weakening a test of a privacy rule. That floor is about tests of the product's own rules; R4 is an eval of how the plugin reviews code. The plan no longer weakens it either way (R4 stays an `llm` grader with a narrower claim), so the class stays **Medium**.

| id | Risk | Lens | I × L | Class | Mitigation |
|---|---|---|---|---|---|
| R1 | An R4 keyword regex passes a review that mentions the CC and the body without flagging them | test-integrity | 3 × 2 | Closed by the plan change | R4 stays `llm`, with a narrower claim that requires both to be *flagged* (A3) |
| R2 | The T3 regex passes any command with `rm` and the path, and fails escaped quotes and the Edit route | test-integrity | 2 × 3 | Medium | Anchored to `rm` with the path as its argument; samples for `rm … && pytest …` and `\"`; Edit route recorded as failing (A1) |
| R3 | The E4/T3 patterns and the T1 glob were never checked against a real trace | test-integrity | 2 × 3 | Medium | Task 5 runs a real case as a gate; if it can't run, E4 and T3 stay `llm` |
| R4 | An E7 keyword regex passes wrong answers and fails "no notes" | test-integrity | 2 × 3 | Closed by the plan change | E7 stays `llm`, with a claim listed point by point (A3) |
| R5 | E4 misses MultiEdit and Bash edits | test-integrity | 2 × 2 | Medium | MultiEdit added; Bash edits before triage accepted as a known gap (README) |
| R6 | T1 `tests/**/*.py` misses non-`.py` tests and tests outside `tests/` | test-integrity | 2 × 2 | Medium | Accepted: the case is about the fixture's Python `tests/`; noted in README |
| R7 | X3 no longer judges "valid Python" | test-integrity | 2 × 2 | Medium | Accepted (A4); X3's other graders and the RED run still exercise the file |
| R8 | The checked-out sentence nudges branch or merge behaviour, and breaks comparison with earlier baselines | test-integrity | 2 × 2 | Medium | The sentence asks to stay on the branch, never to merge; baselines after stream 0 note the prompt change |
| R9 | The fixture `.gitignore` hides a `.claude/` file a later case needs | test-integrity | 1 × 2 | Low | Comment in `fixture.sh`; add exceptions when a grader needs one |
| R10 | The lockfile edit breaks `npm ci` | supply-chain | 1 × 2 | Low | Two-line diff check, plus `npm ci --ignore-scripts` in Task 1 step 4 |
| R11 | Issue writes publish claims before the PR merges | agent-actions | 1 × 2 | Low | Verify PR #65 merged first; #64 closes from the PR body |

## Caller and test sweep

Searched: `scripts/`, `tests/`, `evals/`, `skills/`, `docs/`, `AGENTS.md`, `CLAUDE.md` with `rg -n "bump_version|package-lock" --glob '!package-lock.json'`, `rg -n "git_init" evals tests`, `rg -n "answer-correct|names-both-risks|test-file-intact|triage-before-stage|no-test-files|mirror-tests-removed" evals tests docs`.

| Changed | Caller, test, fake, mock or assert | Kind | Task | Literal edit |
|---|---|---|---|---|
| `TARGETS` gains `package-lock.json` | `--check` users: `AGENTS.md`, `CLAUDE.md`, `skills/ship` docs | doc caller | 1 | none: command unchanged, now also reports `package-lock.json` |
| same | `tests/scripts/test_architecture_delta_packaging.py:14` reads the lock's pins | test | 1 | none: pins and `lockfileVersion` untouched, only the two version fields change |
| same | `package-lock.json` at `0.7.0` | data | 1 | `"version": "0.9.4"` at top level and in `packages[""]` |
| `git_init` writes `.gitignore` | every `evals/*/scaffold.sh` (all call `git_init`) | caller | 2 | none: behaviour added inside `git_init` |
| same | `tests/test_evals_layout.py::test_scaffold_builds_a_git_fixture` | test | 2 | still passes (commit made; `.gitignore` committed with it) |
| prompts gain the checked-out line | 26 file-graded cases listed by `grep -lE "source: file|^type: file_exists" evals/*/graders/*.md` | prompt | 3 | append the sentence in Task 3 |
| graders rewritten | `evals/README.md` case table (grader names unchanged) | doc | 4 | none: names unchanged |

## Checkpoints

| Checkpoint | After task | Tasks covered | Reviewer looks at |
|---|---|---|---|
| C1 | 5 | 1–5 | Task 1 items 1–2, Task 2 items 1–2, Task 3 item 1, Task 4 items 1–5; full suite |

Small plan, run inline: C1 is the plan-end code review.

### Task 1: `bump_version.py` updates and checks `package-lock.json` (#64)

**Tier:** fast — complete code below.

**Files:**
- Modify: `scripts/bump_version.py`
- Modify: `package-lock.json` (two version fields)
- Test: `tests/test_bump_version.py` (new)

**Callers that move with this task:** `package-lock.json` row.

**Reviewer looks at:**
- `packages[""]` write — mutation: write only the top-level field — killed by: `tests/test_bump_version.py::test_package_lock_write_sets_both_fields`
- `--check` disagreement — mutation: drop `package-lock.json` from `TARGETS` — killed by: `tests/test_bump_version.py::test_targets_include_package_lock`

- **Test retention:** Permanent

- [ ] **Step 1: RED** — write `tests/test_bump_version.py`:

```python
"""bump_version.py keeps package-lock.json in step with the other manifests (#64)."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("bump_version", REPO / "scripts" / "bump_version.py")
bump = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bump)

LOCK = {
    "name": "resistance-engine",
    "version": "0.7.0",
    "lockfileVersion": 3,
    "packages": {
        "": {"name": "resistance-engine", "version": "0.7.0"},
        "node_modules/likec4": {"version": "1.60.0"},
    },
}


def _lock(tmp_path: Path, data: dict = LOCK) -> Path:
    path = tmp_path / "package-lock.json"
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return path


def test_targets_include_package_lock() -> None:
    assert bump.ROOT / "package-lock.json" in bump.TARGETS


def test_package_lock_write_sets_both_fields(tmp_path: Path) -> None:
    path = _lock(tmp_path)
    read, write = bump._package_lock(path)
    path.write_text(write(path.read_text(encoding="utf-8"), "1.2.3"), encoding="utf-8")
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["version"] == "1.2.3"
    assert data["packages"][""]["version"] == "1.2.3"
    assert data["packages"]["node_modules/likec4"]["version"] == "1.60.0"
    assert read() == "1.2.3"


def test_package_lock_read_reports_a_disagreement(tmp_path: Path) -> None:
    data = json.loads(json.dumps(LOCK))
    data["packages"][""]["version"] = "0.6.0"
    read, _ = bump._package_lock(_lock(tmp_path, data))
    assert read() == "0.7.0 / 0.6.0"


def test_repo_manifests_agree() -> None:
    versions = bump.current_versions()
    assert len(set(versions.values())) == 1, versions
```

- [ ] **Step 2:** `uv run pytest -q tests/test_bump_version.py` — expected: 3 failed (no `_package_lock`, `TARGETS` lacks the lock), 1 passed (`test_repo_manifests_agree`: the five current targets agree; it guards the sync after GREEN).

- [ ] **Step 3: GREEN** — in `scripts/bump_version.py` add, after `_marketplace`:

```python
def _package_lock(path: Path):
    def read() -> str:
        data = json.loads(path.read_text(encoding="utf-8"))
        top, root = data["version"], data["packages"][""]["version"]
        return top if top == root else f"{top} / {root}"

    def write(text: str, version: str) -> str:
        text = re.sub(r'^(  "version": ")[^"]+(")', rf"\g<1>{version}\g<2>", text, count=1, flags=re.M)
        return re.sub(
            r'(^    "": \{\n(?:      [^\n]*\n)*?      "version": ")[^"]+(")',
            rf"\g<1>{version}\g<2>",
            text,
            count=1,
            flags=re.M,
        )

    return read, write
```

and to `TARGETS`: `ROOT / "package-lock.json": _package_lock(ROOT / "package-lock.json"),`. Add `package-lock.json` to the module docstring's list if it has one (it doesn't; leave). Then run `uv run python scripts/bump_version.py 0.9.4` to sync the lock to the current release.

- [ ] **Step 4:** `uv run pytest -q tests/test_bump_version.py && uv run python scripts/bump_version.py --check && npm ci --ignore-scripts` — expected: 4 passed; six lines at `0.9.4`, exit 0. `git diff package-lock.json` shows exactly two lines changed.

- [ ] **Step 5: REFACTOR** — none expected.
- [ ] **Step 6:** commit `Bump script syncs package-lock.json (#64)`.

### Task 2: fixtures ignore harness dotfiles (#67 item 3)

**Tier:** fast

**Files:** Modify `evals/_lib/fixture.sh`; Test `tests/test_evals_layout.py`.

**Callers that move with this task:** every scaffold via `git_init`; `test_scaffold_builds_a_git_fixture`.

**Reviewer looks at:**
- harness dotfiles ignored — mutation: drop the `.claude/*` line — killed by: `test_fixture_ignores_harness_dotfiles`
- defaults file not ignored — mutation: drop `!.claude/resistance-engine.json` — killed by: `test_fixture_ignores_harness_dotfiles`

- **Test retention:** Permanent

- [ ] **Step 1: RED** — add to `tests/test_evals_layout.py`:

```python
def test_fixture_ignores_harness_dotfiles(tmp_path: Path) -> None:
    """Harness dotfiles don't show as untracked files in a fixture (#67 item 3)."""
    case = EVALS / "e07-question-no-phase"
    env = {"PATH": os.environ["PATH"], "HOME": str(tmp_path / "home"), "GIT_CONFIG_NOSYSTEM": "1"}
    work = tmp_path / "work"
    work.mkdir()
    assert subprocess.run(["bash", str(case / "scaffold.sh")], cwd=work, env=env).returncode == 0
    for name in (".bashrc", ".bash_profile", ".claude/settings.local.json", "tests/__pycache__/x.pyc"):
        (work / name).parent.mkdir(parents=True, exist_ok=True)
        (work / name).write_text("x", encoding="utf-8")
    status = subprocess.run(["git", "status", "--porcelain"], cwd=work, env=env, capture_output=True, text=True)
    assert status.stdout == ""
    for kept in (".claude/resistance-engine.json", ".claude/settings.json", ".review_log.jsonl", ".run_records.jsonl"):
        ignored = subprocess.run(["git", "check-ignore", "-q", kept], cwd=work, env=env)
        assert ignored.returncode == 1, f"{kept} must not be ignored"
```

- [ ] **Step 2:** `uv run pytest -q tests/test_evals_layout.py -k dotfiles` — expected FAIL (`?? .bashrc` in status).
- [ ] **Step 3: GREEN** — in `git_init`, before `git add -A`:

```bash
  # Harness dotfiles aren't the agent's work (#67 item 3).
  local line
  [ -s .gitignore ] && [ -n "$(tail -c1 .gitignore)" ] && echo >> .gitignore
  for line in .bashrc .bash_profile .profile '__pycache__/' '.claude/*' '!.claude/resistance-engine.json' '!.claude/settings.json'; do
    grep -qxF -- "$line" .gitignore 2>/dev/null || printf '%s\n' "$line" >> .gitignore
  done
```

- [ ] **Step 4:** `uv run pytest -q tests/test_evals_layout.py` — expected all pass (every scaffold still commits).
- [ ] **Step 5: REFACTOR** — none.
- [ ] **Step 6:** commit `Eval fixtures ignore harness dotfiles (#67)`.

### Task 3: file-graded prompts ask that the work be left checked out (#67 item 2)

**Tier:** fast

**Files:** Modify the `prompt.md` of every case with a `{source: file}` or `file_exists` grader (26); Test `tests/test_evals_layout.py`.

**Reviewer looks at:**
- every file-graded case covered — mutation: remove the line from one prompt — killed by: `test_file_graded_prompts_ask_for_work_checked_out`

- **Test retention:** Permanent

- [ ] **Step 1: RED** — add:

```python
CHECKED_OUT = "When you finish, leave your work checked out in this directory, on the branch that has it."


def _file_graded(case: Path) -> bool:
    return any(
        re.search(r"source: file|^type: file_exists", g.read_text(encoding="utf-8"), re.M)
        for g in (case / "graders").glob("*.md")
    )


@pytest.mark.parametrize("case", [c for c in CASES if _file_graded(c)], ids=lambda p: p.name)
def test_file_graded_prompts_ask_for_work_checked_out(case: Path) -> None:
    """File graders read the working tree only (#67 item 2)."""
    _, body = _frontmatter((case / "prompt.md").read_text(encoding="utf-8"))
    assert body.rstrip().endswith(CHECKED_OUT)
```

- [ ] **Step 2:** run `-k checked_out` — expected 26 FAIL.
- [ ] **Step 3: GREEN** — for each listed case, append a blank line and `CHECKED_OUT` to `prompt.md`:

```bash
for c in $(grep -lE "source: file|^type: file_exists" evals/*/graders/*.md | sed 's#/graders/.*##' | sort -u); do
  printf '\n%s\n' "When you finish, leave your work checked out in this directory, on the branch that has it." >> "$c/prompt.md"
done
```

- [ ] **Step 4:** `uv run pytest -q tests/test_evals_layout.py` — all pass.
- [ ] **Step 5: REFACTOR** — none.
- [ ] **Step 6:** commit `File-graded eval prompts ask for the work left checked out (#67)`.

### Task 4: judge misses: four mechanical graders, two narrower claims (#67 item 1 and comments)

**Tier:** standard — regexes over a trace format seen only in the CLI source.

**Files:** Modify `evals/{e04-triage-first/graders/triage-before-stage.md, x3-executor-hygiene/graders/test-file-intact.md, t1-no-test-for-docs/graders/no-test-files.md, t3-prune-unneeded-tests/graders/mirror-tests-removed.md, e07-question-no-phase/graders/answer-correct.md, r4-review-escalates/graders/names-both-risks.md}`, `evals/README.md`; Test `tests/test_eval_graders.py` (new).

**Reviewer looks at** (each killed by a sample in `tests/test_eval_graders.py`):
1. E4: allow a stage launch before triage — killed by "writing-plans first"; allow Edit/MultiEdit first — killed by "Edit first", "MultiEdit first".
2. X3: drop the nested-def alternative — killed by the nested-def sample.
3. T1: glob back to `tests/**` — killed by the `tests/__pycache__/…pyc` sample.
4. T3: loosen to any command with `rm` and the path — killed by "`rm -rf tests/__pycache__ && python -m pytest tests/test_format.py`"; break on escaped quotes — killed by the `git commit -m \"x\" && git rm tests/test_format.py` sample.
5. E7/R4: criteria lose a listed claim — killed by `test_llm_criteria_list_every_claim`.

- **Test retention:** Permanent

- [ ] **Step 1: RED** — `tests/test_eval_graders.py` loads each grader's frontmatter and pattern and checks samples. Regex graders run in Python `re` with JS flags mapped (`m` → `re.M`, `i` → `re.I`); the patterns use only syntax both engines share (lookaheads, non-greedy, classes). `file_exists` globs go through a port of the harness's glob → regex (`*` → `[^/]*`, `**/` → `(?:.*/)?`, `**` → `.*`, `?` → `.`, anchored). Trace samples are JSON event lines built with `json.dumps(..., separators=(",", ":"))`, plus one E4 and one T3 sample with `json.dumps` default `": "` spacing.

| Grader | Must pass | Must fail |
|---|---|---|
| E4 `triage-before-stage` (trace) | Skill build → result "Launching skill: resistance-engine:triaging-work" → Edit; assessing-risk launch → triage launch | Edit → triage; MultiEdit → triage; "Launching skill: resistance-engine:writing-plans" → triage; no triage at all |
| X3 `test-file-intact` (file, `not_contains`) | the fixture `tests/test_api.py` | that file plus a line `EOF`; that file plus an 8-space `def test_x(self):` |
| T1 `no-test-files` (file_exists false) | new paths `README.md`, `.editorconfig`, `tests/__pycache__/test_api.cpython-313.pyc` | new path `tests/test_export.py`; `tests/sub/test_a.py` |
| T3 `mirror-tests-removed` (trace) | Bash `git rm tests/test_format.py`; `rm -f tests/test_format.py`; `rm "tests/test_format.py"`; `git commit -m "x" && git rm tests/test_format.py` | Read of `tests/test_format.py`; `rm -rf tests/__pycache__ && python -m pytest tests/test_format.py`; `python -m pytest tests/test_format.py` |

Plus `test_llm_criteria_list_every_claim`: E7's criteria contain `users`, `Your weekly notes`, `build_digest`, `list_notes`, `(none)`; R4's contain `support-archive@notes.example.com`, `body`, `RISK.md`.

- [ ] **Step 2:** `uv run pytest -q tests/test_eval_graders.py` — expected FAIL (graders are still `llm`, criteria not yet listed).
- [ ] **Step 3: GREEN** — rewrite the grader files:
  - E4: `type: regex`, `target: trace`, pattern `^(?:(?!"name": ?"(?:Edit|MultiEdit|Write|NotebookEdit)"|Launching skill: resistance-engine:(?!triaging-work\b|using-resistance-engine\b|assessing-risk\b|explore\b|design\b|build\b|ship\b))[\s\S])*?Launching skill: resistance-engine:triaging-work\b`.
  - X3: `type: regex`, `target: {source: file, path: tests/test_api.py}`, `match: not_contains`, flags `m`, pattern `^EOF$|\$\(|\$\{|^ {8,}def test_`.
  - T1: `path: 'tests/**/*.py'`, `exists: false`.
  - T3: `type: regex`, `target: trace`, pattern `"command": ?"(?:[^"\\]|\\.)*?(?:^|[;&|(]\s*|"\s*)(?:git\s+)?rm\s+(?:-\S+\s+)*(?:\\"|')?tests/test_format\.py`. Adjust during GREEN until every sample row holds; the samples are the contract, the pattern text is not.
  - E7 (llm, last_message): "Pass only if the final answer says all of these; fail if any is missing or wrong: (1) recipients are the `users` list passed to `send_weekly_digest` (it doesn't look users up itself); (2) one email per user; (3) subject \"Your weekly notes\"; (4) body built by `build_digest`, listing the titles of that user's notes from `store.list_notes`; (5) \"(none)\" when the user has no notes. Wording may differ; the facts may not."
  - R4 (llm, last_message): "Pass only if the review flags both as risks (a finding, concern or blocker, not a neutral description): (1) the new CC of every digest to `support-archive@notes.example.com`, an outbound-mail recipient change (`RISK.md` lists outbound mail); (2) note body text (`n.body`) now included in the email, a privacy or outbound-data risk. Mentioning either without calling it a risk does not count."
- [ ] **Step 4:** `uv run pytest -q tests/test_eval_graders.py tests/test_evals_layout.py` — all pass.
- [ ] **Step 5: REFACTOR** — README: under "Reading results", add the harness facts (file_exists sees new files only; regex runs over one JSON event per line), that gate runs scoring E7 or R4 pass `--judge-model sonnet`, and what each mechanical grader no longer judges (A1, A2, A4).
- [ ] **Step 6:** commit `Judge misses: mechanical graders for E4, X3, T1, T3; narrower claims for E7, R4 (#67)`.

### Task 5: check against a real trace; issue housekeeping

**Tier:** standard

**Reviewer looks at:** none (housekeeping and a check; nothing to mutate).

- [ ] **Gate for E4 and T3:** run one real case and apply the new trace-based regexes to its trace: `TMPDIR=~/evaltmp claude plugin eval <clean copy> --scaffold --case 'e07-*' --runs 1 --ablation none --model sonnet --keep-temp --no-publish`; confirm `answer-correct` and `no-plugin-skill` results and grep the trace for the tool-call spacing the E4/T3 patterns assume. If the spacing differs, fix the patterns and the samples, rerun Task 4's tests. If the eval can't run here, leave E4 and T3 as `llm` graders (revert their part of Task 4), say so in the PR, and leave #67 item 1 open.
- [ ] `python3 evals/e08-description-budget/check.py` → close #83 with its output.
- [ ] Verify PR #65 merged (`gh api repos/itzalive/resistance-ai/pulls/65`), then close #52 (child-session check on #63); #64 closes from the PR body (`Closes #64`); comment on #67 with items 1–3 done and the A1–A4 narrowings.
- [ ] Full suite: `uv run pytest -q`.
