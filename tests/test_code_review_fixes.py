from __future__ import annotations

import pytest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

from userbot.core.dispatcher import cooldown, handle_event, registry, reset_rate_limit_records
from userbot.core.loader import module_loader
from userbot.core.plugins import install_plugin, plugin_path, uninstall_plugin
from userbot.modules.pm_security import PMSecurityModule


@pytest.mark.asyncio
async def test_external_plugin_file_loading(tmp_path: Path) -> None:
    # Create a temporary plugin file
    plugin_content = """
from userbot.modules.base import BaseModule
from userbot.core.dispatcher import command

class ExternalTestPlugin(BaseModule):
    name = "ExternalTest"
    version = "1.0"

    def on_load(self):
        pass

    def on_unload(self):
        pass

    @command("extcmd")
    async def ext_cmd(self, event):
        await event.reply("External Plugin Active")
"""
    plugin_file = tmp_path / "sample_ext_plugin.py"
    plugin_file.write_text(plugin_content, encoding="utf-8")

    # Install plugin into plugins dir
    target_path = install_plugin(str(plugin_file), plugin_name="sample_ext_plugin")
    assert target_path.exists()
    assert "sample_ext_plugin" in module_loader.loaded_modules

    # Verify command was registered
    assert "extcmd" in registry.commands

    # Uninstall plugin
    uninstalled = uninstall_plugin("sample_ext_plugin")
    assert uninstalled is True
    assert "sample_ext_plugin" not in module_loader.loaded_modules
    assert "extcmd" not in registry.commands


@pytest.mark.asyncio
async def test_telegram_service_account_gatekeeper_bypass() -> None:
    mod = PMSecurityModule()
    mod.setup()

    # Telegram official service account ID 777000 (OTP login notifications)
    in_event = MagicMock()
    in_event.is_private = True
    in_event.out = False
    in_event.sender_id = 777000
    in_event.reply = AsyncMock()

    await mod.pm_gatekeeper_listener(in_event)
    # Service account should be bypassed completely without gatekeeper replies or warnings
    in_event.reply.assert_not_called()

    mod.teardown()


@pytest.mark.asyncio
async def test_cooldown_decorator_enforcement() -> None:
    from userbot.modules.base import BaseModule

    reset_rate_limit_records()

    class CooldownTestModule(BaseModule):
        name = "CooldownTest"
        version = "1.0"

        def on_load(self) -> None:
            pass

        def on_unload(self) -> None:
            pass

        @cooldown(5)
        async def cdcmd(self, event, *args) -> None:
            pass

    mod = CooldownTestModule()
    mod.setup()

    metadata = registry.get_metadata("cdcmd")
    assert metadata is not None
    assert metadata.cooldown == 5

    event = MagicMock()
    event.out = True
    event.sender_id = 999123
    event.raw_text = ".cdcmd"
    event.is_private = True
    event.is_group = False
    event.reply = AsyncMock()

    # First call succeeds
    await handle_event(event)
    event.reply.assert_not_called()

    # Immediate second call triggers cooldown warning
    await handle_event(event)
    event.reply.assert_called_once_with("Please wait before using `cdcmd` again.")

    mod.teardown()

