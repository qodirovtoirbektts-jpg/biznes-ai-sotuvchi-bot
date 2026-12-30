from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from bot.config import settings
from bot.database.base import Base


def _engine_args(url: str) -> tuple[str, dict]:
    """Postgres manzilini asyncpg uchun moslaydi (Neon, Vercel Postgres va h.k.)."""
    if url.startswith(("postgres://", "postgresql://")):
        url = "postgresql+asyncpg://" + url.split("://", 1)[1]
    if url.startswith("postgresql+asyncpg://"):
        base, _, query = url.partition("?")
        params = dict(p.split("=", 1) for p in query.split("&") if "=" in p)
        ssl = params.pop("sslmode", None) or params.pop("ssl", None)
        params.pop("channel_binding", None)
        url = base + ("?" + "&".join(f"{k}={v}" for k, v in params.items()) if params else "")
        connect_args = {"statement_cache_size": 0}  # pgbouncer (pooler) bilan ham ishlashi uchun
        if ssl and ssl != "disable":
            connect_args["ssl"] = "require"
        # NullPool: serverless rejimida har bir soʻrov oʻz event loopʻida ishlaydi
        return url, {"poolclass": NullPool, "connect_args": connect_args}
    return url, {"poolclass": NullPool}


_url, _kwargs = _engine_args(settings.database_url)
engine = create_async_engine(_url, echo=False, **_kwargs)

async_session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def init_db() -> None:
    from bot.database import models  # noqa: F401  (jadvallarni roʻyxatga olish uchun)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
