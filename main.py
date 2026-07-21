import asyncio
import os

from userbot.core.startup import run as run_userbot


def setup_event_loop() -> asyncio.AbstractEventLoop:
    if os.getenv("USE_UVLOOP", "0").lower() in {"1", "true", "yes"}:
        try:
            import uvloop  # type: ignore

            asyncio.set_event_loop_policy(uvloop.EventLoopPolicy())
        except ImportError:
            pass
    return asyncio.new_event_loop()


if __name__ == "__main__":
    loop = setup_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(run_userbot())
