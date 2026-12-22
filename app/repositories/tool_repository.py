from __future__ import annotations
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.tool_registry import ToolRegistryModel


class ToolRepository:

    @staticmethod
    async def get_all(db: AsyncSession) -> list[ToolRegistryModel]:
        result = await db.execute(
            select(ToolRegistryModel).order_by(ToolRegistryModel.name)
        )
        return list(result.scalars().all())

    @staticmethod
    async def get_by_name(db: AsyncSession, name: str) -> ToolRegistryModel | None:
        result = await db.execute(
            select(ToolRegistryModel).where(ToolRegistryModel.name == name)
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def upsert(
        db: AsyncSession,
        name: str,
        description: str,
        parameters: dict,
        enabled: bool = True,
    ) -> ToolRegistryModel:
        existing = await ToolRepository.get_by_name(db, name)
        if existing:
            existing.description = description
            existing.parameters = parameters
            existing.enabled = enabled
        else:
            existing = ToolRegistryModel(
                name=name,
                description=description,
                parameters=parameters,
                enabled=enabled,
            )
            db.add(existing)

        await db.commit()
        await db.refresh(existing)
        return existing

    @staticmethod
    async def set_enabled(db: AsyncSession, name: str, enabled: bool) -> ToolRegistryModel | None:
        tool = await ToolRepository.get_by_name(db, name)
        if tool:
            tool.enabled = enabled
            await db.commit()
            await db.refresh(tool)
        return tool

    @staticmethod
    async def sync_from_registry(db: AsyncSession) -> None:
        from app.agent.tool_registry import TOOL_REGISTRY

        for tool_info in TOOL_REGISTRY:
            existing = await ToolRepository.get_by_name(db, tool_info.name)
            if not existing:
                entry = ToolRegistryModel(
                    name=tool_info.name,
                    description=tool_info.description,
                    parameters=tool_info.parameters,
                    enabled=True,
                )
                db.add(entry)

        active_names = {t.name for t in TOOL_REGISTRY}
        existing_tools = await ToolRepository.get_all(db)
        for tool in existing_tools:
            if tool.name not in active_names:
                tool.enabled = False

        await db.commit()

    @staticmethod
    async def get_enabled_count(db: AsyncSession) -> int:
        result = await db.execute(
            select(func.count(ToolRegistryModel.id))
            .where(ToolRegistryModel.enabled.is_(True))
        )
        return result.scalar() or 0
