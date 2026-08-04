from __future__ import annotations

from telethon import TelegramClient
from telethon.sessions import StringSession

from userbot.core.config import settings
from userbot.core.logger import logger
from userbot.core.dispatcher import handle_event


from typing import Callable
from telethon import events
from telethon.errors import SessionPasswordNeededError


class UserbotClient(TelegramClient):
    def __init__(self) -> None:
        if not settings.tg_api_id or not settings.tg_api_hash:
            raise ValueError(
                "Missing Telegram API credentials (API_ID / API_HASH). "
                "Please configure them in '.env' or environment variables."
            )
        session_name = settings.session_dir + "/main.session"
        super().__init__(session_name, settings.tg_api_id, settings.tg_api_hash)

    async def start_client(
        self,
        phone_callback: Callable[[], str] | None = None,
        code_callback: Callable[[], str] | None = None,
        password_callback: Callable[[], str] | None = None,
    ) -> None:
        await self.connect()

        if not await self.is_user_authorized():
            logger.info("Session not authorized. Starting interactive Telegram login...")

            # 1. Obtain and sanitize phone number
            if phone_callback:
                phone_raw = phone_callback()
            else:
                phone_raw = input("👉 Enter your Telegram phone number (with country code, e.g. +1234567890): ").strip()

            phone = "".join(c for c in phone_raw if c.isdigit() or c == "+")
            if not phone.startswith("+"):
                phone = "+" + phone

            print(f"\n📱 Requesting login verification code for {phone} from Telegram...")

            # 2. Request code and inspect delivery target
            try:
                sent_code = await self.send_code_request(phone)
            except Exception as exc:
                print(f"\n❌ Telegram API Error sending code to {phone}: {exc}\n")
                logger.error("Failed to send login code to %s: %s", phone, exc)
                raise

            code_type_str = type(sent_code.type).__name__.lower()
            if "app" in code_type_str:
                print("\n📩 Verification code sent to your official Telegram app!")
                print("👉 Please check your active Telegram chat notifications from 'Telegram' (Service Notifications).\n")
            elif "sms" in code_type_str:
                print("\n📱 Verification code sent via SMS to your phone number!\n")
            elif "call" in code_type_str:
                print("\n📞 Verification code is being delivered via phone call!\n")
            else:
                print("\n✅ Verification code sent successfully! Please check your Telegram app or SMS.\n")

            # 3. Obtain verification code
            if code_callback:
                code = code_callback()
            else:
                code = input("👉 Enter the verification code you received: ").strip()

            code = "".join(c for c in code if c.isdigit())

            # 4. Sign in
            try:
                await self.sign_in(phone=phone, code=code, phone_code_hash=getattr(sent_code, "phone_code_hash", None))
            except SessionPasswordNeededError:
                print("\n🔐 Two-Step Verification (2FA) is enabled for this account.")
                if password_callback:
                    password = password_callback()
                else:
                    password = input("👉 Enter your 2FA password: ").strip()
                await self.sign_in(password=password)

        self.add_event_handler(handle_event, event=events.NewMessage)
        logger.info("Telegram client started successfully")



