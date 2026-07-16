"""
Application settings, loaded from environment variables (see .env.example / docker-compose.yml).
"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    PROJECT_NAME: str = "DACORIS ERP"
    ENVIRONMENT: str = "development"

    DATABASE_URL: str = "postgresql://dacoris:dacoris_secret@db:5432/dacoris_erp"

    SECRET_KEY: str = "changeme_use_a_strong_secret_in_production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # CORS - permissive by default for the prototype; tighten for production.
    BACKEND_CORS_ORIGINS: list[str] = ["*"]

    API_V1_PREFIX: str = "/v1"


settings = Settings()
