#!/usr/bin/env python3
"""Gather the run records and review entries a retrospective reads, and count them.

  gather.py [--item ID | --all] [--runs PATH] [--log PATH]
  gather.py --change <rev> | --change <base>...<head>

  --runs, --log  the log files; by default the run logs in the folder #82 names (the checkout root, or the
                 main checkout's root under run_logs "main-checkout"), found from the cwd

  --item ID  one work item's records, whenever they were written
  (default)  every record since the last retrospective across items: the last run record
             whose skill is running-retrospectives and whose item_id is "all"
  --all      every record, ignoring that marker
  --change   the log lines one finished change added, read from git (#80): for <rev>, its diff against its
             first parent (the empty tree for a root commit); for <base>...<head>, head against their merge
             base. A line both added and removed counts as neither. Prints the item scope's shape plus
             `change`, `items` (which leaves out the across-items marker id `all`), `log_lines` and `removed`,
             with no `since` or `cutoff`. Needs run_logs
             "committed", and takes no --runs, --log, --item or --all. Exits 2 in a shallow clone that lacks
             <rev>'s first parent.

The output's `cutoff` (printed except under --item) is the number of complete lines in each log when they
were read. The marker copies it, and in the default scope the next retrospective starts each log after those
lines, so records written while the analysis ran are counted next time and none is counted twice; a last line
still being written is left for then too. A marker without a cutoff (or with a malformed one) falls back to its
own line, and to its time (`since`) for reviews; so does a log now shorter than its cutoff, which is named under
`cutoff_ignored`. `since` is always the marker's time; with a usable cutoff it no longer scopes reviews. A marker copies the
cutoff of a default-scope run only: --all counts a last line still being written, which its cutoff leaves out.

The output's `usage` sums, by model, the tokens the log lines in scope hold (#185): `items` per work item over both
logs, `phases` per review phase and `records` for the run records, each with the main thread apart from its
subagents by agent type. An item or phase is there only when one of its lines was counted, and `records` is null when
no record was. `no_usage` and `malformed` count the lines whose tokens are unknown; `duplicates` counts the lines
identical to an earlier one. `overlaps` lists the lines left out because another line of the session counts part of
the same time. Both are looked for in the whole of both logs, whatever the scope.

Prints one JSON object. Older entries are read under their current names (the rules are in
the recording-runs skill, "Reading older entries"); lines that aren't JSON are skipped and
counted. Reads only; writes nothing. Standard library only. Exit codes: 0 done, 2 bad input.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import NamedTuple

# A copy of recording-runs/scripts/log_paths.py (#82 rule 2); tests/scripts/test_log_gather_folder.py checks that
# both find the same folder, not that the text matches: edit both together.
CONFIG = Path(".claude") / "resistance-engine.json"
MODES = ("committed", "main-checkout")


def git(cwd: Path | str, *args: str, timeout: float | None = None) -> str | None:
    """Stripped stdout of a git command, or None when it fails, times out or git can't run."""
    try:
        result = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return result.stdout.strip() if result.returncode == 0 else None


def checkout_root(cwd: Path | str, timeout: float | None = None) -> Path | None:
    """The root of the checkout holding cwd, or None outside git."""
    top = git(cwd, "rev-parse", "--show-toplevel", timeout=timeout)
    return Path(top) if top else None


def read_config(root: Path) -> dict:
    """The repository's .claude/resistance-engine.json as an object; {} when missing, unreadable or not an object."""
    try:
        config = json.loads((root / CONFIG).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return config if isinstance(config, dict) else {}


def positive_int_setting(root: Path, key: str, default: int) -> tuple[int | None, str | None]:
    """A whole-number setting of at least 1: (value, None), the default when unset, or (None, the refusal)."""
    config = read_config(root)
    if key not in config:
        return default, None
    value = config[key]
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        return None, f"{key} in .claude/resistance-engine.json must be a whole number of at least 1"
    return value, None


def run_logs_mode(root: Path) -> tuple[str, str | None]:
    """The run_logs mode set at root, and a warning when the value is not a known mode."""
    config = read_config(root)
    if "run_logs" not in config:
        return "committed", None
    value = config["run_logs"]
    if value in MODES:
        return value, None
    return "committed", f"review-log: run_logs '{value}' is not committed or main-checkout; using committed"


def main_checkout_root(root: Path, timeout: float | None = None) -> Path | None:
    """The main checkout's root: the first worktree entry, or None when it is bare or can't be resolved."""
    listing = git(root, "worktree", "list", "--porcelain", timeout=timeout)
    if not listing:
        return None
    stanza = listing.split("\n\n", 1)[0].splitlines()
    if not stanza or not stanza[0].startswith("worktree ") or "bare" in stanza:
        return None
    # In a submodule the first entry is its git directory under the superproject's .git/modules (spec D13).
    top = git(stanza[0][len("worktree "):], "rev-parse", "--show-toplevel", timeout=timeout)
    return Path(top) if top else None


def folder_for(root: Path, timeout: float | None = None) -> tuple[Path, str | None]:
    """The folder the logs of the checkout at root go to, and a warning about the setting if any."""
    mode, warning = run_logs_mode(root)
    if mode == "main-checkout":
        return main_checkout_root(root, timeout) or root, warning
    return root, warning


def log_dir(cwd: Path | str, timeout: float | None = None) -> Path:
    """The folder the logs go to from cwd: the cwd itself outside git."""
    root = checkout_root(cwd, timeout)
    return Path(cwd) if root is None else folder_for(root, timeout)[0]


RETROSPECTIVE = "running-retrospectives"
CLASSES = ("low", "medium", "high")
OLD_SKILLS = {
    "subagent-driven-development": "executing-plans",
    "requesting-code-review": "reviewing-code",
    "receiving-code-review": "reviewing-code",
    "finishing-a-development-branch": "ship",
    "systematic-debugging": "debugging",
    "brainstorming": "specifying-work-items",
}
OLD_REVIEW_FIELDS = {
    "timestamp": "ts",
    "date": "ts",
    "bead_id": "item_id",
    "work_item": "item_id",
    "bead": "item_id",
    "stage": "skill",
    "status": "verdict",
    "result": "verdict",
    "model": "reviewer_model",
}
OLD_PHASES = {"CROSS_MODEL_AUDIT": "INDEPENDENT_AUDIT"}
# Before CODE_SELF_REVIEW (#106), reviewing-code's self-check was logged as PLAN_SELF_REVIEW.
OLD_SKILL_PHASES = {("reviewing-code", "PLAN_SELF_REVIEW"): "CODE_SELF_REVIEW"}
# The owner's answer on a High fix, which is no review; the same name as review-log.py's.
OWNER_APPROVAL = "OWNER_APPROVAL"
# The review layer each phase counts in; the same map as review-log.py's LAYER_PHASES (a test keeps them equal).
LAYER_OF = {
    **dict.fromkeys(("EPIC_REVIEW", "SPEC_REVIEW", "PLAN_SELF_REVIEW", "ARCH_REVIEW", "FEATURES_PLAN_REVIEW",
                     "FEATURE_REVIEW", "CODE_SELF_REVIEW"), "self-review"),
    "INDEPENDENT_AUDIT": "spec-audit",
    "PLAN_REVIEW": "plan-review",
    "CHECKPOINT_REVIEW": "checkpoint",
    "CODE_REVIEW": "code-review",
    "SURVIVABILITY": "survivability",
}


def parse_lines(texts: list[str]) -> tuple[list[tuple[int, dict]], int]:
    """Rows with their 1-based positions in texts, and the malformed count; blank lines are skipped."""
    rows, malformed = [], 0
    for number, line in enumerate(texts, start=1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except (ValueError, RecursionError):
            malformed += 1
            continue
        if isinstance(row, dict):
            rows.append((number, row))
        else:
            malformed += 1
    return rows, malformed


def read_lines(path: Path) -> tuple[list[str], int]:
    """A log's lines and the number of complete ones.

    Lines split on "\n" only: a JSON string may hold U+2028 and the like raw. A last line with no newline
    yet is still being written, so it is numbered past the complete-line count."""
    if not path.exists():
        return [], 0
    texts = path.read_text(encoding="utf-8").split("\n")
    return texts, len(texts) - 1


def clean(raw_runs: list[tuple[int, dict]], raw_reviews: list[tuple[int, dict]]) -> tuple[list, list, int]:
    """Normalised (line, row, legacy) runs and reviews that the counts can read, and how many weren't."""
    runs = [(n, *normalise_run(record)) for n, record in raw_runs]
    reviews = [(n, *normalise_review(entry)) for n, entry in raw_reviews]
    malformed = sum(not well_formed_run(r) for _, r, _ in runs) + sum(not well_formed_review(r) for _, r, _ in reviews)
    runs = [row for row in runs if well_formed_run(row[1])]
    reviews = [row for row in reviews if well_formed_review(row[1])]
    return runs, reviews, malformed


def normalise_run(record: dict) -> tuple[dict, bool]:
    """A run record under the current schema; True when anything had to change."""
    run = dict(record)
    legacy = False
    if "skill" not in run:  # a per-plan record from before 0.9.3
        run["skill"] = "executing-plans"
        legacy = True
    if isinstance(run["skill"], str) and run["skill"] in OLD_SKILLS:
        run["skill"] = OLD_SKILLS[run["skill"]]
        legacy = True
    for field, empty in (("triage", None), ("reviews", {}), ("friction", []), ("findings", {})):
        if field not in run:
            run[field] = empty
            legacy = True
    return run, legacy


def normalise_review(entry: dict) -> tuple[dict, bool]:
    review: dict = {}
    legacy = False
    for key, value in entry.items():
        if key in OLD_REVIEW_FIELDS and OLD_REVIEW_FIELDS[key] not in entry:
            review.setdefault(OLD_REVIEW_FIELDS[key], value)
            legacy = True
        elif key not in OLD_REVIEW_FIELDS:
            review[key] = value
    verdict = review.get("verdict")
    if isinstance(verdict, str):
        bare = re.sub(r"^\[|\]$", "", verdict.strip()).split(" - ", 1)[0].strip().upper()
        if bare != verdict:
            review["verdict"] = bare
            legacy = True
    if isinstance(review.get("phase"), str) and review["phase"] in OLD_PHASES:
        review["phase"] = OLD_PHASES[review["phase"]]
        legacy = True
    if isinstance(review.get("skill"), str) and review["skill"] in OLD_SKILLS:
        review["skill"] = OLD_SKILLS[review["skill"]]
        legacy = True
    skill, phase = review.get("skill"), review.get("phase")
    renamed = OLD_SKILL_PHASES.get((skill, phase)) if isinstance(skill, str) and isinstance(phase, str) else None
    if renamed:
        review["phase"] = renamed
        legacy = True
    return review, legacy


def is_text(value: object, optional: bool = False) -> bool:
    return isinstance(value, str) or (optional and value is None)


def well_formed_run(run: dict) -> bool:
    """A row the counts can read; anything else is counted as malformed, not guessed at."""
    findings, friction = run.get("findings"), run.get("friction")
    return (is_text(run.get("skill")) and is_text(run.get("item_id"), optional=True)
            and isinstance(run.get("triage"), (dict, type(None))) and isinstance(run.get("reviews"), dict)
            and isinstance(findings, dict) and all(isinstance(kinds, dict) for kinds in findings.values())
            and isinstance(friction, list)
            and all(isinstance(note, dict) and is_text(note.get("kind")) for note in friction))


def well_formed_review(review: dict) -> bool:
    findings = review.get("findings") or []
    return (all(is_text(review.get(field), optional=True)
                for field in ("item_id", "phase", "verdict", "reviewer_model", "risk_class", "skill"))
            and isinstance(findings, list))


def is_marker(run: dict) -> bool:
    return run.get("skill") == RETROSPECTIVE and run.get("item_id") == "all"


def read_cutoff(marker: dict) -> dict[str, int] | None:
    """The marker's cut-off when it is well formed (the CLI's rule), else None."""
    cutoff = marker.get("cutoff")
    if not isinstance(cutoff, dict) or sorted(cutoff) != ["reviews", "runs"]:
        return None
    if not all(isinstance(n, int) and not isinstance(n, bool) and n >= 0 for n in cutoff.values()):
        return None
    return cutoff


def review_since(review: dict, since: str | None) -> bool:
    """A marker with no usable cut-off scopes reviews by its timestamp."""
    if since is None:
        return True
    ts = review.get("ts")
    # Inclusive: a review in the marker's own second is kept rather than lost.
    return isinstance(ts, str) and ts >= since


def risk_calls(run: dict) -> tuple[str | None, str | None]:
    """The class a run started with (its first re-triage's from, else its triage) and ended with."""
    triage = run.get("triage")
    final = triage.get("risk_class") if isinstance(triage, dict) else None
    retriages = [n for n in run.get("friction", []) if n.get("kind") == "re-triage"]
    start = retriages[0].get("from") if retriages else final
    return (start if start in CLASSES else None), (final if final in CLASSES else None)


def overturned(runs: list[dict]) -> dict[str, dict[str, int]]:
    """Items by the class triage first gave them, and how many ended higher or lower.

    Counted per item, not per run: an item that ran design and then build is one call."""
    calls: dict[str, list[str | None]] = {}
    for run in runs:
        start, final = risk_calls(run)
        if start is None or final is None:
            continue
        # A run with no item id is its own item, not one shared "None" item.
        item = run["item_id"] if isinstance(run.get("item_id"), str) else f"#run-{len(calls)}"
        if item not in calls:
            calls[item] = [start, final]
        else:
            calls[item][1] = final
    counts: dict[str, dict[str, int]] = {}
    for start, final in calls.values():
        row = counts.setdefault(start, {"items": 0, "raised": 0, "lowered": 0})
        row["items"] += 1
        if CLASSES.index(final) > CLASSES.index(start):
            row["raised"] += 1
        elif CLASSES.index(final) < CLASSES.index(start):
            row["lowered"] += 1
    return {cls: counts[cls] for cls in CLASSES if cls in counts}


def count_reviews(reviews: list[dict]) -> tuple[dict, dict, list[dict]]:
    rounds: dict[str, dict[str, int]] = {}
    layers: dict[str, dict[str, int]] = {}
    by_reviewer: dict[tuple, dict] = {}
    for entry in reviews:
        phase = str(entry.get("phase", "unknown"))
        if phase == OWNER_APPROVAL:
            continue
        rejected = entry.get("verdict") in ("REJECTED", "FAIL")
        row = rounds.setdefault(phase, {"entries": 0, "rejected": 0})
        row["entries"] += 1
        row["rejected"] += rejected
        layer = layers.setdefault(LAYER_OF.get(phase, "unknown"), {"entries": 0, "rejected": 0})
        layer["entries"] += 1
        layer["rejected"] += rejected
        key = (phase, str(entry.get("reviewer_model", "unknown")), entry.get("risk_class"))
        group = by_reviewer.setdefault(key, {"phase": key[0], "reviewer_model": key[1], "risk_class": key[2],
                                             "entries": 0, "rejected": 0, "findings": Counter()})
        group["entries"] += 1
        group["rejected"] += rejected
        for finding in entry.get("findings") or []:
            if isinstance(finding, dict):
                group["findings"][str(finding.get("kind", "unknown"))] += 1
    groups = [{**g, "findings": dict(g["findings"])} for g in by_reviewer.values()]
    groups.sort(key=lambda g: (g["phase"], g["reviewer_model"], str(g["risk_class"])))
    return rounds, layers, groups


BLOCKING = ("critical", "important")


def count_audit_pair(reviews: list[dict]) -> dict[str, dict]:
    """The #162 D11 trial: per pair, its first-round audits and the blocking findings each model alone raised."""
    pairs: dict[str, dict] = {}
    for entry in reviews:
        pair = entry.get("pair")
        if entry.get("phase") != "INDEPENDENT_AUDIT" or entry.get("round") != 1 or not (
                isinstance(pair, list) and len(pair) == 2 and all(isinstance(m, str) and m for m in pair)
                and pair[0] != pair[1]):
            continue  # only a well-formed first-round pair audit counts, whatever a hand-edited log holds
        if str(entry.get("reason") or "").startswith("amendment"):
            continue  # an amendment's scoped audit isn't one of the trial's audits (audit.md)
        row = pairs.setdefault("+".join(map(str, pair)), {"audits": 0, "blocking": {str(pair[0]): 0, str(pair[1]): 0, "both": 0}})
        row["audits"] += 1
        for finding in entry.get("findings") or []:
            if not isinstance(finding, dict) or finding.get("severity") not in BLOCKING:
                continue
            raised = finding.get("raised_by")
            if not isinstance(raised, list) or not raised:
                continue
            named = set(map(str, raised))
            models = set(map(str, pair))
            if named == models:
                row["blocking"]["both"] += 1
            elif len(named) == 1 and named <= models:
                row["blocking"][named.pop()] += 1  # anything else names a model outside the pair: skipped
    return pairs


def summarise(runs: list[dict], reviews: list[dict]) -> dict:
    counted = [run for run in runs if run.get("skill") != RETROSPECTIVE]
    friction = Counter()
    findings: dict[str, Counter] = defaultdict(Counter)
    for run in counted:
        for note in run.get("friction") or []:
            if isinstance(note, dict):
                friction[str(note.get("kind", "unknown"))] += 1
        for layer, kinds in (run.get("findings") or {}).items():
            if isinstance(kinds, dict):
                findings[layer].update({k: v for k, v in kinds.items() if isinstance(v, int)})
    rounds, layers, by_reviewer = count_reviews(reviews)
    return {
        "runs": len(counted),
        "runs_with_friction": sum(1 for run in counted if run.get("friction")),
        "friction": dict(friction),
        "overturned": overturned(counted),
        "findings": {layer: dict(kinds) for layer, kinds in findings.items()},
        "rounds": rounds,
        "layers": layers,
        "by_reviewer": by_reviewer,
        "audit_pair": count_audit_pair(reviews),
    }


def friction_notes(runs: list[dict]) -> list[dict]:
    return [
        {"item_id": run.get("item_id"), "skill": run.get("skill"), "ts": run.get("ts"), **note}
        for run in runs
        if run.get("skill") != RETROSPECTIVE
        for note in run.get("friction") or []
        if isinstance(note, dict)
    ]


# Copies of COUNTS' names, TIME, when() and is_label() in recording-runs/scripts/session_usage.py, which writes `usage`;
# a test keeps what they accept equal.
COUNTS = ("input", "output", "cache_read", "cache_write")
TIME = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(\.[0-9]{3}([0-9]{3})?)?"
                  r"(Z|[+-][0-9]{2}:[0-9]{2})")


def when(text: object) -> float | None:
    """A log time as a number, or None when it isn't one."""
    if not isinstance(text, str) or not TIME.fullmatch(text):
        return None
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp()
    except ValueError:  # the 31st of February
        return None


def is_label(value: object) -> bool:
    return isinstance(value, str) and 0 < len(value) <= 100 and value.isprintable()


def well_formed_models(models: object) -> bool:
    return isinstance(models, dict) and all(
        is_label(model) and isinstance(counts, dict)
        and all(type(counts.get(name)) is int and counts[name] >= 0 for name in COUNTS)  # type: a bool isn't a count
        for model, counts in models.items())


def usage_window(usage: object) -> tuple[float, float] | None:
    """Where a line's `usage` starts and ends, or None when any part of it isn't as review-log.py writes it.

    A session's first line starts at null, which is before every time."""
    if not isinstance(usage, dict) or "from" not in usage or not is_label(usage.get("session")):
        return None
    start = float("-inf") if usage["from"] is None else when(usage["from"])
    end, agents = when(usage.get("through")), usage.get("subagents")
    if start is None or end is None or start > end or not isinstance(agents, list):
        return None
    if not all(isinstance(agent, dict) and is_label(agent.get("agent_type")) for agent in agents):
        return None
    if not all(map(well_formed_models, [usage.get("main"), *(agent.get("models") for agent in agents)])):
        return None
    return start, end


class LogLine(NamedTuple):
    log: str  # "reviews" or "runs"
    number: int
    row: dict
    repeated: bool  # identical to an earlier line
    window: tuple[float, float] | None  # None without a well-formed `usage`


def log_lines(texts: dict[str, list[str]], rows: dict[str, list[tuple[int, dict, bool]]]) -> list[LogLine]:
    """Both logs' rows, reviews first: a run's record follows its entries. Duplicates are identical as written (D25)."""
    lines, seen = [], set()
    for log in ("reviews", "runs"):
        for number, row, _ in rows[log]:
            text = texts[log][number - 1].rstrip("\r")
            lines.append(LogLine(log, number, row, text in seen, usage_window(row.get("usage"))))
            seen.add(text)
    return lines


def overlapping(lines: list[LogLine]) -> set[tuple[str, int]]:
    """The (log, number) of each line whose tokens another line of its session may have counted (D21).

    Of two overlapping windows, the one that starts earlier counts; on a tie the one that ends later, then the one
    with the earlier `ts`, then the first in `lines`. A line left out doesn't push out another. Windows that share
    only an endpoint don't overlap, nor do two single points at one time."""
    def precedence(line: LogLine) -> tuple[float, float, float]:
        (start, end), ts = line.window, when(line.row.get("ts"))
        return start, -end, float("inf") if ts is None else ts

    counted: dict[str, list[tuple[float, float]]] = defaultdict(list)
    left_out = set()
    for line in sorted((line for line in lines if line.window), key=precedence):
        start, end = line.window
        windows = counted[line.row["usage"]["session"]]
        if any(start < other_end and other_start < end for other_start, other_end in windows):
            left_out.add((line.log, line.number))
        else:
            windows.append(line.window)
    return left_out


def add_tokens(totals: dict[str, dict[str, int]], models: dict[str, dict[str, int]]) -> None:
    for model, counts in models.items():
        total = totals.setdefault(model, dict.fromkeys(COUNTS, 0))
        for name in COUNTS:
            total[name] += counts[name]


def sum_usage(texts: dict[str, list[str]], rows: dict[str, list[tuple[int, dict, bool]]],
              scope: dict[str, set[int]]) -> dict:
    """The tokens of the lines in scope, given the whole of both logs and the line numbers in scope of each."""
    lines = log_lines(texts, rows)
    left_out = overlapping(lines)
    items: dict[str, dict[str, dict[str, int]]] = defaultdict(dict)
    phases: dict[str, dict[str, dict]] = {}
    records = None
    duplicates, no_usage, malformed, overlaps = 0, Counter(), Counter(), []
    for line in lines:
        if line.number not in scope[line.log]:
            continue
        row, usage = line.row, line.row.get("usage")
        item = row.get("item_id") or "unknown"
        if line.repeated:
            duplicates += 1
        elif "usage" not in row:
            no_usage[item] += 1
        elif line.window is None:
            malformed[item] += 1
        elif (line.log, line.number) in left_out:
            overlaps.append({"log": line.log, "line": line.number, "item_id": row.get("item_id"),
                             **{name: usage[name] for name in ("session", "from", "through")}})
        else:
            if line.log == "runs":
                part = records = records or {"main": {}, "subagents": {}}
            else:
                part = phases.setdefault(row.get("phase") or "unknown", {"main": {}, "subagents": {}})
            for total in (items[item], part["main"]):
                add_tokens(total, usage["main"])
            for agent in usage["subagents"]:
                for total in (items[item], part["subagents"].setdefault(agent["agent_type"], {})):
                    add_tokens(total, agent["models"])
    return {
        "items": {item: {"tokens": tokens, "no_usage": no_usage[item], "malformed": malformed[item]}
                  for item, tokens in items.items()},
        "phases": phases,
        "records": records,
        "no_usage": sum(no_usage.values()),
        "malformed": sum(malformed.values()),
        "duplicates": duplicates,
        "overlaps": overlaps,
    }


def without_usage(rows: list[dict]) -> list[dict]:
    """The rows as printed: `usage` sums them, and each line's own figures would only cost the reader tokens."""
    return [{key: value for key, value in row.items() if key != "usage"} for row in rows]


class ChangeError(Exception):
    """A --change spec that can't be read; the message is the one line printed."""


def git_utf8(root: Path, *args: str) -> str | None:
    """Unstripped stdout of a git command decoded as UTF-8, or None when it fails."""
    try:
        result = subprocess.run(["git", "-C", str(root), *args], capture_output=True)
    except OSError:
        return None
    return result.stdout.decode("utf-8", errors="replace") if result.returncode == 0 else None


def resolve(root: Path, rev: str) -> str:
    commit = git(root, "rev-parse", "--verify", "--quiet", "--end-of-options", f"{rev}^{{commit}}")
    if not commit:
        raise ChangeError(f"gather: unknown revision {rev}")
    return commit


def change_range(root: Path, spec: str) -> dict:
    """The change's {spec, base, head} (and parents for a single revision), as full ids (A1)."""
    if "..." in spec:
        base_rev, head_rev = spec.split("...", 1)
        if not base_rev or not head_rev:
            raise ChangeError(f"gather: {spec} has an empty side; name both commits")
        base, head = resolve(root, base_rev), resolve(root, head_rev)
        merge_base = git(root, "merge-base", base, head)
        if not merge_base:
            raise ChangeError(f"gather: {base_rev} and {head_rev} share no history")
        return {"spec": spec, "base": merge_base, "head": head}
    if ".." in spec:
        raise ChangeError("gather: use <base>...<head> (three dots), not two")
    head = resolve(root, spec)
    parents = len((git(root, "rev-list", "--parents", "-n", "1", head) or head).split()) - 1
    if git(root, "rev-parse", "--is-shallow-repository") == "true":
        # A shallow clone grafts its boundary commits to no parents; the commit object still names them.
        header = (git(root, "cat-file", "-p", head) or "").split("\n\n", 1)[0]
        parents = sum(line.startswith("parent ") for line in header.split("\n"))
        if parents and not git(root, "rev-parse", "--verify", "--quiet", f"{head}^1^{{commit}}"):
            raise ChangeError(f"gather: {spec}'s parent isn't in this shallow clone; "
                              "fetch more history (git fetch --deepen=1)")
    # The first parent is the line the change was merged into; a root commit adds to the empty tree.
    base = resolve(root, f"{head}^1") if parents else git(root, "hash-object", "-t", "tree", "/dev/null")
    if not base:
        raise ChangeError("gather: can't find the empty tree")
    return {"spec": spec, "base": base, "head": head, "parents": parents}


def changed_lines(root: Path, base: str, head: str, name: str) -> tuple[list[str], int]:
    """The non-blank lines the change added to one log, in order, and how many it removed.

    A line both added and removed (moved, or rewritten unchanged) counts as neither; lines are compared
    without a trailing carriage return, so a change of line endings alone counts as neither too."""
    diff = git_utf8(root, "diff", "--no-color", "--no-ext-diff", "--no-textconv", "--text", "--unified=0", base, head,
                    "--", f":(top){name}")
    if diff is None:
        raise ChangeError(f"gather: git diff of {name} failed")
    added, removed, in_hunk = [], [], False
    for line in diff.split("\n"):
        if line.startswith("@@"):
            in_hunk = True
        elif in_hunk and line[:1] in ("+", "-") and line[1:].strip():
            (added if line[0] == "+" else removed).append(line[1:])
    removed_keys = Counter(line.rstrip("\r") for line in removed)
    moved = Counter(line.rstrip("\r") for line in added) & removed_keys
    gone = removed_keys - moved
    kept = []
    for line in added:
        if moved[line.rstrip("\r")]:
            moved[line.rstrip("\r")] -= 1
        else:
            kept.append(line)
    return kept, sum(gone.values())


def added_numbers(texts: list[str], added: list[str]) -> set[int]:
    """Where the lines a change added stand in the log at its head. Of identical lines, the last are the change's."""
    left = Counter(line.rstrip("\r") for line in added)
    numbers = set()
    for number in range(len(texts), 0, -1):
        text = texts[number - 1].rstrip("\r")
        if left[text]:
            left[text] -= 1
            numbers.add(number)
    return numbers


def change_usage(root: Path, head: str, added: dict[str, list[str]]) -> dict:
    """The tokens of the lines a change added. The logs at its head show which of them earlier lines count too."""
    names = {"runs": ".run_records.jsonl", "reviews": ".review_log.jsonl"}
    texts = {log: (git_utf8(root, "cat-file", "blob", f"{head}:{name}") or "").split("\n") for log, name in names.items()}
    runs, reviews, _ = clean(*(parse_lines(texts[log])[0] for log in ("runs", "reviews")))
    return sum_usage(texts, {"runs": runs, "reviews": reviews},
                     {log: added_numbers(texts[log], added[log]) for log in names})


def first_seen(rows: list[dict]) -> list[str]:
    return list(dict.fromkeys(row["item_id"] for row in rows if isinstance(row.get("item_id"), str)))


def gather_change(spec: str) -> tuple[dict | None, str | None]:
    """The report on one change's log lines, or the one-line refusal."""
    root = checkout_root(Path.cwd())
    if root is None:
        return None, "gather: --change needs a git repository"
    if run_logs_mode(root)[0] == "main-checkout":
        return None, "gather: run_logs is main-checkout, so the logs aren't in the change's commits (#82 rule 7)"
    try:
        change = change_range(root, spec)
        run_texts, removed_runs = changed_lines(root, change["base"], change["head"], ".run_records.jsonl")
        review_texts, removed_reviews = changed_lines(root, change["base"], change["head"], ".review_log.jsonl")
    except ChangeError as error:
        return None, str(error)
    raw_runs, bad_runs = parse_lines(run_texts)
    raw_reviews, bad_reviews = parse_lines(review_texts)
    runs, reviews, malformed = clean(raw_runs, raw_reviews)
    legacy = {"runs": sum(flag for _, _, flag in runs), "reviews": sum(flag for _, _, flag in reviews)}
    runs = [r for _, r, _ in runs]
    reviews = [r for _, r, _ in reviews]
    return {
        "scope": f"change:{spec}",
        "change": change,
        # The across-items marker's id is not a work item (K9); summary.py still accepts it in stored notes.
        "items": [item for item in dict.fromkeys(first_seen(runs) + first_seen(reviews)) if item != "all"],
        "log_lines": len(run_texts) + len(review_texts),
        "removed": removed_runs + removed_reviews,
        "counts": summarise(runs, reviews),
        "usage": change_usage(root, change["head"], {"runs": run_texts, "reviews": review_texts}),
        "friction_notes": friction_notes(runs),
        "legacy": legacy,
        "malformed": malformed + bad_runs + bad_reviews,
        "runs": without_usage(runs),
        "reviews": without_usage(reviews),
    }, None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--item")
    scope.add_argument("--all", action="store_true")
    parser.add_argument("--runs")
    parser.add_argument("--log")
    parser.add_argument("--change")
    args = parser.parse_args(argv)
    if args.item is not None and not args.item.strip():
        print("gather: --item must not be empty", file=sys.stderr)
        return 2
    if args.change is not None:
        refusal = None
        if args.runs is not None or args.log is not None:
            refusal = "gather: --runs and --log don't apply to --change"
        elif args.item is not None or args.all:
            refusal = "gather: --change can't be combined with --item or --all"
        else:
            summary, refusal = gather_change(args.change)
        if refusal:
            print(refusal, file=sys.stderr)
            return 2
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0

    folder = log_dir(Path.cwd()) if args.runs is None or args.log is None else None  # MNC3: no git when both given
    runs_path = Path(args.runs) if args.runs is not None else folder / ".run_records.jsonl"
    log_path = Path(args.log) if args.log is not None else folder / ".review_log.jsonl"
    run_texts, run_lines = read_lines(runs_path)
    review_texts, review_lines = read_lines(log_path)
    raw_runs, bad_runs = parse_lines(run_texts)
    raw_reviews, bad_reviews = parse_lines(review_texts)
    runs, reviews, malformed = clean(raw_runs, raw_reviews)
    malformed += bad_runs + bad_reviews
    whole = {"runs": runs, "reviews": reviews}

    since = None
    ignored: list[str] = []
    if args.item is not None:
        runs = [row for row in runs if row[1].get("item_id") == args.item]
        reviews = [row for row in reviews if row[1].get("item_id") == args.item]
    elif not args.all:
        # A line still being written is left for the next retrospective, whose cut-off lies before it.
        runs = [row for row in runs if row[0] <= run_lines]
        reviews = [row for row in reviews if row[0] <= review_lines]
        # The last marker by position: the order the file was written in, not the clock.
        last = max((i for i, (_, r, _) in enumerate(runs) if is_marker(r)), default=None)
        if last is not None:
            marker_line, marker, _ = runs[last]
            ts = marker.get("ts")
            since = ts if isinstance(ts, str) else None
            cutoff = read_cutoff(marker)

            def start(log: str, lines: int) -> int | None:
                """The line this log starts after, or None to fall back to the marker's own line and time."""
                if cutoff is None:
                    return None
                if cutoff[log] > lines:  # the log was rewritten shorter since the marker
                    ignored.append(log)
                    return None
                return cutoff[log]

            run_start = start("runs", run_lines)
            runs = [row for row in runs if row[0] > (marker_line if run_start is None else run_start)]
            review_start = start("reviews", review_lines)
            reviews = [row for row in reviews if (review_since(row[1], since) if review_start is None
                                                   else row[0] > review_start)]
    legacy_runs = sum(legacy for _, _, legacy in runs)
    legacy_reviews = sum(legacy for _, _, legacy in reviews)
    usage = sum_usage({"runs": run_texts, "reviews": review_texts}, whole,
                      {"runs": {n for n, _, _ in runs}, "reviews": {n for n, _, _ in reviews}})
    runs = [r for _, r, _ in runs]
    reviews = [r for _, r, _ in reviews]

    summary = {
        "scope": f"item:{args.item}" if args.item is not None else "all",
        "since": since,
        "counts": summarise(runs, reviews),
        "usage": usage,
        "friction_notes": friction_notes(runs),
        "legacy": {"runs": legacy_runs, "reviews": legacy_reviews},
        "malformed": malformed,
    }
    if args.item is None:  # for the marker: the next retrospective starts after these lines
        summary["cutoff"] = {"runs": run_lines, "reviews": review_lines}
    if ignored:
        summary["cutoff_ignored"] = ignored
    if args.item is not None:  # one item's records are few enough to read whole
        summary["runs"] = without_usage(runs)
        summary["reviews"] = without_usage(reviews)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
