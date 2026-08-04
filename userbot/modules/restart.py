from __future__ import annotations

import asyncio
from telethon import events

from userbot.core.dispatcher import command, respond
from userbot.modules.base import BaseModule


class RestartModule(BaseModule):
    name = "Restart"
    version = "1.0"
    author = "Userbot Framework"
    description = "Restart the userbot"

    def on_load(self) -> None:
        pass

    def on_unload(self) -> None:
        pass

    @command("restart", aliases=["reboot"], description="Restart the bot")
    async def restart(self, event: events.NewMessage.Event, *args: str) -> None:
        await respond(event, "Restarting...")
        await asyncio.sleep(0.5)
        raise SystemExit("Restart requested")

