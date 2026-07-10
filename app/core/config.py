import json
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "sqlite+aiosqlite:///./app.db"
    API_KEYS: str = '{"test-key": "client1"}'
    ONEC_API_URL: str = "http://localhost:8080/hs/Integration"
    ONEC_API_KEY: str = "secret"
    LOG_LEVEL: str = "INFO"

    @property
    def api_keys_dict(self) -> dict[str, str]:
        return json.loads(self.API_KEYS)

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
