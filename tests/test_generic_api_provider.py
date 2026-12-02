import httpx
import pytest
import respx

from src.llm.config import LLMConfig
from src.llm.generic_api_provider import GenericAPILLMProvider


@pytest.mark.asyncio
@respx.mock
async def test_generic_api_provider_generate() -> None:
    config = LLMConfig(
        generic_api_url="https://api.example.com/v1/chat/completions",
        generic_api_key="test-key",
        generic_api_model="fast-model",
    )
    provider = GenericAPILLMProvider(config)

    respx.post("https://api.example.com/v1/chat/completions").mock(
        return_value=httpx.Response(
            200,
            json={
                "choices": [
                    {"message": {"content": "Respuesta genérica"}},
                ]
            },
        )
    )

    result = await provider.generate(
        prompt="¿Cuál es el acuerdo?",
        context="discutieron el presupuesto",
    )

    assert result == "Respuesta genérica"
