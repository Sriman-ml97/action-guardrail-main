from __future__ import annotations
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.hitl import HITLRequest


class HITLRepository:

    @staticmethod
    async def create(
        db: AsyncSession,
        tool: str,
        parameters: dict,
        reason: str | None = None,
    ) -> HITLRequest:
        entry = HITLRequest(
            tool=tool,
            parameters=parameters,
            status="pending",
            reason=reason,
        )
        db.add(entry)
        await db.commit()
        await db.refresh(entry)
        return entry

    @staticmethod
    async def get(db: AsyncSession, request_id: int) -> HITLRequest | None:
        result = await db.execute(
            select(HITLRequest).where(HITLRequest.id == request_id)
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def list_pending(db: AsyncSession) -> list[HITLRequest]:
        result = await db.execute(
            select(HITLRequest)
            .where(HITLRequest.status == "pending")
            .order_by(HITLRequest.requested_at.desc())
        )
        return list(result.scalars().all())

    @staticmethod
    async def approve(
        db: AsyncSession,
        request_id: int,
        reviewer: str = "api",
    ) -> HITLRequest | None:
        entry = await HITLRepository.get(db, request_id)
        if entry is None:
            return None
        entry.status = "approved"
        entry.decision = "approved"
        entry.reviewed_at = datetime.utcnow()
        entry.reviewer = reviewer
        await db.commit()
        await db.refresh(entry)
        return entry

    @staticmethod
    async def reject(
        db: AsyncSession,
        request_id: int,
        reviewer: str = "api",
    ) -> HITLRequest | None:
        entry = await HITLRepository.get(db, request_id)
        if entry is None:
            return None
        entry.status = "rejected"
        entry.decision = "rejected"
        entry.reviewed_at = datetime.utcnow()
        entry.reviewer = reviewer
        await db.commit()
        await db.refresh(entry)
        return entry
