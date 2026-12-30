from typing import List, Optional

from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup, ReplyKeyboardRemove
from aiogram.utils.keyboard import InlineKeyboardBuilder

from bot import texts
from bot.i18n import LANG_TITLES, LANGS, t

REMOVE = ReplyKeyboardRemove()


class CountCb(CallbackData, prefix="cnt"):
    source: str  # all | hard | mis | wrong | t<idx> | exam
    count: int  # 0 — hammasi


class TopicCb(CallbackData, prefix="top"):
    idx: int


class ActionCb(CallbackData, prefix="act"):
    name: str  # clear_mistakes | menu_test | menu_topic | menu | ready


class SubjectCb(CallbackData, prefix="sub"):
    slug: str


class TestCb(CallbackData, prefix="t"):
    a: str  # amal
    id: int
    n: int = 0
    m: int = 0


class GroupCb(CallbackData, prefix="g"):
    a: str  # go | stop
    n: int = 0


class CatCb(CallbackData, prefix="cat"):
    a: str  # open | add | ren | del | delok | put
    node: int = 0
    test: int = 0


class LangCb(CallbackData, prefix="lang"):
    code: str


class ProCb(CallbackData, prefix="pro"):
    plan: Optional[str] = None
    cur: Optional[str] = None


class AdminCb(CallbackData, prefix="adm"):
    # panel | list | view | ok | ext | no | kickq | kick
    action: str
    uid: int = 0
    days: int = 0
    kind: Optional[str] = None  # roʻyxat turi: approved | pending | blocked | active (boʻsh qiymat None boʻlib keladi)
    page: int = 0


def main_menu(user_id: int = 0, lang: str = "uz") -> ReplyKeyboardMarkup:
    from bot.config import settings

    def k(key):
        return KeyboardButton(text=t(lang, key))

    rows = [
        [k("btn_catalog"), k("btn_create")],
        [k("btn_my"), k("btn_ready")],
        [k("btn_mistakes"), k("btn_results")],
        [k("btn_pro"), k("btn_settings"), k("btn_help")],
    ]
    if user_id in settings.ADMIN_IDS:
        rows.append([KeyboardButton(text=texts.BTN_ADMIN)])
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True, input_field_placeholder="📎 Test fayli yoki matni…")


def quiz_menu(lang: str = "uz") -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text=t(lang, "btn_stop"))]], resize_keyboard=True)


def _count_buttons(b: InlineKeyboardBuilder, source: str, available: int, lang: str, steps=(10, 20, 30, 50)) -> None:
    shown = [n for n in steps if n < available]
    for n in shown:
        b.button(text=t(lang, "count_option", n=n), callback_data=CountCb(source=source, count=n))
    b.button(text=t(lang, "all_option", n=available), callback_data=CountCb(source=source, count=0))
    b.adjust(*([len(shown)] if shown else []), 1)


def ready_menu(lang: str, multi: bool) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text=t(lang, "rb_mixed"), callback_data=ActionCb(name="menu_test"))
    b.button(text=t(lang, "rb_topic"), callback_data=ActionCb(name="menu_topic"))
    b.button(text=t(lang, "rb_hard"), callback_data=CountCb(source="hard", count=20))
    b.button(text=t(lang, "rb_exam"), callback_data=CountCb(source="exam", count=25))
    if multi:
        b.button(text="📚 " + t(lang, "choose_subject").replace("📚 ", ""), callback_data=ActionCb(name="subjects"))
    b.adjust(2, 1, 1, 1)
    return b.as_markup()


def count_all(total: int, hard: int, lang: str = "uz") -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    _count_buttons(b, "all", total, lang)
    return b.as_markup()


def count_simple(source: str, available: int, lang: str = "uz") -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    _count_buttons(b, source, available, lang, steps=(10, 20))
    return b.as_markup()


def topics(items: List[tuple]) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for idx, (name, count) in enumerate(items):
        b.button(text=f"{name} ({count})", callback_data=TopicCb(idx=idx))
    b.adjust(1)
    return b.as_markup()


def mistakes(count: int, lang: str = "uz") -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    _count_buttons(b, "mis", count, lang, steps=(10, 20))
    extra = InlineKeyboardBuilder()
    extra.button(text=t(lang, "mistakes_clear"), callback_data=ActionCb(name="clear_mistakes"))
    b.attach(extra)
    return b.as_markup()


def after_result(wrong: int, lang: str = "uz", test_id: Optional[int] = None) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    if wrong:
        b.button(text=t(lang, "ab_retry_wrong", n=wrong), callback_data=CountCb(source="wrong", count=0))
    if test_id:
        b.button(text=t(lang, "ab_again"), callback_data=TestCb(a="play", id=test_id))
    else:
        b.button(text=t(lang, "ab_again"), callback_data=ActionCb(name="ready"))
    b.button(text=t(lang, "ab_menu"), callback_data=ActionCb(name="menu"))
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


# ---------- testlar ----------

def test_card(test, lang: str, viewer_id: int, is_admin: bool, bot_username: str, ai_on: bool) -> InlineKeyboardMarkup:
    from urllib.parse import quote

    tid = test.id
    owner = test.owner_id == viewer_id or (test.owner_id is None and is_admin)
    b = InlineKeyboardBuilder()
    sizes = []
    if test.total - test.unanswered > 0:
        b.button(text=t(lang, "tb_play"), callback_data=TestCb(a="play", id=tid))
        sizes.append(1)
    if test.unanswered and owner:
        if ai_on:
            b.button(text=t(lang, "tb_ai_solve"), callback_data=TestCb(a="ai", id=tid))
            sizes.append(1)
        b.button(text=t(lang, "tb_fix"), callback_data=TestCb(a="fix", id=tid))
        sizes.append(1)
    elif owner and ai_on and any(not q.get("e") for q in test.questions):
        b.button(text=t(lang, "tb_ai_explain"), callback_data=TestCb(a="aiex", id=tid))
        sizes.append(1)
    link = f"https://t.me/{bot_username}?start=t_{tid}"
    b.button(text=t(lang, "tb_group"), url=f"https://t.me/{bot_username}?startgroup=q_{tid}")
    b.button(text=t(lang, "tb_share"), url=f"https://t.me/share/url?url={quote(link)}&text={quote(t(lang, 'share_text') + ' ' + test.title)}")
    sizes.append(2)
    if not owner:
        b.button(text=t(lang, "tb_copy"), callback_data=TestCb(a="copy", id=tid))
    b.button(text=t(lang, "tb_html"), callback_data=TestCb(a="html", id=tid))
    sizes.append(2 if not owner else 1)
    if owner:
        b.button(text=t(lang, "tb_settings"), callback_data=TestCb(a="set", id=tid))
        b.button(text=t(lang, "tb_stats"), callback_data=TestCb(a="stats", id=tid))
        sizes.append(2)
        if is_admin:
            b.button(text=t(lang, "tb_catalog"), callback_data=CatCb(a="open", test=tid))
            sizes.append(1)
        b.button(text=t(lang, "tb_delete"), callback_data=TestCb(a="del", id=tid))
        sizes.append(1)
    elif is_admin:
        b.button(text=t(lang, "tb_stats"), callback_data=TestCb(a="stats", id=tid))
        sizes.append(1)
    b.adjust(*sizes)
    return b.as_markup()


def modes(test_id: int, lang: str) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text=t(lang, "m_full"), callback_data=TestCb(a="full", id=test_id))
    b.button(text=t(lang, "m_range"), callback_data=TestCb(a="range", id=test_id))
    b.button(text=t(lang, "m_random"), callback_data=TestCb(a="rand", id=test_id))
    b.button(text=t(lang, "m_exam"), callback_data=TestCb(a="exam", id=test_id))
    b.button(text=t(lang, "btn_back"), callback_data=TestCb(a="card", id=test_id))
    b.adjust(2, 2, 1)
    return b.as_markup()


def ranges(test_id: int, total: int, lang: str, step: int = 25) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    count = 0
    for start in range(1, total + 1, step):
        end = min(total, start + step - 1)
        b.button(text=f"{start}–{end}", callback_data=TestCb(a="rng", id=test_id, n=start, m=end))
        count += 1
        if count >= 24:
            break
    b.button(text=t(lang, "btn_back"), callback_data=TestCb(a="play", id=test_id))
    b.adjust(*([3] * ((count + 2) // 3)), 1)
    return b.as_markup()


def randoms(test_id: int, total: int, lang: str) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    shown = [n for n in (10, 20, 30, 50, 100) if n < total]
    for n in shown:
        b.button(text=t(lang, "count_option", n=n), callback_data=TestCb(a="rnd", id=test_id, n=n))
    b.button(text=t(lang, "all_option", n=total), callback_data=TestCb(a="rnd", id=test_id, n=0))
    b.button(text=t(lang, "btn_back"), callback_data=TestCb(a="play", id=test_id))
    b.adjust(*([3] * ((len(shown) + 2) // 3)), 1, 1)
    return b.as_markup()


EXAMS = ((10, 12), (25, 30), (50, 60))


def exams(test_id: int, total: int, lang: str) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for n, m in EXAMS:
        if n <= total:
            b.button(text=t(lang, "exam_option", n=n, m=m), callback_data=TestCb(a="exm", id=test_id, n=n, m=m))
    if total < EXAMS[0][0]:
        b.button(text=t(lang, "exam_option", n=total, m=max(2, round(total * 1.2))),
                 callback_data=TestCb(a="exm", id=test_id, n=total, m=max(2, round(total * 1.2))))
    b.button(text=t(lang, "btn_back"), callback_data=TestCb(a="play", id=test_id))
    b.adjust(1)
    return b.as_markup()


SECONDS = (0, 15, 30, 45, 60, 120)


def test_settings(test, lang: str) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for s in SECONDS:
        label = ("✅ " if test.seconds == s else "") + ("∞" if s == 0 else f"{s}s")
        b.button(text=label, callback_data=TestCb(a="sec", id=test.id, n=s))
    b.button(text=t(lang, "set_shuffle_on" if test.shuffle else "set_shuffle_off"), callback_data=TestCb(a="shuf", id=test.id))
    b.button(text=t(lang, "set_rename"), callback_data=TestCb(a="ren", id=test.id))
    b.button(text=t(lang, "btn_back"), callback_data=TestCb(a="card", id=test.id))
    b.adjust(6, 1, 1, 1)
    return b.as_markup()


def confirm_delete(test_id: int, lang: str) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text=t(lang, "btn_yes_delete"), callback_data=TestCb(a="delok", id=test_id))
    b.button(text=t(lang, "btn_cancel"), callback_data=TestCb(a="card", id=test_id))
    b.adjust(2)
    return b.as_markup()


def my_tests(tests, lang: str) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for x in tests:
        warn = " ⚠️" if x.unanswered else ""
        b.button(text=f"📝 {x.title[:40]} · {x.total}{warn}", callback_data=TestCb(a="card", id=x.id))
    b.button(text=t(lang, "btn_create"), callback_data=ActionCb(name="create"))
    b.adjust(1)
    return b.as_markup()


def created(test, lang: str, ai_on: bool) -> Optional[InlineKeyboardMarkup]:
    if not test.unanswered:
        return None
    b = InlineKeyboardBuilder()
    if ai_on:
        b.button(text=t(lang, "tb_ai_solve"), callback_data=TestCb(a="ai", id=test.id))
    b.button(text=t(lang, "tb_fix"), callback_data=TestCb(a="fix", id=test.id))
    if test.total - test.unanswered > 0:
        b.button(text=t(lang, "only_answered"), callback_data=TestCb(a="play", id=test.id))
    b.adjust(1)
    return b.as_markup()


# ---------- guruh ----------

def group_lobby(total: int, lang: str) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    shown = [n for n in (10, 20, 30) if n < total]
    for n in shown:
        b.button(text=t(lang, "g_start_n", n=n), callback_data=GroupCb(a="go", n=n))
    b.button(text=t(lang, "g_start_all", n=total), callback_data=GroupCb(a="go", n=0))
    b.button(text="⛔", callback_data=GroupCb(a="stop"))
    b.adjust(*([len(shown)] if shown else []), 2)
    return b.as_markup()


# ---------- katalog ----------

def catalog(nodes, tests, lang: str, node_id: int, parent_id: Optional[int], is_admin: bool,
            pick_test: int = 0) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for n in nodes:
        b.button(text=f"📁 {n.title}", callback_data=CatCb(a="open", node=n.id, test=pick_test))
    if not pick_test:
        for x in tests:
            b.button(text=f"📝 {x.title[:44]} · {x.total}", callback_data=TestCb(a="card", id=x.id))
    rows = [1] * (len(nodes) + (0 if pick_test else len(tests)))
    if is_admin:
        if pick_test and node_id:
            b.button(text="📌 Shu yerga joylash", callback_data=CatCb(a="put", node=node_id, test=pick_test))
            rows.append(1)
        b.button(text="➕ Boʻlim", callback_data=CatCb(a="add", node=node_id, test=pick_test))
        extra = 1
        if node_id and not pick_test:
            b.button(text="✏️", callback_data=CatCb(a="ren", node=node_id))
            b.button(text="🗑", callback_data=CatCb(a="del", node=node_id))
            extra = 3
        rows.append(extra)
    if node_id:
        b.button(text=t(lang, "btn_back"), callback_data=CatCb(a="open", node=parent_id or 0, test=pick_test))
        rows.append(1)
    b.adjust(*rows)
    return b.as_markup()


# ---------- sozlamalar va obuna ----------

def settings_kb(lang: str, multi: bool) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for code in LANGS:
        mark = "✅ " if code == lang else ""
        b.button(text=mark + LANG_TITLES[code], callback_data=LangCb(code=code))
    b.button(text=t(lang, "btn_pro"), callback_data=ProCb())
    if multi:
        b.button(text="📚", callback_data=ActionCb(name="subjects"))
    b.adjust(3, 2 if multi else 1)
    return b.as_markup()


def plans(lang: str, card: bool) -> InlineKeyboardMarkup:
    from bot.services.payments import PLANS, price_label

    b = InlineKeyboardBuilder()
    for code, plan in PLANS.items():
        name = t(lang, f"plan_{code}")
        b.button(text=f"⭐ {name} — {price_label(plan, 'XTR')}", callback_data=ProCb(plan=code, cur="XTR"))
        if card:
            b.button(text=f"💳 {name} — {price_label(plan, 'UZS')}", callback_data=ProCb(plan=code, cur="UZS"))
    b.adjust(2 if card else 1)
    return b.as_markup()


def buy_button(lang: str) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text=t(lang, "btn_pro"), callback_data=ProCb())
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
