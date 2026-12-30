"""Guruhda test (musobaqa): holat bazada, chunki serverless'da xotira saqlanmaydi."""
from typing import List, Optional

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from bot.database.models import GroupGame, utc_now
from bot.database.session import async_session_maker as default_maker


class GroupStore:
    def __init__(self, session_maker: async_sessionmaker[AsyncSession] = default_maker):
        self._maker = session_maker

    async def get(self, chat_id: int) -> Optional[GroupGame]:
        async with self._maker() as s:
            return await s.get(GroupGame, chat_id)

    async def create(self, chat_id: int, test_id: Optional[int], title: str, ids: List[int], seconds: int,
                     starter_id: int) -> GroupGame:
        async with self._maker() as s:
            await s.execute(delete(GroupGame).where(GroupGame.chat_id == chat_id))
            g = GroupGame(chat_id=chat_id, test_id=test_id, title=title[:200], question_ids=list(ids),
                          position=0, seconds=seconds, started=False, starter_id=starter_id, scores={},
                          poll_correct=-1, started_at=utc_now())
            s.add(g)
            await s.commit()
            return g

    async def begin(self, chat_id: int, ids: List[int]) -> Optional[GroupGame]:
        async with self._maker() as s:
            res = await s.execute(
                update(GroupGame).where(GroupGame.chat_id == chat_id, GroupGame.started.is_(False))
                .values(started=True, question_ids=list(ids), position=0, started_at=utc_now())
            )
            await s.commit()
            if res.rowcount != 1:
                return None
            return await s.get(GroupGame, chat_id, populate_existing=True)

    async def bind_poll(self, chat_id: int, position: int, poll_id: str, message_id: int, correct: int) -> None:
        async with self._maker() as s:
            await s.execute(
                update(GroupGame).where(GroupGame.chat_id == chat_id, GroupGame.position == position)
                .values(poll_id=poll_id, poll_message_id=message_id, poll_correct=correct)
            )
            await s.commit()

    async def by_poll(self, poll_id: str) -> Optional[GroupGame]:
        async with self._maker() as s:
            return await s.scalar(select(GroupGame).where(GroupGame.poll_id == poll_id))

    async def has_poll(self, poll_id: str) -> bool:
        async with self._maker() as s:
            return (await s.scalar(select(GroupGame.chat_id).where(GroupGame.poll_id == poll_id))) is not None

    async def answer(self, poll_id: str, user_id: int, name: str, chosen: int) -> bool:
        """Qatnashchi javobini hisoblaydi. scores: {uid: [ism, toʻgʻri, javoblar]}."""
        async with self._maker() as s:
            g = await s.scalar(select(GroupGame).where(GroupGame.poll_id == poll_id).with_for_update())
            if g is None:
                return False
            scores = {k: list(v) for k, v in (g.scores or {}).items()}
            row = scores.get(str(user_id), [name, 0, 0])
            row[0] = name
            row[2] += 1
            if chosen == g.poll_correct:
                row[1] += 1
            scores[str(user_id)] = row
            g.scores = scores
            await s.commit()
            return True

    async def advance(self, poll_id: str) -> Optional[GroupGame]:
        """Soʻrovnoma yopildi — keyingi savolga oʻtadi (bir martagina)."""
        async with self._maker() as s:
            g = await s.scalar(select(GroupGame).where(GroupGame.poll_id == poll_id))
            if g is None:
                return None
            res = await s.execute(
                update(GroupGame).where(GroupGame.chat_id == g.chat_id, GroupGame.poll_id == poll_id)
                .values(position=g.position + 1, poll_id=None, poll_message_id=None, poll_correct=-1)
                .execution_options(synchronize_session=False)
            )
            await s.commit()
            if res.rowcount != 1:
                return None
            return await s.get(GroupGame, g.chat_id, populate_existing=True)

    async def stop(self, chat_id: int) -> Optional[GroupGame]:
        async with self._maker() as s:
            g = await s.get(GroupGame, chat_id)
            if g is None:
                return None
            await s.delete(g)
            await s.commit()
            return g


group_store = GroupStore()
