from __future__ import annotations
from sqlalchemy import select, func, and_, case
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit import AuditLog


class AnalyticsRepository:

    @staticmethod
    async def get_overview(db: AsyncSession) -> dict:
        count_result = await db.execute(
            select(
                func.count(AuditLog.id).label("total"),
                func.avg(AuditLog.latency_ms).label("avg_latency"),
            )
        )
        row = count_result.one()
        total = row.total or 0
        avg_latency = row.avg_latency or 0

        decisions_query = await db.execute(
            select(AuditLog.decision, func.count(AuditLog.id))
            .group_by(AuditLog.decision)
        )
        decisions = dict(decisions_query.all())

        tool_query = await db.execute(
            select(AuditLog.tool, func.count(AuditLog.id))
            .group_by(AuditLog.tool)
            .order_by(func.count(AuditLog.id).desc())
            .limit(1)
        )
        tool_row = tool_query.first()
        most_used_tool = tool_row[0] if tool_row else None

        rule_query = await db.execute(
            select(AuditLog.matched_rule, func.count(AuditLog.id))
            .where(AuditLog.matched_rule.isnot(None))
            .group_by(AuditLog.matched_rule)
            .order_by(func.count(AuditLog.id).desc())
            .limit(1)
        )
        rule_row = rule_query.first()
        most_triggered_policy = rule_row[0] if rule_row else None

        user_row = await db.execute(
            select(AuditLog.username, func.count(AuditLog.id))
            .where(AuditLog.username.isnot(None))
            .group_by(AuditLog.username)
            .order_by(func.count(AuditLog.id).desc())
            .limit(1)
        ).first()
        most_active_user = user_row[0] if user_row else None

        violations = decisions.get("block", 0)

        return {
            "total_requests": total,
            "allowed": decisions.get("allow", 0) + decisions.get("log_and_allow", 0),
            "blocked": decisions.get("block", 0),
            "hitl_pending": decisions.get("require_hitl", 0),
            "log_and_allow": decisions.get("log_and_allow", 0),
            "most_triggered_policy": most_triggered_policy,
            "most_used_tool": most_used_tool,
            "most_active_user": most_active_user,
            "avg_evaluation_time_ms": round(avg_latency, 2) if avg_latency else 0,
            "policy_violations": violations,
        }

    @staticmethod
    async def get_tool_analytics(db: AsyncSession) -> list[dict]:
        tools = await db.execute(
            select(
                AuditLog.tool,
                func.count(AuditLog.id).label("total"),
                func.sum(case((AuditLog.decision.in_(["allow", "log_and_allow"]), 1), else_=0)).label("allowed"),
                func.sum(case((AuditLog.decision == "block", 1), else_=0)).label("blocked"),
                func.sum(case((AuditLog.decision == "require_hitl", 1), else_=0)).label("hitl"),
                func.avg(AuditLog.latency_ms).label("avg_latency_ms"),
            )
            .group_by(AuditLog.tool)
            .order_by(func.count(AuditLog.id).desc())
        )

        return [
            {
                "tool": row.tool,
                "total": row.total,
                "allowed": row.allowed or 0,
                "blocked": row.blocked or 0,
                "hitl": row.hitl or 0,
                "avg_latency_ms": round(row.avg_latency_ms, 2) if row.avg_latency_ms else 0,
            }
            for row in tools.all()
        ]

    @staticmethod
    async def get_policy_analytics(db: AsyncSession) -> list[dict]:
        rules = await db.execute(
            select(AuditLog.matched_rule, func.count(AuditLog.id))
            .where(AuditLog.matched_rule.isnot(None))
            .group_by(AuditLog.matched_rule)
            .order_by(func.count(AuditLog.id).desc())
        )
        return [
            {"rule_id": rule, "tool": "", "action": "", "times_triggered": count}
            for rule, count in rules.all()
        ]

    @staticmethod
    async def get_user_analytics(db: AsyncSession) -> list[dict]:
        users = await db.execute(
            select(
                AuditLog.username,
                func.count(AuditLog.id).label("total_actions"),
                func.sum(case((AuditLog.decision == "block", 1), else_=0)).label("blocked"),
                func.sum(case((AuditLog.decision.in_(["allow", "log_and_allow"]), 1), else_=0)).label("allowed"),
                func.sum(case((AuditLog.decision == "require_hitl", 1), else_=0)).label("pending_hitl"),
            )
            .where(AuditLog.username.isnot(None))
            .group_by(AuditLog.username)
            .order_by(func.count(AuditLog.id).desc())
        )

        return [
            {
                "username": row.username,
                "total_actions": row.total_actions,
                "blocked": row.blocked or 0,
                "allowed": row.allowed or 0,
                "pending_hitl": row.pending_hitl or 0,
            }
            for row in users.all()
        ]

    @staticmethod
    async def get_latency_analytics(db: AsyncSession) -> dict:
        latencies = await db.execute(
            select(AuditLog.latency_ms)
            .where(AuditLog.latency_ms.isnot(None))
        )
        values = [row[0] for row in latencies.all() if row[0] is not None]

        if not values:
            return {
                "avg_ms": 0,
                "p50_ms": 0,
                "p95_ms": 0,
                "p99_ms": 0,
                "max_ms": 0,
                "min_ms": 0,
                "sample_count": 0,
            }

        values.sort()
        n = len(values)

        return {
            "avg_ms": round(sum(values) / n, 2),
            "p50_ms": values[int(n * 0.5)],
            "p95_ms": values[int(n * 0.95)],
            "p99_ms": values[int(n * 0.99)],
            "max_ms": values[-1],
            "min_ms": values[0],
            "sample_count": n,
        }
