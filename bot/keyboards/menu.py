from typing import List

from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from bot import texts


class CountCb(CallbackData, prefix="cnt"):
    source: str  # all | hard | mis | wrong | t<idx>
    count: int  # 0 — hammasi


class TopicCb(CallbackData, prefix="top"):
    idx: int


class ActionCb(CallbackData, prefix="act"):
    name: str  # clear_mistakes | menu_test | menu_topic


def main_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=texts.BTN_START), KeyboardButton(text=texts.BTN_TOPIC)],
            [KeyboardButton(text=texts.BTN_MISTAKES), KeyboardButton(text=texts.BTN_RESULTS)],
            [KeyboardButton(text=texts.BTN_HELP)],
        ],
        resize_keyboard=True,
    )


def quiz_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text=texts.BTN_STOP)]], resize_keyboard=True)


def _count_buttons(b: InlineKeyboardBuilder, source: str, available: int, steps=(10, 20, 30, 50)) -> None:
    shown = [n for n in steps if n < available]
    for n in shown:
        b.button(text=f"{n} ta", callback_data=CountCb(source=source, count=n))
    b.button(text=f"Hammasi ({available})", callback_data=CountCb(source=source, count=0))
    b.adjust(*([len(shown)] if shown else []), 1)


def count_all(total: int, hard: int) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    _count_buttons(b, "all", total)
    hard_b = InlineKeyboardBuilder()
    hard_b.button(text=f"Faqat oʻrta va qiyin savollar (20 ta, jami {hard})", callback_data=CountCb(source="hard", count=20))
    b.attach(hard_b)
    return b.as_markup()


def count_simple(source: str, available: int) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    _count_buttons(b, source, available, steps=(10, 20))
    return b.as_markup()


def topics(items: List[tuple]) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for idx, (name, count) in enumerate(items):
        b.button(text=f"{name} ({count})", callback_data=TopicCb(idx=idx))
    b.adjust(1)
    return b.as_markup()


def mistakes(count: int) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    _count_buttons(b, "mis", count, steps=(10, 20))
    extra = InlineKeyboardBuilder()
    extra.button(text="Roʻyxatni tozalash", callback_data=ActionCb(name="clear_mistakes"))
    b.attach(extra)
    return b.as_markup()


def after_result(wrong: int) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    if wrong:
        b.button(text=f"Shu testdagi xatolarni qayta ishlash ({wrong})", callback_data=CountCb(source="wrong", count=0))
    b.button(text="Yangi aralash test", callback_data=ActionCb(name="menu_test"))
    b.button(text="Mavzu tanlash", callback_data=ActionCb(name="menu_topic"))
    b.adjust(1)
    return b.as_markup()
