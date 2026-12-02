import pytest

from src.llm.azure_foundry_provider import AzureFoundryLLMProvider
from src.llm.config import LLMConfig
from src.llm.factory import LLMProviderFactory
from src.llm.local_provider import LocalLLMProvider


def test_factory_creates_local_provider() -> None:
    config = LLMConfig(
        refiner_provider="local",
        expert_provider="local",
        local_base_url="http://localhost:11434",
        local_model="qwen2.5:1.5b",
    )
    provider = LLMProviderFactory.create("local", config)
    assert isinstance(provider, LocalLLMProvider)


def test_factory_creates_azure_foundry_provider() -> None:
    config = LLMConfig(
        refiner_provider="azure_foundry",
        expert_provider="azure_foundry",
        azure_ai_foundry_endpoint="https://test.services.ai.azure.com/",
        azure_ai_foundry_key="test_key",
        azure_ai_foundry_expert_model="gpt-4o-mini",
    )
    provider = LLMProviderFactory.create("azure_foundry", config)
    assert isinstance(provider, AzureFoundryLLMProvider)


def test_factory_raises_on_invalid_provider() -> None:
    config = LLMConfig(refiner_provider="invalid", expert_provider="invalid")
    with pytest.raises(ValueError, match="no soportado"):
        LLMProviderFactory.create("invalid", config)


def test_factory_creates_refiner_and_expert_independently() -> None:
    config = LLMConfig(
        refiner_provider="local",
        expert_provider="local",
        local_base_url="http://localhost:11434",
        local_model="qwen2.5:1.5b",
    )
    refiner = LLMProviderFactory.create_refiner(config)
    expert = LLMProviderFactory.create_expert(config)
    assert isinstance(refiner, LocalLLMProvider)
    assert isinstance(expert, LocalLLMProvider)
