from abc import ABC, abstractmethod
from typing import Iterator


class AudioCapture(ABC):
    @abstractmethod
    def start(self) -> None:
        pass

    @abstractmethod
    def stop(self) -> None:
        pass

    @abstractmethod
    def read_chunks(self) -> Iterator[bytes]:
        pass
