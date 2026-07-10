from uuid import uuid4
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.schemas.request import OrderRequest
from app.schemas.response import IntegrateResponse
from app.api.deps import get_api_key, get_db_session
from app.services import transformer, integrator, audit_service
from app.models.audit_log import AuditLog

router = APIRouter()


@router.post("/integrate", response_model=IntegrateResponse)
async def integrate(
    order: OrderRequest,
    client_id: str = Depends(get_api_key),
    session: AsyncSession = Depends(get_db_session),
):
    """
    Основной эндпоинт для отправки заказа в 1С.

    Алгоритм:
    1. Создаёт запись аудита со статусом 'pending'
    2. Преобразует JSON-заказ в XML
    3. Отправляет XML в 1С
    4. Обновляет запись аудита: success/error
    5. При любой ошибке сохраняет её в аудит и возвращает 500
    """
    log_id = uuid4()

    # Шаг 1: создаём начальную запись аудита
    await audit_service.create_audit_log(
        session=session,
        id=log_id,
        client_id=client_id,
        endpoint="/integrate",
        method="POST",
        request_body=order.model_dump(mode="json"),
        status="pending",
    )

    try:
        # Шаг 2: JSON → XML
        xml_data = transformer.json_to_xml(order)

        log = await session.get(AuditLog, log_id)
        log.request_xml = xml_data
        await session.commit()

        # Шаг 3: отправка в 1С
        status_code, response_text = await integrator.send_to_1c(xml_data)

        # Шаг 4: обновляем статус в зависимости от кода ответа 1С
        log.response_status = status_code
        log.response_body = response_text
        if 200 <= status_code < 300:
            log.status = "success"
        else:
            log.status = "error"
            log.error_message = f"1C returned {status_code}"
        await session.commit()

        return IntegrateResponse(
            request_id=str(log_id),
            status=log.status,
            message="Integration completed",
        )

    except Exception as e:
        # Шаг 5: сохраняем ошибку в аудит и возвращаем 500
        log = await session.get(AuditLog, log_id)
        log.status = "error"
        log.error_message = str(e)
        await session.commit()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Integration failed",
        )
