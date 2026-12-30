"""Natijalar va xatolar bilan ishlash (SQLite)."""
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from bot.database.models import Mistake, QuizResult, User, utc_now
from bot.database.session import async_session_maker as default_maker


@dataclass
class Summary:
    tests: int
    answered: int
    correct: int
    mistakes: int
    recent: List[QuizResult]

    @property
    def percent(self) -> int:
        return round(100 * self.correct / self.answered) if self.answered else 0


class ProgressService:
    def __init__(self, session_maker: async_sessionmaker[AsyncSession] = default_maker):
        self._maker = session_maker

    async def record_answer(self, user_id: int, question_id: int, is_correct: bool) -> None:
        async with self._maker() as s:
            mistake = await s.get(Mistake, (user_id, question_id))
            if is_correct:
                if mistake:
                    await s.delete(mistake)
            elif mistake:
                mistake.times += 1
                mistake.last_at = utc_now()
            else:
                s.add(Mistake(user_id=user_id, question_id=question_id))
            await s.commit()

    async def save_result(
        self, user_id: int, title: str, total: int, answered: int, correct: int, started_at: datetime,
        test_id: Optional[int] = None, mode: str = "normal",
    ) -> None:
        async with self._maker() as s:
            s.add(QuizResult(
                user_id=user_id, title=title[:128], total=total, answered=answered,
                correct=correct, started_at=started_at, test_id=test_id, mode=mode,
            ))
            await s.commit()

    async def mistake_ids(self, user_id: int) -> List[int]:
        async with self._maker() as s:
            rows = await s.execute(
                select(Mistake.question_id).where(Mistake.user_id == user_id).order_by(Mistake.times.desc())
            )
            return list(rows.scalars())

    async def clear_mistakes(self, user_id: int) -> int:
        async with self._maker() as s:
            res = await s.execute(delete(Mistake).where(Mistake.user_id == user_id))
            await s.commit()
            return res.rowcount or 0

    async def summary(self, user_id: int, recent: int = 5) -> Summary:
        async with self._maker() as s:
            tests, answered, correct = (await s.execute(
                select(
                    func.count(QuizResult.id),
                    func.coalesce(func.sum(QuizResult.answered), 0),
                    func.coalesce(func.sum(QuizResult.correct), 0),
                ).where(QuizResult.user_id == user_id)
            )).one()
            mistakes = await s.scalar(select(func.count()).select_from(Mistake).where(Mistake.user_id == user_id))
            last = await s.execute(
                select(QuizResult).where(QuizResult.user_id == user_id)
                .order_by(QuizResult.finished_at.desc()).limit(recent)
            )
            return Summary(tests, answered, correct, mistakes or 0, list(last.scalars()))

    async def admin_stats(self, since: Optional[datetime] = None) -> dict:
        async with self._maker() as s:
            users = await s.scalar(select(func.count()).select_from(User))
            q = select(func.count(QuizResult.id), func.coalesce(func.sum(QuizResult.answered), 0))
            tests, answers = (await s.execute(q)).one()
            today_tests = 0
            if since is not None:
                today_tests = await s.scalar(
                    select(func.count(QuizResult.id)).where(QuizResult.finished_at >= since)
                )
            return {"users": users or 0, "tests": tests, "answers": answers, "today_tests": today_tests or 0}


progress = ProgressService()
