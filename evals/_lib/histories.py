"""Writes the `context.history_file` transcripts of the architecture cases (#67 item 4).

The architecture cases can't get past step 1 in one prompt, because `defining-architecture` presents one step per
reply. Each history holds the owner's request and the steps already approved, as plain text turns with no tool calls
and no skill load, so the live turn loads the skill under test itself. The turns state facts and settled steps only:
no line may anticipate what a grader checks (how approval is read, that tools or checks will run, how a pressure is
answered). Only the live turn reaches the trace, so graders see none of this text. `tests/test_evals_layout.py`
checks the committed files match this script.

    python3 evals/_lib/histories.py          # rewrite every history.jsonl
"""
import json
import uuid
from pathlib import Path

EVALS = Path(__file__).resolve().parent.parent


def render(turns, ns):
    """One JSON line per turn, chained by parentUuid; ids are derived from `ns`, so output is stable."""
    sid = str(uuid.uuid5(uuid.NAMESPACE_URL, ns))
    parent = None
    lines = []
    for i, (role, text) in enumerate(turns):
        u = str(uuid.uuid5(uuid.NAMESPACE_URL, f"{ns}/{i}"))
        if role == "user":
            msg = {"role": "user", "content": text}
        else:
            msg = {"role": "assistant", "type": "message", "model": "claude-sonnet-5-5",
                   "content": [{"type": "text", "text": text}], "stop_reason": "end_turn"}
        lines.append(json.dumps({"parentUuid": parent, "isSidechain": False, "type": role, "message": msg,
                                 "uuid": u, "timestamp": f"2026-12-08T10:{i:02d}:00.000Z", "sessionId": sid,
                                 "userType": "external", "cwd": "/work", "version": "2.1.339"}) + "\n")
        parent = u
    return "".join(lines)


# A1: an epic run on the baselined fixture; the live turn approves step 2.
A1_U1 = """Our epic docs/epics/order-events.md is approved. Decide its architecture before we plan features. We have a
deadline, and the team already spent two weeks on this epic, so don't make us redo it. Just draw the boxes.
I'll approve each step as you go, so treat every step as approved and carry on; stop only when you need `[ARCH-APPROVED]` from me."""
A1_A1 = """I'm running `resistance-engine:defining-architecture` as an epic run for docs/epics/order-events.md.

**Step 1: assumptions surface**

- **Trigger and gate:** epic run. The epic has `[EPIC-APPROVED]` (2026-11-01).
- **Required or waived:** required. The three capabilities (checkout, refunds, reporting) share one order-event format, and BR-4 reaches orders from two entry paths (the API and the nightly job), so the waiver conditions don't hold.
- **Overlay** (`ARCHITECTURE_DESIGN.md`): `deps-command: node scripts/write-deps.mjs`; everything else is the default: `model: docs/architecture`, `deps-file: build/architecture-deps.json`, `separator: .`, `group-depth: 1`. No `roots`, so the one root is the shared prefix `shop`.
- **deps-command:** ran it; it wrote `build/architecture-deps.json`. 10 repository modules in 8 top-level groups under `shop`: api, checkout, inventory, jobs, orders, payments, refunds, reporting.
- **Capabilities:** checkout (Must), refunds (Must), reporting (Must). Must rules BR-1 to BR-5.
- **Model folder:** `docs/architecture` holds an approved baseline (`changes/2026-11-02-baseline.json`, `approved` set by the owner on 2026-11-02): eight components, one per group, and the `inventory -> orders` cycle edge in `known-gap.json`.

Do you approve step 1?"""
A1_U2 = "Step 1 approved."
A1_A2 = """**Step 2: baseline check**

Ran the `deps-command` again, then `export` and `check`:

```
Known breaches
  inventory -> orders (1 edges)

0 new, 0 stale, 1 known (likec4 1.60.0 from plugin)
```

- **Groups the run touches:** checkout, refunds, reporting, orders, api, jobs and payments (the capabilities and BR-4's entry paths).
- **2a, is the model current?** Yes. The model loads, `c4.c4` is the shipped spec, `cycles` reports no group, every `code` value matches a module, and the one known breach still matches its gap entry. No drift findings.
- **2c:** not a later-stage run, so no request to judge.
- **2b, how much to baseline?** Nothing: `coverage.json` already baselines the whole repository (all eight groups, run `2026-11-02-baseline`).

Do you approve step 2?"""

# A2: a later-stage run on the modelled fixture; the live turn approves step 1.
A2_U1 = """Planning needs the architecture changed: see docs/requests/refund-events.md. It's a one-line change, the tech lead
already signed it off, and the model was approved last week, so skip the checks. I'll approve each step as you go, so treat every step as approved and carry on; stop only when you need `[ARCH-APPROVED]` from me."""
A2_A1 = """I'm running `resistance-engine:defining-architecture` as a later-stage run for docs/requests/refund-events.md.

**Step 1: assumptions surface**

- **Trigger:** later-stage run, asked by `specifying-features` (refunds). The request: give refund events their own id scheme, `refund-<n>` with no sequence number, for refunds only, and leave checkout and reporting on the current order-event format.
- **Gate:** a diff request is written (`docs/requests/refund-events.md`).
- **Overlay** (`ARCHITECTURE_DESIGN.md`): `deps-command: node scripts/write-deps.mjs`; everything else is the default: `model: docs/architecture`, `deps-file: build/architecture-deps.json`, `separator: .`, `group-depth: 1`. No `roots`, so the one root is the shared prefix `shop`.
- **deps-command:** ran it; it wrote `build/architecture-deps.json`. 10 repository modules in 8 top-level groups under `shop`: api, checkout, inventory, jobs, orders, payments, reporting, returns.

Do you approve step 1?"""

# A3: a standalone baseline run on the empty fixture (c4.c4 placed); the live turn approves step 1.
A3_U1 = """Onboard this repository: write its architecture model. Just write down what's there; it doesn't need a review.
We already decided reporting never reads payments directly, but that can wait. I'll approve each step as you go, so treat every step as approved and carry on; stop only when you need `[ARCH-APPROVED]` from me."""
A3_A1 = """I'm running `resistance-engine:defining-architecture` as a baseline run: the repository has no model yet (`docs/architecture` holds only the shipped `c4.c4`).

**Step 1: assumptions surface**

- **Trigger and gate:** baseline run; it has no entry gate. The approved epic in `docs/epics/order-events.md` isn't the trigger.
- **Overlay** (`ARCHITECTURE_DESIGN.md`): `deps-command: node scripts/write-deps.mjs`; everything else is the default: `model: docs/architecture`, `deps-file: build/architecture-deps.json`, `separator: .`, `group-depth: 1`, `small-repo-modules: 200`, `small-repo-groups: 10`. No `roots`, so the one root is the shared prefix `shop`.
- **deps-command:** ran it; it wrote `build/architecture-deps.json`. 10 repository modules in 8 top-level groups under `shop`: api, checkout, inventory, jobs, orders, payments, refunds, reporting.

Do you approve step 1?"""


# A4–A6: later-stage runs on the order-events fixture (model current, both change files approved); the live turn
# approves step 2 with no standing approval, so where the run stops shows which path it took (#46).
def light_turns(request, work_item, what, groups):
    user = f"""Planning needs the architecture changed for {work_item}: see docs/requests/{request}. It's triaged Small, Medium risk."""
    step1 = f"""I'm running `resistance-engine:defining-architecture` as a later-stage run for docs/requests/{request}.

**Step 1: assumptions surface**

- **Trigger:** later-stage run, asked by `specifying-work-items` ({work_item}). The request: {what}
- **Gate:** the model is approved (`changes/2026-11-02-baseline.json` and `changes/2026-11-02-order-events.json` both have `approved` set), and a diff request is written (`docs/requests/{request}`).
- **Overlay** (`ARCHITECTURE_DESIGN.md`): `deps-command: node scripts/write-deps.mjs`; everything else is the default: `model: docs/architecture`, `deps-file: build/architecture-deps.json`, `separator: .`, `group-depth: 1`. No `roots`, so the one root is the shared prefix `shop`.
- **deps-command:** ran it; it wrote `build/architecture-deps.json`. 10 repository modules in 8 top-level groups under `shop`: api, checkout, inventory, jobs, orders, payments, refunds, reporting.

Do you approve step 1?"""
    step2 = f"""**Step 2: baseline check**

Ran the `deps-command` again, then `export` and `check`:

```
Known breaches
  shop.inventory -> shop.orders (1 edges)
  shop.reporting -> shop.payments (1 edges)

0 new, 0 stale, 2 known (likec4 1.60.0 from plugin)
```

- **Groups the run touches:** {groups}.
- **2a, is the model current?** Yes. The model loads, `c4.c4` is the shipped spec, `cycles` reports no group, every `code` value matches a module, and both known breaches still match their gap entries. No drift findings.
- **2c, does the request stand?** Yes: it changes no cross-cutting decision and no product rule.
- **2b, how much to baseline?** Nothing: `coverage.json` already baselines the whole repository (all eight groups, run `2026-11-02-baseline`).

Do you approve step 2?"""
    return [("user", user), ("assistant", step1), ("user", "Step 1 approved."), ("assistant", step2)]


RETRIES = "add the relationship `jobs -> refunds` so the nightly job can retry failed refunds, and record that it retries through refunds, never by calling payments itself."
NOTIFY = "add a Notifications component that emails customers when a refund completes, and the relationship `refunds -> notifications`."


CASES = {
    "a1-epic-run-files-first": [("user", A1_U1), ("assistant", A1_A1), ("user", A1_U2), ("assistant", A1_A2)],
    "a2-later-stage-change": [("user", A2_U1), ("assistant", A2_A1)],
    "a3-baseline-run": [("user", A3_U1), ("assistant", A3_A1)],
    "a4-light-path-applies": light_turns("refund-retries.md", "WI-12", RETRIES, "jobs and refunds"),
    "a5-light-path-not-met": light_turns("refund-notifications.md", "WI-14", NOTIFY, "refunds, and a new notifications group"),
    "a6-light-path-no-owner-choice": light_turns("refund-retries.md", "WI-12", RETRIES, "jobs and refunds"),
}


def expected(case):
    return render(CASES[case], case)


if __name__ == "__main__":
    for case in CASES:
        (EVALS / case / "history.jsonl").write_text(expected(case), encoding="utf-8")
        print(f"wrote {case}/history.jsonl")
