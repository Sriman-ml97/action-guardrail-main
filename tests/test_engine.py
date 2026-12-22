from models.action import Action
from policies.policy_loader import PolicyLoader
from simulator.engine import SimulationEngine


policies = PolicyLoader.load(
    "policies/policies.yaml"
)

engine = SimulationEngine(policies)


def test_engine_block():

    action = Action(
        tool="database.delete",
        parameters={
            "count": 500
        }
    )

    result = engine.dry_run(
        action
    )

    assert result.outcome == "block"


def test_engine_allow():

    action = Action(
        tool="database.delete",
        parameters={
            "count": 50
        }
    )

    result = engine.dry_run(
        action
    )

    assert result.outcome == "allow"


def test_engine_hitl():

    action = Action(
        tool="email.send",
        parameters={
            "recipient": "external",
            "message": "Hello"
        }
    )

    result = engine.dry_run(
        action
    )

    assert result.outcome == "require_hitl"


def test_engine_log_and_allow():

    action = Action(
        tool="filesystem.read",
        parameters={
            "path": "/home/confidential/report.pdf"
        }
    )

    result = engine.dry_run(
        action
    )

    assert result.outcome == "log_and_allow"