from __future__ import annotations

from telethon import events

from userbot.core.dispatcher import command, respond
from userbot.modules.base import BaseModule



class EvalModule(BaseModule):
    name = "Eval"
    version = "1.0"
    author = "Userbot Framework"
    description = "Evaluate Python code"

    def on_load(self) -> None:
        pass

    def on_unload(self) -> None:
        pass

    @command("eval", aliases=["e"], description="Eval Python code")
    async def eval(self, event: events.NewMessage.Event, *args: str) -> None:
        code = " ".join(args)
        try:
            result = eval(code)
            await respond(event, f"Result: `{result}`")
        except Exception as exc:
            await respond(event, f"Error: `{exc}`")

