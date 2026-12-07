# Shard of a feature

A work item is a **shard of a feature** when an approved feature design names it in its
shard map. Find this from the work item (it names its feature) or from the caller.

| The work item… | Then |
|---|---|
| names a feature whose design has `[FEATURE-APPROVED]` and lists it | It is a shard. The rules below apply. |
| names a feature (a row on a feature map, or its epic took the one-feature path: `[EPIC-APPROVED]`, no feature map, and the item belongs to that epic) with no approved design, or a design that does not list it | Stop. Go to `specifying-features`. |
| names no feature | It is not a shard. |

**For a shard:**

- **Read first:** its entry in the feature design's shard map (its `AC-F`s, its place in
  the order, any shard 0 decision that applies to it), the feature's answered questions,
  and the architecture model: the elements the shard touches, their allowed
  relationships, and the cross-cutting decisions that bind them (the decisions with
  `obligations` whose `binds` or `owner` names them) and the principles (decisions with
  `obligations`, empty `binds` and no `owner`).
- **`## Assumptions surface`** names those elements and says, for each new dependency the
  shard needs, whether the model allows it.
- **Do not re-decide** architecture, the shard's scope or an answered question. The spec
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

## Spec sharding and refactor isolation

Before writing the spec body, evaluate whether this request describes multiple
independent subsystems or mixes a refactor with a feature.

**For a shard of a feature**, a fired trigger below is a reshard: stop and take the split
to `specifying-features`. Do not create parent or child work items here.

**Sharding trigger conditions:**

- The request touches ≥2 independent subsystems (e.g. "add cross-user search and
  update the memory summariser and expose it via WhatsApp").
- The request combines a behavior change with a structural refactor.
- Any one part of the request cannot be reviewed, tested, or reverted independently.

**If sharding is required:**

1. Stop. Do not write a monolithic spec.
2. Identify the independent pieces, their dependencies, and the delivery order.
3. Present the sharding plan to the human and get user approval.
4. Create a parent work item and child work items for each shard. Link the child items to the parent item in the work item system.
5. Brainstorm the first shard through the normal design flow. Each shard gets its
   own spec → review → plan → implementation cycle.

Sharding evaluation is a workflow control. Record the result in workflow state or
work-item updates. Do not emit `## Shard Evaluation` in the spec body unless a
repository overlay explicitly requires implementation-relevant content.

**Refactor isolation rule:** Structural refactors (renaming, restructuring, moving
modules) must be isolated from behavioral changes. A spec that conflates the two is
rejected.
