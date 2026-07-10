import httpx
from app.core.config import settings


async def send_to_1c(xml_data: str) -> tuple[int, str]:
    """
    Асинхронно отправляет XML в 1С по HTTP.
    Возвращает кортеж (HTTP-статус, тело_ответа).
    При недоступности 1С выбрасывает ConnectError (обрабатывается в эндпоинте).
    """
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(
            settings.ONEC_API_URL,
            data=xml_data,
            headers={
                "Content-Type": "application/xml",
                "Authorization": f"Bearer {settings.ONEC_API_KEY}",
            },
        )
        return response.status_code, response.text
