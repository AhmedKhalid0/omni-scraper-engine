"""Configuration settings loader for Omni-Scraper-Engine."""

import os
from pathlib import Path
from typing import Optional

try:
    from pydantic_settings import BaseSettings, SettingsConfigDict
    from pydantic import Field

    class Settings(BaseSettings):
        """Application runtime configuration."""

        model_config = SettingsConfigDict(
            env_file=".env",
            env_file_encoding="utf-8",
            extra="ignore",
        )

        app_name: str = "omni-scraper-engine"
        app_env: str = "development"
        log_level: str = "INFO"

        host: str = "127.0.0.1"
        port: int = 8096

        default_concurrency: int = 5
        default_request_timeout: int = 15
        default_retry_attempts: int = 3
        default_delay_seconds: float = 1.0

        telegram_bot_token: Optional[str] = None
        telegram_chat_id: Optional[str] = None
        webhook_alert_url: Optional[str] = None

        db_path: Path = Field(default_factory=lambda: Path("./data/omni_scraper.sqlite"))
        data_dir: Path = Field(default_factory=lambda: Path("./data"))
        outputs_dir: Path = Field(default_factory=lambda: Path("./outputs"))

        def ensure_directories(self) -> None:
            """Ensures required data and outputs directories exist."""
            self.data_dir.mkdir(parents=True, exist_ok=True)
            self.outputs_dir.mkdir(parents=True, exist_ok=True)

except ImportError:
    from pydantic import BaseModel, Field

    class Settings(BaseModel):  # type: ignore
        """Fallback configuration settings model."""

        app_name: str = "omni-scraper-engine"
        app_env: str = "development"
        log_level: str = "INFO"

        host: str = "127.0.0.1"
        port: int = 8096

        default_concurrency: int = 5
        default_request_timeout: int = 15
        default_retry_attempts: int = 3
        default_delay_seconds: float = 1.0

        telegram_bot_token: Optional[str] = None
        telegram_chat_id: Optional[str] = None
        webhook_alert_url: Optional[str] = None

        db_path: Path = Field(default_factory=lambda: Path("./data/omni_scraper.sqlite"))
        data_dir: Path = Field(default_factory=lambda: Path("./data"))
        outputs_dir: Path = Field(default_factory=lambda: Path("./outputs"))

        def ensure_directories(self) -> None:
            self.data_dir.mkdir(parents=True, exist_ok=True)
            self.outputs_dir.mkdir(parents=True, exist_ok=True)


_settings_instance: Optional[Settings] = None


def get_settings() -> Settings:
    """Returns singleton Settings instance."""
    global _settings_instance
    if _settings_instance is None:
        _settings_instance = Settings()
    return _settings_instance
