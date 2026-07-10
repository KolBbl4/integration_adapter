from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.schemas.response import StatusResponse
from app.api.deps import get_db_session
from app.models.audit_log import AuditLog

router = APIRouter()


@router.get("/status/{request_id}", response_model=StatusResponse)
async def get_status(
    request_id: UUID,
    session: AsyncSession = Depends(get_db_session),
):
    """
    Эндпоинт для проверки статуса обработки запроса по его ID.
    Возвращает статус, код ответа 1С, ошибку и первые 200 символов XML.
    """
    log = await session.get(AuditLog, request_id)
    if not log:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Request not found",
        )
    return StatusResponse(
        request_id=str(log.id),
        status=log.status,
        created_at=log.created_at,
        response_status=log.response_status,
        error_message=log.error_message,
        xml_preview=log.request_xml[:200] if log.request_xml else None,
    )
