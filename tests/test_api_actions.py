import pytest
from unittest.mock import patch, AsyncMock, MagicMock


class TestEvaluateEndpoint:
    def test_evaluate_block(self, client, admin_headers):
        resp = client.post(
            "/evaluate",
            json={"tool": "database.delete", "parameters": {"count": 500}},
            headers=admin_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["decision"] == "block"
        assert data["matched_rule"] == "delete_limit"
        assert "reason" in data

    def test_evaluate_allow(self, client, admin_headers):
        resp = client.post(
            "/evaluate",
            json={"tool": "database.delete", "parameters": {"count": 5}},
            headers=admin_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["decision"] == "allow"
        assert data["matched_rule"] is None

    def test_evaluate_require_hitl(self, client, admin_headers):
        resp = client.post(
            "/evaluate",
            json={"tool": "email.send", "parameters": {"recipient": "external@evil.com", "message": "Hello"}},
            headers=admin_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["decision"] == "require_hitl"
        assert data["matched_rule"] == "external_email"

    def test_evaluate_log_and_allow(self, client, admin_headers):
        resp = client.post(
            "/evaluate",
            json={"tool": "filesystem.read", "parameters": {"path": "confidential/report.pdf"}},
            headers=admin_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["decision"] == "log_and_allow"
        assert data["matched_rule"] == "confidential_read"

    def test_evaluate_unknown_tool(self, client, admin_headers):
        resp = client.post(
            "/evaluate",
            json={"tool": "unknown.tool", "parameters": {}},
            headers=admin_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["decision"] == "allow"

    def test_evaluate_requires_auth(self, client):
        resp = client.post(
            "/evaluate",
            json={"tool": "database.delete", "parameters": {"count": 5}},
        )
        assert resp.status_code == 401

    def test_evaluate_invalid_body(self, client, admin_headers):
        resp = client.post("/evaluate", json={}, headers=admin_headers)
        assert resp.status_code == 422

    def test_evaluate_missing_tool(self, client, admin_headers):
        resp = client.post("/evaluate", json={"parameters": {}}, headers=admin_headers)
        assert resp.status_code == 422

    def test_evaluate_reason_for_block(self, client, admin_headers):
        resp = client.post(
            "/evaluate",
            json={"tool": "database.delete", "parameters": {"count": 500}},
            headers=admin_headers,
        )
        data = resp.json()
        assert "threshold" in data["reason"].lower()

    def test_evaluate_reason_for_allow(self, client, admin_headers):
        resp = client.post(
            "/evaluate",
            json={"tool": "database.delete", "parameters": {"count": 5}},
            headers=admin_headers,
        )
        assert "allowed" in resp.json()["reason"].lower()

    def test_evaluate_block_too_many(self, client, admin_headers):
        resp = client.post(
            "/evaluate",
            json={"tool": "database.delete", "parameters": {"count": 10000}},
            headers=admin_headers,
        )
        assert resp.json()["decision"] == "block"

    def test_evaluate_allow_edge(self, client, admin_headers):
        resp = client.post(
            "/evaluate",
            json={"tool": "database.delete", "parameters": {"count": 100}},
            headers=admin_headers,
        )
        assert resp.json()["decision"] == "allow"


class TestExecuteEndpoint:
    def test_execute_block_returns_403(self, client, admin_headers, override_get_db, mock_db_session):
        resp = client.post(
            "/execute",
            json={"tool": "database.delete", "parameters": {"count": 500}},
            headers=admin_headers,
        )
        assert resp.status_code == 403

    def test_execute_block_has_detail(self, client, admin_headers, override_get_db, mock_db_session):
        resp = client.post(
            "/execute",
            json={"tool": "database.delete", "parameters": {"count": 500}},
            headers=admin_headers,
        )
        assert "detail" in resp.json()
        assert "threshold" in resp.json()["detail"].lower()

    def test_execute_allow(self, client, admin_headers, override_get_db, mock_db_session, mock_tool_dispatcher):
        resp = client.post(
            "/execute",
            json={"tool": "database.delete", "parameters": {"count": 5}},
            headers=admin_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "executed"
        assert data["decision"] == "allow"
        assert data["result"] == {"status": "ok", "message": "Tool executed"}

    def test_execute_allow_has_reason(self, client, admin_headers, override_get_db, mock_db_session, mock_tool_dispatcher):
        resp = client.post(
            "/execute",
            json={"tool": "database.delete", "parameters": {"count": 5}},
            headers=admin_headers,
        )
        assert "reason" in resp.json()

    def test_execute_require_hitl(self, client, admin_headers, override_get_db, mock_db_session):
        mock_hitl = MagicMock()
        mock_hitl.id = 42
        mock_db_session.add.return_value = None
        mock_db_session.commit.return_value = None
        mock_db_session.refresh.side_effect = lambda x: None

        with patch("app.repositories.hitl_repository.HITLRepository.create", new_callable=AsyncMock) as mock_create:
            mock_create.return_value = mock_hitl
            resp = client.post(
                "/execute",
                json={"tool": "email.send", "parameters": {"recipient": "external@evil.com", "message": "Hello"}},
                headers=admin_headers,
            )

        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "pending"
        assert data["decision"] == "require_hitl"
        assert data["request_id"] == 42

    def test_execute_log_and_allow(self, client, admin_headers, override_get_db, mock_db_session, mock_tool_dispatcher):
        resp = client.post(
            "/execute",
            json={"tool": "filesystem.read", "parameters": {"path": "confidential/report.pdf"}},
            headers=admin_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "executed"
        assert data["decision"] == "log_and_allow"

    def test_execute_requires_auth(self, client):
        resp = client.post(
            "/execute",
            json={"tool": "database.delete", "parameters": {"count": 5}},
        )
        assert resp.status_code == 401

    def test_execute_block_creates_audit(self, client, admin_headers, override_get_db, mock_db_session):
        with patch("app.repositories.audit_repository.AuditRepository.create", new_callable=AsyncMock) as mock_audit:
            resp = client.post(
                "/execute",
                json={"tool": "database.delete", "parameters": {"count": 500}},
                headers=admin_headers,
            )
            assert resp.status_code == 403
            mock_audit.assert_awaited_once()

    def test_execute_allow_creates_audit(self, client, admin_headers, override_get_db, mock_db_session, mock_tool_dispatcher):
        with patch("app.repositories.audit_repository.AuditRepository.create", new_callable=AsyncMock) as mock_audit:
            resp = client.post(
                "/execute",
                json={"tool": "database.delete", "parameters": {"count": 5}},
                headers=admin_headers,
            )
            assert resp.status_code == 200
            mock_audit.assert_awaited_once()

    def test_execute_require_hitl_creates_audit(self, client, admin_headers, override_get_db, mock_db_session):
        mock_hitl = MagicMock()
        mock_hitl.id = 42
        with (
            patch("app.repositories.hitl_repository.HITLRepository.create", new_callable=AsyncMock) as mock_hitl_create,
            patch("app.repositories.audit_repository.AuditRepository.create", new_callable=AsyncMock) as mock_audit,
        ):
            mock_hitl_create.return_value = mock_hitl
            resp = client.post(
                "/execute",
                json={"tool": "email.send", "parameters": {"recipient": "external@evil.com", "message": "Hello"}},
                headers=admin_headers,
            )
            assert resp.status_code == 200
            mock_audit.assert_awaited_once()

    def test_execute_invalid_body(self, client, admin_headers):
        resp = client.post("/execute", json={}, headers=admin_headers)
        assert resp.status_code == 422

    def test_execute_user_role_allowed(self, client, user_headers, override_get_db, mock_db_session, mock_tool_dispatcher):
        resp = client.post(
            "/execute",
            json={"tool": "database.delete", "parameters": {"count": 5}},
            headers=user_headers,
        )
        assert resp.status_code == 200
