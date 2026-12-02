import httpx
from typing import Any, Dict, Optional

from src.llm.base import LLMProvider
from src.llm.config import LLMConfig


class GenericAPILLMProvider(LLMProvider):
    def __init__(self, config: LLMConfig):
        if not config.generic_api_url:
            raise ValueError("GENERIC_API_URL es requerido")
        self.api_url = config.generic_api_url
        self.api_key = config.generic_api_key
        self.model = config.generic_api_model

    async def generate(
        self,
        prompt: str,
        context: Optional[str] = None,
        options: Optional[Dict[str, Any]] = None,
    ) -> str:
        options = options or {}
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": "Eres un asistente de reuniones. Responde breve y profesionalmente.",
                },
                {
                    "role": "user",
                    "content": f"Contexto:\n{context or ''}\n\nSolicitud:\n{prompt}",
                },
            ],
            "temperature": options.get("temperature", 0.3),
            "max_tokens": options.get("max_tokens", 200),
        }

        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(self.api_url, headers=headers, json=payload)
            response.raise_for_status()

        try:
            return response.json()["choices"][0]["message"]["content"].strip()
        except (KeyError, IndexError, TypeError):
            return str(response.json())
