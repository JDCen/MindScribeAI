import json
from typing import Any, Dict, Optional

import websockets

from src.llm.base import LLMProvider
from src.llm.config import LLMConfig


class CustomProtocolLLMProvider(LLMProvider):
    def __init__(self, config: LLMConfig):
        if not config.custom_protocol_url:
            raise ValueError("CUSTOM_PROTOCOL_URL es requerido")
        self.url = config.custom_protocol_url
        self.token = config.custom_protocol_token

    async def generate(
        self,
        prompt: str,
        context: Optional[str] = None,
        options: Optional[Dict[str, Any]] = None,
    ) -> str:
        payload = {
            "type": "generate",
            "token": self.token,
            "payload": {
                "prompt": prompt,
                "context": context or "",
                "options": options or {},
            },
        }
        async with websockets.connect(self.url) as ws:
            await ws.send(json.dumps(payload))
            raw = await ws.recv()

        return json.loads(raw).get("response", "").strip()
