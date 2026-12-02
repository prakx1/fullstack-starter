---
name: spec
description: Turn a rough feature request into SPEC.md by interviewing the user first. Use at the start of a new feature, before any code is written. Not for implementing or reviewing.
---

1. Read AGENTS.md and the current SPEC.md and NOTES.md.
2. Ask the user up to 6 short questions, one message, multiple choice where possible. Cover:
   users and the key scenario, scope for this session, scale (QPS, data size), latency budget,
   failure handling, and what "done" means.
3. After they answer, rewrite SPEC.md using its existing headings. Mark anything you inferred
   rather than were told as `ASSUMPTION:`.
4. Fill "Tasks" with 4-6 tasks, each implementable and testable on its own, ordered so an
   end-to-end path works after task 2.
5. Stop. Do not write code. Ask the user to confirm or edit the spec.
