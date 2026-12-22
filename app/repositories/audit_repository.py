from __future__ import annotations
from datetime import datetime
import csv
import io
import json

from sqlalchemy import select, func, or_, and_, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit import AuditLog


class AuditRepository:

    @staticmethod
    async def create(
        db: AsyncSession,
        tool: str,
        parameters: dict,
        decision: str,
        matched_rule: str | None = None,
        hitl_status: str | None = None,
        execution_status: str | None = None,
        reason: str | None = None,
        explanation: str | None = None,
        user_id: int | None = None,
        username: str | None = None,
        latency_ms: int | None = None,
    ) -> AuditLog:
        entry = AuditLog(
            timestamp=datetime.utcnow(),
            tool=tool,
            parameters=parameters,
            decision=decision,
            matched_rule=matched_rule,
            hitl_status=hitl_status,
            execution_status=execution_status,
            reason=reason,
            explanation=explanation,
            user_id=user_id,
            username=username,
            latency_ms=latency_ms,
        )
        db.add(entry)
        await db.commit()
        await db.refresh(entry)
        return entry

    @staticmethod
    async def list(
        db: AsyncSession,
        search: str | None = None,
        date_from: str | None = None,
        date_to: str | None = None,
        decision: str | None = None,
        tool: str | None = None,
        matched_rule: str | None = None,
        username: str | None = None,
        page: int = 1,
        page_size: int = 20,
        sort_by: str = "timestamp",
        sort_order: str = "desc",
    ) -> tuple[list[AuditLog], int]:
        query = select(AuditLog)
        count_query = select(func.count(AuditLog.id))

        conditions = []
        if search:
            q = f"%{search}%"
            conditions.append(
                or_(
                    AuditLog.tool.ilike(q),
                    AuditLog.matched_rule.ilike(q),
                    AuditLog.reason.ilike(q),
                    AuditLog.username.ilike(q),
                )
            )
        if date_from:
            try:
                dt = datetime.fromisoformat(date_from)
                conditions.append(AuditLog.timestamp >= dt)
            except ValueError:
                pass
        if date_to:
            try:
                dt = datetime.fromisoformat(date_to)
                conditions.append(AuditLog.timestamp <= dt)
            except ValueError:
                pass
        if decision:
            conditions.append(AuditLog.decision == decision)
        if tool:
            conditions.append(AuditLog.tool == tool)
        if matched_rule:
            conditions.append(AuditLog.matched_rule == matched_rule)
        if username:
            conditions.append(AuditLog.username == username)

        if conditions:
            query = query.where(and_(*conditions))

        count_result = await db.execute(count_query.where(and_(*conditions) if conditions else True))
        total = count_result.scalar() or 0

        sort_col = getattr(AuditLog, sort_by, AuditLog.timestamp)
        if sort_order == "asc":
            query = query.order_by(sort_col.asc())
        else:
            query = query.order_by(sort_col.desc())

        query = query.offset((page - 1) * page_size).limit(page_size)
        result = await db.execute(query)
        return list(result.scalars().all()), total

    @staticmethod
    async def get(db: AsyncSession, entry_id: int) -> AuditLog | None:
        result = await db.execute(select(AuditLog).where(AuditLog.id == entry_id))
        return result.scalar_one_or_none()

    @staticmethod
    async def get_decisions_list(db: AsyncSession) -> list[str]:
        result = await db.execute(select(AuditLog.decision).distinct())
        return [row[0] for row in result.all()]

    @staticmethod
    async def get_tools_list(db: AsyncSession) -> list[str]:
        result = await db.execute(select(AuditLog.tool).distinct())
        return [row[0] for row in result.all()]

    @staticmethod
    async def export_csv(db: AsyncSession, filters: dict | None = None) -> str:
        entries, _ = await AuditRepository.list(db, page=1, page_size=100000, **filters if filters else {})
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["id", "timestamp", "tool", "parameters", "decision", "matched_rule", "reason"])

        for e in entries:
            writer.writerow([
                e.id,
                e.timestamp.isoformat() if e.timestamp else "",
                e.tool,
                json.dumps(e.parameters),
                e.decision,
                e.matched_rule or "",
                e.reason or "",
            ])

        return output.getvalue()

    @staticmethod
    async def get_summary(db: AsyncSession) -> dict:
        total_result = await db.execute(select(func.count(AuditLog.id)))
        total = total_result.scalar() or 0

        decisions_result = await db.execute(
            select(AuditLog.decision, func.count(AuditLog.id).label("cnt"))
            .group_by(AuditLog.decision)
        )
        decisions = {row[0]: row[1] for row in decisions_result.all()}

        tools_result = await db.execute(
            select(AuditLog.tool, func.count(AuditLog.id).label("cnt"))
            .group_by(AuditLog.tool)
        )
        tools = {row[0]: row[1] for row in tools_result.all()}

        top_users_result = await db.execute(
            select(AuditLog.username, func.count(AuditLog.id).label("cnt"))
            .where(AuditLog.username.isnot(None))
            .group_by(AuditLog.username)
            .order_by(text("cnt DESC"))
            .limit(10)
        )
        top_users = [{"username": row[0], "count": row[1]} for row in top_users_result.all()]

        top_rules_result = await db.execute(
            select(AuditLog.matched_rule, func.count(AuditLog.id).label("cnt"))
            .where(AuditLog.matched_rule.isnot(None))
            .group_by(AuditLog.matched_rule)
            .order_by(text("cnt DESC"))
            .limit(10)
        )
        top_rules = [{"rule": row[0], "count": row[1]} for row in top_rules_result.all()]

        return {
            "total": total,
            "decisions": decisions,
            "tools": tools,
            "top_users": top_users,
            "top_rules": top_rules,
        }

    @staticmethod
    async def export_json(db: AsyncSession, filters: dict | None = None) -> str:
        entries, _ = await AuditRepository.list(db, page=1, page_size=100000, **filters if filters else {})
        data = []
        for e in entries:
            data.append({
                "id": e.id,
                "timestamp": e.timestamp.isoformat() if e.timestamp else "",
                "tool": e.tool,
                "parameters": e.parameters,
                "decision": e.decision,
                "matched_rule": e.matched_rule,
                "reason": e.reason,
            })
        return json.dumps(data, indent=2)
