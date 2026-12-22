import os
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("JWT_SECRET", "test-secret-for-testing")
os.environ.setdefault("RATE_LIMIT_ENABLED", "false")
os.environ.setdefault("DATABASE_URL", "")
os.environ.setdefault("POLICIES_PATH", "policies/policies.yaml")

from app.main import create_app
from app.auth.dependencies import get_current_user
from app.database.session import get_db
from app.auth.jwt_handler import create_access_token


@pytest.fixture
def admin_app():
    user = MagicMock()
    user.id = 1
    user.username = "admin"
    user.email = "admin@example.com"
    user.role = "admin"
    user.is_active = True

    app = create_app()
    app.dependency_overrides[get_current_user] = lambda: user
    mock_db = AsyncMock()
    app.dependency_overrides[get_db] = lambda: mock_db
    return app, mock_db


@pytest.fixture
def admin_client(admin_app):
    app, _ = admin_app
    with TestClient(app) as c:
        yield c


class TestAnalyticsEndpoints:
    def test_analytics_overview(self, admin_client, admin_app):
        _, mock_db = admin_app
        execute_result = AsyncMock()

        async def scalar():
            return 42

        async def all_result():
            return [("allow", 30), ("block", 10), ("require_hitl", 2)]

        async def first_row():
            row = MagicMock()
            row.__getitem__ = lambda s, k: ("database.delete" if k == 0 else 42)
            return row

        async def first_row_none():
            return None

        execute_result.scalar = scalar
        execute_result.scalars.return_value.all = lambda: []
        execute_result.all = all_result
        execute_result.first = first_row_none
        mock_db.execute.return_value = execute_result

        with patch("app.repositories.analytics_repository.AnalyticsRepository.get_overview",
                   return_value={
                       "total_requests": 42,
                       "allowed": 30,
                       "blocked": 10,
                       "hitl_pending": 2,
                       "log_and_allow": 0,
                       "most_triggered_policy": "delete_limit",
                       "most_used_tool": "database.delete",
                       "most_active_user": "admin",
                       "avg_evaluation_time_ms": 15.5,
                       "policy_violations": 10,
                   }):
            resp = admin_client.get("/analytics/overview")
            assert resp.status_code == 200

    def test_analytics_tools(self, admin_client, admin_app):
        _, mock_db = admin_app
        with patch("app.repositories.analytics_repository.AnalyticsRepository.get_tool_analytics",
                   return_value=[
                       {"tool": "database.delete", "total": 20, "allowed": 10, "blocked": 10, "hitl": 0, "avg_latency_ms": 5.0},
                   ]):
            resp = admin_client.get("/analytics/tools")
            assert resp.status_code == 200
            data = resp.json()
            assert len(data) == 1
            assert data[0]["tool"] == "database.delete"

    def test_analytics_policies(self, admin_client, admin_app):
        _, mock_db = admin_app
        with patch("app.repositories.analytics_repository.AnalyticsRepository.get_policy_analytics",
                   return_value=[
                       {"rule_id": "delete_limit", "tool": "", "action": "", "times_triggered": 5},
                   ]):
            resp = admin_client.get("/analytics/policies")
            assert resp.status_code == 200

    def test_analytics_users(self, admin_client, admin_app):
        _, mock_db = admin_app
        with patch("app.repositories.analytics_repository.AnalyticsRepository.get_user_analytics",
                   return_value=[
                       {"username": "admin", "total_actions": 10, "blocked": 2, "allowed": 8, "pending_hitl": 0},
                   ]):
            resp = admin_client.get("/analytics/users")
            assert resp.status_code == 200

    def test_analytics_latency(self, admin_client, admin_app):
        _, mock_db = admin_app
        with patch("app.repositories.analytics_repository.AnalyticsRepository.get_latency_analytics",
                   return_value={
                       "avg_ms": 15.0, "p50_ms": 10, "p95_ms": 50, "p99_ms": 100,
                       "max_ms": 200, "min_ms": 1, "sample_count": 100,
                   }):
            resp = admin_client.get("/analytics/latency")
            assert resp.status_code == 200
            data = resp.json()
            assert data["avg_ms"] == 15.0
            assert data["sample_count"] == 100

    def test_analytics_requires_admin(self):
        user = MagicMock()
        user.id = 2
        user.username = "user"
        user.role = "user"
        user.is_active = True

        app = create_app()
        app.dependency_overrides[get_current_user] = lambda: user
        app.dependency_overrides[get_db] = lambda: AsyncMock()

        token = create_access_token({"sub": "2", "role": "user"})
        with TestClient(app) as c:
            resp = c.get("/analytics/overview", headers={"Authorization": f"Bearer {token}"})
            assert resp.status_code == 403
