from dataclasses import dataclass


@dataclass
class Policy:
    """
    Represents a single guardrail policy loaded from YAML.
    """

    id: str
    tool: str
    condition: dict
    action: str