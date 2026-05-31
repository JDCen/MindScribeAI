from abc import ABC, abstractmethod
from typing import Callable


class Transcriber(ABC):
    @abstractmethod
    def start(self) -> None:
        pass

    @abstractmethod
    def stop(self) -> None:
        pass

    @abstractmethod
    def set_on_partial_result(self, callback: Callable[[str], None]) -> None:
        pass

    @abstractmethod
    def set_on_final_result(self, callback: Callable[[str], None]) -> None:
        pass
