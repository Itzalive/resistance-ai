#!/usr/bin/env python3
"""The checks `record` makes on every string it writes from a reply (#132 K1, K2, K18, A16, A17, P2-A7).

The judge and the grouper read untrusted text, and a steered main session can add its own, so nothing they return
is written to the proposals branch, and pushed, until it passes these checks:

- K1: no free-prose field shares a run of 8 or more words with a text given to the agents, or copies a risky token
  from one (16 characters or longer, holding `/`, `\\`, `@`, `:` or `=`, or holding three or more digits). Paths in the
  default branch's tree and commit ids in the repository are exempt.
- K18: no free-prose field, group label, `target` segment or `owner` holds a secret-shaped token, whatever its source.
- K2: a `skill-feedback` draft holds only the lens, the kind, counts and neutral labels.
- A17: a rule draft has all five fields (rule, scope, verified by, provenance, owner).
- The structured fields match their `store` patterns, and body plus diff fit in 20 KB.

Pure functions, no git and no file writes. A problem names the field and the rule, never the text it found.
"""
from __future__ import annotations

import re
from pathlib import Path

import store

SPLIT = re.compile(r"[\s`'\"()\[\]{}<>]+")             # K1's word splitter (white space, backticks, quotes, brackets)
EDGE = ".,;:!?"                                         # stripped from both ends of every word and token before comparing
RUN_WORDS = 8                                           # K1, A24
COPY_LENGTH = 16                                        # K1: a copied token this long is refused
COPY_CHARS = frozenset("/\\@:=")                        # K1: a copied token holding one of these is refused
COPY_DIGITS = 3                                         # K1: a copied token holding this many digits is refused
SECRET_PREFIXES = ("sk-", "ghp_", "gho_", "ghs_", "github_pat_")
PREFIX = re.compile(r"(?<![A-Za-z0-9])(" + "|".join(re.escape(p) for p in SECRET_PREFIXES) + r")")
SLACK = re.compile(r"(?<![A-Za-z0-9])xox[abprs]-")
AWS = re.compile(r"AKIA[0-9A-Z]{16}")
PEM = "-----BEGIN"
LONG_RUN_MIN = 24                                       # K18, A24: measured by plan 1 task 1
LONG_RUN = re.compile(r"[A-Za-z0-9+/=_-]{%d,}" % LONG_RUN_MIN)
PIECES = re.compile(r"[a-z0-9]{1,12}(-[a-z0-9]{1,12})+(\.[a-z0-9]+)?")   # K18's file-name exemption (segments only)
FREE_PROSE = ("body", "diff", ("rule", "rule"), ("rule", "scope"), ("rule", "verified_by"), ("rule", "provenance"))
FEEDBACK_KEYS = store.FEEDBACK_KEYS
NEUTRAL = store.LABEL                                   # [a-z]+-[0-9]+ (P2-A7)
LENSES = Path(__file__).resolve().parents[2] / "assessing-risk" / "lenses"


def lens_names() -> frozenset[str]:
    """The lens names the plugin ships: one file per lens in assessing-risk's `lenses/` folder."""
    return frozenset(p.stem for p in LENSES.glob("*.md")) if LENSES.is_dir() else frozenset()


def tokens(text: str) -> list[str]:
    """Tokens split by SPLIT, each stripped of EDGE at both ends; empty ones dropped."""
    return [t for t in (raw.strip(EDGE) for raw in SPLIT.split(text)) if t]


def words(text: str) -> list[str]:
    """K1's words: the lowercased tokens."""
    return [t.lower() for t in tokens(text)]


def _runs(ws: list[str], n: int) -> set[tuple[str, ...]]:
    return {tuple(ws[i:i + n]) for i in range(len(ws) - n + 1)}


def shares_run(text: str, inputs: list[str], n: int = RUN_WORDS) -> bool:
    """Any n consecutive words of text appear consecutively in one input, compared case-insensitively (K1)."""
    mine = _runs(words(text), n)
    return bool(mine) and any(mine & _runs(words(i), n) for i in inputs)


def _risky(token: str) -> bool:
    return (len(token) >= COPY_LENGTH or any(c in COPY_CHARS for c in token)
            or sum(c.isdigit() for c in token) >= COPY_DIGITS)


def _exempt(token: str, tree: set[str], commits: set[str], allowed: tuple[str, ...] = ()) -> bool:
    return token in tree or token in allowed or token.lower() in commits


def copied_tokens(text: str, inputs: list[str], tree: set[str], commits: set[str]) -> bool:
    """A risky token of text that an input also holds, compared case-insensitively; tree paths and commits exempt."""
    theirs = {t for i in inputs for t in words(i) if _risky(t)}
    return any(t.lower() in theirs and not _exempt(t, tree, commits) for t in tokens(text))


def _secret_rule(token: str, long_run: bool = True) -> str | None:
    """The K18 rule a token breaks, or None."""
    if PREFIX.search(token):
        return "a secret prefix"
    if SLACK.search(token):
        return "a Slack token prefix"
    if AWS.search(token):
        return "an AWS key"
    if PEM in token:
        return "a -----BEGIN line"
    if long_run and any(re.search(r"[A-Za-z]", m) and re.search(r"[0-9]", m)
                        for m in LONG_RUN.findall(token)):
        return f"a run of {LONG_RUN_MIN} or more key characters"
    return None


def secret_tokens(text: str, tree: set[str], commits: set[str], allowed: tuple[str, ...] = ()) -> bool:
    """A secret-shaped token in text (K18). Exempt: tree paths, repository commits and the `allowed` values."""
    return any(not _exempt(t, tree, commits, allowed) and _secret_rule(t) for t in tokens(text))


def _in_tree(prefix: str, tree: set[str]) -> bool:
    return prefix in tree or any(p.startswith(prefix + "/") for p in tree)


def target_problems(target: object, tree: set[str]) -> list[str]:
    """store.target_ok, then K18 per segment; a segment not in the tree gets every rule, PIECES skip the long run."""
    if not store.target_ok(target):
        return ["target: outside its pattern"]
    segments = target.split("/")
    for i, segment in enumerate(segments):
        if _in_tree("/".join(segments[:i + 1]), tree):
            continue
        rule = _secret_rule(segment, long_run=PIECES.fullmatch(segment) is None)
        if rule:
            return [f"target: K18: a segment holds {rule}"]
    return []


def _text_problems(field: str, text: str, *, inputs: list[str], tree: set[str], commits: set[str],
                   allowed: tuple[str, ...] = ()) -> list[str]:
    """K1 and K18 on one free-prose string."""
    out = []
    if shares_run(text, inputs):
        out.append(f"{field}: K1: shares a run of {RUN_WORDS} words with an input text")
    if copied_tokens(text, inputs, tree, commits):
        out.append(f"{field}: K1: copies a token from an input text")
    if secret_tokens(text, tree, commits, allowed):
        out.append(f"{field}: K18: holds a secret-shaped token")
    return out


def _prose(d: dict, key: str | tuple[str, str]) -> tuple[str, object]:
    if isinstance(key, tuple):
        rule = d.get("rule")
        return ".".join(key), rule.get(key[1]) if isinstance(rule, dict) else None
    return key, d.get(key)


def _feedback_problems(d: dict) -> list[str]:
    """K2: a skill-feedback draft holds only the lens, the kind, counts and neutral labels."""
    out = [f"{f}: K2: a skill-feedback draft holds no {f}" for f in ("body", "diff", "rule") if d.get(f)]
    fb = d.get("feedback")
    if not (isinstance(fb, dict) and set(fb) == set(FEEDBACK_KEYS)):
        return out + ["feedback: K2: holds only lens, kind, counts and labels"]
    counts, labels = fb["counts"], fb["labels"]
    if fb["lens"] not in lens_names():
        out.append("feedback.lens: K2: not a lens name")
    if fb["kind"] not in store.KINDS:
        out.append("feedback.kind: K2: not a proposal kind")
    if not (isinstance(counts, dict) and all(isinstance(k, str) and store.WORD.fullmatch(k)
                                             and store._int(v) for k, v in counts.items())):
        out.append("feedback.counts: K2: names to whole numbers only")
    if not (isinstance(labels, list) and all(isinstance(x, str) and NEUTRAL.fullmatch(x) for x in labels)):
        out.append("feedback.labels: K2: neutral labels only")
    return out


def _rule_problems(d: dict) -> list[str]:
    """A17: a rule draft has rule, scope, verified by, provenance and owner."""
    rule = d.get("rule")
    if not isinstance(rule, dict):
        return ["rule: A17: a rule draft needs rule, scope, verified_by and provenance"]
    out = [f"rule: A17: missing {k}" for k in store.RULE_KEYS if not (isinstance(rule.get(k), str) and rule[k].strip())]
    out += [f"rule: unknown field {store.safe(str(k))}" for k in rule if k not in store.RULE_KEYS]
    out += [f"rule.{k}: over {store.TEXT_LIMIT} characters or holds control characters"
            for k in store.RULE_KEYS if isinstance(rule.get(k), str) and not store._clean(rule[k])]
    if d.get("owner") is None:
        out.append("owner: A17: a rule draft needs an owner")
    return out


def draft_problems(d: dict, *, inputs: list[str], tree: set[str], commits: set[str]) -> list[str]:
    """Every problem with one judge draft; empty when record may write it."""
    out = []
    kind = d.get("kind")
    if kind not in store.KINDS:
        out.append("kind: outside its pattern")
    target_out = target_problems(d.get("target"), tree)
    out += target_out
    allowed = (d["target"],) if not target_out else ()
    owner = d.get("owner")
    if owner is not None:
        if not (isinstance(owner, str) and store.OWNER.fullmatch(owner)):
            out.append("owner: outside its pattern")
        else:
            out += _text_problems("owner", owner, inputs=inputs, tree=tree, commits=commits)
    for key in FREE_PROSE:
        field, value = _prose(d, key)
        if value is None or value == "":
            continue
        if not isinstance(value, str):
            out.append(f"{field}: not text")
            continue
        out += _text_problems(field, value, inputs=inputs, tree=tree, commits=commits, allowed=allowed)
    body, diff = d.get("body") or "", d.get("diff") or ""
    if isinstance(body, str) and isinstance(diff, str) and len((body + diff).encode("utf-8")) > store.MAX_BYTES:
        out.append("body: body and diff over 20 KB")
    if kind == "rule":
        out += _rule_problems(d)
    if kind == "skill-feedback":
        out += _feedback_problems(d)
    elif d.get("feedback") is not None:
        out.append("feedback: K2: only a skill-feedback draft carries one")
    return out


def label_problems(label: object, *, inputs: list[str], tree: set[str], commits: set[str]) -> list[str]:
    """Every problem with one grouper label. `inputs` are the texts and block questions, never the labels themselves."""
    if not (isinstance(label, str) and store._label_ok(label)):
        return [f"label: over {store.LABEL_MAX} characters or holds control characters"]
    return _text_problems("label", label, inputs=inputs, tree=tree, commits=commits)
