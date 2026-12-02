from typing import Any, AsyncIterator, Dict, Optional

from openai import AsyncAzureOpenAI

from src.llm.base import LLMProvider
from src.llm.config import LLMConfig


class AzureFoundryLLMProvider(LLMProvider):
    """
    Proveedor para Azure AI Foundry.
    Compatible con Azure OpenAI y modelos desplegados en Azure AI Studio.
    """

    REFINER_SYSTEM_PROMPT = (
        "Eres un procesador de texto especializado en reuniones. "
        "Tu única tarea es limpiar y resumir el texto que recibes: "
        "elimina muletillas ('ehm', 'este', 'o sea'), repeticiones, "
        "frases incompletas y ruido. "
        "Devuelve únicamente el texto limpio y resumido, sin comentarios adicionales. "
        "Máximo 3 párrafos cortos."
    )

    EXPERT_SYSTEM_PROMPT = (
        "Eres un asistente experto de reuniones en tiempo real. "
        "Responde de forma concisa, precisa y profesional. "
        "Usa el contexto de la reunión para fundamentar tu respuesta. "
        "No inventes información. Si falta contexto, dilo explícitamente. "
        "Máximo 4 frases, salvo que se pida lo contrario."
    )

    def __init__(
        self,
        config: LLMConfig,
        role: str = "expert",
        client: AsyncAzureOpenAI | None = None,
    ):
        if not config.azure_ai_foundry_endpoint:
            raise ValueError("AZURE_AI_FOUNDRY_ENDPOINT es requerido")
        if not config.azure_ai_foundry_key:
            raise ValueError("AZURE_AI_FOUNDRY_KEY es requerido")

        self.role = role
        self.model = (
            config.azure_ai_foundry_refiner_model
            if role == "refiner"
            else config.azure_ai_foundry_expert_model
        ) or "gpt-4o-mini"

        # Quita cualquier sufijo /openai que se haya pegado en el .env
        endpoint = config.azure_ai_foundry_endpoint.split("/openai")[0]

        self.client = client or AsyncAzureOpenAI(
            azure_endpoint=endpoint,
            api_key=config.azure_ai_foundry_key,
            api_version=config.azure_ai_foundry_api_version or "2024-02-15-preview",
        )

    def _build_request(
        self,
        prompt: str,
        context: Optional[str],
        options: Optional[Dict[str, Any]],
    ) -> Dict[str, Any]:
        options = options or {}

        if self.role == "refiner":
            instructions = self.REFINER_SYSTEM_PROMPT
            user_content = f"Texto a limpiar:\n{context or prompt}"
            default_max = 500
        else:
            instructions = self.EXPERT_SYSTEM_PROMPT
            user_content = f"Contexto de la reunión:\n{context or ''}\n\nSolicitud:\n{prompt}"
            default_max = 1500

        return {
            "model": self.model,
            "instructions": instructions,
            "input": user_content,
            "max_output_tokens": options.get("max_output_tokens", default_max),
        }

    async def generate(
        self,
        prompt: str,
        context: Optional[str] = None,
        options: Optional[Dict[str, Any]] = None,
    ) -> str:
        request = self._build_request(prompt, context, options)
        response = await self.client.responses.create(**request)
        return (response.output_text or "").strip()

    async def generate_stream(
        self,
        prompt: str,
        context: Optional[str] = None,
        options: Optional[Dict[str, Any]] = None,
    ) -> AsyncIterator[str]:
        request = self._build_request(prompt, context, options)
        stream = await self.client.responses.create(**request, stream=True)
        async for event in stream:
            if event.type == "response.output_text.delta":
                yield event.delta
