import pytest
from unittest.mock import AsyncMock, MagicMock
from userbot.modules.plugin_manager import ModuleManagerModule


@pytest.mark.asyncio
async def test_plugin_manager_list_empty(monkeypatch) -> None:
    mod = ModuleManagerModule()
    event = MagicMock()
    event.out = True
    event.edit = AsyncMock()
    event.reply = AsyncMock()

    monkeypatch.setattr("userbot.modules.plugin_manager.list_plugins", lambda: [])
    await mod.modules_cmd(event)
    assert "Installed Modules" in event.edit.call_args[0][0]


@pytest.mark.asyncio
async def test_plugin_manager_list_plugins(monkeypatch) -> None:
    mod = ModuleManagerModule()
    event = MagicMock()
    event.out = True
    event.edit = AsyncMock()
    event.reply = AsyncMock()

    monkeypatch.setattr("userbot.modules.plugin_manager.list_plugins", lambda: ["test_module.py"])
    await mod.modules_cmd(event)
    assert "Installed Modules" in event.edit.call_args[0][0]
    assert "test_module.py" in event.edit.call_args[0][0]


@pytest.mark.asyncio
async def test_plugin_manager_install(tmp_path, monkeypatch) -> None:
    mod = ModuleManagerModule()
    event = MagicMock()
    event.out = True
    event.edit = AsyncMock()
    event.reply = AsyncMock()
    event.is_reply = False

    await mod.load_cmd(event)
    assert "Usage: `.load`" in event.edit.call_args[0][0]


@pytest.mark.asyncio
async def test_plugin_manager_uninstall(monkeypatch) -> None:
    mod = ModuleManagerModule()
    event = MagicMock()
    event.out = True
    event.edit = AsyncMock()
    event.reply = AsyncMock()

    await mod.unload_cmd(event)
    assert "Usage: `.unload" in event.edit.call_args[0][0]

    monkeypatch.setattr("userbot.modules.plugin_manager.uninstall_plugin", lambda name: name == "valid")
    await mod.unload_cmd(event, "valid")
    assert "Unloaded module" in event.edit.call_args[0][0]


@pytest.mark.asyncio
async def test_plugin_manager_reload(monkeypatch) -> None:
    mod = ModuleManagerModule()
    event = MagicMock()
    event.out = True
    event.edit = AsyncMock()
    event.reply = AsyncMock()

    await mod.reload_cmd(event)
    assert "Usage: `.reload" in event.edit.call_args[0][0]

    monkeypatch.setattr("userbot.core.loader.module_loader.hot_reload", MagicMock())
    await mod.reload_cmd(event, "ping")
    assert "Reloaded module" in event.edit.call_args[0][0]
