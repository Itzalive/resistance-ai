# #84 Retrospective cut-off Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use resistance-engine:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A retrospective across items counts every record written after the previous one's gather, once: records written between `gather.py` and the marker are counted by the next retrospective, and no review is counted by two.

**Architecture:** No architecture model covers the skill scripts. `gather.py` prints a `cutoff` (the line count of each log when it read them); the marker run record carries it; the next `gather.py` starts each log after the previous marker's `cutoff` line. `review-log.py` accepts `cutoff` only on a marker.

**Tech Stack:** Python 3 standard library, pytest.

**Spec:** none: issue #84 names the fix ("gather prints a cut-off, and the marker carries it as a field the CLI accepts only for `running-retrospectives`") and the acceptance test. Decisions applied: A1–A5 below.

**Open decisions:** none (A1–A5 decided as Medium/Low assumptions).

**Size:** 3 tasks, 2 entry paths (`gather.py`, `review-log.py run-record`), about 190 lines (reported, not a target)

**Trust boundary:** unchanged. Both scripts read the repository's own logs.

**Risk:** High (R0, floor: a change to a stored shape) — re-triaged from Medium by the plan's risk assessor. Lenses: data-integrity, correctness, test-integrity. Assumptions A1–A5, in this plan and the PR description. Owner approved R0 on 2026-12-07: optional `cutoff` on markers only, no backfill of old markers.

Triage: Small. Risk: High (was Medium; stored-shape floor). Lenses: data-integrity, correctness, test-integrity. Starts at: writing-plans.

### Risk & Confidence Assessment

**Confidence:** 92%. The scripts are small and well tested; the one unknown is how git merges interleave the append-only logs.

**Complexity Risk:** Low. Two scripts, one new optional field, no external calls.

**Environmental Risk:** Low. Local files only.

**Main failure modes:** R0 (the stored-shape change), R6 (a marker written without its cut-off), R1 (a wrong cut-off skips or double-counts records), R4 (a partial last line).

**Unknown variables:**
- A log rewritten to the same or greater length (R5, residual).
- A hand-resolved merge that puts lines above a recorded cut-off (R7, residual).

## Assumptions

| id | Assumption | Class | Evidence | Undo |
|---|---|---|---|---|
| A1 | The cut-off is each log's count of complete (newline-terminated) lines, blank and malformed ones included, when `gather.py` read it, not a timestamp. Lines are split on `\n` only (not `str.splitlines()`, which also splits on U+2028 and others that a JSON string can hold raw). Both logs are tracked in git, and a cut-off is read against the same branch's log | Medium | Runs are already scoped by line (`gather.py` "the order the file was written in, not the clock"). A review merged from a branch after the retrospective has an older `ts` and was lost for good under timestamp scoping; by line it lands after the cut-off. Counting by line also drops the same-second double count the issue names | Revert; markers that carry `cutoff` are then ignored |
| A2 | The marker field is `cutoff: {"runs": N, "reviews": M}`, non-negative integers, accepted by the CLI only when `skill` is `running-retrospectives` and `item_id` is `all` | Low | Issue #84: "a field the CLI accepts only for `running-retrospectives`" | Revert |
| A3 | A marker without `cutoff` (written before this change), or with one that fails the CLI's rule, keeps today's scoping: runs after its line, reviews from its `ts` inclusive | Low | `.run_records.jsonl` in this repo may hold such markers; `--all` stays the full read | Revert |
| A4 | If a log now has fewer lines than the marker's cut-off (it was rewritten), that log falls back to A3's scoping, and `gather.py` names it under `cutoff_ignored`. A rewrite to the same length or longer is not detected (residual) | Medium | Logs are append-only by rule ("Never rewrite them"), so this is a guard, not a path; silently counting nothing would hide every later record | Revert |
| A5 | `review-log.py run-record` warns on stderr (exit 0, record written) when a retrospective-across-items marker has no `cutoff`, so a marker written without it is seen at once | Low | Risk assessor R2: step 7 is a hand copy | Revert |

## Caller and test sweep

Searched `skills/`, `tests/`, `evals/`, `hooks/`, `scripts/` with `rg -n "gather.py|read_lines|is_marker|review_in_scope|OPTIONAL_RUN_RECORD_FIELDS|validate_run_record"`.

| Changed | Caller, test, fake, mock or assert | Kind | Task | Literal edit |
|---|---|---|---|---|
| `validate_run_record` accepts `cutoff` | `tests/scripts/test_review_log_cli.py`, `tests/scripts/test_run_records.py` (existing records without it) | tests | 1 | none: they keep passing |
| A5 warning on a marker with no `cutoff` | `tests/scripts/test_run_records.py::test_a_run_with_no_triage_records_null` | test | 1 | no edit; it now warns on stderr and checks only the exit code |
| run-record table lists `cutoff` | `tests/scripts/test_review_log_cli.py:398` `test_schema_doc_matches_cli` | assert | 1 | `{"feature"}` → `set(cli.OPTIONAL_RUN_RECORD_FIELDS)` |
| `read_lines` returns line numbers | `gather.py` `main` (only caller) | caller | 2 | `raw_runs, bad_runs, run_lines = read_lines(...)` |
| `gather.py` output gains `cutoff` (and `cutoff_ignored` when used) | `skills/running-retrospectives/SKILL.md` step 7 | doc | 3 | step 7 copies `cutoff` into the marker |
| marker scoping | `tests/scripts/test_retrospective_gather.py::test_across_items_starts_after_the_last_retrospective`, `test_the_latest_marker_wins_and_runs_are_split_by_line`, `test_reviews_in_the_markers_second_are_kept` (markers with no `cutoff`) | tests | 2 | none: they pin A3 |
| run-record field table | `skills/recording-runs/SKILL.md` table | doc | 1 | add a `cutoff` row |

## Checkpoints

| Checkpoint | After task | Tasks covered | Reviewer looks at |
|---|---|---|---|
| C1 | 3 | 1–3 | Task 1 items 1–3, Task 2 items 1–6, Task 3 item 1; full suite |

### Task 1: the CLI accepts `cutoff` on a marker only

**Tier:** standard (the `main` edit is given as condition and message)

**Files:** Modify `skills/recording-runs/scripts/review-log.py` (`OPTIONAL_RUN_RECORD_FIELDS`, `validate_run_record`), `skills/recording-runs/SKILL.md` (field table); Test `tests/scripts/test_review_log_cli.py`.

**Callers that move with this task:** `tests/scripts/test_review_log_cli.py:398` (`{"feature"}` → `set(cli.OPTIONAL_RUN_RECORD_FIELDS)`).

**Assumptions relied on:** A2, A5.

**Reviewer looks at:**
- missing-cutoff warning — mutation: drop the warning — killed by `test_a_marker_without_cutoff_is_written_with_a_warning`
- marker-only guard — mutation: drop the `skill`/`item_id` check — killed by `test_cutoff_is_refused_outside_a_retrospective_marker`
- count validation — mutation: accept negative or non-int — killed by `test_cutoff_needs_two_non_negative_counts`

- **Test retention:** Permanent.

- [ ] **Step 1 (RED):** append to `tests/scripts/test_review_log_cli.py`:

```python
MARKER = {"item_id": "all", "skill": "running-retrospectives", "triage": None, "reviews": {}, "findings": {},
          "tokens": {}, "friction": []}


def test_a_retrospective_marker_carries_its_cutoff(tmp_path: Path) -> None:
    entry = {**MARKER, "cutoff": {"runs": 12, "reviews": 0}}
    result = run(tmp_path, "run-record", "--from", "-", stdin=json.dumps(entry))
    assert result.returncode == 0, result.stderr
    assert read_log(tmp_path, ".run_records.jsonl")[0]["cutoff"] == {"runs": 12, "reviews": 0}


def test_a_marker_without_cutoff_is_written_with_a_warning(tmp_path: Path) -> None:
    result = run(tmp_path, "run-record", "--from", "-", stdin=json.dumps(MARKER))
    assert result.returncode == 0 and "cutoff" in result.stderr
    assert len(read_log(tmp_path, ".run_records.jsonl")) == 1
    assert "cutoff" not in run(tmp_path, "run-record", "--from", "-", stdin=json.dumps(RUN_RECORD)).stderr


@pytest.mark.parametrize("entry", [{**RUN_RECORD, "cutoff": {"runs": 1, "reviews": 1}},
                                   {**MARKER, "item_id": "re-13", "cutoff": {"runs": 1, "reviews": 1}}])
def test_cutoff_is_refused_outside_a_retrospective_marker(tmp_path: Path, entry: dict) -> None:
    result = run(tmp_path, "run-record", "--from", "-", stdin=json.dumps(entry))
    assert result.returncode == 2 and "cutoff" in result.stderr
    assert not (tmp_path / ".run_records.jsonl").exists()


@pytest.mark.parametrize("cutoff", [{"runs": -1, "reviews": 0}, {"runs": 1}, {"runs": 1, "reviews": "2"},
                                    {"runs": 1, "reviews": 2, "extra": 3}, {"runs": True, "reviews": 0}, [1, 2]])
def test_cutoff_needs_two_non_negative_counts(tmp_path: Path, cutoff: object) -> None:
    result = run(tmp_path, "run-record", "--from", "-", stdin=json.dumps({**MARKER, "cutoff": cutoff}))
    assert result.returncode == 2 and "cutoff" in result.stderr
```

- [ ] **Step 2:** `uv run pytest -q tests/scripts/test_review_log_cli.py -k cutoff`: expected FAIL ("unknown fields: cutoff" makes the first test fail).
- [ ] **Step 3 (GREEN):** `OPTIONAL_RUN_RECORD_FIELDS = ("feature", "cutoff")`; in `validate_run_record`, after the `feature` check:

```python
    if "cutoff" in record:  # type: ignore[operator]
        require(record["skill"] == "running-retrospectives" and record["item_id"] == "all",  # type: ignore[index]
                "cutoff belongs only on a retrospective across items (skill running-retrospectives, item_id all)")
        cutoff = record["cutoff"]  # type: ignore[index]
        require(isinstance(cutoff, dict) and sorted(cutoff) == ["reviews", "runs"],
                "cutoff must be {\"runs\": N, \"reviews\": M}")
        for name in ("runs", "reviews"):
            count(f"cutoff {name}", cutoff[name])
```

  (`count` refuses bools, non-ints and negatives: `review-log.py:134`.) In `main`, in the `run-record` branch after `validate_run_record` and before `append_line`: when `record.get("skill") == "running-retrospectives" and record.get("item_id") == "all" and "cutoff" not in record`, print to stderr `warning: a retrospective marker with no cutoff; the next retrospective falls back to the marker's line and time. Copy cutoff from gather.py's output.` and still write it. Change `tests/scripts/test_review_log_cli.py:398` to `assert set(row.findall(record_text)) == set(cli.RUN_RECORD_FIELDS) | set(cli.PLAN_RUN_FIELDS) | set(cli.OPTIONAL_RUN_RECORD_FIELDS)`. Add a `cutoff` row to the field table in `skills/recording-runs/SKILL.md`: "`{runs, reviews}`, retrospective markers only | The line count of each log when `gather.py` read them, copied from its output; the next retrospective starts after these lines".
- [ ] **Step 4:** `uv run pytest -q tests/scripts/test_review_log_cli.py tests/scripts/test_run_records.py` and `python3 skills/writing-skills/scripts/check-skill.py --strict skills/recording-runs`: PASS.
- [ ] **Step 5:** refactor if needed; rerun Step 4.
- [ ] **Step 6:** commit `feat(recording-runs): a retrospective marker carries its gather cut-off (#84)`.

### Task 2: `gather.py` prints its cut-off and starts after the previous one

**Tier:** standard

**Files:** Modify `skills/running-retrospectives/scripts/gather.py` (`read_lines`, `main`, docstring); Test `tests/scripts/test_retrospective_gather.py`.

**Callers that move with this task:** `gather.py` `main` (the only `read_lines` caller).

**Assumptions relied on:** A1, A3, A4.

**Reviewer looks at:**
- runs start after `cutoff.runs` — mutation: start after the marker's line instead — killed by `test_a_record_written_between_gather_and_marker_is_counted_next_time`
- reviews start after `cutoff.reviews` — mutation: keep `ts >= since` — killed by `test_a_review_is_counted_by_one_retrospective_only` and `test_a_review_merged_later_with_an_older_ts_is_counted`
- the cut-off counts complete lines — mutation: count only parsed rows, or count a partial last line — killed by `test_cutoff_counts_blank_and_malformed_lines` and `test_a_partial_last_line_is_left_for_next_time`
- an unterminated last line is left out across items — mutation: keep rows above the complete-line count — killed by `test_an_unterminated_valid_line_is_counted_once`
- malformed cut-off falls back — mutation: accept any dict — killed by `test_a_malformed_cutoff_falls_back`
- shorter runs log falls back — mutation: drop the runs length check — killed by `test_a_runs_log_shorter_than_its_cutoff_falls_back`
- lines split on `\n` only — mutation: back to `splitlines()` — killed by `test_a_line_separator_inside_a_string_stays_one_line`
- shorter-log fallback — mutation: drop the length check — killed by `test_a_log_shorter_than_its_cutoff_falls_back_and_says_so`

- **Test retention:** Permanent.

- [ ] **Step 1 (RED):** append to `tests/scripts/test_retrospective_gather.py` (the file's `marker(ts)` helper builds a marker with no `cutoff`):

```python
def marker_at(ts: str, runs: int, reviews: int) -> dict:
    return {**marker(ts), "cutoff": {"runs": runs, "reviews": reviews}}


def test_gather_prints_the_line_count_of_each_log(tmp_path: Path) -> None:
    write(tmp_path / ".run_records.jsonl", [run_record("a", "2026-12-01T00:00:00Z"), run_record("b", "2026-12-01T00:00:00Z")])
    write(tmp_path / ".review_log.jsonl", [review("a", "2026-12-01T00:00:00Z")])
    assert gather(tmp_path)["cutoff"] == {"runs": 2, "reviews": 1}
    assert "cutoff" not in gather(tmp_path, "--item", "a")


def test_a_record_written_between_gather_and_marker_is_counted_next_time(tmp_path: Path) -> None:
    # The first retrospective gathered at 1 run line and 1 review line; "late" and its review came before its marker.
    write(tmp_path / ".run_records.jsonl", [run_record("early", "2026-12-01T00:00:00Z"),
                                            run_record("late", "2026-12-01T00:05:00Z"),
                                            marker_at("2026-12-01T00:10:00Z", 1, 1)])
    write(tmp_path / ".review_log.jsonl", [review("early", "2026-12-01T00:00:00Z"), review("late", "2026-12-01T00:05:00Z")])
    summary = gather(tmp_path)
    assert summary["counts"]["runs"] == 1  # late
    assert summary["counts"]["rounds"]["CODE_REVIEW"]["entries"] == 1  # late's review
    assert summary["cutoff"] == {"runs": 3, "reviews": 2}


def test_a_review_is_counted_by_one_retrospective_only(tmp_path: Path) -> None:
    write(tmp_path / ".run_records.jsonl", [marker_at("2026-12-02T00:00:00Z", 0, 1)])
    write(tmp_path / ".review_log.jsonl", [review("a", "2026-12-02T00:00:00Z")])  # same second as the marker
    assert gather(tmp_path)["counts"]["rounds"] == {}


def test_a_review_merged_later_with_an_older_ts_is_counted(tmp_path: Path) -> None:
    write(tmp_path / ".run_records.jsonl", [marker_at("2026-12-02T00:00:00Z", 0, 1)])
    write(tmp_path / ".review_log.jsonl", [review("a", "2026-12-01T00:00:00Z"), review("b", "2026-12-01T06:00:00Z")])
    assert gather(tmp_path)["counts"]["rounds"]["CODE_REVIEW"]["entries"] == 1


def test_cutoff_counts_blank_and_malformed_lines(tmp_path: Path) -> None:
    write(tmp_path / ".run_records.jsonl", [run_record("a", "2026-12-01T00:00:00Z"), "", "not json"])
    assert gather(tmp_path)["cutoff"]["runs"] == 3


def test_a_partial_last_line_is_left_for_next_time(tmp_path: Path) -> None:
    path = tmp_path / ".run_records.jsonl"
    path.write_text(json.dumps(run_record("a", "2026-12-01T00:00:00Z")) + "\n" + '{"ts": "2026-12-01', encoding="utf-8")
    assert gather(tmp_path)["cutoff"]["runs"] == 1


def test_an_unterminated_valid_line_is_counted_once(tmp_path: Path) -> None:
    path = tmp_path / ".run_records.jsonl"
    path.write_text(json.dumps(run_record("a", "2026-12-01T00:00:00Z")), encoding="utf-8")  # no newline
    first = gather(tmp_path)
    assert first["counts"]["runs"] == 0 and first["cutoff"]["runs"] == 0
    # The marker's append adds the missing newline first (review-log.py append_line), then the marker.
    path.write_text(path.read_text(encoding="utf-8") + "\n" + json.dumps(marker_at("2026-12-01T01:00:00Z", 0, 0)) + "\n",
                    encoding="utf-8")
    assert gather(tmp_path)["counts"]["runs"] == 1  # a, once


@pytest.mark.parametrize("cutoff", [{"runs": -1, "reviews": 0}, {"runs": True, "reviews": 0}, {"runs": 1}, "3"])
def test_a_malformed_cutoff_falls_back(tmp_path: Path, cutoff: object) -> None:
    write(tmp_path / ".run_records.jsonl", [run_record("old", "2026-12-01T00:00:00Z"),
                                            {**marker("2026-12-02T00:00:00Z"), "cutoff": cutoff},
                                            run_record("new", "2026-12-03T00:00:00Z")])
    write(tmp_path / ".review_log.jsonl", [review("old", "2026-12-01T00:00:00Z"), review("new", "2026-12-03T00:00:00Z")])
    counts = gather(tmp_path)["counts"]
    assert counts["runs"] == 1 and counts["rounds"]["CODE_REVIEW"]["entries"] == 1  # A3 scoping


def test_a_runs_log_shorter_than_its_cutoff_falls_back(tmp_path: Path) -> None:
    write(tmp_path / ".run_records.jsonl", [marker_at("2026-12-02T00:00:00Z", 9, 0), run_record("b", "2026-12-03T00:00:00Z")])
    summary = gather(tmp_path)
    assert summary["cutoff_ignored"] == ["runs"]
    assert summary["counts"]["runs"] == 1  # after the marker's line, as before


def test_a_line_separator_inside_a_string_stays_one_line(tmp_path: Path) -> None:
    note = {"kind": "rejection", "note": "split\u2028here"}
    path = tmp_path / ".run_records.jsonl"
    path.write_text(json.dumps(run_record("a", "2026-12-01T00:00:00Z", friction=[note]), ensure_ascii=False) + "\n",
                    encoding="utf-8")
    summary = gather(tmp_path)
    assert summary["malformed"] == 0 and summary["counts"]["friction"] == {"rejection": 1}
    assert summary["cutoff"]["runs"] == 1


def test_a_log_shorter_than_its_cutoff_falls_back_and_says_so(tmp_path: Path) -> None:
    write(tmp_path / ".run_records.jsonl", [marker_at("2026-12-02T00:00:00Z", 1, 9), run_record("b", "2026-12-03T00:00:00Z")])
    write(tmp_path / ".review_log.jsonl", [review("old", "2026-12-01T00:00:00Z"), review("new", "2026-12-03T00:00:00Z")])
    summary = gather(tmp_path)
    assert summary["cutoff_ignored"] == ["reviews"]
    assert summary["counts"]["rounds"]["CODE_REVIEW"]["entries"] == 1  # by the marker's ts, as before
    assert summary["counts"]["runs"] == 1  # runs used the cut-off: line 2 onwards
```

- [ ] **Step 2:** `uv run pytest -q tests/scripts/test_retrospective_gather.py`: expected FAIL (`KeyError: 'cutoff'` and wrong counts).
- [ ] **Step 3 (GREEN):** interfaces:
  - `read_lines(path) -> tuple[list[tuple[int, dict]], int, int]`: split the text on `\n` only (strip a trailing `\r`); rows paired with their 1-based line number, the malformed count, and the count of complete lines (`text.count("\n")`, 0 for a missing file). A partial last line (valid JSON or not) has a number above the count. Normalise and filter keep the line number alongside each row.
  - In `main`, when neither `--item` nor `--all`: find the last marker by position, as today. In this mode only (not `--item`, not `--all`), drop rows whose line number is above the log's complete-line count: they are left for the next retrospective, whose cut-off will lie before them. If the marker has a well-formed `cutoff` (a dict with exactly `runs` and `reviews`, each an int, not a bool, at least 0, the CLI's rule), for each log: if the log's line count ≥ that log's cutoff, keep rows whose line number > cutoff; otherwise add the log's name (`"runs"` / `"reviews"`) to `cutoff_ignored` and use today's scoping for that log (runs after the marker's line; reviews with `ts >= since`). A marker without `cutoff`, or with a malformed one, uses today's scoping for both (A3).
  - `since` stays the marker's `ts` (printed as today).
  - Output gains `"cutoff": {"runs": <run line count>, "reviews": <review line count>}` whenever the scope is not an item, and `"cutoff_ignored": [...]` only when non-empty.
  - Docstring: one paragraph saying `cutoff` is printed for the marker and the next run starts after it.
- [ ] **Step 4:** `uv run pytest -q tests/scripts/test_retrospective_gather.py tests/test_skill_map.py`: PASS.
- [ ] **Step 5:** refactor (one helper for "scope one log"); rerun Step 4.
- [ ] **Step 6:** commit `fix(running-retrospectives): start after the previous gather's cut-off, not the marker (#84)`.

### Task 3: step 7 copies the cut-off into the marker

**Tier:** fast

**Files:** Modify `skills/running-retrospectives/SKILL.md` (step 1's output list, step 7); Test `tests/scripts/test_run_record_contract.py`.

**Callers that move with this task:** none.

**Assumptions relied on:** A5 (the step-7 instruction is what the warning backs up).

**Reviewer looks at:**
- the instruction is present — mutation: delete the `cutoff` sentence from step 7 — killed by `test_the_marker_carries_the_gathers_cutoff`

- **Test retention:** Permanent.

- [ ] **Step 1 (RED):** append to `tests/scripts/test_run_record_contract.py`:

```python
def test_the_marker_carries_the_gathers_cutoff() -> None:
    text = body("running-retrospectives")
    start = text.index("7. **Mark a retrospective across items.**")
    end = text.find("\n\n", start)
    step7 = text[start:end if end != -1 else len(text)]
    assert "`cutoff`" in step7 and "marker" in step7.lower()
    assert "do not run" in step7.lower()  # the cut-off comes from the gather you analysed
```

- [ ] **Step 2:** `uv run pytest -q tests/scripts/test_run_record_contract.py -k cutoff`: FAIL.
- [ ] **Step 3 (GREEN):** step 7, after "`{}` or `[]` elsewhere.": "Add `cutoff`, copied from step 1's output, so records written while you analysed are counted next time. Do not run `gather.py` again before writing the marker: a later cut-off skips what was written in between." Step 1's output list: "and the `cutoff` the marker records".
- [ ] **Step 4:** `uv run pytest -q tests/scripts/test_run_record_contract.py` and `python3 skills/writing-skills/scripts/check-skill.py --strict skills/running-retrospectives skills/recording-runs`: PASS.
- [ ] **Step 5:** full suite `uv run pytest -q`.
- [ ] **Step 6:** commit `docs(running-retrospectives): the marker records gather's cut-off (#84)`.

## Risk register

| id | Risk | Lens | Impact × likelihood | Class | Mitigation |
|---|---|---|---|---|---|
| R0 | Markers in `.run_records.jsonl` gain an optional `cutoff` field: a change to a stored shape. Additive; old readers (`gather.py`, `pr-gate-check.py`) ignore unknown fields; old markers keep today's scoping (A3) | data-integrity | 2 × 1 = 2 | High (floor: stored shape) | Owner decides |
| R6 | Step 7 is a hand copy: a marker written without `cutoff`, or after a second gather, brings the bug back unnoticed | correctness | 2 × 3 = 6, capped | Medium | A5 warning; step 7's "do not run gather again"; Task 3 contract test |
| R1 | A wrong cut-off skips or double-counts records, so a retrospective proposes process changes on wrong counts | correctness | 2 × 2 = 4 | Medium | Task 2's tests at the boundary (line == cutoff, same-second review, older-ts merge); `--all` still reads everything |
| R2 | A log rewritten shorter than its cut-off makes later records invisible | data-integrity | 2 × 2 = 4 | Medium | A4 fallback with `cutoff_ignored`, tested |
| R4 | A partial last line at gather time is never counted (it sits at or before the cut-off once completed), or a valid unterminated one is counted twice (now, and again after `append_line` adds its newline) | data-integrity | 2 × 2 = 4 | Medium | Count complete lines only, and leave rows above that count for next time (A1), tested both ways |
| R5 | A rewrite of a log to the same length or longer miscounts silently | data-integrity | 2 × 1 = 2 | Low | Logs are append-only by rule; residual, named in A4 |
| R7 | Appends to a log from two branches always conflict (no merge driver), and a resolution that puts another branch's lines above a recorded cut-off skips them and counts some lines twice | data-integrity, correctness | 2 × 3 = 6, capped | Medium | Code review round 1: step 7 now says to run the retrospective on the up-to-date default branch, commit the marker there, and resolve log conflicts default-branch lines first; a content anchor for the cut-off is a follow-up issue; `--all` reads everything |
| R3 | The CLI change lets a malformed `cutoff` into the log | data-integrity | Closed | Closed | `count` (`review-log.py:134`); Task 1 validation tests fail without it |
