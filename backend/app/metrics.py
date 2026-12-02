"""Tiny in-process metrics: request/error counts, latency percentiles, LLM token totals.

Good enough to show on /api/metrics during a demo. In production this becomes
OpenTelemetry metrics (or Prometheus) exported to a real backend.
"""

from __future__ import annotations

import threading
from collections import defaultdict, deque
from typing import Any

_MAX_SAMPLES = 1000


class Metrics:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._counters: dict[str, int] = defaultdict(int)
        self._latencies_ms: dict[str, deque[float]] = defaultdict(
            lambda: deque(maxlen=_MAX_SAMPLES)
        )

    def incr(self, name: str, value: int = 1) -> None:
        with self._lock:
            self._counters[name] += value

    def observe_ms(self, name: str, value_ms: float) -> None:
        with self._lock:
            self._latencies_ms[name].append(value_ms)

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            latencies = {
                name: _percentiles(list(samples)) for name, samples in self._latencies_ms.items()
            }
            return {"counters": dict(self._counters), "latency_ms": latencies}

    def reset(self) -> None:
        with self._lock:
            self._counters.clear()
            self._latencies_ms.clear()


def _percentiles(samples: list[float]) -> dict[str, float]:
    if not samples:
        return {}
    ordered = sorted(samples)

    def pick(q: float) -> float:
        idx = min(len(ordered) - 1, int(round(q * (len(ordered) - 1))))
        return round(ordered[idx], 2)

    return {"p50": pick(0.50), "p95": pick(0.95), "p99": pick(0.99), "count": float(len(ordered))}


metrics = Metrics()
