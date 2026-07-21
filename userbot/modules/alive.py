from __future__ import annotations

from telethon import events

from userbot.core.dispatcher import command
from userbot.modules.base import BaseModule


class AliveModule(BaseModule):
    name = "Alive"
    version = "1.0"
    author = "Userbot Framework"
    description = "Show alive status"

    def on_load(self) -> None:
        pass

    def on_unload(self) -> None:
        pass

    @command("alive", aliases=["up"], description="Reply with alive status")
    async def alive(self, event: events.NewMessage.Event, *args: str) -> None:
        await event.reply("✅ Userbot is online.")
