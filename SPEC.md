# SPEC: <feature name>

## Goal
One sentence: who gets what, and why it matters.

## Users and key scenarios
-

## Non-goals (this session)
-

## Assumptions
State numbers. Mark anything not confirmed by the interviewer as ASSUMPTION.
- Scale: ~__ QPS peak, __ items in the catalog
- Latency budget: p95 < __ ms
- Languages / locales:
- Model: provider-agnostic via `LLMClient`; offline fake model for tests

## Interfaces
- `POST /api/...` request: `{...}` response: `{...}` errors: 422 invalid input, 502/503 model failure
- Internal modules and their contracts:

## Data model
-

## Failure modes and handling
| Failure | Handling |
| --- | --- |
| Model timeout / 5xx / 429 | Bounded retries with backoff, then 503 with a clear message |
| Model returns malformed output | Schema validation, one repair retry, then 502 |
| | |

## Observability
- Logs: JSON with request_id; log decisions, not payloads
- Metrics: request count, errors, p50/p95 latency, LLM tokens in/out (`/api/metrics`)
- Evals: golden cases in `backend/evals/golden.jsonl`

## Acceptance criteria (each one becomes a test)
- [ ]
- [ ]

## Tasks (each implementable and testable on its own)
1.
2.
3.

## Production follow-ups (out of scope today)
-
