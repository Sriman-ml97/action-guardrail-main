from pydantic import BaseModel
from typing import Any


class ActivityResponse(BaseModel):
    id: int
    user_id: int
    username: str
    action: str
    resource: str | None = None
    details: dict[str, Any] | None = None
    ip_address: str | None = None
    created_at: str

    model_config = {"from_attributes": True}


class ActivityTimelineResponse(BaseModel):
    items: list[ActivityResponse]
    total: int
