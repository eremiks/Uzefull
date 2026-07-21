from __future__ import annotations

from telethon import events

from userbot.core.dispatcher import command
from userbot.modules.base import BaseModule
from userbot.services.session_manager import SessionManager


class SessionModule(BaseModule):
    name = "SessionManager"
    version = "1.0"
    author = "Userbot Framework"
    description = "Manage multiple Telegram sessions"

    def __init__(self) -> None:
        super().__init__()
        self.manager = SessionManager()

    def on_load(self) -> None:
        pass

    def on_unload(self) -> None:
        pass

    @command("sessions", aliases=["sess"], description="List active sessions")
    async def sessions(self, event: events.NewMessage.Event, *args: str) -> None:
        active = self.manager.list_sessions()
        await event.reply("Active sessions:\n" + "\n".join(active) if active else "No sessions available")

    @command("addsession", description="Add a new session file")
    async def add_session(self, event: events.NewMessage.Event, *args: str) -> None:
        if not args:
            await event.reply("Usage: .addsession <name>")
            return
        session_name = args[0]
        self.manager.add_session(session_name)
        await event.reply(f"Session {session_name} created")

    @command("removesession", description="Remove a session file")
    async def remove_session(self, event: events.NewMessage.Event, *args: str) -> None:
        if not args:
            await event.reply("Usage: .removesession <name>")
            return
        session_name = args[0]
        removed = self.manager.remove_session(session_name)
        await event.reply(f"Removed session {session_name}" if removed else "Session not found")
