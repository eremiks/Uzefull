from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock

from userbot.core.database import SettingsService, init_db
from userbot.core.dispatcher import registry
from userbot.modules.ai import AIModule


@pytest.mark.asyncio
async def test_ai_module() -> None:
    await init_db()
    mod = AIModule()
    mod.setup()

    assert "ai" in registry.commands
    assert "summarize" in registry.commands

    event = MagicMock()
    status_msg = AsyncMock()
    event.reply = AsyncMock(return_value=status_msg)
    event.is_reply = False

    # AI query without API key configured
    await mod.ai_cmd(event, "What is Python?")
    event.reply.assert_called_once_with("🤖 **AI is thinking...**")
    status_msg.edit.assert_called_once()
    assert "AI API Key Not Set" in status_msg.edit.call_args[0][0]

    mod.teardown()
