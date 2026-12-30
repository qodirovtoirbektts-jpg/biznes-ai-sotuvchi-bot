"""Butun bot: soxta Telegram sessiyasi orqali haqiqiy update'lar dispatcher'dan oʻtadi."""
import itertools
from datetime import datetime, timezone

import pytest
from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.base import BaseSession
from aiogram.methods import (
    AnswerCallbackQuery, AnswerPreCheckoutQuery, DeleteMessage, EditMessageReplyMarkup, EditMessageText, GetMe,
    SendDocument, SendInvoice, SendMessage, SendPhoto, SendPoll, StopPoll,
)
from aiogram.types import Message, User as TgUser
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from bot.database.base import Base

ADMIN = 8484891708
_ids = itertools.count(100)
_DP = []


def dispatcher():
    if not _DP:
        from bot.app import create_dispatcher

        _DP.append(create_dispatcher())  # routerlar bir jarayonda faqat bir marta ulanadi
    return _DP[0]


class FakeSession(BaseSession):
    def __init__(self):
        super().__init__()
        self.calls = []

    async def close(self):
        pass

    async def stream_content(self, *a, **kw):  # pragma: no cover
        yield b""

    def _msg(self, chat_id, **extra):
        return Message.model_validate({
            "message_id": next(_ids), "date": datetime.now(timezone.utc),
            "chat": {"id": chat_id, "type": "private" if chat_id > 0 else "supergroup"}, **extra,
        })

    async def make_request(self, bot, method, timeout=None):
        self.calls.append(method)
        if isinstance(method, GetMe):
            return TgUser(id=1, is_bot=True, first_name="AI Quiz Bot", username="Ai_sotuvchii_bot")
        if isinstance(method, SendPoll):
            n = next(_ids)
            return self._msg(method.chat_id, poll={
                "id": f"p{n}", "question": "q", "options": [{"text": "a", "voter_count": 0}],
                "total_voter_count": 0, "is_closed": False, "is_anonymous": False, "type": "quiz",
                "allows_multiple_answers": False, "correct_option_id": method.correct_option_id,
            })
        if isinstance(method, (SendMessage, SendPhoto, SendDocument, SendInvoice)):
            return self._msg(method.chat_id, text=getattr(method, "text", None) or "x")
        if isinstance(method, (EditMessageText, EditMessageReplyMarkup)):
            return True
        if isinstance(method, (AnswerCallbackQuery, DeleteMessage, StopPoll, AnswerPreCheckoutQuery)):
            return True
        return True

    def texts(self):
        return [getattr(c, "text", None) or getattr(c, "caption", None) or getattr(c, "question", "")
                for c in self.calls]


@pytest.fixture
async def env(monkeypatch, tmp_path):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 's.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    import bot.services.access as acc
    import bot.services.groups as grp
    import bot.services.payments as pay
    import bot.services.progress as prog
    import bot.services.quiz_store as qs
    import bot.services.tests_repo as tr

    for mod, attr, cls in ((acc, "access", acc.AccessService), (grp, "group_store", grp.GroupStore),
                           (pay, "payments_repo", pay.PaymentsRepo), (prog, "progress", prog.ProgressService),
                           (qs, "quiz_store", qs.QuizStore), (tr, "tests_repo", tr.TestsRepo)):
        obj = cls(maker)
        monkeypatch.setattr(mod, attr, obj)
        import sys

        for name, m in list(sys.modules.items()):
            if name.startswith("bot.") and isinstance(getattr(m, attr, None), cls) and m is not mod:
                monkeypatch.setattr(m, attr, obj)
    from bot.config import settings

    monkeypatch.setattr(settings, "ADMIN_IDS", [ADMIN])
    session = FakeSession()
    bot = Bot("1:TEST", session=session, default=DefaultBotProperties(parse_mode="HTML"))
    yield dispatcher(), bot, session
    await engine.dispose()


def upd(**body):
    return {"update_id": next(_ids), **body}


def text_msg(uid, text, chat=None):
    return upd(message={"message_id": next(_ids), "date": 0, "text": text,
                        "chat": {"id": chat or uid, "type": "private" if (chat or uid) > 0 else "supergroup"},
                        "from": {"id": uid, "is_bot": False, "first_name": "Ali", "language_code": "uz"},
                        **({"entities": [{"type": "bot_command", "offset": 0, "length": len(text.split()[0])}]}
                           if text.startswith("/") else {})})


def cb(uid, data):
    return upd(callback_query={"id": str(next(_ids)), "chat_instance": "c", "data": data,
                               "from": {"id": uid, "is_bot": False, "first_name": "Ali"},
                               "message": {"message_id": 5, "date": 0, "chat": {"id": uid, "type": "private"},
                                           "text": "x"}})


async def feed(dp, bot, update):
    from aiogram.types import Update

    await dp.feed_update(bot, Update.model_validate(update, context={"bot": bot}))


async def test_new_user_waits_and_admin_flow(env):
    dp, bot, s = env
    await feed(dp, bot, text_msg(555, "/start"))
    joined = "\n".join(map(str, s.texts()))
    assert "ruxsat kerak" in joined
    assert any(getattr(c, "chat_id", None) == ADMIN for c in s.calls)  # adminga soʻrov ketdi
    s.calls.clear()
    await feed(dp, bot, text_msg(555, "📚 Tayyor fanlar"))
    assert "koʻrib chiqilmoqda" in "\n".join(map(str, s.texts()))


async def test_admin_full_journey(env):
    dp, bot, s = env
    await feed(dp, bot, text_msg(ADMIN, "/start"))
    assert "AI Quiz Bot" in "\n".join(map(str, s.texts()))

    # matndan test yaratish
    s.calls.clear()
    await feed(dp, bot, text_msg(ADMIN, "1. 2+2=?\nA) 3\n*B) 4\nC) 5\n\n2. Poytaxt?\nA) Toshkent*\nB) Xiva\n\n3. Javobsiz?\nA) x\nB) y"))
    card = "\n".join(map(str, s.texts()))
    assert "Test tayyor" in card and "javob yoʻq" in card
    from bot.services import tests_repo as tr_mod

    test = (await tr_mod.tests_repo.by_owner(ADMIN))[0]
    assert test.total == 3 and test.unanswered == 1

    # rejimlar → tasodifiy 2 ta → savol keladi
    s.calls.clear()
    await feed(dp, bot, cb(ADMIN, f"t:play:{test.id}:0:0"))
    await feed(dp, bot, cb(ADMIN, f"t:rnd:{test.id}:0:0"))
    polls = [c for c in s.calls if isinstance(c, SendPoll)]
    assert len(polls) == 1 and polls[0].open_period == 30

    # boʻlib yechish oraligʻini matn bilan kiritish
    await feed(dp, bot, cb(ADMIN, f"t:range:{test.id}:0:0"))
    s.calls.clear()
    await feed(dp, bot, text_msg(ADMIN, "1-2"))
    assert any(isinstance(c, SendPoll) for c in s.calls)

    # sozlash, nom, oflayn HTML, tuzatish fayli, statistika
    for data in (f"t:set:{test.id}:0:0", f"t:sec:{test.id}:60:0", f"t:shuf:{test.id}:0:0",
                 f"t:html:{test.id}:0:0", f"t:fix:{test.id}:0:0", f"t:stats:{test.id}:0:0"):
        await feed(dp, bot, cb(ADMIN, data))
    fresh = await tr_mod.tests_repo.get(test.id)
    assert fresh.seconds == 60 and fresh.shuffle is False
    assert sum(isinstance(c, SendDocument) for c in s.calls) == 2
    await feed(dp, bot, cb(ADMIN, f"t:ren:{test.id}:0:0"))
    await feed(dp, bot, text_msg(ADMIN, "Yangi nom"))
    assert (await tr_mod.tests_repo.get(test.id)).title == "Yangi nom"

    # katalog: avtomatik toʻldiriladi, boʻlim qoʻshish, testni joylash
    s.calls.clear()
    await feed(dp, bot, text_msg(ADMIN, "🏛 Universitet testlari"))
    assert "Universitet testlari" in "\n".join(map(str, s.texts()))
    await feed(dp, bot, cb(ADMIN, f"cat:add:0:{test.id}"))
    await feed(dp, bot, text_msg(ADMIN, "TATU"))
    nodes, _ = await tr_mod.tests_repo.children(None)
    tatu = next(n for n in nodes if n.title == "TATU")
    await feed(dp, bot, cb(ADMIN, f"cat:put:{tatu.id}:{test.id}"))
    assert (await tr_mod.tests_repo.get(test.id)).node_id == tatu.id

    # til, sozlamalar, obuna, natijalar, yordam, mening testlarim
    s.calls.clear()
    await feed(dp, bot, cb(ADMIN, "lang:ru"))
    await feed(dp, bot, text_msg(ADMIN, "⚙️ Настройки"))
    await feed(dp, bot, text_msg(ADMIN, "💎 Подписка"))
    await feed(dp, bot, cb(ADMIN, "pro:m:XTR"))
    await feed(dp, bot, text_msg(ADMIN, "📊 Мои результаты"))
    await feed(dp, bot, text_msg(ADMIN, "🗂 Мои тесты"))
    await feed(dp, bot, text_msg(ADMIN, "ℹ️ Помощь"))
    out = "\n".join(map(str, s.texts()))
    assert "Настройки" in out and "Подписка" in out and "Мои тесты" in out and "Как пользоваться" in out
    assert any(isinstance(c, SendInvoice) and c.currency == "XTR" for c in s.calls)

    # tayyor fanlar: imtihon rejimi 25 savol
    s.calls.clear()
    await feed(dp, bot, cb(ADMIN, "cnt:exam:25"))
    poll = next(c for c in s.calls if isinstance(c, SendPoll))
    assert poll.open_period == 600 and "[1/25]" in poll.question
    from bot.services import quiz_store as qs_mod

    st = await qs_mod.quiz_store.get(ADMIN)
    await feed(dp, bot, upd(poll_answer={"poll_id": st.poll_id, "option_ids": [st.poll_correct],
                                         "user": {"id": ADMIN, "is_bot": False, "first_name": "Ali"}}))
    await feed(dp, bot, text_msg(ADMIN, "⛔ Остановить тест"))
    assert "Экзамен завершён" in "\n".join(map(str, s.texts()))


async def test_payment_grants_access(env):
    dp, bot, s = env
    from bot.services import access as acc_mod
    from bot.services import payments

    await feed(dp, bot, text_msg(777, "/start"))
    payload = payments.payload(payments.PLANS["w"], "XTR", 777)
    await feed(dp, bot, upd(pre_checkout_query={"id": "pc", "currency": "XTR", "total_amount": 50,
                                                 "invoice_payload": payload,
                                                 "from": {"id": 777, "is_bot": False, "first_name": "Ali"}}))
    pre = next(c for c in s.calls if isinstance(c, AnswerPreCheckoutQuery))
    assert pre.ok is True
    paid = text_msg(777, "x")
    del paid["message"]["text"]
    paid["message"]["successful_payment"] = {"currency": "XTR", "total_amount": 50, "invoice_payload": payload,
                                             "telegram_payment_charge_id": "ch1", "provider_payment_charge_id": "p1"}
    await feed(dp, bot, paid)
    await feed(dp, bot, paid)  # takroriy xabar — ikki marta qoʻshilmaydi
    user = await acc_mod.access.get(777)
    assert user.has_access() and user.access_until is not None
    from bot.database.models import aware

    days = (aware(user.access_until) - datetime.now(timezone.utc)).days
    assert 6 <= days <= 7


async def test_group_quiz_from_command(env):
    dp, bot, s = env
    from bot.services import groups as g_mod
    from bot.services import tests_repo as tr_mod

    test = await tr_mod.tests_repo.create(None, "Fizika", [{"q": f"S{i}", "o": ["a", "b"], "a": 1} for i in range(4)])
    await feed(dp, bot, text_msg(ADMIN, f"/quiz {test.id}", chat=-1001))
    assert "Fizika" in "\n".join(map(str, s.texts()))
    s.calls.clear()
    q = cb(ADMIN, "g:go:2")
    q["callback_query"]["message"]["chat"] = {"id": -1001, "type": "supergroup"}
    await feed(dp, bot, q)
    poll = next(c for c in s.calls if isinstance(c, SendPoll))
    assert poll.open_period == 30
    game = await g_mod.group_store.get(-1001)
    assert game.started and game.total == 2
    # roʻyxatdan oʻtmagan qatnashchi javobi ham qabul qilinadi
    await feed(dp, bot, upd(poll_answer={"poll_id": game.poll_id, "option_ids": [game.poll_correct],
                                         "user": {"id": 999, "is_bot": False, "first_name": "Mehmon"}}))
    game = await g_mod.group_store.get(-1001)
    assert game.scores["999"][1] == 1
