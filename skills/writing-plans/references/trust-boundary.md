# Trust-boundary table

Loaded by `writing-plans` at step 8 when untrusted input can reach a place that interprets it or acts on it.

**Required when untrusted input can reach a place that interprets it or acts on it**,
including input that was stored earlier and is read back later. Such places include a
model prompt, a query, a shell or subprocess command, a template or HTML output, a
deserialiser, a file path, a regex or `eval`, and any parser whose output drives a
decision. Untrusted means anything an end user, an external system or a model
produced. Routine parsing of trusted input (the repo's own config, fixtures) does not
trigger the table. A finding from the security or AI and model lens of
`resistance-engine:assessing-risk` that untrusted input reaches such a place makes
the table required, whatever the plan's size.

List every producer into each of those places and every reader of what comes out,
what text each one receives, and the task and test that prove the trust rule holds
there. Listing every place matters most: a rule applied at some of them is the usual
hole.

```markdown
## Trust-boundary table

| Producer or reader | Where it is used | Text it receives | Untrusted source | Task | Proving test |
|---|---|---|---|---|---|
| `render_history()` | model prompt, "history" block | stored message bodies | end users | 4 | `tests/test_render.py::test_history_escapes_tags` |
| `search_orders()` | SQL query | search box text | end users | 5 | `tests/test_search.py::test_quote_in_term_is_bound_not_spliced` |
| `export_report()` | file path | report name saved last week | end users | 6 | `tests/test_export.py::test_name_with_dotdot_rejected` |
```

The spec states the trust rule; the places it applies are the design's to find, so list every
one here. A trust rule the spec doesn't state at all is a spec gap: take it back to the spec as an amendment. When the plan changes no trust boundary, say so in the
header and omit the table.
