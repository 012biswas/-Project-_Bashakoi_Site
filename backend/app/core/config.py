from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = ""
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_key: str = ""
    supabase_jwt_secret: str = ""

    chat_keys: str = Field(default='{"1":""}')
    chat_active_key_version: int = 1

    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])
    hold_hours: int = 48
    settle_days: int = 30
    feature_bounce_score: bool = False

    assessment_underpriced_threshold: float = -0.15
    assessment_overpriced_threshold: float = 0.15


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
