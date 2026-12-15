#!/usr/bin/env python3
"""The relay's data blocks and reply checks (#132 D29, K15, A24).

`window.py group` and `window.py judge` print each agent call's data block ready-made: the call's JSON, wrapped in
`<untrusted-data-<nonce>>` and `</untrusted-data-<nonce>>`, with every `<` and `>` written as `\\u003c` and
`\\u003e`, so no tag can appear inside whoever wrote the string. A block is at most 150 KB (UTF-8, after escaping);
its fixed part (the existing groups for the grouper) at most 75 KB, filled in a fixed order until the next entry
wouldn't fit, the rest left out and counted. Texts are cut to their first 500 characters, at most 200 to a call.

Standard library only; imported by window.py, never run.
"""
from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass

import store

BLOCK_MAX = 150_000
FIXED_MAX = 75_000
TEXT_MAX = 500
EXCERPT_MAX = 300
SAMPLES = 5
GROUPER_TEXTS = 200        # K15
JUDGE_GROUPS = 100         # D25
JUDGE_RUN_MAX = 500        # D25
NEW = "new"                # a grouper reply's id for a group it starts (P5-A2)
UNGROUPED = "ungrouped"    # the fixed label of a one-text group from the reply's `ungrouped` list (D27)
REPLY_KEYS = frozenset({"groups", "ungrouped"})
GROUP_KEYS = frozenset({"id", "label", "texts"})


@dataclass
class Block:
    text: str            # the block, tags included, ready to paste
    sent: list[str]      # the text ids (grouper) or group ids (judge) it carries
    left_out: int        # entries of the fixed part that didn't fit


def escape(obj: object) -> str:
    """obj as JSON with `<` and `>` escaped; outside strings JSON has neither, so only strings change."""
    return json.dumps(obj, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e")


def block(nonce: str, data: object) -> str:
    return f"<untrusted-data-{nonce}>\n{escape(data)}\n</untrusted-data-{nonce}>"


def _size(obj: object) -> int:
    return len(escape(obj).encode("utf-8"))


def fixed_part(entries: list[dict], key: Callable[[dict], object]) -> tuple[list[dict], int]:
    """entries sorted by key, taken in that order until the next would take the list past FIXED_MAX bytes; the rest
    are left out and counted."""
    kept: list[dict] = []
    size = 2                                    # "[]"
    ordered = sorted(entries, key=key)
    for entry in ordered:
        grow = _size(entry) + (2 if kept else 0)   # ", " between entries
        if size + grow > FIXED_MAX:
            break
        kept.append(entry)
        size += grow
    return kept, len(ordered) - len(kept)


def _grouper_order(entry: dict) -> tuple:
    """The grouper's fixed order: by item count (most first), then group id; one-text `ungrouped` groups last."""
    return bool(entry["ungrouped"]), -entry["items"], entry["id"]


def grouper_blocks(nonce: str, texts: dict[str, str], existing: list[dict]) -> list[Block]:
    """The grouper's blocks: every block holds the same existing groups (`id`, `label`) and up to 200 of the texts,
    in id order, each cut to 500 characters, while the block stays at most BLOCK_MAX bytes."""
    groups, left_out = fixed_part([{"id": e["id"], "label": e["label"], "items": e["items"],
                                    "ungrouped": e["ungrouped"]} for e in existing], _grouper_order)
    groups = [{"id": g["id"], "label": g["label"]} for g in groups]
    empty = len(block(nonce, {"texts": [], "groups": groups}).encode("utf-8"))
    blocks: list[Block] = []
    entries: list[dict] = []
    size = empty
    for tid in sorted(texts):
        entry = {"id": tid, "text": texts[tid][:TEXT_MAX]}
        grow = _size(entry) + (2 if entries else 0)
        if entries and (len(entries) == GROUPER_TEXTS or size + grow > BLOCK_MAX):
            blocks.append(_grouper_block(nonce, entries, groups, left_out))
            entries, size, grow = [], empty, _size(entry)
        if size + grow > BLOCK_MAX:
            raise ValueError("a text can't fit in a block")   # unreachable with the caps above (3 KB a text at most)
        entries.append(entry)
        size += grow
    if entries:
        blocks.append(_grouper_block(nonce, entries, groups, left_out))
    return blocks


def _grouper_block(nonce: str, entries: list[dict], groups: list[dict], left_out: int) -> Block:
    return Block(block(nonce, {"texts": entries, "groups": groups}), [e["id"] for e in entries], left_out)


def check_grouper_reply(text: str, sent: list[str], existing_ids: set[str]) -> tuple[dict | None, str | None]:
    """The grouper's reply, checked: (the reply with unknown text ids dropped, None) or (None, the refusal).

    A reply is `{"groups": [{"id", "label", "texts"}], "ungrouped": [...]}` (P5-A2) and nothing else. A group's id is
    an existing group's, or anything else for a new group (`"new"`). Every label is at most 80 characters with no
    control characters (K15). Text ids it wasn't sent are dropped; ids it leaves out are the caller's `unsent`.
    The refusal names the rule broken, never a value from the reply."""
    try:
        data = json.loads(text)
    except ValueError:
        return None, "not JSON"
    if not isinstance(data, dict) or set(data) != REPLY_KEYS:
        return None, "not an object of groups and ungrouped"
    if not isinstance(data["groups"], list) or not _strings(data["ungrouped"]):
        return None, "groups or ungrouped is not a list"
    known = set(sent)
    groups = []
    for group in data["groups"]:
        if not isinstance(group, dict) or set(group) != GROUP_KEYS or not isinstance(group["id"], str) \
                or not isinstance(group["label"], str) or not _strings(group["texts"]):
            return None, "a group is not an object of id, label and texts"
        if not store.label_ok(group["label"]):
            return None, f"a label is over {store.LABEL_MAX} characters, empty or holds control characters"
        kept = [t for t in dict.fromkeys(group["texts"]) if t in known]
        if kept:
            gid = group["id"] if group["id"] in existing_ids else NEW
            groups.append({"id": gid, "label": group["label"], "texts": kept})
    ungrouped = [t for t in dict.fromkeys(data["ungrouped"]) if t in known]
    return {"groups": groups, "ungrouped": ungrouped}, None


def _strings(value: object) -> bool:
    return isinstance(value, list) and all(isinstance(v, str) for v in value)
