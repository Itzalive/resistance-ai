#!/usr/bin/env python3
"""Check a skill directory against the mechanical rules in writing-skills.

Usage: check-skill.py <skill-dir> [<skill-dir> ...] [--strict]

Errors (exit 1): rules a skill can't break and still load or be found as intended.
Warnings (exit 0, or 1 with --strict): limits and conventions that need a person's judgment.
Only the Python standard library is used, so it runs wherever the skill is installed.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

MAX_LINES = 500  # documented SKILL.md ceiling
MAX_BYTES = 20_000  # about 5,000 tokens: what compaction keeps of each skill
MAX_DESCRIPTION = 1024  # Agent Skills spec
MAX_LISTING = 1536  # Claude Code cuts description + when_to_use here
CONTENTS_AFTER = 100  # references longer than this need a contents list
NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
LINK = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")
FENCE = re.compile(r"^```.*?^```", re.DOTALL | re.MULTILINE)
INLINE_CODE = re.compile(r"`[^`\n]*`")
EMPHASIS = re.compile(r"\b(MUST|NEVER|ALWAYS|CRITICAL|MANDATORY|IMPORTANT)\b")
KNOWN_FIELDS = {
    "name", "description", "when_to_use", "argument-hint", "arguments",
    "disable-model-invocation", "user-invocable", "allowed-tools", "disallowed-tools",
    "model", "effort", "context", "agent", "background", "hooks", "paths", "shell",
    "metadata", "license", "compatibility",
}
TRUE = {"true", "yes", "on", "1"}


def frontmatter(text: str) -> dict[str, str] | None:
    """Top-level keys only; nested values (hooks, metadata) are kept as raw text."""
    match = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
    if not match:
        return None
    fields: dict[str, str] = {}
    key = None
    for line in match.group(1).splitlines():
        top = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if top:
            key = top.group(1)
            fields[key] = top.group(2).strip().strip("\"'")
        elif key and line.startswith((" ", "\t", "-")):
            fields[key] = (fields[key] + " " + line.strip()).strip()
    return fields


def local_links(text: str) -> list[str]:
    return [link for link in LINK.findall(FENCE.sub("", text)) if "://" not in link]


def check(skill_dir: Path) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    skill = skill_dir / "SKILL.md"
    if not skill.is_file():
        return [f"{skill_dir}: no SKILL.md"], []
    text = skill.read_text(encoding="utf-8")

    fields = frontmatter(text)
    if fields is None:
        errors.append("SKILL.md has no frontmatter opening on its first line")
        fields = {}
    for field in sorted(set(fields) - KNOWN_FIELDS):
        errors.append(f"unknown frontmatter field {field!r} (Claude Code ignores it silently)")
    name = fields.get("name", skill_dir.name)
    if not NAME.match(name) or len(name) > 64:
        errors.append(f"name {name!r}: use lowercase letters, numbers and hyphens, at most 64")
    if "name" in fields and name != skill_dir.name:
        errors.append(f"name {name!r} does not match the directory {skill_dir.name!r}")
    if name in {"anthropic", "claude"} or name.startswith(("anthropic-", "claude-")):
        errors.append(f"name {name!r} uses a reserved word")
    description = fields.get("description", "")
    if not description:
        errors.append("no description: Claude decides whether to load the skill from it")
    elif len(description) > MAX_DESCRIPTION:
        errors.append(f"description is {len(description)} characters (limit {MAX_DESCRIPTION})")
    listing = len(description) + len(fields.get("when_to_use", ""))
    if listing > MAX_LISTING:
        errors.append(f"description + when_to_use is {listing} characters; the listing cuts at {MAX_LISTING}")
    if (fields.get("disable-model-invocation", "").lower() in TRUE
            and fields.get("user-invocable", "").lower() in {"false", "no", "off", "0"}):
        errors.append("disable-model-invocation: true with user-invocable: false leaves no way to run the skill")

    lines = len(text.splitlines())
    if lines >= MAX_LINES:
        errors.append(f"SKILL.md is {lines} lines (limit {MAX_LINES})")
    size = len(text.encode("utf-8"))
    if size > MAX_BYTES:
        warnings.append(f"SKILL.md is {size} bytes (~{size // 4} tokens); compaction keeps about the first 5,000 tokens")

    linked = set()
    for link in local_links(text):
        target = (skill_dir / link).resolve()
        if not target.exists():
            errors.append(f"SKILL.md links to missing {link}")
        linked.add(target)

    for path in sorted(skill_dir.rglob("*.md")):
        if path == skill:
            continue
        rel = path.relative_to(skill_dir)
        body = path.read_text(encoding="utf-8")
        nested = [link for link in local_links(body) if link.endswith(".md")]
        if nested:
            errors.append(f"{rel} links on to {nested}: keep references one level deep")
        if path.resolve() not in linked:
            warnings.append(f"{rel} is not linked from SKILL.md, so nothing tells Claude when to load it")
        head = "\n".join(body.splitlines()[:20]).lower()
        if len(body.splitlines()) > CONTENTS_AFTER and "contents" not in head:
            warnings.append(f"{rel} is over {CONTENTS_AFTER} lines with no contents list near the top")

    for path in [skill, *sorted(skill_dir.rglob("*.md"))]:
        prose = INLINE_CODE.sub("", FENCE.sub("", path.read_text(encoding="utf-8")))
        hits = EMPHASIS.findall(prose)
        if hits:
            warnings.append(f"{path.relative_to(skill_dir)}: {len(hits)} emphatic words ({', '.join(sorted(set(hits)))}); state the rule and its reason")
    return errors, list(dict.fromkeys(warnings))


def main(argv: list[str]) -> int:
    strict = "--strict" in argv
    dirs = [Path(arg) for arg in argv if arg != "--strict"]
    if not dirs:
        print(__doc__.strip().splitlines()[2], file=sys.stderr)
        return 2
    failed = False
    for skill_dir in dirs:
        errors, warnings = check(skill_dir)
        for message in errors:
            print(f"{skill_dir.name}: error: {message}")
        for message in warnings:
            print(f"{skill_dir.name}: warning: {message}")
        if errors or (strict and warnings):
            failed = True
        elif not warnings:
            print(f"{skill_dir.name}: ok")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
