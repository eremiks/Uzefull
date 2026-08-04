from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock

from userbot.core.database import SettingsService, init_db
from userbot.core.dispatcher import registry
from userbot.modules.ai import AIModule


@pytest.mark.asyncio
async def test_ai_module() -> None:
    await init_db()
    await SettingsService.delete("ai_api_key")
    mod = AIModule()
    mod.setup()

    assert "ai" in registry.commands
    assert "summarize" in registry.commands

    event = MagicMock()
    event.out = True
    event.edit = AsyncMock()
    event.reply = AsyncMock()
    event.is_reply = False

    await mod.ai_cmd(event, "What is Python?")
    assert event.edit.call_count == 2
    assert "Thinking..." in event.edit.call_args_list[0][0][0]
    assert "API Key Not Configured" in event.edit.call_args_list[1][0][0] or "Invalid API key" in event.edit.call_args_list[1][0][0]

    mod.teardown()

