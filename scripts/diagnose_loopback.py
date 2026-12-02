"""Quick WASAPI loopback diagnostic (run from project root with venv Python)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import soundcard as sc

from src.audio.devices import get_loopback_microphone

speaker = sc.default_speaker()
print("Salida:", speaker.name, speaker.id)

mic = get_loopback_microphone(speaker)
print("Loopback:", mic.name, getattr(mic, "isloopback", None))

with mic.recorder(samplerate=48000, channels=2) as recorder:
    data = recorder.record(numframes=4800)

print("OK, shape:", data.shape, "max:", float(np.max(np.abs(data))))
