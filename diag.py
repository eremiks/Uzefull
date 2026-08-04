import asyncio
from telethon import TelegramClient

API_ID = 4426637
API_HASH = "fad182be3de3ca8daccfaa8595d9978d"
PHONE = "+998934818363"

async def main():
    client = TelegramClient("diag_session", API_ID, API_HASH)
    await client.connect()

    print("Connected:", client.is_connected())

    try:
        result = await client.send_code_request(PHONE)
        print("SUCCESS")
        print(result)
    except Exception as e:
        print(type(e).__name__)
        print(e)

    await client.disconnect()

asyncio.run(main())