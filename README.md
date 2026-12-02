# GenAI full-stack starter

A small, production-minded starting point for building GenAI features with a coding agent (Codex).
FastAPI backend, React frontend, and the guardrails I want in place before writing feature code.

## Quick start

Clone the repository into any folder you like. From the root of that clone, run:

```sh
./codex-starter
```

On first launch, sign in if prompted and trust the cloned folder. The launcher locates
the project from its own file and uses the checkout's full path to select private Codex
state. Moving or renaming a checkout starts a fresh session history. The launcher
disables app and plugin connections for the session. The four project
MCP servers come from `.codex/config.toml`. Ellie uses the locally installed
`ellie mcp` command on your `PATH`. Run `./codex-starter mcp list` to see them,
or type `/mcp` inside the session. Launching plain `codex` uses your usual configuration.

```bash
make install   # backend deps (uv), web deps (npm), creates backend/.env
make api       # http://localhost:8000  (runs offline with a fake model if LLM_API_KEY is empty)
make web       # http://localhost:5173  (proxies /api to the backend)
make check     # lint, format check, strict typecheck, tests, web typecheck
make eval      # golden-set evals
```

Run the Chromium chat tests from the repository root:

```bash
cd web
npx playwright install chromium   # once per browser version
npm run test:e2e
```

The test runner starts its own Vite and FastAPI servers on ports 15173 and 18000.
It uses the offline model, so the suite runs without credentials.

To use a real model, set `LLM_API_KEY` and `LLM_MODEL` in `backend/.env`. Any OpenAI-compatible
Chat Completions endpoint works via `LLM_BASE_URL`.

## What's here

| Path | Purpose |
| --- | --- |
| `backend/app/llm.py` | Single `LLMClient` seam: timeouts, retries with backoff + jitter (retryable errors only), token metrics, schema-validated output with one repair retry, offline `FakeLLMClient` |
| `backend/app/main.py` | FastAPI app: request IDs, JSON access logs, metrics, error mapping (503 provider down, 502 bad output) |
| `backend/app/chat.py` | Example feature with user input delimited as data |
| `backend/evals/` | Golden-set property checks; exits non-zero below a pass threshold |
| `web/src/` | Typed API client and a chat UI with loading, error and cancel states |
| `web/e2e/chat.spec.ts` | Chromium tests for a successful chat and recovery after a 503, run with `npm run test:e2e` from `web/` |
| `AGENTS.md` | Agent workflow and API conventions for versioning, errors, status codes, cursor pagination and idempotent POSTs |
| `.codex/config.toml` | Project settings and the `context7`, `ellie`, `openai_docs` and `shadcn` MCP servers |
| `.codex/hooks.json` | Stop hook: the agent can't finish a turn while lint or typecheck fail |
| `.agents/skills/` | `$spec` (interview → SPEC.md), `$slice` (one task, test-first), `$spec-review` (fresh-eyes review) |
| `.agents/skills/playwright-cli/` | Browser automation with the global `playwright-cli` command. Install it with `npm i -g @playwright/cli@latest` |
| `.agents/skills/supabase-postgres-best-practices/` | Supabase’s Postgres guidance, with the upstream revision in `SOURCE.md` and terms in `LICENSE` |
| `SPEC.md`, `NOTES.md` | The spec for today's feature, and a log of assumptions and decisions |

## How I work with the agent

1. Frame the problem and write SPEC.md before code (`$spec`, plan mode).
2. Build one task at a time, test first (`$slice`); read every diff before committing.
3. Deterministic gates (hook, `make check`, CI) instead of trusting the agent's "done".
4. Independent review at the end: `$spec-review`, plus Codex `/review`.

## Decisions and tradeoffs

_Filled in during the session from NOTES.md._

## What I'd do next

_Filled in at the end of the session._
