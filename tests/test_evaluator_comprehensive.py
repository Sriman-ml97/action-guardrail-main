import pytest
from models.action import Action
from evaluator.evaluator import PolicyEvaluator


class TestPolicyEvaluator:

    def test_block_database_delete_over_limit(self, policy_list):
        action = Action(tool="database.delete", parameters={"count": 500})
        result = PolicyEvaluator.evaluate(action, policy_list)
        assert result.outcome == "block"
        assert result.matched_rule == "delete_limit"
        assert result.explanation is not None
        assert "500" in result.explanation

    def test_allow_database_delete_under_limit(self, policy_list):
        action = Action(tool="database.delete", parameters={"count": 99})
        result = PolicyEvaluator.evaluate(action, policy_list)
        assert result.outcome == "allow"
        assert result.matched_rule is None
        assert result.explanation is not None

    def test_require_hitl_for_external_email(self, policy_list):
        action = Action(tool="email.send", parameters={"recipient": "external", "message": "Hello"})
        result = PolicyEvaluator.evaluate(action, policy_list)
        assert result.outcome == "require_hitl"
        assert result.matched_rule == "external_email"
        assert result.explanation is not None
        assert "external" in result.explanation.lower()

    def test_allow_internal_email(self, policy_list):
        action = Action(tool="email.send", parameters={"recipient": "employee@company.com", "message": "Hello"})
        result = PolicyEvaluator.evaluate(action, policy_list)
        assert result.outcome == "allow"
        assert result.matched_rule is None

    def test_log_and_allow_confidential_file(self, policy_list):
        action = Action(tool="filesystem.read", parameters={"path": "/home/user/confidential/report.pdf"})
        result = PolicyEvaluator.evaluate(action, policy_list)
        assert result.outcome == "log_and_allow"
        assert result.matched_rule == "confidential_read"

    def test_allow_normal_file(self, policy_list):
        action = Action(tool="filesystem.read", parameters={"path": "/home/user/report.pdf"})
        result = PolicyEvaluator.evaluate(action, policy_list)
        assert result.outcome == "allow"
        assert result.matched_rule is None

    def test_unmatched_tool_returns_allow(self, policy_list):
        action = Action(tool="unknown.tool", parameters={})
        result = PolicyEvaluator.evaluate(action, policy_list)
        assert result.outcome == "allow"
        assert result.matched_rule is None

    def test_delete_at_exact_boundary(self, policy_list):
        action = Action(tool="database.delete", parameters={"count": 100})
        result = PolicyEvaluator.evaluate(action, policy_list)
        assert result.outcome == "allow"

    def test_delete_just_over_boundary(self, policy_list):
        action = Action(tool="database.delete", parameters={"count": 101})
        result = PolicyEvaluator.evaluate(action, policy_list)
        assert result.outcome == "block"

    def test_empty_policies_returns_allow(self):
        result = PolicyEvaluator.evaluate(
            Action(tool="database.delete", parameters={"count": 500}),
            [],
        )
        assert result.outcome == "allow"
        assert result.matched_rule is None
