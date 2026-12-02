.PHONY: install api web check lint fmt typecheck test eval

install:  ## Install backend + web deps and create backend/.env
	cd backend && uv sync
	test -f backend/.env || cp backend/.env.example backend/.env
	cd web && npm install

api:  ## Run the API on :8000 with reload
	cd backend && uv run uvicorn app.main:app --reload --port 8000 --env-file .env

web:  ## Run the web app on :5173 (proxies /api to :8000)
	cd web && npm run dev

lint:
	cd backend && uv run ruff check . && uv run ruff format --check .

fmt:
	cd backend && uv run ruff check --fix . && uv run ruff format .

typecheck:
	cd backend && uv run mypy app
	cd web && npm run -s typecheck

test:
	cd backend && uv run pytest

check: lint typecheck test  ## Everything the Definition of Done needs

eval:  ## Golden-set evals (offline fake model unless backend/.env has a key)
	cd backend && uv run --env-file .env python -m evals.run_evals
