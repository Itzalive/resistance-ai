# Shards

Loaded at step 3 for every work item, and applied at step 8. The shard step always runs: its result goes in the
spec header's `**Shards:**` line, and `check-spec.py` fails a spec without it.

## Shard of a feature

A work item is a **shard of a feature** when an approved feature design names it in its
shard map. Find this from the work item (it names its feature) or from the caller.

| The work item… | Then |
|---|---|
| names a feature whose design has `[FEATURE-APPROVED]` and lists it | It is a shard. The rules below apply. |
| names a feature (a row on a feature map, or its epic took the one-feature path: `[EPIC-APPROVED]`, no feature map, and the item belongs to that epic) with no approved design, or a design that does not list it | Stop. Go to `specifying-features`. |
| names no feature | It is not a shard. |

**For a shard:**

- **Read first:** its entry in the feature design's shard map (its `AC-F`s, its place in
  the order, any shard 0 decision that applies to it, the High shard's interface contract), the feature's answered
  questions, and the architecture model: the elements the shard touches, their allowed
  relationships, and the cross-cutting decisions that bind them (the decisions with
  `obligations` whose `binds` or `owner` names them) and the principles (decisions with
  `obligations`, empty `binds` and no `owner`).
- **`## Assumptions surface`** names those elements and says, for each new dependency the
  shard needs, whether the model allows it.
- **Do not re-decide** architecture, the shard's scope, the High shard's contract or an answered question. The spec
  stays inside the shard's `AC-F`s.
- **A needed model change** (a dependency the model does not allow, a changed decision)
  stops the spec. Write a diff request (what to change and why), hand it to
  `defining-architecture`, and resume after `[ARCH-APPROVED]`.
- **A needed change to the shard map or to another shard** goes to `specifying-features`
  as a reshard.

**Not a shard, but the repository has an architecture model:** `## Assumptions surface`
still names the elements the work item touches, and a dependency the model does not allow
goes to `defining-architecture` the same way.

A repository has an architecture model when its model folder (`docs/architecture` unless
the overlay `ARCHITECTURE_DESIGN.md` names another) holds a `.c4` file other than `c4.c4`.
With no model, skip only the model parts of this section (reading the model, naming
elements, checking dependencies against it); the shard table and the other shard rules
still apply.

## Shard triggers

Split the work item when any of these holds:

- It touches two or more independent subsystems.
- It combines a behaviour change with a structural refactor. Refactors are isolated: a spec that mixes the two is
  rejected.
- A part of it can't be reviewed, tested or reverted on its own.
- **Size:** More than about eight decisions, or more than one design document expected.
- **Mixed risk:** one part is High and the rest isn't. Then the High part is its own shard, goes first, and owns the interface contract the others respect: what crosses between the parts (untrusted text, a shared format, a permission) and the rule each crossing keeps. It is where the owner's design attention earns most, and where risk that spans the parts is caught.

**For a shard of a feature**, a fired trigger is a reshard: stop and take the split to `specifying-features`. Do not
create work items here.

**Otherwise:** stop, present the split (the pieces, their order and why, and which is the High shard) to the owner,
and on approval create a work item per piece linked to the parent. Each piece gets its own spec, design and
build, in order. Record the result in the header, not in a `## Shard Evaluation` section.

A design that needs more than one document is a missed shard: `writing-plans` sends it back here rather than splitting
into several plans. Likewise, a reshard of an approved spec splits its slices into new specs, each signed off once; it is not an amendment of the original's rules.
