from typing import List, Optional

from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup, ReplyKeyboardRemove
from aiogram.utils.keyboard import InlineKeyboardBuilder

from bot import texts

REMOVE = ReplyKeyboardRemove()


class CountCb(CallbackData, prefix="cnt"):
    source: str  # all | hard | mis | wrong | t<idx>
    count: int  # 0 — hammasi


class TopicCb(CallbackData, prefix="top"):
    idx: int


class ActionCb(CallbackData, prefix="act"):
    name: str  # clear_mistakes | menu_test | menu_topic


class SubjectCb(CallbackData, prefix="sub"):
    slug: str


class AdminCb(CallbackData, prefix="adm"):
    # panel | list | view | ok | ext | no | kickq | kick
    action: str
    uid: int = 0
    days: int = 0
    kind: Optional[str] = None  # roʻyxat turi: approved | pending | blocked | active (boʻsh qiymat None boʻlib keladi)
    page: int = 0


def main_menu(user_id: int = 0) -> ReplyKeyboardMarkup:
    from bot.config import settings
    from bot.quiz.bank import get_catalog

    rows = [
        [KeyboardButton(text=texts.BTN_START), KeyboardButton(text=texts.BTN_TOPIC)],
        [KeyboardButton(text=texts.BTN_MISTAKES), KeyboardButton(text=texts.BTN_RESULTS)],
    ]
    last = [KeyboardButton(text=texts.BTN_HELP)]
    if get_catalog().multi:
        last.insert(0, KeyboardButton(text=texts.BTN_SUBJECT))
    rows.append(last)
    if user_id in settings.ADMIN_IDS:
        rows.append([KeyboardButton(text=texts.BTN_ADMIN)])
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)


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


def subjects(items: List[tuple], current: str = "") -> InlineKeyboardMarkup:
    """items: (slug, nom, savollar soni)."""
    b = InlineKeyboardBuilder()
    for slug, name, count in items:
        mark = "✅ " if slug == current else ""
        b.button(text=f"{mark}{name} ({count})", callback_data=SubjectCb(slug=slug))
    b.adjust(1)
    return b.as_markup()


# ---------- admin ----------

def admin_panel(c: dict) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text=f"⏳ Kutayotganlar ({c['pending'] + c['expired']})", callback_data=AdminCb(action="list", kind="pending"))
    b.button(text=f"✅ Ruxsat berilganlar ({c['approved'] + c['expired']})", callback_data=AdminCb(action="list", kind="approved"))
    b.button(text="🔥 Bugungi faollar", callback_data=AdminCb(action="list", kind="active"))
    b.button(text=f"🚫 Chiqarilganlar ({c['blocked']})", callback_data=AdminCb(action="list", kind="blocked"))
    b.button(text="🔄 Yangilash", callback_data=AdminCb(action="panel"))
    b.adjust(1)
    return b.as_markup()


def request_actions(uid: int) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="✅ Ruxsat (cheksiz)", callback_data=AdminCb(action="ok", uid=uid))
    b.button(text="📅 30 kun", callback_data=AdminCb(action="ok", uid=uid, days=30))
    b.button(text="❌ Rad etish", callback_data=AdminCb(action="no", uid=uid))
    b.adjust(1, 2)
    return b.as_markup()


def user_list(kind: str, uids: List[int], page: int, pages: int, first: int) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for i, uid in enumerate(uids, start=first):
        b.button(text=str(i), callback_data=AdminCb(action="view", uid=uid, kind=kind, page=page))
    nav = InlineKeyboardBuilder()
    if page > 0:
        nav.button(text="◀️", callback_data=AdminCb(action="list", kind=kind, page=page - 1))
    if page + 1 < pages:
        nav.button(text="▶️", callback_data=AdminCb(action="list", kind=kind, page=page + 1))
    nav.button(text="🔙 Panel", callback_data=AdminCb(action="panel"))
    b.adjust(5)
    nav.adjust(3)
    b.attach(nav)
    return b.as_markup()


def user_card(user, kind: str = "", page: int = 0, is_self: bool = False) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    uid = user.id
    back = dict(kind=kind, page=page)
    if is_self:
        pass
    elif user.status == "approved" and not user.expired:
        b.button(text="➕ 30 kun", callback_data=AdminCb(action="ext", uid=uid, days=30, **back))
        b.button(text="♾ Cheksiz", callback_data=AdminCb(action="ok", uid=uid, **back))
        b.button(text="🚫 Chiqarib tashlash", callback_data=AdminCb(action="kickq", uid=uid, **back))
    elif user.status == "blocked":
        b.button(text="✅ Qayta ruxsat berish", callback_data=AdminCb(action="ok", uid=uid, **back))
    else:  # kutmoqda yoki muddati tugagan
        b.button(text="✅ Ruxsat (cheksiz)", callback_data=AdminCb(action="ok", uid=uid, **back))
        b.button(text="📅 30 kun", callback_data=AdminCb(action="ok", uid=uid, days=30, **back))
        b.button(text="❌ Rad etish", callback_data=AdminCb(action="no", uid=uid, **back))
    if kind:
        b.button(text="🔙 Roʻyxatga", callback_data=AdminCb(action="list", kind=kind, page=page))
    b.adjust(2, 1, 1)
    return b.as_markup()


def confirm_kick(uid: int, kind: str, page: int) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="🚫 Ha, chiqarish", callback_data=AdminCb(action="kick", uid=uid, kind=kind, page=page))
    b.button(text="Bekor qilish", callback_data=AdminCb(action="view", uid=uid, kind=kind, page=page))
    b.adjust(2)
    return b.as_markup()
