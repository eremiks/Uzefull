from __future__ import annotations

import json
import time
from pathlib import Path
from telethon import events

from userbot.core.database import SettingsService, async_session
from userbot.core.dispatcher import command, respond
from userbot.core.logger import logger
from userbot.core.security import PermissionLevel
from userbot.modules.base import BaseModule


class BackupModule(BaseModule):
    name = "Backup"
    version = "1.0"
    author = "Uzefull Team"
    description = "Backup and restore userbot configuration and database settings"

    def on_load(self) -> None:
        pass

    def on_unload(self) -> None:
        pass

    @command("backup", aliases=["exportsettings"], description="Export settings and configuration backup JSON", permission=PermissionLevel.OWNER)
    async def backup_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        from sqlalchemy import select
        from userbot.database.models import SettingsRecord

        status_msg = await respond(event, "⏳ **Creating backup...**")


        async with async_session() as session:
            stmt = select(SettingsRecord)
            res = await session.execute(stmt)
            records = res.scalars().all()

        data = {
            "version": "1.0",
            "timestamp": time.time(),
            "settings": {rec.key: rec.value for rec in records},
        }

        backup_filename = f"uzefull_backup_{int(time.time())}.json"
        backup_file = Path(backup_filename)
        backup_file.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

        try:
            await status_msg.edit(f"📦 **Backup generated!** Exported `{len(records)}` setting records.")
            await event.client.send_file(
                event.chat_id,
                backup_file,
                caption=f"⚙️ **Uzefull Settings Backup** (`{len(records)}` records)",
                reply_to=event.id,
            )
        finally:
            if backup_file.exists():
                backup_file.unlink()

    @command("restore", aliases=["importsettings"], description="Restore settings from backup JSON file reply", permission=PermissionLevel.OWNER)
    async def restore_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if not event.is_reply:
            await respond(event, "❌ Reply to a valid backup `.json` document to restore settings.")
            return

        reply = await event.get_reply_message()
        if not reply or not reply.media or not getattr(reply.media, "document", None):
            await respond(event, "❌ Replied message does not contain a document file.")
            return

        status_msg = await respond(event, "⏳ **Restoring settings...**")
        temp_file = Path("restore_temp.json")


        try:
            await reply.download_media(file=temp_file)
            content = json.loads(temp_file.read_text(encoding="utf-8"))
            settings_dict = content.get("settings", {})

            if not isinstance(settings_dict, dict):
                await status_msg.edit("❌ Invalid backup file format.")
                return

            restored_count = 0
            for key, val in settings_dict.items():
                await SettingsService.set(key, str(val))
                restored_count += 1

            # Clear prefix cache to reflect any restored prefix
            SettingsService.clear_prefix_cache()

            await status_msg.edit(f"✅ **Restore Complete!** Restored `{restored_count}` settings from backup.")
        except Exception as exc:
            logger.exception("Restore failed: %s", exc)
            await status_msg.edit(f"❌ **Restore Error:** `{exc}`")
        finally:
            if temp_file.exists():
                temp_file.unlink()
