from __future__ import annotations

import asyncio
from pathlib import Path
from telethon import events

from userbot.core.dispatcher import command
from userbot.core.logger import logger
from userbot.core.security import PermissionLevel
from userbot.modules.base import BaseModule


class UpdateModule(BaseModule):
    name = "Update"
    version = "1.0"
    author = "Uzefull Team"
    description = "Git auto-updater and core framework update manager"

    def on_load(self) -> None:
        pass

    def on_unload(self) -> None:
        pass

    @command("update", aliases=["checkupdate"], description="Check or pull core updates from Git", usage=".update [now]", permission=PermissionLevel.OWNER)
    async def update_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        subcommand = args[0].lower() if args else "check"
        status_msg = await event.reply("🔄 **Checking for updates...**")

        try:
            # Check git repository status
            proc = await asyncio.create_subprocess_exec(
                "git", "fetch", "origin",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            _, stderr = await proc.communicate()
            if proc.returncode != 0:
                await status_msg.edit(f"❌ **Git Error:** `{stderr.decode().strip()}`")
                return

            proc_log = await asyncio.create_subprocess_exec(
                "git", "log", "HEAD..origin/main", "--oneline",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout_log, _ = await proc_log.communicate()
            commits = stdout_log.decode().strip().splitlines()

            if not commits or not commits[0]:
                await status_msg.edit("✅ **Uzefull is up to date!** (No pending upstream commits)")
                return

            if subcommand not in {"now", "pull", "apply"}:
                commit_summary = "\n".join(f"• `{c}`" for c in commits[:5])
                await status_msg.edit(
                    f"📦 **Update Available!** (`{len(commits)}` new commit(s))\n\n"
                    f"{commit_summary}\n\n"
                    "Use `.update now` to pull and apply the update."
                )
                return

            # Apply update
            await status_msg.edit("⏳ **Pulling latest commits from git...**")
            proc_pull = await asyncio.create_subprocess_exec(
                "git", "pull", "origin", "main",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout_pull, _ = await proc_pull.communicate()

            await status_msg.edit(
                "✅ **Update pulled successfully!**\n"
                "Please run `.restart` to reload the userbot with new code."
            )
        except Exception as exc:
            logger.exception("Update check failed: %s", exc)
            await status_msg.edit(f"❌ **Update Error:** `{exc}`")
