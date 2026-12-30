"""Savolni Telegram soʻrovnomasiga tayyorlash."""
import random
from datetime import datetime, timezone
from html import escape
from typing import List, Optional, Tuple

from bot.quiz.bank import Question

POLL_QUESTION_LIMIT = 300  # Telegram cheklovi
POLL_OPTION_LIMIT = 100


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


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
