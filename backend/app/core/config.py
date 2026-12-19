from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str
    supabase_url: str
    supabase_secret_key: str

    chat_keys: str = Field(default='{"1":""}')
    chat_active_key_version: int = 1

    cors_origins: list[str]
    hold_hours: int = 48
    settle_days: int = 30
    feature_bounce_score: bool = False
    use_pg_cron: bool = False  # true when Supabase pg_cron already runs the DB-side jobs
    cookie_secure: bool = False  # set true behind HTTPS
    auth_rate_limit: str = "20/minute"

    media_bucket: str = "listing-media"
    nid_bucket: str = "nid-temp"
    max_media_bytes: int = 5 * 1024 * 1024
    max_media_per_listing: int = 10

    assessment_underpriced_threshold: float = -0.15
    assessment_overpriced_threshold: float = 0.15


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
