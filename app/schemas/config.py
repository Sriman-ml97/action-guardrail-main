from pydantic import BaseModel
from typing import Any


class ConfigUpdate(BaseModel):
    value: Any


class ConfigResponse(BaseModel):
    key: str
    value: str
    value_type: str
    description: str | None = None
    updated_by: str | None = None
    updated_at: str | None = None

    model_config = {"from_attributes": True}


class SystemStatusResponse(BaseModel):
    database: str
    policy_engine: str
    llm_provider: str
    uptime_seconds: int
    version: str
    environment: str
    active_policies: int
    total_tools: int
    pending_hitl: int
