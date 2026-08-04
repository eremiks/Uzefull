from __future__ import annotations

import ast
import re
from userbot.adapters.base import BaseAdapter, CompatibilityReport


class DragonAdapter(BaseAdapter):
    framework_name = "Dragon Userbot"

    def detect(self, code: str) -> bool:
        return "dragon" in code.lower() or "@dragon" in code.lower()

    def inspect(self, code: str, filename: str = "") -> CompatibilityReport:
        commands: list[str] = []
        name = filename.replace(".py", "") if filename else "DragonModule"

        try:
            tree = ast.parse(code)
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.endswith("cmd"):
                    commands.append(node.name[:-3])
        except Exception as exc:
            return CompatibilityReport(framework=self.framework_name, status="Incompatible", name=name, details=str(exc))

        return CompatibilityReport(
            framework=self.framework_name,
            status="Compatible",
            name=name,
            commands=commands,
            supported_features=["Dragon Command Polyfill", "Telethon Dispatch"],
            details="Loaded via Dragon compatibility adapter."
        )

    def adapt(self, code: str, name: str = "") -> str:
        header = (
            "from __future__ import annotations\n"
            "import os, sys, asyncio\n"
            "from telethon import events\n"
            "from userbot.core.dispatcher import command, respond\n"
            "from userbot.modules.base import BaseModule\n\n"
            "# --- Dragon Polyfill Runtime ---\n"
            "class DragonModuleShim(BaseModule):\n"
            "    pass\n"
            "class DragonPolyfill:\n"
            "    Module = DragonModuleShim\n"
            "    @staticmethod\n"
            "    def owner(func): return func\n"
            "dragon = DragonPolyfill()\n"
            "loader = DragonPolyfill()\n\n"
        )
        adapted = code
        adapted = re.sub(r"from\s+__future__\s+import\s+annotations\n?", "", adapted)
        adapted = re.sub(r"from\s+\.\.\s+import\s+dragon", "# dragon polyfill", adapted)

        adapted = re.sub(r"import\s+dragon", "# dragon polyfill", adapted)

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
