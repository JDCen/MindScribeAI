from typing import Callable, Optional

from src.transcription.base import Transcriber


class AzureSpeechTranscriber(Transcriber):
    def __init__(self, speech_key: str, region: str, language: str = "es-CO"):
        self.on_partial_result: Optional[Callable[[str], None]] = None
        self.on_final_result: Optional[Callable[[str], None]] = None
        self.speech_key = speech_key
        self.region = region
        self.language = language
        self._recognizer = None
        self._push_stream = None

    def _ensure_recognizer(self) -> None:
        if self._recognizer is not None:
            return

        import azure.cognitiveservices.speech as speechsdk

        speech_config = speechsdk.SpeechConfig(
            subscription=self.speech_key,
            region=self.region,
        )
        speech_config.speech_recognition_language = self.language

        audio_format = speechsdk.audio.AudioStreamFormat(
            samples_per_second=16000,
            bits_per_sample=16,
            channels=1,
        )
        self._push_stream = speechsdk.audio.PushAudioInputStream(
            stream_format=audio_format,
        )
        audio_config = speechsdk.audio.AudioConfig(stream=self._push_stream)
        self._recognizer = speechsdk.SpeechRecognizer(
            speech_config=speech_config,
            audio_config=audio_config,
        )
        self._recognizer.recognizing.connect(self._handle_partial)
        self._recognizer.recognized.connect(self._handle_final)

    def _handle_partial(self, evt) -> None:
        if evt.result and evt.result.text and self.on_partial_result:
            self.on_partial_result(evt.result.text)

    def _handle_final(self, evt) -> None:
        if evt.result and evt.result.text and self.on_final_result:
            self.on_final_result(evt.result.text)

    def write_audio(self, audio_chunk: bytes) -> None:
        self._ensure_recognizer()
        self._push_stream.write(audio_chunk)

    def start(self) -> None:
        self._ensure_recognizer()
        self._recognizer.start_continuous_recognition()

    def stop(self) -> None:
        if self._recognizer is not None:
            self._recognizer.stop_continuous_recognition()
        if self._push_stream is not None:
            self._push_stream.close()

    def set_on_partial_result(self, callback: Callable[[str], None]) -> None:
        self.on_partial_result = callback

    def set_on_final_result(self, callback: Callable[[str], None]) -> None:
        self.on_final_result = callback
