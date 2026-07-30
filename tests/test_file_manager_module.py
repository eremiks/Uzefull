from __future__ import annotations

import pytest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

from userbot.core.dispatcher import registry
from userbot.modules.file_manager import FileManagerModule


@pytest.mark.asyncio
async def test_file_manager_module(tmp_path: Path) -> None:
    mod = FileManagerModule()
    mod.setup()

    assert "ls" in registry.commands
    assert "mkdir" in registry.commands
    assert "rm" in registry.commands

    event = MagicMock()
    event.reply = AsyncMock()

    # PWD
    await mod.pwd_cmd(event)
    event.reply.assert_called_once()

    # MKDIR in tmp_path
    test_dir = tmp_path / "new_test_dir"
    await mod.mkdir_cmd(event, str(test_dir))
    assert test_dir.exists()

    # CAT test file
    test_file = test_dir / "sample.txt"
    test_file.write_text("Hello World File Manager")
    event.reply.reset_mock()
    await mod.cat_cmd(event, str(test_file))
    event.reply.assert_called_once()
    assert "Hello World File Manager" in event.reply.call_args[0][0]

    # RM test file
    event.reply.reset_mock()
    await mod.rm_cmd(event, str(test_file))
    assert not test_file.exists()

    mod.teardown()
