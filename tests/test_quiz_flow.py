"""Test jarayonini Telegram'siz tekshirish: bot obyekti soxta (fake)."""
import asyncio
from itertools import count
from types import SimpleNamespace

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from bot.database.base import Base
from bot.database.models import User
from bot.database.session import _engine_args
from bot.handlers import quiz as quiz_handlers
from bot.services.progress import ProgressService
from bot.services.quiz_store import QuizStore


class FakeBot:
    def __init__(self):
        self.polls = []
        self.messages = []
        self._ids = count(1)

    async def send_poll(self, chat_id, question, options, correct_option_id, **kw):
        n = next(self._ids)
        self.polls.append(SimpleNamespace(question=question, options=options, correct=correct_option_id))
        return SimpleNamespace(message_id=n, poll=SimpleNamespace(id=f"poll{n}"))

    async def send_message(self, chat_id, text, **kw):
        self.messages.append(text)

    async def stop_poll(self, chat_id, message_id):
        pass


@pytest.fixture
async def stores(monkeypatch, tmp_path):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 't.db'}")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with maker() as s:
        s.add(User(id=7, full_name="Talaba"))
        await s.commit()
    progress, store = ProgressService(maker), QuizStore(maker)
    monkeypatch.setattr(quiz_handlers, "progress", progress)
    monkeypatch.setattr(quiz_handlers, "quiz_store", store)
    yield progress, store
    await engine.dispose()


def answer(poll_id: str, option: int, user_id: int = 7):
    return SimpleNamespace(poll_id=poll_id, user=SimpleNamespace(id=user_id), option_ids=[option])


async def test_full_quiz_counts_score_and_mistakes(stores):
    progress, store = stores
    bot = FakeBot()
    await quiz_handlers.begin_quiz(bot, 7, 7, "Sinov", [1, 2, 3])
    assert len(bot.polls) == 1

    # 1-savol toʻgʻri, 2-savol xato, 3-savol toʻgʻri
    for i, right in enumerate([True, False, True]):
        poll = bot.polls[i]
        chosen = poll.correct if right else (poll.correct + 1) % 4
        await quiz_handlers.on_poll_answer(answer(f"poll{i + 1}", chosen), bot)

    assert await store.get(7) is None  # test tugadi
    assert "2</b> / 3" in bot.messages[-2]
    assert await store.last_wrong(7) == [2]
    assert await progress.mistake_ids(7) == [2]
    summary = await progress.summary(7)
    assert summary.tests == 1 and summary.correct == 2


async def test_old_foreign_and_duplicate_answers_are_ignored(stores):
    _, store = stores
    bot = FakeBot()
    await quiz_handlers.begin_quiz(bot, 7, 7, "Sinov", [5, 6])
    await quiz_handlers.on_poll_answer(answer("poll1", 0, user_id=999), bot)
    await quiz_handlers.on_poll_answer(answer("poll-unknown", 0), bot)
    assert (await store.get(7)).position == 0

    # bir vaqtda kelgan ikkita bir xil javob — faqat bittasi hisoblanadi
    await asyncio.gather(
        quiz_handlers.on_poll_answer(answer("poll1", 0), bot),
        quiz_handlers.on_poll_answer(answer("poll1", 0), bot),
    )
    assert (await store.get(7)).position == 1
    assert len(bot.polls) == 2


async def test_stop_saves_partial_result(stores):
    progress, store = stores
    bot = FakeBot()
    await quiz_handlers.begin_quiz(bot, 7, 7, "Sinov", [10, 11, 12])
    await quiz_handlers.on_poll_answer(answer("poll1", bot.polls[0].correct), bot)
    msg = SimpleNamespace(from_user=SimpleNamespace(id=7), answer=None)
    await quiz_handlers.cmd_stop(msg, bot)
    assert await store.get(7) is None
    assert "Test toʻxtatildi" in bot.messages[-2]
    assert (await progress.summary(7)).answered == 1


async def test_correct_answer_removes_mistake(stores):
    progress, _ = stores
    await progress.record_answer(7, 10, False)
    await progress.record_answer(7, 10, False)
    await progress.record_answer(7, 11, False)
    assert await progress.mistake_ids(7) == [10, 11]  # koʻp xato qilingani birinchi
    await progress.record_answer(7, 10, True)
    assert await progress.mistake_ids(7) == [11]
    assert await progress.clear_mistakes(7) == 1


def test_postgres_url_is_adapted():
    url, kw = _engine_args("postgresql://u:p@ep-x.neon.tech/db?sslmode=require&channel_binding=require")
    assert url == "postgresql+asyncpg://u:p@ep-x.neon.tech/db"
    assert kw["connect_args"] == {"statement_cache_size": 0, "ssl": "require"}
