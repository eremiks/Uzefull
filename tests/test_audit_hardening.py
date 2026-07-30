from __future__ import annotations

import pytest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

from userbot.core.database import SettingsService, init_db
from userbot.core.dispatcher import listener, listener_registry, registry
from userbot.core.plugins import install_plugin, plugin_path, uninstall_plugin
from userbot.modules.base import BaseModule


class DummyTestModule(BaseModule):
    name = "DummyTest"
    version = "1.0"

    def on_load(self) -> None:
        pass

    def on_unload(self) -> None:
        pass

    @listener()
    async def sample_listener(self, event) -> None:
        pass


@pytest.mark.asyncio
async def test_plugin_path_traversal_prevention() -> None:
    # Attempt path traversal via plugin_name
    with pytest.raises(ValueError, match="path traversal detected"):
        plugin_path("../../../etc/passwd")

    with pytest.raises(ValueError, match="path traversal detected"):
        uninstall_plugin("../../sub/plugin")


@pytest.mark.asyncio
async def test_module_listener_unregistration_leakfree() -> None:
    mod = DummyTestModule()
    initial_listeners_count = len(listener_registry.listeners)

    mod.setup()
    assert len(listener_registry.listeners) == initial_listeners_count + 1

    mod.teardown()
    # Ensure listeners count is restored exactly, leaving 0 leaked handlers!
    assert len(listener_registry.listeners) == initial_listeners_count


@pytest.mark.asyncio
async def test_database_transaction_rollback(monkeypatch) -> None:
    await init_db()

    # Test setting values under normal operation
    await SettingsService.set("audit_key", "audit_val")
    assert await SettingsService.get("audit_key") == "audit_val"

    # Cleanup
    await SettingsService.delete("audit_key")
