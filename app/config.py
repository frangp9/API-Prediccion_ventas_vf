from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized application settings loaded from environment variables."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    app_name: str = "Inteligencia Comercial Predictiva"
    app_version: str = "1.0.0"
    api_prefix: str = ""
    cors_origins: list[str] = Field(default_factory=lambda: ["*"])

    model_base_dir: Path = Path("models/exported_models")
    metrics_path: Path = Path("models/exported_models/metrics_summary.csv")
    data_path: Path = Path("data/ventas_transacciones_diarias_v2.csv")

    default_months: int = 12
    log_level: str = "INFO"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings instance."""

    return Settings()
