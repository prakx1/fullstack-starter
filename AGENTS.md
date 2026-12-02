# AGENTS.md

Full-stack GenAI app: FastAPI backend (`backend/`) + React/Vite frontend (`web/`).
SPEC.md is the source of truth for what we're building; NOTES.md logs assumptions and decisions.

## Commands (run from repo root)
- Install everything: `make install`
- Run API (port 8000): `make api`   Run web (port 5173, proxies /api): `make web`
- All checks: `make check` (ruff lint + format check, mypy strict, pytest, web typecheck)
- Backend tests only: `cd backend && uv run pytest`   One file: `uv run pytest tests/test_api.py`
- Run the chat browser tests with `cd web && npm run test:e2e`. The runner starts its own API and web server.
- Format/fix: `make fmt`
- Evals (golden set): `make eval`
- Add a Python dependency: `cd backend && uv add <pkg>`; frontend: `cd web && npm install <pkg>`

## Workflow
- New feature: `$spec` first, then `$slice` one task at a time, then `$spec-review`.
- Work one SPEC.md task at a time. Write the failing test first and show it failing.
- Prefer small diffs. Stop and ask if a task needs changes outside its files.

## Definition of done
- Behavior matches the acceptance criteria in SPEC.md
- New behavior has a test that failed before the change
- `make check` passes; paste the command and the tail of its output as evidence
- If model behavior changed, `backend/evals/golden.jsonl` has a case for it and `make eval` passes

## Conventions
- API contracts live in `backend/app/schemas.py` (Pydantic); mirror them in `web/src/api.ts`
- Business logic in plain modules (like `app/chat.py`), not in route handlers
- Every model call goes through `app/llm.py` (`LLMClient`): it owns timeouts, retries, token metrics
- Validate model output with `complete_structured` before using it; never trust free text at a boundary
- Wrap user text as data (see `<user_input>` in `app/chat.py`) to resist prompt injection
- Log with `logging.getLogger(...)` and `extra={...}`; logs are JSON with `request_id`. No print()
- Config via env vars (`backend/.env`, template in `backend/.env.example`); never commit secrets
- Tests use `FakeLLMClient` or `httpx.MockTransport`; no real network calls in tests

## API conventions

Apply these conventions to new public endpoints. The starter's existing chat example uses `POST /api/chat`.

- **Versioning.** Put new public routes under `/api/v1`. Make additive changes within a version and introduce a new major version for breaking changes.
- **Errors.** Return a JSON object such as `{"detail":"Model temporarily unavailable","code":"model_unavailable"}`. Keep `detail` human-readable and `code` stable for clients. Include the request ID in the `X-Request-ID` response header.
- **Status codes.** Use 200 for success, 201 for creation, and 204 for success with an empty body. Use 400 for malformed requests, 401 for missing or invalid credentials, 403 for insufficient permissions, 404 for missing resources, 409 for conflicts, 422 for invalid field values, and 429 for rate limits. Use 500 for unexpected errors, 502 for an invalid upstream reply, and 503 for temporary unavailability.
- **Cursor pagination.** Accept a bounded `limit` and an opaque `cursor`. Return `{"items":[...],"next_cursor":null}` on the last page. Use a stable sort with a unique tie-breaker and bind the cursor to the query's ordering and filters.
- **Idempotent POSTs.** For POSTs that create resources or trigger side effects, accept an `Idempotency-Key` header. Scope it to the caller and operation. Claim it atomically so concurrent retries execute the side effect once. Replay the original status and body for the same key and payload, return 409 for a different payload with that key, and document the key's retention period.

## Don't
- Add dependencies without saying why
- Change interfaces defined in SPEC.md without asking
- Refactor files outside the current task
- Disable lint rules or type checks to make a check pass

## Note to the agent
If you make the same mistake twice, propose a one-line addition to this file.
