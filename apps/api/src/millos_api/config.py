from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr, ValidationInfo, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

API_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=API_ROOT / ".env", extra="ignore")

    app_env: str = "development"
    database_url: str = "sqlite:///./millos-dev.db"
    migration_database_url: str | None = None
    jwt_secret: SecretStr | None = None
    jwt_issuer: str = "millos"
    access_token_minutes: int = 30
    development_session_days: int = 30
    web_origin: str = "http://localhost:3000"

    @field_validator("database_url", "migration_database_url")
    @classmethod
    def stable_sqlite_path(cls, value: str | None, info: ValidationInfo):
        if not value or not value.startswith("sqlite:"):
            return value
        from sqlalchemy.engine import make_url

        url = make_url(value)
        if not url.database or url.database == ":memory:":
            if info.data.get("app_env") != "test":
                raise ValueError("Development requires a file-backed SQLite database")
            return value
        path = Path(url.database)
        if not path.is_absolute():
            candidates = [API_ROOT / path, API_ROOT.parents[1] / path]
            found = [p for p in candidates if p.exists()]
            if len(found) > 1:
                raise ValueError("Multiple SQLite files found; set an absolute DATABASE_URL")
            path = found[0] if found else candidates[0]
        return url.set(database=path.resolve().as_posix()).render_as_string(hide_password=False)


@lru_cache
def get_settings() -> Settings:
    return Settings()
