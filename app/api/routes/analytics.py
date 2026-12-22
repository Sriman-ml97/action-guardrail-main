from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import require_admin
from app.database.session import get_db
from app.repositories.analytics_repository import AnalyticsRepository
from app.schemas.analytics import (
    AnalyticsOverview, ToolAnalytics, PolicyAnalytics,
    UserAnalytics, LatencyAnalytics,
)

router = APIRouter(prefix="/analytics", tags=["Analytics"], dependencies=[Depends(require_admin)])


@router.get("/overview", response_model=AnalyticsOverview)
async def analytics_overview(db: AsyncSession = Depends(get_db)):
    data = await AnalyticsRepository.get_overview(db)
    return AnalyticsOverview(**data)


@router.get("/tools", response_model=list[ToolAnalytics])
async def analytics_tools(db: AsyncSession = Depends(get_db)):
    data = await AnalyticsRepository.get_tool_analytics(db)
    return [ToolAnalytics(**d) for d in data]


@router.get("/policies", response_model=list[PolicyAnalytics])
async def analytics_policies(db: AsyncSession = Depends(get_db)):
    data = await AnalyticsRepository.get_policy_analytics(db)
    return [PolicyAnalytics(**d) for d in data]


@router.get("/users", response_model=list[UserAnalytics])
async def analytics_users(db: AsyncSession = Depends(get_db)):
    data = await AnalyticsRepository.get_user_analytics(db)
    return [UserAnalytics(**d) for d in data]


@router.get("/latency", response_model=LatencyAnalytics)
async def analytics_latency(db: AsyncSession = Depends(get_db)):
    data = await AnalyticsRepository.get_latency_analytics(db)
    return LatencyAnalytics(**data)
