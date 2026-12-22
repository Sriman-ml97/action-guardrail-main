from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import require_admin
from app.models.user import User
from app.schemas.security import SecurityEventResponse, SecurityOverview
from app.repositories.security_repository import SecurityRepository
from app.database.session import get_db

router = APIRouter(prefix="/security", tags=["Security"], dependencies=[Depends(require_admin)])


@router.get("/events", response_model=list[SecurityEventResponse])
async def list_security_events(
    event_type: str | None = Query(None),
    severity: str | None = Query(None),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    items, _ = await SecurityRepository.list(db, event_type=event_type, severity=severity, limit=limit, offset=offset)
    return [
        SecurityEventResponse(
            id=e.id, event_type=e.event_type, severity=e.severity,
            username=e.username, ip_address=e.ip_address,
            user_agent=e.user_agent, details=e.details,
            created_at=e.created_at.isoformat() if e.created_at else "",
        )
        for e in items
    ]


@router.get("/overview", response_model=SecurityOverview)
async def security_overview(
    db: AsyncSession = Depends(get_db),
):
    overview = await SecurityRepository.get_overview(db)
    overview["recent_events"] = [
        SecurityEventResponse(
            id=e.id, event_type=e.event_type, severity=e.severity,
            username=e.username, ip_address=e.ip_address,
            user_agent=e.user_agent, details=e.details,
            created_at=e.created_at.isoformat() if e.created_at else "",
        )
        for e in overview["recent_events"]
    ]
    return SecurityOverview(**overview)
