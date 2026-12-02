import pytest

from src.llm.base import LLMProvider
from src.services.hybrid_llm_orchestrator import HybridLLMOrchestrator


class FakeRefiner(LLMProvider):
    async def generate(self, prompt, context=None, options=None):
        return f"[REFINADO]: {context or prompt}"


class FakeExpert(LLMProvider):
    async def generate(self, prompt, context=None, options=None):
        return f"[RESPUESTA]: {prompt} | contexto={context}"


@pytest.mark.asyncio
async def test_orchestrator_uses_refiner_then_expert() -> None:
    orchestrator = HybridLLMOrchestrator(
        refiner=FakeRefiner(),
        expert=FakeExpert(),
    )
    response = await orchestrator.answer_question(
        question="Resume esto",
        raw_transcript="texto bruto con ehm y ruido",
    )
    assert "[RESPUESTA]" in response
    assert "[REFINADO]" in response


@pytest.mark.asyncio
async def test_orchestrator_refine_only() -> None:
    orchestrator = HybridLLMOrchestrator(
        refiner=FakeRefiner(),
        expert=FakeExpert(),
    )
    refined = await orchestrator.refine_only("texto con ruido")
    assert "[REFINADO]" in refined


@pytest.mark.asyncio
async def test_orchestrator_set_provider_at_runtime() -> None:
    orchestrator = HybridLLMOrchestrator(
        refiner=FakeRefiner(),
        expert=FakeExpert(),
    )

    class NewExpert(LLMProvider):
        async def generate(self, prompt, context=None, options=None):
            return "nuevo expert"

    orchestrator.set_expert(NewExpert())
    response = await orchestrator.answer_question("pregunta", "contexto")
    assert response == "nuevo expert"
