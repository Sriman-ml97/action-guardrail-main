from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import require_admin, require_auditor, get_current_user
from app.models.user import User
from app.schemas.response import PolicySchema
from app.schemas.policy import (
    PolicyCreate, PolicyUpdate, PolicyResponse, PolicyVersionResponse,
    PolicyCompareResponse, PolicyValidationResult,
)
from app.repositories.policy_repository import PolicyRepository
from app.repositories.activity_repository import ActivityRepository
from app.services.policy_service import PolicyValidationService
from app.database.session import get_db
from app.core.metrics import metrics
from app.models.policy import PolicyModel

router = APIRouter(tags=["Policies"])


def _policy_to_response(p: PolicyModel) -> PolicyResponse:
    return PolicyResponse(
        id=p.id,
        rule_id=p.rule_id,
        tool=p.tool,
        condition=p.condition,
        action=p.action,
        enabled=p.enabled,
        version=p.version,
        description=p.description,
        tags=p.tags,
        category=p.category,
        created_by=p.created_by,
        created_at=p.created_at.isoformat() if p.created_at else "",
        updated_at=p.updated_at.isoformat() if p.updated_at else "",
    )


@router.get("/policies")
async def list_policies(
    search: str | None = Query(None),
    tool: str | None = Query(None),
    action: str | None = Query(None),
    category: str | None = Query(None),
    enabled: bool | None = Query(None),
    sort_by: str = "created_at",
    sort_order: str = "desc",
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auditor),
):
    items, total = await PolicyRepository.list(
        db,
        enabled_only=enabled if enabled is not None else False,
        search=search,
        tool=tool,
        action=action,
        category=category,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        page_size=page_size,
    )
    return {
        "items": [_policy_to_response(p) for p in items],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
    }


@router.get("/policies/all", response_model=list[PolicyResponse])
async def list_all_policies(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auditor),
):
    items, _ = await PolicyRepository.list(db, enabled_only=False, page_size=1000)
    return [_policy_to_response(p) for p in items]


@router.get("/policies/{policy_id}", response_model=PolicyResponse)
async def get_policy(
    policy_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auditor),
):
    policy = await PolicyRepository.get(db, policy_id)
    if not policy:
        raise HTTPException(status_code=404, detail="Policy not found")
    return _policy_to_response(policy)


@router.post("/policies", response_model=PolicyResponse, status_code=201)
async def create_policy(
    body: PolicyCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    validation = await PolicyValidationService.validate(body.model_dump(), db)
    if not validation.valid:
        raise HTTPException(status_code=400, detail={
            "message": "Policy validation failed",
            "errors": [e.model_dump() for e in validation.errors],
            "warnings": validation.warnings,
        })

    policy = await PolicyRepository.create(db, {
        "rule_id": body.rule_id,
        "tool": body.tool,
        "condition": body.condition,
        "action": body.action,
        "description": body.description,
        "tags": body.tags,
        "category": body.category,
        "enabled": body.enabled,
        "created_by": current_user.username,
    })

    metrics.inc_evaluations()

    await ActivityRepository.create(
        db,
        user_id=current_user.id,
        username=current_user.username,
        action="policy.created",
        resource=f"policy:{policy.rule_id}",
        details={"rule_id": policy.rule_id, "tool": policy.tool, "action": policy.action},
    )

    return _policy_to_response(policy)


@router.put("/policies/{policy_id}", response_model=PolicyResponse)
async def update_policy(
    policy_id: int,
    body: PolicyUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    policy = await PolicyRepository.get(db, policy_id)
    if not policy:
        raise HTTPException(status_code=404, detail="Policy not found")

    validation = PolicyValidationService.validate_update(body.model_dump(exclude_none=True))
    if not validation.valid:
        raise HTTPException(status_code=400, detail={
            "message": "Policy validation failed",
            "errors": [e.model_dump() for e in validation.errors],
            "warnings": validation.warnings,
        })

    update_data = body.model_dump(exclude_none=True)
    update_data["updated_by"] = current_user.username
    policy = await PolicyRepository.update(db, policy, update_data)

    await ActivityRepository.create(
        db,
        user_id=current_user.id,
        username=current_user.username,
        action="policy.updated",
        resource=f"policy:{policy.rule_id}",
        details={"rule_id": policy.rule_id, "version": policy.version},
    )

    return _policy_to_response(policy)


@router.delete("/policies/{policy_id}")
async def delete_policy(
    policy_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    policy = await PolicyRepository.get(db, policy_id)
    if not policy:
        raise HTTPException(status_code=404, detail="Policy not found")

    rule_id = policy.rule_id
    await PolicyRepository.delete(db, policy)

    await ActivityRepository.create(
        db,
        user_id=current_user.id,
        username=current_user.username,
        action="policy.deleted",
        resource=f"policy:{rule_id}",
        details={"rule_id": rule_id},
    )

    return {"message": f"Policy '{rule_id}' deleted"}


@router.post("/policies/{policy_id}/toggle")
async def toggle_policy(
    policy_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    policy = await PolicyRepository.get(db, policy_id)
    if not policy:
        raise HTTPException(status_code=404, detail="Policy not found")

    policy.enabled = not policy.enabled
    await db.commit()
    await db.refresh(policy)

    status = "enabled" if policy.enabled else "disabled"
    await ActivityRepository.create(
        db,
        user_id=current_user.id,
        username=current_user.username,
        action=f"policy.{status}",
        resource=f"policy:{policy.rule_id}",
        details={"rule_id": policy.rule_id},
    )

    return {"rule_id": policy.rule_id, "enabled": policy.enabled}


@router.post("/policies/{policy_id}/clone", response_model=PolicyResponse)
async def clone_policy(
    policy_id: int,
    new_rule_id: str | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    policy = await PolicyRepository.get(db, policy_id)
    if not policy:
        raise HTTPException(status_code=404, detail="Policy not found")

    clone_id = new_rule_id or f"{policy.rule_id}_clone"

    if await PolicyRepository.get_by_rule_id(db, clone_id):
        raise HTTPException(status_code=409, detail=f"Rule ID '{clone_id}' already exists")

    cloned = await PolicyRepository.create(db, {
        "rule_id": clone_id,
        "tool": policy.tool,
        "condition": policy.condition,
        "action": policy.action,
        "description": policy.description,
        "tags": policy.tags,
        "category": policy.category,
        "enabled": False,
        "created_by": current_user.username,
    })

    await ActivityRepository.create(
        db,
        user_id=current_user.id,
        username=current_user.username,
        action="policy.cloned",
        resource=f"policy:{clone_id}",
        details={"source": policy.rule_id},
    )

    return _policy_to_response(cloned)


@router.get("/policies/{policy_id}/versions", response_model=list[PolicyVersionResponse])
async def get_policy_versions(
    policy_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auditor),
):
    policy = await PolicyRepository.get(db, policy_id)
    if not policy:
        raise HTTPException(status_code=404, detail="Policy not found")

    versions = await PolicyRepository.get_versions(db, policy_id)
    return [
        PolicyVersionResponse(
            id=v.id,
            policy_id=v.policy_id,
            version=v.version,
            rule_id=v.rule_id,
            tool=v.tool,
            condition=v.condition,
            action=v.action,
            enabled=v.enabled,
            description=v.description,
            tags=v.tags,
            category=v.category,
            created_by=v.created_by,
            change_comment=v.change_comment,
            created_at=v.created_at.isoformat() if v.created_at else "",
        )
        for v in versions
    ]


@router.post("/policies/{policy_id}/rollback/{version_id}", response_model=PolicyResponse)
async def rollback_policy(
    policy_id: int,
    version_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    policy = await PolicyRepository.get(db, policy_id)
    if not policy:
        raise HTTPException(status_code=404, detail="Policy not found")

    target_version = await PolicyRepository.get_version(db, version_id)
    if not target_version or target_version.policy_id != policy_id:
        raise HTTPException(status_code=404, detail="Version not found")

    policy = await PolicyRepository.rollback(db, policy, target_version)

    await ActivityRepository.create(
        db,
        user_id=current_user.id,
        username=current_user.username,
        action="policy.rollback",
        resource=f"policy:{policy.rule_id}",
        details={"rule_id": policy.rule_id, "rolled_back_to": target_version.version},
    )

    return _policy_to_response(policy)


@router.get("/policies/{policy_id}/compare/{version_a_id}/{version_b_id}", response_model=PolicyCompareResponse)
async def compare_policy_versions(
    policy_id: int,
    version_a_id: int,
    version_b_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auditor),
):
    v_a = await PolicyRepository.get_version(db, version_a_id)
    v_b = await PolicyRepository.get_version(db, version_b_id)

    if not v_a or not v_b:
        raise HTTPException(status_code=404, detail="Version not found")

    if v_a.policy_id != policy_id or v_b.policy_id != policy_id:
        raise HTTPException(status_code=400, detail="Versions must belong to the same policy")

    differences = []
    for field in ["rule_id", "tool", "condition", "action", "enabled", "description"]:
        val_a = getattr(v_a, field)
        val_b = getattr(v_b, field)
        if val_a != val_b:
            differences.append({"field": field, "from": val_a, "to": val_b})

    def _to_resp(v):
        return PolicyVersionResponse(
            id=v.id, policy_id=v.policy_id, version=v.version,
            rule_id=v.rule_id, tool=v.tool, condition=v.condition,
            action=v.action, enabled=v.enabled, description=v.description,
            tags=v.tags, category=v.category, created_by=v.created_by,
            change_comment=v.change_comment,
            created_at=v.created_at.isoformat() if v.created_at else "",
        )

    return PolicyCompareResponse(version_a=_to_resp(v_a), version_b=_to_resp(v_b), differences=differences)


@router.post("/policies/validate", response_model=PolicyValidationResult)
async def validate_policy(
    body: PolicyCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    return await PolicyValidationService.validate(body.model_dump(), db)


@router.post("/policies/reload")
async def reload_policies(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    from app.main import guardrail_service

    db_policies = await PolicyRepository.reload(db)
    guardrail_service.set_policies_from_db(db_policies)

    await ActivityRepository.create(
        db,
        user_id=current_user.id,
        username=current_user.username,
        action="policy.reload",
        resource="policies",
        details={"count": len(guardrail_service.policies)},
    )

    return {"message": f"Reloaded {len(guardrail_service.policies)} policies", "count": len(guardrail_service.policies)}


@router.get("/policies/filters/options")
async def get_policy_filter_options(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_auditor),
):
    tools = await PolicyRepository.get_tools_list(db)
    categories = await PolicyRepository.get_categories_list(db)
    return {"tools": tools, "categories": categories, "actions": ["allow", "block", "require_hitl", "log_and_allow"]}
