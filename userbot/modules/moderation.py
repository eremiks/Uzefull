from __future__ import annotations

from telethon import events
from telethon.tl.functions.channels import EditBannedRequest
from telethon.tl.types import ChatBannedRights

from userbot.core.dispatcher import command
from userbot.core.logger import logger
from userbot.core.security import PermissionLevel
from userbot.modules.base import BaseModule


class ModerationModule(BaseModule):
    name = "Moderation"
    version = "1.0"
    author = "Uzefull Team"
    description = "Group chat administration, message purging, and user discipline"

    def on_load(self) -> None:
        pass

    def on_unload(self) -> None:
        pass

    @command("purge", description="Purge messages from target or limit", usage=".purge [count]", group_only=True, permission=PermissionLevel.OWNER)
    async def purge_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        count = int(args[0]) if args and args[0].isdigit() else 100
        start_msg_id = event.id

        if event.is_reply:
            reply = await event.get_reply_message()
            if reply:
                start_msg_id = reply.id

        messages_to_delete = []
        async for msg in event.client.iter_messages(event.chat_id, min_id=start_msg_id - 1, limit=count):
            messages_to_delete.append(msg.id)

        if messages_to_delete:
            await event.client.delete_messages(event.chat_id, messages_to_delete)
            confirm = await event.respond(f"🧹 Purged `{len(messages_to_delete)}` messages.")
            # Auto delete confirmation after 3s
            await confirm.delete()

    @command("del", aliases=["purgeone"], description="Delete the replied message", permission=PermissionLevel.OWNER)
    async def delete_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if not event.is_reply:
            await event.reply("❌ Reply to a message to delete it.")
            return

        reply = await event.get_reply_message()
        if reply:
            await reply.delete()
            await event.delete()

    @command("ban", description="Ban a user from group chat", usage=".ban [reply/user_id]", group_only=True, admin_required=True, permission=PermissionLevel.OWNER)
    async def ban_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        user_id = await self._extract_user_id(event, args)
        if not user_id:
            await event.reply("❌ Reply to a user or specify user ID.")
            return

        rights = ChatBannedRights(until_date=None, view_messages=True)
        try:
            await event.client(EditBannedRequest(event.chat_id, user_id, rights))
            await event.reply(f"🔨 User `{user_id}` has been **banned**.")
        except Exception as exc:
            logger.exception("Ban failed for %s: %s", user_id, exc)
            await event.reply(f"❌ Failed to ban user: `{exc}`")

    @command("unban", description="Unban a user in group chat", usage=".unban [reply/user_id]", group_only=True, admin_required=True, permission=PermissionLevel.OWNER)
    async def unban_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        user_id = await self._extract_user_id(event, args)
        if not user_id:
            await event.reply("❌ Reply to a user or specify user ID.")
            return

        rights = ChatBannedRights(until_date=None, view_messages=False)
        try:
            await event.client(EditBannedRequest(event.chat_id, user_id, rights))
            await event.reply(f"✅ User `{user_id}` has been **unbanned**.")
        except Exception as exc:
            logger.exception("Unban failed for %s: %s", user_id, exc)
            await event.reply(f"❌ Failed to unban user: `{exc}`")

    @command("mute", description="Mute a user in group chat", usage=".mute [reply/user_id]", group_only=True, admin_required=True, permission=PermissionLevel.OWNER)
    async def mute_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        user_id = await self._extract_user_id(event, args)
        if not user_id:
            await event.reply("❌ Reply to a user or specify user ID.")
            return

        rights = ChatBannedRights(until_date=None, send_messages=True)
        try:
            await event.client(EditBannedRequest(event.chat_id, user_id, rights))
            await event.reply(f"🔇 User `{user_id}` has been **muted**.")
        except Exception as exc:
            logger.exception("Mute failed for %s: %s", user_id, exc)
            await event.reply(f"❌ Failed to mute user: `{exc}`")

    @command("unmute", description="Unmute a user in group chat", usage=".unmute [reply/user_id]", group_only=True, admin_required=True, permission=PermissionLevel.OWNER)
    async def unmute_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        user_id = await self._extract_user_id(event, args)
        if not user_id:
            await event.reply("❌ Reply to a user or specify user ID.")
            return

        rights = ChatBannedRights(until_date=None, send_messages=False)
        try:
            await event.client(EditBannedRequest(event.chat_id, user_id, rights))
            await event.reply(f"🔊 User `{user_id}` has been **unmuted**.")
        except Exception as exc:
            logger.exception("Unmute failed for %s: %s", user_id, exc)
            await event.reply(f"❌ Failed to unmute user: `{exc}`")

    async def _extract_user_id(self, event: events.NewMessage.Event, args: tuple[str, ...]) -> int | None:
        if args and args[0].lstrip("-").isdigit():
            return int(args[0])
        if event.is_reply:
            reply = await event.get_reply_message()
            if reply and reply.sender_id:
                return reply.sender_id
        return None
