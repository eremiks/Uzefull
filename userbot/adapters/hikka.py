from __future__ import annotations

import ast
import re
from userbot.adapters.base import BaseAdapter, CompatibilityReport


class HikkaAdapter(BaseAdapter):
    framework_name = "Hikka Userbot"

    def detect(self, code: str) -> bool:
        indicators = ["@loader.tds", "hikka", "strings = {"]
        return any(ind in code.lower() for ind in indicators)

    def inspect(self, code: str, filename: str = "") -> CompatibilityReport:
        commands: list[str] = []
        unsupported: list[str] = []
        supported: list[str] = ["@loader.tds", "strings meta", "self.db", "self.client"]
        name = filename.replace(".py", "") if filename else "HikkaModule"

        try:
            tree = ast.parse(code)
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.endswith("cmd"):
                    commands.append(node.name[:-3])

            if "inline.form" in code or "inline.gallery" in code:
                unsupported.append("Hikka Inline Gallery UI")
        except Exception as exc:
            return CompatibilityReport(framework=self.framework_name, status="Incompatible", name=name, details=str(exc))

        return CompatibilityReport(
            framework=self.framework_name,
            status="Compatible" if not unsupported else "Partially Compatible",
            name=name,
            commands=commands,
            supported_features=supported,
            unsupported_features=unsupported,
            details="Loaded via Hikka compatibility adapter."
        )

    def adapt(self, code: str, name: str = "") -> str:
        header = (
            "from __future__ import annotations\n"
            "import os, sys, asyncio\n"
            "from telethon import events\n"
            "from userbot.core.dispatcher import command, respond\n"
            "from userbot.modules.base import BaseModule\n\n"
            "# --- Hikka Polyfill Runtime ---\n"
            "class HikkaModuleShim(BaseModule):\n"
            "    def __init__(self):\n"
            "        super().__init__()\n"
            "        self.db = HikkaDatabaseShim(getattr(self, 'name', 'hikka'))\n"
            "        self.strings = getattr(self, 'strings', {})\n"
            "class HikkaDatabaseShim:\n"
            "    def __init__(self, mod_name):\n"
            "        self.mod_name = mod_name\n"
            "    def get(self, owner, key, default=None): return default\n"
            "    def set(self, owner, key, value): pass\n"
            "class HikkaPolyfill:\n"
            "    Module = HikkaModuleShim\n"
            "    @staticmethod\n"
            "    def tds(cls): return cls\n"
            "    @staticmethod\n"
            "    def owner(func): return func\n"
            "loader = HikkaPolyfill()\n\n"
        )
        adapted = code
        adapted = re.sub(r"from\s+__future__\s+import\s+annotations\n?", "", adapted)
        adapted = re.sub(r"from\s+\.\.\s+import\s+loader", "# loader polyfill", adapted)

        adapted = re.sub(r"import\s+loader", "# loader polyfill", adapted)

        try:
            tree = ast.parse(adapted)
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.endswith("cmd"):
                    cmd = node.name[:-3]
                    pattern = rf"(async\s+def\s+{node.name}\s*\()"
                    replacement = f'@command("{cmd}")\n    async def {node.name}('
                    adapted = re.sub(pattern, replacement, adapted, count=1)
        except Exception:
            pass

        return header + adapted
