from __future__ import annotations

from telethon import events

from userbot.core.database import SettingsService, async_session
from userbot.core.dispatcher import command
from userbot.core.security import PermissionLevel
from userbot.modules.base import BaseModule


class SecurityManagerModule(BaseModule):
    name = "SecurityManager"
    version = "1.0"
    author = "Uzefull Team"
    description = "Dynamic blacklist, whitelist, and chat access control"

    def on_load(self) -> None:
        pass

    def on_unload(self) -> None:
        pass

    @command("block", aliases=["blacklist"], description="Block / blacklist a user or chat", usage=".block [reply/id]", permission=PermissionLevel.OWNER)
    async def block_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        target_id = await self._extract_id(event, args)
        if not target_id:
            await event.reply("❌ Reply to a message or specify a user/chat ID.")
            return

        if event.is_group or (args and args[0].startswith("-100")):
            await SettingsService.set_chat(target_id, "blacklisted", "1")
            await event.reply(f"🚫 Chat `{target_id}` has been **blacklisted**.")
        else:
            await SettingsService.set_user(target_id, "blacklisted", "1")
            await event.reply(f"🚫 User `{target_id}` has been **blacklisted**.")

    @command("unblock", aliases=["unblacklist"], description="Unblock / unblacklist a user or chat", usage=".unblock [reply/id]", permission=PermissionLevel.OWNER)
    async def unblock_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        target_id = await self._extract_id(event, args)
        if not target_id:
            await event.reply("❌ Reply to a message or specify a user/chat ID.")
            return

        await SettingsService.delete_user(target_id, "blacklisted")
        await SettingsService.delete_chat(target_id, "blacklisted")
        await event.reply(f"✅ User/Chat `{target_id}` removed from **blacklist**.")

    @command("blacklists", description="List all blacklisted users and chats")
    async def list_blacklists(self, event: events.NewMessage.Event, *args: str) -> None:
        from sqlalchemy import select
        from userbot.database.models import SettingsRecord

        async with async_session() as session:
            stmt = select(SettingsRecord.key).where(SettingsRecord.key.like("%_blacklisted"))
            res = await session.execute(stmt)
            keys = res.scalars().all()

        if not keys:
            await event.reply("ℹ️ No blacklisted users or chats.")
            return

        formatted = "\n".join(f"• `{k}`" for k in keys)
        await event.reply(f"🚫 **Blacklisted Entities ({len(keys)}):**\n\n{formatted}")

    @command("whitelist", description="Whitelist a user for elevated access", usage=".whitelist [reply/id]", permission=PermissionLevel.OWNER)
    async def whitelist_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        target_id = await self._extract_id(event, args)
        if not target_id:
            await event.reply("❌ Reply to a user or specify a user ID.")
            return

        await SettingsService.set_user(target_id, "whitelisted", "1")
        await event.reply(f"⭐ User `{target_id}` has been **whitelisted**.")

    @command("unwhitelist", description="Remove a user from whitelist", usage=".unwhitelist [reply/id]", permission=PermissionLevel.OWNER)
    async def unwhitelist_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        target_id = await self._extract_id(event, args)
        if not target_id:
            await event.reply("❌ Reply to a user or specify a user ID.")
            return

        await SettingsService.delete_user(target_id, "whitelisted")
        await event.reply(f"ℹ️ User `{target_id}` removed from **whitelist**.")

    @command("whitelists", description="List all whitelisted users")
    async def list_whitelists(self, event: events.NewMessage.Event, *args: str) -> None:
        from sqlalchemy import select
        from userbot.database.models import SettingsRecord

        async with async_session() as session:
            stmt = select(SettingsRecord.key).where(SettingsRecord.key.like("user_%_whitelisted"))
            res = await session.execute(stmt)
            keys = res.scalars().all()

        if not keys:
            await event.reply("ℹ️ No whitelisted users.")
            return

        uids = [k.split("_")[1] for k in keys]
        formatted = "\n".join(f"• `{uid}`" for uid in uids)
        await event.reply(f"⭐ **Whitelisted Users ({len(uids)}):**\n\n{formatted}")

    async def _extract_id(self, event: events.NewMessage.Event, args: tuple[str, ...]) -> int | None:
        if args and args[0].lstrip("-").isdigit():
            return int(args[0])
        if event.is_reply:
            reply = await event.get_reply_message()
            if reply:
                return reply.sender_id or reply.chat_id
        if event.is_private:
            return event.chat_id
        return None
