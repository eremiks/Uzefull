from __future__ import annotations

import time
from telethon import events

from userbot.core.database import SettingsService
from userbot.core.dispatcher import command, listener, respond
from userbot.core.security import PermissionLevel
from userbot.modules.base import BaseModule



class AFKModule(BaseModule):

    name = "AFK"
    version = "1.0"
    author = "Uzefull Team"
    description = "Away From Keyboard automatic responses and status management"

    _afk_active: bool = False
    _afk_reason: str = ""
    _afk_time: float = 0.0

    def on_load(self) -> None:
        pass

    def on_unload(self) -> None:
        pass

    @command("afk", description="Set AFK status with optional reason", permission=PermissionLevel.OWNER)
    async def afk_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        reason = " ".join(args).strip() or "No reason specified"
        AFKModule._afk_active = True
        AFKModule._afk_reason = reason
        AFKModule._afk_time = time.time()

        await SettingsService.set("afk_status", "1")
        await SettingsService.set("afk_reason", reason)

        await respond(event, f"🌙 **AFK Mode Enabled**\n**Reason:** `{reason}`")

    @command("unafk", description="Turn off AFK status", permission=PermissionLevel.OWNER)
    async def unafk_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if not AFKModule._afk_active:
            await respond(event, "ℹ️ You are not currently AFK.")
            return

        elapsed = time.time() - AFKModule._afk_time
        AFKModule._afk_active = False
        await SettingsService.delete("afk_status")
        await SettingsService.delete("afk_reason")

        mins, secs = divmod(int(elapsed), 60)
        hours, mins = divmod(mins, 60)
        time_str = f"{hours}h {mins}m {secs}s" if hours else f"{mins}m {secs}s"
        await respond(event, f"☀️ **Back Online!** You were AFK for `{time_str}`.")


    @listener(events.NewMessage)
    async def afk_listener(self, event: events.NewMessage.Event) -> None:
        if not AFKModule._afk_active:
            return

        # If owner sends a non-AFK command, turn off AFK automatically
        if event.out:
            text = getattr(event, "raw_text", "") or ""
            prefix = await SettingsService.get_prefix()
            if text.startswith(f"{prefix}afk"):
                return

            elapsed = time.time() - AFKModule._afk_time
            AFKModule._afk_active = False
            await SettingsService.delete("afk_status")
            await SettingsService.delete("afk_reason")

            mins, secs = divmod(int(elapsed), 60)
            hours, mins = divmod(mins, 60)
            time_str = f"{hours}h {mins}m {secs}s" if hours else f"{mins}m {secs}s"
            await event.reply(f"☀️ **Welcome back!** AFK automatically disabled (were away `{time_str}`).")
            return

        # If incoming PM or direct mention in group
        if event.is_private or getattr(event, "mentioned", False):
            reason = AFKModule._afk_reason or "No reason specified"
            await event.reply(f"🤖 *I am currently AFK.* \n**Reason:** `{reason}`")
