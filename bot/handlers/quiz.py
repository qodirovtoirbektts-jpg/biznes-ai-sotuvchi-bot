import logging
import random
from html import escape
from typing import List

from aiogram import Bot, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message, PollAnswer

from bot import texts
from bot.database.models import QuizState, User
from bot.keyboards import menu
from bot.handlers.common import btn
from bot.keyboards.menu import ActionCb, CountCb, TopicCb
from bot.quiz.bank import QuestionBank, get_catalog
from bot.quiz.engine import build_poll_texts, shuffle_options, utc_now
from bot.services.progress import progress
from bot.services.quiz_store import quiz_store

router = Router(name="quiz")
log = logging.getLogger(__name__)
_rng = random.SystemRandom()


# ---------- menyular ----------

def user_bank(db_user: User | None) -> QuestionBank:
    return get_catalog().bank(db_user.subject if db_user else None)


def titled(bank: QuestionBank, title: str) -> str:
    """Bir nechta fan boʻlsa, test nomiga fan nomi qoʻshiladi."""
    return f"{bank.name}: {title}" if get_catalog().multi else title


async def show_test_menu(message: Message, bank: QuestionBank) -> None:
    await message.answer(texts.CHOOSE_COUNT_ALL, reply_markup=menu.count_all(len(bank), len(bank.ids(min_level=2))))


async def show_topic_menu(message: Message, bank: QuestionBank) -> None:
    items = [(t, bank.topic_count(t)) for t in bank.topics]
    await message.answer(texts.CHOOSE_TOPIC, reply_markup=menu.topics(items))


@router.message(Command("test"))
@router.message(btn(texts.BTN_START))
async def cmd_test(message: Message, db_user: User) -> None:
    await show_test_menu(message, user_bank(db_user))


@router.message(Command("mavzu"))
@router.message(btn(texts.BTN_TOPIC))
async def cmd_topic(message: Message, db_user: User) -> None:
    await show_topic_menu(message, user_bank(db_user))


@router.message(Command("xatolar"))
@router.message(btn(texts.BTN_MISTAKES))
async def cmd_mistakes(message: Message, db_user: User) -> None:
    bank = user_bank(db_user)
    ids = [i for i in await progress.mistake_ids(message.from_user.id) if i in bank]
    if not ids:
        await message.answer(texts.NO_MISTAKES)
        return
    await message.answer(texts.choose_count_mistakes(len(ids)), reply_markup=menu.mistakes(len(ids)))


@router.callback_query(TopicCb.filter())
async def on_topic(call: CallbackQuery, callback_data: TopicCb, db_user: User) -> None:
    bank = user_bank(db_user)
    if not 0 <= callback_data.idx < len(bank.topics):
        await call.answer()
        return
    topic = bank.topics[callback_data.idx]
    count = bank.topic_count(topic)
    await call.message.edit_text(
        texts.choose_count_topic(topic, count),
        reply_markup=menu.count_simple(f"t{callback_data.idx}", count),
    )
    await call.answer()


@router.callback_query(ActionCb.filter())
async def on_action(call: CallbackQuery, callback_data: ActionCb, db_user: User) -> None:
    if callback_data.name == "clear_mistakes":
        await progress.clear_mistakes(call.from_user.id)
        await call.message.edit_text(texts.MISTAKES_CLEARED)
    elif callback_data.name == "menu_test":
        await show_test_menu(call.message, user_bank(db_user))
    elif callback_data.name == "menu_topic":
        await show_topic_menu(call.message, user_bank(db_user))
    await call.answer()


@router.callback_query(CountCb.filter())
async def on_count(call: CallbackQuery, callback_data: CountCb, bot: Bot, db_user: User) -> None:
    bank = user_bank(db_user)
    user_id = call.from_user.id
    source = callback_data.source
    keep_order = False  # True boʻlsa, roʻyxat boshidan olinadi (koʻp xato qilinganlari)

    if source == "all":
        title, ids = "Aralash test", bank.ids()
    elif source == "hard":
        title, ids = "Oʻrta va qiyin savollar", bank.ids(min_level=2)
    elif source == "mis":
        title, ids = "Xatolar ustida ishlash", [i for i in await progress.mistake_ids(user_id) if i in bank]
        keep_order = True
    elif source == "wrong":
        title, ids = "Xatolarni qayta ishlash", await quiz_store.last_wrong(user_id)
    elif source.startswith("t") and source[1:].isdigit() and int(source[1:]) < len(bank.topics):
        topic = bank.topics[int(source[1:])]
        title, ids = topic, bank.ids(topic=topic)
    else:
        await call.answer()
        return

    catalog = get_catalog()
    ids = [i for i in ids if catalog.question(i)]
    if not ids:
        await call.answer("Bu boʻlimda savol qolmagan.", show_alert=True)
        return
    if keep_order:
        ids = ids[: callback_data.count or None]
        _rng.shuffle(ids)
    else:
        _rng.shuffle(ids)
        ids = ids[: callback_data.count or None]

    await call.answer()
    try:
        await call.message.edit_reply_markup(reply_markup=None)
    except Exception:  # xabar eskirgan boʻlishi mumkin
        pass
    await begin_quiz(bot, user_id, call.message.chat.id, titled(bank, title), ids)


# ---------- test jarayoni ----------

async def begin_quiz(bot: Bot, user_id: int, chat_id: int, title: str, ids: List[int]) -> None:
    old = await quiz_store.get(user_id)
    if old:
        await _close_poll(bot, old)
    state = await quiz_store.start(user_id, chat_id, title, ids)
    await bot.send_message(chat_id, texts.quiz_started(title, state.total), reply_markup=menu.quiz_menu())
    await send_current(bot, state)


async def send_current(bot: Bot, s: QuizState) -> None:
    question = get_catalog().question(s.current_id)
    options, correct = shuffle_options(question, _rng)
    pre, poll_text = build_poll_texts(question, s.position + 1, s.total)
    if pre:
        await bot.send_message(s.chat_id, pre)
    msg = await bot.send_poll(
        chat_id=s.chat_id,
        question=poll_text,
        options=[escape(o) for o in options],
        type="quiz",
        correct_option_id=correct,
        is_anonymous=False,
    )
    await quiz_store.bind_poll(s.user_id, s.position, msg.poll.id, msg.message_id, correct)


async def _close_poll(bot: Bot, s: QuizState) -> None:
    if s.poll_id and s.poll_message_id:
        try:
            await bot.stop_poll(chat_id=s.chat_id, message_id=s.poll_message_id)
        except Exception:
            pass


async def finish(bot: Bot, s: QuizState, stopped: bool) -> None:
    if stopped:
        await _close_poll(bot, s)
    await quiz_store.stop(s.user_id)
    wrong = list(s.wrong_ids)
    await quiz_store.set_last_wrong(s.user_id, wrong)
    answered = s.position
    if answered:
        try:
            await progress.save_result(s.user_id, s.title, s.total, answered, s.correct, s.started_at)
        except Exception:
            log.exception("Natijani saqlab boʻlmadi")
    started = s.started_at if s.started_at.tzinfo else s.started_at.replace(tzinfo=utc_now().tzinfo)
    await bot.send_message(
        s.chat_id,
        texts.result(s.title, s.total, answered, s.correct, utc_now() - started, stopped),
        reply_markup=menu.main_menu(s.user_id),
    )
    await bot.send_message(s.chat_id, texts.NEXT_STEP, reply_markup=menu.after_result(len(wrong)))


@router.poll_answer()
async def on_poll_answer(answer: PollAnswer, bot: Bot) -> None:
    if answer.user is None or not answer.option_ids:
        return
    result = await quiz_store.answer(answer.poll_id, answer.user.id, answer.option_ids[0])
    if result is None:
        return
    try:
        await progress.record_answer(answer.user.id, result.question_id, result.is_correct)
    except Exception:
        log.exception("Javobni saqlab boʻlmadi")
    if result.state.finished:
        await finish(bot, result.state, stopped=False)
    else:
        await send_current(bot, result.state)


@router.message(Command("stop"))
@router.message(btn(texts.BTN_STOP))
async def cmd_stop(message: Message, bot: Bot) -> None:
    s = await quiz_store.get(message.from_user.id)
    if s is None:
        await message.answer(texts.NO_ACTIVE_QUIZ, reply_markup=menu.main_menu(message.from_user.id))
        return
    await finish(bot, s, stopped=True)
