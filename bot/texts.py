"""Botdagi barcha matnlar (HTML)."""
from datetime import datetime, timedelta, timezone
from html import escape
from typing import Iterable, Optional

BOT_NAME = "AI Quiz Bot"
TASHKENT = timezone(timedelta(hours=5))

BTN_START = "🚀 Test boshlash"
BTN_TOPIC = "📂 Mavzu boʻyicha"
BTN_MISTAKES = "🔁 Xatolar ustida ishlash"
BTN_RESULTS = "📊 Natijalarim"
BTN_HELP = "ℹ️ Yordam"
BTN_STOP = "⛔ Testni toʻxtatish"
BTN_SUBJECT = "📚 Fanni tanlash"
BTN_ADMIN = "⚙️ Admin panel"

# eski klaviatura qolgan foydalanuvchilar uchun (emoji'siz tugmalar)
LEGACY = {
    BTN_START: "Test boshlash",
    BTN_TOPIC: "Mavzu boʻyicha",
    BTN_MISTAKES: "Xatolar ustida ishlash",
    BTN_RESULTS: "Natijalarim",
    BTN_HELP: "Yordam",
    BTN_STOP: "Testni toʻxtatish",
}

SHORT_DESCRIPTION = "Fanlar boʻyicha testlar: quiz-savollar, ball, baho va xatolar ustida ishlash."
DESCRIPTION = (
    "AI Quiz Bot — imtihon va yakuniy testlarga tayyorlanish uchun.\n\n"
    "Savollar Telegram quiz koʻrinishida beriladi, oxirida ball, baho va xatolar koʻrsatiladi. "
    "Botdan foydalanish admin ruxsati bilan: /start bosing va ruxsatni kuting."
)


def local(dt: Optional[datetime], fmt: str = "%d.%m.%Y %H:%M") -> str:
    if dt is None:
        return "—"
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(TASHKENT).strftime(fmt)


def welcome(name: str, subjects: Iterable[tuple]) -> str:
    """subjects: (nom, savollar soni, mavzular soni)."""
    lines = [
        f"👋 Assalomu alaykum, <b>{escape(name)}</b>!",
        "",
        "<b>AI Quiz Bot</b> — testlarga tayyorlanish uchun.",
        "",
        "📚 <b>Fanlar:</b>",
    ]
    for title, total, topics in subjects:
        lines.append(f"• {escape(title)} — {total} ta savol, {topics} ta mavzu")
    lines += [
        "",
        f"<b>{BTN_START}</b> — aralash savollar",
        f"<b>{BTN_TOPIC}</b> — bitta mavzuni chuqur ishlash",
        f"<b>{BTN_MISTAKES}</b> — xato qilgan savollaringiz",
        "",
        "Pastdagi menyudan tanlang 👇",
    ]
    return "\n".join(lines)


HELP = (
    "<b>Qanday ishlaydi</b>\n\n"
    "1. Test turini va savollar sonini tanlang.\n"
    "2. Har bir savol quiz-soʻrovnoma boʻlib keladi: variantni bosing — "
    "toʻgʻri javob yashil, xato qizil boʻlib koʻrinadi va keyingi savol oʻzi keladi.\n"
    "3. Variantlar har safar aralashtiriladi, shuning uchun javobni joyidan emas, mazmunidan eslab qoling.\n"
    "4. Xato qilingan savollar saqlanadi. Ularni <b>Xatolar ustida ishlash</b> boʻlimida qayta yeching — "
    "toʻgʻri topganingiz roʻyxatdan oʻchadi.\n\n"
    "<b>Buyruqlar</b>\n"
    "/test — aralash test\n"
    "/mavzu — mavzu boʻyicha test\n"
    "/xatolar — xatolar ustida ishlash\n"
    "/natijalar — natijalarim\n"
    "/fan — fanni tanlash\n"
    "/stop — joriy testni toʻxtatish\n\n"
    "Savollardagi belgilar: ? — oson, ?? — oʻrta, ??? — qiyin."
)

CHOOSE_COUNT_ALL = "Nechta savol boʻlsin? Savollar barcha mavzulardan aralash tanlanadi."
CHOOSE_TOPIC = "Mavzuni tanlang (qavs ichida — savollar soni):"
CHOOSE_SUBJECT = "📚 Qaysi fandan test ishlaysiz?"
NO_MISTAKES = (
    "Hozircha xatolar roʻyxati boʻsh. Test ishlang — xato qilgan savollaringiz shu yerga tushadi."
)
MISTAKES_CLEARED = "Xatolar roʻyxati tozalandi."
NO_ACTIVE_QUIZ = "Hozir faol test yoʻq. Menyudan test turini tanlang."
NEXT_STEP = "Keyingi qadam:"


def subject_chosen(name: str) -> str:
    return f"✅ Fan tanlandi: <b>{escape(name)}</b>"


# ---------- ruxsat ----------

REQUEST_SENT = (
    "👋 Assalomu alaykum!\n\n"
    "<b>AI Quiz Bot</b>dan foydalanish uchun admin ruxsati kerak.\n"
    "✉️ Soʻrovingiz adminga yuborildi. Ruxsat berilishi bilan shu yerga xabar keladi."
)
REQUEST_WAITING = "⏳ Soʻrovingiz admin tomonidan koʻrib chiqilmoqda. Ruxsat berilgach, xabar keladi."
ACCESS_EXPIRED = (
    "⌛ Botdan foydalanish muddatingiz tugadi.\n"
    "Adminga uzaytirish soʻrovi yuborildi. Ruxsat berilgach, xabar keladi."
)
ACCESS_BLOCKED = "🚫 Sizga botdan foydalanish ruxsati berilmagan."
ACCESS_DENIED_ALERT = "Botdan foydalanish uchun admin ruxsati kerak."
REJECTED_NOTICE = "❌ Botdan foydalanish soʻrovingiz rad etildi."
KICKED_NOTICE = "🚫 Siz botdan chiqarildingiz. Endi botdan foydalana olmaysiz."


def approved_notice(until: Optional[datetime]) -> str:
    term = f"\n📅 Muddat: <b>{local(until, '%d.%m.%Y')}</b> gacha" if until else ""
    return f"✅ <b>Sizga ruxsat berildi!</b>{term}\n\nBotdan foydalanishingiz mumkin. Omad! 🍀"


# ---------- test ----------

def choose_count_topic(topic: str, count: int) -> str:
    return f"<b>{escape(topic)}</b> — {count} ta savol. Nechtasini ishlaysiz?"


def choose_count_mistakes(count: int) -> str:
    return (
        f"Xatolar roʻyxatida <b>{count}</b> ta savol bor. "
        "Koʻp xato qilinganlari birinchi beriladi. Nechtasini ishlaysiz?"
    )


def quiz_started(title: str, total: int) -> str:
    return (
        f"📝 <b>{escape(title)}</b>: {total} ta savol.\n"
        f"Toʻxtatish uchun pastdagi «{BTN_STOP}» tugmasini bosing."
    )


def grade(percent: int) -> str:
    # OTMlardagi 100 ballik tizim boʻyicha
    if percent >= 86:
        return "aʼlo (5)"
    if percent >= 71:
        return "yaxshi (4)"
    if percent >= 56:
        return "qoniqarli (3)"
    return "qoniqarsiz (2)"


def _duration(delta: timedelta) -> str:
    sec = int(delta.total_seconds())
    m, s = divmod(sec, 60)
    return f"{m} daq {s} soniya" if m else f"{s} soniya"


def result(title: str, total: int, answered: int, correct: int, spent: timedelta, stopped: bool) -> str:
    if answered == 0:
        return "Test toʻxtatildi. Birorta savolga javob berilmadi."
    percent = round(100 * correct / answered)
    head = "Test toʻxtatildi" if stopped else "🏁 Test yakunlandi"
    lines = [
        f"<b>{head}</b> — {escape(title)}",
        "",
        f"✅ Toʻgʻri javoblar: <b>{correct}</b> / {answered} ({percent}%)",
        f"🎓 Baho: <b>{grade(percent)}</b>",
        f"⏱ Sarflangan vaqt: {_duration(spent)}",
    ]
    if stopped and answered < total:
        lines.append(f"Javob berilgan savollar: {answered} / {total}")
    wrong = answered - correct
    if wrong:
        lines += ["", f"Xato qilingan {wrong} ta savol «{BTN_MISTAKES}» boʻlimiga saqlandi."]
    else:
        lines += ["", "Birorta ham xato yoʻq, barakalla! 🎉"]
    return "\n".join(lines)


def summary(tests: int, answered: int, correct: int, percent: int, mistakes: int, recent) -> str:
    if tests == 0:
        return "Hali birorta test ishlanmagan. «Test boshlash» tugmasidan boshlang."
    lines = [
        "📊 <b>Natijalaringiz</b>",
        "",
        f"Ishlangan testlar: {tests}",
        f"Javob berilgan savollar: {answered}",
        f"Toʻgʻri javoblar: {correct} ({percent}%)",
        f"Xatolar roʻyxatida: {mistakes} ta savol",
        "",
        "<b>Oxirgi testlar</b>",
    ]
    for r in recent:
        p = round(100 * r.correct / r.answered) if r.answered else 0
        lines.append(f"{local(r.finished_at, '%d.%m %H:%M')} — {escape(r.title)}: {r.correct}/{r.answered} ({p}%)")
    return "\n".join(lines)


# ---------- admin ----------

STATUS_LABELS = {"approved": "✅ Ruxsat bor", "pending": "⏳ Kutmoqda", "blocked": "🚫 Chiqarilgan"}
LIST_TITLES = {
    "approved": "✅ Ruxsat berilganlar",
    "pending": "⏳ Ruxsat kutayotganlar",
    "blocked": "🚫 Chiqarilganlar",
    "active": "🔥 Oxirgi 24 soatda faollar",
}


def user_link(user) -> str:
    name = escape(user.full_name.strip() or "Nomsiz")
    return f'<a href="tg://user?id={user.id}">{name}</a>'


def user_short(user) -> str:
    return f"{user_link(user)}" + (f" @{escape(user.username)}" if user.username else "")


def status_label(user) -> str:
    if user.expired:
        return "⌛ Muddati tugagan"
    return STATUS_LABELS.get(user.status, user.status)


def admin_panel(c: dict, tests: int, answers: int, today_tests: int, questions: int, subjects: int) -> str:
    return (
        "⚙️ <b>Admin panel</b>\n\n"
        f"👥 Jami foydalanuvchilar: <b>{c['all']}</b>\n"
        f"✅ Ruxsat berilgan: {c['approved']}\n"
        f"⏳ Ruxsat kutayotgan: {c['pending']}\n"
        f"⌛ Muddati tugagan: {c['expired']}\n"
        f"🚫 Chiqarilgan: {c['blocked']}\n\n"
        f"📝 Ishlangan testlar: {tests} (bugun: {today_tests})\n"
        f"✍️ Berilgan javoblar: {answers}\n"
        f"📚 Fanlar: {subjects}, savollar: {questions}\n\n"
        "Foydalanuvchini topish: <code>/user ID</code> yoki <code>/user @username</code>"
    )


def access_request(user, expired: bool = False) -> str:
    head = "⌛ <b>Muddati tugadi — uzaytirish soʻrovi</b>" if expired else "🆕 <b>Yangi foydalanuvchi ruxsat soʻramoqda</b>"
    return (
        f"{head}\n\n"
        f"👤 {user_link(user)}\n"
        f"🔗 Username: {('@' + escape(user.username)) if user.username else 'yoʻq'}\n"
        f"🆔 ID: <code>{user.id}</code>\n"
        f"🕒 Kirgan vaqti: {local(user.created_at)}"
    )


def user_card(row) -> str:
    u = row.user
    if u.status == "approved":
        term = f"{local(u.access_until, '%d.%m.%Y')} gacha" if u.access_until else "cheksiz"
    else:
        term = "—"
    return (
        f"👤 <b>{user_link(u)}</b>\n\n"
        f"🔗 Username: {('@' + escape(u.username)) if u.username else 'yoʻq'}\n"
        f"🆔 ID: <code>{u.id}</code>\n"
        f"📌 Holati: {status_label(u)}\n"
        f"📅 Ruxsat muddati: {term}\n"
        f"🕒 Birinchi kirgan: {local(u.created_at)}\n"
        f"👁 Oxirgi faollik: {local(u.last_seen_at)}\n\n"
        f"📝 Testlar: {row.tests}, javoblar: {row.answered}, toʻgʻri: {row.correct} ({row.percent}%)"
    )


def user_list(kind: str, rows, total: int, page: int, page_size: int) -> str:
    title = LIST_TITLES.get(kind, kind)
    if not rows:
        return f"<b>{title}</b>\n\nRoʻyxat boʻsh."
    pages = (total + page_size - 1) // page_size
    lines = [f"<b>{title}</b> — {total} ta" + (f" (sahifa {page + 1}/{pages})" if pages > 1 else ""), ""]
    for i, r in enumerate(rows, start=page * page_size + 1):
        u = r.user
        extra = f"{r.tests} test, {r.percent}%" if r.tests else "test ishlamagan"
        mark = " ⌛" if u.expired else ""
        lines.append(f"{i}. {user_short(u)}{mark} — {extra} · {local(u.last_seen_at, '%d.%m %H:%M')}")
    lines += ["", "Batafsil koʻrish va boshqarish uchun raqamni bosing."]
    return "\n".join(lines)


def confirm_kick(user) -> str:
    return f"{user_short(user)} botdan chiqarib tashlansinmi?\nUnga xabar boradi va botdan foydalana olmaydi."


def admin_done(action: str, user) -> str:
    return f"{action}: {user_short(user)}"
