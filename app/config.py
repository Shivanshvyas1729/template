from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Automatically load environment variables from .env
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # App settings
    app_name: str = "My FastAPI Backend"
    env: str = "development"
    cors_origins: str = "*"

    # PostgreSQL connection string
    database_url: str = "postgresql://postgres:postgres@localhost:5432/app_db"

    # Upstash Redis credentials (leave empty to disable Redis / use memory fallback)
    redis_url: str = ""
    redis_token: str = ""

    # JWT authentication settings (HS256 recommends >= 32 bytes)
    jwt_secret: str = "change-me-in-production-use-at-least-32-bytes"
    jwt_expiration_minutes: int = 60
    jwt_refresh_expiration_days: int = 7

    # Rate limit defaults
    rate_limit_requests: int = 20
    rate_limit_window_seconds: int = 60
    auth_login_rate_limit_per_min: int = 5
    auth_register_rate_limit_per_hour: int = 3


# Shared singleton settings instance
settings = Settings()
