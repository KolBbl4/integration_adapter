from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class IntegrateResponse(BaseModel):
    request_id: str
    status: str
    message: str


class StatusResponse(BaseModel):
    request_id: str
    status: str
    created_at: Optional[datetime] = None
    response_status: Optional[int] = None
    error_message: Optional[str] = None
    xml_preview: Optional[str] = None
