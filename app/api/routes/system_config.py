import time

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import require_admin
from app.models.user import User
from app.models.policy import PolicyModel
from app.schemas.config import ConfigUpdate, ConfigResponse, SystemStatusResponse
from app.repositories.config_repository import ConfigRepository
from app.repositories.tool_repository import ToolRepository
from app.database.session import get_db
from app.core.config import settings
from app.core.ready import readiness

router = APIRouter(prefix="/admin", tags=["Admin"])

START_TIME = time.time()


@router.get("/config", response_model=list[ConfigResponse])
async def get_all_config(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    configs = await ConfigRepository.get_all(db)
    return [
        ConfigResponse(
            key=c.key, value=c.value, value_type=c.value_type,
            description=c.description, updated_by=c.updated_by,
            updated_at=c.updated_at.isoformat() if c.updated_at else None,
        )
        for c in configs
    ]


@router.get("/config/{key}", response_model=ConfigResponse)
async def get_config(
    key: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    config = await ConfigRepository.get(db, key)
    if not config:
        raise HTTPException(status_code=404, detail=f"Config '{key}' not found")
    return ConfigResponse(
        key=config.key, value=config.value, value_type=config.value_type,
        description=config.description, updated_by=config.updated_by,
        updated_at=config.updated_at.isoformat() if config.updated_at else None,
    )


@router.put("/config/{key}", response_model=ConfigResponse)
async def update_config(
    key: str,
    body: ConfigUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    config = await ConfigRepository.set(db, key, str(body.value), updated_by=current_user.username)
    return ConfigResponse(
        key=config.key, value=config.value, value_type=config.value_type,
        description=config.description, updated_by=config.updated_by,
        updated_at=config.updated_at.isoformat() if config.updated_at else None,
    )


@router.get("/status", response_model=SystemStatusResponse)
async def system_status(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    from app.repositories.hitl_repository import HITLRepository

    enabled_tools = await ToolRepository.get_enabled_count(db)
    pending_hitl = len(await HITLRepository.list_pending(db))
    active_policies = 0
    try:
        from app.repositories.policy_repository import PolicyRepository
        items, _ = await PolicyRepository.list(db, enabled_only=True, page_size=1)
        active_policies_result = await db.execute(
            select(PolicyModel).where(PolicyModel.enabled.is_(True))
        )
        active_policies = len(active_policies_result.scalars().all())
    except Exception:
        pass

    return SystemStatusResponse(
        database=readiness.database,
        policy_engine=readiness.policy_engine,
        llm_provider=readiness.llm_provider,
        uptime_seconds=round(time.time() - START_TIME),
        version=settings.app_version,
        environment=settings.app_env,
        active_policies=active_policies,
        total_tools=enabled_tools,
        pending_hitl=pending_hitl,
    )
