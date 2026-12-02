#!/usr/bin/env python3
"""Codex Stop hook: block finishing a turn while lint or typecheck fail.

Reads the hook event JSON on stdin. On failure, prints {"decision": "block", "reason": ...}
so Codex continues with the errors as its next prompt. Exits quietly on success.
Tests are deliberately not run here: during red/green the agent should be able to stop
on a failing test and show it to you.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
WEB = ROOT / "web"

CHECKS: list[tuple[str, list[str], Path, Path]] = [
    # (name, command, working dir, path that must exist for the check to run)
    ("ruff", ["uv", "run", "ruff", "check", "."], BACKEND, BACKEND / "pyproject.toml"),
    ("mypy", ["uv", "run", "mypy", "app"], BACKEND, BACKEND / "pyproject.toml"),
    ("web typecheck", ["npm", "run", "-s", "typecheck"], WEB, WEB / "node_modules"),
]


def main() -> int:
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        event = {}

    # Already continued once because of this hook: don't loop forever.
    if event.get("stop_hook_active"):
        return 0

    failures: list[str] = []
    for name, cmd, cwd, required in CHECKS:
        if not required.exists():
            continue
        try:
            result = subprocess.run(  # noqa: S603
                cmd, cwd=cwd, capture_output=True, text=True, timeout=100, check=False
            )
        except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
            failures.append(f"{name}: could not run ({exc})")
            continue
        if result.returncode != 0:
            output = (result.stdout + result.stderr).strip()[-2000:]
            failures.append(f"{name} failed:\n{output}")

    if failures:
        reason = (
            "Quality gate failed. Fix these, re-run the checks, then summarize what changed.\n\n"
            + "\n\n".join(failures)
        )
        print(json.dumps({"decision": "block", "reason": reason}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
