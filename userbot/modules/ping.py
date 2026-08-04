from __future__ import annotations

from telethon import events

from userbot.core.dispatcher import command, respond
from userbot.modules.base import BaseModule


class PingModule(BaseModule):
    name = "Ping"
    version = "1.0"
    author = "Userbot Framework"
    description = "Simple ping command"

    def on_load(self) -> None:
        pass

    def on_unload(self) -> None:
        pass

    @command("ping", aliases=["p"], description="Reply with Pong")
    async def ping(self, event: events.NewMessage.Event, *args: str) -> None:
        await respond(event, "Pong")

