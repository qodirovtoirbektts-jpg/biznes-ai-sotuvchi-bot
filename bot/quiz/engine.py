"""Savolni Telegram quiz-soʻrovnomasiga tayyorlash."""
import random
from dataclasses import dataclass
from datetime import datetime, timezone
from html import escape
from typing import List, Optional, Tuple

from bot.quiz import latex
from bot.quiz.bank import Question

POLL_QUESTION_LIMIT = 300  # Telegram cheklovlari
POLL_OPTION_LIMIT = 100
EXPLANATION_LIMIT = 200
LETTERS = "ABCDEFGHIJ"


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def shuffle_options(question: Question, rng: random.Random, shuffle: bool = True) -> Tuple[List[str], int]:
    """Variantlarni aralashtiradi va toʻgʻri javobning yangi oʻrnini qaytaradi."""
    order = list(range(len(question.options)))
    if shuffle:
        rng.shuffle(order)
    options = [question.options[i] for i in order]
    return options, order.index(question.answer)


def build_poll_texts(question: Question, number: int, total: int) -> Tuple[Optional[str], str]:
    """(oldindan yuboriladigan xabar yoki None, soʻrovnoma savoli). Eski interfeys."""
    head = f"{number}/{total}. "
    text = latex.plain(question.text)
    full = head + text
    if len(full) <= POLL_QUESTION_LIMIT:
        return None, escape(full)
    return f"<b>{head}</b>{escape(text)}", escape(head + "Javobni tanlang:")


@dataclass
class PollPlan:
    pre_text: Optional[str]  # savoldan oldingi xabar (HTML) yoki None
    image: Optional[bytes]  # formula rasmi
    question: str  # soʻrovnoma savoli (HTML, ≤300)
    options: List[str]  # soʻrovnoma variantlari (HTML, ≤100)
    correct: int
    explanation: Optional[str]


def plan_poll(question: Question, number: int, total: int, rng: random.Random, shuffle: bool = True,
              explanation: str = "", choose_label: str = "Javobni tanlang:") -> PollPlan:
    options, correct = shuffle_options(question, rng, shuffle)
    options = [latex.plain(o) for o in options]
    head = f"[{number}/{total}] "
    text = latex.plain(question.text)
    image = latex.render(question.text) if latex.has_formula(question.text) else None

    long_options = any(len(o) > POLL_OPTION_LIMIT for o in options)
    pre_parts: List[str] = []
    if len(head + text) <= POLL_QUESTION_LIMIT and not long_options:
        poll_q = head + text
    else:
        pre_parts.append(f"<b>{escape(head)}</b>{escape(text)}")
        poll_q = head + choose_label
    if long_options:
        # uzun variantlar matnda, soʻrovnomada esa faqat harflar
        pre_parts.append("\n".join(f"<b>{LETTERS[i]})</b> {escape(o)}" for i, o in enumerate(options)))
        poll_options = [LETTERS[i] for i in range(len(options))]
    else:
        poll_options = options
    expl = (explanation or "").strip()
    if len(expl) > EXPLANATION_LIMIT:
        expl = expl[: EXPLANATION_LIMIT - 1].rstrip() + "…"
    return PollPlan(
        pre_text="\n\n".join(pre_parts) if pre_parts else None,
        image=image,
        question=escape(poll_q),
        options=[escape(o) for o in poll_options],
        correct=correct,
        explanation=escape(expl) if expl else None,
    )
