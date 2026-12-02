---
name: spec-review
description: Review the current branch's changes against SPEC.md for correctness and production readiness. Use before the final commit or demo. Reports gaps only; does not edit code.
---

Review as someone who did not write this code. Do not edit files.

1. Get everything built since the starter commit, including uncommitted work: `git diff starter`
   (if the `starter` tag is missing: `git diff $(git rev-list --max-parents=0 HEAD)`).
2. For each acceptance criterion in SPEC.md: is it implemented, and is there a test that
   would fail without it? List any that are missing.
3. Check failure handling: timeouts on external calls, retries only on retryable errors,
   clear error responses, no swallowed exceptions.
4. Check LLM-specific risks: model output validated before use, user input delimited as data,
   no secrets or keys reaching the browser, token limits set.
5. Check observability: request IDs in logs, metrics for new paths, evals updated if behavior changed.
6. Output a short list ordered by severity: `file:line - problem - why it matters - suggested fix`.
   Skip style and naming nits entirely. If nothing is wrong, say so in one line.
