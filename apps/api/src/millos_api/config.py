from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", "apps/api/.env"), extra="ignore")

    app_env: str = "development"
    database_url: str = "sqlite:///./millos-dev.db"
    migration_database_url: str | None = None
    jwt_secret: SecretStr | None = None
    jwt_issuer: str = "millos"
    access_token_minutes: int = 30
    web_origin: str = "http://localhost:3000"


@lru_cache
def get_settings() -> Settings:
    return Settings()
