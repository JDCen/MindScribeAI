from __future__ import annotations

import logging
from typing import Iterator, Optional

import numpy as np

from src.audio.audio_capture import AudioCapture
from src.audio.devices import get_loopback_microphone, resolve_speaker

logger = logging.getLogger(__name__)

# WASAPI on Windows records reliably in stereo; mono can return garbage.
_CAPTURE_CHANNELS = 2


def _to_mono_float32(data: np.ndarray) -> np.ndarray:
    if data.ndim == 1:
        return data.astype(np.float32)
    return data.mean(axis=1).astype(np.float32)


def _resample_to_rate(mono: np.ndarray, source_rate: int, target_rate: int) -> np.ndarray:
    if source_rate == target_rate or len(mono) == 0:
        return mono
    target_len = max(1, int(round(len(mono) * target_rate / source_rate)))
    indices = np.linspace(0, len(mono) - 1, target_len)
    return np.interp(indices, np.arange(len(mono)), mono).astype(np.float32)


def _float32_to_pcm16_bytes(mono: np.ndarray) -> bytes:
    clipped = np.clip(mono, -1.0, 1.0)
    return (clipped * 32767).astype(np.int16).tobytes()


class WasapiLoopbackAudioCapture(AudioCapture):
    def __init__(
        self,
        sample_rate: int = 16000,
        block_size: int = 1024,
        output_device: Optional[str] = None,
        capture_sample_rate: int = 48000,
    ):
        self.sample_rate = sample_rate
        self.block_size = block_size
        self.output_device = output_device
        self.capture_sample_rate = capture_sample_rate
        self.running = False
        self._loopback_mic = None
        self._speaker_id: Optional[str] = None

    def _invalidate_devices(self) -> None:
        self._loopback_mic = None
        self._speaker_id = None

    def _get_loopback_mic(self):
        speaker = resolve_speaker(self.output_device)
        speaker_id = str(speaker.id)
        if self._loopback_mic is not None and self._speaker_id == speaker_id:
            return self._loopback_mic
        self._loopback_mic = get_loopback_microphone(speaker)
        self._speaker_id = speaker_id
        logger.info(
            "Loopback WASAPI: salida=%s, micrófono=%s",
            speaker.name,
            self._loopback_mic.name,
        )
        return self._loopback_mic

    def _process_chunk(self, data: np.ndarray) -> bytes:
        mono = _to_mono_float32(data)
        mono = _resample_to_rate(mono, self.capture_sample_rate, self.sample_rate)
        return _float32_to_pcm16_bytes(mono)

    def start(self) -> None:
        self.running = True

    def stop(self) -> None:
        self.running = False
        self._invalidate_devices()

    def read_chunks(self) -> Iterator[bytes]:
        self.running = True
        loopback_mic = self._get_loopback_mic()
        with loopback_mic.recorder(
            samplerate=self.capture_sample_rate,
            channels=_CAPTURE_CHANNELS,
        ) as recorder:
            while self.running:
                data = recorder.record(numframes=self.block_size)
                yield self._process_chunk(data)
