"""Tests for WASAPI loopback capture (mocked soundcard)."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import numpy as np
import pytest

from src.audio.wasapi_loopback_capture import (
    WasapiLoopbackAudioCapture,
    _float32_to_pcm16_bytes,
    _resample_to_rate,
    _to_mono_float32,
)


def test_to_mono_float32_stereo():
    stereo = np.array([[0.5, -0.5], [1.0, 0.0]], dtype=np.float32)
    mono = _to_mono_float32(stereo)
    assert mono.shape == (2,)
    np.testing.assert_allclose(mono, [0.0, 0.5], atol=1e-6)


def test_resample_to_rate_halves_length():
    mono = np.ones(4800, dtype=np.float32)
    resampled = _resample_to_rate(mono, 48000, 16000)
    assert len(resampled) == 1600


def test_float32_to_pcm16_bytes_length():
    mono = np.zeros(1024, dtype=np.float32)
    pcm = _float32_to_pcm16_bytes(mono)
    assert len(pcm) == 1024 * 2
    assert isinstance(pcm, bytes)


@patch("src.audio.wasapi_loopback_capture.get_loopback_microphone")
@patch("src.audio.wasapi_loopback_capture.resolve_speaker")
def test_read_chunks_uses_loopback_microphone_not_speaker_recorder(
    mock_resolve_speaker,
    mock_get_loopback_mic,
):
    mock_speaker = MagicMock()
    mock_speaker.id = "speaker-1"
    mock_speaker.name = "Headphones"
    mock_resolve_speaker.return_value = mock_speaker

    mock_loopback = MagicMock()
    mock_loopback.name = "Headphones (loopback)"
    mock_get_loopback_mic.return_value = mock_loopback

    stereo_chunk = np.zeros((1024, 2), dtype=np.float32)
    mock_recorder = MagicMock()
    mock_recorder.record.return_value = stereo_chunk
    mock_loopback.recorder.return_value.__enter__.return_value = mock_recorder

    capture = WasapiLoopbackAudioCapture(
        sample_rate=16000,
        block_size=1024,
        capture_sample_rate=48000,
    )

    gen = capture.read_chunks()
    chunk = next(gen)
    capture.running = False
    capture.stop()

    mock_get_loopback_mic.assert_called()
    mock_loopback.recorder.assert_called_once_with(
        samplerate=48000,
        channels=2,
    )
    expected_samples = max(1, int(round(1024 * 16000 / 48000)))
    assert len(chunk) == expected_samples * 2
