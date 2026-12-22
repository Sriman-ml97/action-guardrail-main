from pydantic import BaseModel
from typing import Any


class PolicyCreate(BaseModel):
    rule_id: str
    tool: str
    condition: dict
    action: str
    description: str | None = None
    tags: list[str] | None = None
    category: str | None = None
    enabled: bool = True


class PolicyUpdate(BaseModel):
    tool: str | None = None
    condition: dict | None = None
    action: str | None = None
    description: str | None = None
    tags: list[str] | None = None
    category: str | None = None
    enabled: bool | None = None
    change_comment: str | None = None


class PolicyResponse(BaseModel):
    id: int
    rule_id: str
    tool: str
    condition: dict
    action: str
    enabled: bool
    version: int
    description: str | None = None
    tags: list | None = None
    category: str | None = None
    created_by: str | None = None
    created_at: str
    updated_at: str

    model_config = {"from_attributes": True}


class PolicyVersionResponse(BaseModel):
    id: int
    policy_id: int
    version: int
    rule_id: str
    tool: str
    condition: dict
    action: str
    enabled: bool
    description: str | None = None
    tags: list | None = None
    category: str | None = None
    created_by: str | None = None
    change_comment: str | None = None
    created_at: str

    model_config = {"from_attributes": True}


class PolicyCompareResponse(BaseModel):
    version_a: PolicyVersionResponse
    version_b: PolicyVersionResponse
    differences: list[dict]


class ValidationError(BaseModel):
    field: str
    message: str


class PolicyValidationResult(BaseModel):
    valid: bool
    errors: list[ValidationError] = []
    warnings: list[str] = []
