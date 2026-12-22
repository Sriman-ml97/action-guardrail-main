from pydantic import BaseModel
from typing import Any


class AgentChatRequest(BaseModel):
    provider: str = "openai"
    message: str


class ToolCallInfo(BaseModel):
    tool: str
    parameters: dict


class AgentChatResponse(BaseModel):
    response: str | None = None
    tool_call: ToolCallInfo | None = None
    guardrail_decision: str | None = None
    matched_rule: str | None = None
    execution_status: str | None = None
    reason: str | None = None
    result: dict[str, Any] | None = None
    request_id: int | None = None
    latency_seconds: float | None = None


class ProviderListResponse(BaseModel):
    providers: list[str]


class ToolInfoSchema(BaseModel):
    name: str
    description: str
    parameters: dict
