"""In-memory buffer for live transcription fragments."""


class MeetingContextService:
    def __init__(self) -> None:
        self._fragments: list[str] = []

    def add_fragment(self, text: str) -> None:
        if text.strip():
            self._fragments.append(text.strip())

    def get_context(self) -> str:
        return "\n".join(self._fragments)

    def clear(self) -> None:
        self._fragments.clear()

    @property
    def fragment_count(self) -> int:
        return len(self._fragments)
