#!/usr/bin/env python3
"""Append validated entries to .review_log.jsonl and .run_records.jsonl.

The schema is documented in ../SKILL.md (the recording-runs skill). Standard library only.

  review-log.py append --item-id ID --skill SKILL --phase PHASE --round N
      --verdict VERDICT --orchestrator MODEL --reviewer-model MODEL
      --independence LEVEL [--risk-class CLASS] [--finding SEVERITY:KIND:TEXT ...] [--tokens N]
      an INDEPENDENT_AUDIT pair: --reviewer-model A+B, each --finding SEVERITY:KIND:A|B|A+B:TEXT (#162)
      [--reason TEXT] [--log PATH]
      INDEPENDENT_AUDIT, PLAN_REVIEW and CODE_REVIEW need --risk-class
      SURVIVABILITY also takes --mutation-lane LANE [--first-slate K/N]
      round 1 of lanes full and uncovered-only: --reason needs mutation_killed=K/T excluded=X low_risk=Y (T = N + X + Y)
      SURVIVABILITY round 2+ needs the item's round 1 already in the log; a SURVIVABILITY PASS carries no critical finding
      CHECKPOINT_REVIEW also takes --fault "POINT | FAULT | caught|added|accepted | TEST-OR-REASON" ... and
      --mnc-test TEST-ID ...; CHECKPOINT_REVIEW and CODE_REVIEW take --mnc-change "TEST-ID | REASON" ...

  review-log.py run-record --from FILE|- [--log PATH]
      one record per run, written by the skill that ends it; plan fields only when a plan ran

  review-log.py commit [--message MSG]
      commits both logs in the log folder; nothing outside git, under main-checkout or on the default branch

  review-log.py tally --item ID
      prints {session, reviews, findings, no_usage} for this session's entries of the item written after its own
      last run record for the item: what a phase session's run record counts (#63). Writes nothing

append and run-record add `usage`, the tokens the session's transcript shows that none of the session's earlier lines
counted (#185). A line whose usage can't be read is written without it, with a warning and exit code 0.

Exit codes: 0 written (or nothing to commit), 1 commit refused or a git call failed, 2 invalid input (nothing
written).
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import IO, Iterator

try:
    import fcntl
except ImportError:  # Windows
    fcntl = None

sys.path.insert(0, str(Path(__file__).resolve().parent))
import session_usage  # noqa: E402
from log_paths import (  # noqa: E402
    CONFIG,
    checkout_root,
    default_branch,
    folder_for,
    git,
    log_dir,
    main_checkout_root,
    run_logs_mode,
)

LOG_NAMES = {"append": ".review_log.jsonl", "run-record": ".run_records.jsonl"}
LOCK_NAME = "resistance-engine-usage.lock"
LOCK_WAIT = 2.0  # seconds
LOCK_POLL = 0.02
COMMIT_MESSAGE = "chore(log): run logs"
GITATTRIBUTES = ".gitattributes"

SKILLS = (
    "specifying-epics",
    "specifying-work-items",
    "writing-plans",
    "executing-plans",
    "reviewing-code",
    "survivability",
    "ship",
    "defining-architecture",
    "planning-features",
    "specifying-features",
    "writing-skills",
    # Names used before 0.9.0, still accepted so older callers keep working.
    "subagent-driven-development",
    "requesting-code-review",
    "finishing-a-development-branch",
)
SELF_PHASES = (
    "EPIC_REVIEW",
    "SPEC_REVIEW",
    "PLAN_SELF_REVIEW",
    "ARCH_REVIEW",
    "FEATURES_PLAN_REVIEW",
    "FEATURE_REVIEW",
    "CODE_SELF_REVIEW",
)
REVIEWER_PHASES = ("INDEPENDENT_AUDIT", "PLAN_REVIEW", "CHECKPOINT_REVIEW", "CODE_REVIEW")
PHASES = SELF_PHASES + REVIEWER_PHASES + ("SURVIVABILITY",)
# The owner's answer on a finished High bug fix (#199 D6). It is no review, so no review count includes it.
OWNER_APPROVAL = "OWNER_APPROVAL"
OWNER = "owner"
# Reviews whose model follows the triaged class: the class is logged so the
# retrospective can compare findings by model and class (design §7).
CLASSED_PHASES = ("INDEPENDENT_AUDIT", "PLAN_REVIEW", "CODE_REVIEW")
RISK_CLASSES = ("low", "medium", "high")
VERDICTS = ("APPROVED", "REJECTED", "PASS", "FAIL")
INDEPENDENCE = ("self", "fresh-context", "cross-family")
SEVERITIES = ("critical", "important", "minor")
KINDS = (
    "missed-caller",
    "weak-test",
    "plan-hole",
    "spec-hole",
    "real-bug",
    "slip",
    "wording",
    "model-drift",
    "deps-defect",
    "unsourced",
)
MUTATION_LANES = ("full", "uncovered-only", "skipped")
# What happened to each fault a checkpoint put into changed code (#144 point 6): a test assertion caught it, a test
# was added that catches it, or it survives with a recorded reason, which code review judges.
FAULT_OUTCOMES = ("caught", "added", "accepted")
LAYERS = ("self-review", "spec-audit", "plan-review", "checkpoint", "code-review", "survivability")
# The review phases whose findings each layer counts: findings in a layer need a review of it.
LAYER_PHASES = {
    "self-review": SELF_PHASES,
    "spec-audit": ("INDEPENDENT_AUDIT",),
    "plan-review": ("PLAN_REVIEW",),
    "checkpoint": ("CHECKPOINT_REVIEW",),
    "code-review": ("CODE_REVIEW",),
    "survivability": ("SURVIVABILITY",),
}
LAYER_OF = {phase: layer for layer, phases in LAYER_PHASES.items() for phase in phases}
# Skills that can start a run, and so name it in a run record: the phases, the skills run
# directly, and every skill that writes review entries (a stage loaded by its old name still runs).
RUN_SKILLS = SKILLS + (
    "explore",
    "design",
    "build",
    "debugging",
    "running-retrospectives",
    "configure",
)
SIZES = ("epic-or-unclear", "feature", "work-item", "small", "trivial")
FRICTION_KINDS = (
    "rejection",
    "re-triage",
    "review-rounds",
    "owner-override",
    "hook-escalation",
    "surviving-mutants",
    "silent-child-session",
    "missed-hand-back",
)
RUN_RECORD_FIELDS = ("item_id", "skill", "triage", "reviews", "findings", "tokens", "friction")
# Present together, and only when the run executed a plan.
PLAN_RUN_FIELDS = ("plan", "tasks", "tiers", "escalations", "attempts", "plan_changes", "slips")
# cutoff: only on a retrospective across items; the line counts gather.py read (#84).
# usage: written by this CLI, refused in the input (#185).
OPTIONAL_RUN_RECORD_FIELDS = ("feature", "cutoff", "usage")
RETROSPECTIVE = "running-retrospectives"


class InvalidEntry(Exception):
    pass


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def require(condition: bool, message: str) -> None:
    if not condition:
        raise InvalidEntry(message)


def one_of(name: str, value: str, allowed: tuple[str, ...]) -> str:
    require(value in allowed, f"{name} must be one of {', '.join(allowed)}; got {value!r}")
    return value


def non_empty(name: str, value: object) -> str:
    require(isinstance(value, str) and value.strip() != "", f"{name} must be a non-empty string")
    return value  # type: ignore[return-value]


def count(name: str, value: object, minimum: int = 0) -> int:
    require(
        isinstance(value, int) and not isinstance(value, bool) and value >= minimum,
        f"{name} must be an integer >= {minimum}; got {value!r}",
    )
    return value  # type: ignore[return-value]


def parse_finding(raw: str) -> dict[str, str]:
    parts = raw.split(":", 2)
    require(len(parts) == 3, f"finding must be SEVERITY:KIND:TEXT; got {raw!r}")
    severity, kind, text = parts
    return {
        "severity": one_of("finding severity", severity, SEVERITIES),
        "kind": one_of("finding kind", kind, KINDS),
        "text": non_empty("finding text", text),
    }


def parse_pair(phase: str, reviewer_model: str) -> list[str] | None:
    """`opus+sonnet`: an INDEPENDENT_AUDIT run by two auditors at once (#162 D11 trial); None for one reviewer."""
    if "+" not in reviewer_model:
        return None
    require(phase == "INDEPENDENT_AUDIT", f"pair: only an INDEPENDENT_AUDIT can name two reviewer models; got {phase}")
    models = reviewer_model.split("+")
    require(len(models) == 2 and all(re.fullmatch(r"[a-z]+", m) and m != "both" for m in models)
            and models[0] != models[1],
            f"pair: --reviewer-model must be two different lowercase aliases joined by '+' (opus+sonnet), "
            f"never model ids; got {reviewer_model!r}")
    return models


def parse_pair_finding(raw: str, pair: list[str]) -> dict[str, object]:
    """SEVERITY:KIND:MODELS:TEXT, MODELS being one model of the pair or both joined by '+'."""
    parts = raw.split(":", 3)
    require(len(parts) == 4, f"raised-by: a pair's finding must be SEVERITY:KIND:MODELS:TEXT; got {raw!r}")
    severity, kind, models, text = parts
    named = models.split("+")
    require(all(m in pair for m in named) and len(set(named)) == len(named),
            f"raised-by: MODELS must be {pair[0]}, {pair[1]} or both joined by '+'; got {models!r}")
    return {
        "severity": one_of("finding severity", severity, SEVERITIES),
        "kind": one_of("finding kind", kind, KINDS),
        "text": non_empty("finding text", text),
        "raised_by": [m for m in pair if m in named],
    }


def parse_first_slate(raw: str) -> dict[str, int]:
    killed, _, total = raw.partition("/")
    require(
        f"{killed}/{total}".isascii()
        and killed.isdigit()
        and total.isdigit()
        and int(killed) <= int(total),
        f"--first-slate must be K/N with 0 <= K <= N; got {raw!r}",
    )
    return {"killed": int(killed), "total": int(total)}


EMPTY_SLATE = re.compile(r"(^|\s)empty_slate=\S")
REASON_FIELDS = {
    "mutation_killed": re.compile(r"(?:^|\s)mutation_killed=(\d+)/(\d+)(?=\s|$)"),
    "excluded": re.compile(r"(?:^|\s)excluded=(\d+)(?=\s|$)"),
    "low_risk": re.compile(r"(?:^|\s)low_risk=(\d+)(?=\s|$)"),
}


def reason_field(reason: str, name: str) -> tuple[int, ...]:
    matches = REASON_FIELDS[name].findall(reason)
    require(
        len(matches) == 1,
        f"reason-counts: --reason needs {name}= exactly once with digits; found {len(matches)}",
    )
    found = matches[0]
    return tuple(int(value) for value in (found if isinstance(found, tuple) else (found,)))


def round_one_checks(
    findings: list[dict[str, str]], verdict: str, slate: dict[str, int] | None, reason: str | None
) -> None:
    """The round-1 checks, in the spec's order; each message starts with its check's token."""
    weak = [finding for finding in findings if finding["kind"] == "weak-test"]
    require(
        all(finding["severity"] == "critical" for finding in weak),
        "severity: a round-1 weak-test finding must be critical; log a Low survivor in --reason, not as a finding",
    )
    if slate is None:
        require(weak == [], "slate-findings: a skipped mutation lane has no survivors to log as weak-test findings")
        return
    require(
        not (verdict != "FAIL" and weak),
        "pass-over-failure: only a round-1 FAIL can carry a critical weak-test finding",
    )
    require(
        slate["total"] - slate["killed"] == len(weak),
        f"slate-findings: N - K is {slate['total'] - slate['killed']} but there are {len(weak)} "
        "critical weak-test findings; log one per survivor that fails round 1",
    )
    if slate["total"] == 0 and verdict != "FAIL":
        require(
            EMPTY_SLATE.search(reason or "") is not None,
            "empty-slate: a 0/0 PASS needs empty_slate=<why nothing could fail> in --reason",
        )
    killed, total = reason_field(reason or "", "mutation_killed")
    (excluded,) = reason_field(reason or "", "excluded")
    (low_risk,) = reason_field(reason or "", "low_risk")
    require(
        killed == slate["killed"] and total == slate["total"] + excluded + low_risk,
        f"reason-counts: mutation_killed={killed}/{total} must be K/(N + excluded + low_risk) = "
        f"{slate['killed']}/{slate['total'] + excluded + low_risk}",
    )


def parse_fault(raw: str) -> dict[str, str]:
    # Fields are split on a pipe with spaces round it, so a fault like `a || b` stays one field.
    parts = [part.strip() for part in re.split(r"\s+\|\s+", raw.strip(), maxsplit=3)]
    require(len(parts) == 4, f"--fault must be 'POINT | FAULT | OUTCOME | TEST-OR-REASON'; got {raw!r}")
    point, fault, outcome, by = parts
    return {
        "point": non_empty("fault point", point),
        "fault": non_empty("fault", fault),
        "outcome": one_of("fault outcome", outcome, FAULT_OUTCOMES),
        "by": non_empty("fault test or reason", by),
    }


def parse_mnc_change(raw: str) -> dict[str, str]:
    test, sep, reason = (part.strip() for part in raw.partition("|"))
    require(sep == "|", f"--mnc-change must be 'TEST-ID | REASON'; got {raw!r}")
    return {"test": non_empty("mnc-change test", test), "reason": non_empty("mnc-change reason", reason)}


def checkpoint_fields(args: argparse.Namespace, phase: str) -> dict[str, object]:
    """The weak-test record and must-not-change ids a checkpoint logs, and reasons for changing such a test (#144)."""
    require(phase == "CHECKPOINT_REVIEW" or not (args.fault or args.mnc_test),
            "--fault and --mnc-test are only for phase CHECKPOINT_REVIEW")
    require(phase in ("CHECKPOINT_REVIEW", "CODE_REVIEW") or not args.mnc_change,
            "--mnc-change is only for phases CHECKPOINT_REVIEW and CODE_REVIEW")
    fields: dict[str, object] = {}
    if args.fault:
        fields["faults"] = [parse_fault(raw) for raw in args.fault]
    if args.mnc_test:
        fields["mnc_tests"] = [non_empty("mnc-test", raw).strip() for raw in args.mnc_test]
    if args.mnc_change:
        fields["mnc_changes"] = [parse_mnc_change(raw) for raw in args.mnc_change]
    return fields


def survivability_fields(
    args: argparse.Namespace, phase: str, verdict: str, findings: list[dict[str, str]]
) -> dict[str, object]:
    if phase != "SURVIVABILITY":
        require(
            args.mutation_lane is None and args.first_slate is None,
            "--mutation-lane and --first-slate are only for phase SURVIVABILITY",
        )
        return {}
    require(args.mutation_lane is not None, "SURVIVABILITY needs --mutation-lane")
    require(verdict != "PASS" or all(finding["severity"] != "critical" for finding in findings),
            "pass-over-failure: a SURVIVABILITY PASS can't carry a critical finding; log it as FAIL (#161)")
    fields: dict[str, object] = {"mutation_lane": one_of("--mutation-lane", args.mutation_lane, MUTATION_LANES)}
    if args.mutation_lane == "skipped":
        require(args.first_slate is None, "--first-slate is not allowed when the mutation lane was skipped")
        if args.round == 1:
            round_one_checks(findings, verdict, None, args.reason)
        return fields
    require(args.first_slate is not None, "SURVIVABILITY needs --first-slate unless the mutation lane was skipped")
    slate = parse_first_slate(args.first_slate)
    if args.round == 1:
        round_one_checks(findings, verdict, slate, args.reason)
        if slate["killed"] < slate["total"]:
            require(verdict == "FAIL", "round 1 with surviving mutants must be logged as FAIL; log the hardened rerun as round 2")
    fields["first_slate"] = slate
    return fields


def full_commit(raw: str) -> str:
    require(re.fullmatch(r"[0-9a-f]{7,40}", raw) is not None,
            f"--approved-commit {raw} must be the hash the hand-off named: a name such as HEAD moves")
    found = subprocess.run(["git", "rev-parse", "--verify", "--quiet", "--end-of-options", f"{raw}^{{commit}}"],
                           capture_output=True, text=True, check=False)
    require(found.returncode == 0, f"--approved-commit {raw} is not a commit in this repository")
    return found.stdout.strip()


def owner_fields(args: argparse.Namespace, phase: str) -> dict[str, object]:
    """The commit an OWNER_APPROVAL answers for. `ship` merges only what that commit holds, so it is kept in full."""
    if phase != OWNER_APPROVAL:
        require(args.independence != OWNER and args.reviewer_model.strip().lower() != OWNER and args.approved_commit is None,
                f"the owner's answer and --approved-commit are only for phase {OWNER_APPROVAL}")
        return {}
    require(args.independence == OWNER and args.reviewer_model.strip() == OWNER,
            f"{OWNER_APPROVAL} is the owner's own answer: --reviewer-model owner --independence owner")
    one_of(f"{OWNER_APPROVAL} verdict", args.verdict, ("APPROVED", "REJECTED"))
    require(args.approved_commit is not None, f"{OWNER_APPROVAL} needs --approved-commit")
    require(args.risk_class == "high", f"{OWNER_APPROVAL} needs --risk-class high: only High work waits for it")
    require(args.reason is not None and args.reason.strip() != "",
            f"{OWNER_APPROVAL} needs --reason with the owner's name, the date and their words")
    require(args.finding == [], f"{OWNER_APPROVAL} takes no --finding: the owner's words go in --reason")
    return {"approved_commit": full_commit(args.approved_commit)}


def build_entry(args: argparse.Namespace) -> dict[str, object]:
    phase = one_of("phase", args.phase, (*PHASES, OWNER_APPROVAL))
    owner = owner_fields(args, phase)
    independence = OWNER if owner else one_of("independence", args.independence, INDEPENDENCE)
    if phase in SELF_PHASES:
        require(independence == "self", f"independence must be 'self' for {phase}")
    if phase in REVIEWER_PHASES:
        require(independence != "self", f"independence must not be 'self' for {phase}")
    pair = parse_pair(phase, non_empty("reviewer_model", args.reviewer_model))
    findings = [parse_finding(raw) if pair is None else parse_pair_finding(raw, pair) for raw in args.finding]
    verdict = one_of("verdict", args.verdict, VERDICTS)
    if verdict in ("REJECTED", "FAIL") and not owner:
        require(findings != [], f"a {verdict} verdict needs at least one --finding")
    entry: dict[str, object] = {
        "ts": now(),
        "item_id": non_empty("item_id", args.item_id),
        "skill": one_of("skill", args.skill, SKILLS),
        "phase": phase,
        "round": count("round", args.round, minimum=1),
        "verdict": verdict,
        "orchestrator": non_empty("orchestrator", args.orchestrator),
        "reviewer_model": non_empty("reviewer_model", args.reviewer_model),
        "independence": independence,
        "findings": findings,
    }
    if pair is not None:
        entry["pair"] = pair
    if phase in CLASSED_PHASES:
        require(args.risk_class is not None, f"{phase} needs --risk-class ({'|'.join(RISK_CLASSES)})")
    if args.risk_class is not None:
        entry["risk_class"] = one_of("risk_class", args.risk_class, RISK_CLASSES)
    entry.update(owner)
    entry.update(survivability_fields(args, phase, verdict, findings))
    entry.update(checkpoint_fields(args, phase))
    if args.tokens is not None:
        entry["tokens"] = count("tokens", args.tokens)
    if args.reason is not None:
        entry["reason"] = args.reason
    return entry


def counts_map(name: str, value: object) -> dict[str, int]:
    require(isinstance(value, dict), f"{name} must be an object")
    for key, n in value.items():  # type: ignore[union-attr]
        non_empty(f"{name} key", key)
        count(f"{name}[{key}]", n)
    return value  # type: ignore[return-value]


def string_list(name: str, value: object) -> list[str]:
    require(isinstance(value, list), f"{name} must be a list")
    for item in value:  # type: ignore[union-attr]
        non_empty(f"{name} item", item)
    return value  # type: ignore[return-value]


def validate_triage(value: object) -> None:
    if value is None:  # a run that triaged nothing, such as a retrospective
        return
    require(isinstance(value, dict), "triage must be an object {size, risk_class}, or null when the run triaged nothing")
    one_of("triage size", value.get("size"), SIZES)  # type: ignore[union-attr, arg-type]
    one_of("triage risk_class", value.get("risk_class"), RISK_CLASSES)  # type: ignore[union-attr, arg-type]
    unknown = [key for key in value if key not in ("size", "risk_class")]  # type: ignore[union-attr]
    require(unknown == [], f"triage has unknown fields: {', '.join(unknown)}")


def validate_friction(value: object) -> set[str]:
    require(isinstance(value, list), "friction must be a list; [] when nothing went wrong")
    kinds = set()
    for note in value:  # type: ignore[union-attr]
        require(isinstance(note, dict), "each friction note must be an object {kind, note}")
        kind = one_of("friction kind", note.get("kind"), FRICTION_KINDS)  # type: ignore[arg-type]
        non_empty("friction note", note.get("note"))
        if kind == "re-triage":
            before = one_of("re-triage from", note.get("from"), RISK_CLASSES)  # type: ignore[arg-type]
            after = one_of("re-triage to", note.get("to"), RISK_CLASSES)  # type: ignore[arg-type]
            require(before != after, "re-triage from and to must differ")
        else:
            require("from" not in note and "to" not in note, "from and to are only for a re-triage")
        unknown = [key for key in note if key not in ("kind", "note", "from", "to")]
        require(unknown == [], f"friction note has unknown fields: {', '.join(unknown)}")
        kinds.add(kind)
    return kinds


def validate_findings(value: object) -> dict[str, dict[str, int]]:
    require(isinstance(value, dict), "findings must be an object of layer -> kind -> count")
    for layer, kinds in value.items():  # type: ignore[union-attr]
        one_of("findings layer", layer, LAYERS)
        counts_map(f"findings[{layer}]", kinds)
        for kind in kinds:
            one_of("finding kind", kind, KINDS)
    return value  # type: ignore[return-value]


def validate_plan_fields(record: dict[str, object]) -> None:
    present = [field for field in PLAN_RUN_FIELDS if field in record]
    if not present:
        return
    missing = [field for field in PLAN_RUN_FIELDS if field not in record]
    require(missing == [], f"a run that executed a plan needs every plan field; missing: {', '.join(missing)}")
    non_empty("plan", record["plan"])
    count("tasks", record["tasks"])
    counts_map("tiers", record["tiers"])
    counts_map("attempts", record["attempts"])
    escalations = record["escalations"]
    require(isinstance(escalations, list), "escalations must be a list")
    for escalation in escalations:  # type: ignore[union-attr]
        require(isinstance(escalation, dict), "each escalation must be an object")
        for field in ("task", "from", "to", "reason"):
            non_empty(f"escalation {field}", escalation.get(field))
    string_list("plan_changes", record["plan_changes"])
    string_list("slips", record["slips"])


def is_marker(record: dict[str, object]) -> bool:
    return record.get("skill") == RETROSPECTIVE and record.get("item_id") == "all"


def validate_run_record(record: object) -> dict[str, object]:
    require(isinstance(record, dict), "run record must be a JSON object")
    require("usage" not in record,  # type: ignore[operator]
            "usage: the CLI writes it from the session's transcript; leave it out")
    missing = [field for field in RUN_RECORD_FIELDS if field not in record]  # type: ignore[operator]
    require(missing == [], f"run record is missing: {', '.join(missing)}")
    allowed = RUN_RECORD_FIELDS + PLAN_RUN_FIELDS + OPTIONAL_RUN_RECORD_FIELDS
    unknown = [field for field in record if field not in allowed]  # type: ignore[union-attr]
    require(unknown == [], f"run record has unknown fields: {', '.join(unknown)}")
    non_empty("item_id", record["item_id"])  # type: ignore[index]
    one_of("skill", record["skill"], RUN_SKILLS)  # type: ignore[index]
    if "feature" in record:  # type: ignore[operator]
        non_empty("feature", record["feature"])  # type: ignore[index]
    if "cutoff" in record:  # type: ignore[operator]
        require(is_marker(record),  # type: ignore[arg-type]
                f"cutoff belongs only on a retrospective across items (skill {RETROSPECTIVE}, item_id all)")
        cutoff = record["cutoff"]  # type: ignore[index]
        require(isinstance(cutoff, dict) and sorted(cutoff) == ["reviews", "runs"],
                f'cutoff must be {{"runs": N, "reviews": M}}; got {cutoff!r}')
        for name in ("runs", "reviews"):
            count(f"cutoff {name}", cutoff[name])
    validate_triage(record["triage"])  # type: ignore[index]
    reviews = counts_map("reviews", record["reviews"])  # type: ignore[index]
    for phase, rounds in reviews.items():
        one_of("reviews phase", phase, PHASES)
        count(f"reviews[{phase}]", rounds, minimum=1)
    findings = validate_findings(record["findings"])  # type: ignore[index]
    counts_map("tokens", record["tokens"])  # type: ignore[index]
    friction = validate_friction(record["friction"])  # type: ignore[index]
    busy = sorted(phase for phase, rounds in reviews.items() if rounds > 2)
    require(not busy or "review-rounds" in friction,
            f"more than two rounds of {', '.join(busy)} needs a review-rounds friction note")
    for layer, kinds in findings.items():
        if sum(kinds.values()) > 0:
            require(any(phase in reviews for phase in LAYER_PHASES[layer]),
                    f"findings in {layer} need a review of it in reviews ({', '.join(LAYER_PHASES[layer])})")
    survivors = sum(findings.get("survivability", {}).values())
    require(survivors == 0 or "surviving-mutants" in friction,
            "survivability findings need a surviving-mutants friction note")
    validate_plan_fields(record)  # type: ignore[arg-type]
    return {"ts": now(), **record}  # type: ignore[dict-item]


def append_line(path: Path, entry: dict[str, object]) -> None:
    line = json.dumps(entry, ensure_ascii=False)
    needs_newline = path.exists() and path.stat().st_size > 0 and not path.read_bytes().endswith(b"\n")
    with path.open("a", encoding="utf-8", newline="\n") as log:
        if needs_newline:
            log.write("\n")
        log.write(line + "\n")


def take_lock(session: session_usage.Session) -> IO[str] | None:
    """The session's lock, held until the file is closed; None where it can't be had in LOCK_WAIT seconds, since the
    log line matters more than an exact count (R25)."""
    if fcntl is None:
        return None
    try:
        lock = (session.make_folder() / LOCK_NAME).open("a")
    except OSError:
        return None
    deadline = time.monotonic() + LOCK_WAIT
    while True:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return lock
        except OSError as error:
            # Anything but BlockingIOError is a file system without locks.
            if not isinstance(error, BlockingIOError) or time.monotonic() >= deadline:
                lock.close()
                return None
        time.sleep(LOCK_POLL)


def warn_after_writing(text: str) -> None:
    """A warning about a line already in the log. A stderr that can't take it must not make the line look failed, or
    the caller logs it again."""
    if sys.stderr is None:
        return  # print would send it to stdout, ahead of the JSON
    try:
        print(text, file=sys.stderr)
    except OSError:
        pass


def reason_for(error: Exception) -> str:
    """Why the usage step failed, on one line. An unexpected error's own text could quote the transcript."""
    return str(error) if isinstance(error, OSError) else type(error).__name__


@contextmanager
def session_tokens(entry: dict[str, object]) -> Iterator[None]:
    """Give the entry the session's `usage` for the caller to append inside the block, and count those messages as
    logged once it has (#185). A failure here costs the usage and one warning, never the line; the caller's own
    failure passes through and counts nothing."""
    session = reading = lock = None
    try:
        session, warning = session_usage.find_session()
        warnings = [warning] if warning else []
        if session:
            folder = log_dir(Path.cwd())
            lock = take_lock(session)
            reading = session_usage.read_usage(session, [folder / name for name in LOG_NAMES.values()])
            warnings = reading.warnings
    except Exception as error:
        warnings = [session_usage.no_usage(f"the session's tokens can't be read ({reason_for(error)})")]
    try:
        if reading and reading.usage is not None:
            entry["usage"] = reading.usage
        yield
        if reading:
            try:
                session_usage.record_line(session, reading, entry)
            except Exception as error:
                warnings.append(
                    f"review-log: the line is written, but the session's usage cursor isn't ({reason_for(error)})")
    finally:
        if lock:
            lock.close()
    for warning in warnings:
        warn_after_writing(warning)


def has_round_one(path: Path, entry: dict[str, object]) -> bool:
    """A later SURVIVABILITY round needs this item's round 1 already in the log, so a rejected round 1 can't leave
    the hardened rerun as the first entry (#159 D10)."""
    if entry.get("phase") != "SURVIVABILITY" or entry.get("round") == 1:
        return True
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, ValueError):
        return False
    for line in lines:
        try:
            record = json.loads(line)
        except ValueError:
            continue
        if (
            isinstance(record, dict)
            and record.get("item_id") == entry["item_id"]
            and record.get("phase") == "SURVIVABILITY"
            and record.get("round") == 1
        ):
            return True
    return False


def read_json(source: str) -> object:
    text = sys.stdin.read() if source == "-" else Path(source).read_text(encoding="utf-8")
    try:
        return json.loads(text)
    except json.JSONDecodeError as error:
        raise InvalidEntry(f"run record is not valid JSON: {error}") from error


def numbered_lines(path: Path) -> list[tuple[int, dict]]:
    """The log's JSON objects with their 1-based line numbers; a missing log has none and a malformed line is
    skipped."""
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return []
    found = []
    for number, line in enumerate(lines, 1):
        try:
            row = json.loads(line)
        except (ValueError, RecursionError):
            continue
        if isinstance(row, dict):
            found.append((number, row))
    return found


def session_of(row: dict) -> str | None:
    usage = row.get("usage")
    return usage.get("session") if isinstance(usage, dict) else None


def tally(item: str, session: str | None, reviews: list[tuple[int, dict]], runs: list[tuple[int, dict]]) -> dict:
    """What this session's run record counts for the item (#63 rule 13, K2): its own entries after its own last run
    record for the item, since entries other sessions wrote (on this branch, or pulled in) belong to their records.
    A line's `usage.session` names the session that wrote it; an entry without `usage` can't be attributed, so it is
    listed by line number for the session to count only if its own context shows it wrote it. An entry in the same
    second as that record came before it, as a record is written after its reviews. With no session every entry of
    the item is listed."""
    after = None
    if session is not None:
        records = [session_usage.when(row.get("ts")) for _, row in runs
                   if row.get("item_id") == item and session_of(row) == session]
        after = max((moment for moment in records if moment is not None), default=None)
    counted: dict[str, int] = {}
    findings: dict[str, dict[str, int]] = {}
    unattributed = []
    for number, row in reviews:
        if row.get("item_id") != item or row.get("phase") == OWNER_APPROVAL:
            continue
        if session is None:
            unattributed.append(number)
            continue
        moment = session_usage.when(row.get("ts"))
        if after is not None and (moment is None or moment <= after):
            continue
        if not isinstance(row.get("usage"), dict):
            unattributed.append(number)
            continue
        phase, rounds = row.get("phase"), row.get("round")
        if session_of(row) != session or not isinstance(phase, str) or phase not in LAYER_OF or type(rounds) is not int:
            continue
        counted[phase] = max(counted.get(phase, 0), rounds)
        listed = row.get("findings")
        for finding in listed if isinstance(listed, list) else []:
            if isinstance(finding, dict) and finding.get("kind") in KINDS:
                kinds = findings.setdefault(LAYER_OF[phase], {})
                kinds[finding["kind"]] = kinds.get(finding["kind"], 0) + 1
    return {"session": session, "reviews": counted, "findings": findings, "no_usage": unattributed}


def tally_session(args: argparse.Namespace) -> int:
    item = args.item.strip()
    if not item:
        print("review-log: --item must be a non-empty string", file=sys.stderr)
        return 2
    try:
        found = session_usage.find_session()[0]
    except OSError:
        found = None
    if found is None:
        warn_after_writing("review-log: this session's transcript can't be found, so its entries can't be told"
                           " apart; every entry of the item is listed in no_usage")
    session = found.hash if found else None
    reviews = numbered_lines(log_path("append", None))
    runs = numbered_lines(log_path("run-record", None))
    unknown = [str(number) for number, row in runs if row.get("item_id") == item and not isinstance(row.get("usage"), dict)]
    if unknown:
        warn_after_writing("review-log: run records with no usage can't be told apart (.run_records.jsonl line "
                           f"{', '.join(unknown)}); if this session wrote one, count only the entries after it")
    print(json.dumps(tally(item, session, reviews, runs), ensure_ascii=False))
    return 0


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = root.add_subparsers(dest="command", required=True)

    append = commands.add_parser("append", help="append one review entry")
    append.add_argument("--item-id", required=True)
    append.add_argument("--skill", required=True)
    append.add_argument("--phase", required=True)
    append.add_argument("--round", required=True, type=int)
    append.add_argument("--verdict", required=True)
    append.add_argument("--orchestrator", required=True)
    append.add_argument("--reviewer-model", required=True)
    append.add_argument("--independence", required=True)
    append.add_argument("--risk-class", metavar="|".join(RISK_CLASSES))
    append.add_argument("--finding", action="append", default=[], metavar="SEVERITY:KIND:TEXT")
    append.add_argument("--tokens", type=int)
    append.add_argument("--reason")
    append.add_argument("--mutation-lane", metavar="|".join(MUTATION_LANES))
    append.add_argument("--first-slate", metavar="K/N")
    append.add_argument("--fault", action="append", default=[], metavar="POINT|FAULT|OUTCOME|TEST-OR-REASON")
    append.add_argument("--mnc-test", action="append", default=[], metavar="TEST-ID")
    append.add_argument("--mnc-change", action="append", default=[], metavar="TEST-ID|REASON")
    append.add_argument("--approved-commit", metavar="COMMIT", help=f"{OWNER_APPROVAL} only: the commit the owner answered for")
    append.add_argument("--log", help="default: .review_log.jsonl in the log folder")

    run_record = commands.add_parser("run-record", help="append one run record")
    run_record.add_argument("--from", dest="source", required=True, metavar="FILE|-")
    run_record.add_argument("--log", help="default: .run_records.jsonl in the log folder")

    commit = commands.add_parser("commit", help="commit both logs in the log folder")
    commit.add_argument("--message", default=COMMIT_MESSAGE)

    count_session = commands.add_parser("tally", help="what this session's run record counts for an item")
    count_session.add_argument("--item", required=True)
    return root


def log_path(command: str, given: str | None) -> Path:
    """An explicit --log as given; else the log in the checkout's log folder (#82 rule 1), or the cwd outside git."""
    if given is not None:
        return Path(given)
    name = LOG_NAMES[command]
    root = checkout_root(Path.cwd())
    if root is None:
        return Path(name)
    folder, warning = folder_for(root)
    if warning:
        print(warning, file=sys.stderr)
    return folder / name


def other_log(command: str, written: Path) -> Path | None:
    """In a linked worktree, the log in the folder not written to: the main checkout's or the worktree's own (#82)."""
    root = checkout_root(Path.cwd())
    if root is None:
        return None
    main = main_checkout_root(root)
    if main is None or main == root:
        return None
    return (root if written.resolve().parent == main.resolve() else main) / LOG_NAMES[command]


def round_order_message(entry: dict[str, object], path: Path, elsewhere: Path | None) -> str:
    lead = (f"review-log: round-order: SURVIVABILITY round {entry['round']} for {entry['item_id']} needs its"
            f" round 1 in {path} first")
    if elsewhere is not None:
        return (f"{lead}; round 1 is in {elsewhere}: run from that checkout, or merge the logs (#82). Don't log"
                " round 1 again")
    return (f"{lead}; if round 1 was logged on another branch, merge that branch in. Otherwise log the first slate"
            " as round 1, then the hardened rerun")


def split_warning(command: str, entry: dict[str, object], written: Path) -> str | None:
    """Rule 1: in a linked worktree, name the log in the folder not written to (the main checkout's under committed,
    the worktree's own under main-checkout) when it holds lines of this item that the written log lacks: a branch
    made before run_logs changed can split an item's log, in either direction."""
    item_id = entry.get("item_id")
    other = other_log(command, written)
    if other is None or not isinstance(item_id, str):
        return None
    try:
        mine = {line.rstrip() for line in written.read_text(encoding="utf-8").splitlines()}
        theirs = other.read_text(encoding="utf-8").splitlines()
    except (OSError, ValueError):
        return None
    for line in theirs:
        try:
            record = json.loads(line)
        except ValueError:
            continue
        if isinstance(record, dict) and record.get("item_id") == item_id and line.rstrip() not in mine:
            return f"review-log: {other} also holds lines for {item_id} that {written} lacks (#82)"
    return None


def commit_guard(root: Path | None) -> int | None:
    """Rule 3's checks, in order: outside git or main-checkout, the default branch, an ignored log.
    The exit code when one stops the commit, else None."""
    if root is None:
        print("review-log: not a git repository; nothing to commit")
        return 0
    if run_logs_mode(root)[0] == "main-checkout":
        print("review-log: run_logs is main-checkout; nothing to commit")
        return 0
    default = default_branch(root)
    if default is not None and git(root, "symbolic-ref", "-q", "--short", "HEAD") == default:
        print("review-log: on the default branch; the logs stay uncommitted and go into the next branch's commit")
        return 0
    for name in LOG_NAMES.values():  # a log not yet written is skipped, not refused
        if not (root / name).exists() or (git(root, "ls-files", "--", name) or ""):  # a failed ls-files: untracked
            continue
        if git(root, "check-ignore", "-q", "--", name) is not None:
            print(f"review-log: {name} is ignored by .gitignore; remove the entry, or set run_logs: main-checkout"
                  f" in {CONFIG.as_posix()}", file=sys.stderr)
            return 1
    return None


def git_failure(root: Path, *args: str) -> str | None:
    """Run a git command that writes; git's message when it fails, else None (D12: nothing is undone)."""
    try:
        result = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    except OSError as error:
        return f"review-log: git {args[0]} failed: {error}"
    if result.returncode == 0:
        return None
    message = (result.stderr or result.stdout).strip()
    return f"review-log: git {args[0]} failed (exit {result.returncode})" + (f": {message}" if message else "")


def merge_value(root: Path, log: str) -> str:
    """The `merge` attribute git applies to log: unspecified, set, unset, or a driver name like union."""
    output = git(root, "check-attr", "merge", "--", log) or ""
    return output.rsplit(": merge: ", 1)[-1] if ": merge: " in output else "unspecified"


def union_lines(root: Path, logs: list[str]) -> bool:
    """D3: give each log `merge=union` in .gitattributes, unless the file has someone else's uncommitted edit.
    Whether the file changed. (D12 dropped the undo that needed its old bytes.)"""
    path = root / GITATTRIBUTES
    before = path.read_bytes() if path.exists() else None
    if git(root, "status", "--porcelain", "--", GITATTRIBUTES) != "":
        print(f"review-log: {GITATTRIBUTES} has uncommitted changes, or git status failed; union lines not added",
              file=sys.stderr)
        return False
    text = before or b""
    for log in logs:
        value = merge_value(root, log)
        if value == "union":
            continue
        if value != "unspecified":
            print(f"review-log: {log} has merge={value} in {GITATTRIBUTES}; left as it is", file=sys.stderr)
            continue
        if text and not text.endswith(b"\n"):
            text += b"\n"
        text += f"{log} merge=union\n".encode("utf-8")
    if text == (before or b""):
        return False
    path.write_bytes(text)
    return True


def commit_logs(args: argparse.Namespace) -> int:
    """Rule 3: commit both logs in the log folder (the checkout root under committed), after the guards."""
    root = checkout_root(Path.cwd())
    stopped = commit_guard(root)
    if stopped is not None:
        return stopped
    logs = [name for name in LOG_NAMES.values() if (root / name).exists()]
    changed = union_lines(root, logs)
    paths = logs + [GITATTRIBUTES] * changed
    if not paths:
        print("review-log: nothing to commit")
        return 0
    status = git(root, "status", "--porcelain", "--", *paths)
    if status is None:  # a failed status is not "nothing to commit"; rerun it for git's message
        print(git_failure(root, "status", "--porcelain", "--", *paths) or "review-log: git status failed",
              file=sys.stderr)
        return 1
    if not status:
        print("review-log: nothing to commit")
        return 0
    return commit_paths(root, paths, args.message)


def commit_paths(root: Path, paths: list[str], message: str) -> int:
    """Add and commit exactly these paths: the pathspec leaves anything else staged out, even on an unborn HEAD.
    Never pushes (D7)."""
    for command in (["add", "--", *paths], ["commit", "-q", "-m", message, "--", *paths]):
        failed = git_failure(root, *command)
        if failed is not None:
            print(failed, file=sys.stderr)
            return 1
    print("review-log: committed the run logs")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    if args.command == "commit":
        return commit_logs(args)
    if args.command == "tally":
        return tally_session(args)
    try:
        if args.command == "append":
            entry = build_entry(args)
        else:
            entry = validate_run_record(read_json(args.source))
    except InvalidEntry as error:
        print(f"review-log: {error}", file=sys.stderr)
        return 2
    path = log_path(args.command, args.log)
    if args.command == "append" and not has_round_one(path, entry):
        other = other_log(args.command, path) if args.log is None else None
        elsewhere = other if other is not None and has_round_one(other, entry) else None
        print(round_order_message(entry, path, elsewhere), file=sys.stderr)
        return 2
    with session_tokens(entry):
        append_line(path, entry)
    if args.log is None and (warning := split_warning(args.command, entry, path)):
        warn_after_writing(warning)
    if args.command == "run-record" and is_marker(entry) and "cutoff" not in entry:
        warn_after_writing("review-log: warning: a retrospective marker with no cutoff; the next retrospective falls"
                           " back to the marker's line and time. Copy cutoff from gather.py's output.")
    try:
        print(json.dumps(entry, ensure_ascii=False))
    except UnicodeEncodeError:  # the line is already written, so this must not look like a failure
        print(json.dumps(entry))
    return 0


if __name__ == "__main__":
    sys.exit(main())
