from __future__ import annotations

import asyncio
import sys
import time
from pathlib import Path
from typing import Any

from telethon import events

from userbot.core.dispatcher import command
from userbot.core.logger import logger
from userbot.core.security import PermissionLevel
from userbot.modules.base import BaseModule


class ShellModule(BaseModule):
    name = "Shell"
    version = "1.0"
    author = "Uzefull Team"
    description = "Execute terminal commands asynchronously"

    def on_load(self) -> None:
        pass

    def on_unload(self) -> None:
        pass

    @command("sh", aliases=["shell", "exec_sh"], description="Execute shell command", permission=PermissionLevel.OWNER)
    async def shell_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if not args:
            await event.reply("Usage: `.sh <command>`")
            return

        cmd = " ".join(args)
        status_msg = await event.reply(f"⚡ **Running:** `{cmd}`...")

        start_time = time.time()
        try:
            proc = await asyncio.create_subprocess_shell(
                cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await proc.communicate()
            elapsed = time.time() - start_time

            output = (stdout.decode("utf-8", errors="replace") + stderr.decode("utf-8", errors="replace")).strip()
            return_code = proc.returncode

            result_text = (
                f"💻 **Command:** `{cmd}`\n"
                f"⏱️ **Time:** `{elapsed:.2f}s` | **Exit Code:** `{return_code}`\n\n"
            )

            if not output:
                result_text += "*(No output)*"
                await status_msg.edit(result_text)
                return

            if len(output) > 3500:
                temp_file = Path("shell_output.txt")
                temp_file.write_text(output, encoding="utf-8")
                await status_msg.edit(result_text + "📄 *Output too long, attached as file:*")
                await event.client.send_file(event.chat_id, temp_file, reply_to=event.id)
                if temp_file.exists():
                    temp_file.unlink()
            else:
                result_text += f"```\n{output}\n```"
                await status_msg.edit(result_text)

        except Exception as exc:
            logger.exception("Error executing shell command: %s", exc)
            await status_msg.edit(f"❌ **Shell Error:** `{exc}`")
