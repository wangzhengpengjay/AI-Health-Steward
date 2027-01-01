"""Application settings loaded from environment / .env."""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


def _find_env_file() -> str:
    """Locate .env: prefer ENV_FILE / /app/.env (Docker) / backend/.env, fall back to ../.env (local dev)."""
    candidates = [
        os.environ.get("ENV_FILE", ""),
        "/app/.env",            # Docker container
        ".env",                 # cwd (e.g. backend/.env or /app/.env)
        str(Path(__file__).resolve().parents[2] / ".env"),  # backend/.env
        "../.env",              # local dev (backend/ is cwd)
        str(Path(__file__).resolve().parents[3] / ".env"),  # project root from config.py
    ]
    for p in candidates:
        if p and os.path.isfile(p):
            return p
    if os.path.isdir("/app"):
        return "/app/.env"
    return str(Path(__file__).resolve().parents[2] / ".env")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_find_env_file(),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # App
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000
    APP_DEBUG: bool = True
    CORS_ORIGINS: str = "http://localhost:5173"

    # Auth (P0-3): 留空 = 本地开放模式；非空 = 要求 Authorization: Bearer <token>
    AUTH_TOKEN: str = ""
    # Rate limit (P0-3): /chat 与 /chat/stream 每成员每分钟最大请求数
    CHAT_RATE_LIMIT_PER_MIN: int = 20

    # Postgres
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "health_steward"
    POSTGRES_USER: str = "health"
    POSTGRES_PASSWORD: str = "changeme"

    # Multimodal model API
    MULTIMODAL_API_BASE: str = "https://api.openai.com/v1"
    MULTIMODAL_API_KEY: str = ""
    MULTIMODAL_API_MODEL: str = "gpt-4o"

    # Text model API
    TEXT_API_BASE: str = "https://api.openai.com/v1"
    TEXT_API_KEY: str = ""
    TEXT_API_MODEL: str = "gpt-4o-mini"

    # Local LLM
    LOCAL_LLM_BASE: str = "http://localhost:11434/v1"
    LOCAL_LLM_MODEL: str = "llama3"

    # Text provider routing: text_api | local_llm
    TEXT_PROVIDER_PRIORITY: str = "text_api"

    # Embedding model (for RAG knowledge base)
    EMBEDDING_API_BASE: str = ""  # defaults to TEXT_API_BASE if empty
    EMBEDDING_API_KEY: str = ""   # defaults to TEXT_API_KEY if empty
    EMBEDDING_MODEL: str = ""

    # Feishu bot (V0.4)
    FEISHU_APP_ID: str = ""
    FEISHU_APP_SECRET: str = ""
    FEISHU_VERIFICATION_TOKEN: str = ""
    FEISHU_ENCRYPT_KEY: str = ""

    # User data directory for health files (reports, summaries).
    # Docker: /app/userdata (bind-mounted to host via docker-compose).
    # Local dev: ~/Documents/健康管家 (visible in Finder/Documents).
    USERDATA_DIR: str = str(Path.home() / "Documents" / "健康管家")

    # Legacy upload dir (kept for backward-compat file reads).
    UPLOAD_DIR: str = str(Path(__file__).resolve().parents[2] / "uploads")

    @property
    def DATABASE_URL(self) -> str:
        return (
            f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    @property
    def SYNC_DATABASE_URL(self) -> str:
        """Sync URL used by Alembic migrations."""
        return (
            f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def env_file_path(self) -> str:
        return self.model_config.get("env_file", "")

    def reload(self) -> "Settings":
        """Reload settings from .env file (after writing new config)."""
        get_settings.cache_clear()
        return get_settings()


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
