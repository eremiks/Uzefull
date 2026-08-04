from __future__ import annotations

"""Backward compatibility shim mapping legacy plugins API to core modules API."""

from userbot.core.modules import (
    PLUGINS_PATH,
    download_module_from_url as download_plugin_from_url,
    install_module as install_plugin,
    install_module_with_report as install_plugin_with_report,
    list_modules as list_plugins,
    load_all_modules as load_all_plugins,
    module_path as plugin_path,
    uninstall_module as uninstall_plugin,
)

__all__ = [
    "PLUGINS_PATH",
    "install_plugin_with_report",
    "install_plugin",
    "download_plugin_from_url",
    "uninstall_plugin",
    "list_plugins",
    "plugin_path",
    "load_all_plugins",
]
