from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "CareerPilot AI"
    app_version: str = "0.1.0"
    environment: Literal["development", "test", "staging", "production"] = "development"
    log_level: str = "INFO"
    api_v1_prefix: str = "/api/v1"

    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Database
    database_url: str = "sqlite+aiosqlite:///./careerpilot_local.db"
    direct_database_url: str = "sqlite:///./careerpilot_local.db"
    db_pool_size: int = 5
    db_max_overflow: int = 10

    # Supabase Auth
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""
    supabase_jwt_secret: str = ""
    allow_dev_auth_bypass: bool = False

    # AI Provider
    llm_provider: Literal["gemini", "groq", "mock"] = "mock"
    llm_model: str = "gemini-2.0-flash"
    groq_model: str = "llama-3.3-70b-versatile"
    embedding_provider: Literal["gemini", "mock"] = "mock"
    embedding_model: str = "text-embedding-004"
    embedding_dimensions: int = 768
    gemini_api_key: str = ""
    groq_api_key: str = ""

    # Guardrails & Limits
    rate_limit_requests_per_minute: int = Field(default=90, ge=1)
    chat_rate_limit_per_minute: int = Field(default=25, ge=1)
    max_upload_size_mb: int = Field(default=5, ge=1, le=20)
    llm_timeout_seconds: float = Field(default=25.0, ge=1.0, le=120.0)
    llm_max_concurrency: int = Field(default=4, ge=1, le=32)
    max_agent_tool_calls: int = Field(default=5, ge=1, le=12)
    admin_emails: str = ""

    @field_validator("cors_origins")
    @classmethod
    def normalize_cors(cls, value: str) -> str:
        return value.strip()

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def admin_email_set(self) -> set[str]:
        return {e.strip().lower() for e in self.admin_emails.split(",") if e.strip()}

    @property
    def is_postgres(self) -> bool:
        return self.database_url.startswith("postgresql")


@lru_cache
def get_settings() -> Settings:
    return Settings()
