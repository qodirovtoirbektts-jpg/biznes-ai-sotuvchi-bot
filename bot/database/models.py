from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import JSON, BigInteger, Boolean, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from bot.database.base import Base


STATUS_PENDING = "pending"
STATUS_APPROVED = "approved"
STATUS_BLOCKED = "blocked"


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def aware(dt: Optional[datetime]) -> Optional[datetime]:
    """SQLite vaqt zonasini saqlamaydi: UTC deb hisoblaymiz."""
    if dt is not None and dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)  # Telegram ID
    username: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    full_name: Mapped[str] = mapped_column(String(255), default="")
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)
    # pending — admin ruxsatini kutmoqda, approved — foydalana oladi, blocked — chiqarib tashlangan
    status: Mapped[str] = mapped_column(String(16), default=STATUS_PENDING)
    # ruxsat muddati (None — cheksiz). Pullik obuna uchun asos.
    access_until: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    requested_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_seen_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    subject: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)  # tanlangan fan
    lang: Mapped[str] = mapped_column(String(4), default="uz")  # uz | ru | en
    # matn kutilayotgan amal (serverless'da FSM xotirasi saqlanmaydi): "rename:12", "node_add:3" ...
    awaiting: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    ai_day: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)  # AI limiti hisoblangan kun
    ai_count: Mapped[int] = mapped_column(Integer, default=0)
    # oxirgi tugagan testdagi xato savollar («shu testdagi xatolarni qayta ishlash» uchun)
    last_wrong: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    def has_access(self, now: Optional[datetime] = None) -> bool:
        if self.status != STATUS_APPROVED:
            return False
        until = aware(self.access_until)
        return until is None or until > (now or utc_now())

    @property
    def expired(self) -> bool:
        return self.status == STATUS_APPROVED and not self.has_access()


class QuizState(Base):
    """Foydalanuvchining hozir ketayotgan testi (bittadan koʻp boʻlmaydi).

    Bazada turgani uchun bot qayta ishga tushsa yoki serverless (Vercel) rejimida
    har bir xabar alohida jarayonda ishlansa ham test davom etadi.
    """

    __tablename__ = "quiz_states"

    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    chat_id: Mapped[int] = mapped_column(BigInteger)
    title: Mapped[str] = mapped_column(String(128))
    question_ids: Mapped[list] = mapped_column(JSON)
    position: Mapped[int] = mapped_column(Integer, default=0)
    correct: Mapped[int] = mapped_column(Integer, default=0)
    wrong_ids: Mapped[list] = mapped_column(JSON, default=list)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    poll_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    poll_message_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    poll_correct: Mapped[int] = mapped_column(Integer, default=-1)
    # normal | exam ; seconds — har bir savolga vaqt (0 — cheklanmagan); deadline — imtihon tugash vaqti
    mode: Mapped[str] = mapped_column(String(16), default="normal")
    seconds: Mapped[int] = mapped_column(Integer, default=0)
    deadline: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    test_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    skipped: Mapped[int] = mapped_column(Integer, default=0)  # vaqt tugab javobsiz qolganlar

    @property
    def total(self) -> int:
        return len(self.question_ids)

    @property
    def current_id(self) -> Optional[int]:
        return self.question_ids[self.position] if self.position < self.total else None

    @property
    def finished(self) -> bool:
        return self.position >= self.total


class QuizResult(Base):
    """Yakunlangan (yoki toʻxtatilgan) har bir test natijasi."""

    __tablename__ = "quiz_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(128))
    total: Mapped[int] = mapped_column(Integer)  # rejadagi savollar soni
    answered: Mapped[int] = mapped_column(Integer)
    correct: Mapped[int] = mapped_column(Integer)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    test_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, index=True)
    mode: Mapped[str] = mapped_column(String(16), default="normal")


class Mistake(Base):
    """Foydalanuvchi xato qilgan savol. Keyin toʻgʻri javob bersa, oʻchiriladi."""

    __tablename__ = "mistakes"

    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    question_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    times: Mapped[int] = mapped_column(Integer, default=1)
    last_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class CatalogNode(Base):
    """Universitetlar katalogi: universitet → taʼlim shakli → kurs → yoʻnalish → semestr → fan."""

    __tablename__ = "catalog_nodes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    parent_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("catalog_nodes.id", ondelete="CASCADE"), nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(128))
    position: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class Test(Base):
    """Foydalanuvchi yuklagan yoki katalogdagi test.

    questions: [{"q": matn, "o": [variantlar], "a": toʻgʻri indeks yoki -1, "e": tushuntirish}]
    Savol kaliti (xatolar jadvali uchun): question_key(test_id, indeks).
    """

    __tablename__ = "tests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    owner_id: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(200))
    questions: Mapped[list] = mapped_column(JSON)
    seconds: Mapped[int] = mapped_column(Integer, default=30)
    shuffle: Mapped[bool] = mapped_column(Boolean, default=True)
    node_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("catalog_nodes.id", ondelete="SET NULL"), nullable=True, index=True)
    source: Mapped[str] = mapped_column(String(16), default="user")  # user | builtin | copy
    plays: Mapped[int] = mapped_column(Integer, default=0)
    ai_lock: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    @property
    def total(self) -> int:
        return len(self.questions)

    @property
    def unanswered(self) -> int:
        return sum(1 for q in self.questions if q.get("a", -1) < 0)


KEY_BASE = 10 ** 9
KEY_STEP = 10 ** 5


def question_key(test_id: int, index: int) -> int:
    return KEY_BASE + test_id * KEY_STEP + index


def split_key(key: int):
    """(test_id, indeks) yoki None — oʻrnatilgan (builtin) savol boʻlsa."""
    if key < KEY_BASE:
        return None
    rest = key - KEY_BASE
    return rest // KEY_STEP, rest % KEY_STEP


class GroupGame(Base):
    """Guruhdagi test oʻyini (bitta guruhda bittadan)."""

    __tablename__ = "group_games"

    chat_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    test_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    title: Mapped[str] = mapped_column(String(200))
    question_ids: Mapped[list] = mapped_column(JSON)
    position: Mapped[int] = mapped_column(Integer, default=0)
    seconds: Mapped[int] = mapped_column(Integer, default=30)
    started: Mapped[bool] = mapped_column(Boolean, default=False)
    starter_id: Mapped[int] = mapped_column(BigInteger)
    poll_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    poll_message_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    poll_correct: Mapped[int] = mapped_column(Integer, default=-1)
    # {"<user_id>": {"n": ism, "c": toʻgʻri, "t": javoblar}}
    scores: Mapped[dict] = mapped_column(JSON, default=dict)
    lang: Mapped[str] = mapped_column(String(4), default="uz")
    shuffle: Mapped[bool] = mapped_column(Boolean, default=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    @property
    def total(self) -> int:
        return len(self.question_ids)


class Payment(Base):
    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, index=True)
    plan: Mapped[str] = mapped_column(String(16))
    days: Mapped[int] = mapped_column(Integer)
    currency: Mapped[str] = mapped_column(String(8))
    amount: Mapped[int] = mapped_column(BigInteger)  # eng kichik birlikda (tiyin yoki Stars)
    charge_id: Mapped[str] = mapped_column(String(128), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
