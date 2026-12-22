from app.core.middleware import RequestIDMiddleware
from app.core.metrics import MetricsMiddleware, metrics
from app.core.ready import readiness


class TestReadiness:
    def test_default_state(self):
        assert readiness.database == "not_configured" or readiness.database == "disconnected"
        assert readiness.policy_engine == "unloaded" or "policies" in readiness.policy_engine
        assert readiness.llm_provider == "unavailable"

    def test_set_values(self):
        original_db = readiness.database
        original_pe = readiness.policy_engine
        readiness.database = "connected"
        readiness.policy_engine = "loaded (3 policies)"
        assert readiness.database == "connected"
        assert readiness.policy_engine == "loaded (3 policies)"
        readiness.database = original_db
        readiness.policy_engine = original_pe

    def test_repr(self):
        r = repr(readiness)
        assert "ReadinessStatus(" in r


class TestMetrics:
    def test_request_counter_increments(self):
        before = metrics.total_requests
        metrics.inc_requests()
        assert metrics.total_requests == before + 1

    def test_evaluations_increment(self):
        before = metrics.policy_evaluations
        metrics.inc_evaluations()
        assert metrics.policy_evaluations == before + 1

    def test_decisions(self):
        metrics.inc_decision("block")
        assert metrics.decisions.get("block", 0) > 0

    def test_latency_recording(self):
        before = len(metrics.latencies)
        metrics.record_latency(42.5)
        assert len(metrics.latencies) == before + 1

    def test_avg_latency(self):
        metrics.latencies.clear()
        metrics.record_latency(10.0)
        metrics.record_latency(30.0)
        assert metrics.avg_latency() == 20.0

    def test_prometheus_output(self):
        output = metrics.generate_prometheus()
        assert "guardrail_total_requests" in output
        assert "# HELP" in output
