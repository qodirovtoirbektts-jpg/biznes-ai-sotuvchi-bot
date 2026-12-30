"""Ruxsat tizimi: yangi odam kutadi, admin tasdiqlaydi, chiqarib tashlaydi, muddat tugaydi."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from aiogram.types import Chat, Message, User as TgUser
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from bot.config import settings
from bot.database.base import Base
from bot.database.models import QuizState, User
from bot.database.session import init_db
from bot.handlers import admin as admin_handlers
from bot.keyboards.menu import AdminCb
from bot.middlewares import user_middleware
from bot.quiz.bank import Catalog, Question, QuestionBank
from bot.services import access as access_mod
from bot.services import media

ADMIN = 100
STUDENT = 7


class FakeBot:
    def __init__(self):
        self.sent = []  # (chat_id, text)

    async def send_message(self, chat_id, text, **kw):
        self.sent.append((chat_id, text))

    async def send_photo(self, chat_id, photo, caption=None, **kw):
        self.sent.append((chat_id, caption))
        return SimpleNamespace(photo=None)

    async def __call__(self, method, request_timeout=None):  # message.answer(...) shu yerga keladi
        self.sent.append((method.chat_id, method.text))

    def to(self, chat_id):
        return [t for c, t in self.sent if c == chat_id]


def msg(user_id: int, text_: str, bot) -> Message:
    m = Message(
        message_id=1,
        date=datetime.now(timezone.utc),
        chat=Chat(id=user_id, type="private"),
        from_user=TgUser(id=user_id, is_bot=False, first_name="Ali", username="ali"),
        text=text_,
    )
    return m.as_(bot)


@pytest.fixture
async def svc(monkeypatch, tmp_path):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'a.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    service = access_mod.AccessService(maker)
    monkeypatch.setattr(user_middleware, "access", service)
    monkeypatch.setattr(admin_handlers, "access", service)
    monkeypatch.setattr(settings, "ADMIN_IDS", [ADMIN])
    monkeypatch.setattr(media, "BANNER", tmp_path / "yoq.jpg")  # rasm oʻrniga oddiy matn
    yield service, maker
    await engine.dispose()


async def run_mw(bot, user_id: int, text_: str = "/start"):
    """Middleware'dan oʻtkazadi; handler chaqirilsa True."""
    called = []

    async def handler(event, data):
        called.append(data["db_user"].id)

    m = msg(user_id, text_, bot)
    await user_middleware.UserMiddleware()(handler, m, {"event_from_user": m.from_user, "bot": bot})
    return bool(called)


async def test_new_user_waits_and_admin_gets_one_request(svc):
    service, _ = svc
    bot = FakeBot()
    assert not await run_mw(bot, STUDENT)
    assert (await service.get(STUDENT)).status == "pending"
    assert "yuborildi" in bot.to(STUDENT)[-1]
    assert len(bot.to(ADMIN)) == 1 and "ruxsat soʻramoqda" in bot.to(ADMIN)[0]

    # yana yozsa — kutish xabari, adminga takror soʻrov ketmaydi
    assert not await run_mw(bot, STUDENT, "salom")
    assert "koʻrib chiqilmoqda" in bot.to(STUDENT)[-1]
    assert len(bot.to(ADMIN)) == 1


async def test_admin_always_passes(svc):
    assert await run_mw(FakeBot(), ADMIN)


async def test_approve_kick_and_reapprove_via_admin_buttons(svc):
    service, maker = svc
    bot = FakeBot()
    await run_mw(bot, STUDENT)

    edits = []

    async def press(action, **kw):
        call = SimpleNamespace(
            from_user=SimpleNamespace(id=ADMIN),
            message=SimpleNamespace(edit_text=lambda t, **k: _rec(edits, t)),
            answer=lambda *a, **k: _noop(),
        )
        packed = AdminCb(action=action, uid=STUDENT, **kw).pack()  # Telegram orqali borib-kelgandek
        await admin_handlers.on_admin(call, AdminCb.unpack(packed), bot)

    await press("ok")
    assert (await service.get(STUDENT)).has_access()
    assert "ruxsat berildi" in bot.to(STUDENT)[-1].lower()
    assert await run_mw(bot, STUDENT, "Test boshlash")

    # chiqarib tashlash ketayotgan testni ham oʻchiradi
    async with maker() as s:
        s.add(QuizState(user_id=STUDENT, chat_id=STUDENT, title="t", question_ids=[1], wrong_ids=[]))
        await s.commit()
    await press("kickq")
    assert "chiqarib tashlansinmi" in edits[-1]
    await press("kick")
    assert (await service.get(STUDENT)).status == "blocked"
    assert "chiqarildingiz" in bot.to(STUDENT)[-1]
    async with maker() as s:
        assert await s.get(QuizState, STUDENT) is None
    assert not await run_mw(bot, STUDENT)
    assert "ruxsati berilmagan" in bot.to(STUDENT)[-1]

    await press("ok", days=30)
    user = await service.get(STUDENT)
    assert user.has_access() and user.access_until is not None


async def test_admin_cannot_kick_self(svc):
    service, _ = svc
    await run_mw(FakeBot(), ADMIN)
    alerts = []
    call = SimpleNamespace(
        from_user=SimpleNamespace(id=ADMIN), message=None,
        answer=lambda *a, **k: _rec(alerts, a[0] if a else ""),
    )
    await admin_handlers.on_admin(call, AdminCb(action="kick", uid=ADMIN), FakeBot())
    assert (await service.get(ADMIN)).status == "approved"
    assert alerts and "Oʻzingizga" in alerts[0]


async def test_expired_access_goes_back_to_waiting_list(svc):
    service, maker = svc
    bot = FakeBot()
    await run_mw(bot, STUDENT)
    await service.approve(STUDENT, days=30)
    async with maker() as s:
        u = await s.get(User, STUDENT)
        u.access_until = datetime.now(timezone.utc) - timedelta(days=1)
        u.requested_at = datetime.now(timezone.utc) - timedelta(days=2)
        await s.commit()
    assert not await run_mw(bot, STUDENT, "Test boshlash")
    assert "muddatingiz tugadi" in bot.to(STUDENT)[-1]
    assert "Muddati tugadi" in bot.to(ADMIN)[-1]
    rows, total = await service.list_users("pending")
    assert total == 1 and rows[0].user.id == STUDENT
    assert (await service.counts())["expired"] == 1

    # uzaytirish bugundan hisoblanadi
    user = await service.approve(STUDENT, days=30)
    assert user.access_until > datetime.now(timezone.utc) + timedelta(days=29)


async def test_lists_and_search(svc):
    service, _ = svc
    bot = FakeBot()
    for uid in (1, 2, 3):
        await run_mw(bot, uid)
    await service.approve(1)
    await service.block(3)
    assert [r.user.id for r in (await service.list_users("approved"))[0]] == [1]
    assert [r.user.id for r in (await service.list_users("pending"))[0]] == [2]
    assert [r.user.id for r in (await service.list_users("blocked"))[0]] == [3]
    assert (await service.find("@ALI")) is not None
    assert (await service.find("2")).id == 2


async def test_migration_keeps_old_users_approved(tmp_path):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'old.db'}")
    async with engine.begin() as conn:
        await conn.execute(text(
            "CREATE TABLE users (id BIGINT PRIMARY KEY, username VARCHAR(64), full_name VARCHAR(255), "
            "is_admin BOOLEAN, last_wrong JSON, created_at TIMESTAMP)"
        ))
        await conn.execute(text("INSERT INTO users VALUES (5, 'eski', 'Eski', 0, '[]', '2026-12-30 04:00:00')"))
    await init_db(engine)
    await init_db(engine)  # ikkinchi marta ham xatosiz
    maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    service = access_mod.AccessService(maker)
    assert (await service.get(5)).has_access()
    new, created = await service.register(6, None, "Yangi", False)
    assert created and new.status == "pending"
    await engine.dispose()


def test_catalog_rejects_duplicate_ids():
    q = Question(1, "T", 1, "?", ("a", "b", "c", "d"), 0)
    with pytest.raises(ValueError):
        Catalog([QuestionBank([q], "a", "A"), QuestionBank([q], "b", "B")])
    cat = Catalog([QuestionBank([q], "a", "A")])
    assert not cat.multi and cat.question(1) is q and cat.bank("yoq").slug == "a"


async def _noop():
    return None


async def _rec(store, value):
    store.append(value)
