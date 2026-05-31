from typing import Any, Dict, Optional

from src.llm.base import LLMProvider
from src.llm.config import LLMConfig


class CustomProtocolLLMProvider(LLMProvider):
    def __init__(self, config: LLMConfig):
        self.url = config.custom_protocol_url
        self.token = config.custom_protocol_token

    async def generate(
        self,
        prompt: str,
        context: Optional[str] = None,
        options: Optional[Dict[str, Any]] = None,
    ) -> str:
        raise NotImplementedError("CustomProtocolLLMProvider.generate() not implemented yet")
