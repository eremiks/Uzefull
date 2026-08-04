from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from userbot.core.database import SettingsService, init_db
from userbot.modules.ai import AIModule
from userbot.services.ai_service import AIService


@pytest.mark.asyncio
async def test_ai_service_provider_resolution() -> None:
    await init_db()
    await SettingsService.delete("ai_provider")
    assert await AIService.get_active_provider() == "openrouter"
    assert await AIService.get_active_model("openrouter") == "openai/gpt-4o-mini"


    await SettingsService.set("ai_provider", "groq")
    assert await AIService.get_active_provider() == "groq"
    assert await AIService.get_active_model("groq") == "llama-3.1-8b-instant"


@pytest.mark.asyncio
async def test_ai_service_key_fallback(monkeypatch) -> None:
    await init_db()
    await SettingsService.delete("ai_api_key")
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.delenv("AI_API_KEY", raising=False)

    assert await AIService.get_api_key("openrouter") is None

    monkeypatch.setenv("OPENROUTER_API_KEY", "env_openrouter_key_123")
    assert await AIService.get_api_key("openrouter") == "env_openrouter_key_123"

    await SettingsService.set("ai_api_key", "db_override_key_999")
    assert await AIService.get_api_key("openrouter") == "db_override_key_999"


@pytest.mark.asyncio
async def test_ai_service_ask_success() -> None:
    await init_db()
    await SettingsService.set("ai_provider", "openrouter")
    await SettingsService.set("ai_api_key", "valid_test_key")

    mock_resp = AsyncMock()
    mock_resp.status = 200
    mock_resp.json = AsyncMock(return_value={
        "choices": [{"message": {"content": "Hello! I am AI."}}]
    })

    mock_cm = AsyncMock()
    mock_cm.__aenter__ = AsyncMock(return_value=mock_resp)
    mock_cm.__aexit__ = AsyncMock()

    with patch("aiohttp.ClientSession.post", return_value=mock_cm):
        ans = await AIService.ask("hello")
        assert "Hello! I am AI." in ans



@pytest.mark.asyncio
async def test_ai_module_in_place_edit() -> None:
    mod = AIModule()
    event = MagicMock()
    event.out = True
    event.edit = AsyncMock()
    event.reply = AsyncMock()

    with patch("userbot.services.ai_service.AIService.ask", new_callable=AsyncMock) as mock_ask:
        mock_ask.return_value = "Recursion is a function calling itself."
        await mod.ai_cmd(event, "explain", "recursion")

    assert event.edit.call_count == 2
    assert "Thinking..." in event.edit.call_args_list[0][0][0]
    assert "Recursion is a function calling itself." in event.edit.call_args_list[1][0][0]
    event.reply.assert_not_called()
