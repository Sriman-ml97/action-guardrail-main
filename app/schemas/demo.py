from pydantic import BaseModel
from typing import Any


class DemoScenario(BaseModel):
    id: str
    name: str
    description: str
    action: str
    tool: str
    parameters: dict


class DemoStep(BaseModel):
    step: int
    action: str
    status: str
    decision: str
    matched_rule: str | None = None
    reason: str | None = None
    explanation: str | None = None
    result: dict[str, Any] | None = None


class DemoExecutionResult(BaseModel):
    scenario_id: str
    scenario_name: str
    steps: list[DemoStep]
    summary: dict
