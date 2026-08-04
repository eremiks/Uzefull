from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock

from userbot.core.dispatcher import handle_event, respond
from userbot.core.i18n import get_text
from userbot.core.permissions import has_permission, is_owner
from userbot.modules.help import HelpModule


def test_permission_outgoing_messages_granted() -> None:
    # Outgoing messages from userbot must ALWAYS be granted owner permission!
    assert is_owner(12345, is_outgoing=True) is True
    assert has_permission(12345, "owner", is_outgoing=True) is True
    assert has_permission(12345, "sudo", is_outgoing=True) is True


@pytest.mark.asyncio
async def test_respond_edits_outgoing_message() -> None:
    event = MagicMock()
    event.out = True
    event.edit = AsyncMock()
    event.reply = AsyncMock()

    await respond(event, "Test response text")
    event.edit.assert_called_once_with("Test response text")
    event.reply.assert_not_called()


@pytest.mark.asyncio
async def test_respond_replies_to_incoming_message() -> None:
    event = MagicMock()
    event.out = False
    event.edit = AsyncMock()
    event.reply = AsyncMock()

    await respond(event, "Test incoming reply")
    event.reply.assert_called_once_with("Test incoming reply")
    event.edit.assert_not_called()


def test_i18n_locales() -> None:
    assert "Uzefull" in get_text("modules_header", locale="en")
    assert "Uzefull Modullari" in get_text("modules_header", locale="uz")
    assert "Модули Uzefull" in get_text("modules_header", locale="ru")


@pytest.mark.asyncio
async def test_help_ui_formatting() -> None:
    mod = HelpModule()
    event = MagicMock()
    event.out = True
    event.edit = AsyncMock()

    await mod.help_cmd(event)
    event.edit.assert_called_once()
    output_text = event.edit.call_args[0][0]

    # Verify simplified layout, trailing periods, and total modules summary
    assert "📖" in output_text
    assert "『" not in output_text and "』" not in output_text
    assert "📦 Total modules:" in output_text
    assert "v1.0" not in output_text


