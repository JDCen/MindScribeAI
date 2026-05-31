import pytest

from src.llm.base import LLMProvider
from src.services.hybrid_llm_orchestrator import HybridLLMOrchestrator


class FakeRefiner(LLMProvider):
    async def generate(self, prompt, context=None, options=None):
        return f"[REFINADO]: {context or prompt}"


class FakeExpert(LLMProvider):
    async def generate(self, prompt, context=None, options=None):
        return f"[RESPUESTA]: {prompt} | contexto={context}"


@pytest.mark.skip(reason="Scaffold: enable when pytest-asyncio is configured")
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
