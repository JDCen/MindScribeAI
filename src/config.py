"""Application-wide configuration loaded from environment variables."""

from __future__ import annotations

import os
from typing import Optional

from pydantic import BaseModel, Field


class AppConfig(BaseModel):
    """Global app settings (Azure Speech, logging, environment)."""

    app_env: str = Field(default="development", alias="APP_ENV")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    azure_speech_key: Optional[str] = Field(default=None, alias="AZURE_SPEECH_KEY")
    azure_speech_region: Optional[str] = Field(default=None, alias="AZURE_SPEECH_REGION")
    azure_speech_language: str = Field(default="es-CO", alias="AZURE_SPEECH_LANGUAGE")

    audio_output_device: Optional[str] = Field(
        default=None,
        alias="AUDIO_OUTPUT_DEVICE",
        description="Optional speaker name substring or id for WASAPI loopback",
    )

    model_config = {"populate_by_name": True}

    @classmethod
    def from_env(cls) -> "AppConfig":
        """Build configuration from current process environment."""
        return cls(
            APP_ENV=os.getenv("APP_ENV", "development"),
            LOG_LEVEL=os.getenv("LOG_LEVEL", "INFO"),
            AZURE_SPEECH_KEY=os.getenv("AZURE_SPEECH_KEY"),
            AZURE_SPEECH_REGION=os.getenv("AZURE_SPEECH_REGION"),
            AZURE_SPEECH_LANGUAGE=os.getenv("AZURE_SPEECH_LANGUAGE", "es-CO"),
            AUDIO_OUTPUT_DEVICE=os.getenv("AUDIO_OUTPUT_DEVICE"),
        )

    def require_azure_speech(self) -> None:
        """Validate Azure Speech credentials before starting transcription."""
        if not self.azure_speech_key or self.azure_speech_key.startswith("your_"):
            raise ValueError(
                "AZURE_SPEECH_KEY no está configurada. Edita .env con una clave válida."
            )
        if not self.azure_speech_region:
            raise ValueError(
                "AZURE_SPEECH_REGION no está configurada. Edita .env con una región válida."
            )
