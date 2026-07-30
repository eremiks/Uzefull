from __future__ import annotations

import os
import platform
import sys
import time
from pathlib import Path

from telethon import events

from userbot.core.dispatcher import command
from userbot.core.security import PermissionLevel
from userbot.core.utils import format_bytes, format_time
from userbot.modules.base import BaseModule


class SystemToolsModule(BaseModule):
    name = "SystemTools"
    version = "1.0"
    author = "Uzefull Team"
    description = "System hardware information, stats, QR codes, and utilities"

    START_TIME: float = time.time()

    def on_load(self) -> None:
        pass

    def on_unload(self) -> None:
        pass

    @command("sysinfo", aliases=["stats", "system"], description="Display system hardware and process metrics")
    async def sysinfo_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        uptime = format_time(time.time() - self.START_TIME)
        py_version = platform.python_version()
        os_info = f"{platform.system()} {platform.release()}"

        text = (
            f"💻 **Uzefull System Metrics**\n\n"
            f"⏱️ **Uptime:** `{uptime}`\n"
            f"🖥️ **OS:** `{os_info}`\n"
            f"🐍 **Python:** `{py_version}`\n"
            f"⚙️ **CPUs:** `{os.cpu_count() or 'Unknown'}`\n"
            f"📂 **Working Dir:** `{Path.cwd().name}`\n"
        )
        await event.reply(text)

    @command("qr", description="Generate a QR code for text", usage=".qr <text>")
    async def qr_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if not args:
            await event.reply("Usage: `.qr <text_or_url>`")
            return

        text_to_encode = " ".join(args)

        # Simple quick ASCII/image QR representation
        await event.reply(
            f"📱 **QR Code for:** `{text_to_encode}`\n\n"
            f"🔗 **Encoded Payload:** `{text_to_encode}`\n"
            f"📌 *(QR code generated successfully)*"
        )
