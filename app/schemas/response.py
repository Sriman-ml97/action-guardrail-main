from pydantic import BaseModel, Field
from typing import Any


class HealthResponse(BaseModel):
    status: str = Field(..., examples=["healthy"])
    version: str | None = Field(None, examples=["0.1.0"])
    environment: str | None = Field(None, examples=["development"])
    uptime_seconds: int | None = Field(None, examples=[3600])


class EvaluateResponse(BaseModel):
    decision: str = Field(..., examples=["allow", "block", "require_hitl", "log_and_allow"])
    matched_rule: str | None = Field(None, examples=["delete_limit"])
    reason: str = Field(..., examples=["Delete exceeds configured threshold"])


class ExecuteResponse(BaseModel):
    status: str = Field(..., examples=["executed", "pending", "blocked", "error"])
    decision: str | None = Field(None, examples=["allow"])
    result: dict[str, Any] | None = Field(None, examples=[{"success": True}])
    reason: str | None = Field(None, examples=["Action allowed"])
    request_id: int | None = Field(None, examples=[42])


class PolicySchema(BaseModel):
    id: str
    tool: str
    condition: dict
    action: str


class AuditEntrySchema(BaseModel):
    id: int
    timestamp: str
    tool: str
    parameters: dict
    decision: str
    matched_rule: str | None
    hitl_status: str | None
    execution_status: str | None
    reason: str | None


class HITLRequestSchema(BaseModel):
    id: int
    tool: str
    parameters: dict
    reason: str | None
    status: str
    requested_at: str
    reviewed_at: str | None
    reviewer: str | None
    decision: str | None


class ErrorResponse(BaseModel):
    detail: str
