from typing import Any, Dict, Optional

from src.llm.base import LLMProvider
from src.llm.config import LLMConfig


class LocalLLMProvider(LLMProvider):
    def __init__(self, config: LLMConfig):
        self.base_url = config.local_base_url or "http://localhost:11434"
        self.model = config.local_model or "qwen2.5:1.5b"

    async def generate(
        self,
        prompt: str,
        context: Optional[str] = None,
        options: Optional[Dict[str, Any]] = None,
    ) -> str:
        raise NotImplementedError("LocalLLMProvider.generate() not implemented yet")
