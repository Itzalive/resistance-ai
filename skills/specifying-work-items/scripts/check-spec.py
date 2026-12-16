#!/usr/bin/env python3
"""Check a written work-item spec (the intent, #162) before the self-review fork. No model is involved.

Usage: check-spec.py SPEC.md [--require HEADING ...] [--root DIR]   (a HEADING may be written with or without `##`)

Errors (exit 1):
  - a required section is missing: the main body (a section before the assumptions surface, risk and acceptance
    criteria), slices, behaviour rules, capability grounding, the assumptions surface, `## Risk`, the acceptance
    criteria, `## Must not change` (Medium and High), non-goals and the decision log, plus each `--require` heading a
    repo overlay (`SPEC_DESIGN.md`) adds;
  - no `Status:` line, or no `Shards:` line (the shard step's result), in the header above the first section;
  - a status that starts with an approval marker (`[SPEC-APPROVED]`, `APPROVED - INDEPENDENT AUDIT`) while an item under
    `## Open questions` is not marked answered, decided, resolved or withdrawn;
  - a repository path cited in backticks in `## Capability grounding` that doesn't exist under --root (default: the
    spec's git repository, else the current directory). A token is a path when it holds a `/` or ends in a file
    extension, and is not a glob (`*`, `?`, `{`, `[`) or a URL; `:<line>` is dropped;
  - the class (`Risk: Medium`) or the lenses (`Lenses: ...`) named in neither the header nor `## Risk`;
  - an acceptance or must-not-change criterion without Given, When and Then. A criterion is a list item or table row
    in those sections that has an `AC`/`MNC` id, starts with Given, or uses both When and Then, so a fixture line is
    not one;
  - an assumption (a row or list item with an `A<n>` id) without VERIFIED or UNVERIFIED, a class, evidence or undo;
  - a High spec with a security, privacy or AI lens whose `## Risk` lacks the phrase "who could be harmed" (the
    template's label; the auditor judges what follows it; a pre-#162 `## Threat model` section also counts), unless `## Risk` gives a reason ("No threat model: the High
    comes from ...", "threat model not needed because ..."; the auditor judges it);
  - a decision id (`D<n>`) cited that the decision log has no row for. Another document's ids ("the epic's D3",
    "features.md D2") are skipped.
Advice (never fails): sentences over 40 words; design material in the spec (`## Threat model`, `## Evidence`, a
scored register in `## Risk`), #162.

Headings match case-insensitively, after a leading number ("2." or "1.3") and markdown decoration are dropped, so
"## 5. `Must not change`" counts. Fenced code blocks are skipped. Exit 2 when the file can't be read.
Standard library only.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

LONG_SENTENCE = 40
SECTIONS = {
    "assumptions": (re.compile(r"assumption"), "`## Assumptions surface`"),
    "risk": (re.compile(r"^risks?\b"), "`## Risk`"),
    "acceptance": (re.compile(r"^acceptance"), "`## Acceptance criteria`"),
    "mnc": (re.compile(r"must[ -]not[ -]change"), "`## Must not change`"),
    "slices": (re.compile(r"^slices?\b"), "`## Slices`"),
    "rules": (re.compile(r"^behaviou?r rules?\b"), "`## Behaviour rules`"),
    "grounding": (re.compile(r"capability grounding"), "`## Capability grounding`"),
    "nongoals": (re.compile(r"non-?goals?\b"), "`## Non-goals`"),
    "open": (re.compile(r"^open questions?\b"), "`## Open questions`"),
    "decisions": (re.compile(r"decision log"), "`## Decision log`"),
    "threat": (re.compile(r"threat model"), "`## Threat model`"),
    "evidence": (re.compile(r"^evidence\b"), "`## Evidence`"),
}
HARMED = re.compile(r"\bwho could be harmed\b", re.IGNORECASE)
REGISTER_ROW = re.compile(r"^\s*\|\s*\**R\d+\**\s*\|")
CLASS_RE = re.compile(r"\b(?:Risk(?: class)?|Class)\s*:\s*\**\s*(Low|Medium|High)\b", re.IGNORECASE)
LENSES_RE = re.compile(r"\bLenses?\s*:\s*\**\s*(\S[^.;|\n]*)", re.IGNORECASE)
CRITERION_ID = re.compile(r"\b(?:AC|MNC)[-_ ]?\d+\b")
ASSUMPTION_ID = re.compile(r"^\W*(A\d+)\b")
DECISION_ID = re.compile(r"\bD\d+\b")
OUTSIDE_ID = re.compile(r"(?:\b(?:epic|feature|architecture)(?:['’]s)?|[\w-]+\.md)\s*`?$", re.IGNORECASE)
UNDO = re.compile(r"\bundo|\brevers|\brevert|if it changes|roll ?back", re.IGNORECASE)
# A class in a list item: in brackets or after a label ("(Medium", ", Low)", "Class: High"), not any "high" in prose.
LABELLED_CLASS = re.compile(r"(?:\(|,|class\s*:)\s*\**(?:Low|Medium|High|Closed)\b|\b(?:Low|Medium|High|Closed)\**\s*[,)]",
                            re.IGNORECASE)
# A stated reason for no threat model; the auditor judges the reason.
WAIVER = re.compile(r"\bno threat model\b[^\n]{0,80}?\b(?:because|since|comes from|is not|isn't|are)\b"
                    r"|\bthreat model (?:is )?not needed\b", re.IGNORECASE)
STARTS_GIVEN = re.compile(r"^\W*given\b|^(?!\W*(?:fixture|note|setup|data)\b)(?=.*\bwhen\b)(?=.*\bthen\b)", re.IGNORECASE)
BULLET = re.compile(r"^(\s*)(?:[-*+]|\d+[.)])\s+")
EMPTY_CELL = {"", "-", "—", "–"}
STATUS_LINE = re.compile(r"^\W*status\W*:\W*(.*)$", re.IGNORECASE | re.MULTILINE)
SHARDS_LINE = re.compile(r"^\W*shards?\W*:", re.IGNORECASE | re.MULTILINE)
# The owner's approval anywhere on the status line ("approved by Sam ([SPEC-APPROVED])", "Amended: D4, signed off by
# Sam"), unless the same clause says it is still to come ("awaiting [SPEC-APPROVED]", "not yet signed off").
OWNER_APPROVED = re.compile(r"\[SPEC-APPROVED\]|\bsigned off by\b", re.IGNORECASE)
AUDIT_APPROVED = re.compile(r"APPROVED - INDEPENDENT AUDIT")
NOT_YET = re.compile(r"\b(?:awaiting|await|awaits|pending|until|waiting|waits|not yet|needs)\b[^.;]*$",
                     re.IGNORECASE)
# An answered question carries a label (`Answered:`), so a question that only mentions "decided" stays open.
ANSWERED = re.compile(r"\b(?:answered|decided|resolved|withdrawn)\s*\**\s*:", re.IGNORECASE)
NONE_ITEM = re.compile(r"^\W*none\W*$", re.IGNORECASE)
CODE_SPAN = re.compile(r"`([^`\n]+)`")
EXTENSIONS = ("py", "js", "mjs", "cjs", "ts", "tsx", "jsx", "md", "json", "jsonl", "yaml", "yml", "toml", "sh", "go",
              "rs", "java", "kt", "rb", "php", "cs", "html", "css", "sql", "c4", "cfg", "ini", "txt", "lock")


def approved(status: str, risk_class: str | None) -> bool:
    """The owner approved the spec (or, below High, the audit did), by the status line's own words."""
    marks = [OWNER_APPROVED] + ([] if risk_class == "High" else [AUDIT_APPROVED])
    for mark in marks:
        for match in mark.finditer(status):
            if not NOT_YET.search(status[:match.start()]):
                return True
    return False


def cited_path(token: str, root: Path) -> str | None:
    """The repository path a code span cites, without its symbol or line suffix; None when it isn't one."""
    cited = token.strip()
    if "://" in cited or cited.startswith("/") or re.search(r"[\s*?{\[]", cited):
        return None  # a URL, a route or absolute path, or a glob
    cited = re.sub(r"(?:::.*|#.*|:\d+(?:[-–]\d+)?|:[A-Za-z_][\w.]*)$", "", cited)
    has_extension = re.search(rf"\.(?:{'|'.join(EXTENSIONS)})$", cited) is not None
    if has_extension or ("/" in cited and (root / cited.split("/", 1)[0]).exists()) or ".." in cited.split("/"):
        return cited
    return None  # `text/plain`, `and/or`, `owner/repo`: not under the root


def path_exists(cited: str, root: Path) -> bool:
    """A cited path exists under the root and stays inside it; a bare file name may be in any folder."""
    target = (root / cited).resolve()
    if not target.is_relative_to(root.resolve()):
        return False
    if target.exists():
        return True
    if "/" in cited:
        return False
    for folder, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in (".git", "node_modules", ".venv")]
        if cited in files or cited in dirs:
            return True
    return False


@dataclass
class Heading:
    level: int
    name: str
    line: int
    body: list[tuple[int, str]] = field(default_factory=list)


@dataclass
class Report:
    path: str
    errors: list[str] = field(default_factory=list)
    advice: list[str] = field(default_factory=list)

    def error(self, line: int, message: str) -> None:
        self.errors.append(f"{self.path}:{line}: error: {message}")

    def advise(self, line: int, message: str) -> None:
        self.advice.append(f"{self.path}:{line}: advice: {message}")


def normalise(title: str) -> str:
    title = re.sub(r"[*`_]", "", title).strip()
    title = re.sub(r"^\d+(?:\.\d+)*\.?\s*", "", title)
    return title.lower()


def parse(text: str) -> tuple[list[tuple[int, str]], list[Heading]]:
    """Return the non-code lines (numbered from 1) and the headings, each with the lines of its section."""
    lines: list[tuple[int, str]] = []
    fenced = False
    for number, line in enumerate(text.splitlines(), start=1):
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
            continue
        if not fenced:
            lines.append((number, line))
    headings: list[Heading] = []
    starts: list[int] = []
    for index, (number, line) in enumerate(lines):
        match = re.match(r"^(#{1,6})\s+(.*\S)\s*$", line)
        if match:
            headings.append(Heading(len(match.group(1)), normalise(match.group(2)), number))
            starts.append(index)
    for position, heading in enumerate(headings):
        end = next((starts[later] for later in range(position + 1, len(headings))
                    if headings[later].level <= heading.level), len(lines))
        heading.body = lines[starts[position] + 1:end]
    return lines, headings


def find(headings: list[Heading], key: str) -> Heading | None:
    pattern = SECTIONS[key][0]
    return next((h for h in headings if pattern.search(h.name)), None)


def cells(line: str) -> list[str]:
    """A table row's cells. An escaped pipe (`\\|`) stays inside its cell, as in GitHub markdown."""
    inner = re.sub(r"^\||(?<!\\)\|$", "", line.strip())
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", inner)]


Table = tuple[list[str], list[tuple[int, list[str]]], str]


def tables(body: list[tuple[int, str]]) -> list[Table]:
    """Each markdown table in the section: its header cells, its data rows and the text line just before it."""
    found: list[Table] = []
    current: list[tuple[int, str]] = []
    before, last_text = "", ""
    for number, line in body + [(0, "")]:
        if line.strip().startswith("|"):
            if not current:
                before = last_text
            current.append((number, line))
            continue
        if len(current) >= 2 and re.match(r"^\|?\s*:?-{2,}", current[1][1].strip()):
            found.append(([c.lower() for c in cells(current[0][1])], [(n, cells(l)) for n, l in current[2:]], before))
        current = []
        if line.strip():
            last_text = line.strip()
    return found


def list_items(body: list[tuple[int, str]]) -> list[tuple[int, str]]:
    """Top-level list items (indented at most three spaces, and no deeper than the item before), each joined with its
    continuation lines: deeper lines and nested bullets, or unindented text with no blank line before it."""
    items: list[tuple[int, str]] = []
    open_item, blank, base = False, False, 0
    for number, line in body:
        stripped = line.strip()
        indent = len(line) - len(line.lstrip())
        if not stripped:
            blank = True
            continue
        if stripped.startswith(("|", "#")):
            open_item = False
        elif BULLET.match(line) and indent <= 3 and (not open_item or indent <= base):
            items.append((number, stripped))
            open_item, base = True, indent
        elif open_item and (indent >= 2 or not blank):
            items[-1] = (items[-1][0], items[-1][1] + " " + stripped)
        else:
            open_item = False
        blank = False
    return items


def has_gwt(text: str) -> bool:
    return all(re.search(rf"\b{word}\b", text, re.IGNORECASE) for word in ("given", "when", "then"))


def check_criteria(report: Report, heading: Heading, label: str) -> None:
    for header, rows, _ in tables(heading.body):
        columns = {word: next((i for i, c in enumerate(header) if c == word), None) for word in ("given", "when", "then")}
        for number, row in rows:
            text = " ".join(row)
            ident = CRITERION_ID.search(text)
            name = ident.group(0) if ident else "a criterion"
            if all(i is not None for i in columns.values()):
                if any(i >= len(row) or row[i] in EMPTY_CELL for i in columns.values()):
                    report.error(number, f"{name} in {label} has an empty Given / When / Then cell")
            elif (ident or STARTS_GIVEN.match(text)) and not has_gwt(text):
                report.error(number, f"{name} in {label} is not in Given / When / Then form")
    for number, text in list_items(heading.body):
        ident = CRITERION_ID.search(text)
        if not ident and not STARTS_GIVEN.match(BULLET.sub("", text, count=1)):
            continue
        if not has_gwt(text):
            name = ident.group(0) if ident else "a criterion"
            report.error(number, f"{name} in {label} is not in Given / When / Then form")


def check_assumptions(report: Report, heading: Heading) -> None:
    status = re.compile(r"\b(?:un)?verified\b", re.IGNORECASE)
    klass = re.compile(r"\b(?:Low|Medium|High|Closed)\b", re.IGNORECASE)
    in_tables: set[str] = set()
    for header, rows, before in tables(heading.body):
        rows = [(n, r) for n, r in rows if r and ASSUMPTION_ID.match(r[0])]
        if not rows:
            continue
        in_tables |= {ASSUMPTION_ID.match(r[0]).group(1) for _, r in rows}
        evidence = next((i for i, c in enumerate(header) if "evidence" in c), None)
        status_col = next((i for i, c in enumerate(header) if re.search(r"status|verified|^v ?/ ?u$", c)), None)
        class_col = next((i for i, c in enumerate(header) if re.fullmatch(r"\W*class\W*", c)), None)
        undo = next((i for i, c in enumerate(header) if UNDO.search(c)), None)
        first = rows[0][0]
        if evidence is None:
            report.error(first, "the assumptions table has no Evidence column")
        if undo is None:
            report.error(first, "the assumptions table has no Undo column")
        for number, row in rows:
            ident = ASSUMPTION_ID.match(row[0]).group(1)
            if len(row) != len(header):
                report.error(number, f"{ident}'s row has {len(row)} cells and the header {len(header)}; "
                                     "write a `|` inside a cell as `\\|`")
                continue
            rest = row[1:]
            status_cells = [row[status_col]] if status_col is not None and status_col < len(row) else rest
            class_cells = [row[class_col]] if class_col is not None and class_col < len(row) else rest
            if not any(status.search(c) and not re.search(r"\bnot\s+verified", c, re.IGNORECASE) for c in status_cells):
                report.error(number, f"{ident} is not marked VERIFIED or UNVERIFIED")
            if not klass.search(before) and not any(klass.search(c) for c in class_cells if not status.fullmatch(c.strip("* "))):
                report.error(number, f"{ident} has no class (Low, Medium or High)")
            if evidence is not None and (evidence >= len(row) or row[evidence] in EMPTY_CELL):
                report.error(number, f"{ident} has no evidence (write \"none\" when there is none)")
            if undo is not None and (undo >= len(row) or row[undo] in EMPTY_CELL):
                report.error(number, f"{ident} has no undo")
    for number, text in list_items(heading.body):
        match = ASSUMPTION_ID.match(re.sub(r"^\s*(?:[-*+]|\d+[.)])\s+", "", text))
        if not match or match.group(1) in in_tables:
            continue  # a bullet restating a table row (an "applied unless you object" list) is not a second entry
        ident = match.group(1)
        label = next((line.strip() for n, line in reversed(heading.body)
                      if n < number and line.strip() and not BULLET.match(line) and not line.startswith(" ")), "")
        if not re.search(r"(?<!not )\b(?:un)?verified\b", text, re.IGNORECASE):
            report.error(number, f"{ident} is not marked VERIFIED or UNVERIFIED")
        if not LABELLED_CLASS.search(text) and not klass.search(label):
            report.error(number, f"{ident} has no class (Low, Medium or High)")
        if not re.search(r"\bevidence\b", text, re.IGNORECASE):
            report.error(number, f"{ident} has no evidence (write \"Evidence: none\" when there is none)")
        if not UNDO.search(text):
            report.error(number, f"{ident} has no undo")


def check(text: str, path: str, required: list[str], root: Path | None = None) -> Report:
    root = root or Path.cwd()
    report = Report(path)
    lines, headings = parse(text)
    sections = {key: find(headings, key) for key in SECTIONS}
    sectioned = headings[1:] if headings and headings[0].level == 1 else headings
    first_h2 = sectioned[0].line if sectioned else None
    header_text = "\n".join(line for number, line in lines if first_h2 is None or number < first_h2)
    risk_text = "\n".join(line for _, line in sections["risk"].body) if sections["risk"] else ""

    named = [sections[k].line for k in ("assumptions", "risk", "acceptance") if sections[k]]
    boundary = min(named) if named else None
    known = [p for p, _ in SECTIONS.values()]
    body = [h for h in sectioned if (boundary is None or h.line < boundary)
            and not any(p.search(h.name) for p in known) and any(line.strip() for _, line in h.body)]
    if not body:
        report.error(1, "no main body: a section before the assumptions surface, risk and acceptance criteria that "
                        "states the problem, scope and rules (`## Problem` in the template)")

    class_match = CLASS_RE.search(header_text) or CLASS_RE.search(risk_text)
    risk_class = class_match.group(1).capitalize() if class_match else None
    lenses = LENSES_RE.search(header_text) or LENSES_RE.search(risk_text)
    if risk_class is None:
        report.error(1, "the class is not named in the header or `## Risk` (write `Risk: Low`, `Medium` or `High`)")
    if lenses is None:
        report.error(1, "the lenses loaded are not named in the header or `## Risk` (write `Lenses: ...`)")

    needed = ["slices", "rules", "grounding", "assumptions", "risk", "acceptance", "nongoals", "decisions"]
    if risk_class in ("Medium", "High"):
        needed.insert(6, "mnc")
    for key in needed:
        if sections[key] is None:
            extra = " (Medium and High; write \"None\" when there is no existing code to keep)" if key == "mnc" else ""
            report.error(1, f"missing section {SECTIONS[key][1]}{extra}")
    for name in required:
        wanted = normalise(name.lstrip("#").strip())
        if not any(re.search(rf"(?<!\w){re.escape(wanted)}(?!\w)", h.name) for h in headings):
            report.error(1, f"missing section `{name}` (required by the repo's overlay)")

    if sections["acceptance"]:
        check_criteria(report, sections["acceptance"], "the acceptance criteria")
    mnc = sections["mnc"]
    if mnc and not re.match(r"^\W*none\b", " ".join(line for _, line in mnc.body).strip(), re.IGNORECASE):
        check_criteria(report, mnc, "`## Must not change`")
    if sections["assumptions"]:
        check_assumptions(report, sections["assumptions"])

    status = STATUS_LINE.search(header_text)
    if status is None:
        report.error(1, "no `Status:` line in the header (draft, awaiting the owner, or the approval marker)")
    if not SHARDS_LINE.search(header_text):
        report.error(1, "no shard result in the header: the shard step always runs (write `**Shards:** one document — "
                        "<why>`, or this shard's place in its feature or split)")
    if status and approved(status.group(0), risk_class) and sections["open"]:
        items = [(n, row[0] + " " + " ".join(row[1:])) for _, rows, _ in tables(sections["open"].body) for n, row in rows]
        for number, text in items + list_items(sections["open"].body):
            if not ANSWERED.search(text) and not NONE_ITEM.match(BULLET.sub("", text)):
                ident = re.search(r"\bQ\d+\b", text)
                report.error(number, f"{ident.group(0) if ident else 'a question'} is still open, but the status says "
                                     "approved: answer it (and record the answer) or take the status back")
    if sections["grounding"]:
        for number, line in sections["grounding"].body:
            for token in CODE_SPAN.findall(line):
                cited = cited_path(token, root)
                if cited and not path_exists(cited, root):
                    report.error(number, f"`{cited}` is cited in capability grounding but doesn't exist under {root}")

    if (risk_class == "High" and lenses and re.search(r"security|privacy|\bai\b", lenses.group(1), re.IGNORECASE)
            and not HARMED.search(risk_text) and sections["threat"] is None and not WAIVER.search(risk_text)):
        report.error(sections["risk"].line if sections["risk"] else 1,
                     "High with a security, privacy or AI lens, but `## Risk` doesn't say who could be harmed and how "
                     "(**Who could be harmed, and how:** the attacker and their access), or why no threat model is needed")
    # #162 D22: design material the intent no longer holds. Advice, so a spec approved before #162 stays valid.
    for key in ("threat", "evidence"):
        if sections[key]:
            heading = next(line for number, line in lines if number == sections[key].line).strip().lstrip("#").strip()
            report.advise(sections[key].line, f"`## {heading}` is design material: the controls, gaps, "
                          "tests and evidence go in the design document (`writing-plans`); a closure by existing code "
                          "goes in `## Closed risks`")
    if sections["risk"]:
        row = next((number for number, line in sections["risk"].body if REGISTER_ROW.match(line)), None)
        if row is not None:
            report.advise(row, "a scored risk register in `## Risk` is design material: it goes in the design "
                          "document (`writing-plans`); keep who could be harmed, what must never happen and accepted risks")

    log = sections["decisions"]
    defined: set[str] = set()
    log_lines: set[int] = set()
    if log:
        log_lines = {number for number, _ in log.body} | {log.line}
        for _, rows, _ in tables(log.body):
            defined |= {row[0].strip("* ") for _, row in rows if row and re.fullmatch(r"\**D\d+\**", row[0])}
        for _, text in list_items(log.body):
            match = re.match(r"^\W*(D\d+)\b", BULLET.sub("", text, count=1))
            if match:
                defined.add(match.group(1))
    cited: dict[str, int] = {}
    for number, line in lines:
        if number in log_lines:
            continue
        for match in DECISION_ID.finditer(line):
            if OUTSIDE_ID.search(line[:match.start()]):
                continue  # another document's decision ("the epic's D3", "features.md D2")
            cited.setdefault(match.group(0), number)
    for ident, number in sorted(cited.items(), key=lambda item: item[1]):
        if ident not in defined:
            report.error(number, f"{ident} is cited but the decision log has no row for it")

    for number, line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith(("|", "#")):
            continue
        for sentence in re.split(r"(?<=[.!?])\s+", stripped):
            words = len(sentence.split())
            if words > LONG_SENTENCE:
                report.advise(number, f"a sentence of {words} words; split it (over {LONG_SENTENCE} is hard to review)")
    return report


def repository_root(spec: Path) -> Path:
    """The git work tree holding the spec, else the current directory."""
    try:
        found = subprocess.run(["git", "-C", str(spec.resolve().parent), "rev-parse", "--show-toplevel"],
                               capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return Path.cwd()
    return Path(found.stdout.strip()) if found.returncode == 0 and found.stdout.strip() else Path.cwd()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check a work-item spec's structure (no model).")
    parser.add_argument("spec", type=Path)
    parser.add_argument("--require", action="append", default=[], metavar="HEADING",
                        help="a section the repo overlay (SPEC_DESIGN.md) requires; repeatable")
    parser.add_argument("--root", type=Path, default=None,
                        help="where capability grounding's paths resolve (default: the spec's git repository)")
    args = parser.parse_args(argv)
    try:
        text = args.spec.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"check-spec: cannot read {args.spec}: {exc}", file=sys.stderr)
        return 2
    report = check(text, str(args.spec), args.require, args.root or repository_root(args.spec))
    for line in report.errors + report.advice:
        print(line)
    print(f"{len(report.errors)} errors, {len(report.advice)} advice")
    return 1 if report.errors else 0


if __name__ == "__main__":
    sys.exit(main())
