from __future__ import annotations

from telethon import events

from userbot.core.dispatcher import command, respond
from userbot.modules.base import BaseModule


class AliveModule(BaseModule):
    name = "Alive"
    version = "1.0"
    author = "Userbot Framework"
    description = "Check userbot status"

    def on_load(self) -> None:
        pass

    def on_unload(self) -> None:
        pass

    @command("alive", description="Check if userbot is active")
    async def alive(self, event: events.NewMessage.Event, *args: str) -> None:
        await respond(event, "✅ Userbot is online.")
