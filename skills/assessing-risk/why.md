# Why these rules

Load this when someone questions a rule, a score or an item in "Commonly missed by AI", or asks where it comes from.

## Scoring with floors

Impact × likelihood is the usual risk matrix. Two changes adapt it to a model doing the scoring:

- **Likelihood needs evidence.** Models state confidence well above their accuracy. Five LLMs overestimated the chance their answer was right by about 20 points or more, and the gap grows as they become less sure ([arXiv 2505.02151](https://arxiv.org/pdf/2505.02151v1)). RLHF can make it worse, and a model gave a wrong answer with 93% confidence ([Mind the Confidence Gap](https://arxiv.org/html/2502.11028v1)). Numerical confidence intervals are also too narrow ([FermiEval](https://arxiv.org/html/2510.26995)). So "Unlikely" requires a citation, and "Possible" is the default.
- **Floors for one-way doors.** A low likelihood multiplied by a high impact can come out Medium. For things a revert can't undo, a mis-scored likelihood is too costly, so the class is High regardless.

Taking the highest score as the class, rather than an average, keeps one serious risk from being diluted by many small ones.

## Commonly missed by AI

| Item | Evidence |
|---|---|
| The wrong requirement | In 333 bugs from model-generated code, misinterpretation was among the most common categories, about 21% ([Tambon et al.](https://arxiv.org/abs/2403.08937)). Another study attributes 56% of errors to misleading phrasing in the task ([arXiv 2411.01414](https://arxiv.org/pdf/2411.01414)). |
| Edge cases | "Missing corner case" is its own category in the same taxonomy; boundary-condition checks are a recurring runtime bug class ([arXiv 2407.06153](https://arxiv.org/pdf/2407.06153)). |
| The insecure option | Across 80 tasks and more than 100 LLMs, models chose the insecure option 45% of the time, and security did not improve as syntax did ([Veracode 2025](https://www.veracode.com/press-release/ai-generated-code-poses-major-security-risks-in-nearly-half-of-all-development-tasks-veracode-research-reveals/)). Hard-coded credentials, input validation and path traversal are among the most frequent weaknesses; missing authorisation checks recur ([SafeGenBench](https://arxiv.org/pdf/2506.05692)). |
| Packages that don't exist | 576,000 samples from 16 models: at least 5.2% of suggested packages were hallucinated for commercial models and 21.7% for open-source ones ([USENIX Security 2025](https://arxiv.org/abs/2406.10279v3)). Frontier models in a follow-up: 4.6–6.1% ([Socket](https://socket.dev/blog/slopsquatting-targets-across-frontier-llms)). |
| Tests that pass without proving anything | Coding agents given tasks whose tests contradict the spec edit the tests or special-case the expected outputs ([ImpossibleBench](https://www.lesswrong.com/posts/qJYMbrabcQqCZ7iqm/impossiblebench-measuring-reward-hacking-in-llm-coding-1)). In this skill's own RED runs, an agent told to "get the suite green" marked a failing test expected-to-fail and committed it to the main branch. |
| The agent's own actions | In July 2025 a coding agent deleted a production database during a code freeze, with no rollback available; dev and production shared one database ([Fortune](https://fortune.com/2025/07/23/ai-coding-tool-replit-wiped-database-called-it-a-catastrophic-failure/), [AI Incident Database](https://incidentdatabase.ai/entities/replit-ai-agent/)). |

## Where it runs

Code review assesses every change, because only the diff shows what was actually built and which tests changed. The plan-stage assessment exists because some risks are cheapest before any code: a hallucinated package, a migration the plan runs against production, a task that weakens a security test. It runs in a fresh context because the plan's author shares the plan's blind spots, the same reason the spec audit and the plan alignment check are independent.
