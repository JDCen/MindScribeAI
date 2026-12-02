from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.llm.config import LLMConfig
from src.llm.monica_automation_provider import MonicaAutomationProvider


@pytest.mark.asyncio
async def test_monica_automation_provider_generate() -> None:
    config = LLMConfig(
        monica_bot_url="https://monica.im/home/chat/test/aq7SGxOR",
        monica_user_data_dir="./web_session_test",
        monica_headless=True,
    )
    provider = MonicaAutomationProvider(config)

    mock_page = MagicMock()
    mock_element = MagicMock()
    mock_element.inner_text = AsyncMock(return_value="Respuesta de Monica")
    mock_page.query_selector_all = AsyncMock(
        side_effect=[[], [mock_element], [mock_element]],
    )
    mock_page.fill = AsyncMock()
    mock_page.press = AsyncMock()
    mock_page.goto = AsyncMock()

    provider._page = mock_page
    provider._browser = MagicMock()

    with patch("asyncio.sleep", new_callable=AsyncMock):
        result = await provider.generate(
            prompt="Resume esto",
            context="contexto de reunión",
            options={"timeout_seconds": 1},
        )

    assert result == "Respuesta de Monica"
    mock_page.fill.assert_awaited_once()
