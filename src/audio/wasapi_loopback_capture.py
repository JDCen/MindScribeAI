from typing import Iterator

from src.audio.audio_capture import AudioCapture


class WasapiLoopbackAudioCapture(AudioCapture):
    def __init__(
        self,
        sample_rate: int = 16000,
        channels: int = 1,
        block_size: int = 1024,
    ):
        self.sample_rate = sample_rate
        self.channels = channels
        self.block_size = block_size
        self.running = False
        self._speaker = None

    def _get_speaker(self):
        if self._speaker is None:
            import soundcard as sc

            self._speaker = sc.default_speaker()
        return self._speaker

    def start(self) -> None:
        self.running = True

    def stop(self) -> None:
        self.running = False

    def read_chunks(self) -> Iterator[bytes]:
        self.running = True
        speaker = self._get_speaker()
        with speaker.recorder(
            samplerate=self.sample_rate,
            channels=self.channels,
        ) as recorder:
            while self.running:
                data = recorder.record(numframes=self.block_size)
                pcm_data = (data * 32767).astype("int16").tobytes()
                yield pcm_data
