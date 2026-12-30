"""Test jarayonining holati (xotirada saqlanadi).

Har bir foydalanuvchida bir vaqtda bitta faol test boʻladi. Savollar Telegram'ning
quiz-soʻrovnomasi sifatida yuboriladi; javob `poll_answer` orqali keladi va
`poll_id` boʻyicha kerakli test topiladi.
"""
import asyncio
import random
from dataclasses import dataclass, field
from datetime import datetime, timezone
from html import escape
from typing import Dict, List, Optional, Tuple

from bot.quiz.bank import Question

POLL_QUESTION_LIMIT = 300  # Telegram cheklovi
POLL_OPTION_LIMIT = 100


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class QuizSession:
    user_id: int
    chat_id: int
    title: str
    question_ids: List[int]
    index: int = 0
    correct: int = 0
    wrong_ids: List[int] = field(default_factory=list)
    started_at: datetime = field(default_factory=utc_now)
    poll_id: Optional[str] = None
    poll_message_id: Optional[int] = None
    poll_correct: int = -1
    timeout_task: Optional[asyncio.Task] = None

    @property
    def total(self) -> int:
        return len(self.question_ids)

    @property
    def current_id(self) -> Optional[int]:
        return self.question_ids[self.index] if self.index < self.total else None

    @property
    def finished(self) -> bool:
        return self.index >= self.total

    def register_answer(self, is_correct: bool) -> None:
        qid = self.question_ids[self.index]
        if is_correct:
            self.correct += 1
        else:
            self.wrong_ids.append(qid)
        self.index += 1
        self.poll_id = None
        self.poll_correct = -1

    def cancel_timer(self) -> None:
        if self.timeout_task and not self.timeout_task.done():
            self.timeout_task.cancel()
        self.timeout_task = None


def shuffle_options(question: Question, rng: random.Random) -> Tuple[List[str], int]:
    """Variantlarni aralashtiradi va toʻgʻri javobning yangi oʻrnini qaytaradi."""
    order = list(range(len(question.options)))
    rng.shuffle(order)
    options = [question.options[i] for i in order]
    return options, order.index(question.answer)


def build_poll_texts(question: Question, number: int, total: int) -> Tuple[Optional[str], str]:
    """(oldindan yuboriladigan xabar yoki None, soʻrovnoma savoli).

    Savol 300 belgiga sigʻmasa, toʻliq matn alohida xabar boʻlib ketadi.
    Matnlar HTML uchun ekranlangan (botda parse_mode=HTML).
    """
    head = f"{number}/{total}. "
    full = head + question.text
    if len(full) <= POLL_QUESTION_LIMIT:
        return None, escape(full)
    return f"<b>{head}</b>{escape(question.text)}", escape(head + "Javobni tanlang:")


class QuizManager:
    def __init__(self) -> None:
        self.sessions: Dict[int, QuizSession] = {}
        self._poll_owner: Dict[str, int] = {}
        # oxirgi tugagan testdagi xato savollar ("xatolarni qayta ishlash" tugmasi uchun)
        self.last_wrong: Dict[int, List[int]] = {}

    def start(self, user_id: int, chat_id: int, title: str, question_ids: List[int]) -> QuizSession:
        self.stop(user_id)
        session = QuizSession(user_id=user_id, chat_id=chat_id, title=title, question_ids=list(question_ids))
        self.sessions[user_id] = session
        return session

    def get(self, user_id: int) -> Optional[QuizSession]:
        return self.sessions.get(user_id)

    def bind_poll(self, session: QuizSession, poll_id: str, correct_option: int) -> None:
        session.poll_id = poll_id
        session.poll_correct = correct_option
        self._poll_owner[poll_id] = session.user_id

    def by_poll(self, poll_id: str) -> Optional[QuizSession]:
        user_id = self._poll_owner.get(poll_id)
        session = self.sessions.get(user_id) if user_id is not None else None
        if session is None or session.poll_id != poll_id:
            return None
        return session

    def release_poll(self, poll_id: Optional[str]) -> None:
        if poll_id:
            self._poll_owner.pop(poll_id, None)

    def stop(self, user_id: int) -> Optional[QuizSession]:
        session = self.sessions.pop(user_id, None)
        if session:
            session.cancel_timer()
            self.release_poll(session.poll_id)
        return session


quiz_manager = QuizManager()
