from __future__ import annotations

from telethon import events
from telethon.tl.functions.contacts import BlockRequest, UnblockRequest

from userbot.core.database import SettingsService, async_session
from userbot.core.dispatcher import command, listener
from userbot.core.logger import logger
from userbot.core.permissions import is_owner, is_sudo
from userbot.core.security import PermissionLevel
from userbot.modules.base import BaseModule


class PMSecurityModule(BaseModule):
    name = "PMSecurity"
    version = "1.0"
    author = "Uzefull Team"
    description = "Private Message Gatekeeper and anti-spam protection"

    MAX_WARNS: int = 4

    def on_load(self) -> None:
        pass

    def on_unload(self) -> None:
        pass

    @command("pmsecurity", aliases=["pmsec"], description="Toggle PM Security on/off", usage=".pmsecurity <on/off>", permission=PermissionLevel.OWNER)
    async def toggle_pmsec(self, event: events.NewMessage.Event, *args: str) -> None:
        if not args:
            state = await SettingsService.get("pm_security_enabled", default="1")
            status = "enabled 🛡️" if state == "1" else "disabled 🔓"
            await event.reply(f"ℹ️ PM Security is currently **{status}**.")
            return

        choice = args[0].lower()
        if choice in {"on", "enable", "1", "true"}:
            await SettingsService.set("pm_security_enabled", "1")
            await event.reply("✅ **PM Security Enabled.** Unapproved PMs will be held.")
        elif choice in {"off", "disable", "0", "false"}:
            await SettingsService.set("pm_security_enabled", "0")
            await event.reply("🔓 **PM Security Disabled.** All PMs will pass through.")
        else:
            await event.reply("Usage: `.pmsecurity <on/off>`")

    @command("approve", aliases=["a"], description="Approve a user to send private messages", usage=".approve [reply/user_id]", permission=PermissionLevel.OWNER)
    async def approve_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        target_id = await self._extract_user_id(event, args)
        if not target_id:
            await event.reply("❌ Reply to a user or specify a user ID to approve.")
            return

        await SettingsService.set_user(target_id, "pm_approved", "1")
        await SettingsService.delete_user(target_id, "pm_warn_count")

        try:
            await event.client(UnblockRequest(id=target_id))
        except Exception:
            pass

        await event.reply(f"✅ User `{target_id}` has been **approved** for PMs.")

    @command("disapprove", aliases=["da"], description="Disapprove a user from sending private messages", usage=".disapprove [reply/user_id]", permission=PermissionLevel.OWNER)
    async def disapprove_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        target_id = await self._extract_user_id(event, args)
        if not target_id:
            await event.reply("❌ Reply to a user or specify a user ID to disapprove.")
            return

        await SettingsService.delete_user(target_id, "pm_approved")
        await event.reply(f"🚫 User `{target_id}` has been **disapproved**.")

    @command("approved", description="List all PM-approved users")
    async def approved_list(self, event: events.NewMessage.Event, *args: str) -> None:
        from sqlalchemy import select
        from userbot.database.models import SettingsRecord

        async with async_session() as session:
            stmt = select(SettingsRecord.key).where(SettingsRecord.key.like("user_%_pm_approved"))
            res = await session.execute(stmt)
            keys = res.scalars().all()

        if not keys:
            await event.reply("ℹ️ No users are currently PM-approved.")
            return

        user_ids = [k.split("_")[1] for k in keys]
        formatted = "\n".join(f"• `{uid}`" for uid in user_ids)
        await event.reply(f"🛡️ **PM Approved Users ({len(user_ids)}):**\n\n{formatted}")

    TELEGRAM_SERVICE_IDS: set[int] = {777000, 42777}

    @listener(events.NewMessage, priority=100)
    async def pm_gatekeeper_listener(self, event: events.NewMessage.Event) -> None:
        if not event.is_private or event.out:
            return

        sender_id = event.sender_id or 0
        if not sender_id or sender_id in self.TELEGRAM_SERVICE_IDS or is_owner(sender_id) or is_sudo(sender_id):
            return


        # Check if PM Security is enabled
        enabled = await SettingsService.get("pm_security_enabled", default="1")
        if enabled != "1":
            return

        # Check if user is approved
        is_app = await SettingsService.get_user(sender_id, "pm_approved")
        if is_app == "1":
            return

        # Increment warn count
        count_str = await SettingsService.get_user(sender_id, "pm_warn_count", default="0")
        warn_count = int(count_str or 0) + 1
        await SettingsService.set_user(sender_id, "pm_warn_count", str(warn_count))

        if warn_count >= self.MAX_WARNS:
            await event.reply("⛔ **Maximum warnings reached.** You have been automatically blocked for spamming.")
            try:
                await event.client(BlockRequest(id=sender_id))
            except Exception as exc:
                logger.error("Failed to block spammer %s: %s", sender_id, exc)
            return

        warning_msg = (
            "🛡️ **PM Protection Enabled**\n\n"
            "Hello! The owner has PM Security active. Your message has been held.\n"
            "Please wait for the owner to approve you before sending more messages.\n"
            f"⚠️ **Warnings:** `{warn_count}/{self.MAX_WARNS}`"
        )
        await event.reply(warning_msg)

    async def _extract_user_id(self, event: events.NewMessage.Event, args: tuple[str, ...]) -> int | None:
        if args and args[0].lstrip("-").isdigit():
            return int(args[0])
        if event.is_reply:
            reply = await event.get_reply_message()
            if reply and reply.sender_id:
                return reply.sender_id
        if event.is_private:
            return event.chat_id
        return None
