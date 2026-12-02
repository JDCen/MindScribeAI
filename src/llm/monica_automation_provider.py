import asyncio
from typing import Any, Dict, Optional

from src.llm.base import LLMProvider
from src.llm.config import LLMConfig


class MonicaAutomationProvider(LLMProvider):
    """Proveedor Playwright para Monica AI Starter."""

    CHAT_INPUT_SELECTOR = "textarea"
    RESPONSE_SELECTOR = ".chat-message-content"
    SEND_BUTTON_SELECTOR = "button[type='submit']"

    def __init__(self, config: LLMConfig):
        self.bot_url = config.monica_bot_url or "https://monica.im/home/chat/test/aq7SGxOR"
        self.user_data_dir = config.monica_user_data_dir or "./web_session"
        self.headless = config.monica_headless
        self._playwright = None
        self._browser = None
        self._page = None

    async def _ensure_browser(self) -> None:
        if self._browser is None:
            from playwright.async_api import async_playwright

            self._playwright = await async_playwright().start()
            self._browser = await self._playwright.chromium.launch_persistent_context(
                user_data_dir=self.user_data_dir,
                headless=self.headless,
                args=["--no-sandbox", "--disable-dev-shm-usage"],
            )
            pages = self._browser.pages
            self._page = pages[0] if pages else await self._browser.new_page()
            await self._page.goto(self.bot_url, wait_until="networkidle")

    async def generate(
        self,
        prompt: str,
        context: Optional[str] = None,
        options: Optional[Dict[str, Any]] = None,
    ) -> str:
        await self._ensure_browser()

        full_query = prompt
        if context:
            full_query = f"Contexto de la reunión:\n{context}\n\nSolicitud:\n{prompt}"

        responses_before = await self._page.query_selector_all(self.RESPONSE_SELECTOR)
        count_before = len(responses_before)

        await self._page.fill(self.CHAT_INPUT_SELECTOR, full_query)
        await self._page.press(self.CHAT_INPUT_SELECTOR, "Enter")

        timeout = options.get("timeout_seconds", 30) if options else 30
        for _ in range(timeout * 2):
            await asyncio.sleep(0.5)
            responses = await self._page.query_selector_all(self.RESPONSE_SELECTOR)
            if len(responses) > count_before:
                await asyncio.sleep(2)
                responses = await self._page.query_selector_all(self.RESPONSE_SELECTOR)
                return (await responses[-1].inner_text()).strip()

        return "Error: Monica AI no respondió en el tiempo esperado."

    async def close(self) -> None:
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()
        self._browser = None
        self._page = None
        self._playwright = None
