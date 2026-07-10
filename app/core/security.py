from fastapi import Header, HTTPException, status
from app.core.config import settings


async def get_api_key(api_key: str | None = Header(None)) -> str:
    """
    Зависимость FastAPI для аутентификации по API-ключу.
    Читает заголовок 'api-key', проверяет наличие в словаре из .env.
    Возвращает имя клиента (client_id) или вызывает 401 ошибку.
    """
    client_id = settings.api_keys_dict.get(api_key)
    if client_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key",
        )
    return client_id
