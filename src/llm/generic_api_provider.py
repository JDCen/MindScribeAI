from typing import Any, Dict, Optional

from src.llm.base import LLMProvider
from src.llm.config import LLMConfig


class GenericAPILLMProvider(LLMProvider):
    def __init__(self, config: LLMConfig):
        self.api_url = config.generic_api_url
        self.api_key = config.generic_api_key
        self.model = config.generic_api_model

    async def generate(
        self,
        prompt: str,
        context: Optional[str] = None,
        options: Optional[Dict[str, Any]] = None,
    ) -> str:
        raise NotImplementedError("GenericAPILLMProvider.generate() not implemented yet")
