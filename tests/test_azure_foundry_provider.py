from unittest.mock import AsyncMock, MagicMock

import pytest

from src.llm.azure_foundry_provider import AzureFoundryLLMProvider
from src.llm.config import LLMConfig


@pytest.mark.asyncio
async def test_azure_foundry_provider_generate_expert() -> None:
    config = LLMConfig(
        azure_ai_foundry_endpoint="https://test.services.ai.azure.com/",
        azure_ai_foundry_key="test_key",
        azure_ai_foundry_expert_model="gpt-4o-mini",
        azure_ai_foundry_api_version="2024-02-15-preview",
    )

    mock_client = MagicMock()
    mock_message = MagicMock()
    mock_message.content = "Respuesta de Azure Foundry"
    mock_choice = MagicMock()
    mock_choice.message = mock_message
    mock_response = MagicMock()
    mock_response.choices = [mock_choice]
    mock_client.chat.completions.create = AsyncMock(return_value=mock_response)

    provider = AzureFoundryLLMProvider(config, role="expert", client=mock_client)
    result = await provider.generate(
        prompt="¿Qué decidieron?",
        context="contexto refinado",
    )

    assert result == "Respuesta de Azure Foundry"
    mock_client.chat.completions.create.assert_awaited_once()


@pytest.mark.asyncio
async def test_azure_foundry_provider_requires_credentials() -> None:
    config = LLMConfig()
    with pytest.raises(ValueError, match="AZURE_AI_FOUNDRY_ENDPOINT"):
        AzureFoundryLLMProvider(config)
