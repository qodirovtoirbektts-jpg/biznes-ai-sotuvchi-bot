"""Test jarayonini Telegram'siz tekshirish: bot obyekti soxta (fake)."""
import asyncio
from itertools import count
from types import SimpleNamespace

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from bot.database.base import Base
from bot.database.models import User
from bot.database.session import _engine_args
from bot.handlers import group as group_handlers
from bot.handlers import quiz as quiz_handlers
from bot.services.groups import GroupStore
from bot.services.progress import ProgressService
from bot.services.quiz_store import QuizStore
from bot.services.tests_repo import TestsRepo as Repo


class FakeBot:
    def __init__(self):
        self.polls = []
        self.messages = []
        self._ids = count(1)

    async def send_poll(self, chat_id, question, options, correct_option_id, **kw):
        n = next(self._ids)
        self.polls.append(SimpleNamespace(question=question, options=options, correct=correct_option_id, kw=kw))
        return SimpleNamespace(message_id=n, poll=SimpleNamespace(id=f"poll{n}"))

    async def send_message(self, chat_id, text, **kw):
        self.messages.append(text)

    async def send_photo(self, chat_id, photo, caption=None, **kw):
        self.messages.append(caption or "[photo]")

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
    repo, groups = Repo(maker), GroupStore(maker)
    monkeypatch.setattr(quiz_handlers, "progress", progress)
    monkeypatch.setattr(quiz_handlers, "quiz_store", store)
    monkeypatch.setattr(quiz_handlers, "tests_repo", repo)
    monkeypatch.setattr(group_handlers, "progress", progress)
    monkeypatch.setattr(group_handlers, "group_store", groups)
    monkeypatch.setattr(group_handlers, "tests_repo", repo)
    yield progress, store
    await engine.dispose()


def answer(poll_id: str, option: int, user_id: int = 7, name: str = "Talaba"):
    return SimpleNamespace(poll_id=poll_id, user=SimpleNamespace(id=user_id, full_name=name, username=None,
                                                                   language_code="uz"), option_ids=[option])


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
    await quiz_handlers.cmd_stop(msg, bot, User(id=7, lang="uz"))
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


def closed(poll_id: str):
    return SimpleNamespace(id=poll_id, is_closed=True)


async def test_timer_expiry_skips_question(stores, monkeypatch):
    progress, store = stores

    async def no_user(uid):
        return None

    monkeypatch.setattr(quiz_handlers.access, "get", no_user)
    bot = FakeBot()
    await quiz_handlers.begin_quiz(bot, 7, 7, "Taymer", [1, 2], seconds=20)
    assert bot.polls[0].kw["open_period"] == 20
    await quiz_handlers.on_poll_update(closed("poll1"), bot)  # vaqt tugadi
    assert (await store.get(7)).skipped == 1 and len(bot.polls) == 2
    await quiz_handlers.on_poll_update(closed("poll1"), bot)  # takroriy yopilish — eʼtiborsiz
    assert len(bot.polls) == 2
    await quiz_handlers.on_poll_answer(answer("poll2", bot.polls[1].correct), bot)
    assert await store.get(7) is None
    assert any("javobsiz qolgan: 1" in m for m in bot.messages)
    assert await store.last_wrong(7) == [1]


async def test_exam_ends_when_time_is_up(stores):
    from datetime import timedelta

    progress, store = stores
    bot = FakeBot()
    await quiz_handlers.begin_quiz(bot, 7, 7, "Imtihon", [1, 2, 3, 4], mode="exam", minutes=30)
    assert bot.polls[0].kw["open_period"] == 600
    s = await store.get(7)
    async with store._maker() as ses:
        st = await ses.get(type(s), 7)
        st.deadline = quiz_handlers.utc_now() - timedelta(seconds=1)
        await ses.commit()
    await quiz_handlers.on_poll_answer(answer("poll1", bot.polls[0].correct), bot)
    assert await store.get(7) is None
    assert any("Vaqt tugadi" in m for m in bot.messages)
    result = next(m for m in bot.messages if "Imtihon yakunlandi" in m)
    assert "1</b> / 4" in result  # baho umumiy savollar soniga nisbatan


async def test_user_test_with_explanation_and_formula(stores, monkeypatch):
    from bot.database.models import question_key

    repo = quiz_handlers.tests_repo
    test = await repo.create(7, "Algebra", [
        {"q": "$x^2$ ning hosilasi?", "o": ["$2x$", "$x$"], "a": 0, "e": "Darajani pastga tushiramiz."},
        {"q": "Javobsiz", "o": ["a", "b"], "a": -1},
    ])
    keys = repo.keys(test)
    assert keys == [question_key(test.id, 0)]
    bot = FakeBot()
    await quiz_handlers.begin_quiz(bot, 7, 7, test.title, keys, test_id=test.id, seconds=test.seconds)
    poll = bot.polls[0]
    assert "x²" in poll.question and "2x" in poll.options
    assert poll.kw["explanation"] == "Darajani pastga tushiramiz."
    await quiz_handlers.on_poll_answer(answer("poll1", 1 - poll.correct), bot)
    assert await quiz_handlers.progress.mistake_ids(7) == keys
    assert (await repo.get(test.id)).plays == 1
    st = await repo.stats(test.id)
    assert st.plays == 1 and st.players == 1 and st.avg_percent == 0


async def test_group_game_leaderboard(stores):
    repo = group_handlers.tests_repo
    groups = group_handlers.group_store
    test = await repo.create(7, "Tarix", [{"q": f"S{i}?", "o": ["a", "b", "c"], "a": 0} for i in range(3)])
    bot = FakeBot()
    g = await groups.create(-100, test.id, test.title, repo.keys(test), 30, starter_id=7)
    started = await groups.begin(g.chat_id, list(g.question_ids))
    await group_handlers.send_group_question(bot, started)
    for i in range(3):
        poll = bot.polls[i]
        await quiz_handlers.on_poll_answer(answer(f"poll{i + 1}", poll.correct, user_id=7, name="Ali"), bot)
        await quiz_handlers.on_poll_answer(answer(f"poll{i + 1}", (poll.correct + 1) % 3 if i else poll.correct,
                                                  user_id=55, name="Vali"), bot)
        await quiz_handlers.on_poll_update(closed(f"poll{i + 1}"), bot)
    assert await groups.get(-100) is None
    board = bot.messages[-1]
    assert board.index("Ali") < board.index("Vali") and "🥇" in board and "3</b>/3" in board
    assert (await quiz_handlers.progress.summary(7)).tests == 1  # roʻyxatdagi qatnashchi natijasi saqlandi


async def test_builtin_explanation_and_catalog_gets_new_subject(stores):
    bot = FakeBot()
    await quiz_handlers.begin_quiz(bot, 7, 7, "Kompyuter", [10301])
    assert "Protsessor" in bot.polls[0].kw["explanation"]

    repo = quiz_handlers.tests_repo
    root = await repo.add_node(None, "🌐 Umumiy fanlar")
    await repo.add_node(root.id, "Diskret matematika")  # eski katalog: faqat birinchi fan
    assert await repo.seed_builtin() is True
    nodes, _ = await repo.children(root.id)
    assert [n.title for n in nodes] == ["Diskret matematika", "Kompyuter arxitekturasi"]
    _, tests = await repo.children(nodes[1].id)
    assert len(tests) == 16 and all(q["e"] for x in tests for q in x.questions)
