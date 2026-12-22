from dataclasses import dataclass


@dataclass
class EvaluationResult:
    """
    Represents the result of evaluating an action against a policy.
    """

    outcome: str
    matched_rule: str | None = None
    explanation: str | None = None