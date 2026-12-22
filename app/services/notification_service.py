import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.notification_repository import NotificationRepository

logger = logging.getLogger("action-guardrails")


class NotificationService:

    @staticmethod
    async def notify_policy_blocked(
        db: AsyncSession,
        user_id: int,
        tool: str,
        rule_id: str,
        reason: str,
    ):
        await NotificationRepository.create(
            db,
            user_id=user_id,
            type="policy_blocked",
            title="Action Blocked",
            message=f"Your {tool} action was blocked by policy '{rule_id}': {reason}",
            link=f"/audit?rule={rule_id}",
        )

    @staticmethod
    async def notify_hitl_created(
        db: AsyncSession,
        user_id: int,
        tool: str,
        request_id: int,
        reason: str,
    ):
        await NotificationRepository.create(
            db,
            user_id=user_id,
            type="hitl_created",
            title="HITL Request Created",
            message=f"Your {tool} action requires human approval: {reason}",
            link=f"/hitl/{request_id}",
        )

    @staticmethod
    async def notify_hitl_reviewed(
        db: AsyncSession,
        user_id: int,
        request_id: int,
        decision: str,
        reviewer: str,
    ):
        action = "approved" if decision == "approved" else "rejected"
        await NotificationRepository.create(
            db,
            user_id=user_id,
            type=f"hitl_{action}",
            title=f"HITL Request {action.title()}d",
            message=f"Your HITL request #{request_id} was {action} by {reviewer}",
            link=f"/hitl/{request_id}",
        )

    @staticmethod
    async def notify_policy_updated(
        db: AsyncSession,
        user_id: int,
        rule_id: str,
        version: int,
        changed_by: str,
    ):
        await NotificationRepository.create(
            db,
            user_id=user_id,
            type="policy_updated",
            title="Policy Updated",
            message=f"Policy '{rule_id}' was updated to version {version} by {changed_by}",
            link=f"/policies?rule={rule_id}",
        )

    @staticmethod
    async def broadcast_to_admins(
        db: AsyncSession,
        type: str,
        title: str,
        message: str,
        link: str | None = None,
        exclude_user_id: int | None = None,
    ):
        from app.repositories.user_repository import UserRepository

        users = await UserRepository.list(db)
        for user in users:
            if user.role == "admin" and (exclude_user_id is None or user.id != exclude_user_id):
                await NotificationRepository.create(
                    db,
                    user_id=user.id,
                    type=type,
                    title=title,
                    message=message,
                    link=link,
                )
