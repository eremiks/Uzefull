from __future__ import annotations

import json
from telethon import events

from userbot.core.dispatcher import command
from userbot.modules.base import BaseModule


class JsonModule(BaseModule):
    name = "JSON"
    version = "1.0"
    author = "Userbot Framework"
    description = "JSON formatting tools"

    def on_load(self) -> None:
        pass

    def on_unload(self) -> None:
        pass

    @command("json", aliases=["j"], description="Pretty-print JSON")
    async def json(self, event: events.NewMessage.Event, *args: str) -> None:
        try:
            payload = json.loads(" ".join(args))
            await event.reply(f"```json\n{json.dumps(payload, indent=2)}\n```")
        except json.JSONDecodeError as exc:
            await event.reply(f"JSON error: {exc}")
