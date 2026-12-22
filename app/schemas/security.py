from pydantic import BaseModel
from typing import Any


class SecurityEventResponse(BaseModel):
    id: int
    event_type: str
    severity: str
    username: str | None = None
    ip_address: str | None = None
    user_agent: str | None = None
    details: dict[str, Any] | None = None
    created_at: str

    model_config = {"from_attributes": True}


class SecurityOverview(BaseModel):
    total_events: int
    failed_logins: int
    blocked_requests: int
    unauthorized_access: int
    suspicious_activity: int
    recent_events: list[SecurityEventResponse]
