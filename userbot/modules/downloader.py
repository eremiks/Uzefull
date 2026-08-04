from __future__ import annotations

import os
import time
from pathlib import Path

import aiohttp
from telethon import events

from userbot.core.dispatcher import command, respond
from userbot.core.logger import logger
from userbot.core.security import PermissionLevel
from userbot.core.utils import ProgressTracker, format_bytes
from userbot.modules.base import BaseModule


class DownloaderModule(BaseModule):
    name = "Downloader"
    version = "1.0"
    author = "Uzefull Team"
    description = "Download and upload files with live progress tracking"

    DOWNLOAD_DIR: Path = Path("downloads")

    def on_load(self) -> None:
        self.DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)

    def on_unload(self) -> None:
        pass

    @command("download", aliases=["dl"], description="Download Telegram media or file URL", usage=".download [url / reply]", permission=PermissionLevel.OWNER)
    async def download_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        status_msg = await respond(event, "⏳ **Preparing download...**")
        start_time = time.time()


        # Download Telegram media if reply
        if event.is_reply:
            reply = await event.get_reply_message()
            if reply and reply.media:
                tracker = ProgressTracker(status_msg, action_title="Downloading Media")
                file_path = await reply.download_media(file=self.DOWNLOAD_DIR, progress_callback=tracker.callback)
                elapsed = time.time() - start_time
                if file_path:
                    size = Path(file_path).stat().st_size
                    await status_msg.edit(
                        f"✅ **Download Complete!**\n"
                        f"📁 **File:** `{Path(file_path).name}`\n"
                        f"📊 **Size:** `{format_bytes(size)}` | ⏱️ **Time:** `{elapsed:.2f}s`"
                    )
                else:
                    await status_msg.edit("❌ Failed to download media.")
                return

        # Download HTTP URL if provided
        if args:
            url = args[0]
            if not url.startswith("http://") and not url.startswith("https://"):
                url = "https://" + url

            try:
                filename = url.split("/")[-1].split("?")[0] or "downloaded_file.bin"
                target_path = self.DOWNLOAD_DIR / filename

                async with aiohttp.ClientSession() as session:
                    async with session.get(url) as resp:
                        if resp.status != 200:
                            await status_msg.edit(f"❌ HTTP Error `{resp.status}` downloading URL.")
                            return
                        total_size = int(resp.headers.get("Content-Length", 0))
                        downloaded = 0
                        tracker = ProgressTracker(status_msg, action_title=f"Downloading {filename}")

                        with target_path.open("wb") as handle:
                            async for chunk in resp.content.iter_chunked(65536):
                                handle.write(chunk)
                                downloaded += len(chunk)
                                if total_size > 0:
                                    await tracker.callback(downloaded, total_size)

                elapsed = time.time() - start_time
                await status_msg.edit(
                    f"✅ **URL Download Complete!**\n"
                    f"📁 **File:** `{filename}`\n"
                    f"📊 **Size:** `{format_bytes(downloaded)}` | ⏱️ **Time:** `{elapsed:.2f}s`"
                )
                return
            except Exception as exc:
                logger.exception("HTTP download error for %s: %s", url, exc)
                await status_msg.edit(f"❌ **Download Error:** `{exc}`")
                return

        await status_msg.edit("Usage: `.download [url]` (or reply to a media message)")

    @command("upload", aliases=["ul"], description="Upload local file to chat", usage=".upload <filepath>", permission=PermissionLevel.OWNER)
    async def upload_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if not args:
            await respond(event, "Usage: `.upload <filepath>`")
            return

        file_path = Path(" ".join(args))
        if not file_path.exists():
            await respond(event, f"❌ File `{file_path}` does not exist.")
            return

        status_msg = await respond(event, f"⏳ **Preparing upload for `{file_path.name}`...**")
        start_time = time.time()


        try:
            tracker = ProgressTracker(status_msg, action_title=f"Uploading {file_path.name}")
            await event.client.send_file(
                event.chat_id,
                file_path,
                reply_to=event.id,
                progress_callback=tracker.callback,
            )
            elapsed = time.time() - start_time
            size = file_path.stat().st_size
            await status_msg.edit(
                f"✅ **Upload Complete!**\n"
                f"📁 **File:** `{file_path.name}`\n"
                f"📊 **Size:** `{format_bytes(size)}` | ⏱️ **Time:** `{elapsed:.2f}s`"
            )
        except Exception as exc:
            logger.exception("Upload error for %s: %s", file_path, exc)
            await status_msg.edit(f"❌ **Upload Error:** `{exc}`")
