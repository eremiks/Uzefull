from __future__ import annotations

import pytest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

from userbot.core.dispatcher import registry
from userbot.core.utils import ProgressTracker, format_bytes, format_time
from userbot.modules.downloader import DownloaderModule
from userbot.modules.stickers import StickerToolsModule
from userbot.modules.tools import SystemToolsModule


@pytest.mark.asyncio
async def test_utils_formatting_and_progress() -> None:
    assert format_bytes(500) == "500.00 B"
    assert format_bytes(1024 * 1024) == "1.00 MB"
    assert format_time(65) == "1m 5s"

    mock_msg = MagicMock()
    mock_msg.edit = AsyncMock()
    tracker = ProgressTracker(mock_msg, "Testing")

    await tracker.callback(50, 100)
    mock_msg.edit.assert_called_once()
    assert "50.0%" in mock_msg.edit.call_args[0][0]


@pytest.mark.asyncio
async def test_downloader_module() -> None:
    mod = DownloaderModule()
    mod.setup()

    assert "download" in registry.commands
    assert "upload" in registry.commands

    event = MagicMock()
    event.reply = AsyncMock()
    event.is_reply = False

    # Download without args
    await mod.download_cmd(event)
    event.reply.assert_called_once()

    # Upload non-existent file
    event.reply.reset_mock()
    await mod.upload_cmd(event, "non_existent_file.xyz")
    event.reply.assert_called_with("❌ File `non_existent_file.xyz` does not exist.")

    mod.teardown()


@pytest.mark.asyncio
async def test_stickers_and_tools_modules() -> None:
    stk_mod = StickerToolsModule()
    tools_mod = SystemToolsModule()
    stk_mod.setup()
    tools_mod.setup()

    assert "kang" in registry.commands
    assert "sysinfo" in registry.commands

    event = MagicMock()
    event.reply = AsyncMock()

    # Sysinfo command
    await tools_mod.sysinfo_cmd(event)
    event.reply.assert_called_once()
    assert "Uzefull System Metrics" in event.reply.call_args[0][0]

    # QR command
    event.reply.reset_mock()
    await tools_mod.qr_cmd(event, "https://example.com")
    event.reply.assert_called_once()
    assert "example.com" in event.reply.call_args[0][0]

    stk_mod.teardown()
    tools_mod.teardown()
