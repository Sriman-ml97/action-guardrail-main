import time
from collections import defaultdict
from threading import RLock

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp


class MetricsCollector:
    """Thread-safe in-memory metrics collector for Prometheus scraping."""

    def __init__(self):
        self._lock = RLock()
        self.total_requests = 0
        self.policy_evaluations = 0
        self.decisions: dict[str, int] = defaultdict(int)
        self.execution_failures = 0
        self.llm_requests = 0
        self.latencies: list[float] = []

    def inc_requests(self) -> None:
        with self._lock:
            self.total_requests += 1

    def inc_evaluations(self) -> None:
        with self._lock:
            self.policy_evaluations += 1

    def inc_decision(self, decision: str) -> None:
        with self._lock:
            self.decisions[decision] += 1

    def inc_failure(self) -> None:
        with self._lock:
            self.execution_failures += 1

    def inc_llm(self) -> None:
        with self._lock:
            self.llm_requests += 1

    def record_latency(self, ms: float) -> None:
        with self._lock:
            self.latencies.append(ms)
            if len(self.latencies) > 1000:
                self.latencies = self.latencies[-1000:]

    def avg_latency(self) -> float:
        with self._lock:
            if not self.latencies:
                return 0.0
            return sum(self.latencies) / len(self.latencies)

    def generate_prometheus(self) -> str:
        with self._lock:
            lines = [
                "# HELP guardrail_total_requests Total API requests",
                "# TYPE guardrail_total_requests counter",
                f"guardrail_total_requests {self.total_requests}",
                "",
                "# HELP guardrail_policy_evaluations Total policy evaluations",
                "# TYPE guardrail_policy_evaluations counter",
                f"guardrail_policy_evaluations {self.policy_evaluations}",
                "",
                "# HELP guardrail_decisions Decisions by outcome",
                "# TYPE guardrail_decisions counter",
            ]
            for decision, count in sorted(self.decisions.items()):
                lines.append(f'guardrail_decisions{{decision="{decision}"}} {count}')
            lines.append("")

            lines += [
                "# HELP guardrail_execution_failures Total execution failures",
                "# TYPE guardrail_execution_failures counter",
                f"guardrail_execution_failures {self.execution_failures}",
                "",
                "# HELP guardrail_llm_requests Total LLM requests",
                "# TYPE guardrail_llm_requests counter",
                f"guardrail_llm_requests {self.llm_requests}",
                "",
                "# HELP guardrail_avg_latency_ms Average request latency in ms",
                "# TYPE guardrail_avg_latency_ms gauge",
                f"guardrail_avg_latency_ms {self.avg_latency():.2f}",
            ]
            return "\n".join(lines) + "\n"


metrics = MetricsCollector()


class MetricsMiddleware(BaseHTTPMiddleware):

    async def dispatch(self, request: Request, call_next: ASGIApp) -> Response:
        if request.url.path == "/metrics":
            return await call_next(request)

        metrics.inc_requests()
        start = time.time()
        response = await call_next(request)
        elapsed_ms = (time.time() - start) * 1000
        metrics.record_latency(elapsed_ms)
        return response
