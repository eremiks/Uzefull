from __future__ import annotations

import shutil
import time
from pathlib import Path
from telethon import events

from userbot.core.dispatcher import command
from userbot.core.security import PermissionLevel
from userbot.core.utils import format_bytes
from userbot.modules.base import BaseModule


class FileManagerModule(BaseModule):
    name = "FileManager"
    version = "1.0"
    author = "Uzefull Team"
    description = "Filesystem navigation, inspection, and file operations"

    def on_load(self) -> None:
        pass

    def on_unload(self) -> None:
        pass

    @command("ls", description="List directory contents", usage=".ls [path]", permission=PermissionLevel.OWNER)
    async def ls_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        target_dir = Path(args[0]) if args else Path.cwd()

        if not target_dir.exists() or not target_dir.is_dir():
            await event.reply(f"❌ Directory `{target_dir}` does not exist.")
            return

        entries = sorted(target_dir.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
        lines = [f"📁 `{target_dir.resolve()}`\n"]

        for entry in entries[:40]:  # Cap listing to first 40 entries
            if entry.is_dir():
                lines.append(f"📂 `{entry.name}/`")
            else:
                lines.append(f"📄 `{entry.name}` ({format_bytes(entry.stat().st_size)})")

        if len(entries) > 40:
            lines.append(f"\n*(and {len(entries) - 40} more entries)*")

        await event.reply("\n".join(lines))

    @command("pwd", description="Print current working directory", permission=PermissionLevel.OWNER)
    async def pwd_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        await event.reply(f"📂 **Current Directory:**\n`{Path.cwd().resolve()}`")

    @command("mkdir", description="Create a new directory", usage=".mkdir <dir_name>", permission=PermissionLevel.OWNER)
    async def mkdir_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if not args:
            await event.reply("Usage: `.mkdir <directory_path>`")
            return

        target = Path(" ".join(args))
        target.mkdir(parents=True, exist_ok=True)
        await event.reply(f"📁 Directory `{target}` created successfully.")

    @command("rm", description="Delete a file or directory", usage=".rm <path>", permission=PermissionLevel.OWNER)
    async def rm_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if not args:
            await event.reply("Usage: `.rm <file_or_dir_path>`")
            return

        target = Path(" ".join(args))
        if not target.exists():
            await event.reply(f"❌ Path `{target}` does not exist.")
            return

        if target.is_dir():
            shutil.rmtree(target)
            await event.reply(f"🗑️ Directory `{target}` removed.")
        else:
            target.unlink()
            await event.reply(f"🗑️ File `{target}` removed.")

    @command("cat", description="Read and display a text file", usage=".cat <filepath>", permission=PermissionLevel.OWNER)
    async def cat_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if not args:
            await event.reply("Usage: `.cat <filepath>`")
            return

        target = Path(" ".join(args))
        if not target.exists() or target.is_dir():
            await event.reply(f"❌ File `{target}` does not exist or is a directory.")
            return

        try:
            content = target.read_text(encoding="utf-8", errors="replace")
            if len(content) > 3500:
                content = content[:3500] + "\n...(truncated)..."
            await event.reply(f"📄 **File:** `{target.name}`\n```\n{content}\n```")
        except Exception as exc:
            await event.reply(f"❌ Error reading file: `{exc}`")
