from __future__ import annotations
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.system_config import SystemConfig


DEFAULT_CONFIGS: dict[str, dict] = {
    "llm_provider": {"value": "openai", "value_type": "string", "description": "Default LLM provider"},
    "logging_level": {"value": "INFO", "value_type": "string", "description": "Application log level"},
    "dry_run_default": {"value": "false", "value_type": "boolean", "description": "Dry run mode for evaluations"},
    "policy_reload_enabled": {"value": "true", "value_type": "boolean", "description": "Enable hot policy reload"},
    "rate_limit_enabled": {"value": "true", "value_type": "boolean", "description": "Enable rate limiting"},
    "rate_limit_requests": {"value": "100", "value_type": "integer", "description": "Max requests per window"},
    "rate_limit_window": {"value": "60", "value_type": "integer", "description": "Rate limit window in seconds"},
}


class ConfigRepository:

    @staticmethod
    async def get_all(db: AsyncSession) -> list[SystemConfig]:
        result = await db.execute(select(SystemConfig).order_by(SystemConfig.key))
        return list(result.scalars().all())

    @staticmethod
    async def get(db: AsyncSession, key: str) -> SystemConfig | None:
        result = await db.execute(select(SystemConfig).where(SystemConfig.key == key))
        return result.scalar_one_or_none()

    @staticmethod
    async def set(db: AsyncSession, key: str, value: str, updated_by: str | None = None) -> SystemConfig:
        existing = await ConfigRepository.get(db, key)
        if existing:
            existing.value = value
            existing.updated_by = updated_by
        else:
            default = DEFAULT_CONFIGS.get(key, {"value_type": "string", "description": ""})
            existing = SystemConfig(
                key=key,
                value=value,
                value_type=default["value_type"],
                description=default["description"],
                updated_by=updated_by,
            )
            db.add(existing)

        await db.commit()
        await db.refresh(existing)
        return existing

    @staticmethod
    async def init_defaults(db: AsyncSession) -> None:
        for key, cfg in DEFAULT_CONFIGS.items():
            existing = await ConfigRepository.get(db, key)
            if not existing:
                entry = SystemConfig(
                    key=key,
                    value=cfg["value"],
                    value_type=cfg["value_type"],
                    description=cfg["description"],
                )
                db.add(entry)
        await db.commit()
