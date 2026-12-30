"""Foydalanuvchi testlari, universitetlar katalogi va testlar statistikasi."""
import time
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from bot.database.models import (
    CatalogNode, QuizResult, Test, User, question_key, split_key, utc_now,
)
from bot.database.session import async_session_maker as default_maker
from bot.quiz.bank import Question, get_catalog

MAX_QUESTIONS = 5000
SEED_ROOT = "🌐 Umumiy fanlar"
_CACHE_TTL = 120.0


@dataclass
class TestStats:
    plays: int
    players: int
    avg_percent: int
    top: List[Tuple[str, int, int, int]]  # (ism, toʻgʻri, javoblar, foiz)


class TestsRepo:
    def __init__(self, session_maker: async_sessionmaker[AsyncSession] = default_maker):
        self._maker = session_maker
        self._cache: Dict[int, Tuple[float, Test]] = {}
        self._seeded = False

    # ---------- testlar ----------

    async def create(self, owner_id: Optional[int], title: str, questions: List[dict], source: str = "user",
                     node_id: Optional[int] = None, seconds: int = 30) -> Test:
        async with self._maker() as s:
            t = Test(owner_id=owner_id, title=(title or "Test")[:200], questions=questions[:MAX_QUESTIONS],
                     source=source, node_id=node_id, seconds=seconds, shuffle=True, plays=0)
            s.add(t)
            await s.commit()
            return t

    async def get(self, test_id: int, cached: bool = False) -> Optional[Test]:
        if cached:
            hit = self._cache.get(test_id)
            if hit and time.monotonic() - hit[0] < _CACHE_TTL:
                return hit[1]
        async with self._maker() as s:
            t = await s.get(Test, test_id)
        if t is not None:
            self._cache[test_id] = (time.monotonic(), t)
        return t

    def _forget(self, test_id: int) -> None:
        self._cache.pop(test_id, None)

    async def update(self, test_id: int, **values) -> Optional[Test]:
        values["updated_at"] = utc_now()
        async with self._maker() as s:
            await s.execute(update(Test).where(Test.id == test_id).values(**values))
            await s.commit()
        self._forget(test_id)
        return await self.get(test_id)

    async def delete(self, test_id: int) -> None:
        async with self._maker() as s:
            await s.execute(delete(Test).where(Test.id == test_id))
            await s.commit()
        self._forget(test_id)

    async def copy(self, test_id: int, owner_id: int) -> Optional[Test]:
        src = await self.get(test_id)
        if src is None:
            return None
        return await self.create(owner_id, src.title, [dict(q) for q in src.questions], source="copy",
                                 seconds=src.seconds)

    async def by_owner(self, owner_id: int, limit: int = 30) -> List[Test]:
        async with self._maker() as s:
            rows = await s.execute(
                select(Test).where(Test.owner_id == owner_id).order_by(Test.created_at.desc()).limit(limit)
            )
            return list(rows.scalars())

    async def count_by_owner(self, owner_id: int) -> int:
        async with self._maker() as s:
            return await s.scalar(select(func.count(Test.id)).where(Test.owner_id == owner_id)) or 0

    async def add_play(self, test_id: int) -> None:
        async with self._maker() as s:
            await s.execute(update(Test).where(Test.id == test_id).values(plays=Test.plays + 1))
            await s.commit()

    async def lock_ai(self, test_id: int, minutes: int = 6) -> bool:
        """AI bir test ustida bir vaqtda faqat bir marta ishlaydi (Telegram qayta yuborsa ham)."""
        from datetime import timedelta
        from sqlalchemy import or_

        now = utc_now()
        async with self._maker() as s:
            res = await s.execute(
                update(Test).where(Test.id == test_id, or_(Test.ai_lock.is_(None), Test.ai_lock < now))
                .values(ai_lock=now + timedelta(minutes=minutes))
            )
            await s.commit()
            return res.rowcount == 1

    async def unlock_ai(self, test_id: int) -> None:
        async with self._maker() as s:
            await s.execute(update(Test).where(Test.id == test_id).values(ai_lock=None))
            await s.commit()
        self._forget(test_id)

    # ---------- savollar ----------

    async def question(self, key: int) -> Optional[Question]:
        """Savolni kaliti boʻyicha topadi: oʻrnatilgan bank yoki foydalanuvchi testi."""
        parts = split_key(key)
        if parts is None:
            return get_catalog().question(key)
        test_id, idx = parts
        t = await self.get(test_id, cached=True)
        if t is None or idx >= len(t.questions):
            return None
        q = t.questions[idx]
        return Question(id=key, topic=t.title, level=1, text=q["q"], options=tuple(q["o"]),
                        answer=q.get("a", -1))

    async def explanation(self, key: int) -> str:
        parts = split_key(key)
        if parts is None:
            q = get_catalog().question(key)
            return q.explanation if q else ""
        t = await self.get(parts[0], cached=True)
        if t is None or parts[1] >= len(t.questions):
            return ""
        return t.questions[parts[1]].get("e", "") or ""

    @staticmethod
    def keys(test: Test, only_answered: bool = True) -> List[int]:
        return [question_key(test.id, i) for i, q in enumerate(test.questions)
                if not only_answered or q.get("a", -1) >= 0]

    # ---------- katalog ----------

    async def node(self, node_id: int) -> Optional[CatalogNode]:
        async with self._maker() as s:
            return await s.get(CatalogNode, node_id)

    async def children(self, parent_id: Optional[int]) -> Tuple[List[CatalogNode], List[Test]]:
        async with self._maker() as s:
            nodes = await s.execute(
                select(CatalogNode).where(CatalogNode.parent_id.is_(None) if parent_id is None
                                          else CatalogNode.parent_id == parent_id)
                .order_by(CatalogNode.position, CatalogNode.title)
            )
            tests: List[Test] = []
            if parent_id is not None:
                rows = await s.execute(select(Test).where(Test.node_id == parent_id).order_by(Test.title))
                tests = list(rows.scalars())
            return list(nodes.scalars()), tests

    async def path(self, node_id: Optional[int]) -> List[CatalogNode]:
        out: List[CatalogNode] = []
        seen = set()
        while node_id is not None and node_id not in seen:
            seen.add(node_id)
            n = await self.node(node_id)
            if n is None:
                break
            out.append(n)
            node_id = n.parent_id
        return list(reversed(out))

    async def add_node(self, parent_id: Optional[int], title: str) -> CatalogNode:
        async with self._maker() as s:
            pos = await s.scalar(
                select(func.coalesce(func.max(CatalogNode.position), 0)).where(
                    CatalogNode.parent_id.is_(None) if parent_id is None else CatalogNode.parent_id == parent_id)
            )
            n = CatalogNode(parent_id=parent_id, title=title[:128], position=(pos or 0) + 1)
            s.add(n)
            await s.commit()
            return n

    async def rename_node(self, node_id: int, title: str) -> None:
        async with self._maker() as s:
            await s.execute(update(CatalogNode).where(CatalogNode.id == node_id).values(title=title[:128]))
            await s.commit()

    async def delete_node(self, node_id: int) -> bool:
        """Faqat boʻsh boʻlimni oʻchiradi."""
        nodes, tests = await self.children(node_id)
        if nodes or tests:
            return False
        async with self._maker() as s:
            await s.execute(delete(CatalogNode).where(CatalogNode.id == node_id))
            await s.commit()
        return True

    async def catalog_size(self) -> Tuple[int, int]:
        async with self._maker() as s:
            nodes = await s.scalar(select(func.count(CatalogNode.id))) or 0
            tests = await s.scalar(select(func.count(Test.id)).where(Test.node_id.is_not(None))) or 0
            return nodes, tests

    async def seed_builtin(self) -> bool:
        """Oʻrnatilgan fanlarni «🌐 Umumiy fanlar» boʻlimiga mavzular boʻyicha joylaydi.

        Yangi fan qoʻshilsa, u ham avtomatik qoʻshiladi. Jarayonda bir marta tekshiriladi.
        """
        if self._seeded:
            return False
        async with self._maker() as s:
            root = await s.scalar(select(CatalogNode).where(CatalogNode.parent_id.is_(None),
                                                           CatalogNode.title == SEED_ROOT))
            existing = set()
            if root is not None:
                existing = set((await s.execute(
                    select(CatalogNode.title).where(CatalogNode.parent_id == root.id))).scalars())
        added = False
        for bank in get_catalog().banks:
            if bank.name in existing:
                continue
            if root is None:
                root = await self.add_node(None, SEED_ROOT)
            subj = await self.add_node(root.id, bank.name)

            def pack(qs):
                return [{"q": q.text, "o": list(q.options), "a": q.answer, "e": q.explanation} for q in qs]

            await self.create(None, f"{bank.name} — barcha savollar", pack(bank.questions), source="builtin",
                              node_id=subj.id)
            for topic in bank.topics:
                await self.create(None, topic, pack(q for q in bank.questions if q.topic == topic),
                                  source="builtin", node_id=subj.id)
            added = True
        self._seeded = True
        return added

    # ---------- statistika ----------

    async def stats(self, test_id: int, top: int = 10) -> TestStats:
        async with self._maker() as s:
            plays, players, answered, correct = (await s.execute(
                select(
                    func.count(QuizResult.id), func.count(func.distinct(QuizResult.user_id)),
                    func.coalesce(func.sum(QuizResult.answered), 0), func.coalesce(func.sum(QuizResult.correct), 0),
                ).where(QuizResult.test_id == test_id)
            )).one()
            best = await s.execute(
                select(User.full_name, func.max(QuizResult.correct), func.max(QuizResult.answered))
                .join(User, User.id == QuizResult.user_id)
                .where(QuizResult.test_id == test_id, QuizResult.answered > 0)
                .group_by(User.id, User.full_name)
                .order_by(func.max(QuizResult.correct).desc())
                .limit(top)
            )
            rows = [(n or "—", c, a, round(100 * c / a) if a else 0) for n, c, a in best.all()]
        avg = round(100 * correct / answered) if answered else 0
        return TestStats(plays, players, avg, rows)


tests_repo = TestsRepo()
