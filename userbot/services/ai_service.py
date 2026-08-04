from __future__ import annotations

import os
import aiohttp
from typing import Any

from userbot.core.config import settings
from userbot.core.database import SettingsService
from userbot.core.logger import logger

DEFAULT_MODELS: dict[str, str] = {
    "openrouter": "openai/gpt-4o-mini",
    "openai": "gpt-4o-mini",
    "gemini": "gemini-1.5-flash",
    "groq": "llama-3.1-8b-instant",
    "anthropic": "claude-3-haiku-20240307",
    "ollama": "llama3",
}

PROVIDER_ENDPOINTS: dict[str, str] = {
    "openrouter": "https://openrouter.ai/api/v1/chat/completions",
    "openai": "https://api.openai.com/v1/chat/completions",
    "gemini": "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
    "groq": "https://api.groq.com/openai/v1/chat/completions",
    "anthropic": "https://api.anthropic.com/v1/messages",
    "ollama": "http://localhost:11434/v1/chat/completions",
}


class AIService:
    @classmethod
    async def get_active_provider(cls) -> str:
        prov = await SettingsService.get("ai_provider") or os.getenv("AI_PROVIDER") or "openrouter"
        return prov.lower().strip()

    @classmethod
    async def get_active_model(cls, provider: str) -> str:
        db_model = await SettingsService.get("ai_model") or os.getenv("AI_MODEL")
        if db_model:
            return db_model.strip()
        return DEFAULT_MODELS.get(provider.lower(), "gpt-4o-mini")

    @classmethod
    async def get_api_key(cls, provider: str) -> str | None:
        # Priority: 1. User DB setting -> 2. Environment Variable -> 3. Fallback
        key = await SettingsService.get("ai_api_key")
        if key and key.strip():
            return key.strip()

        env_map = {
            "openrouter": ["OPENROUTER_API_KEY", "AI_API_KEY"],
            "openai": ["OPENAI_API_KEY", "AI_API_KEY"],
            "gemini": ["GEMINI_API_KEY", "GEMINI_KEY", "AI_API_KEY"],
            "groq": ["GROQ_API_KEY", "AI_API_KEY"],
            "anthropic": ["ANTHROPIC_API_KEY", "AI_API_KEY"],
        }
        for env_var in env_map.get(provider.lower(), ["AI_API_KEY"]):
            val = os.getenv(env_var)
            if val and val.strip():
                return val.strip()

        return None

    @classmethod
    async def validate_key(cls, provider: str, api_key: str) -> tuple[bool, str]:
        provider = provider.lower().strip()
        endpoint = PROVIDER_ENDPOINTS.get(provider, PROVIDER_ENDPOINTS["openrouter"])
        model = DEFAULT_MODELS.get(provider, "gpt-4o-mini")

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        payload: dict[str, Any] = {
            "model": model,
            "messages": [{"role": "user", "content": "hi"}],
            "max_tokens": 5,
        }

        if provider == "anthropic":
            headers = {
                "x-api-key": api_key,
                "anthropic-version": "2023-06-01",
                "Content-Type": "application/json",
            }
            payload = {
                "model": model,
                "messages": [{"role": "user", "content": "hi"}],
                "max_tokens": 5,
            }
        elif provider == "gemini":
            headers = {
                "x-goog-api-key": api_key,
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            }


        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(endpoint, headers=headers, json=payload, timeout=10) as resp:
                    if resp.status == 200:
                        return True, "API key verified successfully!"
                    elif resp.status in {401, 403}:
                        return False, "Invalid API key or unauthorized."
                    elif resp.status == 429:
                        return False, "Rate limit exceeded during verification."
                    else:
                        text = await resp.text()
                        logger.warning("Key validation received HTTP %d: %s", resp.status, text[:200])
                        return False, f"Provider returned HTTP {resp.status}."
        except Exception as exc:
            logger.exception("Validation request failed for provider %s: %s", provider, exc)
            return False, f"Connection failed: {exc}"

    @classmethod
    async def ask(
        cls,
        prompt: str,
        system_prompt: str | None = None,
        provider_override: str | None = None,
        model_override: str | None = None,
    ) -> str:
        provider = (provider_override or await cls.get_active_provider()).lower()
        model = model_override or await cls.get_active_model(provider)
        api_key = await cls.get_api_key(provider)

        if not api_key and provider != "ollama":
            return (
                "ℹ️ **AI API Key Not Configured**\n\n"
                f"Active Provider: `{provider}`\n\n"
                "Please configure an API key using:\n"
                "`.settings ai_key <your_api_key>`\n"
                "or switch provider:\n"
                "`.settings ai_provider <openrouter|openai|gemini|groq|ollama>`"
            )

        endpoint = PROVIDER_ENDPOINTS.get(provider, PROVIDER_ENDPOINTS["openrouter"])

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        headers = {
            "Authorization": f"Bearer {api_key or ''}",
            "Content-Type": "application/json",
        }
        if provider == "openrouter":
            headers["HTTP-Referer"] = "https://github.com/eremiks/Uzefull"
            headers["X-Title"] = "Uzefull Userbot"

        payload: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "max_tokens": 1500,
        }

        if provider == "anthropic":
            headers = {
                "x-api-key": api_key or "",
                "anthropic-version": "2023-06-01",
                "Content-Type": "application/json",
            }
            payload = {
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 1500,
            }
            if system_prompt:
                payload["system"] = system_prompt
        elif provider == "gemini":
            headers = {
                "x-goog-api-key": api_key or "",
                "Authorization": f"Bearer {api_key or ''}",
                "Content-Type": "application/json",
            }


        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(endpoint, headers=headers, json=payload, timeout=45) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        if provider == "anthropic":
                            return data["content"][0]["text"].strip()
                        return data["choices"][0]["message"]["content"].strip()
                    elif resp.status in {401, 403}:
                        return "❌ **Invalid API key.** Please check your key using `.settings ai_key <key>`."
                    elif resp.status == 429:
                        return "⏱️ **Rate limit exceeded.** Please wait a moment before trying again."
                    else:
                        logger.error("AI provider %s returned HTTP %d", provider, resp.status)
                        return f"❌ **AI Service Error ({provider}):** Provider returned HTTP {resp.status}."
        except TimeoutError:
            return "⏱️ **AI Request Timed Out.** Please try again later."
        except Exception as exc:
            logger.exception("AI request exception for provider %s: %s", provider, exc)
            return f"❌ **AI Error:** {type(exc).__name__} occurred."
