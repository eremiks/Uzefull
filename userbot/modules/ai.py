from __future__ import annotations

from telethon import events

from userbot.core.dispatcher import command, respond
from userbot.core.logger import logger
from userbot.core.security import PermissionLevel
from userbot.modules.base import BaseModule
from userbot.services.ai_service import AIService


class AIModule(BaseModule):
    name = "AI"
    version = "2.0"
    author = "Uzefull Team"
    description = "Artificial Intelligence queries, text generation, and summarization"

    def on_load(self) -> None:
        pass

    def on_unload(self) -> None:
        pass

    @command("ai", aliases=["ask", "gpt"], description="Query AI assistant", usage=".ai <prompt>", permission=PermissionLevel.OWNER)
    async def ai_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        prompt = " ".join(args).strip()
        if not prompt and event.is_reply:
            reply = await event.get_reply_message()
            if reply and reply.text:
                prompt = reply.text

        if not prompt:
            await respond(event, "Usage: `.ai <prompt>` (or reply to a message)")
            return

        # Immediate in-place edit to "Thinking..."
        await respond(event, "🤖 **Thinking...**")

        response_text = await AIService.ask(prompt)
        await respond(event, f"🤖 **AI Response:**\n\n{response_text}" if not response_text.startswith(("ℹ️", "❌", "⏱️")) else response_text)

    @command("summarize", description="Summarize text or replied message using AI", usage=".summarize [reply]", permission=PermissionLevel.OWNER)
    async def summarize_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        text_to_summarize = " ".join(args).strip()
        if not text_to_summarize and event.is_reply:
            reply = await event.get_reply_message()
            if reply and reply.text:
                text_to_summarize = reply.text

        if not text_to_summarize:
            await respond(event, "Usage: `.summarize` (in reply to a message) or `.summarize <text>`")
            return

        await respond(event, "🤖 **Summarizing...**")
        prompt = f"Please summarize the following text concisely:\n\n{text_to_summarize}"
        response_text = await AIService.ask(prompt)
        await respond(event, f"📝 **Summary:**\n\n{response_text}" if not response_text.startswith(("ℹ️", "❌", "⏱️")) else response_text)

    @command("aiconfig", aliases=["aistatus"], description="View or change AI provider settings", usage=".aiconfig", permission=PermissionLevel.OWNER)
    async def aiconfig_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        from userbot.modules.settings import SettingsModule
        s_mod = SettingsModule()
        await s_mod.settings_cmd(event, "ai", *args)

    @command("setai", aliases=["setkey"], description="Validate and save AI API key", usage=".setai <key>", permission=PermissionLevel.OWNER)
    async def setai_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if not args:
            await respond(event, "Usage: `.setai <api_key>`")
            return
        from userbot.modules.settings import SettingsModule
        s_mod = SettingsModule()
        await s_mod.settings_cmd(event, "ai_key", *args)

    @command("aiprovider", description="Switch active AI provider (openrouter/openai/gemini/groq/ollama/anthropic)", usage=".aiprovider <provider>", permission=PermissionLevel.OWNER)
    async def aiprovider_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        if not args:
            await respond(event, "Usage: `.aiprovider <openrouter|openai|gemini|groq|ollama|anthropic>`")
            return
        from userbot.modules.settings import SettingsModule
        s_mod = SettingsModule()
        await s_mod.settings_cmd(event, "ai_provider", *args)


