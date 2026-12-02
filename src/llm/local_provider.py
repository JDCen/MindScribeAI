import httpx
from typing import Any, Dict, Optional

from src.llm.base import LLMProvider
from src.llm.config import LLMConfig


class LocalLLMProvider(LLMProvider):
    def __init__(self, config: LLMConfig):
        self.base_url = (config.local_base_url or "http://localhost:11434").rstrip("/")
        self.model = config.local_model or "qwen2.5:1.5b"

    async def generate(
        self,
        prompt: str,
        context: Optional[str] = None,
        options: Optional[Dict[str, Any]] = None,
    ) -> str:
        payload: Dict[str, Any] = {
            "model": self.model,
            "prompt": self._build_prompt(prompt, context),
            "stream": False,
            "options": {
                "temperature": 0.3,
                "num_predict": 200,
            },
        }
        if options:
            payload["options"].update(options)

        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(
                f"{self.base_url}/api/generate",
                json=payload,
            )
            response.raise_for_status()

        return response.json().get("response", "").strip()

    def _build_prompt(self, prompt: str, context: Optional[str]) -> str:
        return (
            "Eres un asistente de reuniones en tiempo real. "
            "Responde de forma breve, clara y profesional.\n\n"
            f"Contexto:\n{context or ''}\n\n"
            f"Solicitud:\n{prompt}"
        )
