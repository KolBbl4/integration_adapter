from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from app.core.config import settings

# Асинхронный движок SQLAlchemy для подключения к БД (PostgreSQL или SQLite)
engine = create_async_engine(settings.DATABASE_URL, echo=False)
# Фабрика асинхронных сессий для работы с БД в рамках одного запроса
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)
