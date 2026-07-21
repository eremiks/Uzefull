from __future__ import annotations

from telethon import events
import asyncio
from pathlib import Path

from userbot.core.dispatcher import command
from userbot.core.plugins import install_plugin, uninstall_plugin, list_plugins, plugin_path
from userbot.modules.base import BaseModule
from userbot.core.logger import logger


class PluginManagerModule(BaseModule):
    name = "PluginManager"
    version = "1.0"
    author = "Userbot Framework"
    description = "Manage plugins: install/uninstall/reload/list"

    def on_load(self) -> None:
        pass

    def on_unload(self) -> None:
        pass

    @command("plugins", aliases=["pl"], description="List installed plugins")
    async def plugins(self, event: events.NewMessage.Event, *args: str) -> None:
        plugins = list_plugins()
        if not plugins:
            await event.reply("No plugins installed")
            return
        await event.reply("Installed plugins:\n" + "\n".join(plugins))

    @command("install", aliases=["ins"], description="Install plugin from local path")
    async def install(self, event: events.NewMessage.Event, *args: str) -> None:
        if not args:
            await event.reply("Usage: .install <local_path>")
            return
        src = args[0]
        try:
            path = install_plugin(src)
            await event.reply(f"Installed plugin: {path.name}")
        except Exception as exc:
            logger.exception("Failed to install plugin")
            await event.reply(f"Failed to install plugin: {exc}")

    @command("uninstall", aliases=["unins"], description="Uninstall plugin by name")
    async def uninstall(self, event: events.NewMessage.Event, *args: str) -> None:
        if not args:
            await event.reply("Usage: .uninstall <plugin_name>")
            return
        name = args[0]
        try:
            ok = uninstall_plugin(name)
            if ok:
                await event.reply(f"Uninstalled plugin: {name}")
            else:
                await event.reply(f"Plugin not found: {name}")
        except Exception as exc:
            logger.exception("Failed to uninstall plugin")
            await event.reply(f"Failed to uninstall plugin: {exc}")

    @command("reload", aliases=["rl"], description="Reload plugin/module")
    async def reload(self, event: events.NewMessage.Event, *args: str) -> None:
        if not args:
            await event.reply("Usage: .reload <module_name>")
            return
        name = args[0]
        try:
            from userbot.core.loader import module_loader

            module_loader.hot_reload(name)
            await event.reply(f"Reloaded module: {name}")
        except Exception as exc:
            logger.exception("Failed to reload module")
            await event.reply(f"Failed to reload module: {exc}")
