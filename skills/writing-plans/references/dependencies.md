# Planned dependencies

Loaded by `writing-plans` at step 5 when the repository has an architecture model.

This section applies only where the repository has an architecture model: its model
folder (`docs/architecture` unless the overlay `ARCHITECTURE_DESIGN.md` names another)
holds a `.c4` file other than `c4.c4`. With no model, skip it.

After the sweep table, list every **new** module-to-module dependency the tasks add:
from, to, and the task that adds it; or `none`. A dependency is new when its edge is not
in the dependency file the overlay's `deps-command` writes today. Write module names as
that file writes them.

```markdown
## Planned dependencies

| From | To | Task |
|---|---|---|
| `shop.reporting.daily` | `shop.events.reader` | 3 |
```

Then check the plan against the model (the overlay keys and the tool's flags are in
`defining-architecture`'s `ARCH_STANDARDS.md`):

1. Run the overlay's `deps-command`.
2. Map each end of each planned dependency onto a model element, by the longest `code`
   prefix in `export`'s output. `check` reports no breach for an edge whose source or
   target maps to no element (an unmapped source is only listed under "Unmapped code"),
   so this step is what catches a dependency on unmodelled code.
   - An end that is a repository module (a source in the dependency file, or a module
     the plan creates) and maps to no element **stops the plan**: write a diff request
     and hand it to `defining-architecture`.
   - An end outside the repository (a standard library or third-party package with no
     element) is listed as not checked.
3. Write a copy of the dependency file with the planned dependencies added as edges,
   named as `<deps-file>` with `.planned.json` in place of `.json`, beside the
   dependency file. Do not commit it.
4. Run `check` with `--deps` set to the copy, put the output in the plan under
   `## Planned dependencies`, and delete the copy.

Reading the result:
- **A breach that is not in the known gap rejects the plan.** Change the plan to respect
  the model, or stop and hand a diff request to `defining-architecture`. A plan never
  adds a known-gap entry and never edits the model.
- **Exit 2** stops with the tool's error.
- **A stale entry** was already stale before this plan (the copy holds today's edges
  plus the planned ones). Note it; it is removed at finishing.
