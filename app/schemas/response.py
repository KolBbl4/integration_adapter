from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class IntegrateResponse(BaseModel):
    """Схема ответа на POST /integrate: ID запроса, статус и сообщение."""
    request_id: str
    status: str
    message: str


class StatusResponse(BaseModel):
    """Схема ответа на GET /status: полная информация о статусе обработки запроса."""
    request_id: str
    status: str
    created_at: Optional[datetime] = None
    response_status: Optional[int] = None
    error_message: Optional[str] = None
    xml_preview: Optional[str] = None
