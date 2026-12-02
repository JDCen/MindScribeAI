import httpx
import pytest
import respx

from src.llm.config import LLMConfig
from src.llm.local_provider import LocalLLMProvider


@pytest.mark.asyncio
@respx.mock
async def test_local_provider_generate() -> None:
    config = LLMConfig(
        local_base_url="http://localhost:11434",
        local_model="qwen2.5:1.5b",
    )
    provider = LocalLLMProvider(config)

    respx.post("http://localhost:11434/api/generate").mock(
        return_value=httpx.Response(
            200,
            json={"response": "Respuesta local de prueba"},
        )
    )

    result = await provider.generate(
        prompt="Resume la reunión",
        context="texto de contexto",
    )

    assert result == "Respuesta local de prueba"
    assert respx.calls.call_count == 1
