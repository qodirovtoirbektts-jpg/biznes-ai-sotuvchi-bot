from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from bot.config import settings
from bot.database.base import Base

engine = create_async_engine(settings.DATABASE_URL, echo=False)

async_session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def init_db() -> None:
    from bot.database import models  # noqa: F401  (jadvallarni roʻyxatga olish uchun)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
