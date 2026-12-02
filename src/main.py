"""Application entry point."""

from __future__ import annotations

import asyncio
import logging
import sys

from dotenv import load_dotenv
from PyQt6.QtWidgets import QApplication
import qasync

from src.audio.wasapi_loopback_capture import WasapiLoopbackAudioCapture
from src.config import AppConfig
from src.llm.config import LLMConfig
from src.llm.factory import LLMProviderFactory
from src.services.hybrid_llm_orchestrator import HybridLLMOrchestrator
from src.transcription.azure_speech_transcriber import AzureSpeechTranscriber
from src.transcription.transcription_service import TranscriptionService
from src.ui.main_window import MainWindow


def configure_logging(app_config: AppConfig) -> None:
    logging.basicConfig(
        level=getattr(logging, app_config.log_level.upper(), logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )


def build_services(app_config: AppConfig, llm_config: LLMConfig):
    refiner = LLMProviderFactory.create_refiner(llm_config)
    expert = LLMProviderFactory.create_expert(llm_config)
    orchestrator = HybridLLMOrchestrator(refiner=refiner, expert=expert)

    audio_capture = WasapiLoopbackAudioCapture(
        output_device=app_config.audio_output_device,
    )
    transcriber = AzureSpeechTranscriber(
        speech_key=app_config.azure_speech_key or "",
        region=app_config.azure_speech_region or "",
        language=app_config.azure_speech_language,
    )
    transcription_service = TranscriptionService(
        audio_capture=audio_capture,
        transcriber=transcriber,
    )

    return transcription_service, orchestrator


def main() -> int:
    load_dotenv()

    app_config = AppConfig.from_env()
    llm_config = LLMConfig.from_env()
    configure_logging(app_config)

    app = QApplication(sys.argv)
    loop = qasync.QEventLoop(app)
    asyncio.set_event_loop(loop)

    transcription_service, orchestrator = build_services(app_config, llm_config)
    window = MainWindow(
        transcription_service=transcription_service,
        orchestrator=orchestrator,
        llm_config=llm_config,
        llm_factory=LLMProviderFactory,
        app_config=app_config,
    )
    window.show()

    with loop:
        loop.run_forever()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
