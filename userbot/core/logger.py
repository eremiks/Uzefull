from __future__ import annotations

from loguru import logger

from userbot.core.config import settings


logger.remove()
logger.add(settings.log_file, rotation="10 MB", retention="10 days", level="INFO", enqueue=True, backtrace=True, diagnose=True)
logger.add(lambda msg: print(msg, end=""), level="DEBUG")
