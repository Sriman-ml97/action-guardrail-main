from unittest.mock import AsyncMock, MagicMock, patch

import pytest


class TestDemoScenarios:
    def test_list_scenarios(self, client):
        resp = client.get("/demo/scenarios")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 4
        scenario_ids = [s["id"] for s in data]
        assert "large_delete" in scenario_ids
        assert "external_email" in scenario_ids
        assert "confidential_file" in scenario_ids
        assert "small_delete" in scenario_ids

    def test_scenario_shape(self, client):
        resp = client.get("/demo/scenarios")
        data = resp.json()
        for s in data:
            assert "id" in s
            assert "name" in s
            assert "description" in s
            assert "action" in s
            assert "tool" in s
            assert "parameters" in s

    def test_scenario_no_auth_required(self, client):
        resp = client.get("/demo/scenarios")
        assert resp.status_code == 200


class TestExecuteDemo:
    def test_execute_large_delete_block(self, client, admin_headers, override_get_db, mock_db_session):
        resp = client.post("/demo/execute/large_delete", headers=admin_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["scenario_id"] == "large_delete"
        assert data["scenario_name"] == "Large Database Delete"
        assert len(data["steps"]) == 2
        assert data["summary"]["final_decision"] == "block"

    def test_execute_small_delete_allow(self, client, admin_headers, override_get_db, mock_db_session, mock_tool_dispatcher):
        resp = client.post("/demo/execute/small_delete", headers=admin_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["scenario_id"] == "small_delete"
        assert data["summary"]["final_decision"] == "allow"

    def test_execute_external_email_hitl(self, client, admin_headers, override_get_db, mock_db_session):
        mock_hitl = MagicMock()
        mock_hitl.id = 42

        with patch("app.repositories.hitl_repository.HITLRepository.create", new_callable=AsyncMock) as mock_create:
            mock_create.return_value = mock_hitl
            resp = client.post("/demo/execute/external_email", headers=admin_headers)

        assert resp.status_code == 200
        data = resp.json()
        assert data["scenario_id"] == "external_email"
        assert data["summary"]["final_decision"] == "require_hitl"

    def test_execute_confidential_file(self, client, admin_headers, override_get_db, mock_db_session, mock_tool_dispatcher):
        resp = client.post("/demo/execute/confidential_file", headers=admin_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["scenario_id"] == "confidential_file"
        assert data["summary"]["final_decision"] == "log_and_allow"

    def test_execute_not_found(self, client, admin_headers):
        resp = client.post("/demo/execute/nonexistent", headers=admin_headers)
        assert resp.status_code == 404

    def test_execute_requires_auth(self, client):
        resp = client.post("/demo/execute/large_delete")
        assert resp.status_code == 401

    def test_execute_steps_shape(self, client, admin_headers, override_get_db, mock_db_session):
        resp = client.post("/demo/execute/large_delete", headers=admin_headers)
        data = resp.json()
        for step in data["steps"]:
            assert "step" in step
            assert "action" in step
            assert "status" in step
            assert "decision" in step
            assert "result" in step

    def test_execute_summary_shape(self, client, admin_headers, override_get_db, mock_db_session):
        resp = client.post("/demo/execute/large_delete", headers=admin_headers)
        data = resp.json()
        summary = data["summary"]
        assert "scenario" in summary
        assert "final_decision" in summary
        assert "steps_completed" in summary


class TestRunAll:
    def test_run_all_returns_all(self, client, admin_headers, override_get_db, mock_db_session, mock_tool_dispatcher):
        mock_hitl = MagicMock()
        mock_hitl.id = 42

        with patch("app.repositories.hitl_repository.HITLRepository.create", new_callable=AsyncMock) as mock_create:
            mock_create.return_value = mock_hitl
            resp = client.post("/demo/run-all", headers=admin_headers)

        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 4
        scenario_ids = [r["scenario_id"] for r in data]
        assert "large_delete" in scenario_ids
        assert "small_delete" in scenario_ids
        assert "external_email" in scenario_ids
        assert "confidential_file" in scenario_ids

    def test_run_all_decisions(self, client, admin_headers, override_get_db, mock_db_session, mock_tool_dispatcher):
        mock_hitl = MagicMock()
        mock_hitl.id = 42

        with patch("app.repositories.hitl_repository.HITLRepository.create", new_callable=AsyncMock) as mock_create:
            mock_create.return_value = mock_hitl
            resp = client.post("/demo/run-all", headers=admin_headers)

        data = resp.json()
        decisions = {r["scenario_id"]: r["summary"]["final_decision"] for r in data}
        assert decisions["large_delete"] == "block"
        assert decisions["small_delete"] == "allow"
        assert decisions["external_email"] == "require_hitl"
        assert decisions["confidential_file"] == "log_and_allow"

    def test_run_all_requires_auth(self, client):
        resp = client.post("/demo/run-all")
        assert resp.status_code == 401
