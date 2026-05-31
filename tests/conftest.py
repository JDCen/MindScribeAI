"""Shared pytest fixtures and fakes."""

from typing import Any, Dict, Optional

from src.llm.base import LLMProvider


class FakeLLMProvider(LLMProvider):
    """Configurable fake provider for orchestrator and service tests."""

    def __init__(self, response: str = "fake response") -> None:
        self.response = response
        self.last_prompt: str | None = None
        self.last_context: str | None = None
        self.last_options: Dict[str, Any] | None = None

    async def generate(
        self,
        prompt: str,
        context: Optional[str] = None,
        options: Optional[Dict[str, Any]] = None,
    ) -> str:
        self.last_prompt = prompt
        self.last_context = context
        self.last_options = options
        return self.response
