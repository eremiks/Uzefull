from __future__ import annotations

from telethon import events

from userbot.core.database import SettingsService
from userbot.core.dispatcher import command
from userbot.core.security import PermissionLevel
from userbot.modules.base import BaseModule


class SettingsModule(BaseModule):
    name = "Settings"
    version = "1.0"
    author = "Uzefull Team"
    description = "Manage dynamic userbot settings and command prefix"

    def on_load(self) -> None:
        pass

    def on_unload(self) -> None:
        pass

    @command("setprefix", aliases=["prefix"], description="Set or view command prefix", permission=PermissionLevel.OWNER)
    async def set_prefix_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if not args:
            current_prefix = await SettingsService.get_prefix()
            await event.reply(f"ℹ️ Current command prefix: `{current_prefix}`")
            return

        new_prefix = args[0].strip()
        if not new_prefix:
            await event.reply("❌ Prefix cannot be empty.")
            return

        await SettingsService.set_prefix(new_prefix)
        await event.reply(f"✅ Command prefix updated to `{new_prefix}`")

    @command("setval", description="Set a custom DB setting key-value pair", permission=PermissionLevel.OWNER)
    async def set_val_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if len(args) < 2:
            await event.reply("Usage: `.setval <key> <value>`")
            return
        key = args[0]
        value = " ".join(args[1:])
        await SettingsService.set(key, value)
        await event.reply(f"✅ Setting `{key}` updated.")

    @command("getval", description="Get a DB setting value by key", permission=PermissionLevel.OWNER)
    async def get_val_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if not args:
            await event.reply("Usage: `.getval <key>`")
            return
        key = args[0]
        value = await SettingsService.get(key)
        if value is None:
            await event.reply(f"ℹ️ Key `{key}` is not set.")
        else:
            await event.reply(f"🔑 `{key}` = `{value}`")
