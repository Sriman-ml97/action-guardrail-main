from __future__ import annotations
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.security_event import SecurityEvent


class SecurityRepository:

    @staticmethod
    async def create(
        db: AsyncSession,
        event_type: str,
        severity: str = "info",
        username: str | None = None,
        ip_address: str | None = None,
        user_agent: str | None = None,
        details: dict | None = None,
    ) -> SecurityEvent:
        entry = SecurityEvent(
            event_type=event_type,
            severity=severity,
            username=username,
            ip_address=ip_address,
            user_agent=user_agent,
            details=details,
        )
        db.add(entry)
        await db.commit()
        await db.refresh(entry)
        return entry

    @staticmethod
    async def list(
        db: AsyncSession,
        event_type: str | None = None,
        severity: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[SecurityEvent], int]:
        query = select(SecurityEvent)
        count_query = select(func.count(SecurityEvent.id))

        conditions = []
        if event_type:
            conditions.append(SecurityEvent.event_type == event_type)
        if severity:
            conditions.append(SecurityEvent.severity == severity)

        if conditions:
            query = query.where(and_(*conditions))

        count_result = await db.execute(count_query.where(and_(*conditions) if conditions else True))
        total = count_result.scalar() or 0

        result = await db.execute(
            query.order_by(SecurityEvent.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(result.scalars().all()), total

    @staticmethod
    async def get_overview(db: AsyncSession) -> dict:
        types_counts = await db.execute(
            select(SecurityEvent.event_type, func.count(SecurityEvent.id))
            .group_by(SecurityEvent.event_type)
        )
        counts = dict(types_counts.all())

        recent_result = await db.execute(
            select(SecurityEvent)
            .order_by(SecurityEvent.created_at.desc())
            .limit(10)
        )
        recent = recent_result.scalars().all()

        return {
            "total_events": sum(counts.values()),
            "failed_logins": counts.get("failed_login", 0),
            "blocked_requests": counts.get("blocked_request", 0),
            "unauthorized_access": counts.get("unauthorized_access", 0),
            "suspicious_activity": counts.get("suspicious_activity", 0),
            "recent_events": recent,
        }
