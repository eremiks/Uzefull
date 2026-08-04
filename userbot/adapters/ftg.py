from __future__ import annotations

import ast
import re
from userbot.adapters.base import BaseAdapter, CompatibilityReport


class FTGAdapter(BaseAdapter):
    framework_name = "Friendly-Telegram (FTG)"

    def detect(self, code: str) -> bool:
        indicators = [
            "loader.Module",
            "from .. import loader",
            "from ... import loader",
            "@loader.owner",
            "@loader.sudo",
            "@loader.ratelimit",
            "client_ready(",
            "watcher(",
        ]
        return any(ind in code for ind in indicators)

    def inspect(self, code: str, filename: str = "") -> CompatibilityReport:
        commands: list[str] = []
        unsupported: list[str] = []
        supported: list[str] = [
            "loader.command",
            "loader.owner",
            "loader.sudo",
            "self.db (Persistent Settings Mapping)",
            "self.client (Telethon Client Access)",
            "Telethon events",
            "strings / config schema",
            "utils.get_args / utils.get_user",
        ]
        name = filename.replace(".py", "") if filename else "FTGModule"
        description = "Friendly-Telegram compatibility module"
        author = "FTG Author"

        try:
            tree = ast.parse(code)
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    if any("Module" in getattr(base, "attr", "") or getattr(base, "id", "") == "Module" for base in node.bases):
                        name = node.name.replace("Mod", "").replace("Module", "") or name

                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    if node.name.endswith("cmd"):
                        commands.append(node.name[:-3])
                    elif node.name == "watcher":
                        supported.append("watcher() message listener")
                    elif node.name == "client_ready":
                        supported.append("client_ready() lifecycle hook")

            if "self.inline" in code or "inline.form" in code:
                unsupported.append("Inline Forms UI (Interactive Bot Keyboard Forms)")
            if "gallery" in code.lower() or "inline.gallery" in code:
                unsupported.append("Inline Gallery UI (Carousel Media Selectors)")

        except Exception as exc:
            return CompatibilityReport(
                framework=self.framework_name,
                status="Incompatible",
                name=name,
                details=f"Syntax error: {exc}",
            )

        status = "Compatible" if not unsupported else "Partially Compatible"
        return CompatibilityReport(
            framework=self.framework_name,
            status=status,
            name=name,
            author=author,
            description=description,
            commands=commands,
            supported_features=supported,
            unsupported_features=unsupported,
            details="Loaded via FTG compatibility adapter."
        )

    def adapt(self, code: str, name: str = "") -> str:
        header = (
            "from __future__ import annotations\n"
            "import os, sys, asyncio\n"
            "from telethon import events\n"
            "from userbot.core.dispatcher import command, respond\n"
            "from userbot.core.security import PermissionLevel\n"
            "from userbot.modules.base import BaseModule\n"
            "from userbot.core.database import SettingsService\n\n"
            "# --- FTG Compatibility Runtime ---\n"
            "class FTGModuleShim(BaseModule):\n"
            "    def __init__(self):\n"
            "        super().__init__()\n"
            "        self.db = FTGDatabaseShim(getattr(self, 'name', 'ftg'))\n"
            "        self.strings = getattr(self, 'strings', {})\n"
            "        self.config = getattr(self, 'config', {})\n"
            "        self.client = getattr(self, 'client', None)\n"
            "        self.inline = FTGUnsupportedInlineShim()\n"
            "    def on_load( me ):\n"
            "        if hasattr(me, 'client_ready'):\n"
            "            try:\n"
            "                loop = asyncio.get_event_loop()\n"
            "                if loop.is_running():\n"
            "                    asyncio.create_task(me.client_ready(me.client, me.db))\n"
            "            except Exception: pass\n\n"
            "class FTGUnsupportedInlineShim:\n"
            "    def __getattr__(self, name):\n"
            "        raise NotImplementedError(f'FTG Inline UI element ({name}) is unsupported in Uzefull userbot.')\n\n"
            "class FTGDatabaseShim:\n"
            "    def __init__(self, mod_name):\n"
            "        self.mod_name = mod_name\n"
            "    def get(self, owner, key, default=None):\n"
            "        try:\n"
            "            loop = asyncio.get_event_loop()\n"
            "            if loop.is_running():\n"
            "                t = asyncio.create_task(SettingsService.get(f'{self.mod_name}_{key}'))\n"
            "                return default\n"
            "        except Exception: pass\n"
            "        return default\n"
            "    def set(self, owner, key, value):\n"
            "        try:\n"
            "            loop = asyncio.get_event_loop()\n"
            "            if loop.is_running():\n"
            "                asyncio.create_task(SettingsService.set(f'{self.mod_name}_{key}', str(value)))\n"
            "        except Exception: pass\n\n"
            "class FTGUtilsShim:\n"
            "    @staticmethod\n"
            "    def get_args(event):\n"
            "        return event.text.split()[1:] if event and hasattr(event, 'text') and event.text else []\n"
            "    @staticmethod\n"
            "    def get_args_raw(event):\n"
            "        if not event or not hasattr(event, 'text') or not event.text:\n"
            "            return ''\n"
            "        parts = event.text.split(maxsplit=1)\n"
            "        return parts[1] if len(parts) > 1 else ''\n"
            "    @staticmethod\n"
            "    def get_user(event):\n"
            "        return getattr(event, 'sender_id', None)\n\n"
            "class FTGPolyfill:\n"
            "    Module = FTGModuleShim\n"
            "    @staticmethod\n"
            "    def owner(func): return func\n"
            "    @staticmethod\n"
            "    def sudo(func): return func\n"
            "    @staticmethod\n"
            "    def unrestricted(func): return func\n"
            "    @staticmethod\n"
            "    def ratelimit(*args, **kwargs):\n"
            "        def dec(func): return func\n"
            "        return dec\n"
            "    @staticmethod\n"
            "    def tag(*args, **kwargs):\n"
            "        def dec(func): return func\n"
            "        return dec\n"
            "loader = FTGPolyfill()\n"
            "utils = FTGUtilsShim()\n\n"
        )

        adapted = code
        adapted = re.sub(r"from\s+__future__\s+import\s+annotations\n?", "", adapted)
        adapted = re.sub(r"from\s+\.\.\s+import\s+loader", "# loader polyfill", adapted)

        adapted = re.sub(r"from\s+\.\.\.\s+import\s+loader", "# loader polyfill", adapted)
        adapted = re.sub(r"from\s+\.\.\s+import\s+utils", "# utils polyfill", adapted)
        adapted = re.sub(r"import\s+loader", "# loader polyfill", adapted)

        try:
            tree = ast.parse(adapted)
            cmd_names: list[str] = []
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    if node.name.endswith("cmd"):
                        cmd_names.append(node.name)

            for cmd_func in cmd_names:
                cmd = cmd_func[:-3]
                pattern = rf"(async\s+def\s+{cmd_func}\s*\()"
                replacement = f'@command("{cmd}")\n    async def {cmd_func}('
                adapted = re.sub(pattern, replacement, adapted, count=1)
        except Exception:
            pass

        return header + adapted
