import httpx
from typing import Any, Dict, Optional

from src.llm.base import LLMProvider
from src.llm.config import LLMConfig


class MCPLLMProvider(LLMProvider):
    def __init__(self, config: LLMConfig):
        if not config.mcp_server_url:
            raise ValueError("MCP_SERVER_URL es requerido")
        self.server_url = config.mcp_server_url.rstrip("/")
        self.tool_name = config.mcp_tool_name or "meeting_assistant"

    async def generate(
        self,
        prompt: str,
        context: Optional[str] = None,
        options: Optional[Dict[str, Any]] = None,
    ) -> str:
        payload = {
            "tool": self.tool_name,
            "arguments": {
                "prompt": prompt,
                "context": context or "",
                "options": options or {},
            },
        }
        async with httpx.AsyncClient(timeout=90) as client:
            response = await client.post(f"{self.server_url}/invoke", json=payload)
            response.raise_for_status()

        return response.json().get("result", "").strip()
