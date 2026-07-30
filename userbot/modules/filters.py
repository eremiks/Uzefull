from __future__ import annotations

from telethon import events

from userbot.core.database import SettingsService, async_session
from userbot.core.dispatcher import command, listener
from userbot.core.security import PermissionLevel
from userbot.modules.base import BaseModule


class FiltersModule(BaseModule):
    name = "Filters"
    version = "1.0"
    author = "Uzefull Team"
    description = "Automated text responses to chat keywords and triggers"

    def on_load(self) -> None:
        pass

    def on_unload(self) -> None:
        pass

    @command("filter", aliases=["addfilter"], description="Add a chat filter trigger", permission=PermissionLevel.OWNER)
    async def add_filter_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if len(args) < 2:
            await event.reply("Usage: `.filter <trigger> <reply_text>`")
            return

        trigger = args[0].lower()
        reply_text = " ".join(args[1:])

        await SettingsService.set(f"filter_{trigger}", reply_text)
        await event.reply(f"✅ Filter added for trigger `{trigger}`.")

    @command("stopfilter", aliases=["delfilter"], description="Remove a chat filter trigger", permission=PermissionLevel.OWNER)
    async def del_filter_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if not args:
            await event.reply("Usage: `.stopfilter <trigger>`")
            return

        trigger = args[0].lower()
        deleted = await SettingsService.delete(f"filter_{trigger}")
        if deleted:
            await event.reply(f"🗑️ Filter for `{trigger}` removed.")
        else:
            await event.reply(f"ℹ️ Filter for `{trigger}` not found.")

    @command("filters", description="List all active chat filters")
    async def list_filters_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        from sqlalchemy import select
        from userbot.database.models import SettingsRecord

        async with async_session() as session:
            stmt = select(SettingsRecord.key).where(SettingsRecord.key.like("filter_%"))
            res = await session.execute(stmt)
            keys = res.scalars().all()

        if not keys:
            await event.reply("ℹ️ No active chat filters found.")
            return

        triggers = [k.replace("filter_", "") for k in keys]
        formatted = "\n".join(f"• `{trig}`" for trig in triggers)
        await event.reply(f"🔍 **Active Filters ({len(triggers)}):**\n\n{formatted}")

    @listener(events.NewMessage)
    async def filter_listener(self, event: events.NewMessage.Event) -> None:
        # Ignore own messages unless specifically desired
        if event.out:
            return

        text = getattr(event, "raw_text", None) or getattr(event, "text", "") or ""
        if not text:
            return

        words = text.lower().split()
        if not words:
            return

        from sqlalchemy import select
        from userbot.database.models import SettingsRecord

        async with async_session() as session:
            stmt = select(SettingsRecord).where(SettingsRecord.key.like("filter_%"))
            res = await session.execute(stmt)
            records = res.scalars().all()

        for rec in records:
            trigger = rec.key.replace("filter_", "").lower()
            if trigger in text.lower():
                await event.reply(rec.value)
                break
