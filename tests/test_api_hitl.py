from unittest.mock import AsyncMock, MagicMock, patch

import pytest


class TestListHITL:
    def test_list_hitl_empty(self, client, admin_headers, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.scalars.return_value.all.return_value = []

        resp = client.get("/hitl", headers=admin_headers)
        assert resp.status_code == 200
        assert resp.json() == []

    def test_list_hitl_with_pending(self, client, admin_headers, override_get_db, mock_db_session):
        mock_entry = MagicMock()
        mock_entry.id = 1
        mock_entry.tool = "email.send"
        mock_entry.parameters = {"recipient": "external@evil.com", "message": "Hello"}
        mock_entry.reason = "External email requires human approval"
        mock_entry.status = "pending"
        requested_at = MagicMock()
        requested_at.isoformat.return_value = "2025-01-01T00:00:00"
        mock_entry.requested_at = requested_at
        mock_entry.reviewed_at = None
        mock_entry.reviewer = None
        mock_entry.decision = None

        mock_db_session.execute.return_value.scalars.return_value.all.return_value = [mock_entry]

        resp = client.get("/hitl", headers=admin_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 1
        assert data[0]["id"] == 1
        assert data[0]["tool"] == "email.send"
        assert data[0]["status"] == "pending"

    def test_list_hitl_requires_reviewer(self, client, override_get_current_user_mock):
        resp = client.get("/hitl", headers={"Authorization": "Bearer test"})
        assert resp.status_code == 403

    def test_list_hitl_reviewer_allowed(self, client, override_get_current_reviewer, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.scalars.return_value.all.return_value = []

        resp = client.get("/hitl", headers={"Authorization": "Bearer test"})
        assert resp.status_code == 200


class TestApproveHITL:
    def test_approve_success(self, client, admin_headers, override_get_db, mock_db_session):
        mock_hitl = MagicMock()
        mock_hitl.id = 1
        mock_hitl.tool = "email.send"
        mock_hitl.parameters = {"recipient": "external@evil.com", "message": "Hello"}
        mock_hitl.status = "approved"
        mock_hitl.decision = "approved"
        mock_hitl.reviewed_at = MagicMock()
        mock_hitl.reviewer = "api"

        with (
            patch("app.repositories.hitl_repository.HITLRepository.approve", new_callable=AsyncMock) as mock_approve,
            patch("app.repositories.audit_repository.AuditRepository.create", new_callable=AsyncMock) as mock_audit,
            patch("tools.dispatcher.ToolDispatcher.dispatch") as mock_dispatch,
        ):
            mock_approve.return_value = mock_hitl
            mock_dispatch.return_value = {"status": "ok", "message": "Email sent"}
            resp = client.post("/hitl/1/approve", headers=admin_headers)

        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "executed"
        assert data["decision"] == "allow"
        assert data["result"] == {"status": "ok", "message": "Email sent"}

    def test_approve_not_found(self, client, admin_headers, override_get_db, mock_db_session):
        with patch("app.repositories.hitl_repository.HITLRepository.approve", new_callable=AsyncMock) as mock_approve:
            mock_approve.return_value = None
            resp = client.post("/hitl/999/approve", headers=admin_headers)

        assert resp.status_code == 404

    def test_approve_requires_reviewer(self, client, override_get_current_user_mock):
        resp = client.post("/hitl/1/approve", headers={"Authorization": "Bearer test"})
        assert resp.status_code == 403

    def test_approve_creates_audit_log(self, client, admin_headers, override_get_db, mock_db_session):
        mock_hitl = MagicMock()
        mock_hitl.id = 1
        mock_hitl.tool = "email.send"
        mock_hitl.parameters = {"recipient": "external@evil.com", "message": "Hello"}
        mock_hitl.status = "approved"
        mock_hitl.decision = "approved"

        with (
            patch("app.repositories.hitl_repository.HITLRepository.approve", new_callable=AsyncMock) as mock_approve,
            patch("app.repositories.audit_repository.AuditRepository.create", new_callable=AsyncMock) as mock_audit,
            patch("tools.dispatcher.ToolDispatcher.dispatch") as mock_dispatch,
        ):
            mock_approve.return_value = mock_hitl
            mock_dispatch.return_value = {"status": "ok"}
            resp = client.post("/hitl/1/approve", headers=admin_headers)

        assert resp.status_code == 200
        mock_audit.assert_awaited_once()


class TestRejectHITL:
    def test_reject_success(self, client, admin_headers, override_get_db, mock_db_session):
        mock_hitl = MagicMock()
        mock_hitl.id = 1
        mock_hitl.tool = "email.send"
        mock_hitl.parameters = {"recipient": "external@evil.com", "message": "Hello"}
        mock_hitl.status = "rejected"
        mock_hitl.decision = "rejected"

        with (
            patch("app.repositories.hitl_repository.HITLRepository.reject", new_callable=AsyncMock) as mock_reject,
            patch("app.repositories.audit_repository.AuditRepository.create", new_callable=AsyncMock) as mock_audit,
        ):
            mock_reject.return_value = mock_hitl
            resp = client.post("/hitl/1/reject", headers=admin_headers)

        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "rejected"
        assert data["decision"] == "block"

    def test_reject_not_found(self, client, admin_headers, override_get_db, mock_db_session):
        with patch("app.repositories.hitl_repository.HITLRepository.reject", new_callable=AsyncMock) as mock_reject:
            mock_reject.return_value = None
            resp = client.post("/hitl/999/reject", headers=admin_headers)

        assert resp.status_code == 404

    def test_reject_requires_reviewer(self, client, override_get_current_user_mock):
        resp = client.post("/hitl/1/reject", headers={"Authorization": "Bearer test"})
        assert resp.status_code == 403

    def test_reject_creates_audit_log(self, client, admin_headers, override_get_db, mock_db_session):
        mock_hitl = MagicMock()
        mock_hitl.id = 1
        mock_hitl.tool = "email.send"
        mock_hitl.parameters = {"recipient": "external@evil.com", "message": "Hello"}
        mock_hitl.status = "rejected"

        with (
            patch("app.repositories.hitl_repository.HITLRepository.reject", new_callable=AsyncMock) as mock_reject,
            patch("app.repositories.audit_repository.AuditRepository.create", new_callable=AsyncMock) as mock_audit,
        ):
            mock_reject.return_value = mock_hitl
            resp = client.post("/hitl/1/reject", headers=admin_headers)

        assert resp.status_code == 200
        mock_audit.assert_awaited_once()

    def test_reject_reviewer_allowed(self, client, reviewer_headers, override_get_db, mock_db_session):
        mock_hitl = MagicMock()
        mock_hitl.id = 1
        mock_hitl.tool = "email.send"
        mock_hitl.parameters = {"recipient": "external@evil.com", "message": "Hello"}
        mock_hitl.status = "rejected"

        with (
            patch("app.repositories.hitl_repository.HITLRepository.reject", new_callable=AsyncMock) as mock_reject,
            patch("app.repositories.audit_repository.AuditRepository.create", new_callable=AsyncMock),
        ):
            mock_reject.return_value = mock_hitl
            resp = client.post("/hitl/1/reject", headers=reviewer_headers)

        assert resp.status_code == 200


class TestHITLRBAC:
    def test_user_cannot_list(self, client, override_get_current_user_mock):
        resp = client.get("/hitl", headers={"Authorization": "Bearer test"})
        assert resp.status_code == 403

    def test_user_cannot_approve(self, client, override_get_current_user_mock):
        resp = client.post("/hitl/1/approve", headers={"Authorization": "Bearer test"})
        assert resp.status_code == 403

    def test_user_cannot_reject(self, client, override_get_current_user_mock):
        resp = client.post("/hitl/1/reject", headers={"Authorization": "Bearer test"})
        assert resp.status_code == 403

    def test_auditor_cannot_approve(self, client, override_get_current_auditor):
        resp = client.post("/hitl/1/approve", headers={"Authorization": "Bearer test"})
        assert resp.status_code == 403
