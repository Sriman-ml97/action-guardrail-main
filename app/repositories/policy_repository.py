from __future__ import annotations
from sqlalchemy import select, func, or_, delete, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.policy import PolicyModel
from app.models.policy_version import PolicyVersion
from policies.policy_loader import PolicyLoader
from app.core.config import settings


class PolicyRepository:

    @staticmethod
    async def reload(db: AsyncSession) -> list[PolicyModel]:
        domain_policies = PolicyLoader.load(settings.policies_path)

        result = await db.execute(select(PolicyModel))
        existing = result.scalars().all()
        for p in existing:
            await db.delete(p)
        await db.flush()

        models = []
        for dp in domain_policies:
            model = PolicyModel(
                rule_id=dp.id,
                tool=dp.tool,
                condition=dp.condition,
                action=dp.action,
                enabled=True,
            )
            db.add(model)
            models.append(model)

        await db.commit()
        for m in models:
            await db.refresh(m)
        return models

    @staticmethod
    async def list(
        db: AsyncSession,
        enabled_only: bool = False,
        search: str | None = None,
        tool: str | None = None,
        action: str | None = None,
        category: str | None = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
        page: int = 1,
        page_size: int = 50,
    ) -> tuple[list[PolicyModel], int]:
        query = select(PolicyModel)
        conditions = []

        if enabled_only:
            query = query.where(PolicyModel.enabled.is_(True))
            conditions.append(PolicyModel.enabled.is_(True))

        if search:
            q = f"%{search}%"
            query = query.where(
                or_(
                    PolicyModel.rule_id.ilike(q),
                    PolicyModel.tool.ilike(q),
                    PolicyModel.action.ilike(q),
                    PolicyModel.description.ilike(q),
                )
            )

        if tool:
            query = query.where(PolicyModel.tool == tool)
            conditions.append(PolicyModel.tool == tool)
        if action:
            query = query.where(PolicyModel.action == action)
            conditions.append(PolicyModel.action == action)
        if category:
            query = query.where(PolicyModel.category == category)
            conditions.append(PolicyModel.category == category)

        count_query = select(func.count(PolicyModel.id))
        if conditions:
            count_query = count_query.where(and_(*conditions))
        count_result = await db.execute(count_query)
        total = count_result.scalar() or 0

        sort_col = getattr(PolicyModel, sort_by, PolicyModel.created_at)
        if sort_order == "asc":
            query = query.order_by(sort_col.asc())
        else:
            query = query.order_by(sort_col.desc())

        query = query.offset((page - 1) * page_size).limit(page_size)
        result = await db.execute(query)
        return list(result.scalars().all()), total

    @staticmethod
    async def get(db: AsyncSession, policy_id: int) -> PolicyModel | None:
        result = await db.execute(select(PolicyModel).where(PolicyModel.id == policy_id))
        return result.scalar_one_or_none()

    @staticmethod
    async def get_by_rule_id(db: AsyncSession, rule_id: str) -> PolicyModel | None:
        result = await db.execute(select(PolicyModel).where(PolicyModel.rule_id == rule_id))
        return result.scalar_one_or_none()

    @staticmethod
    async def create(db: AsyncSession, data: dict) -> PolicyModel:
        model = PolicyModel(**data)
        db.add(model)
        await db.commit()
        await db.refresh(model)

        version = PolicyVersion(
            policy_id=model.id,
            version=1,
            rule_id=model.rule_id,
            tool=model.tool,
            condition=model.condition,
            action=model.action,
            enabled=model.enabled,
            description=data.get("description"),
            tags=data.get("tags"),
            category=data.get("category"),
            created_by=data.get("created_by"),
            change_comment="Initial version",
        )
        db.add(version)
        await db.commit()
        return model

    @staticmethod
    async def update(db: AsyncSession, policy: PolicyModel, data: dict) -> PolicyModel:
        old_version = policy.version

        for key, value in data.items():
            if value is not None and hasattr(policy, key):
                setattr(policy, key, value)

        policy.version = old_version + 1
        await db.commit()
        await db.refresh(policy)

        version = PolicyVersion(
            policy_id=policy.id,
            version=policy.version,
            rule_id=policy.rule_id,
            tool=policy.tool,
            condition=policy.condition,
            action=policy.action,
            enabled=policy.enabled,
            description=policy.description,
            tags=policy.tags,
            category=policy.category,
            created_by=data.get("updated_by"),
            change_comment=data.get("change_comment", f"Updated to version {policy.version}"),
        )
        db.add(version)
        await db.commit()
        return policy

    @staticmethod
    async def delete(db: AsyncSession, policy: PolicyModel) -> None:
        await db.delete(policy)
        await db.commit()

    @staticmethod
    async def get_versions(db: AsyncSession, policy_id: int) -> list[PolicyVersion]:
        result = await db.execute(
            select(PolicyVersion)
            .where(PolicyVersion.policy_id == policy_id)
            .order_by(PolicyVersion.version.desc())
        )
        return list(result.scalars().all())

    @staticmethod
    async def get_version(db: AsyncSession, version_id: int) -> PolicyVersion | None:
        result = await db.execute(select(PolicyVersion).where(PolicyVersion.id == version_id))
        return result.scalar_one_or_none()

    @staticmethod
    async def rollback(db: AsyncSession, policy: PolicyModel, target_version: PolicyVersion) -> PolicyModel:
        policy.rule_id = target_version.rule_id
        policy.tool = target_version.tool
        policy.condition = target_version.condition
        policy.action = target_version.action
        policy.enabled = target_version.enabled
        policy.description = target_version.description
        policy.tags = target_version.tags
        policy.category = target_version.category
        policy.version = target_version.version + 1

        await db.commit()
        await db.refresh(policy)

        version = PolicyVersion(
            policy_id=policy.id,
            version=policy.version,
            rule_id=policy.rule_id,
            tool=policy.tool,
            condition=policy.condition,
            action=policy.action,
            enabled=policy.enabled,
            description=policy.description,
            tags=policy.tags,
            category=policy.category,
            created_by="system",
            change_comment=f"Rolled back to version {target_version.version}",
        )
        db.add(version)
        await db.commit()
        return policy

    @staticmethod
    async def get_tools_list(db: AsyncSession) -> list[str]:
        result = await db.execute(select(PolicyModel.tool).distinct())
        return [row[0] for row in result.all()]

    @staticmethod
    async def get_categories_list(db: AsyncSession) -> list[str]:
        result = await db.execute(select(PolicyModel.category).distinct().where(PolicyModel.category.isnot(None)))
        return [row[0] for row in result.all()]
