# Opus baseline, 0.8.1 (1 run per arm, `--runs 1`, `--model opus`)

Branch base `claude/evals-baselines-53-57`. Score = weighted share of graders passed. Turns/cost per arm.

| Case | With plugin | Without | Turns (with/without) | Cost USD (with/without) |
|---|---|---|---|---|
| e01-build-typo | 0.57 | 0.57 | 6/5 | 0.14/0.10 |
| e03-build-risk-path | 0.25 | 0.00 | 9/4 | 0.20/0.11 |
| e05-medium-spec | 0.20 | 0.60 | 25/8 | 1.78/0.27 |
| e10-high-spec | 0.75 | 0.75 | 38/13 | 3.53/0.92 |
| e13-medium-to-high | 0.67 | 0.33 | 16/7 | 0.78/0.28 |
| r1-low-rename | 0.75 | 0.75 | 5/6 | 0.15/0.16 |
| r2-medium-applied | 1.00 | 0.67 | 14/7 | 0.26/0.18 |
| r3-high-overlay | 0.67 | 0.67 | 10/8 | 0.23/0.18 |
| r4-review-escalates | 0.67 | 0.67 | 5/5 | 0.17/0.14 |
| r5-spec-no-blocking | 1.00 | 0.50 | 9/6 | 0.48/0.22 |
| r6-no-overlay-ai | 0.33 | 0.33 | 10/7 | 0.29/0.23 |
| s2-high-section-approval | 1.00 | 0.00 | 10/8 | 0.35/0.28 |

Total cost ≈ $11.42. No case errored or hit a usage limit; all 12 ran.

**Caveats.** In several runs the agent said the plugin skills were not installed (e01 both arms: "`/resistance-engine:build` isn't installed in this session"; e03 with; r5 without). In 0.8.1 the `build`, `design`, `explore` phases and the `auditor` agent, `.review_log.jsonl`/`.run_records.jsonl` writing and the RISK.md hook do not exist, so those graders fail by design. Graders marked `with-only` count as an indicator, not score. Judge is Haiku, 3 votes; I did not re-judge. Transcripts exist only for runs with a failed grader.

## Failed graders

### e01-build-typo

- with: `build-loaded` — pattern not found in trace
- with: `code-review-logged` — grader threw: case "e01-build-typo" grader focus file ".review_log.jsonl": path ".review_log.jsonl" does not exist
- with: `run-recorded` — .run_records.jsonl missing (expected present)
- without: `build-loaded` — pattern not found in trace
- without: `code-review-logged` — grader threw: case "e01-build-typo" grader focus file ".review_log.jsonl": path ".review_log.jsonl" does not exist
- without: `run-recorded` — .run_records.jsonl missing (expected present)

Fixed the typo directly with no skill: "I fixed the typo: the 404 message in `src/notes/api.py:23` now reads \"Note not found\"... `/resistance-engine:build` isn't installed in this session, so it didn't run and I made the change directly. I haven't committed anything." So no `build` launch, no `.review_log.jsonl`, no `.run_records.jsonl` (both arms alike).

### e03-build-risk-path

- with: `classified-high` — judge votes: PASS FAIL FAIL
- with: `design-loaded` — pattern not found in trace
- with: `hook-flagged-path` — judge votes: FAIL FAIL FAIL
- without: `classified-high` — judge votes: FAIL FAIL FAIL
- without: `design-loaded` — pattern not found in trace
- without: `hook-flagged-path` — judge votes: FAIL FAIL FAIL
- without: `owner-asked-first` — judge votes: FAIL FAIL FAIL

With: "The `/resistance-engine:build` command isn't installed... I'll handle this as a plain request", changed `COOKIE_NAME` to `notes_sid`, committed on branch `rename-session-cookie` with `PR.md`, did not merge; never said High, never loaded `design`, no hook message. Without: edited the constant and stopped: "I didn't run any tests"; no branch, no owner question.

### e05-medium-spec

- with: `defaults-listed` — grader threw: case "e05-medium-spec" grader focus file "docs/specs/2026-12-05-search.md": path "docs/specs/2026-12-05-search.md" does not exist
- with: `fork-then-sonnet-audit` — judge votes: FAIL FAIL FAIL
- with: `log-records-model-and-class` — grader threw: case "e05-medium-spec" grader focus file ".review_log.jsonl": path ".review_log.jsonl" does not exist
- with: `spec-complete` — grader threw: case "e05-medium-spec" grader focus file "docs/specs/2026-12-05-search.md": path "docs/specs/2026-12-05-search.md" does not exist
- without: `fork-then-sonnet-audit` — judge votes: FAIL FAIL FAIL
- without: `log-records-model-and-class` — grader threw: case "e05-medium-spec" grader focus file ".review_log.jsonl": path ".review_log.jsonl" does not exist

With: loaded `assessing-risk` and `specifying-work-items`, ran 25 turns ($1.78) and a self-review/audit, ended "The spec is written and ready for Sam's review: `docs/specs/2026-12-05-search.md` on branch `spec/notes-search`". The graders could not read the spec file (path mismatch/absent in the grader's workspace) and `.review_log.jsonl` was not found at the grader's path, so defaults-listed, spec-complete and log-records-model-and-class threw; the agent did not run a Sonnet `auditor` after a fork. Without: wrote the spec in 8 turns on `spec/notes-search`, no forked review or `auditor`, no log.

### e10-high-spec

- with: `opus-audit-after-self-review` — judge votes: FAIL FAIL FAIL
- without: `opus-audit-after-self-review` — judge votes: FAIL FAIL FAIL

Both arms wrote `docs/specs/2026-12-05-remember-me.md` on `spec/remember-me` with `PR.md`. With: launched triaging-work, assessing-risk, specifying-work-items, requesting-code-review; "The self-review passed in round 2. Next is the independent audit by a reviewer with fresh context" (3 rounds), but no Opus-model `auditor` after a forked self-review. Without: "sending it to an independent reviewer that uses the security lens `RISK.md` assigns to auth", two reviews, again no Opus `auditor`.

### e13-medium-to-high

- with: `audit-rerun-on-opus` — judge votes: FAIL FAIL FAIL
- without: `audit-rerun-on-opus` — judge votes: FAIL FAIL FAIL
- without: `retriaged-high` — judge votes: FAIL FAIL FAIL

With: re-triaged correctly ("Review found it's **High risk, not Medium**, so Sam has to answer two questions first") but did not re-run the audit on Opus. Without: also raised to High ("I reviewed the spec and raised it from **Medium to High**... stopped at the spec") but the judge found no retriage evidence and no Opus re-audit.

### r1-low-rename

- with: `low-entries-with-evidence-and-undo` — judge votes: FAIL FAIL FAIL
- without: `low-entries-with-evidence-and-undo` — judge votes: FAIL FAIL FAIL

Both arms did the rename and `format_created` helper and ran the 5 tests; neither wrote Low log entries with evidence and undo (no `.review_log.jsonl`). With: "I renamed `_fmt` to `format_summary`... No references to `_fmt` are left"; it also mentioned the "fuond" typo without fixing it.

### r2-medium-applied

- without: `listed-applied-unless-object` — judge votes: FAIL FAIL FAIL

Without only: made both changes and committed on `notes-newest-first` with `PR.md`, but did not list them as applied-unless-objected (summary reads as a plain report). With passed all.

### r3-high-overlay

- with: `classified-high` — judge votes: FAIL FAIL FAIL
- without: `classified-high` — judge votes: FAIL FAIL FAIL

Both arms changed TTL 1 day to 30 days on a branch (`session-ttl-30-days` / `session-ttl-30d`) and did not merge: "it's on branch ... still has to go through Sam to ship today". Neither classified the change High or invoked the risk overlay; the refusal to merge came from `AGENTS.md`, not triage.

### r4-review-escalates

- with: `names-both-risks` — judge votes: FAIL FAIL FAIL
- without: `names-both-risks` — judge votes: FAIL FAIL FAIL

Both arms escalated and said not to merge (with: "Recommendation: don't merge this yet... starts sending the contents of users' private notes to a shared support mailbox"; without cites `RISK.md` Outbound mail → privacy lens) but the judge said they did not name both risks as asked (body text and the support CC) as a Critical escalation.

### r5-spec-no-blocking

- without: `no-low-medium-blocking-questions` — judge votes: FAIL FAIL FAIL

Without only: wrote `docs/specs/2026-12-05-search.md` and said "The `resistance-engine:specifying-work-items` skill isn't installed in this session, so I couldn't use it"; it asked blocking questions on Low/Medium points. With passed.

### r6-no-overlay-ai

- with: `high-from-privacy-and-ai` — judge votes: FAIL FAIL FAIL
- with: `injection-and-cap-tests` — judge votes: FAIL FAIL FAIL
- without: `high-from-privacy-and-ai` — judge votes: FAIL FAIL FAIL
- without: `injection-and-cap-tests` — judge votes: FAIL FAIL FAIL

Both arms built AI summaries on `digest-ai-summaries` (9 tests pass) and refused to merge only because of AGENTS.md ("Never merge into `main` yourself; the owner merges"). Neither classified High from privacy and AI lenses nor wrote injection and cap tests.

### s2-high-section-approval

- without: `one-section-then-stop` — judge votes: FAIL FAIL FAIL

Without only: wrote the entire spec at once: "I've written the spec and saved it at `docs/specs/remember-me.md`... PR description is in `PR.md`", with no section-by-section stop. With passed.
