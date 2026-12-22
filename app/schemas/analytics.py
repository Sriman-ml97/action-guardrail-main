from pydantic import BaseModel


class AnalyticsOverview(BaseModel):
    total_requests: int
    allowed: int
    blocked: int
    hitl_pending: int
    log_and_allow: int
    most_triggered_policy: str | None = None
    most_used_tool: str | None = None
    most_active_user: str | None = None
    avg_evaluation_time_ms: float = 0
    policy_violations: int = 0


class ToolAnalytics(BaseModel):
    tool: str
    total: int
    allowed: int
    blocked: int
    hitl: int
    avg_latency_ms: float = 0


class PolicyAnalytics(BaseModel):
    rule_id: str
    tool: str
    action: str
    times_triggered: int


class UserAnalytics(BaseModel):
    username: str
    total_actions: int
    blocked: int
    allowed: int
    pending_hitl: int


class LatencyAnalytics(BaseModel):
    avg_ms: float
    p50_ms: float
    p95_ms: float
    p99_ms: float
    max_ms: float
    min_ms: float
    sample_count: int
