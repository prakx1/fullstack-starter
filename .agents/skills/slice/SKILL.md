---
name: slice
description: Implement exactly one task from SPEC.md with red/green TDD and show evidence. Use when the user names a task to build. Not for planning or open-ended refactors.
---

1. Read the named task and its acceptance criteria in SPEC.md. If the task is ambiguous,
   ask one question before writing anything.
2. Write the smallest failing test that captures the task. Run it and show the failing output.
3. Implement the minimum code to make it pass. Stay inside the files the task needs.
4. Run `make check` (or the commands in AGENTS.md). Paste the command and the tail of its output.
5. Summarize in 3 lines: what changed, what the test proves, any risk or follow-up.
   Suggest a commit message. Do not commit unless asked.
