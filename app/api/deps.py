from app.core.security import get_api_key
from app.core.database import AsyncSessionLocal
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import Depends


async def get_db_session() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        yield session


__all__ = ["get_api_key", "get_db_session"]
