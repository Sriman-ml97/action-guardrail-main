from pydantic import BaseModel, Field
from typing import Any


class AuditSearchParams(BaseModel):
    search: str | None = None
    date_from: str | None = None
    date_to: str | None = None
    decision: str | None = None
    tool: str | None = None
    matched_rule: str | None = None
    user: str | None = None
    page: int = 1
    page_size: int = 20
    sort_by: str = "timestamp"
    sort_order: str = "desc"


class AuditDetailResponse(BaseModel):
    id: int
    timestamp: str = Field(..., examples=["2026-07-30T12:00:00+00:00"])
    tool: str = Field(..., examples=["database.delete"])
    parameters: dict = Field(..., examples=[{"count": 150}])
    decision: str = Field(..., examples=["block"])
    matched_rule: str | None = Field(None, examples=["delete_limit"])
    hitl_status: str | None = None
    execution_status: str | None = Field(None, examples=["blocked"])
    reason: str | None = Field(None, examples=["Delete exceeds configured threshold"])
    explanation: str | None = None
    user_id: int | None = None
    username: str | None = Field(None, examples=["admin"])
    latency_ms: int | None = None

    model_config = {"from_attributes": True}


class PaginatedAuditResponse(BaseModel):
    items: list[AuditDetailResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class AuditSummary(BaseModel):
    total: int = Field(..., examples=[1523])
    decisions: dict = Field(..., examples=[{"allow": 1200, "block": 200, "require_hitl": 123}])
    tools: dict = Field(..., examples=[{"database.delete": 800, "email.send": 723}])
    top_users: list[dict] = Field(..., examples=[[{"username": "admin", "count": 450}]])
    top_rules: list[dict] = Field(..., examples=[[{"rule": "delete_limit", "count": 200}]])
