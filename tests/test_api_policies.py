from unittest.mock import AsyncMock, MagicMock, patch

import pytest


SAMPLE_POLICY_CREATE = {
    "rule_id": "test_rule",
    "tool": "database.delete",
    "condition": {"count": ">50"},
    "action": "block",
    "description": "Test policy",
    "category": "testing",
}

SAMPLE_POLICY_UPDATE = {
    "description": "Updated test policy",
    "action": "log_and_allow",
}


class TestListPolicies:
    def test_list_policies_empty(self, client, override_get_current_user, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.scalars.return_value.all.return_value = []
        mock_db_session.execute.return_value.scalar.return_value = 0

        resp = client.get("/policies", headers={"Authorization": "Bearer test"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["items"] == []
        assert data["total"] == 0

    def test_list_policies_with_items(self, client, override_get_current_user, override_get_db, mock_db_session):
        mock_policy = MagicMock()
        mock_policy.id = 1
        mock_policy.rule_id = "delete_limit"
        mock_policy.tool = "database.delete"
        mock_policy.condition = {"count": ">100"}
        mock_policy.action = "block"
        mock_policy.enabled = True
        mock_policy.version = 1
        mock_policy.description = None
        mock_policy.tags = None
        mock_policy.category = None
        mock_policy.created_by = "admin"
        created_at = MagicMock()
        created_at.isoformat.return_value = "2025-01-01T00:00:00"
        updated_at = MagicMock()
        updated_at.isoformat.return_value = "2025-01-01T00:00:00"
        mock_policy.created_at = created_at
        mock_policy.updated_at = updated_at

        mock_db_session.execute.return_value.scalars.return_value.all.return_value = [mock_policy]
        mock_db_session.execute.return_value.scalar.return_value = 1

        resp = client.get("/policies", headers={"Authorization": "Bearer test"})
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["items"]) == 1
        assert data["items"][0]["rule_id"] == "delete_limit"
        assert data["items"][0]["action"] == "block"

    def test_list_policies_requires_auditor_role(self, client, override_get_current_user_mock):
        resp = client.get("/policies", headers={"Authorization": "Bearer test"})
        assert resp.status_code == 403

    def test_list_policies_auditor_allowed(self, client, override_get_current_auditor, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.scalars.return_value.all.return_value = []
        mock_db_session.execute.return_value.scalar.return_value = 0

        resp = client.get("/policies", headers={"Authorization": "Bearer test"})
        assert resp.status_code == 200

    def test_list_policies_all_endpoint(self, client, override_get_current_user, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.scalars.return_value.all.return_value = []
        mock_db_session.execute.return_value.scalar.return_value = 0

        resp = client.get("/policies/all", headers={"Authorization": "Bearer test"})
        assert resp.status_code == 200

    def test_list_policies_filter_by_tool(self, client, override_get_current_user, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.scalars.return_value.all.return_value = []
        mock_db_session.execute.return_value.scalar.return_value = 0

        resp = client.get("/policies?tool=database.delete", headers={"Authorization": "Bearer test"})
        assert resp.status_code == 200

    def test_list_policies_filter_search(self, client, override_get_current_user, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.scalars.return_value.all.return_value = []
        mock_db_session.execute.return_value.scalar.return_value = 0

        resp = client.get("/policies?search=delete", headers={"Authorization": "Bearer test"})
        assert resp.status_code == 200

    def test_list_policies_pagination(self, client, override_get_current_user, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.scalar.return_value = 50
        mock_db_session.execute.return_value.scalars.return_value.all.return_value = []

        resp = client.get("/policies?page=2&page_size=10", headers={"Authorization": "Bearer test"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["page"] == 2
        assert data["page_size"] == 10


class TestGetPolicy:
    def test_get_policy_found(self, client, override_get_current_user, override_get_db, mock_db_session):
        mock_policy = MagicMock()
        mock_policy.id = 1
        mock_policy.rule_id = "delete_limit"
        mock_policy.tool = "database.delete"
        mock_policy.condition = {"count": ">100"}
        mock_policy.action = "block"
        mock_policy.enabled = True
        mock_policy.version = 1
        mock_policy.description = None
        mock_policy.tags = None
        mock_policy.category = None
        mock_policy.created_by = "admin"
        created_at = MagicMock()
        created_at.isoformat.return_value = "2025-01-01T00:00:00"
        updated_at = MagicMock()
        updated_at.isoformat.return_value = "2025-01-01T00:00:00"
        mock_policy.created_at = created_at
        mock_policy.updated_at = updated_at
        mock_db_session.execute.return_value.scalar_one_or_none.return_value = mock_policy

        resp = client.get("/policies/1", headers={"Authorization": "Bearer test"})
        assert resp.status_code == 200
        assert resp.json()["rule_id"] == "delete_limit"

    def test_get_policy_not_found(self, client, override_get_current_user, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.scalar_one_or_none.return_value = None

        resp = client.get("/policies/999", headers={"Authorization": "Bearer test"})
        assert resp.status_code == 404


class TestCreatePolicy:
    def test_create_policy_success(self, client, override_get_current_user, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.scalar_one_or_none.return_value = None

        mock_policy = MagicMock()
        mock_policy.id = 10
        mock_policy.rule_id = "test_rule"
        mock_policy.tool = "database.delete"
        mock_policy.condition = {"count": ">50"}
        mock_policy.action = "block"
        mock_policy.enabled = True
        mock_policy.version = 1
        mock_policy.description = "Test policy"
        mock_policy.tags = None
        mock_policy.category = "testing"
        mock_policy.created_by = "admin"
        created_at = MagicMock()
        created_at.isoformat.return_value = "2025-01-01T00:00:00"
        updated_at = MagicMock()
        updated_at.isoformat.return_value = "2025-01-01T00:00:00"
        mock_policy.created_at = created_at
        mock_policy.updated_at = updated_at

        mock_db_session.add.return_value = None
        mock_db_session.commit.return_value = None
        mock_db_session.refresh.side_effect = lambda x: None

        with (
            patch("app.repositories.policy_repository.PolicyRepository.create", new_callable=AsyncMock) as mock_create,
        ):
            mock_create.return_value = mock_policy
            resp = client.post("/policies", json=SAMPLE_POLICY_CREATE, headers={"Authorization": "Bearer test"})

        assert resp.status_code == 201
        data = resp.json()
        assert data["rule_id"] == "test_rule"
        assert data["action"] == "block"

    def test_create_policy_duplicate_rule_id(self, client, override_get_current_user, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.scalar_one_or_none.return_value = MagicMock()

        resp = client.post("/policies", json=SAMPLE_POLICY_CREATE, headers={"Authorization": "Bearer test"})
        assert resp.status_code == 400

    def test_create_policy_missing_fields(self, client, override_get_current_user, override_get_db, mock_db_session):
        resp = client.post("/policies", json={}, headers={"Authorization": "Bearer test"})
        assert resp.status_code == 422

    def test_create_policy_invalid_action(self, client, override_get_current_user, override_get_db, mock_db_session):
        payload = {**SAMPLE_POLICY_CREATE, "action": "invalid_action"}
        mock_db_session.execute.return_value.scalar_one_or_none.return_value = None

        resp = client.post("/policies", json=payload, headers={"Authorization": "Bearer test"})
        assert resp.status_code == 400

    def test_create_policy_requires_admin(self, client, override_get_current_user_mock):
        resp = client.post("/policies", json=SAMPLE_POLICY_CREATE, headers={"Authorization": "Bearer test"})
        assert resp.status_code == 403


class TestUpdatePolicy:
    def test_update_policy_success(self, client, override_get_current_user, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.scalar_one_or_none.return_value = MagicMock()

        mock_updated = MagicMock()
        mock_updated.id = 1
        mock_updated.rule_id = "delete_limit"
        mock_updated.tool = "database.delete"
        mock_updated.condition = {"count": ">100"}
        mock_updated.action = "log_and_allow"
        mock_updated.enabled = True
        mock_updated.version = 2
        mock_updated.description = "Updated test policy"
        mock_updated.tags = None
        mock_updated.category = None
        mock_updated.created_by = "admin"
        created_at = MagicMock()
        created_at.isoformat.return_value = "2025-01-01T00:00:00"
        updated_at = MagicMock()
        updated_at.isoformat.return_value = "2025-01-01T00:00:00"
        mock_updated.created_at = created_at
        mock_updated.updated_at = updated_at

        with patch("app.repositories.policy_repository.PolicyRepository.update", new_callable=AsyncMock) as mock_update:
            mock_update.return_value = mock_updated
            resp = client.put("/policies/1", json=SAMPLE_POLICY_UPDATE, headers={"Authorization": "Bearer test"})

        assert resp.status_code == 200
        assert resp.json()["action"] == "log_and_allow"

    def test_update_policy_not_found(self, client, override_get_current_user, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.scalar_one_or_none.return_value = None

        resp = client.put("/policies/999", json=SAMPLE_POLICY_UPDATE, headers={"Authorization": "Bearer test"})
        assert resp.status_code == 404

    def test_update_policy_requires_admin(self, client, override_get_current_user_mock):
        resp = client.put("/policies/1", json=SAMPLE_POLICY_UPDATE, headers={"Authorization": "Bearer test"})
        assert resp.status_code == 403


class TestDeletePolicy:
    def test_delete_policy_success(self, client, override_get_current_user, override_get_db, mock_db_session):
        mock_policy = MagicMock()
        mock_policy.id = 1
        mock_policy.rule_id = "delete_limit"
        mock_db_session.execute.return_value.scalar_one_or_none.return_value = mock_policy

        resp = client.delete("/policies/1", headers={"Authorization": "Bearer test"})
        assert resp.status_code == 200
        assert "delete_limit" in resp.json()["message"]

    def test_delete_policy_not_found(self, client, override_get_current_user, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.scalar_one_or_none.return_value = None

        resp = client.delete("/policies/999", headers={"Authorization": "Bearer test"})
        assert resp.status_code == 404

    def test_delete_policy_requires_admin(self, client, override_get_current_user_mock):
        resp = client.delete("/policies/1", headers={"Authorization": "Bearer test"})
        assert resp.status_code == 403


class TestTogglePolicy:
    def test_toggle_enable(self, client, override_get_current_user, override_get_db, mock_db_session):
        mock_policy = MagicMock()
        mock_policy.enabled = False
        mock_policy.rule_id = "delete_limit"
        mock_db_session.execute.return_value.scalar_one_or_none.return_value = mock_policy

        resp = client.post("/policies/1/toggle", headers={"Authorization": "Bearer test"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["enabled"] is True

    def test_toggle_disable(self, client, override_get_current_user, override_get_db, mock_db_session):
        mock_policy = MagicMock()
        mock_policy.enabled = True
        mock_policy.rule_id = "delete_limit"
        mock_db_session.execute.return_value.scalar_one_or_none.return_value = mock_policy

        resp = client.post("/policies/1/toggle", headers={"Authorization": "Bearer test"})
        assert resp.status_code == 200
        assert resp.json()["enabled"] is False

    def test_toggle_not_found(self, client, override_get_current_user, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.scalar_one_or_none.return_value = None

        resp = client.post("/policies/999/toggle", headers={"Authorization": "Bearer test"})
        assert resp.status_code == 404

    def test_toggle_requires_admin(self, client, override_get_current_user_mock):
        resp = client.post("/policies/1/toggle", headers={"Authorization": "Bearer test"})
        assert resp.status_code == 403


class TestValidatePolicy:
    def test_validate_valid_policy(self, client, override_get_current_user, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.scalar_one_or_none.return_value = None

        resp = client.post("/policies/validate", json=SAMPLE_POLICY_CREATE, headers={"Authorization": "Bearer test"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["valid"] is True
        assert data["errors"] == []

    def test_validate_invalid_action(self, client, override_get_current_user, override_get_db, mock_db_session):
        payload = {**SAMPLE_POLICY_CREATE, "action": "bad_action"}
        mock_db_session.execute.return_value.scalar_one_or_none.return_value = None

        resp = client.post("/policies/validate", json=payload, headers={"Authorization": "Bearer test"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["valid"] is False

    def test_validate_missing_rule_id(self, client, override_get_current_user, override_get_db, mock_db_session):
        payload = {**SAMPLE_POLICY_CREATE, "rule_id": ""}
        mock_db_session.execute.return_value.scalar_one_or_none.return_value = None

        resp = client.post("/policies/validate", json=payload, headers={"Authorization": "Bearer test"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["valid"] is False

    def test_validate_missing_tool(self, client, override_get_current_user, override_get_db, mock_db_session):
        payload = {**SAMPLE_POLICY_CREATE, "tool": ""}
        mock_db_session.execute.return_value.scalar_one_or_none.return_value = None

        resp = client.post("/policies/validate", json=payload, headers={"Authorization": "Bearer test"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["valid"] is False

    def test_validate_unknown_tool_warning(self, client, override_get_current_user, override_get_db, mock_db_session):
        payload = {**SAMPLE_POLICY_CREATE, "tool": "unknown.tool"}
        mock_db_session.execute.return_value.scalar_one_or_none.return_value = None

        resp = client.post("/policies/validate", json=payload, headers={"Authorization": "Bearer test"})
        assert resp.status_code == 200
        assert len(resp.json()["warnings"]) > 0

    def test_validate_requires_admin(self, client, override_get_current_user_mock):
        resp = client.post("/policies/validate", json=SAMPLE_POLICY_CREATE, headers={"Authorization": "Bearer test"})
        assert resp.status_code == 403


class TestPolicyFilterOptions:
    def test_filter_options(self, client, override_get_current_user, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.all.return_value = [("database.delete",), ("email.send",)]

        resp = client.get("/policies/filters/options", headers={"Authorization": "Bearer test"})
        assert resp.status_code == 200
        data = resp.json()
        assert "tools" in data
        assert "categories" in data
        assert "actions" in data
        assert "block" in data["actions"]


class TestClonePolicy:
    def test_clone_policy_success(self, client, override_get_current_user, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.scalar_one_or_none.return_value = None

        mock_policy = MagicMock()
        mock_policy.id = 11
        mock_policy.rule_id = "delete_limit_clone"
        mock_policy.tool = "database.delete"
        mock_policy.condition = {"count": ">100"}
        mock_policy.action = "block"
        mock_policy.enabled = False
        mock_policy.version = 1
        mock_policy.description = None
        mock_policy.tags = None
        mock_policy.category = None
        mock_policy.created_by = "admin"
        created_at = MagicMock()
        created_at.isoformat.return_value = "2025-01-01T00:00:00"
        updated_at = MagicMock()
        updated_at.isoformat.return_value = "2025-01-01T00:00:00"
        mock_policy.created_at = created_at
        mock_policy.updated_at = updated_at

        mock_db_session.add.return_value = None
        mock_db_session.commit.return_value = None
        mock_db_session.refresh.side_effect = lambda x: None

        with (
            patch("app.repositories.policy_repository.PolicyRepository.get_by_rule_id", new_callable=AsyncMock) as mock_get,
            patch("app.repositories.policy_repository.PolicyRepository.create", new_callable=AsyncMock) as mock_create,
        ):
            mock_get.return_value = None
            mock_create.return_value = mock_policy
            mock_db_session.execute.return_value.scalar_one_or_none.return_value = MagicMock()

            resp = client.post("/policies/1/clone?new_rule_id=delete_limit_clone", headers={"Authorization": "Bearer test"})

        assert resp.status_code == 200
        assert resp.json()["rule_id"] == "delete_limit_clone"

    def test_clone_policy_not_found(self, client, override_get_current_user, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.scalar_one_or_none.return_value = None

        resp = client.post("/policies/999/clone", headers={"Authorization": "Bearer test"})
        assert resp.status_code == 404


class TestPolicyVersions:
    def test_get_versions(self, client, override_get_current_user, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.scalars.return_value.all.return_value = []

        mock_policy = MagicMock()
        mock_policy.id = 1
        mock_db_session.execute.return_value.scalar_one_or_none.return_value = mock_policy

        resp = client.get("/policies/1/versions", headers={"Authorization": "Bearer test"})
        assert resp.status_code == 200

    def test_get_versions_policy_not_found(self, client, override_get_current_user, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.scalar_one_or_none.return_value = None

        resp = client.get("/policies/999/versions", headers={"Authorization": "Bearer test"})
        assert resp.status_code == 404


class TestPolicyReload:
    def test_reload_policies(self, client, override_get_current_user, override_get_db, mock_db_session):
        mock_db_session.execute.return_value.scalars.return_value.all.return_value = []
        mock_db_session.execute.return_value.scalar.return_value = 0

        resp = client.post("/policies/reload", headers={"Authorization": "Bearer test"})
        assert resp.status_code == 200
        data = resp.json()
        assert "count" in data
        assert data["count"] > 0

    def test_reload_policies_requires_admin(self, client, override_get_current_user_mock):
        resp = client.post("/policies/reload", headers={"Authorization": "Bearer test"})
        assert resp.status_code == 403


class TestPolicyRBAC:
    def test_user_cannot_create(self, client, override_get_current_user_mock):
        resp = client.post("/policies", json=SAMPLE_POLICY_CREATE, headers={"Authorization": "Bearer test"})
        assert resp.status_code == 403

    def test_user_cannot_update(self, client, override_get_current_user_mock):
        resp = client.put("/policies/1", json=SAMPLE_POLICY_UPDATE, headers={"Authorization": "Bearer test"})
        assert resp.status_code == 403

    def test_user_cannot_delete(self, client, override_get_current_user_mock):
        resp = client.delete("/policies/1", headers={"Authorization": "Bearer test"})
        assert resp.status_code == 403

    def test_user_cannot_toggle(self, client, override_get_current_user_mock):
        resp = client.post("/policies/1/toggle", headers={"Authorization": "Bearer test"})
        assert resp.status_code == 403

    def test_user_cannot_reload(self, client, override_get_current_user_mock):
        resp = client.post("/policies/reload", headers={"Authorization": "Bearer test"})
        assert resp.status_code == 403

    def test_user_cannot_clone(self, client, override_get_current_user_mock):
        resp = client.post("/policies/1/clone", headers={"Authorization": "Bearer test"})
        assert resp.status_code == 403
