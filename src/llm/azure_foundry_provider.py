from typing import Any, Dict, Optional

from src.llm.base import LLMProvider
from src.llm.config import LLMConfig


class AzureFoundryLLMProvider(LLMProvider):
    """
    Proveedor para Azure AI Foundry.
    Compatible con Azure OpenAI y modelos desplegados en Azure AI Studio.
    """

    REFINER_SYSTEM_PROMPT = (
        "Eres un procesador de texto especializado en reuniones. "
        "Tu única tarea es limpiar y resumir el texto que recibes."
    )

    EXPERT_SYSTEM_PROMPT = (
        "Eres un asistente experto de reuniones en tiempo real. "
        "Responde de forma concisa, precisa y profesional."
    )

    def __init__(self, config: LLMConfig, role: str = "expert"):
        self.config = config
        self.role = role
        self.model = (
            config.azure_ai_foundry_refiner_model
            if role == "refiner"
            else config.azure_ai_foundry_expert_model
        ) or "gpt-4o-mini"
        self._client = None

    async def generate(
        self,
        prompt: str,
        context: Optional[str] = None,
        options: Optional[Dict[str, Any]] = None,
    ) -> str:
        raise NotImplementedError("AzureFoundryLLMProvider.generate() not implemented yet")
