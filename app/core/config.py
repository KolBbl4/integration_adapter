import json
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """
    Настройки приложения, загружаемые из .env файла.
    Pydantic автоматически читает переменные окружения и приводит их к нужным типам.
    """
    DATABASE_URL: str = "sqlite+aiosqlite:///./app.db"
    API_KEYS: str = '{"test-key": "client1"}'
    ONEC_API_URL: str = "http://localhost:8080/hs/Integration"
    ONEC_API_KEY: str = "secret"
    LOG_LEVEL: str = "INFO"

    @property
    def api_keys_dict(self) -> dict[str, str]:
        """Парсит строку API_KEYS из JSON в словарь {ключ: имя_клиента}."""
        return json.loads(self.API_KEYS)

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
