from __future__ import annotations

from telethon import events

from userbot.core.database import SettingsService, async_session
from userbot.core.dispatcher import command, respond
from userbot.core.security import PermissionLevel
from userbot.modules.base import BaseModule


class AliasModule(BaseModule):
    name = "Alias"
    version = "1.0"
    author = "Uzefull Team"
    description = "Create and manage custom command shortcuts"

    def on_load(self) -> None:
        pass

    def on_unload(self) -> None:
        pass

    @command("alias", description="Create a custom command alias", permission=PermissionLevel.OWNER)
    async def add_alias_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if len(args) < 2:
            await respond(event, "Usage: `.alias <alias_name> <target_command>` (e.g. `.alias p ping`)")
            return

        alias_name = args[0].lower()
        target = " ".join(args[1:])

        await SettingsService.set(f"alias_{alias_name}", target)
        await respond(event, f"✅ Alias `. {alias_name}` mapped to `{target}`.")

    @command("unalias", description="Remove a command alias", permission=PermissionLevel.OWNER)
    async def del_alias_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if not args:
            await respond(event, "Usage: `.unalias <alias_name>`")
            return

        alias_name = args[0].lower()
        deleted = await SettingsService.delete(f"alias_{alias_name}")
        if deleted:
            await respond(event, f"🗑️ Alias `{alias_name}` removed.")
        else:
            await respond(event, f"ℹ️ Alias `{alias_name}` not found.")

    @command("aliases", description="List all custom command aliases")
    async def list_aliases_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        from sqlalchemy import select
        from userbot.database.models import SettingsRecord

        async with async_session() as session:
            stmt = select(SettingsRecord).where(SettingsRecord.key.like("alias_%"))
            res = await session.execute(stmt)
            records = res.scalars().all()

        if not records:
            await respond(event, "ℹ️ No custom aliases defined.")
            return

        lines = [f"• `{rec.key.replace('alias_', '')}` ➜ `{rec.value}`" for rec in records]
        await respond(event, f"🔗 **Command Aliases ({len(records)}):**\n\n" + "\n".join(lines))

