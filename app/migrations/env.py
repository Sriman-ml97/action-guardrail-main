import asyncio
import os
import re
from logging.config import fileConfig

from sqlalchemy import pool
from sqlalchemy.ext.asyncio import async_engine_from_config

from alembic import context

from app.database.base import Base
from app.models.audit import AuditLog  # noqa
from app.models.hitl import HITLRequest  # noqa
from app.models.policy import PolicyModel  # noqa
from app.models.policy_version import PolicyVersion  # noqa
from app.models.user import User  # noqa
from app.models.notification import Notification  # noqa
from app.models.user_activity import UserActivity  # noqa
from app.models.system_config import SystemConfig  # noqa
from app.models.security_event import SecurityEvent  # noqa
from app.models.tool_registry import ToolRegistryModel  # noqa

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Expand environment variable references in alembic.ini (e.g. ${DATABASE_URL})
_section = config.get_section(config.config_ini_section, {})
for key, value in _section.items():
    if isinstance(value, str):
        val = os.path.expandvars(value)
        if key == "sqlalchemy.url" and val.startswith("postgresql://"):
            val = val.replace("postgresql://", "postgresql+asyncpg://", 1)
        config.set_section_option(config.config_ini_section, key, val.replace("%", "%%"))

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection):
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
