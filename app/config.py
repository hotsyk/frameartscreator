from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="ARTCREATOR_", env_file=".env", extra="ignore")

    s3_endpoint_url: str | None = None
    s3_region: str = "us-east-1"
    s3_bucket: str = "frame-images"
    s3_access_key_id: str = "minioadmin"
    s3_secret_access_key: str = "minioadmin"

    public_base_url: str = "http://localhost:8000"
    ttl_seconds: int = 86_400
    max_upload_bytes: int = 25 * 1024 * 1024

    tv_port: int = 8002
    tv_timeout: float = 10.0
    tv_token_file: str | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()
