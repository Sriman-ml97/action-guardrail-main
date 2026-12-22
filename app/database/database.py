from sqlalchemy.ext.asyncio import (
    create_async_engine,
    async_sessionmaker,
    AsyncSession,
)

from app.core.config import settings


def _build_async_url(raw: str) -> str:
    if raw.startswith("postgresql+asyncpg://"):
        return raw
    if raw.startswith("postgresql://"):
        return raw.replace("postgresql://", "postgresql+asyncpg://", 1)
    return raw


_engine = None
_async_session_factory = None


def get_engine():
    global _engine
    if _engine is None:
        raise RuntimeError("Database engine not initialized. Set DATABASE_URL and ensure startup ran.")
    return _engine


def get_session_factory():
    global _async_session_factory
    if _async_session_factory is None:
        raise RuntimeError("Database session factory not initialized.")
    return _async_session_factory


def init_database():
    global _engine, _async_session_factory
    raw_url = settings.database_url
    if not raw_url:
        raise RuntimeError("DATABASE_URL is not set")

    url = _build_async_url(raw_url)
    _engine = create_async_engine(url, echo=settings.database_echo, future=True)
    _async_session_factory = async_sessionmaker(
        _engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )


async def dispose_database():
    global _engine, _async_session_factory
    if _engine is not None:
        await _engine.dispose()
    _engine = None
    _async_session_factory = None
