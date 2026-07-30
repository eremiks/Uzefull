from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from userbot.core.database import SettingsService, init_db
from userbot.core.dispatcher import registry
from userbot.core.migrations import CURRENT_SCHEMA_VERSION, check_and_run_migrations
from userbot.modules.update import UpdateModule


@pytest.mark.asyncio
async def test_database_migrations_runner() -> None:
    await init_db()
    # Reset version
    await SettingsService.set("schema_version", "0")

    await check_and_run_migrations()

    version = await SettingsService.get("schema_version")
    assert version == str(CURRENT_SCHEMA_VERSION)
    assert await SettingsService.get("schema_baseline_applied") == "1"


@pytest.mark.asyncio
async def test_update_module() -> None:
    mod = UpdateModule()
    mod.setup()

    assert "update" in registry.commands

    event = MagicMock()
    status_msg = AsyncMock()
    event.reply = AsyncMock(return_value=status_msg)

    # Test update check mock
    with patch("asyncio.create_subprocess_exec") as mock_exec:
        proc_mock = AsyncMock()
        proc_mock.returncode = 0
        proc_mock.communicate.return_value = (b"", b"")
        mock_exec.return_value = proc_mock

        await mod.update_cmd(event)
        event.reply.assert_called_once_with("🔄 **Checking for updates...**")

    mod.teardown()
