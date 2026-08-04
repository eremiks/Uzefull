from __future__ import annotations

import asyncio
from pathlib import Path
from telethon import events

from userbot.adapters.registry import AdapterRegistry
from userbot.core.dispatcher import command, respond
from userbot.core.loader import module_loader, read_file_safe
from userbot.core.logger import logger
from userbot.core.plugins import (
    PLUGINS_PATH,
    download_plugin_from_url,
    install_plugin_with_report,
    list_plugins,
    plugin_path,
    uninstall_plugin,
)
from userbot.modules.base import BaseModule
from userbot.security.scanner import SecurityScanner


class ModuleManagerModule(BaseModule):
    name = "ModuleManager"
    version = "2.0"
    author = "Uzefull Team"
    description = "Universal module lifecycle and compatibility manager"

    def on_load(self) -> None:
        pass

    def on_unload(self) -> None:
        pass

    @command("modules", aliases=["mods", "plugins", "pl"], description="List all installed and active modules")
    async def modules_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        builtin_mods = sorted(list(module_loader.loaded_modules.keys()))
        installed_ext = sorted(list_plugins())

        all_mods = sorted(list(set([m for m in builtin_mods if not m.startswith("ext_")] + installed_ext)))
        if not all_mods:
            await respond(event, "ℹ️ No modules currently loaded.")
            return

        lines = []
        for name in all_mods:
            is_loaded = name.lower() in [m.lower() for m in module_loader.loaded_modules]
            status_icon = "✓" if is_loaded else "⚪"
            lines.append(f"{status_icon} **{name}**")

        await respond(
            event,
            f"📖 **Installed Modules ({len(all_mods)})**\n\n" + "\n".join(lines) + "\n\n"
            "💡 *Use `.load`, `.unload`, `.reload`, `.info`, or `.check`.*"
        )

    @command("load", aliases=["loadmod", "install", "ins"], description="Load module from reply file, URL, or module name")
    async def load_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        # 1. Reply file attachment
        if getattr(event, "is_reply", False):
            get_reply = getattr(event, "get_reply_message", None)
            reply = None
            if callable(get_reply):
                try:
                    res = get_reply()
                    reply = (await res) if hasattr(res, "__await__") else res
                except Exception:
                    pass

            if reply and reply.media and getattr(reply.media, "document", None):
                doc_name = getattr(reply.file, "name", None) or "module.py"
                if not doc_name.endswith(".py"):
                    await respond(event, "❌ Replied document must be a Python `.py` file.")
                    return

                await respond(event, "⏳ **Loading...**")
                temp_path = Path("downloads") / doc_name
                temp_path.parent.mkdir(parents=True, exist_ok=True)

                dl = getattr(reply, "download_media", None)
                if callable(dl):
                    res = dl(file=temp_path)
                    if hasattr(res, "__await__"):
                        await res

                try:
                    raw_code, _ = read_file_safe(temp_path)
                    sec_report = SecurityScanner.scan(raw_code, filename=doc_name)
                    if not sec_report.is_safe:
                        await respond(event, sec_report.summary())
                        return

                    _, report = install_plugin_with_report(str(temp_path))
                    cmds_str = ", ".join(f"`{c}`" for c in report.commands) if report.commands else "None"
                    await respond(
                        event,
                        f"✔ **Module loaded**\n\n"
                        f"• **Module:** `{report.name}`\n"
                        f"• **Framework:** `{report.framework}`\n"
                        f"• **Commands:** {cmds_str}\n"
                        f"• **Compatibility:** **{report.percentage}%**"
                    )
                except ModuleNotFoundError as err:
                    missing_pkg = str(err).split("'")[-2] if "'" in str(err) else str(err)
                    await respond(
                        event,
                        f"❌ **Failed to load module.**\n\n"
                        f"**Reason:** Missing package: `{missing_pkg}`\n\n"
                        f"**Suggestion:** Run `pip install {missing_pkg}`"
                    )
                except Exception as exc:
                    logger.exception("Module load error")
                    await respond(event, f"❌ **Failed to load module.**\n\n**Reason:** `{exc}`")
                finally:
                    if temp_path.exists():
                        temp_path.unlink()
                return

        # 2. URL or local name
        if args:
            arg = args[0]
            if arg.startswith("http://") or arg.startswith("https://"):
                await respond(event, "⏳ **Loading from URL...**")
                try:
                    _, report = await download_plugin_from_url(arg)
                    cmds_str = ", ".join(f"`{c}`" for c in report.commands) if report.commands else "None"
                    await respond(
                        event,
                        f"✔ **Module loaded**\n\n"
                        f"• **Module:** `{report.name}`\n"
                        f"• **Framework:** `{report.framework}`\n"
                        f"• **Commands:** {cmds_str}\n"
                        f"• **Compatibility:** **{report.percentage}%**"
                    )
                except ModuleNotFoundError as err:
                    missing_pkg = str(err).split("'")[-2] if "'" in str(err) else str(err)
                    await respond(
                        event,
                        f"❌ **Failed to load module.**\n\n"
                        f"**Reason:** Missing package: `{missing_pkg}`\n\n"
                        f"**Suggestion:** Run `pip install {missing_pkg}`"
                    )
                except Exception as exc:
                    logger.exception("Module URL download error")
                    await respond(event, f"❌ **Failed to load module.**\n\n**Reason:** `{exc}`")
                return

            try:
                p_path = plugin_path(arg) if not Path(arg).exists() else Path(arg)
                if not p_path.exists():
                    await respond(event, f"❌ Module or file `{arg}` not found.")
                    return
                _, report = install_plugin_with_report(str(p_path))
                await respond(event, f"✔ **Module `{report.name}` loaded** ({report.framework}, {report.percentage}%)")
            except Exception as exc:
                await respond(event, f"❌ **Failed to load module `{arg}`:** `{exc}`")
            return

        await respond(event, "Usage: `.load` (in reply to a `.py` file) or `.load <url/module_name>`")

    @command("unload", aliases=["unloadmod", "uninstall", "unins"], description="Unload module without deleting file")
    async def unload_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if not args:
            await respond(event, "Usage: `.unload <module_name>`")
            return
        name = args[0]
        try:
            ok = uninstall_plugin(name)
            if ok:
                await respond(event, f"🗑️ **Unloaded module:** `{name}`")
            else:
                await respond(event, f"ℹ️ Module `{name}` is not currently loaded.")
        except Exception as exc:
            logger.exception("Unload module error")
            await respond(event, f"❌ **Failed to unload module:** `{exc}`")

    @command("reload", aliases=["reloadmod", "rl"], description="Hot-reload single module")
    async def reload_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if not args:
            await respond(event, "Usage: `.reload <module_name>`")
            return
        name = args[0]
        try:
            p_file = plugin_path(name)
            if not p_file.exists():
                module_loader.hot_reload(name)
            else:
                install_plugin_with_report(str(p_file), plugin_name=name)
            await respond(event, f"🔄 **Reloaded module:** `{name}`")
        except Exception as exc:
            logger.exception("Reload module error")
            await respond(event, f"❌ **Failed to reload module `{name}`:** `{exc}`")

    @command("info", description="Display module metadata and framework compatibility")
    async def info_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if getattr(event, "is_reply", False):
            get_reply = getattr(event, "get_reply_message", None)
            reply = None
            if callable(get_reply):
                try:
                    res = get_reply()
                    reply = (await res) if hasattr(res, "__await__") else res
                except Exception:
                    pass

            if reply and reply.media and getattr(reply.media, "document", None):
                temp_path = Path("downloads") / (getattr(reply.file, "name", None) or "inspect.py")
                temp_path.parent.mkdir(parents=True, exist_ok=True)

                dl = getattr(reply, "download_media", None)
                if callable(dl):
                    res = dl(file=temp_path)
                    if hasattr(res, "__await__"):
                        await res

                try:
                    code, _ = read_file_safe(temp_path)
                    report = AdapterRegistry.inspect_code(code, filename=temp_path.name)
                    await respond(event, report.summary())
                finally:
                    if temp_path.exists():
                        temp_path.unlink()
                return

        if args:
            name = args[0]
            try:
                p_file = plugin_path(name)
                if p_file.exists():
                    code, _ = read_file_safe(p_file)
                    report = AdapterRegistry.inspect_code(code, filename=p_file.name)
                    status_text = "Running" if name.lower() in [m.lower() for m in module_loader.loaded_modules] else "Stopped"
                    out = (
                        f"**{report.name}**\n\n"
                        f"• **Author:** `{report.author or 'Unknown'}`\n"
                        f"• **Framework:** `{report.framework}`\n"
                        f"• **Version:** `{report.version}`\n"
                        f"• **Commands:** " + (", ".join(f"`{c}`" for c in report.commands) if report.commands else "None") + "\n"
                        f"• **Status:** `{status_text}`"
                    )
                    await respond(event, out)
                    return
            except Exception:
                pass

        await respond(event, "Usage: `.info` (in reply to a `.py` file) or `.info <module_name>`")

    @command("check", description="Analyze module security and framework compatibility before loading")
    async def check_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if getattr(event, "is_reply", False):
            get_reply = getattr(event, "get_reply_message", None)
            reply = None
            if callable(get_reply):
                try:
                    res = get_reply()
                    reply = (await res) if hasattr(res, "__await__") else res
                except Exception:
                    pass

            if reply and reply.media and getattr(reply.media, "document", None):
                temp_path = Path("downloads") / (getattr(reply.file, "name", None) or "check.py")
                temp_path.parent.mkdir(parents=True, exist_ok=True)

                dl = getattr(reply, "download_media", None)
                if callable(dl):
                    res = dl(file=temp_path)
                    if hasattr(res, "__await__"):
                        await res

                try:
                    code, _ = read_file_safe(temp_path)
                    sec_report = SecurityScanner.scan(code, filename=temp_path.name)
                    report = AdapterRegistry.inspect_code(code, filename=temp_path.name)
                    await respond(event, f"{sec_report.summary()}\n\n{report.summary()}")
                finally:
                    if temp_path.exists():
                        temp_path.unlink()
                return

        if args:
            name = args[0]
            try:
                p_file = plugin_path(name)
                if p_file.exists():
                    code, _ = read_file_safe(p_file)
                    sec_report = SecurityScanner.scan(code, filename=p_file.name)
                    report = AdapterRegistry.inspect_code(code, filename=p_file.name)
                    await respond(event, f"{sec_report.summary()}\n\n{report.summary()}")
                    return
            except Exception:
                pass

        await respond(event, "Usage: `.check` (in reply to a `.py` file) or `.check <module_name>`")

    # Compatibility aliases
    plugins = modules_cmd
    loadmod = load_cmd
    unloadmod = unload_cmd
    reloadmod = reload_cmd
    install = load_cmd
    uninstall = unload_cmd
    reload = reload_cmd


class PluginManagerModule(ModuleManagerModule):
    """Backwards compatibility alias class"""
    pass
