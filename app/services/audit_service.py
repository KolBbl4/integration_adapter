from sqlalchemy.ext.asyncio import AsyncSession
from app.models.audit_log import AuditLog


async def create_audit_log(session: AsyncSession, **kwargs) -> AuditLog:
    """
    Создаёт запись аудита в БД.
    Принимает сессию БД и произвольные именованные аргументы для полей AuditLog.
    Коммитит и возвращает созданный объект.
    """
    log = AuditLog(**kwargs)
    session.add(log)
    await session.commit()
    await session.refresh(log)
    return log
