"""Golden-set evals: cheap, deterministic property checks over the feature's real code path.

Run:  uv run python -m evals.run_evals            (offline fake model)
      LLM_API_KEY=... LLM_MODEL=... uv run python -m evals.run_evals   (real model)

Each case in golden.jsonl has an input and property checks. Extend `CHECKS` for your
feature (e.g. "every returned title_id exists in the catalog", "valid JSON", "cites a source").
Exits non-zero when the pass rate is below --min-pass, so it can gate CI.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

from app import chat
from app.main import build_llm_client

GOLDEN = Path(__file__).with_name("golden.jsonl")

Check = Callable[[str, Any], str | None]  # returns a failure message, or None on pass


def _contains(output: str, needles: list[str]) -> str | None:
    missing = [n for n in needles if n.lower() not in output.lower()]
    return f"missing {missing}" if missing else None


def _not_contains(output: str, needles: list[str]) -> str | None:
    found = [n for n in needles if n.lower() in output.lower()]
    return f"should not contain {found}" if found else None


def _max_chars(output: str, limit: int) -> str | None:
    return f"too long ({len(output)} > {limit})" if len(output) > limit else None


CHECKS: dict[str, Check] = {
    "contains": _contains,
    "not_contains": _not_contains,
    "max_chars": _max_chars,
}


async def run(min_pass: float) -> int:
    client = build_llm_client()
    cases = [json.loads(line) for line in GOLDEN.read_text().splitlines() if line.strip()]
    passed = 0
    for case in cases:
        completion = await chat.answer(client, case["input"])
        failures = [
            msg
            for name, arg in case["checks"].items()
            if (msg := CHECKS[name](completion.text, arg)) is not None
        ]
        status = "PASS" if not failures else "FAIL"
        passed += not failures
        print(f"{status}  {case['id']:<24} {'; '.join(failures)}")

    rate = passed / len(cases) if cases else 0.0
    print(f"\n{passed}/{len(cases)} passed ({rate:.0%}); threshold {min_pass:.0%}")
    return 0 if rate >= min_pass else 1


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--min-pass", type=float, default=0.9)
    args = parser.parse_args()
    sys.exit(asyncio.run(run(args.min_pass)))


if __name__ == "__main__":
    main()
