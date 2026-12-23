from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    app_name: str = Field(default="Dariyalal Electronics API")
    app_env: str = Field(default="development")
    app_version: str = Field(default="0.1.0")
    api_v1_prefix: str = Field(default="/api/v1")
    host: str = Field(default="127.0.0.1")
    port: int = Field(default=8000)
    cors_origins: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173"
    )

    # PostgreSQL / SQLAlchemy configuration
    database_url: str | None = Field(default=None)
    test_database_url: str | None = Field(default=None)
    db_echo: bool = Field(default=False)
    db_pool_size: int = Field(default=5, ge=1)
    db_max_overflow: int = Field(default=10, ge=0)

    # JWT & Refresh Token configuration
    jwt_secret_key: str | None = Field(default=None)
    jwt_algorithm: str = Field(default="HS256")
    access_token_expire_minutes: int = Field(default=15, ge=1, le=1440)
    refresh_token_expire_days: int = Field(default=14, ge=1, le=90)

    # Refresh cookie configuration
    refresh_cookie_name: str = Field(default="de_refresh_token")
    refresh_cookie_path: str = Field(default="/api/v1/auth")
    refresh_cookie_secure: bool = Field(default=False)
    refresh_cookie_samesite: Literal["lax", "strict", "none"] = Field(default="lax")
    refresh_cookie_domain: str | None = Field(default=None)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        """Return parsed list of allowed CORS origins."""
        return [
            origin.strip()
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]

    @property
    def is_database_configured(self) -> bool:
        """Return True when DATABASE_URL is provided and not a placeholder."""
        return bool(
            self.database_url
            and self.database_url.strip()
            and "YOUR_POSTGRES_PASSWORD" not in self.database_url
        )

    @property
    def is_jwt_configured(self) -> bool:
        """Return True when JWT_SECRET_KEY is configured and not a placeholder."""
        return bool(
            self.jwt_secret_key
            and self.jwt_secret_key.strip()
            and "CHANGE_ME" not in self.jwt_secret_key
            and len(self.jwt_secret_key.strip()) >= 32
        )


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
