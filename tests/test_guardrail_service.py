from unittest.mock import patch, MagicMock
import pytest
from app.services.guardrail_service import GuardrailService, _reason_from_rule


class TestReasonFromRule:
    def test_known_rule_returns_mapped_reason(self):
        reason = _reason_from_rule("delete_limit")
        assert "threshold" in reason

    def test_unknown_rule_returns_generic(self):
        reason = _reason_from_rule("custom_rule")
        assert "custom_rule" in reason

    def test_none_rule_returns_default(self):
        reason = _reason_from_rule(None)
        assert "allowed" in reason


class TestGuardrailService:
    def test_evaluate_block(self):
        service = GuardrailService()
        result = service.evaluate("database.delete", {"count": 500})
        assert result.outcome == "block"
        assert result.matched_rule == "delete_limit"

    def test_evaluate_allow(self):
        service = GuardrailService()
        result = service.evaluate("database.delete", {"count": 5})
        assert result.outcome == "allow"
        assert result.matched_rule is None

    def test_evaluate_hitl(self):
        service = GuardrailService()
        result = service.evaluate("email.send", {"recipient": "external", "message": "Hello"})
        assert result.outcome == "require_hitl"

    def test_evaluate_log_and_allow(self):
        service = GuardrailService()
        result = service.evaluate("filesystem.read", {"path": "/home/user/confidential/report.pdf"})
        assert result.outcome == "log_and_allow"
