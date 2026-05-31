import pytest

from src.llm.config import LLMConfig
from src.llm.factory import LLMProviderFactory
from src.llm.local_provider import LocalLLMProvider


@pytest.mark.skip(reason="Scaffold: implement in Phase 6")
def test_factory_creates_local_provider() -> None:
    config = LLMConfig(
        refiner_provider="local",
        expert_provider="local",
        local_base_url="http://localhost:11434",
        local_model="qwen2.5:1.5b",
    )
    provider = LLMProviderFactory.create("local", config)
    assert isinstance(provider, LocalLLMProvider)
