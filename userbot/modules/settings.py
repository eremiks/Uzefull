from __future__ import annotations

from telethon import events

from userbot.core.database import SettingsService
from userbot.core.dispatcher import command
from userbot.core.security import PermissionLevel
from userbot.modules.base import BaseModule


from userbot.core.config import settings
from userbot.core.dispatcher import respond


class SettingsModule(BaseModule):
    name = "Settings"
    version = "1.0"
    author = "Uzefull Team"
    description = "Manage dynamic userbot settings, locale, and command prefix"

    def on_load(self) -> None:
        pass

    def on_unload(self) -> None:
        pass

    @command("settings", aliases=["setting", "config"], description="View or change userbot settings (e.g. .settings ai)", permission=PermissionLevel.OWNER)
    async def settings_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        from userbot.services.ai_service import AIService

        if not args:
            prefix = await SettingsService.get_prefix()
            await respond(
                event,
                f"⚙️ **Uzefull Settings**\n\n"
                f"• **Prefix:** `{prefix}`\n"
                f"• **Language / Locale:** `{settings.locale}`\n\n"
                f"💡 Usage:\n"
                f"`.settings ai`\n"
                f"`.settings language <en/uz/ru>`\n"
                f"`.setprefix <prefix>`\n"
            )
            return

        sub = args[0].lower()
        if sub in {"ai", "gpt"}:
            provider = await AIService.get_active_provider()
            model = await AIService.get_active_model(provider)
            key = await AIService.get_api_key(provider)
            masked_key = f"••••••••{key[-4:]}" if key and len(key) >= 4 else ("(Not set)" if provider != "ollama" else "(Local)")
            status = "✅ Configured" if key or provider == "ollama" else "⚠️ Missing API Key"

            await respond(
                event,
                f"🤖 **Uzefull AI Settings**\n\n"
                f"• **Provider:** `{provider}`\n"
                f"• **Model:** `{model}`\n"
                f"• **API Key:** `{masked_key}`\n"
                f"• **Status:** {status}\n\n"
                f"💡 Commands:\n"
                f"`.settings ai_provider <openrouter|openai|gemini|groq|ollama|anthropic>`\n"
                f"`.settings ai_key <your_api_key>`\n"
                f"`.settings ai_model <model_name>`\n"
            )
            return

        if sub in {"ai_key", "aikey"} and len(args) > 1:
            new_key = args[1].strip()
            provider = await AIService.get_active_provider()
            await respond(event, f"🔄 **Verifying API key for {provider}...**")

            is_valid, msg = await AIService.validate_key(provider, new_key)
            if is_valid:
                await SettingsService.set("ai_api_key", new_key)
                await respond(event, f"✅ **API Key Verified & Saved Successfully** for provider `{provider}`!")
            else:
                await respond(event, f"❌ **API Key Verification Failed ({provider}):** {msg}\nKey was not saved.")
            return

        if sub in {"ai_provider", "aiprovider", "provider"} and len(args) > 1:
            new_prov = args[1].lower().strip()
            allowed = {"openrouter", "openai", "gemini", "groq", "anthropic", "ollama"}
            if new_prov not in allowed:
                await respond(event, f"❌ Unsupported provider. Supported providers: {', '.join(f'`{p}`' for p in sorted(allowed))}")
                return
            await SettingsService.set("ai_provider", new_prov)
            await respond(event, f"✅ Active AI provider updated to `{new_prov}`!")
            return

        if sub in {"ai_model", "aimodel", "model"} and len(args) > 1:
            new_model = args[1].strip()
            await SettingsService.set("ai_model", new_model)
            await respond(event, f"✅ Active AI model updated to `{new_model}`!")
            return

        if sub in {"language", "lang", "locale"} and len(args) > 1:
            new_lang = args[1].lower()
            if new_lang not in {"en", "uz", "ru"}:
                await respond(event, "❌ Supported languages: `en`, `uz`, `ru`.")
                return
            settings.locale = new_lang
            await SettingsService.set("locale", new_lang)
            await respond(event, f"✅ Language updated to `{new_lang}`!")
            return

        await respond(event, f"ℹ️ Unknown setting key `{args[0]}`. Use `.settings` to view options.")


    @command("setprefix", aliases=["prefix"], description="Set or view command prefix", permission=PermissionLevel.OWNER)
    async def set_prefix_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if not args:
            current_prefix = await SettingsService.get_prefix()
            await respond(event, f"ℹ️ Current command prefix: `{current_prefix}`")
            return

        new_prefix = args[0].strip()
        if not new_prefix:
            await respond(event, "❌ Prefix cannot be empty.")
            return

        await SettingsService.set_prefix(new_prefix)
        await respond(event, f"✅ Command prefix updated to `{new_prefix}`")

    @command("setval", description="Set a custom DB setting key-value pair", permission=PermissionLevel.OWNER)
    async def set_val_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if len(args) < 2:
            await respond(event, "Usage: `.setval <key> <value>`")
            return
        key = args[0]
        value = " ".join(args[1:])
        await SettingsService.set(key, value)
        await respond(event, f"✅ Setting `{key}` updated.")

    @command("getval", description="Get a DB setting value by key", permission=PermissionLevel.OWNER)
    async def get_val_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if not args:
            await respond(event, "Usage: `.getval <key>`")
            return
        key = args[0]
        value = await SettingsService.get(key)
        if value is None:
            await respond(event, f"ℹ️ Key `{key}` is not set.")
        else:
            await respond(event, f"🔑 `{key}` = `{value}`")

