from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def save_json(path: Path, data: Any) -> None:
    with path.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)


def format_bytes(size: float) -> str:
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if abs(size) < 1024.0:
            return f"{size:.2f} {unit}"
        size /= 1024.0
    return f"{size:.2f} PB"


def format_time(seconds: float) -> str:
    mins, secs = divmod(int(seconds), 60)
    hours, mins = divmod(mins, 60)
    if hours:
        return f"{hours}h {mins}m {secs}s"
    if mins:
        return f"{mins}m {secs}s"
    return f"{secs}s"


import time


class ProgressTracker:
    def __init__(self, message_event: Any, action_title: str = "Processing") -> None:
        self.event = message_event
        self.action_title = action_title
        self.last_update_time = 0.0
        self.start_time = time.time()


    async def callback(self, current: int, total: int) -> None:
        now = time.time()
        # Edit message at most every 2 seconds or when completed to avoid FloodWait
        if current < total and (now - self.last_update_time) < 2.0:
            return
        self.last_update_time = now

        percentage = (current / total) * 100 if total > 0 else 0
        filled = int(percentage / 10)
        bar = "█" * filled + "░" * (10 - filled)

        elapsed = now - self.start_time
        speed = current / elapsed if elapsed > 0 else 0
        remaining_bytes = total - current
        eta = remaining_bytes / speed if speed > 0 else 0

        text = (
            f"⏳ **{self.action_title}**\n"
            f"`[{bar}]` {percentage:.1f}%\n"
            f"📊 **Size:** `{format_bytes(current)} / {format_bytes(total)}`\n"
            f"🚀 **Speed:** `{format_bytes(speed)}/s` | **ETA:** `{format_time(eta)}`"
        )
        try:
            await self.event.edit(text)
        except Exception:
            pass

