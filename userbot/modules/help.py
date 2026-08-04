from __future__ import annotations

from telethon import events

from userbot.core.dispatcher import command, registry, respond
from userbot.core.i18n import get_text
from userbot.core.loader import module_loader
from userbot.modules.base import BaseModule


class HelpModule(BaseModule):
    name = "Help"
    version = "2.0"
    author = "Uzefull Team"
    description = "Interactive module documentation and command reference"

    def on_load(self) -> None:
        pass

    def on_unload(self) -> None:
        pass

    @command("help", aliases=["h"], description="Display help info for modules or commands", usage=".help [module/command]")
    async def help_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if not args:
            await self._show_all_modules(event)
            return

        query = args[0].lower()

        # Check if query matches loaded module
        for mod_name, mod in module_loader.loaded_modules.items():
            if mod_name.lower() == query or mod.name.lower() == query:
                await self._show_module_help(event, mod)
                return

        # Check if query matches command name or alias
        metadata = registry.get_metadata(query)
        if metadata:
            await self._show_command_help(event, metadata)
            return

        await respond(event, get_text("module_not_found", query=query))

    async def _show_all_modules(self, event: events.NewMessage.Event) -> None:
        prefix = "."
        try:
            from userbot.core.database import SettingsService
            prefix = await SettingsService.get_prefix()
        except Exception:
            pass

        loaded = module_loader.loaded_modules
        total_modules = len(loaded)

        text = get_text("modules_header") + "\n\n"
        for name, mod in sorted(loaded.items()):
            canonical_cmds: list[str] = []
            for c in mod.commands:
                meta = registry.get_metadata(c)
                if meta:
                    if meta.name not in canonical_cmds:
                        canonical_cmds.append(meta.name)
                elif c not in canonical_cmds:
                    canonical_cmds.append(c)

            if canonical_cmds:
                cmds_str = ", ".join(canonical_cmds) + "."
            else:
                cmds_str = "No commands."
            text += f"• **{mod.name}** → {cmds_str}\n"

        text += f"\n────────────────\n📦 Total modules: {total_modules}\n\n"
        text += get_text("modules_footer", prefix=prefix)
        await respond(event, text)

    async def _show_module_help(self, event: events.NewMessage.Event, mod: BaseModule) -> None:
        text = f"📦 **{mod.name}**\n\n"
        text += f"**{get_text('author')}:** {mod.author}\n"
        text += f"**{get_text('version')}:** {mod.version}\n"
        text += f"**{get_text('description')}:** {mod.description}\n\n"

        canonical_cmds: list[str] = []
        for c in mod.commands:
            meta = registry.get_metadata(c)
            if meta:
                if meta.name not in canonical_cmds:
                    canonical_cmds.append(meta.name)
            elif c not in canonical_cmds:
                canonical_cmds.append(c)

        if not canonical_cmds:
            text += "*(No registered commands)*"
        else:
            text += f"**{get_text('commands')}:**\n"
            for cmd_name in canonical_cmds:
                meta = registry.get_metadata(cmd_name)
                desc = meta.description if meta else "No description"
                text += f"`{cmd_name}`\n{desc}\n\n"

        prefix = "."
        try:
            from userbot.core.database import SettingsService
            prefix = await SettingsService.get_prefix()
        except Exception:
            pass

        first_cmd = canonical_cmds[0] if canonical_cmds else mod.name.lower()
        text += f"**{get_text('examples')}:**\n`{prefix}{first_cmd}`"

        await respond(event, text)


    async def _show_command_help(self, event: events.NewMessage.Event, meta: any) -> None:
        aliases_str = ", ".join(f"`{a}`" for a in meta.aliases) if meta.aliases else "None"
        usage_str = meta.usage or f".{meta.name}"

        text = (
            f"⚡ **Command:** `{meta.name}`\n"
            f"📝 **Description:** {meta.description or 'N/A'}\n"
            f"📂 **Category:** `{meta.category}`\n"
            f"🔒 **Permission Level:** `{meta.permission.value}`\n"
            f"🔗 **Aliases:** {aliases_str}\n"
            f"💡 **Usage:** `{usage_str}`\n"
        )
        if meta.rate_limit:
            text += f"⏱️ **Cooldown:** `{meta.rate_limit}s`\n"

        await respond(event, text)

