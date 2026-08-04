from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock
from telethon.errors import PhoneNumberInvalidError, SessionPasswordNeededError

from userbot.core.client import UserbotClient


@pytest.mark.asyncio
async def test_auth_flow_phone_sanitization_and_send_code_failure() -> None:
    client = MagicMock(spec=UserbotClient)
    client.connect = AsyncMock()
    client.is_user_authorized = AsyncMock(return_value=False)
    client.send_code_request = AsyncMock(side_effect=PhoneNumberInvalidError(request=None))

    phone_cb = MagicMock(return_value="1 234 567 890")
    code_cb = MagicMock(return_value="12345")

    with pytest.raises(PhoneNumberInvalidError):
        await UserbotClient.start_client(
            client,
            phone_callback=phone_cb,
            code_callback=code_cb,
        )

    # Verify phone was sanitized with leading '+'
    client.send_code_request.assert_called_once_with("+1234567890")

    # Verify code_callback was NOT called because send_code_request failed
    code_cb.assert_not_called()


@pytest.mark.asyncio
async def test_auth_flow_successful_login() -> None:
    client = MagicMock(spec=UserbotClient)
    client.connect = AsyncMock()
    client.is_user_authorized = AsyncMock(return_value=False)

    sent_code = MagicMock()
    sent_code.type = MagicMock()
    sent_code.type.__class__.__name__ = "SentCodeTypeApp"
    sent_code.phone_code_hash = "mock_hash_123"

    client.send_code_request = AsyncMock(return_value=sent_code)
    client.sign_in = AsyncMock()
    client.add_event_handler = MagicMock()

    phone_cb = MagicMock(return_value="+1234567890")
    code_cb = MagicMock(return_value="543-21")

    await UserbotClient.start_client(
        client,
        phone_callback=phone_cb,
        code_callback=code_cb,
    )

    client.send_code_request.assert_called_once_with("+1234567890")
    code_cb.assert_called_once()
    # Code '543-21' sanitized to '54321'
    client.sign_in.assert_called_once_with(phone="+1234567890", code="54321", phone_code_hash="mock_hash_123")


@pytest.mark.asyncio
async def test_auth_flow_2fa_password() -> None:
    client = MagicMock(spec=UserbotClient)
    client.connect = AsyncMock()
    client.is_user_authorized = AsyncMock(return_value=False)

    sent_code = MagicMock()
    sent_code.type = MagicMock()
    sent_code.type.__class__.__name__ = "SentCodeTypeApp"
    sent_code.phone_code_hash = "mock_hash_456"

    client.send_code_request = AsyncMock(return_value=sent_code)
    client.sign_in = AsyncMock(side_effect=[SessionPasswordNeededError(request=None), None])
    client.add_event_handler = MagicMock()

    phone_cb = MagicMock(return_value="+1999888777")
    code_cb = MagicMock(return_value="99999")
    password_cb = MagicMock(return_value="my_2fa_password")

    await UserbotClient.start_client(
        client,
        phone_callback=phone_cb,
        code_callback=code_cb,
        password_callback=password_cb,
    )

    assert client.sign_in.call_count == 2
    password_cb.assert_called_once()
    client.sign_in.assert_called_with(password="my_2fa_password")
