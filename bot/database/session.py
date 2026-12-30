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


# Eski bazaga qoʻshiladigan ustunlar. users.status DEFAULT 'approved': ruxsat tizimidan
# oldin kirgan foydalanuvchilar ishlashda davom etadi; yangilarga kod 'pending' yozadi.
_COLUMNS = {
    "users": {
        "status": "VARCHAR(16) NOT NULL DEFAULT 'approved'",
        "access_until": "TIMESTAMP{tz} NULL",
        "requested_at": "TIMESTAMP{tz} NULL",
        "last_seen_at": "TIMESTAMP{tz} NULL",
        "subject": "VARCHAR(32) NULL",
        "lang": "VARCHAR(4) NOT NULL DEFAULT 'uz'",
        "awaiting": "VARCHAR(64) NULL",
        "ai_day": "VARCHAR(10) NULL",
        "ai_count": "INTEGER NOT NULL DEFAULT 0",
    },
    "quiz_states": {
        "mode": "VARCHAR(16) NOT NULL DEFAULT 'normal'",
        "seconds": "INTEGER NOT NULL DEFAULT 0",
        "deadline": "TIMESTAMP{tz} NULL",
        "test_id": "INTEGER NULL",
        "skipped": "INTEGER NOT NULL DEFAULT 0",
    },
    "quiz_results": {
        "test_id": "INTEGER NULL",
        "mode": "VARCHAR(16) NOT NULL DEFAULT 'normal'",
    },
}


def _migrate(conn) -> None:
    from sqlalchemy import inspect, text

    insp = inspect(conn)
    pg = conn.dialect.name == "postgresql"
    tz = " WITH TIME ZONE" if pg else ""
    for table, cols in _COLUMNS.items():
        existing = {c["name"] for c in insp.get_columns(table)}
        for name, ddl in cols.items():
            if name not in existing:
                conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {ddl.format(tz=tz)}"))
    if pg:  # foydalanuvchi testlari savol kalitlari 32 bitga sigʻmaydi
        col = next(c for c in insp.get_columns("mistakes") if c["name"] == "question_id")
        if "BIGINT" not in str(col["type"]).upper():
            conn.execute(text("ALTER TABLE mistakes ALTER COLUMN question_id TYPE BIGINT"))


async def init_db(eng=None) -> None:
    from bot.database import models  # noqa: F401  (jadvallarni roʻyxatga olish uchun)

    async with (eng or engine).begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await conn.run_sync(_migrate)
