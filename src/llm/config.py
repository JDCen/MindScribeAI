import os
from typing import Optional

from pydantic import BaseModel, Field


class LLMConfig(BaseModel):
    # Roles del orquestador
    refiner_provider: str = Field(default="azure_foundry", alias="LLM_REFINER_PROVIDER")
    expert_provider: str = Field(default="azure_foundry", alias="LLM_EXPERT_PROVIDER")

    # Local (Ollama)
    local_base_url: Optional[str] = Field(default=None, alias="LOCAL_LLM_BASE_URL")
    local_model: Optional[str] = Field(default=None, alias="LOCAL_LLM_MODEL")

    # Azure AI Foundry
    azure_ai_foundry_endpoint: Optional[str] = Field(
        default=None, alias="AZURE_AI_FOUNDRY_ENDPOINT"
    )
    azure_ai_foundry_key: Optional[str] = Field(default=None, alias="AZURE_AI_FOUNDRY_KEY")
    azure_ai_foundry_refiner_model: Optional[str] = Field(
        default=None, alias="AZURE_AI_FOUNDRY_REFINER_MODEL"
    )
    azure_ai_foundry_expert_model: Optional[str] = Field(
        default=None, alias="AZURE_AI_FOUNDRY_EXPERT_MODEL"
    )
    azure_ai_foundry_api_version: Optional[str] = Field(
        default=None, alias="AZURE_AI_FOUNDRY_API_VERSION"
    )

    # Monica AI Automation
    monica_bot_url: Optional[str] = Field(default=None, alias="MONICA_BOT_URL")
    monica_user_data_dir: Optional[str] = Field(default=None, alias="MONICA_USER_DATA_DIR")
    monica_headless: bool = Field(default=True, alias="MONICA_HEADLESS")

    # Generic API
    generic_api_url: Optional[str] = Field(default=None, alias="GENERIC_API_URL")
    generic_api_key: Optional[str] = Field(default=None, alias="GENERIC_API_KEY")
    generic_api_model: Optional[str] = Field(default=None, alias="GENERIC_API_MODEL")

    # MCP
    mcp_server_url: Optional[str] = Field(default=None, alias="MCP_SERVER_URL")
    mcp_tool_name: Optional[str] = Field(default=None, alias="MCP_TOOL_NAME")

    # Custom Protocol
    custom_protocol_url: Optional[str] = Field(default=None, alias="CUSTOM_PROTOCOL_URL")
    custom_protocol_token: Optional[str] = Field(default=None, alias="CUSTOM_PROTOCOL_TOKEN")

    model_config = {"populate_by_name": True}

    @classmethod
    def from_env(cls) -> "LLMConfig":
        """Build LLM configuration from current process environment."""
        return cls(
            LLM_REFINER_PROVIDER=os.getenv("LLM_REFINER_PROVIDER", "azure_foundry"),
            LLM_EXPERT_PROVIDER=os.getenv("LLM_EXPERT_PROVIDER", "azure_foundry"),
            LOCAL_LLM_BASE_URL=os.getenv("LOCAL_LLM_BASE_URL"),
            LOCAL_LLM_MODEL=os.getenv("LOCAL_LLM_MODEL"),
            AZURE_AI_FOUNDRY_ENDPOINT=os.getenv("AZURE_AI_FOUNDRY_ENDPOINT"),
            AZURE_AI_FOUNDRY_KEY=os.getenv("AZURE_AI_FOUNDRY_KEY"),
            AZURE_AI_FOUNDRY_REFINER_MODEL=os.getenv("AZURE_AI_FOUNDRY_REFINER_MODEL"),
            AZURE_AI_FOUNDRY_EXPERT_MODEL=os.getenv("AZURE_AI_FOUNDRY_EXPERT_MODEL"),
            AZURE_AI_FOUNDRY_API_VERSION=os.getenv("AZURE_AI_FOUNDRY_API_VERSION"),
            MONICA_BOT_URL=os.getenv("MONICA_BOT_URL"),
            MONICA_USER_DATA_DIR=os.getenv("MONICA_USER_DATA_DIR"),
            MONICA_HEADLESS=os.getenv("MONICA_HEADLESS", "true").lower() == "true",
            GENERIC_API_URL=os.getenv("GENERIC_API_URL"),
            GENERIC_API_KEY=os.getenv("GENERIC_API_KEY"),
            GENERIC_API_MODEL=os.getenv("GENERIC_API_MODEL"),
            MCP_SERVER_URL=os.getenv("MCP_SERVER_URL"),
            MCP_TOOL_NAME=os.getenv("MCP_TOOL_NAME"),
            CUSTOM_PROTOCOL_URL=os.getenv("CUSTOM_PROTOCOL_URL"),
            CUSTOM_PROTOCOL_TOKEN=os.getenv("CUSTOM_PROTOCOL_TOKEN"),
        )
