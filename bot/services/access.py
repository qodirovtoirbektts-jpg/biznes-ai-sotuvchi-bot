"""Kirish huquqi: kim botdan foydalana oladi, kim kutmoqda, kim chiqarilgan."""
from dataclasses import dataclass
from datetime import timedelta
from typing import List, Optional, Tuple

from sqlalchemy import and_, delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from bot.database.models import (
    STATUS_APPROVED, STATUS_BLOCKED, STATUS_PENDING, QuizResult, QuizState, User, aware, utc_now,
)
from bot.database.session import async_session_maker as default_maker

TOUCH_EVERY = timedelta(minutes=5)  # oxirgi faollik vaqti shu oraliqda bir marta yoziladi
REQUEST_REPEAT = timedelta(hours=12)  # adminga takroriy soʻrov shundan keyin ketadi
PAGE_SIZE = 10


@dataclass
class UserRow:
    user: User
    tests: int
    answered: int
    correct: int

    @property
    def percent(self) -> int:
        return round(100 * self.correct / self.answered) if self.answered else 0


class AccessService:
    def __init__(self, session_maker: async_sessionmaker[AsyncSession] = default_maker):
        self._maker = session_maker

    async def register(
        self, tg_id: int, username: Optional[str], full_name: str, is_admin: bool, lang: str = "uz"
    ) -> Tuple[User, bool]:
        """Foydalanuvchini topadi yoki yaratadi. (user, yangi_yaratildimi)."""
        now = utc_now()
        async with self._maker() as s:
            user = await s.get(User, tg_id)
            created = user is None
            if created:
                user = User(
                    id=tg_id, username=username, full_name=full_name or "", is_admin=is_admin,
                    status=STATUS_APPROVED if is_admin else STATUS_PENDING, last_seen_at=now, lang=lang,
                )
                s.add(user)
                await s.commit()
                return user, True
            changed = False
            if user.username != username or user.full_name != (full_name or "") or user.is_admin != is_admin:
                user.username, user.full_name, user.is_admin = username, full_name or "", is_admin
                changed = True
            if is_admin and user.status != STATUS_APPROVED:
                user.status, changed = STATUS_APPROVED, True
            seen = aware(user.last_seen_at)
            if seen is None or now - seen > TOUCH_EVERY:
                user.last_seen_at, changed = now, True
            if changed:
                await s.commit()
            return user, False

    async def should_notify(self, user_id: int) -> bool:
        """Adminga soʻrov yuborish vaqti keldimi (spam boʻlmasligi uchun) — va vaqtni belgilaydi."""
        now = utc_now()
        async with self._maker() as s:
            user = await s.get(User, user_id)
            if user is None:
                return False
            last = aware(user.requested_at)
            if last is not None and now - last < REQUEST_REPEAT:
                return False
            user.requested_at = now
            await s.commit()
            return True

    async def get(self, user_id: int) -> Optional[User]:
        async with self._maker() as s:
            return await s.get(User, user_id)

    async def approve(self, user_id: int, days: int = 0) -> Optional[User]:
        """days=0 — cheksiz. Aks holda hozirgi muddat ustiga qoʻshiladi (tugagan boʻlsa — bugundan)."""
        now = utc_now()
        async with self._maker() as s:
            user = await s.get(User, user_id)
            if user is None:
                return None
            if days:
                current = aware(user.access_until) if user.status == STATUS_APPROVED else None
                base = current if current and current > now else now
                user.access_until = base + timedelta(days=days)
            else:
                user.access_until = None
            user.status = STATUS_APPROVED
            await s.commit()
            return user

    async def block(self, user_id: int) -> Optional[User]:
        """Chiqarib tashlash: ruxsat olinadi, ketayotgan testi oʻchiriladi."""
        async with self._maker() as s:
            user = await s.get(User, user_id)
            if user is None:
                return None
            user.status = STATUS_BLOCKED
            user.access_until = None
            await s.execute(delete(QuizState).where(QuizState.user_id == user_id))
            await s.commit()
            return user

    async def set_lang(self, user_id: int, lang: str) -> None:
        async with self._maker() as s:
            user = await s.get(User, user_id)
            if user:
                user.lang = lang
                await s.commit()

    async def set_awaiting(self, user_id: int, value: Optional[str]) -> None:
        async with self._maker() as s:
            user = await s.get(User, user_id)
            if user and user.awaiting != value:
                user.awaiting = value
                await s.commit()

    async def take_ai(self, user_id: int, limit: int) -> bool:
        """Kunlik AI limitidan bittasini oladi. limit<=0 — cheksiz."""
        today = utc_now().strftime("%Y-%m-%d")
        async with self._maker() as s:
            user = await s.get(User, user_id)
            if user is None:
                return False
            if user.ai_day != today:
                user.ai_day, user.ai_count = today, 0
            if limit > 0 and user.ai_count >= limit:
                return False
            user.ai_count += 1
            await s.commit()
            return True

    async def set_subject(self, user_id: int, slug: str) -> None:
        async with self._maker() as s:
            user = await s.get(User, user_id)
            if user:
                user.subject = slug
                await s.commit()

    async def counts(self) -> dict:
        now = utc_now()
        async with self._maker() as s:
            rows = (await s.execute(select(User.status, User.access_until))).all()
        res = {"all": len(rows), STATUS_APPROVED: 0, STATUS_PENDING: 0, STATUS_BLOCKED: 0, "expired": 0}
        for status, until in rows:
            until = aware(until)
            if status == STATUS_APPROVED and until is not None and until <= now:
                res["expired"] += 1
            else:
                res[status] = res.get(status, 0) + 1
        return res

    async def list_users(self, status: str, page: int = 0) -> Tuple[List[UserRow], int]:
        """status: approved | pending | blocked | active (oxirgi 24 soatda faol)."""
        stats = (
            select(
                QuizResult.user_id,
                func.count(QuizResult.id).label("tests"),
                func.coalesce(func.sum(QuizResult.answered), 0).label("answered"),
                func.coalesce(func.sum(QuizResult.correct), 0).label("correct"),
            ).group_by(QuizResult.user_id).subquery()
        )
        q = select(User, stats.c.tests, stats.c.answered, stats.c.correct).outerjoin(stats, stats.c.user_id == User.id)
        if status == "active":
            q = q.where(User.last_seen_at >= utc_now() - timedelta(hours=24))
            order = User.last_seen_at.desc()
        elif status == STATUS_PENDING:  # muddati tugaganlar ham uzaytirishni kutadi
            q = q.where(or_(
                User.status == STATUS_PENDING,
                and_(User.status == STATUS_APPROVED, User.access_until <= utc_now()),
            ))
            order = User.created_at.desc()
        else:
            q = q.where(User.status == status)
            order = User.last_seen_at.desc().nulls_last() if status == STATUS_APPROVED else User.created_at.desc()
        async with self._maker() as s:
            total = await s.scalar(select(func.count()).select_from(q.subquery()))
            rows = (await s.execute(q.order_by(order, User.id).offset(page * PAGE_SIZE).limit(PAGE_SIZE))).all()
        return [UserRow(u, t or 0, a or 0, c or 0) for u, t, a, c in rows], total or 0

    async def user_row(self, user_id: int) -> Optional[UserRow]:
        async with self._maker() as s:
            user = await s.get(User, user_id)
            if user is None:
                return None
            tests, answered, correct = (await s.execute(
                select(
                    func.count(QuizResult.id),
                    func.coalesce(func.sum(QuizResult.answered), 0),
                    func.coalesce(func.sum(QuizResult.correct), 0),
                ).where(QuizResult.user_id == user_id)
            )).one()
            return UserRow(user, tests, answered, correct)

    async def find(self, query: str) -> Optional[User]:
        """ID yoki @username boʻyicha qidirish."""
        query = query.strip()
        async with self._maker() as s:
            if query.lstrip("-").isdigit():
                return await s.get(User, int(query))
            name = query.lstrip("@").lower()
            return await s.scalar(select(User).where(func.lower(User.username) == name))


access = AccessService()
