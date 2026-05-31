from typing import Any, Dict, Optional

from src.llm.base import LLMProvider


class HybridLLMOrchestrator:
    """
    Orquestador de dos capas LLM desacopladas.

    Flujo:
        1. Refiner: limpia y resume la transcripción bruta
        2. Expert:  responde la pregunta usando el texto refinado
    """

    def __init__(self, refiner: LLMProvider, expert: LLMProvider):
        self.refiner = refiner
        self.expert = expert

    def set_refiner(self, provider: LLMProvider) -> None:
        self.refiner = provider

    def set_expert(self, provider: LLMProvider) -> None:
        self.expert = provider

    async def answer_question(
        self,
        question: str,
        raw_transcript: str,
        options: Optional[Dict[str, Any]] = None,
    ) -> str:
        refined_context = await self.refiner.generate(
            prompt="Limpia y resume este texto de reunión.",
            context=raw_transcript,
            options=options,
        )

        return await self.expert.generate(
            prompt=self._build_expert_prompt(question),
            context=refined_context,
            options=options,
        )

    async def refine_only(self, raw_text: str) -> str:
        return await self.refiner.generate(
            prompt="Limpia y resume este texto.",
            context=raw_text,
        )

    def _build_expert_prompt(self, question: str) -> str:
        return (
            f"Responde la siguiente solicitud usando el contexto de la reunión.\n\n"
            f"Solicitud: {question}\n\n"
            f"Reglas:\n"
            f"- Sé claro y breve.\n"
            f"- No inventes datos.\n"
            f"- Si falta información, dilo explícitamente.\n"
            f"- Usa bullets si corresponde."
        )
