"""Botdagi barcha matnlar (HTML)."""
from datetime import timedelta
from html import escape

BOT_NAME = "Diskret matematika test"

BTN_START = "Test boshlash"
BTN_TOPIC = "Mavzu boʻyicha"
BTN_MISTAKES = "Xatolar ustida ishlash"
BTN_RESULTS = "Natijalarim"
BTN_HELP = "Yordam"
BTN_STOP = "Testni toʻxtatish"

SHORT_DESCRIPTION = "Diskret matematika (2-kurs) testlariga tayyorlanish: 450 ta savol, 11 ta mavzu."
DESCRIPTION = (
    "Diskret matematika fanidan yakuniy testga tayyorlanish boti.\n\n"
    "450 ta savol: toʻplamlar, mantiq, kombinatorika, graflar, ehtimollar va boshqalar. "
    "Savollar Telegram quiz koʻrinishida beriladi, oxirida ball va xatolar koʻrsatiladi."
)


def welcome(name: str, total: int, topics: int) -> str:
    return (
        f"Assalomu alaykum, {escape(name)}!\n\n"
        f"Bu bot diskret matematika (2-kurs) testiga tayyorlanish uchun. "
        f"Bazada <b>{total}</b> ta savol, <b>{topics}</b> ta mavzu bor.\n\n"
        f"<b>{BTN_START}</b> — barcha mavzulardan aralash savollar.\n"
        f"<b>{BTN_TOPIC}</b> — bitta mavzuni chuqur ishlash.\n"
        f"<b>{BTN_MISTAKES}</b> — avval xato qilgan savollaringiz qayta beriladi.\n\n"
        "Pastdagi menyudan tanlang."
    )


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
    "/stop — joriy testni toʻxtatish\n\n"
    "Savollardagi belgilar: ? — oson, ?? — oʻrta, ??? — qiyin (PDF'dagidek)."
)

CHOOSE_COUNT_ALL = "Nechta savol boʻlsin? Savollar barcha mavzulardan aralash tanlanadi."
CHOOSE_TOPIC = "Mavzuni tanlang (qavs ichida — savollar soni):"
NO_MISTAKES = (
    "Hozircha xatolar roʻyxati boʻsh. Test ishlang — xato qilgan savollaringiz shu yerga tushadi."
)
MISTAKES_CLEARED = "Xatolar roʻyxati tozalandi."
NO_ACTIVE_QUIZ = "Hozir faol test yoʻq. Menyudan test turini tanlang."
TIME_IS_UP = "Vaqt tugadi, bu savol xato deb hisoblandi."
NEXT_STEP = "Keyingi qadam:"


def choose_count_topic(topic: str, count: int) -> str:
    return f"<b>{escape(topic)}</b> — {count} ta savol. Nechtasini ishlaysiz?"


def choose_count_mistakes(count: int) -> str:
    return (
        f"Xatolar roʻyxatida <b>{count}</b> ta savol bor. "
        "Koʻp xato qilinganlari birinchi beriladi. Nechtasini ishlaysiz?"
    )


def quiz_started(title: str, total: int, seconds: int) -> str:
    timer = f" Har bir savolga {seconds} soniya beriladi." if seconds else ""
    return (
        f"<b>{escape(title)}</b>: {total} ta savol.{timer}\n"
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
    head = "Test toʻxtatildi" if stopped else "Test yakunlandi"
    lines = [
        f"<b>{head}</b> — {escape(title)}",
        "",
        f"Toʻgʻri javoblar: <b>{correct}</b> / {answered} ({percent}%)",
        f"Baho: <b>{grade(percent)}</b>",
        f"Sarflangan vaqt: {_duration(spent)}",
    ]
    if stopped and answered < total:
        lines.append(f"Javob berilgan savollar: {answered} / {total}")
    wrong = answered - correct
    if wrong:
        lines += ["", f"Xato qilingan {wrong} ta savol «{BTN_MISTAKES}» boʻlimiga saqlandi."]
    else:
        lines += ["", "Birorta ham xato yoʻq, barakalla!"]
    return "\n".join(lines)


def summary(tests: int, answered: int, correct: int, percent: int, mistakes: int, recent) -> str:
    if tests == 0:
        return "Hali birorta test ishlanmagan. «Test boshlash» tugmasidan boshlang."
    lines = [
        "<b>Natijalaringiz</b>",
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
        when = r.finished_at.strftime("%d.%m %H:%M")
        lines.append(f"{when} — {escape(r.title)}: {r.correct}/{r.answered} ({p}%)")
    return "\n".join(lines)


def admin_stats(users: int, tests: int, answers: int, today_tests: int, questions: int) -> str:
    return (
        "<b>Bot statistikasi</b>\n\n"
        f"Foydalanuvchilar: {users}\n"
        f"Ishlangan testlar: {tests} (bugun: {today_tests})\n"
        f"Berilgan javoblar: {answers}\n"
        f"Bazadagi savollar: {questions}"
    )
