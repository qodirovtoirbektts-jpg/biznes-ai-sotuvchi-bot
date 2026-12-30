import asyncio
import logging
import random
from html import escape
from typing import List, Optional

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message, PollAnswer

from bot import texts
from bot.config import settings
from bot.keyboards import menu
from bot.keyboards.menu import ActionCb, CountCb, TopicCb
from bot.quiz.bank import get_bank
from bot.quiz.engine import QuizSession, build_poll_texts, quiz_manager, shuffle_options, utc_now
from bot.services.progress import progress

router = Router(name="quiz")
log = logging.getLogger(__name__)
_rng = random.SystemRandom()


# ---------- menyular ----------

async def show_test_menu(message: Message) -> None:
    bank = get_bank()
    await message.answer(texts.CHOOSE_COUNT_ALL, reply_markup=menu.count_all(len(bank), len(bank.ids(min_level=2))))


async def show_topic_menu(message: Message) -> None:
    bank = get_bank()
    items = [(t, bank.topic_count(t)) for t in bank.topics]
    await message.answer(texts.CHOOSE_TOPIC, reply_markup=menu.topics(items))


@router.message(Command("test"))
@router.message(F.text == texts.BTN_START)
async def cmd_test(message: Message) -> None:
    await show_test_menu(message)


@router.message(Command("mavzu"))
@router.message(F.text == texts.BTN_TOPIC)
async def cmd_topic(message: Message) -> None:
    await show_topic_menu(message)


@router.message(Command("xatolar"))
@router.message(F.text == texts.BTN_MISTAKES)
async def cmd_mistakes(message: Message) -> None:
    ids = await progress.mistake_ids(message.from_user.id)
    if not ids:
        await message.answer(texts.NO_MISTAKES)
        return
    await message.answer(texts.choose_count_mistakes(len(ids)), reply_markup=menu.mistakes(len(ids)))


@router.callback_query(TopicCb.filter())
async def on_topic(call: CallbackQuery, callback_data: TopicCb) -> None:
    bank = get_bank()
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
async def on_action(call: CallbackQuery, callback_data: ActionCb) -> None:
    if callback_data.name == "clear_mistakes":
        await progress.clear_mistakes(call.from_user.id)
        await call.message.edit_text(texts.MISTAKES_CLEARED)
    elif callback_data.name == "menu_test":
        await show_test_menu(call.message)
    elif callback_data.name == "menu_topic":
        await show_topic_menu(call.message)
    await call.answer()


@router.callback_query(CountCb.filter())
async def on_count(call: CallbackQuery, callback_data: CountCb, bot: Bot) -> None:
    bank = get_bank()
    user_id = call.from_user.id
    source = callback_data.source
    keep_order = False  # True boʻlsa, roʻyxat aralashtirilmaydi

    if source == "all":
        title, ids = "Aralash test", bank.ids()
    elif source == "hard":
        title, ids = "Oʻrta va qiyin savollar", bank.ids(min_level=2)
    elif source == "mis":
        title, ids = "Xatolar ustida ishlash", await progress.mistake_ids(user_id)
        keep_order = True  # koʻp xato qilinganlari oldin
    elif source == "wrong":
        title, ids = "Xatolarni qayta ishlash", quiz_manager.last_wrong.get(user_id, [])
    elif source.startswith("t") and source[1:].isdigit() and int(source[1:]) < len(bank.topics):
        topic = bank.topics[int(source[1:])]
        title, ids = topic, bank.ids(topic=topic)
    else:
        await call.answer()
        return

    ids = [i for i in ids if bank.get(i)]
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
    await begin_quiz(bot, user_id, call.message.chat.id, title, ids)


# ---------- test jarayoni ----------

async def begin_quiz(bot: Bot, user_id: int, chat_id: int, title: str, ids: List[int]) -> None:
    old = quiz_manager.get(user_id)
    if old:
        await _close_poll(bot, old)
    session = quiz_manager.start(user_id, chat_id, title, ids)
    await bot.send_message(
        chat_id, texts.quiz_started(title, session.total, settings.QUESTION_TIME), reply_markup=menu.quiz_menu()
    )
    await send_current(bot, session)


async def send_current(bot: Bot, s: QuizSession) -> None:
    question = get_bank().get(s.current_id)
    options, correct = shuffle_options(question, _rng)
    pre, poll_text = build_poll_texts(question, s.index + 1, s.total)
    if pre:
        await bot.send_message(s.chat_id, pre)
    msg = await bot.send_poll(
        chat_id=s.chat_id,
        question=poll_text,
        options=[escape(o) for o in options],
        type="quiz",
        correct_option_id=correct,
        is_anonymous=False,
        open_period=settings.QUESTION_TIME or None,
    )
    s.poll_message_id = msg.message_id
    quiz_manager.bind_poll(s, msg.poll.id, correct)
    if settings.QUESTION_TIME:
        s.timeout_task = asyncio.create_task(_timeout(bot, s, msg.poll.id))


async def _timeout(bot: Bot, s: QuizSession, poll_id: str) -> None:
    await asyncio.sleep(settings.QUESTION_TIME + 2)
    if quiz_manager.by_poll(poll_id) is not s:
        return
    s.timeout_task = None  # oʻzimizni oʻzimiz bekor qilmaslik uchun
    await bot.send_message(s.chat_id, texts.TIME_IS_UP)
    await advance(bot, s, chosen=None)


async def advance(bot: Bot, s: QuizSession, chosen: Optional[int]) -> None:
    # holat await'dan oldin oʻzgaradi — ikki marta hisoblanib qolmaydi
    qid = s.current_id
    is_correct = chosen is not None and chosen == s.poll_correct
    quiz_manager.release_poll(s.poll_id)
    s.register_answer(is_correct)
    try:
        await progress.record_answer(s.user_id, qid, is_correct)
    except Exception:
        log.exception("Javobni saqlab boʻlmadi")
    if s.finished:
        await finish(bot, s, stopped=False)
    else:
        await send_current(bot, s)


async def _close_poll(bot: Bot, s: QuizSession) -> None:
    if s.poll_id and s.poll_message_id:
        try:
            await bot.stop_poll(chat_id=s.chat_id, message_id=s.poll_message_id)
        except Exception:
            pass


async def finish(bot: Bot, s: QuizSession, stopped: bool) -> None:
    if stopped:
        await _close_poll(bot, s)
    quiz_manager.stop(s.user_id)
    quiz_manager.last_wrong[s.user_id] = list(s.wrong_ids)
    answered = s.index
    if answered:
        try:
            await progress.save_result(s.user_id, s.title, s.total, answered, s.correct, s.started_at)
        except Exception:
            log.exception("Natijani saqlab boʻlmadi")
    await bot.send_message(
        s.chat_id,
        texts.result(s.title, s.total, answered, s.correct, utc_now() - s.started_at, stopped),
        reply_markup=menu.main_menu(),
    )
    await bot.send_message(s.chat_id, texts.NEXT_STEP, reply_markup=menu.after_result(len(s.wrong_ids)))


@router.poll_answer()
async def on_poll_answer(answer: PollAnswer, bot: Bot) -> None:
    s = quiz_manager.by_poll(answer.poll_id)
    if s is None or answer.user is None or answer.user.id != s.user_id or not answer.option_ids:
        return
    s.cancel_timer()
    await advance(bot, s, chosen=answer.option_ids[0])


@router.message(Command("stop"))
@router.message(F.text == texts.BTN_STOP)
async def cmd_stop(message: Message, bot: Bot) -> None:
    s = quiz_manager.get(message.from_user.id)
    if s is None:
        await message.answer(texts.NO_ACTIVE_QUIZ, reply_markup=menu.main_menu())
        return
    await finish(bot, s, stopped=True)
