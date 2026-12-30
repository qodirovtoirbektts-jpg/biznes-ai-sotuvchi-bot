"""Guruhda test: /quiz ID, lobbi, savollar taymer bilan, oxirida reyting."""
import logging
import random
from html import escape
from typing import Optional

from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import CallbackQuery, Message, Poll, PollAnswer

from bot.config import settings
from bot.database.models import GroupGame, User
from bot.handlers.filters import lang_of
from bot.i18n import t
from bot.keyboards import menu
from bot.keyboards.menu import GroupCb
from bot.services.groups import group_store
from bot.services.progress import progress
from bot.services.tests_repo import tests_repo

router = Router(name="group")
router.message.filter(F.chat.type.in_({"group", "supergroup"}))
log = logging.getLogger(__name__)
_rng = random.SystemRandom()
MEDALS = ("🥇", "🥈", "🥉")


def _who(user) -> str:
    return escape(user.full_name or user.username or str(user.id))


async def open_lobby(message: Message, test_id: int, db_user: Optional[User]) -> None:
    lang = lang_of(db_user, message.from_user)
    existing = await group_store.get(message.chat.id)
    if existing and existing.started:
        await message.answer(t(lang, "g_running"))
        return
    test = await tests_repo.get(test_id)
    if test is None:
        await message.answer(t(lang, "test_not_found"))
        return
    keys = tests_repo.keys(test)
    if not keys:
        await message.answer(t(lang, "need_answers"))
        return
    seconds = test.seconds or 30
    g = await group_store.create(message.chat.id, test.id, test.title, keys, seconds, message.from_user.id)
    await _set_meta(g.chat_id, lang, test.shuffle)
    await message.answer(
        t(lang, "g_lobby", title=escape(test.title), n=len(keys), s=seconds, who=_who(message.from_user)),
        reply_markup=menu.group_lobby(len(keys), lang),
    )


async def _set_meta(chat_id: int, lang: str, shuffle: bool) -> None:
    from sqlalchemy import update

    async with group_store._maker() as s:
        await s.execute(update(GroupGame).where(GroupGame.chat_id == chat_id).values(lang=lang, shuffle=shuffle))
        await s.commit()


@router.message(CommandStart(deep_link=True))
async def group_deep_link(message: Message, command: CommandObject, db_user: Optional[User] = None) -> None:
    arg = command.args or ""
    if arg.startswith("q_") and arg[2:].isdigit():
        await open_lobby(message, int(arg[2:]), db_user)


@router.message(Command("quiz"))
async def cmd_quiz(message: Message, command: CommandObject, db_user: Optional[User] = None) -> None:
    arg = (command.args or "").strip().lstrip("#")
    if not arg.isdigit():
        await message.answer(t(lang_of(db_user, message.from_user), "g_usage"))
        return
    await open_lobby(message, int(arg), db_user)


async def _can_control(bot: Bot, g: GroupGame, user_id: int) -> bool:
    if user_id == g.starter_id or user_id in settings.ADMIN_IDS:
        return True
    try:
        member = await bot.get_chat_member(g.chat_id, user_id)
        return member.status in ("creator", "administrator")
    except Exception:
        return False


@router.callback_query(GroupCb.filter())
async def on_group_cb(call: CallbackQuery, callback_data: GroupCb, bot: Bot) -> None:
    if call.message is None or call.message.chat.type == "private":
        await call.answer()
        return
    g = await group_store.get(call.message.chat.id)
    if g is None:
        await call.answer()
        try:
            await call.message.edit_reply_markup(reply_markup=None)
        except Exception:
            pass
        return
    lang = g.lang or "uz"
    if not await _can_control(bot, g, call.from_user.id):
        await call.answer(t(lang, "g_only_starter"), show_alert=True)
        return
    if callback_data.a == "stop":
        await stop_game(bot, g)
        await call.answer()
        return
    ids = list(g.question_ids)
    if g.shuffle:
        _rng.shuffle(ids)
    ids = ids[: callback_data.n or None]
    started = await group_store.begin(g.chat_id, ids)
    await call.answer()
    if started is None:
        return
    try:
        await call.message.edit_reply_markup(reply_markup=None)
    except Exception:
        pass
    if started.test_id:
        try:
            await tests_repo.add_play(started.test_id)
        except Exception:
            pass
    await bot.send_message(g.chat_id, t(lang, "g_go"))
    await send_group_question(bot, started)


async def send_group_question(bot: Bot, g: GroupGame) -> None:
    from bot.handlers.quiz import send_question

    while g.position < g.total:
        sent = await send_question(bot, g.chat_id, g.question_ids[g.position], g.position + 1, g.total,
                                   g.lang or "uz", shuffle=g.shuffle, open_period=max(5, min(600, g.seconds)))
        if sent is not None:
            msg, correct = sent
            await group_store.bind_poll(g.chat_id, g.position, msg.poll.id, msg.message_id, correct)
            return
        ghost = f"gmissing:{g.chat_id}:{g.position}"
        await group_store.bind_poll(g.chat_id, g.position, ghost, 0, -1)
        nxt = await group_store.advance(ghost)
        if nxt is None:
            return
        g = nxt
    await finish_game(bot, g)


async def on_group_answer(answer: PollAnswer) -> None:
    user = answer.user
    if user is None:
        return
    await group_store.answer(answer.poll_id, user.id, user.full_name or user.username or str(user.id),
                             answer.option_ids[0])


async def on_group_poll_closed(poll: Poll, bot: Bot) -> None:
    g = await group_store.advance(poll.id)
    if g is None:
        return
    if g.position >= g.total:
        await finish_game(bot, g)
    else:
        await send_group_question(bot, g)


def leaderboard(g: GroupGame, total: int) -> str:
    lang = g.lang or "uz"
    rows = sorted((g.scores or {}).items(), key=lambda kv: (-kv[1][1], kv[1][2]))
    if not rows:
        return t(lang, "g_board_empty")
    lines = []
    for i, (_, (name, correct, answered)) in enumerate(rows[:20]):
        medal = MEDALS[i] if i < 3 else f"{i + 1}."
        p = round(100 * correct / total) if total else 0
        lines.append(t(lang, "g_row", medal=medal, name=escape(name), c=correct, t=total, p=p))
    return t(lang, "g_board", title=escape(g.title), rows="\n".join(lines), n=len(rows))


async def finish_game(bot: Bot, g: GroupGame) -> None:
    if await group_store.stop(g.chat_id) is None:
        return
    total = max(1, min(g.total, g.position + (1 if g.poll_id and g.poll_message_id else 0)))
    await bot.send_message(g.chat_id, leaderboard(g, total))
    for uid, (name, correct, answered) in (g.scores or {}).items():
        try:
            await progress.save_result(int(uid), g.title, total, answered, correct, g.started_at,
                                       test_id=g.test_id, mode="group")
        except Exception:  # botdan shaxsan foydalanmagan qatnashchi — natija faqat reytingda
            pass


async def stop_game(bot: Bot, g: GroupGame) -> None:
    # avval holat oʻchiriladi, keyin soʻrovnoma yopiladi — yopilish xabari yangi savol chiqarmasligi uchun
    if g.started and (g.position or g.scores):
        await finish_game(bot, g)
    else:
        await group_store.stop(g.chat_id)
        await bot.send_message(g.chat_id, t(g.lang or "uz", "g_stopped"))
    if g.poll_message_id:
        try:
            await bot.stop_poll(chat_id=g.chat_id, message_id=g.poll_message_id)
        except Exception:
            pass


@router.message(Command("stop"))
async def cmd_group_stop(message: Message, bot: Bot) -> None:
    g = await group_store.get(message.chat.id)
    if g is None:
        return
    if not await _can_control(bot, g, message.from_user.id):
        await message.answer(t(g.lang or "uz", "g_only_starter"))
        return
    await stop_game(bot, g)
