from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock

from userbot.core.database import SettingsService, init_db
from userbot.core.dispatcher import registry
from userbot.modules.notes import NotesModule
from userbot.modules.settings import SettingsModule
from userbot.modules.shell import ShellModule


@pytest.mark.asyncio
async def test_settings_module() -> None:
    await init_db()
    mod = SettingsModule()
    mod.setup()

    assert "setprefix" in registry.commands

    event = MagicMock()
    event.reply = AsyncMock()

    # Get prefix
    await mod.set_prefix_cmd(event)
    event.reply.assert_called_once()
    assert "Current command prefix" in event.reply.call_args[0][0]

    # Set new prefix
    event.reply.reset_mock()
    await mod.set_prefix_cmd(event, "!")
    event.reply.assert_called_once()
    assert "Command prefix updated to `!`" in event.reply.call_args[0][0]

    # Verify dynamic prefix update
    p = await SettingsService.get_prefix()
    assert p == "!"

    # Reset prefix back to '.'
    await SettingsService.set_prefix(".")
    mod.teardown()


@pytest.mark.asyncio
async def test_shell_module() -> None:
    mod = ShellModule()
    mod.setup()

    assert "sh" in registry.commands

    event = MagicMock()
    status_msg = AsyncMock()
    event.reply = AsyncMock(return_value=status_msg)

    # Empty command
    await mod.shell_cmd(event)
    event.reply.assert_called_once_with("Usage: `.sh <command>`")

    # Run simple echo
    event.reply.reset_mock()
    await mod.shell_cmd(event, "echo", "Hello World")
    event.reply.assert_called_once()
    status_msg.edit.assert_called()

    mod.teardown()


@pytest.mark.asyncio
async def test_notes_module() -> None:
    await init_db()
    mod = NotesModule()
    mod.setup()

    assert "save" in registry.commands
    assert "get" in registry.commands
    assert "notes" in registry.commands

    event = MagicMock()
    event.reply = AsyncMock()
    event.is_reply = False

    # Save note
    await mod.save_note(event, "testnote", "This is a test note")
    event.reply.assert_called_with("📌 Note `testnote` saved successfully!")

    # Get note
    event.reply.reset_mock()
    await mod.get_note(event, "testnote")
    event.reply.assert_called_with("This is a test note")

    # List notes
    event.reply.reset_mock()
    await mod.list_notes(event)
    event.reply.assert_called_once()
    assert "testnote" in event.reply.call_args[0][0]

    # Clear note
    event.reply.reset_mock()
    await mod.clear_note(event, "testnote")
    event.reply.assert_called_with("🗑️ Note `testnote` deleted.")

    mod.teardown()
