from typing import AsyncGenerator

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.database import get_session_factory


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    try:
        factory = get_session_factory()
    except RuntimeError:
        raise HTTPException(status_code=503, detail="Database not configured")

    async with factory() as session:
        try:
            yield session
        finally:
            await session.close()
