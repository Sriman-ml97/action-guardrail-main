from __future__ import annotations
from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user_activity import UserActivity


class ActivityRepository:

    @staticmethod
    async def create(
        db: AsyncSession,
        user_id: int,
        username: str,
        action: str,
        resource: str | None = None,
        details: dict | None = None,
        ip_address: str | None = None,
    ) -> UserActivity:
        entry = UserActivity(
            user_id=user_id,
            username=username,
            action=action,
            resource=resource,
            details=details,
            ip_address=ip_address,
        )
        db.add(entry)
        await db.commit()
        await db.refresh(entry)
        return entry

    @staticmethod
    async def list_by_user(
        db: AsyncSession,
        user_id: int,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[UserActivity], int]:
        count_result = await db.execute(
            select(func.count(UserActivity.id))
            .where(UserActivity.user_id == user_id)
        )
        total = count_result.scalar() or 0

        result = await db.execute(
            select(UserActivity)
            .where(UserActivity.user_id == user_id)
            .order_by(UserActivity.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(result.scalars().all()), total

    @staticmethod
    async def list_all(
        db: AsyncSession,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[UserActivity], int]:
        count_result = await db.execute(select(func.count(UserActivity.id)))
        total = count_result.scalar() or 0

        result = await db.execute(
            select(UserActivity)
            .order_by(UserActivity.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(result.scalars().all()), total
