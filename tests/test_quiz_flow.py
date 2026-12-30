"""Test jarayonini Telegram'siz tekshirish: bot obyekti soxta (fake)."""
from itertools import count
from types import SimpleNamespace

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from bot.database.base import Base
from bot.database.models import User
from bot.handlers import quiz as quiz_handlers
from bot.quiz.engine import quiz_manager
from bot.services.progress import ProgressService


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
async def service(monkeypatch):
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with maker() as s:
        s.add(User(id=7, full_name="Talaba"))
        await s.commit()
    svc = ProgressService(maker)
    monkeypatch.setattr(quiz_handlers, "progress", svc)
    yield svc
    await engine.dispose()


def answer(poll_id: str, option: int):
    return SimpleNamespace(poll_id=poll_id, user=SimpleNamespace(id=7), option_ids=[option])


async def test_full_quiz_counts_score_and_mistakes(service):
    bot = FakeBot()
    await quiz_handlers.begin_quiz(bot, 7, 7, "Sinov", [1, 2, 3])
    assert len(bot.polls) == 1

    # 1-savol toʻgʻri, 2-savol xato, 3-savol toʻgʻri
    for i, right in enumerate([True, False, True]):
        poll = bot.polls[i]
        chosen = poll.correct if right else (poll.correct + 1) % 4
        await quiz_handlers.on_poll_answer(answer(f"poll{i + 1}", chosen), bot)

    assert quiz_manager.get(7) is None  # test tugadi
    assert "2</b> / 3" in bot.messages[-2]
    assert quiz_manager.last_wrong[7] == [2]
    assert await service.mistake_ids(7) == [2]
    summary = await service.summary(7)
    assert summary.tests == 1 and summary.correct == 2


async def test_old_or_foreign_answers_are_ignored(service):
    bot = FakeBot()
    await quiz_handlers.begin_quiz(bot, 7, 7, "Sinov", [5, 6])
    stranger = SimpleNamespace(poll_id="poll1", user=SimpleNamespace(id=999), option_ids=[0])
    await quiz_handlers.on_poll_answer(stranger, bot)
    await quiz_handlers.on_poll_answer(answer("poll-unknown", 0), bot)
    assert quiz_manager.get(7).index == 0

    await quiz_handlers.on_poll_answer(answer("poll1", 0), bot)
    await quiz_handlers.on_poll_answer(answer("poll1", 0), bot)  # takroriy javob hisoblanmaydi
    assert quiz_manager.get(7).index == 1
    quiz_manager.stop(7)


async def test_correct_answer_removes_mistake(service):
    await service.record_answer(7, 10, False)
    await service.record_answer(7, 10, False)
    await service.record_answer(7, 11, False)
    assert await service.mistake_ids(7) == [10, 11]  # koʻp xato qilingani birinchi
    await service.record_answer(7, 10, True)
    assert await service.mistake_ids(7) == [11]
    assert await service.clear_mistakes(7) == 1
