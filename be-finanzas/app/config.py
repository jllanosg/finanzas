from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Quesito Finance API"
    environment: str = "development"
    api_v1_prefix: str = "/api/v1"
    database_url: str = "postgresql+psycopg://finance:finance@localhost:5432/finance"
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    secret_key: str = "dev-secret-change-me-please-use-32-bytes"
    access_token_expire_minutes: int = 60 * 24 * 7
    auth_cookie_name: str = "quesito_session"
    cookie_secure: bool = False

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
