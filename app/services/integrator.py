import httpx
from app.core.config import settings


async def send_to_1c(xml_data: str) -> tuple[int, str]:
    parts = settings.ONEC_API_KEY.split(":", 1)
    username = parts[0]
    password = parts[1] if len(parts) > 1 else ""

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(
            settings.ONEC_API_URL,
            data=xml_data,
            headers={"Content-Type": "application/xml"},
            auth=httpx.BasicAuth(username, password),
        )
        print(response.text)
        return response.status_code, response.text
