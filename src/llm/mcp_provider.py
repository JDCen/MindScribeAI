from typing import Any, Dict, Optional

from src.llm.base import LLMProvider
from src.llm.config import LLMConfig


class MCPLLMProvider(LLMProvider):
    def __init__(self, config: LLMConfig):
        self.server_url = (config.mcp_server_url or "").rstrip("/")
        self.tool_name = config.mcp_tool_name or "meeting_assistant"

    async def generate(
        self,
        prompt: str,
        context: Optional[str] = None,
        options: Optional[Dict[str, Any]] = None,
    ) -> str:
        raise NotImplementedError("MCPLLMProvider.generate() not implemented yet")
