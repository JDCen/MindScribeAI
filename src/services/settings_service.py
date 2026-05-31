"""Runtime read/write of LLM provider preferences."""

from src.llm.config import LLMConfig


class SettingsService:
    def __init__(self, llm_config: LLMConfig) -> None:
        self._llm_config = llm_config

    @property
    def llm_config(self) -> LLMConfig:
        return self._llm_config

    def get_refiner_provider(self) -> str:
        return self._llm_config.refiner_provider

    def set_refiner_provider(self, provider_name: str) -> None:
        self._llm_config.refiner_provider = provider_name

    def get_expert_provider(self) -> str:
        return self._llm_config.expert_provider

    def set_expert_provider(self, provider_name: str) -> None:
        self._llm_config.expert_provider = provider_name
