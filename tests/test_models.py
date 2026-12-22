import pytest
from models.action import Action
from models.evaluation_result import EvaluationResult


class TestAction:
    def test_action_creation(self):
        action = Action(tool="database.delete", parameters={"count": 100})
        assert action.tool == "database.delete"
        assert action.parameters == {"count": 100}

    def test_action_with_empty_params(self):
        action = Action(tool="email.send", parameters={})
        assert action.tool == "email.send"
        assert action.parameters == {}


class TestEvaluationResult:
    def test_evaluation_result_block(self):
        result = EvaluationResult(outcome="block", matched_rule="delete_limit")
        assert result.outcome == "block"
        assert result.matched_rule == "delete_limit"
        assert result.explanation is None

    def test_evaluation_result_allow(self):
        result = EvaluationResult(outcome="allow", matched_rule=None)
        assert result.outcome == "allow"
        assert result.matched_rule is None

    def test_evaluation_result_with_explanation(self):
        result = EvaluationResult(
            outcome="block",
            matched_rule="delete_limit",
            explanation="Delete exceeds threshold",
        )
        assert result.explanation == "Delete exceeds threshold"
