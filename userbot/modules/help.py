from __future__ import annotations

from telethon import events

from userbot.core.dispatcher import command, registry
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

        await event.reply(f"❌ No module or command found matching `{query}`.")

    async def _show_all_modules(self, event: events.NewMessage.Event) -> None:
        prefix = "."
        try:
            from userbot.core.database import SettingsService
            prefix = await SettingsService.get_prefix()
        except Exception:
            pass

        text = "📖 **Uzefull Userbot - Loaded Modules**\n\n"
        for name, mod in sorted(module_loader.loaded_modules.items()):
            cmd_count = len(mod.commands)
            text += f"• **{mod.name}** (`v{mod.version}`) — {mod.description} *({cmd_count} cmds)*\n"

        text += f"\n💡 *Type `{prefix}help <module>` or `{prefix}help <command>` for detailed info.*"
        await event.reply(text)

    async def _show_module_help(self, event: events.NewMessage.Event, mod: BaseModule) -> None:
        text = f"📦 **Module:** `{mod.name}` (`v{mod.version}`)\n"
        text += f"👤 **Author:** {mod.author}\n"
        text += f"📝 **Description:** {mod.description}\n\n"

        if not mod.commands:
            text += "*(No registered commands)*"
        else:
            text += "⚙️ **Commands:**\n"
            for cmd_name in mod.commands:
                meta = registry.get_metadata(cmd_name)
                desc = meta.description if meta else "No description"
                text += f"• `{cmd_name}` — {desc}\n"

        await event.reply(text)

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

        await event.reply(text)
