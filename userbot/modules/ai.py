from __future__ import annotations

import os
import aiohttp
from telethon import events

from userbot.core.database import SettingsService
from userbot.core.dispatcher import command
from userbot.core.logger import logger
from userbot.core.security import PermissionLevel
from userbot.modules.base import BaseModule


class AIModule(BaseModule):
    name = "AI"
    version = "1.0"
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
            await event.reply("Usage: `.ai <prompt>` (or reply to a message)")
            return

        status_msg = await event.reply("🤖 **AI is thinking...**")

        api_key = await SettingsService.get("ai_api_key") or os.getenv("OPENAI_API_KEY")
        if not api_key:
            await status_msg.edit(
                "ℹ️ **AI API Key Not Set**\n"
                "Please configure an API key using:\n"
                "`.setval ai_api_key <your_api_key>`"
            )
            return

        api_url = await SettingsService.get("ai_api_url", default="https://api.openai.com/v1/chat/completions")

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": "gpt-3.5-turbo",
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 1000,
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(api_url, headers=headers, json=payload, timeout=30) as resp:
                    if resp.status != 200:
                        err_data = await resp.text()
                        await status_msg.edit(f"❌ **AI API Error ({resp.status}):** `{err_data[:200]}`")
                        return
                    data = await resp.json()
                    answer = data["choices"][0]["message"]["content"].strip()
                    await status_msg.edit(f"🤖 **AI Response:**\n\n{answer}")
        except Exception as exc:
            logger.exception("AI query error: %s", exc)
            await status_msg.edit(f"❌ **AI Error:** `{exc}`")

    @command("summarize", description="Summarize text or replied message using AI", usage=".summarize [reply]", permission=PermissionLevel.OWNER)
    async def summarize_cmd(self, event: events.NewMessage.Event, *args: str) -> None:
        text_to_summarize = " ".join(args).strip()
        if not text_to_summarize and event.is_reply:
            reply = await event.get_reply_message()
            if reply and reply.text:
                text_to_summarize = reply.text

        if not text_to_summarize:
            await event.reply("Usage: `.summarize` (in reply to a message) or `.summarize <text>`")
            return

        prompt = f"Please summarize the following text concisely:\n\n{text_to_summarize}"
        await self.ai_cmd(event, prompt)
