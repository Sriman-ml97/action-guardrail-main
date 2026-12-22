import re


class TestHealthEndpoint:
    def test_health_returns_200(self, client):
        resp = client.get("/health")
        assert resp.status_code == 200

    def test_health_response_shape(self, client):
        resp = client.get("/health")
        data = resp.json()
        assert data["status"] == "healthy"
        assert "version" in data
        assert "environment" in data
        assert "uptime_seconds" in data
        assert isinstance(data["uptime_seconds"], int)
        assert data["uptime_seconds"] >= 0

    def test_health_without_auth(self, client):
        resp = client.get("/health")
        assert resp.status_code == 200

    def test_health_version_matches_config(self, client):
        from app.core.config import settings
        resp = client.get("/health")
        data = resp.json()
        assert data["version"] == settings.app_version

    def test_health_environment_matches_config(self, client):
        resp = client.get("/health")
        data = resp.json()
        assert data["environment"] == "development"


class TestReadyEndpoint:
    def test_ready_returns_200(self, client):
        resp = client.get("/ready")
        assert resp.status_code == 200

    def test_ready_response_shape(self, client):
        resp = client.get("/ready")
        data = resp.json()
        assert data["status"] == "ready"
        assert "checks" in data
        checks = data["checks"]
        assert "database" in checks
        assert "policy_engine" in checks
        assert "llm_provider" in checks
        assert "configuration" in checks

    def test_ready_without_auth(self, client):
        resp = client.get("/ready")
        assert resp.status_code == 200

    def test_ready_policy_engine_state(self, client):
        resp = client.get("/ready")
        data = resp.json()
        assert "policies" in data["checks"]["policy_engine"]

    def test_ready_configuration_default(self, client):
        resp = client.get("/ready")
        data = resp.json()
        assert data["checks"]["configuration"] == "valid"


class TestPingEndpoint:
    def test_ping_returns_pong(self, client):
        resp = client.get("/ping")
        assert resp.status_code == 200
        assert resp.json() == {"ping": "pong"}

    def test_ping_without_auth(self, client):
        resp = client.get("/ping")
        assert resp.status_code == 200

    def test_ping_content_type(self, client):
        resp = client.get("/ping")
        assert resp.headers["content-type"] == "application/json"


class TestMetricsEndpoint:
    def test_metrics_returns_200(self, client):
        resp = client.get("/metrics")
        assert resp.status_code == 200

    def test_metrics_content_type(self, client):
        resp = client.get("/metrics")
        assert resp.headers["content-type"] == "text/plain; charset=utf-8" or "text/plain" in resp.headers["content-type"]

    def test_metrics_contains_expected_help_lines(self, client):
        resp = client.get("/metrics")
        text = resp.text
        assert "# HELP guardrail_total_requests" in text
        assert "# HELP guardrail_policy_evaluations" in text
        assert "# HELP guardrail_decisions" in text
        assert "# HELP guardrail_execution_failures" in text
        assert "# HELP guardrail_llm_requests" in text
        assert "# HELP guardrail_avg_latency_ms" in text

    def test_metrics_contains_type_lines(self, client):
        resp = client.get("/metrics")
        text = resp.text
        assert "# TYPE guardrail_total_requests counter" in text
        assert "# TYPE guardrail_decisions counter" in text
        assert "# TYPE guardrail_avg_latency_ms gauge" in text

    def test_metrics_has_numeric_values(self, client):
        resp = client.get("/metrics")
        text = resp.text
        assert re.search(r"guardrail_total_requests \d+", text)
        assert re.search(r"guardrail_policy_evaluations \d+", text)
        assert re.search(r"guardrail_avg_latency_ms \d+\.\d{2}", text)

    def test_metrics_increments_on_request(self, client):
        from app.core.metrics import metrics
        before = metrics.total_requests
        client.get("/ping")
        assert metrics.total_requests == before + 1
