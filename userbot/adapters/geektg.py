from __future__ import annotations

import ast
import re
from userbot.adapters.base import BaseAdapter, CompatibilityReport


class GeekTGAdapter(BaseAdapter):
    framework_name = "GeekTG / Telethon Script"

    def detect(self, code: str) -> bool:
        return "geektg" in code.lower() or "events.newmessage" in code.lower()

    def inspect(self, code: str, filename: str = "") -> CompatibilityReport:
        commands: list[str] = []
        name = filename.replace(".py", "") if filename else "GeekTGModule"

        try:
            tree = ast.parse(code)
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    if node.name.endswith("cmd"):
                        commands.append(node.name[:-3])
                    elif node.name != "__init__":
                        commands.append(node.name)
        except Exception as exc:
            return CompatibilityReport(framework=self.framework_name, status="Incompatible", name=name, details=str(exc))

        return CompatibilityReport(
            framework=self.framework_name,
            status="Compatible",
            name=name,
            commands=commands,
            supported_features=["Telethon Events", "Direct Dispatcher Hook"],
            details="Loaded via GeekTG compatibility adapter."
        )

    def adapt(self, code: str, name: str = "") -> str:
        header = (
            "from __future__ import annotations\n"
            "import os, sys, asyncio\n"
            "from telethon import events\n"
            "from userbot.core.dispatcher import command, respond\n"
            "from userbot.modules.base import BaseModule\n\n"
        )
        adapted = code
        adapted = re.sub(r"from\s+__future__\s+import\s+annotations\n?", "", adapted)
        return header + adapted

