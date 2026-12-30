"""Shaxsiy test jarayoni: savollar, taymer, imtihon rejimi, natija. Tayyor fanlar menyusi ham shu yerda."""
import logging
import random
from datetime import timedelta
from typing import List, Optional

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.types import BufferedInputFile, CallbackQuery, Message, Poll, PollAnswer

from bot import texts
from bot.database.models import QuizState, User, aware
from bot.handlers.filters import btn, lang_of
from bot.i18n import t
from bot.keyboards import menu
from bot.keyboards.menu import ActionCb, CountCb, TopicCb
from bot.quiz.bank import QuestionBank, get_catalog
from bot.quiz.engine import plan_poll, utc_now
from bot.services.access import access
from bot.services.progress import progress
from bot.services.quiz_store import quiz_store
from bot.services.tests_repo import tests_repo

router = Router(name="quiz")
log = logging.getLogger(__name__)
_rng = random.SystemRandom()

EXAM_MINUTES = 30


# ---------- tayyor fanlar ----------

def user_bank(db_user: Optional[User]) -> QuestionBank:
    return get_catalog().bank(db_user.subject if db_user else None)


def titled(bank: QuestionBank, title: str) -> str:
    return f"{bank.name}: {title}" if get_catalog().multi else title


async def show_ready(message: Message, db_user: User) -> None:
    lang = lang_of(db_user)
    bank = user_bank(db_user)
    await message.answer(
        t(lang, "ready_title", name=bank.name, n=len(bank), t=len(bank.topics)),
        reply_markup=menu.ready_menu(lang, get_catalog().multi),
    )


async def show_test_menu(message: Message, db_user: User) -> None:
    lang = lang_of(db_user)
    bank = user_bank(db_user)
    await message.answer(t(lang, "choose_count_all"), reply_markup=menu.count_all(len(bank), 0, lang))


async def show_topic_menu(message: Message, db_user: User) -> None:
    bank = user_bank(db_user)
    items = [(x, bank.topic_count(x)) for x in bank.topics]
    await message.answer(t(lang_of(db_user), "choose_topic"), reply_markup=menu.topics(items))


@router.message(F.chat.type == "private", Command("test"))
@router.message(F.chat.type == "private", btn("btn_ready"))
async def cmd_ready(message: Message, db_user: User) -> None:
    catalog = get_catalog()
    if catalog.multi:  # avval fan tanlanadi
        items = [(b.slug, b.name, len(b)) for b in catalog.banks]
        await message.answer(t(lang_of(db_user), "choose_subject"),
                             reply_markup=menu.subjects(items, user_bank(db_user).slug))
        return
    await show_ready(message, db_user)


@router.message(F.chat.type == "private", Command("mavzu"))
async def cmd_topic(message: Message, db_user: User) -> None:
    await show_topic_menu(message, db_user)


@router.message(F.chat.type == "private", Command("xatolar"))
@router.message(F.chat.type == "private", btn("btn_mistakes"))
async def cmd_mistakes(message: Message, db_user: User) -> None:
    lang = lang_of(db_user)
    ids = await _alive(await progress.mistake_ids(message.from_user.id))
    if not ids:
        await message.answer(t(lang, "no_mistakes"))
        return
    await message.answer(t(lang, "mistakes_title", n=len(ids)), reply_markup=menu.mistakes(len(ids), lang))


@router.callback_query(TopicCb.filter())
async def on_topic(call: CallbackQuery, callback_data: TopicCb, db_user: User) -> None:
    lang = lang_of(db_user)
    bank = user_bank(db_user)
    if not 0 <= callback_data.idx < len(bank.topics):
        await call.answer()
        return
    topic = bank.topics[callback_data.idx]
    count = bank.topic_count(topic)
    await call.message.edit_text(
        t(lang, "choose_count_topic", topic=topic, n=count),
        reply_markup=menu.count_simple(f"t{callback_data.idx}", count, lang),
    )
    await call.answer()


@router.callback_query(ActionCb.filter(F.name.in_({"clear_mistakes", "menu_test", "menu_topic", "ready", "menu"})))
async def on_action(call: CallbackQuery, callback_data: ActionCb, db_user: User) -> None:
    lang = lang_of(db_user)
    name = callback_data.name
    if name == "clear_mistakes":
        await progress.clear_mistakes(call.from_user.id)
        await call.message.edit_text(t(lang, "mistakes_cleared"))
    elif name == "menu_test":
        await show_test_menu(call.message, db_user)
    elif name == "menu_topic":
        await show_topic_menu(call.message, db_user)
    elif name == "ready":
        await show_ready(call.message, db_user)
    elif name == "menu":
        await call.message.answer(t(lang, "fallback"), reply_markup=menu.main_menu(call.from_user.id, lang))
    await call.answer()


async def _alive(ids: List[int]) -> List[int]:
    """Oʻchirilgan testlar savollarini olib tashlaydi."""
    out = []
    for i in ids:
        q = await tests_repo.question(i)
        if q is not None and q.answer >= 0:
            out.append(i)
    return out


@router.callback_query(CountCb.filter())
async def on_count(call: CallbackQuery, callback_data: CountCb, bot: Bot, db_user: User) -> None:
    lang = lang_of(db_user)
    bank = user_bank(db_user)
    user_id = call.from_user.id
    source = callback_data.source
    keep_order = False
    mode, minutes = "normal", 0

    if source == "all":
        title, ids = titled(bank, t(lang, "title_mixed")), bank.ids()
    elif source == "hard":
        title, ids = titled(bank, t(lang, "title_hard")), bank.ids(min_level=2)
    elif source == "exam":
        title, ids = titled(bank, t(lang, "title_exam")), bank.ids()
        mode, minutes = "exam", EXAM_MINUTES
    elif source == "mis":
        title, ids = t(lang, "title_mistakes"), await _alive(await progress.mistake_ids(user_id))
        keep_order = True
    elif source == "wrong":
        title, ids = t(lang, "title_wrong"), await _alive(await quiz_store.last_wrong(user_id))
    elif source.startswith("t") and source[1:].isdigit() and int(source[1:]) < len(bank.topics):
        topic = bank.topics[int(source[1:])]
        title, ids = titled(bank, topic), bank.ids(topic=topic)
    else:
        await call.answer()
        return

    if not ids:
        await call.answer(t(lang, "no_questions_left"), show_alert=True)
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
    except Exception:
        pass
    await begin_quiz(bot, user_id, call.message.chat.id, title, ids, lang=lang, mode=mode, minutes=minutes)


# ---------- test jarayoni ----------

async def begin_quiz(bot: Bot, user_id: int, chat_id: int, title: str, ids: List[int], lang: str = "uz",
                     mode: str = "normal", seconds: int = 0, minutes: int = 0, test_id: Optional[int] = None) -> None:
    old = await quiz_store.get(user_id)
    if old:
        await _close_poll(bot, old)
    deadline = utc_now() + timedelta(minutes=minutes) if minutes else None
    state = await quiz_store.start(user_id, chat_id, title, ids, mode=mode, seconds=seconds, deadline=deadline,
                                   test_id=test_id)
    if test_id:
        try:
            await tests_repo.add_play(test_id)
        except Exception:
            log.exception("Ishlanganlar sonini oshirib boʻlmadi")
    await bot.send_message(
        chat_id, texts.quiz_started(title, state.total, lang, seconds=seconds, minutes=minutes),
        reply_markup=menu.quiz_menu(lang),
    )
    await send_current(bot, state, lang)


def _open_period(s: QuizState) -> Optional[int]:
    if s.mode == "exam" and s.deadline is not None:
        left = int((aware(s.deadline) - utc_now()).total_seconds())
        return max(5, min(600, left))
    if s.seconds:
        return max(5, min(600, s.seconds))
    return None


async def send_question(bot: Bot, chat_id: int, key: int, number: int, total: int, lang: str,
                        shuffle: bool = True, open_period: Optional[int] = None):
    """Savolni (kerak boʻlsa formula rasmi bilan) yuboradi. (xabar, toʻgʻri javob indeksi) yoki None."""
    question = await tests_repo.question(key)
    if question is None or question.answer < 0:
        return None
    plan = plan_poll(question, number, total, _rng, shuffle=shuffle, explanation=await tests_repo.explanation(key),
                     choose_label=t(lang, "choose_label"))
    if plan.image:
        try:
            caption = plan.pre_text if plan.pre_text and len(plan.pre_text) <= 1024 else None
            await bot.send_photo(chat_id, BufferedInputFile(plan.image, "formula.png"), caption=caption)
            if caption:
                plan.pre_text = None
        except Exception as exc:
            log.warning("Formula rasmi yuborilmadi: %s", exc)
    if plan.pre_text:
        await bot.send_message(chat_id, plan.pre_text)
    kwargs = {"explanation": plan.explanation} if plan.explanation else {}
    if open_period:
        kwargs["open_period"] = open_period
    msg = await bot.send_poll(
        chat_id=chat_id,
        question=plan.question,
        options=plan.options,
        type="quiz",
        correct_option_id=plan.correct,
        is_anonymous=False,
        **kwargs,
    )
    return msg, plan.correct


async def _test_shuffle(test_id: Optional[int]) -> bool:
    if not test_id:
        return True
    test = await tests_repo.get(test_id, cached=True)
    return test.shuffle if test else True


async def send_current(bot: Bot, s: QuizState, lang: str = "uz") -> None:
    shuffle = await _test_shuffle(s.test_id)
    while not s.finished:
        sent = await send_question(bot, s.chat_id, s.current_id, s.position + 1, s.total, lang,
                                   shuffle=shuffle, open_period=_open_period(s))
        if sent is not None:
            msg, correct = sent
            await quiz_store.bind_poll(s.user_id, s.position, msg.poll.id, msg.message_id, correct)
            return
        # savol topilmadi (test oʻchirilgan) — oʻtkazib yuboriladi
        ghost = f"missing:{s.user_id}:{s.position}"
        await quiz_store.bind_poll(s.user_id, s.position, ghost, 0, -1)
        nxt = await quiz_store.skip(ghost)
        if nxt is None:
            return
        s = nxt
    await finish(bot, s, stopped=False, lang=lang)


async def _close_poll(bot: Bot, s: QuizState) -> None:
    if s.poll_id and s.poll_message_id:
        try:
            await bot.stop_poll(chat_id=s.chat_id, message_id=s.poll_message_id)
        except Exception:
            pass


def _exam_over(s: QuizState) -> bool:
    return s.mode == "exam" and s.deadline is not None and utc_now() >= aware(s.deadline)


async def finish(bot: Bot, s: QuizState, stopped: bool, lang: str = "uz") -> None:
    if await quiz_store.stop(s.user_id) is None:
        return  # boshqa soʻrov allaqachon yakunlagan
    if stopped:
        await _close_poll(bot, s)
    wrong = list(s.wrong_ids)
    await quiz_store.set_last_wrong(s.user_id, wrong)
    answered = s.position - s.skipped
    if s.position:
        try:
            await progress.save_result(s.user_id, s.title, s.total, answered, s.correct, s.started_at,
                                       test_id=s.test_id, mode=s.mode)
        except Exception:
            log.exception("Natijani saqlab boʻlmadi")
    await bot.send_message(
        s.chat_id,
        texts.result(s.title, s.total, answered, s.correct, utc_now() - aware(s.started_at),
                     stopped and s.mode != "exam", lang=lang, mode=s.mode, skipped=s.skipped),
        reply_markup=menu.main_menu(s.user_id, lang),
    )
    if s.position:
        await bot.send_message(s.chat_id, t(lang, "next_step"),
                               reply_markup=menu.after_result(len(wrong), lang, s.test_id))


@router.poll_answer()
async def on_poll_answer(answer: PollAnswer, bot: Bot, db_user: Optional[User] = None) -> None:
    if answer.user is None or not answer.option_ids:
        return
    result = await quiz_store.answer(answer.poll_id, answer.user.id, answer.option_ids[0])
    if result is None:
        from bot.handlers.group import on_group_answer

        await on_group_answer(answer)
        return
    lang = lang_of(db_user, answer.user)
    try:
        await progress.record_answer(answer.user.id, result.question_id, result.is_correct)
    except Exception:
        log.exception("Javobni saqlab boʻlmadi")
    s = result.state
    if _exam_over(s):
        await _close_poll(bot, s)
        await bot.send_message(s.chat_id, t(lang, "time_up"))
        await finish(bot, s, stopped=False, lang=lang)
    elif s.finished:
        await finish(bot, s, stopped=False, lang=lang)
    else:
        await send_current(bot, s, lang)


@router.poll()
async def on_poll_update(poll: Poll, bot: Bot) -> None:
    """Soʻrovnoma yopildi (taymer tugadi): keyingi savolga oʻtamiz."""
    if not poll.is_closed:
        return
    s = await quiz_store.skip(poll.id)
    if s is None:
        from bot.handlers.group import on_group_poll_closed

        await on_group_poll_closed(poll, bot)
        return
    lang = lang_of(await access.get(s.user_id))
    if _exam_over(s):
        await bot.send_message(s.chat_id, t(lang, "time_up"))
        await finish(bot, s, stopped=False, lang=lang)
    elif s.finished:
        await finish(bot, s, stopped=False, lang=lang)
    else:
        await send_current(bot, s, lang)


@router.message(F.chat.type == "private", Command("stop"))
@router.message(F.chat.type == "private", btn("btn_stop"))
async def cmd_stop(message: Message, bot: Bot, db_user: User) -> None:
    lang = lang_of(db_user)
    s = await quiz_store.get(message.from_user.id)
    if s is None:
        await message.answer(t(lang, "no_active_quiz"), reply_markup=menu.main_menu(message.from_user.id, lang))
        return
    await finish(bot, s, stopped=True, lang=lang)
