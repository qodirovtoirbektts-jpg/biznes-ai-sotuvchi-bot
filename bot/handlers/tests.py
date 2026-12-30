"""Foydalanuvchi testlari: fayl/matndan yaratish, kartochka, rejimlar, AI, katalog."""
import logging
import random
import re
from html import escape
from pathlib import Path
from typing import Optional

from aiogram import Bot, F, Router
from aiogram.types import BufferedInputFile, CallbackQuery, Message

from bot import texts
from bot.config import settings
from bot.database.models import Test, User
from bot.handlers.filters import btn, lang_of
from bot.i18n import t
from bot.keyboards import menu
from bot.keyboards.menu import ActionCb, CatCb, TestCb
from bot.quiz.importer import SUPPORTED, parse_text, read_file, to_text
from bot.quiz.offline import build_html
from bot.services import ai
from bot.services.access import access
from bot.services.tests_repo import tests_repo

router = Router(name="tests")
router.message.filter(F.chat.type == "private")
log = logging.getLogger(__name__)
_rng = random.SystemRandom()

MAX_FILE = 10 * 1024 * 1024
AI_MAX = 150  # bir martada AI yechadigan savollar
_FIX_NAME = re.compile(r"#(\d+)\)?\.txt$", re.I)


async def _me(bot: Bot) -> str:
    me = await bot.me()
    return me.username or "Ai_sotuvchii_bot"


def _can_edit(test: Test, user_id: int, is_admin: bool) -> bool:
    return test.owner_id == user_id or (is_admin and test.owner_id is None) or is_admin


async def show_card(bot: Bot, chat_id: int, test: Test, user: User, is_admin: bool, edit: Optional[Message] = None,
                    prefix: str = "") -> None:
    lang = lang_of(user)
    text = prefix + texts.test_card(test, lang, user.id)
    kb = menu.test_card(test, lang, user.id, is_admin, await _me(bot), ai.available())
    if edit is not None:
        try:
            await edit.edit_text(text, reply_markup=kb)
            return
        except Exception:
            pass
    await bot.send_message(chat_id, text, reply_markup=kb)


# ---------- yaratish ----------

@router.message(btn("btn_create"))
async def cmd_create(message: Message, db_user: User) -> None:
    await message.answer(t(lang_of(db_user), "create_hint"))


@router.callback_query(ActionCb.filter(F.name == "create"))
async def on_create(call: CallbackQuery, db_user: User) -> None:
    await call.message.answer(t(lang_of(db_user), "create_hint"))
    await call.answer()


async def create_from_text(message: Message, bot: Bot, db_user: User, text: str, title: str, is_admin: bool,
                           replace_id: Optional[int] = None) -> bool:
    lang = lang_of(db_user)
    res = parse_text(text)
    if not res.questions:
        return False
    questions = [q.as_dict() for q in res.questions]
    test = None
    if replace_id:
        old = await tests_repo.get(replace_id)
        if old is not None and _can_edit(old, db_user.id, is_admin):
            test = await tests_repo.update(replace_id, questions=questions)
    if test is None:
        test = await tests_repo.create(db_user.id, title or t(lang, "default_title"), questions)
    lines = [t(lang, "created", n=len(questions))]
    if res.skipped:
        lines.append(t(lang, "created_skipped", n=res.skipped))
    if test.unanswered:
        lines.append(t(lang, "created_unanswered", n=test.unanswered))
    if res.ambiguous:
        lines.append(t(lang, "created_ambiguous", n=res.ambiguous))
    await show_card(bot, message.chat.id, test, db_user, is_admin, prefix="\n".join(lines) + "\n\n")
    return True


@router.message(F.document)
async def on_document(message: Message, bot: Bot, db_user: User, is_admin: bool = False) -> None:
    lang = lang_of(db_user)
    doc = message.document
    name = doc.file_name or "test.txt"
    if not name.lower().endswith(SUPPORTED):
        await message.answer(t(lang, "bad_file"))
        return
    if (doc.file_size or 0) > MAX_FILE:
        await message.answer(t(lang, "file_too_big"))
        return
    wait = await message.answer(t(lang, "reading_file"))
    try:
        buf = await bot.download(doc)
        text = read_file(name, buf.read())
    except Exception as exc:
        log.warning("Fayl oʻqilmadi (%s): %s", name, exc)
        await wait.edit_text(t(lang, "bad_file"))
        return
    m = _FIX_NAME.search(name)
    title = re.sub(r"\s*\(?#\d+\)?$", "", Path(name).stem).strip() or t(lang, "default_title")
    ok = await create_from_text(message, bot, db_user, text, title, is_admin, replace_id=int(m.group(1)) if m else None)
    try:
        await wait.delete()
    except Exception:
        pass
    if not ok:
        await message.answer(t(lang, "no_questions"))


# ---------- mening testlarim ----------

@router.message(btn("btn_my"))
async def cmd_my(message: Message, db_user: User) -> None:
    lang = lang_of(db_user)
    tests = await tests_repo.by_owner(db_user.id)
    if not tests:
        await message.answer(t(lang, "my_empty"))
        return
    await message.answer(t(lang, "my_title", n=len(tests)), reply_markup=menu.my_tests(tests, lang))


# ---------- kartochka va amallar ----------

@router.callback_query(TestCb.filter())
async def on_test(call: CallbackQuery, callback_data: TestCb, bot: Bot, db_user: User, is_admin: bool = False) -> None:
    from bot.handlers.quiz import begin_quiz

    lang = lang_of(db_user)
    a, tid = callback_data.a, callback_data.id
    test = await tests_repo.get(tid)
    if test is None:
        await call.answer(t(lang, "test_not_found"), show_alert=True)
        return
    owner = _can_edit(test, db_user.id, is_admin)
    keys = tests_repo.keys(test)
    msg = call.message

    if a in ("set", "sec", "shuf", "ren", "del", "delok", "ai", "aiex", "fix") and not owner:
        await call.answer(t(lang, "not_owner"), show_alert=True)
        return
    if a in ("stats",) and not (owner or is_admin):
        await call.answer(t(lang, "not_owner"), show_alert=True)
        return

    if a == "card":
        await call.answer()
        await show_card(bot, msg.chat.id, test, db_user, is_admin, edit=msg)
    elif a == "play":
        await call.answer()
        if not keys:
            await msg.answer(t(lang, "need_answers"))
            return
        await _edit(msg, t(lang, "modes", title=escape(test.title), n=len(keys)), menu.modes(tid, lang))
    elif a == "range":
        await call.answer()
        await access.set_awaiting(db_user.id, f"range:{tid}")
        await _edit(msg, t(lang, "choose_range"), menu.ranges(tid, len(keys), lang))
    elif a == "rand":
        await call.answer()
        await _edit(msg, t(lang, "choose_random"), menu.randoms(tid, len(keys), lang))
    elif a == "exam":
        await call.answer()
        await _edit(msg, t(lang, "choose_exam"), menu.exams(tid, len(keys), lang))
    elif a in ("full", "rng", "rnd", "exm"):
        await call.answer()
        await access.set_awaiting(db_user.id, None)
        ids, mode, minutes, seconds, title = list(keys), "normal", 0, test.seconds, test.title
        if a == "full":
            if test.shuffle:
                _rng.shuffle(ids)
        elif a == "rng":
            lo, hi = max(1, callback_data.n), min(len(keys), callback_data.m)
            ids = ids[lo - 1:hi]
            title = f"{test.title} ({lo}–{hi})"
            if test.shuffle:
                _rng.shuffle(ids)
        elif a == "rnd":
            _rng.shuffle(ids)
            ids = ids[: callback_data.n or None]
        else:
            _rng.shuffle(ids)
            ids = ids[: callback_data.n]
            mode, minutes, seconds = "exam", callback_data.m, 0
            title = f"{t(lang, 'title_exam')}: {test.title}"
        if not ids:
            await msg.answer(t(lang, "no_questions_left"))
            return
        try:
            await msg.edit_reply_markup(reply_markup=None)
        except Exception:
            pass
        await begin_quiz(bot, db_user.id, msg.chat.id, title, ids, lang=lang, mode=mode, seconds=seconds,
                         minutes=minutes, test_id=tid)
    elif a == "copy":
        new = await tests_repo.copy(tid, db_user.id)
        await call.answer(t(lang, "copied"), show_alert=True)
        if new:
            await show_card(bot, msg.chat.id, new, db_user, is_admin)
    elif a == "html":
        await call.answer()
        if not keys:
            await msg.answer(t(lang, "need_answers"))
            return
        data = build_html(test.title, test.questions)
        await bot.send_document(msg.chat.id, BufferedInputFile(data, _safe(test.title) + ".html"),
                                caption="📄 " + escape(test.title))
    elif a == "fix":
        await call.answer()
        data = to_text(test.questions).encode("utf-8")
        await bot.send_document(msg.chat.id, BufferedInputFile(data, f"{_safe(test.title)} #{tid}.txt"),
                                caption=t(lang, "fix_file_caption"))
    elif a == "set":
        await call.answer()
        await _edit(msg, t(lang, "settings_title", title=escape(test.title)), menu.test_settings(test, lang))
    elif a == "sec":
        test = await tests_repo.update(tid, seconds=max(0, min(600, callback_data.n)))
        await call.answer(t(lang, "saved"))
        await _edit(msg, t(lang, "settings_title", title=escape(test.title)), menu.test_settings(test, lang))
    elif a == "shuf":
        test = await tests_repo.update(tid, shuffle=not test.shuffle)
        await call.answer(t(lang, "saved"))
        await _edit(msg, t(lang, "settings_title", title=escape(test.title)), menu.test_settings(test, lang))
    elif a == "ren":
        await call.answer()
        await access.set_awaiting(db_user.id, f"title:{tid}")
        await msg.answer(t(lang, "ask_title"))
    elif a == "del":
        await call.answer()
        await _edit(msg, t(lang, "confirm_delete", title=escape(test.title)), menu.confirm_delete(tid, lang))
    elif a == "delok":
        await tests_repo.delete(tid)
        await call.answer()
        await _edit(msg, t(lang, "deleted"), None)
    elif a == "stats":
        await call.answer()
        st = await tests_repo.stats(tid)
        rows = "\n".join(
            f"{i}. {escape(n)} — {c}/{an} ({p}%)" for i, (n, c, an, p) in enumerate(st.top, 1)
        ) or t(lang, "stats_empty")
        await msg.answer(t(lang, "stats", title=escape(test.title), plays=st.plays, players=st.players,
                           avg=st.avg_percent, rows=rows))
    elif a in ("ai", "aiex"):
        await run_ai(call, bot, test, db_user, is_admin, explain=a == "aiex")
    else:
        await call.answer()


def _safe(title: str) -> str:
    return re.sub(r'[\\/:*?"<>|\n\r]+', " ", title).strip()[:60] or "test"


async def _edit(msg: Message, text: str, kb) -> None:
    try:
        await msg.edit_text(text, reply_markup=kb)
    except Exception:
        await msg.answer(text, reply_markup=kb)


# ---------- AI ----------

async def run_ai(call: CallbackQuery, bot: Bot, test: Test, user: User, is_admin: bool, explain: bool) -> None:
    lang = lang_of(user)
    if not ai.available():
        await call.answer(t(lang, "ai_off"), show_alert=True)
        return
    if explain:
        idx = [i for i, q in enumerate(test.questions) if not q.get("e")]
    else:
        idx = [i for i, q in enumerate(test.questions) if q.get("a", -1) < 0]
    idx = idx[:AI_MAX]
    if not idx:
        await call.answer()
        await show_card(bot, call.message.chat.id, test, user, is_admin, edit=call.message)
        return
    if not is_admin and not await access.take_ai(user.id, settings.AI_DAILY_LIMIT):
        await call.answer(t(lang, "ai_limit", n=settings.AI_DAILY_LIMIT), show_alert=True)
        return
    if not await tests_repo.lock_ai(test.id):
        await call.answer(t(lang, "ai_busy"), show_alert=True)
        return
    await call.answer()
    wait = await call.message.answer(t(lang, "ai_working", n=len(idx)))
    try:
        solved = await ai.solve(test.questions, lang=lang, only=idx)
        fresh = await tests_repo.get(test.id)
        if fresh is None:
            return
        questions = [dict(q) for q in fresh.questions]
        for i, sol in solved.items():
            if i >= len(questions):
                continue
            if questions[i].get("a", -1) < 0:
                questions[i]["a"] = sol.answer
            if sol.explanation:
                questions[i]["e"] = sol.explanation
        test = await tests_repo.update(test.id, questions=questions)
    except Exception:
        log.exception("AI ishi muvaffaqiyatsiz")
        solved = {}
    finally:
        await tests_repo.unlock_ai(test.id)
    try:
        await wait.delete()
    except Exception:
        pass
    if not solved:
        await call.message.answer(t(lang, "ai_failed"))
        return
    lines = [t(lang, "ai_done_explain" if explain else "ai_done_solve", n=len(solved))]
    missed = len(idx) - len(solved)
    if missed > 0:
        lines.append(t(lang, "ai_partial", n=missed))
    if not explain:
        lines.append(t(lang, "ai_warn"))
    await show_card(bot, call.message.chat.id, test, user, is_admin, prefix="\n".join(lines) + "\n\n")


# ---------- katalog ----------

@router.message(btn("btn_catalog"))
async def cmd_catalog(message: Message, bot: Bot, db_user: User, is_admin: bool = False) -> None:
    await show_catalog(message, db_user, is_admin, 0, 0)


async def show_catalog(msg: Message, user: User, is_admin: bool, node_id: int, pick: int, edit: bool = False) -> None:
    lang = lang_of(user)
    await tests_repo.seed_builtin()
    nodes, tests = await tests_repo.children(node_id or None)
    parent = None
    if node_id:
        path = await tests_repo.path(node_id)
        if not path:
            node_id, nodes, tests = 0, *(await tests_repo.children(None))
            text = t(lang, "cat_root")
        else:
            parent = path[-1].parent_id
            text = t(lang, "cat_node", path=" › ".join(escape(n.title) for n in path))
            if not nodes and not tests:
                text += "\n\n" + t(lang, "cat_node_empty")
    else:
        text = t(lang, "cat_root") if nodes else t(lang, "cat_empty")
    if pick:
        text = "📂 <b>Test qayerga joylansin?</b>\n\n" + text
    kb = menu.catalog(nodes, tests, lang, node_id, parent, is_admin, pick)
    if edit:
        await _edit(msg, text, kb)
    else:
        await msg.answer(text, reply_markup=kb)


@router.callback_query(CatCb.filter())
async def on_catalog(call: CallbackQuery, callback_data: CatCb, db_user: User, is_admin: bool = False) -> None:
    a, node, pick = callback_data.a, callback_data.node, callback_data.test
    if a != "open" and not is_admin:
        await call.answer()
        return
    if a == "open":
        await call.answer()
        await show_catalog(call.message, db_user, is_admin, node, pick, edit=True)
    elif a == "add":
        await access.set_awaiting(db_user.id, f"catadd:{node}:{pick}")
        await call.answer()
        await call.message.answer("✏️ Yangi boʻlim nomini yozing (masalan: <i>TATU</i>, <i>Kunduzgi</i>, <i>1-kurs</i>):")
    elif a == "ren":
        await access.set_awaiting(db_user.id, f"catren:{node}")
        await call.answer()
        await call.message.answer("✏️ Boʻlimning yangi nomini yozing:")
    elif a == "del":
        n = await tests_repo.node(node)
        ok = await tests_repo.delete_node(node)
        await call.answer("🗑 Oʻchirildi" if ok else "Avval ichidagi boʻlim va testlarni olib tashlang.", show_alert=not ok)
        if ok:
            await show_catalog(call.message, db_user, is_admin, (n.parent_id or 0) if n else 0, 0, edit=True)
    elif a == "put":
        await tests_repo.update(pick, node_id=node)
        await call.answer("✅ Test katalogga joylandi", show_alert=True)
        await show_catalog(call.message, db_user, is_admin, node, 0, edit=True)


# ---------- matn kiritish (nom, oraliq, boʻlim) va matndan test ----------

async def handle_awaiting(message: Message, bot: Bot, db_user: User, is_admin: bool) -> bool:
    """Foydalanuvchi biror qiymat kiritishi kutilayotgan boʻlsa — ishlaydi va True qaytaradi."""
    state = db_user.awaiting or ""
    if not state or not message.text:
        return False
    lang = lang_of(db_user)
    kind, _, rest = state.partition(":")
    value = message.text.strip()
    if kind == "title" and rest.isdigit():
        await access.set_awaiting(db_user.id, None)
        test = await tests_repo.get(int(rest))
        if test and _can_edit(test, db_user.id, is_admin):
            test = await tests_repo.update(test.id, title=value[:200])
            await message.answer(t(lang, "renamed"))
            await show_card(bot, message.chat.id, test, db_user, is_admin)
        return True
    if kind == "range" and rest.isdigit():
        m = re.fullmatch(r"(\d+)\s*[-–—]\s*(\d+)", value)
        if not m:
            await access.set_awaiting(db_user.id, None)
            return False  # oddiy matn sifatida koʻriladi
        test = await tests_repo.get(int(rest))
        if test is None:
            await access.set_awaiting(db_user.id, None)
            return True
        keys = tests_repo.keys(test)
        lo, hi = sorted((int(m.group(1)), int(m.group(2))))
        lo, hi = max(1, lo), min(len(keys), hi)
        if lo > hi:
            await message.answer(t(lang, "bad_range"))
            return True
        await access.set_awaiting(db_user.id, None)
        from bot.handlers.quiz import begin_quiz

        ids = keys[lo - 1:hi]
        if test.shuffle:
            _rng.shuffle(ids)
        await begin_quiz(bot, db_user.id, message.chat.id, f"{test.title} ({lo}–{hi})", ids, lang=lang,
                         seconds=test.seconds, test_id=test.id)
        return True
    if kind == "catadd" and is_admin:
        await access.set_awaiting(db_user.id, None)
        parent, _, pick = rest.partition(":")
        node = await tests_repo.add_node(int(parent) or None if parent.isdigit() else None, value)
        await message.answer(f"✅ «{escape(node.title)}» boʻlimi qoʻshildi.")
        await show_catalog(message, db_user, is_admin, node.parent_id or 0, int(pick) if pick.isdigit() else 0)
        return True
    if kind == "catren" and is_admin and rest.isdigit():
        await access.set_awaiting(db_user.id, None)
        await tests_repo.rename_node(int(rest), value)
        await message.answer("✅ Nomi oʻzgartirildi.")
        await show_catalog(message, db_user, is_admin, int(rest), 0)
        return True
    await access.set_awaiting(db_user.id, None)
    return False


async def try_text_test(message: Message, bot: Bot, db_user: User, is_admin: bool) -> bool:
    text = message.text or ""
    if text.count("\n") < 2 and len(text) < 40:
        return False
    first = next((ln.strip() for ln in text.splitlines() if ln.strip()), "")
    title = re.sub(r"^\s*\d+\s*[.)]\s*", "", first)[:60] or t(lang_of(db_user), "default_title")
    return await create_from_text(message, bot, db_user, text, title, is_admin)
