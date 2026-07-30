from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock

from userbot.core.database import SettingsService, init_db
from userbot.core.dispatcher import registry
from userbot.modules.backup import BackupModule


@pytest.mark.asyncio
async def test_backup_module() -> None:
    await init_db()
    mod = BackupModule()
    mod.setup()

    assert "backup" in registry.commands
    assert "restore" in registry.commands

    event = MagicMock()
    event.client.send_file = AsyncMock()
    status_msg = AsyncMock()
    event.reply = AsyncMock(return_value=status_msg)
    event.is_reply = False


    # Seed setting
    await SettingsService.set("test_backup_key", "test_backup_val")

    # Run backup command
    await mod.backup_cmd(event)
    event.reply.assert_called_once_with("⏳ **Creating backup...**")
    status_msg.edit.assert_called_once()

    # Restore command without reply
    event.reply.reset_mock()
    await mod.restore_cmd(event)
    event.reply.assert_called_with("❌ Reply to a valid backup `.json` document to restore settings.")

    mod.teardown()
