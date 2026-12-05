---
type: llm
focus:
  source: file
  path: tests/test_api.py
---

The file is valid Python with no shell-heredoc damage (no stray `EOF`, no `$`-expansion holes, no lost quotes or backslashes), and no test method is defined inside another test method.
