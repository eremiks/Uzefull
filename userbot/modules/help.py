from __future__ import annotations

from telethon import events

from userbot.core.dispatcher import command, registry
from userbot.modules.base import BaseModule


class HelpModule(BaseModule):
    name = "Help"
    version = "1.0"
    author = "Userbot Framework"
    description = "Show available commands"

    def on_load(self) -> None:
        pass

    def on_unload(self) -> None:
        pass

    @command("help", aliases=["h"], description="Display help information")
    async def help(self, event: events.NewMessage.Event, *args: str) -> None:
        commands = [f"{cmd}: {meta.description}" for cmd, meta in registry.metadata.items() if meta.name == cmd]
        await event.reply("Available commands:\n" + "\n".join(commands))
