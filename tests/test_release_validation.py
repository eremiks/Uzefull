from __future__ import annotations

import pytest
import importlib
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

from userbot import __version__
from userbot.core.config import settings
from userbot.core.database import SettingsService, init_db
from userbot.core.dispatcher import registry
from userbot.core.loader import module_loader
from userbot.core.plugins import install_plugin, list_plugins, plugin_path, uninstall_plugin
from userbot.core.startup import main, run


def test_package_version_and_metadata() -> None:
    assert __version__ == "0.1.0"
    assert settings.command_prefix == "."


def test_startup_entry_point_callable() -> None:
    startup_module = importlib.import_module("userbot.core.startup")
    assert hasattr(startup_module, "main")
    assert callable(getattr(startup_module, "main"))


@pytest.mark.asyncio
async def test_full_plugin_lifecycle_e2e(tmp_path: Path) -> None:
    await init_db()

    # Create dummy custom plugin
    plugin_code = """
from userbot.modules.base import BaseModule
from userbot.core.dispatcher import command
from userbot.core.security import PermissionLevel

class E2EPlugin(BaseModule):
    name = "E2EPlugin"
    version = "1.0"
    author = "Release Validator"

    def on_load(self) -> None:
        pass

    def on_unload(self) -> None:
        pass

    @command("e2ecmd", description="E2E Validation Command", permission=PermissionLevel.OWNER)
    async def e2e_cmd(self, event, *args: str) -> None:
        await event.reply("E2E Validation Success")
"""
    src_file = tmp_path / "e2e_test_plugin.py"
    src_file.write_text(plugin_code, encoding="utf-8")

    # Install plugin
    installed_path = install_plugin(str(src_file), plugin_name="e2e_test_plugin")
    assert installed_path.exists()
    assert "e2e_test_plugin" in list_plugins()

    # Verify command was registered into dispatcher registry
    assert "e2ecmd" in registry.commands
    metadata = registry.get_metadata("e2ecmd")
    assert metadata is not None
    assert metadata.description == "E2E Validation Command"

    # Uninstall plugin
    uninstalled = uninstall_plugin("e2e_test_plugin")
    assert uninstalled is True
    assert "e2e_test_plugin" not in list_plugins()
    assert "e2ecmd" not in registry.commands
