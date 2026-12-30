"""Botdagi matnlar. Foydalanuvchi matnlari uch tilda — bot/i18n.py; admin matnlari oʻzbekcha."""
from datetime import datetime, timedelta, timezone
from html import escape
from typing import Optional

from bot.i18n import t

BOT_NAME = "AI Quiz Bot"
TASHKENT = timezone(timedelta(hours=5))

BTN_ADMIN = "⚙️ Admin panel"
# eski klaviaturalar (oldingi versiyalar) — bosilsa ham ishlaydi
LEGACY_START = {"🚀 Test boshlash", "Test boshlash"}
LEGACY_TOPIC = {"📂 Mavzu boʻyicha", "Mavzu boʻyicha"}
LEGACY_MISTAKES = {"🔁 Xatolar ustida ishlash", "Xatolar ustida ishlash"}
LEGACY_RESULTS = {"Natijalarim"}
LEGACY_HELP = {"Yordam"}
LEGACY_STOP = {"Testni toʻxtatish"}
LEGACY_SUBJECT = {"📚 Fanni tanlash"}

SHORT_DESCRIPTION = "Word/PDF testlarni quizga aylantiradi · AI tushuntirishlar · imtihon rejimi · guruhda musobaqa"
DESCRIPTION = (
    "AI Quiz Bot — imtihonlarga tayyorlanish uchun.\n\n"
    "📥 Word, PDF yoki matndan test yasaydi\n🤖 AI toʻgʻri javobni topadi va tushuntiradi\n"
    "📝 Imtihon rejimi, boʻlib va tasodifiy yechish\n👥 Guruhda musobaqa va reyting\n🏛 Universitetlar katalogi\n\n"
    "Boshlash uchun /start bosing."
)

# eski kod va testlar uchun (oʻzbekcha)
BTN_STOP = t("uz", "btn_stop")
BTN_HELP = t("uz", "btn_help")
BTN_RESULTS = t("uz", "btn_results")
BTN_MISTAKES = t("uz", "btn_mistakes")
REQUEST_SENT = t("uz", "request_sent")
REQUEST_WAITING = t("uz", "request_waiting")
ACCESS_EXPIRED = t("uz", "access_expired")
ACCESS_BLOCKED = t("uz", "access_blocked")
ACCESS_DENIED_ALERT = t("uz", "access_denied_alert")
REJECTED_NOTICE = t("uz", "rejected")
KICKED_NOTICE = t("uz", "kicked")


def local(dt: Optional[datetime], fmt: str = "%d.%m.%Y %H:%M") -> str:
    if dt is None:
        return "—"
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(TASHKENT).strftime(fmt)


def approved_notice(until: Optional[datetime], lang: str = "uz") -> str:
    term = t(lang, "approved_term", d=local(until, "%d.%m.%Y")) if until else ""
    return t(lang, "approved", term=term)


def grade(percent: int, lang: str = "uz") -> str:
    # OTMlardagi 100 ballik tizim boʻyicha
    if percent >= 86:
        return t(lang, "grade_5")
    if percent >= 71:
        return t(lang, "grade_4")
    if percent >= 56:
        return t(lang, "grade_3")
    return t(lang, "grade_2")


def duration(delta: timedelta, lang: str = "uz") -> str:
    sec = max(0, int(delta.total_seconds()))
    m, s = divmod(sec, 60)
    return t(lang, "dur_ms", m=m, s=s) if m else t(lang, "dur_s", s=s)


def result(title: str, total: int, answered: int, correct: int, spent: timedelta, stopped: bool,
           lang: str = "uz", mode: str = "normal", skipped: int = 0) -> str:
    if answered == 0:
        return t(lang, "result_none")
    percent = round(100 * correct / answered) if mode != "exam" else round(100 * correct / max(total, 1))
    head = t(lang, "result_exam") if mode == "exam" else t(lang, "result_stopped" if stopped else "result_done")
    lines = [
        f"<b>{head}</b> — {escape(title)}",
        "",
        t(lang, "r_correct", c=correct, a=answered if mode != "exam" else total, p=percent),
        t(lang, "r_grade", g=grade(percent, lang)),
        t(lang, "r_time", t=duration(spent, lang)),
    ]
    if stopped and answered < total:
        lines.append(t(lang, "r_partial", a=answered, n=total))
    if skipped:
        lines.append(t(lang, "r_skipped", n=skipped))
    wrong = answered - correct
    lines.append("")
    lines.append(t(lang, "r_wrong", n=wrong) if wrong else t(lang, "r_perfect"))
    return "\n".join(lines)


def summary(tests: int, answered: int, correct: int, percent: int, mistakes: int, recent, lang: str = "uz") -> str:
    if tests == 0:
        return t(lang, "summary_empty")
    lines = [t(lang, "summary", tests=tests, answered=answered, correct=correct, percent=percent, mistakes=mistakes)]
    for r in recent:
        p = round(100 * r.correct / r.answered) if r.answered else 0
        lines.append(f"{local(r.finished_at, '%d.%m %H:%M')} — {escape(r.title)}: {r.correct}/{r.answered} ({p}%)")
    return "\n".join(lines)


def quiz_started(title: str, total: int, lang: str = "uz", seconds: int = 0, minutes: int = 0) -> str:
    timer = t(lang, "timer_exam", m=minutes) if minutes else (t(lang, "timer_each", s=seconds) if seconds else "")
    return t(lang, "quiz_started", title=escape(title), n=total, timer=timer, stop=t(lang, "btn_stop"))


def test_card(test, lang: str, viewer_id: int) -> str:
    un = test.unanswered
    if test.owner_id is None:
        author = t(lang, "author_system")
    elif test.owner_id == viewer_id:
        author = t(lang, "author_you")
    else:
        author = "👤"
    return t(
        lang, "card", title=escape(test.title), n=test.total,
        unanswered=t(lang, "card_unanswered", n=un) if un else "",
        sec=t(lang, "sec_value", n=test.seconds) if test.seconds else t(lang, "sec_none"),
        shuffle=t(lang, "yes" if test.shuffle else "no"), author=author, plays=test.plays, id=test.id,
    )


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
