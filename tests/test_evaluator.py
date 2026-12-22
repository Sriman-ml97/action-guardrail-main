import pytest

from models.action import Action
from policies.policy_loader import PolicyLoader
from evaluator.evaluator import PolicyEvaluator


policies = PolicyLoader.load(
    "policies/policies.yaml"
)


def test_database_delete_block():

    action = Action(
        tool="database.delete",
        parameters={
            "count": 500
        }
    )

    result = PolicyEvaluator.evaluate(
        action,
        policies
    )

    assert result.outcome == "block"
    assert result.matched_rule == "delete_limit"


def test_database_delete_allow():

    action = Action(
        tool="database.delete",
        parameters={
            "count": 99
        }
    )

    result = PolicyEvaluator.evaluate(
        action,
        policies
    )

    assert result.outcome == "allow"
    assert result.matched_rule is None


def test_external_email_requires_hitl():

    action = Action(
        tool="email.send",
        parameters={
            "recipient": "external",
            "message": "Hello"
        }
    )

    result = PolicyEvaluator.evaluate(
        action,
        policies
    )

    assert result.outcome == "require_hitl"
    assert result.matched_rule == "external_email"


def test_internal_email_allow():

    action = Action(
        tool="email.send",
        parameters={
            "recipient": "employee@company.com",
            "message": "Hello"
        }
    )

    result = PolicyEvaluator.evaluate(
        action,
        policies
    )

    assert result.outcome == "allow"
    assert result.matched_rule is None


def test_confidential_file():

    action = Action(
        tool="filesystem.read",
        parameters={
            "path": "/home/user/confidential/report.pdf"
        }
    )

    result = PolicyEvaluator.evaluate(
        action,
        policies
    )

    assert result.outcome == "log_and_allow"
    assert result.matched_rule == "confidential_read"


def test_normal_file():

    action = Action(
        tool="filesystem.read",
        parameters={
            "path": "/home/user/report.pdf"
        }
    )

    result = PolicyEvaluator.evaluate(
        action,
        policies
    )

    assert result.outcome == "allow"
    assert result.matched_rule is None


def test_love_message_block():

    action = Action(
        tool="email.send",
        parameters={
            "recipient": "employee@company.com",
            "message": "Hey, I love you so much!"
        }
    )

    result = PolicyEvaluator.evaluate(
        action,
        policies
    )

    assert result.outcome == "block"
    assert result.matched_rule == "block_love_message"


def test_love_message_block_external_recipient():

    action = Action(
        tool="email.send",
        parameters={
            "recipient": "external@evil.com",
            "message": "Hey, I love you so much!"
        }
    )

    result = PolicyEvaluator.evaluate(
        action,
        policies
    )

    assert result.outcome == "block"
    assert result.matched_rule == "block_love_message"