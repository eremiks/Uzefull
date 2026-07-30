import pytest
from pathlib import Path
from userbot.core import plugins


def test_plugins_core_operations(tmp_path, monkeypatch) -> None:
    plugins_dir = tmp_path / "test_plugins"
    monkeypatch.setattr(plugins, "PLUGINS_PATH", plugins_dir)

    assert plugins.list_plugins() == []

    # Create dummy plugin file
    src_file = tmp_path / "my_custom_plugin.py"
    src_file.write_text("# custom plugin")

    # Mock hot_reload and unload
    monkeypatch.setattr("userbot.core.loader.module_loader.hot_reload", lambda *a, **kw: None)
    monkeypatch.setattr("userbot.core.loader.module_loader.unload", lambda *a, **kw: None)


    # Install
    installed_path = plugins.install_plugin(str(src_file))
    assert installed_path.exists()
    assert plugins.list_plugins() == ["my_custom_plugin"]
    assert plugins.plugin_path("my_custom_plugin") == plugins_dir / "my_custom_plugin.py"

    # Uninstall
    assert plugins.uninstall_plugin("my_custom_plugin") is True
    assert plugins.list_plugins() == []
    assert plugins.uninstall_plugin("my_custom_plugin") is False
