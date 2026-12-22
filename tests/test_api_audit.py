from unittest.mock import AsyncMock, MagicMock, patch

import pytest


class TestListAudit:
    def test_list_audit_empty(self, client, admin_headers, override_get_db, mock_db_session):
        resp = client.get("/audit", headers=admin_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["items"] == []
        assert data["total"] == 0
        assert data["page"] == 1
        assert data["page_size"] == 20

    def test_list_audit_with_entries(self, client, admin_headers, override_get_db, mock_db_session):
        mock_entry = MagicMock()
        mock_entry.id = 1
        mock_entry.timestamp = MagicMock()
        mock_entry.timestamp.isoformat.return_value = "2025-01-01T00:00:00"
        mock_entry.tool = "database.delete"
        mock_entry.parameters = {"count": 500}
        mock_entry.decision = "block"
        mock_entry.matched_rule = "delete_limit"
        mock_entry.hitl_status = None
        mock_entry.execution_status = "blocked"
        mock_entry.reason = "Delete exceeds threshold"
        mock_entry.explanation = None
        mock_entry.user_id = None
        mock_entry.username = None
        mock_entry.latency_ms = None

        mock_db_session.execute.return_value.scalars.return_value.all.return_value = [mock_entry]
        mock_db_session.execute.return_value.scalar.return_value = 1

        resp = client.get("/audit", headers=admin_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["items"]) == 1
        assert data["total"] == 1
        assert data["items"][0]["tool"] == "database.delete"
        assert data["items"][0]["decision"] == "block"

    def test_list_audit_pagination(self, client, admin_headers, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.scalar.return_value = 25
        mock_db_session.execute.return_value.scalars.return_value.all.return_value = []

        resp = client.get("/audit?page=2&page_size=10", headers=admin_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["page"] == 2
        assert data["page_size"] == 10
        assert data["total_pages"] == 3

    def test_list_audit_pagination_edge(self, client, admin_headers, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.scalar.return_value = 0

        resp = client.get("/audit?page=1&page_size=100", headers=admin_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["total_pages"] == 1
        assert data["page_size"] == 100

    def test_list_audit_requires_audit_role(self, client, override_get_current_user_mock):
        resp = client.get("/audit", headers={"Authorization": "Bearer test"})
        assert resp.status_code == 403

    def test_list_audit_reviewer_allowed(self, client, override_get_current_reviewer):
        resp = client.get("/audit", headers={"Authorization": "Bearer test"})
        assert resp.status_code == 200

    def test_list_audit_auditor_allowed(self, client, override_get_current_auditor):
        resp = client.get("/audit", headers={"Authorization": "Bearer test"})
        assert resp.status_code == 200

    def test_list_audit_no_auth(self, client):
        resp = client.get("/audit")
        assert resp.status_code == 401

    def test_list_audit_sort_desc_default(self, client, admin_headers, override_get_db, mock_db_session):
        resp = client.get("/audit", headers=admin_headers)
        assert resp.status_code == 200


class TestSearchAudit:
    def test_search_by_tool(self, client, admin_headers, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.scalar.return_value = 0
        mock_db_session.execute.return_value.scalars.return_value.all.return_value = []

        resp = client.get("/audit?tool=database.delete", headers=admin_headers)
        assert resp.status_code == 200

    def test_search_by_decision(self, client, admin_headers, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.scalar.return_value = 0
        mock_db_session.execute.return_value.scalars.return_value.all.return_value = []

        resp = client.get("/audit?decision=block", headers=admin_headers)
        assert resp.status_code == 200

    def test_search_by_date_range(self, client, admin_headers, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.scalar.return_value = 0
        mock_db_session.execute.return_value.scalars.return_value.all.return_value = []

        resp = client.get("/audit?date_from=2025-01-01&date_to=2025-12-31", headers=admin_headers)
        assert resp.status_code == 200

    def test_search_invalid_date(self, client, admin_headers, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.scalar.return_value = 0
        mock_db_session.execute.return_value.scalars.return_value.all.return_value = []

        resp = client.get("/audit?date_from=invalid-date", headers=admin_headers)
        assert resp.status_code == 200

    def test_search_by_username(self, client, admin_headers, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.scalar.return_value = 0
        mock_db_session.execute.return_value.scalars.return_value.all.return_value = []

        resp = client.get("/audit?username=admin", headers=admin_headers)
        assert resp.status_code == 200

    def test_search_by_rule(self, client, admin_headers, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.scalar.return_value = 0
        mock_db_session.execute.return_value.scalars.return_value.all.return_value = []

        resp = client.get("/audit?matched_rule=delete_limit", headers=admin_headers)
        assert resp.status_code == 200

    def test_search_full_text(self, client, admin_headers, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.scalar.return_value = 0
        mock_db_session.execute.return_value.scalars.return_value.all.return_value = []

        resp = client.get("/audit?search=delete", headers=admin_headers)
        assert resp.status_code == 200

    def test_list_audit_logs_endpoint(self, client, admin_headers, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.scalar.return_value = 0
        mock_db_session.execute.return_value.scalars.return_value.all.return_value = []

        resp = client.get("/audit/logs", headers=admin_headers)
        assert resp.status_code == 200

    def test_get_audit_log_detail_found(self, client, override_get_current_user, admin_headers, override_get_db, mock_db_session):
        mock_entry = MagicMock()
        mock_entry.id = 1
        mock_entry.timestamp = MagicMock()
        mock_entry.timestamp.isoformat.return_value = "2025-01-01T00:00:00"
        mock_entry.tool = "database.delete"
        mock_entry.parameters = {"count": 500}
        mock_entry.decision = "block"
        mock_entry.matched_rule = "delete_limit"
        mock_entry.hitl_status = None
        mock_entry.execution_status = "blocked"
        mock_entry.reason = "Delete exceeds threshold"
        mock_entry.explanation = None
        mock_entry.user_id = None
        mock_entry.username = None
        mock_entry.latency_ms = None

        mock_db_session.execute.return_value.scalar_one_or_none.return_value = mock_entry

        resp = client.get("/audit/logs/1", headers=admin_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["id"] == 1
        assert data["tool"] == "database.delete"
        assert data["decision"] == "block"

    def test_get_audit_log_detail_not_found(self, client, override_get_current_user, admin_headers, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.scalar_one_or_none.return_value = None

        resp = client.get("/audit/logs/999", headers=admin_headers)
        assert resp.status_code == 404


class TestAuditSummary:
    def test_summary_empty(self, client, admin_headers, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.scalar.return_value = 0
        mock_db_session.execute.return_value.scalars.return_value.all.return_value = []

        resp = client.get("/audit/summary", headers=admin_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 0
        assert data["decisions"] == {}
        assert data["tools"] == {}

    def test_summary_with_entries(self, client, override_get_current_user, admin_headers, override_get_db, mock_db_session):
        mock_result = MagicMock()
        mock_result.scalar.return_value = 1
        mock_result2 = MagicMock()
        mock_result2.all.return_value = [("block", 1)]
        mock_result3 = MagicMock()
        mock_result3.all.return_value = [("database.delete", 1)]
        mock_result4 = MagicMock()
        mock_result4.all.return_value = [("admin", 1)]
        mock_result5 = MagicMock()
        mock_result5.all.return_value = [("delete_limit", 1)]

        mock_db_session.execute.side_effect = [
            mock_result, mock_result2, mock_result3, mock_result4, mock_result5
        ]

        resp = client.get("/audit/summary", headers=admin_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 1
        assert data["decisions"]["block"] == 1

    def test_summary_top_users(self, client, override_get_current_user, admin_headers, override_get_db, mock_db_session):
        mock_result = MagicMock()
        mock_result.scalar.return_value = 1
        mock_result2 = MagicMock()
        mock_result2.all.return_value = [("block", 1)]
        mock_result3 = MagicMock()
        mock_result3.all.return_value = [("database.delete", 1)]
        mock_result4 = MagicMock()
        mock_result4.all.return_value = [("admin", 1)]
        mock_result5 = MagicMock()
        mock_result5.all.return_value = [("delete_limit", 1)]

        mock_db_session.execute.side_effect = [
            mock_result, mock_result2, mock_result3, mock_result4, mock_result5
        ]

        resp = client.get("/audit/summary", headers=admin_headers)
        data = resp.json()
        assert len(data["top_users"]) == 1
        assert data["top_users"][0]["username"] == "admin"

    def test_summary_top_rules(self, client, override_get_current_user, admin_headers, override_get_db, mock_db_session):
        mock_result = MagicMock()
        mock_result.scalar.return_value = 1
        mock_result2 = MagicMock()
        mock_result2.all.return_value = [("block", 1)]
        mock_result3 = MagicMock()
        mock_result3.all.return_value = [("database.delete", 1)]
        mock_result4 = MagicMock()
        mock_result4.all.return_value = [("admin", 1)]
        mock_result5 = MagicMock()
        mock_result5.all.return_value = [("delete_limit", 1)]

        mock_db_session.execute.side_effect = [
            mock_result, mock_result2, mock_result3, mock_result4, mock_result5
        ]

        resp = client.get("/audit/summary", headers=admin_headers)
        data = resp.json()
        assert len(data["top_rules"]) == 1
        assert data["top_rules"][0]["rule"] == "delete_limit"

    def test_summary_requires_auth(self, client):
        resp = client.get("/audit/summary")
        assert resp.status_code == 401


class TestAuditExport:
    def test_export_csv(self, client, admin_headers, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.scalar.return_value = 0
        mock_db_session.execute.return_value.scalars.return_value.all.return_value = []

        resp = client.get("/audit/export/csv", headers=admin_headers)
        assert resp.status_code == 200
        assert "text/csv" in resp.headers["content-type"]

    def test_export_json(self, client, admin_headers, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.scalar.return_value = 0
        mock_db_session.execute.return_value.scalars.return_value.all.return_value = []

        resp = client.get("/audit/export/json", headers=admin_headers)
        assert resp.status_code == 200
        assert "application/json" in resp.headers["content-type"]

    def test_export_csv_content_disposition(self, client, admin_headers, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.scalar.return_value = 0
        mock_db_session.execute.return_value.scalars.return_value.all.return_value = []

        resp = client.get("/audit/export/csv", headers=admin_headers)
        assert "attachment" in resp.headers["content-disposition"]

    def test_export_json_content_disposition(self, client, admin_headers, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.scalar.return_value = 0
        mock_db_session.execute.return_value.scalars.return_value.all.return_value = []

        resp = client.get("/audit/export/json", headers=admin_headers)
        assert "attachment" in resp.headers["content-disposition"]


class TestAuditFilterOptions:
    def test_filter_options(self, client, admin_headers, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.all.return_value = [("block",), ("allow",)]

        resp = client.get("/audit/filters/options", headers=admin_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "decisions" in data
        assert "tools" in data
