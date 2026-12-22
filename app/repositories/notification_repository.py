from __future__ import annotations
from sqlalchemy import select, func, update, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.notification import Notification


class NotificationRepository:

    @staticmethod
    async def create(
        db: AsyncSession,
        user_id: int,
        type: str,
        title: str,
        message: str,
        link: str | None = None,
    ) -> Notification:
        entry = Notification(
            user_id=user_id,
            type=type,
            title=title,
            message=message,
            link=link,
            read=False,
        )
        db.add(entry)
        await db.commit()
        await db.refresh(entry)
        return entry

    @staticmethod
    async def list_by_user(db: AsyncSession, user_id: int, limit: int = 50) -> list[Notification]:
        result = await db.execute(
            select(Notification)
            .where(Notification.user_id == user_id)
            .order_by(Notification.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    @staticmethod
    async def unread_count(db: AsyncSession, user_id: int) -> int:
        result = await db.execute(
            select(func.count(Notification.id))
            .where(and_(Notification.user_id == user_id, Notification.read.is_(False)))
        )
        return result.scalar() or 0

    @staticmethod
    async def mark_read(db: AsyncSession, notification_id: int, user_id: int) -> Notification | None:
        result = await db.execute(
            select(Notification).where(
                and_(Notification.id == notification_id, Notification.user_id == user_id)
            )
        )
        entry = result.scalar_one_or_none()
        if entry:
            entry.read = True
            await db.commit()
            await db.refresh(entry)
        return entry

    @staticmethod
    async def mark_all_read(db: AsyncSession, user_id: int) -> None:
        await db.execute(
            update(Notification)
            .where(and_(Notification.user_id == user_id, Notification.read.is_(False)))
            .values(read=True)
        )
        await db.commit()


