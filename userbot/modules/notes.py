from __future__ import annotations

import json
from telethon import events

from userbot.core.database import SettingsService, async_session
from userbot.core.dispatcher import command
from userbot.core.security import PermissionLevel
from userbot.modules.base import BaseModule


class NotesModule(BaseModule):
    name = "Notes"
    version = "1.0"
    author = "Uzefull Team"
    description = "Save and retrieve custom text notes"

    def on_load(self) -> None:
        pass

    def on_unload(self) -> None:
        pass

    @command("save", aliases=["savenote"], description="Save a note by name (reply or text)", permission=PermissionLevel.OWNER)
    async def save_note(self, event: events.NewMessage.Event, *args: str) -> None:
        if not args:
            await event.reply("Usage: `.save <note_name> [text]` (or reply to a message)")
            return

        note_name = args[0].lower()
        note_content = " ".join(args[1:])

        if not note_content and event.is_reply:
            reply_msg = await event.get_reply_message()
            if reply_msg and reply_msg.text:
                note_content = reply_msg.text

        if not note_content:
            await event.reply("❌ Please provide note text or reply to a message.")
            return

        await SettingsService.set(f"note_{note_name}", note_content)
        await event.reply(f"📌 Note `{note_name}` saved successfully!")

    @command("get", aliases=["note"], description="Get a saved note by name")
    async def get_note(self, event: events.NewMessage.Event, *args: str) -> None:
        if not args:
            await event.reply("Usage: `.get <note_name>`")
            return

        note_name = args[0].lower()
        content = await SettingsService.get(f"note_{note_name}")
        if not content:
            await event.reply(f"ℹ️ Note `{note_name}` not found.")
            return

        await event.reply(content)

    @command("notes", description="List all saved notes")
    async def list_notes(self, event: events.NewMessage.Event, *args: str) -> None:
        from sqlalchemy import select
        from userbot.database.models import SettingsRecord

        async with async_session() as session:
            stmt = select(SettingsRecord.key).where(SettingsRecord.key.like("note_%"))
            res = await session.execute(stmt)
            keys = res.scalars().all()

        if not keys:
            await event.reply("ℹ️ No saved notes found.")
            return

        note_names = [k.replace("note_", "") for k in keys]
        formatted_list = "\n".join(f"• `{name}`" for name in note_names)
        await event.reply(f"📌 **Saved Notes ({len(note_names)}):**\n\n{formatted_list}")

    @command("clear", aliases=["delnote"], description="Delete a saved note", permission=PermissionLevel.OWNER)
    async def clear_note(self, event: events.NewMessage.Event, *args: str) -> None:
        if not args:
            await event.reply("Usage: `.clear <note_name>`")
            return

        note_name = args[0].lower()
        deleted = await SettingsService.delete(f"note_{note_name}")
        if deleted:
            await event.reply(f"🗑️ Note `{note_name}` deleted.")
        else:
            await event.reply(f"ℹ️ Note `{note_name}` not found.")
