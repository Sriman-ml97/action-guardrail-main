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


def _make_app_with_user(role: str):
    user = MagicMock()
    user.id = 1
    user.username = f"{role}user"
    user.email = f"{role}@example.com"
    user.role = role
    user.is_active = True
    user.locked_until = None

    app = create_app()
    mock_db = AsyncMock()
    execute_result = MagicMock()
    execute_result.scalar_one_or_none = MagicMock(return_value=user)
    execute_result.scalars.return_value.all.return_value = []
    execute_result.all.return_value = []
    execute_result.scalar.return_value = 0
    execute_result.first.return_value = None
    mock_db.execute.return_value = execute_result

    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_db] = lambda: mock_db
    return app, mock_db


class TestDemoEndpoints:
    def test_list_scenarios(self):
        app, _ = _make_app_with_user("user")
        with TestClient(app) as c:
            resp = c.get("/demo/scenarios")
            assert resp.status_code == 200
            data = resp.json()
            assert len(data) == 4
            assert data[0]["id"] == "large_delete"

    def test_execute_large_delete(self):
        app, mock_db = _make_app_with_user("user")
        execute_result = MagicMock()
        execute_result.scalar.return_value = 0
        execute_result.all.return_value = []
        execute_result.scalars.return_value.all.return_value = []
        mock_db.execute.return_value = execute_result

        with TestClient(app) as c:
            resp = c.post("/demo/execute/large_delete")
            assert resp.status_code == 200
            data = resp.json()
            assert data["scenario_id"] == "large_delete"
            assert len(data["steps"]) >= 1

    def test_execute_small_delete(self):
        app, mock_db = _make_app_with_user("user")
        execute_result = MagicMock()
        execute_result.scalar.return_value = 0
        execute_result.all.return_value = []
        execute_result.scalars.return_value.all.return_value = []
        mock_db.execute.return_value = execute_result

        with TestClient(app) as c:
            resp = c.post("/demo/execute/small_delete")
            assert resp.status_code == 200
            data = resp.json()
            assert data["scenario_id"] == "small_delete"

    def test_execute_external_email(self):
        app, mock_db = _make_app_with_user("user")
        execute_result = MagicMock()
        execute_result.scalar.return_value = 0
        execute_result.all.return_value = []
        execute_result.scalars.return_value.all.return_value = []
        mock_db.execute.return_value = execute_result

        with TestClient(app) as c:
            resp = c.post("/demo/execute/external_email")
            assert resp.status_code == 200
            data = resp.json()
            assert data["scenario_id"] == "external_email"

    def test_execute_confidential_file(self):
        app, mock_db = _make_app_with_user("user")
        execute_result = MagicMock()
        execute_result.scalar.return_value = 0
        execute_result.all.return_value = []
        execute_result.scalars.return_value.all.return_value = []
        mock_db.execute.return_value = execute_result

        with TestClient(app) as c:
            resp = c.post("/demo/execute/confidential_file")
            assert resp.status_code == 200
            data = resp.json()
            assert data["scenario_id"] == "confidential_file"

    def test_execute_invalid_scenario(self):
        app, mock_db = _make_app_with_user("user")
        execute_result = MagicMock()
        execute_result.scalar.return_value = 0
        mock_db.execute.return_value = execute_result

        with TestClient(app) as c:
            resp = c.post("/demo/execute/nonexistent")
            assert resp.status_code == 404

    def test_run_all(self):
        app, mock_db = _make_app_with_user("user")
        execute_result = MagicMock()
        execute_result.scalar.return_value = 0
        mock_db.execute.return_value = execute_result

        with TestClient(app) as c:
            resp = c.post("/demo/run-all")
            assert resp.status_code == 200
            data = resp.json()
            assert len(data) == 4


class TestActivityEndpoints:
    def test_activity_me(self):
        app, mock_db = _make_app_with_user("user")
        execute_result = MagicMock()
        execute_result.scalars.return_value.all.return_value = []
        execute_result.all.return_value = []
        execute_result.scalar.return_value = 0
        mock_db.execute.return_value = execute_result

        with TestClient(app) as c:
            resp = c.get("/activity/me")
            assert resp.status_code == 200

    def test_activity_all_requires_admin(self):
        app, mock_db = _make_app_with_user("user")
        execute_result = MagicMock()
        execute_result.scalar.return_value = 0
        mock_db.execute.return_value = execute_result

        with TestClient(app) as c:
            resp = c.get("/activity/all")
            assert resp.status_code == 403

    def test_activity_all_admin(self):
        app, mock_db = _make_app_with_user("admin")
        execute_result = MagicMock()
        execute_result.scalars.return_value.all.return_value = []
        execute_result.all.return_value = []
        execute_result.scalar.return_value = 0
        mock_db.execute.return_value = execute_result

        with TestClient(app) as c:
            resp = c.get("/activity/all")
            assert resp.status_code == 200


class TestNotificationsEndpoints:
    def test_list_notifications(self):
        app, mock_db = _make_app_with_user("user")
        execute_result = MagicMock()
        execute_result.scalars.return_value.all.return_value = []
        execute_result.all.return_value = []
        execute_result.scalar.return_value = 0
        mock_db.execute.return_value = execute_result

        with TestClient(app) as c:
            resp = c.get("/notifications")
            assert resp.status_code == 200

    def test_unread_count(self):
        app, mock_db = _make_app_with_user("user")
        execute_result = MagicMock()
        execute_result.scalar.return_value = 5
        mock_db.execute.return_value = execute_result

        with TestClient(app) as c:
            resp = c.get("/notifications/unread-count")
            assert resp.status_code == 200
            assert resp.json()["count"] == 5


class TestToolsEndpoints:
    def test_list_tools(self):
        app, mock_db = _make_app_with_user("auditor")

        with TestClient(app) as c:
            with patch("app.repositories.tool_repository.ToolRepository.get_all") as mock_get:
                mock_get.return_value = []
                resp = c.get("/tools/")
                assert resp.status_code == 200

    def test_toggle_tool_admin(self):
        app, mock_db = _make_app_with_user("admin")
        tool = MagicMock(spec=["name", "enabled"])
        tool.name = "database.delete"
        tool.enabled = False

        updated_tool = MagicMock(spec=["name", "enabled"])
        updated_tool.name = "database.delete"
        updated_tool.enabled = True

        with TestClient(app) as c:
            with patch("app.repositories.tool_repository.ToolRepository.get_by_name") as mock_get:
                mock_get.return_value = tool
                with patch("app.repositories.tool_repository.ToolRepository.set_enabled") as mock_set:
                    mock_set.return_value = updated_tool
                    with patch("app.repositories.activity_repository.ActivityRepository.create", new_callable=AsyncMock) as mock_activity:
                        resp = c.post("/tools/database.delete/toggle")
                        assert resp.status_code == 200

    def test_toggle_tool_forbidden_for_user(self):
        app, mock_db = _make_app_with_user("user")
        with TestClient(app) as c:
            resp = c.post("/tools/database.delete/toggle")
            assert resp.status_code == 403


class TestSecurityEndpoints:
    def test_security_events_admin(self):
        app, mock_db = _make_app_with_user("admin")
        execute_result = MagicMock()
        execute_result.scalars.return_value.all.return_value = []
        execute_result.all.return_value = []
        execute_result.scalar.return_value = 0
        mock_db.execute.return_value = execute_result

        with TestClient(app) as c:
            resp = c.get("/security/events")
            assert resp.status_code == 200

    def test_security_events_forbidden_for_user(self):
        app, mock_db = _make_app_with_user("user")
        with TestClient(app) as c:
            resp = c.get("/security/events")
            assert resp.status_code == 403

    def test_security_overview(self):
        app, mock_db = _make_app_with_user("admin")

        with TestClient(app) as c:
            with patch("app.repositories.security_repository.SecurityRepository.get_overview") as mock_get:
                mock_get.return_value = {"total_events": 0, "by_severity": {}, "recent_events": [], "failed_logins": 0, "blocked_requests": 0, "unauthorized_access": 0, "suspicious_activity": 0}
                resp = c.get("/security/overview")
                assert resp.status_code == 200


class TestConfigEndpoints:
    def test_get_config_admin(self):
        app, mock_db = _make_app_with_user("admin")

        with TestClient(app) as c:
            with patch("app.repositories.config_repository.ConfigRepository.get_all") as mock_get:
                mock_get.return_value = []
                resp = c.get("/admin/config")
                assert resp.status_code == 200

    def test_get_config_forbidden(self):
        app, mock_db = _make_app_with_user("user")
        with TestClient(app) as c:
            resp = c.get("/admin/config")
            assert resp.status_code == 403

    def test_get_status_admin(self):
        app, mock_db = _make_app_with_user("admin")

        with TestClient(app) as c:
            with patch("app.repositories.config_repository.ConfigRepository.get_all") as mock_get:
                mock_get.return_value = []
                resp = c.get("/admin/status")
                assert resp.status_code == 200


class TestToolExecutorFunctions:
    @patch("tools.dispatcher.ToolDispatcher.dispatch")
    def test_tool_dispatcher_dispatch(self, mock_dispatch):
        mock_dispatch.return_value = {"status": "ok"}
        from models.action import Action
        result = mock_dispatch(Action(tool="database.delete", parameters={"count": 5}))
        assert result["status"] == "ok"

    def test_dispatcher_database_read(self):
        from tools.dispatcher import ToolDispatcher
        from models.action import Action
        from tools.database import _get_db
        conn = _get_db()
        conn.execute("INSERT INTO records (name) VALUES ('test')")
        conn.commit()
        result = ToolDispatcher.dispatch(Action(tool="database.read", parameters={"table": "records"}))
        assert result is not None
        assert "data" in result

    def test_dispatcher_database_delete(self):
        from tools.dispatcher import ToolDispatcher
        from models.action import Action
        result = ToolDispatcher.dispatch(Action(tool="database.delete", parameters={"count": 5}))
        assert result["status"] == "success"

    @patch("tools.email.smtplib.SMTP")
    def test_dispatcher_email_send(self, mock_smtp):
        from tools.dispatcher import ToolDispatcher
        from models.action import Action
        result = ToolDispatcher.dispatch(Action(tool="email.send", parameters={"recipient": "test@test.com", "message": "Hello"}))
        assert result["status"] == "success"

    def test_dispatcher_filesystem_read(self):
        from tools.dispatcher import ToolDispatcher
        from models.action import Action
        from tools.filesystem import PROJECT_ROOT
        import os
        test_path = "data/filesystem_read_test.txt"
        abs_path = os.path.join(PROJECT_ROOT, test_path)
        try:
            with open(abs_path, "w") as f:
                f.write("test content")
            result = ToolDispatcher.dispatch(Action(tool="filesystem.read", parameters={"path": test_path}))
            assert "content" in result
            assert result["content"] == "test content"
        finally:
            if os.path.exists(abs_path):
                os.remove(abs_path)

    def test_dispatcher_unknown_tool(self):
        from tools.dispatcher import ToolDispatcher
        from models.action import Action
        result = ToolDispatcher.dispatch(Action(tool="unknown.tool", parameters={}))
        assert result["status"] == "error"


class TestRegistry:
    def test_tool_registry_has_expected_tools(self):
        from tools.registry import TOOL_REGISTRY
        assert "database.read" in TOOL_REGISTRY
        assert "database.delete" in TOOL_REGISTRY
        assert "email.send" in TOOL_REGISTRY
        assert "filesystem.read" in TOOL_REGISTRY
        assert "filesystem.delete" in TOOL_REGISTRY

    def test_registry_functions_are_callable(self):
        from tools.registry import TOOL_REGISTRY
        for name, func in TOOL_REGISTRY.items():
            assert callable(func), f"{name} is not callable"
