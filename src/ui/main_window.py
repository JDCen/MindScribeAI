import asyncio
import logging
from typing import Any

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from src.ui.widgets import PROVIDERS

logger = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    final_transcript_received = pyqtSignal(str)
    partial_transcript_received = pyqtSignal(str)

    def __init__(
        self,
        transcription_service: Any,
        orchestrator: Any,
        llm_config: Any,
        llm_factory: Any,
        app_config: Any = None,
    ):
        super().__init__()
        self.transcription_service = transcription_service
        self.orchestrator = orchestrator
        self.llm_config = llm_config
        self.llm_factory = llm_factory
        self.app_config = app_config

        self.setWindowTitle("Real-Time Meet Transcriber & Hybrid LLM Assistant")
        self.resize(1400, 900)

        self.transcript_panel = QTextEdit()
        self.context_panel = QTextEdit()
        self.question_panel = QTextEdit()
        self.refined_panel = QTextEdit()
        self.refined_panel.setReadOnly(True)
        self.response_panel = QTextEdit()
        self.response_panel.setReadOnly(True)

        from PyQt6.QtWidgets import QComboBox

        self.refiner_selector = QComboBox()
        self.refiner_selector.addItems(PROVIDERS)
        self.refiner_selector.setCurrentText(llm_config.refiner_provider)
        self.refiner_selector.currentTextChanged.connect(self.on_refiner_changed)

        self.expert_selector = QComboBox()
        self.expert_selector.addItems(PROVIDERS)
        self.expert_selector.setCurrentText(llm_config.expert_provider)
        self.expert_selector.currentTextChanged.connect(self.on_expert_changed)

        self.start_btn = QPushButton("▶ Iniciar transcripción")
        self.stop_btn = QPushButton("■ Detener transcripción")
        self.copy_btn = QPushButton("→ Copiar selección al contexto")
        self.ask_btn = QPushButton("⚡ Generar respuesta")

        self.start_btn.clicked.connect(self.start_transcription)
        self.stop_btn.clicked.connect(self.stop_transcription)
        self.copy_btn.clicked.connect(self.copy_selection_to_context)
        self.ask_btn.clicked.connect(self.ask_llm)

        self._build_layout()

        self.final_transcript_received.connect(self.append_final_transcript)
        self.partial_transcript_received.connect(self.append_partial_transcript)

        if hasattr(self.transcription_service, "transcriber"):
            transcriber = self.transcription_service.transcriber
            transcriber.set_on_final_result(self.final_transcript_received.emit)
            transcriber.set_on_partial_result(self.partial_transcript_received.emit)

    def _build_layout(self) -> None:
        main = QVBoxLayout()

        providers_row = QHBoxLayout()
        providers_row.addWidget(QLabel("🔧 Refiner (limpia texto):"))
        providers_row.addWidget(self.refiner_selector)
        providers_row.addWidget(QLabel("🧠 Expert (responde):"))
        providers_row.addWidget(self.expert_selector)
        main.addLayout(providers_row)

        columns = QHBoxLayout()

        left = QVBoxLayout()
        left.addWidget(QLabel("📝 Transcripción en vivo"))
        left.addWidget(self.transcript_panel)
        left.addWidget(self.start_btn)
        left.addWidget(self.stop_btn)
        left.addWidget(self.copy_btn)

        right = QVBoxLayout()
        right.addWidget(QLabel("📋 Contexto seleccionado"))
        right.addWidget(self.context_panel)
        right.addWidget(QLabel("❓ Pregunta"))
        right.addWidget(self.question_panel)
        right.addWidget(self.ask_btn)
        right.addWidget(QLabel("✨ Texto refinado (por Refiner)"))
        right.addWidget(self.refined_panel)
        right.addWidget(QLabel("💬 Respuesta del Expert"))
        right.addWidget(self.response_panel)

        columns.addLayout(left)
        columns.addLayout(right)
        main.addLayout(columns)

        container = QWidget()
        container.setLayout(main)
        self.setCentralWidget(container)

    def start_transcription(self) -> None:
        try:
            if self.app_config is not None:
                self.app_config.require_azure_speech()
            self.transcription_service.start()
        except Exception as exc:
            logger.exception("Error al iniciar transcripción")
            self.transcript_panel.append(f"❌ Error: {exc}")

    def stop_transcription(self) -> None:
        self.transcription_service.stop()

    def append_partial_transcript(self, text: str) -> None:
        cursor = self.transcript_panel.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        self.transcript_panel.setTextCursor(cursor)
        self.transcript_panel.insertPlainText(f"… {text}")

    def append_final_transcript(self, text: str) -> None:
        self.transcript_panel.append(text)

    def copy_selection_to_context(self) -> None:
        cursor = self.transcript_panel.textCursor()
        selected = cursor.selectedText()
        if selected:
            self.context_panel.setPlainText(selected)

    def on_refiner_changed(self, provider_name: str) -> None:
        self.llm_config.refiner_provider = provider_name
        provider = self.llm_factory.create_refiner(self.llm_config)
        self.orchestrator.set_refiner(provider)

    def on_expert_changed(self, provider_name: str) -> None:
        self.llm_config.expert_provider = provider_name
        provider = self.llm_factory.create_expert(self.llm_config)
        self.orchestrator.set_expert(provider)

    def ask_llm(self) -> None:
        question = self.question_panel.toPlainText().strip()
        raw_context = self.context_panel.toPlainText().strip()

        if not question:
            self.response_panel.setPlainText("⚠️ Escribe una pregunta primero.")
            return

        async def run() -> None:
            try:
                self.ask_btn.setEnabled(False)
                self.response_panel.setPlainText("⏳ Procesando...")
                self.refined_panel.setPlainText("⏳ Refinando texto...")

                refined = await self.orchestrator.refine_only(raw_context)
                self.refined_panel.setPlainText(refined)

                response = await self.orchestrator.answer_question(
                    question=question,
                    raw_transcript=raw_context,
                )
                self.response_panel.setPlainText(response)

            except Exception as exc:
                self.response_panel.setPlainText(f"❌ Error: {exc}")
            finally:
                self.ask_btn.setEnabled(True)

        asyncio.ensure_future(run())
