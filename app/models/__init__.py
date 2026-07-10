from app.models.audit_log import AuditLog
from app.models.base import Base

# Экспорт моделей для удобного импорта и использования в Alembic
__all__ = ["AuditLog", "Base"]
