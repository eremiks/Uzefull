from __future__ import annotations

from pathlib import Path
from typing import list

from userbot.core.config import settings


class SessionManager:
    def __init__(self) -> None:
        self.sessions_dir = Path(settings.session_dir)
        self.sessions_dir.mkdir(parents=True, exist_ok=True)

    def list_sessions(self) -> list[str]:
        return [p.name for p in self.sessions_dir.glob("*.session")]

    def session_path(self, name: str) -> Path:
        return self.sessions_dir / f"{name}.session"

    def add_session(self, name: str) -> Path:
        path = self.session_path(name)
        path.touch(exist_ok=True)
        return path

    def remove_session(self, name: str) -> bool:
        path = self.session_path(name)
        if path.exists():
            path.unlink()
            return True
        return False
