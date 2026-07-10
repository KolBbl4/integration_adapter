import logging
from fastapi import Request
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)


async def global_exception_handler(request: Request, exc: Exception):
    """
    Глобальный обработчик необработанных исключений.
    Ловит все ошибки, которые не были пойманы в эндпоинтах,
    логирует их и возвращает 500 клиенту.
    """
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )
