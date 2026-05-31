import threading
from typing import Any


class TranscriptionService:
    def __init__(self, audio_capture: Any, transcriber: Any):
        self.audio_capture = audio_capture
        self.transcriber = transcriber
        self.running = False
        self.thread: threading.Thread | None = None

    def start(self) -> None:
        self.running = True
        self.audio_capture.start()
        self.transcriber.start()
        self.thread = threading.Thread(target=self._audio_loop, daemon=True)
        self.thread.start()

    def stop(self) -> None:
        self.running = False
        self.audio_capture.stop()
        self.transcriber.stop()

    def _audio_loop(self) -> None:
        for chunk in self.audio_capture.read_chunks():
            if not self.running:
                break
            self.transcriber.write_audio(chunk)
