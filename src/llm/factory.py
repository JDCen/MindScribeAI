from src.llm.azure_foundry_provider import AzureFoundryLLMProvider
from src.llm.base import LLMProvider
from src.llm.config import LLMConfig
from src.llm.custom_protocol_provider import CustomProtocolLLMProvider
from src.llm.generic_api_provider import GenericAPILLMProvider
from src.llm.local_provider import LocalLLMProvider
from src.llm.mcp_provider import MCPLLMProvider
from src.llm.monica_automation_provider import MonicaAutomationProvider


class LLMProviderFactory:
    @staticmethod
    def create(provider_name: str, config: LLMConfig, role: str = "expert") -> LLMProvider:
        name = provider_name.lower().strip()

        if name == "local":
            return LocalLLMProvider(config)

        if name == "azure_foundry":
            return AzureFoundryLLMProvider(config, role=role)

        if name == "monica_automation":
            return MonicaAutomationProvider(config)

        if name == "generic_api":
            return GenericAPILLMProvider(config)

        if name == "mcp":
            return MCPLLMProvider(config)

        if name == "custom_protocol":
            return CustomProtocolLLMProvider(config)

        raise ValueError(f"Proveedor LLM no soportado: '{provider_name}'")

    @staticmethod
    def create_refiner(config: LLMConfig) -> LLMProvider:
        return LLMProviderFactory.create(config.refiner_provider, config, role="refiner")

    @staticmethod
    def create_expert(config: LLMConfig) -> LLMProvider:
        return LLMProviderFactory.create(config.expert_provider, config, role="expert")
