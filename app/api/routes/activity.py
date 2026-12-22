from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user, require_admin
from app.models.user import User
from app.schemas.activity import ActivityResponse, ActivityTimelineResponse
from app.repositories.activity_repository import ActivityRepository
from app.database.session import get_db

router = APIRouter(prefix="/activity", tags=["Activity"])


@router.get("/me", response_model=ActivityTimelineResponse)
async def my_activity(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    items, total = await ActivityRepository.list_by_user(db, current_user.id, limit=limit, offset=offset)
    return ActivityTimelineResponse(
        items=[
            ActivityResponse(
                id=a.id, user_id=a.user_id, username=a.username,
                action=a.action, resource=a.resource, details=a.details,
                ip_address=a.ip_address,
                created_at=a.created_at.isoformat() if a.created_at else "",
            )
            for a in items
        ],
        total=total,
    )


@router.get("/user/{user_id}", response_model=ActivityTimelineResponse)
async def user_activity(
    user_id: int,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    items, total = await ActivityRepository.list_by_user(db, user_id, limit=limit, offset=offset)
    return ActivityTimelineResponse(
        items=[
            ActivityResponse(
                id=a.id, user_id=a.user_id, username=a.username,
                action=a.action, resource=a.resource, details=a.details,
                ip_address=a.ip_address,
                created_at=a.created_at.isoformat() if a.created_at else "",
            )
            for a in items
        ],
        total=total,
    )


@router.get("/all", response_model=ActivityTimelineResponse)
async def all_activity(
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    items, total = await ActivityRepository.list_all(db, limit=limit, offset=offset)
    return ActivityTimelineResponse(
        items=[
            ActivityResponse(
                id=a.id, user_id=a.user_id, username=a.username,
                action=a.action, resource=a.resource, details=a.details,
                ip_address=a.ip_address,
                created_at=a.created_at.isoformat() if a.created_at else "",
            )
            for a in items
        ],
        total=total,
    )
