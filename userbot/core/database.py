from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from userbot.core.config import settings


engine: AsyncEngine = create_async_engine(settings.database_url, future=True, echo=False)
async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def get_session() -> AsyncSession:
    async with async_session() as session:
        yield session


async def init_db() -> None:
    from userbot.database.models import Base

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


class SettingsService:
    _prefix_cache: str | None = None

    @classmethod
    async def get_prefix(cls) -> str:
        if cls._prefix_cache is None:
            val = await cls.get("command_prefix")
            cls._prefix_cache = val if val is not None else settings.command_prefix
        return cls._prefix_cache

    @classmethod
    async def set_prefix(cls, prefix: str) -> None:
        cls._prefix_cache = prefix
        await cls.set("command_prefix", prefix)

    @classmethod
    def clear_prefix_cache(cls) -> None:
        cls._prefix_cache = None

    @staticmethod
    async def get(key: str, default: str | None = None) -> str | None:
        from sqlalchemy import select
        from userbot.database.models import SettingsRecord

        async with async_session() as session:
            stmt = select(SettingsRecord).where(SettingsRecord.key == key)
            res = await session.execute(stmt)
            record = res.scalar_one_or_none()
            return record.value if record else default

    @staticmethod
    async def set(key: str, value: str) -> None:
        from sqlalchemy import select
        from userbot.database.models import SettingsRecord

        async with async_session() as session:
            try:
                stmt = select(SettingsRecord).where(SettingsRecord.key == key)
                res = await session.execute(stmt)
                record = res.scalar_one_or_none()
                if record:
                    record.value = value
                else:
                    record = SettingsRecord(key=key, value=value)
                    session.add(record)
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    @staticmethod
    async def delete(key: str) -> bool:
        from sqlalchemy import select
        from userbot.database.models import SettingsRecord

        async with async_session() as session:
            try:
                stmt = select(SettingsRecord).where(SettingsRecord.key == key)
                res = await session.execute(stmt)
                record = res.scalar_one_or_none()
                if record:
                    await session.delete(record)
                    await session.commit()
                    return True
                return False
            except Exception:
                await session.rollback()
                raise


    @classmethod
    async def get_chat(cls, chat_id: int, key: str, default: str | None = None) -> str | None:
        return await cls.get(f"chat_{chat_id}_{key}", default)

    @classmethod
    async def set_chat(cls, chat_id: int, key: str, value: str) -> None:
        await cls.set(f"chat_{chat_id}_{key}", value)

    @classmethod
    async def delete_chat(cls, chat_id: int, key: str) -> bool:
        return await cls.delete(f"chat_{chat_id}_{key}")

    @classmethod
    async def get_user(cls, user_id: int, key: str, default: str | None = None) -> str | None:
        return await cls.get(f"user_{user_id}_{key}", default)

    @classmethod
    async def set_user(cls, user_id: int, key: str, value: str) -> None:
        await cls.set(f"user_{user_id}_{key}", value)

    @classmethod
    async def delete_user(cls, user_id: int, key: str) -> bool:
        return await cls.delete(f"user_{user_id}_{key}")



