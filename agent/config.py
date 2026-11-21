"""Application settings, loaded from .env via pydantic-settings."""
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    MODEL_PATH: str | None = None
    N_GPU_LAYERS: int = -1
    N_CTX: int = 2048
    LLM_TEMPERATURE: float = 0.0
    LLM_MAX_TOKENS: int = 256
    DB_PATH: str = "data/audit.db"
    ANSIBLE_INVENTORY: str = "ansible/inventory.ini"
    ANSIBLE_TIMEOUT: int = 300
    LOG_LEVEL: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    return Settings()
