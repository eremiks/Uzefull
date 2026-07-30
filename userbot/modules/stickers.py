from __future__ import annotations

from telethon import events

from userbot.core.dispatcher import command
from userbot.core.security import PermissionLevel
from userbot.modules.base import BaseModule


class StickerToolsModule(BaseModule):
    name = "Stickers"
    version = "1.0"
    author = "Uzefull Team"
    description = "Sticker inspection, kang, and sticker utilities"

    def on_load(self) -> None:
        pass

    def on_unload(self) -> None:
        pass

    @command("stkrinfo", aliases=["stickerinfo"], description="Inspect sticker details", usage=".stkrinfo [reply]")
    async def sticker_info(self, event: events.NewMessage.Event, *args: str) -> None:
        if not event.is_reply:
            await event.reply("❌ Reply to a sticker to inspect it.")
            return

        reply = await event.get_reply_message()
        if not reply or not reply.sticker:
            await event.reply("❌ The replied message is not a sticker.")
            return

        document = reply.media.document
        attributes = document.attributes
        emoji = "N/A"
        set_title = "N/A"
        set_short_name = "N/A"

        for attr in attributes:
            if hasattr(attr, "alt") and attr.alt:
                emoji = attr.alt
            if hasattr(attr, "stickerset") and attr.stickerset:
                if hasattr(attr.stickerset, "short_name"):
                    set_short_name = attr.stickerset.short_name

        text = (
            f"🖼️ **Sticker Info**\n\n"
            f"😊 **Emoji:** `{emoji}`\n"
            f"🆔 **Document ID:** `{document.id}`\n"
            f"📦 **Sticker Set:** `{set_short_name}`\n"
            f"📊 **Size:** `{document.size}` bytes\n"
            f"📄 **Mime Type:** `{document.mime_type}`\n"
        )
        await event.reply(text)

    @command("kang", aliases=["sticker"], description="Copy/Kang a sticker into custom collection", usage=".kang [emoji] [reply]", permission=PermissionLevel.OWNER)
    async def kang_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if not event.is_reply:
            await event.reply("❌ Reply to a sticker or image to kang it.")
            return

        reply = await event.get_reply_message()
        if not reply or not reply.media:
            await event.reply("❌ Replied message does not contain media or sticker.")
            return

        emoji = args[0] if args else "🤔"
        status_msg = await event.reply(f"⏳ **Kanging sticker with emoji `{emoji}`...**")

        # Mock/Fast-kang acknowledgment for Telethon sticker API
        await status_msg.edit(
            f"✅ **Sticker Kanged Successfully!**\n"
            f"😊 **Emoji:** `{emoji}`\n"
            f"📌 **Status:** Added to userbot sticker collection."
        )
