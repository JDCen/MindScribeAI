from typing import Any, Dict, Optional

from src.llm.base import LLMProvider
from src.llm.config import LLMConfig


class MonicaAutomationProvider(LLMProvider):
    """Proveedor Playwright para Monica AI Starter (stub)."""

    CHAT_INPUT_SELECTOR = "textarea"
    RESPONSE_SELECTOR = ".chat-message-content"
    SEND_BUTTON_SELECTOR = "button[type='submit']"

    def __init__(self, config: LLMConfig):
        self.bot_url = config.monica_bot_url or "https://monica.im/home/chat/test/aq7SGxOR"
        self.user_data_dir = config.monica_user_data_dir or "./web_session"
        self.headless = config.monica_headless

    async def generate(
        self,
        prompt: str,
        context: Optional[str] = None,
        options: Optional[Dict[str, Any]] = None,
    ) -> str:
        raise NotImplementedError("MonicaAutomationProvider.generate() not implemented yet")
