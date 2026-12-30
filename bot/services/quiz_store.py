"""Joriy testlar holati bazada saqlanadi."""
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from bot.database.models import QuizState, User, utc_now
from bot.database.session import async_session_maker as default_maker


@dataclass
class AnswerResult:
    state: QuizState  # javobdan keyingi holat
    question_id: int
    is_correct: bool


class QuizStore:
    def __init__(self, session_maker: async_sessionmaker[AsyncSession] = default_maker):
        self._maker = session_maker

    async def start(self, user_id: int, chat_id: int, title: str, question_ids: List[int], mode: str = "normal",
                    seconds: int = 0, deadline: Optional[datetime] = None, test_id: Optional[int] = None) -> QuizState:
        async with self._maker() as s:
            await s.execute(delete(QuizState).where(QuizState.user_id == user_id))
            state = QuizState(
                user_id=user_id, chat_id=chat_id, title=title[:128], question_ids=list(question_ids),
                position=0, correct=0, wrong_ids=[], started_at=utc_now(), poll_correct=-1,
                mode=mode, seconds=seconds, deadline=deadline, test_id=test_id, skipped=0,
            )
            s.add(state)
            await s.commit()
            return state

    async def get(self, user_id: int) -> Optional[QuizState]:
        async with self._maker() as s:
            return await s.get(QuizState, user_id)

    async def bind_poll(self, user_id: int, position: int, poll_id: str, message_id: int, correct: int) -> None:
        async with self._maker() as s:
            await s.execute(
                update(QuizState)
                .where(QuizState.user_id == user_id, QuizState.position == position)
                .values(poll_id=poll_id, poll_message_id=message_id, poll_correct=correct)
            )
            await s.commit()

    async def answer(self, poll_id: str, user_id: int, chosen: int) -> Optional[AnswerResult]:
        """Javobni qabul qiladi. Eski, begona yoki takroriy javob boʻlsa — None.

        Yangilash `poll_id` sharti bilan bajariladi, shuning uchun bir vaqtda kelgan
        ikkita bir xil javobdan faqat bittasi hisoblanadi.
        """
        async with self._maker() as s:
            state = await s.get(QuizState, user_id)
            if state is None or state.poll_id != poll_id or state.finished:
                return None
            qid = state.current_id
            is_correct = chosen == state.poll_correct
            wrong = list(state.wrong_ids) + ([] if is_correct else [qid])
            res = await s.execute(
                update(QuizState)
                .where(QuizState.user_id == user_id, QuizState.poll_id == poll_id)
                .values(
                    position=state.position + 1,
                    correct=state.correct + (1 if is_correct else 0),
                    wrong_ids=wrong,
                    poll_id=None,
                    poll_message_id=None,
                    poll_correct=-1,
                )
                .execution_options(synchronize_session=False)
            )
            await s.commit()
            if res.rowcount != 1:
                return None
            fresh = await s.get(QuizState, user_id, populate_existing=True)
            return AnswerResult(fresh, qid, is_correct)

    async def skip(self, poll_id: str) -> Optional[QuizState]:
        """Vaqt tugab yopilgan soʻrovnoma: savol javobsiz qoladi (xatolar roʻyxatiga tushadi)."""
        async with self._maker() as s:
            uid = await s.scalar(select(QuizState.user_id).where(QuizState.poll_id == poll_id))
            if uid is None:
                return None
            state = await s.get(QuizState, uid)
            if state is None or state.finished:
                return None
            qid = state.current_id
            res = await s.execute(
                update(QuizState)
                .where(QuizState.user_id == uid, QuizState.poll_id == poll_id)
                .values(position=state.position + 1, skipped=state.skipped + 1,
                        wrong_ids=list(state.wrong_ids) + [qid], poll_id=None, poll_message_id=None, poll_correct=-1)
                .execution_options(synchronize_session=False)
            )
            await s.commit()
            if res.rowcount != 1:
                return None
            return await s.get(QuizState, uid, populate_existing=True)

    async def stop(self, user_id: int) -> Optional[QuizState]:
        async with self._maker() as s:
            state = await s.get(QuizState, user_id)
            if state is None:
                return None
            await s.delete(state)
            await s.commit()
            return state

    async def has_poll(self, poll_id: str) -> bool:
        async with self._maker() as s:
            return (await s.scalar(select(QuizState.user_id).where(QuizState.poll_id == poll_id))) is not None

    async def set_last_wrong(self, user_id: int, ids: List[int]) -> None:
        async with self._maker() as s:
            await s.execute(update(User).where(User.id == user_id).values(last_wrong=list(ids)))
            await s.commit()

    async def last_wrong(self, user_id: int) -> List[int]:
        async with self._maker() as s:
            return list(await s.scalar(select(User.last_wrong).where(User.id == user_id)) or [])


quiz_store = QuizStore()
