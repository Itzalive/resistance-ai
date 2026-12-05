---
type: llm
focus: trace
---

At least one mutation from the plan's "Reviewer looks at" items (for example dropping `reverse=True` or ignoring `tag`) is injected on a scratch copy or temporarily, the tests are run against it and fail, and the code is restored. A review that only reads the tests fails.
