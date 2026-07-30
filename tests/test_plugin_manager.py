import pytest
from unittest.mock import AsyncMock, MagicMock
from userbot.modules.plugin_manager import PluginManagerModule


@pytest.mark.asyncio
async def test_plugin_manager_list_empty(monkeypatch) -> None:
    mod = PluginManagerModule()
    event = MagicMock()
    event.reply = AsyncMock()

    monkeypatch.setattr("userbot.modules.plugin_manager.list_plugins", lambda: [])
    await mod.plugins(event)
    event.reply.assert_called_once_with("No plugins installed")


@pytest.mark.asyncio
async def test_plugin_manager_list_plugins(monkeypatch) -> None:
    mod = PluginManagerModule()
    event = MagicMock()
    event.reply = AsyncMock()

    monkeypatch.setattr("userbot.modules.plugin_manager.list_plugins", lambda: ["test_plugin.py"])
    await mod.plugins(event)
    event.reply.assert_called_once_with("Installed plugins:\ntest_plugin.py")


@pytest.mark.asyncio
async def test_plugin_manager_install(tmp_path, monkeypatch) -> None:
    mod = PluginManagerModule()
    event = MagicMock()
    event.reply = AsyncMock()

    await mod.install(event)
    event.reply.assert_called_with("Usage: .install <local_path>")

    dummy_file = tmp_path / "my_plugin.py"
    dummy_file.write_text("# dummy plugin")

    monkeypatch.setattr("userbot.modules.plugin_manager.install_plugin", lambda src: dummy_file)
    event.reply.reset_mock()
    await mod.install(event, str(dummy_file))
    event.reply.assert_called_with(f"Installed plugin: {dummy_file.name}")


@pytest.mark.asyncio
async def test_plugin_manager_uninstall(monkeypatch) -> None:
    mod = PluginManagerModule()
    event = MagicMock()
    event.reply = AsyncMock()

    await mod.uninstall(event)
    event.reply.assert_called_with("Usage: .uninstall <plugin_name>")

    monkeypatch.setattr("userbot.modules.plugin_manager.uninstall_plugin", lambda name: name == "valid")
    event.reply.reset_mock()
    await mod.uninstall(event, "valid")
    event.reply.assert_called_with("Uninstalled plugin: valid")

    event.reply.reset_mock()
    await mod.uninstall(event, "invalid")
    event.reply.assert_called_with("Plugin not found: invalid")


@pytest.mark.asyncio
async def test_plugin_manager_reload(monkeypatch) -> None:
    mod = PluginManagerModule()
    event = MagicMock()
    event.reply = AsyncMock()

    await mod.reload(event)
    event.reply.assert_called_with("Usage: .reload <module_name>")

    mock_loader = MagicMock()
    monkeypatch.setattr("userbot.core.loader.module_loader.hot_reload", mock_loader.hot_reload)
    event.reply.reset_mock()
    await mod.reload(event, "ping")
    mock_loader.hot_reload.assert_called_once_with("ping")
    event.reply.assert_called_with("Reloaded module: ping")
