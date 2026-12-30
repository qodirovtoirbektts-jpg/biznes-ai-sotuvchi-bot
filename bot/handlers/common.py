"""Bosh menyu: /start (havolalar bilan), yordam, sozlamalar, til, natijalar va umumiy matn."""
from html import escape

from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import CallbackQuery, Message

from bot import texts
from bot.database.models import User
from bot.handlers.filters import btn, lang_of
from bot.i18n import LANG_TITLES, t
from bot.keyboards import menu
from bot.keyboards.menu import ActionCb, LangCb, SubjectCb
from bot.quiz.bank import get_catalog
from bot.services import media
from bot.services.access import access
from bot.services.progress import progress
from bot.services.tests_repo import tests_repo

router = Router(name="common")
router.message.filter(F.chat.type == "private")


def subject_items():
    return [(b.slug, b.name, len(b)) for b in get_catalog().banks]


@router.message(CommandStart())
async def cmd_start(message: Message, bot: Bot, db_user: User, command: CommandObject, is_admin: bool = False) -> None:
    lang = lang_of(db_user)
    await access.set_awaiting(db_user.id, None)
    arg = command.args or ""
    if arg.startswith("t_") and arg[2:].isdigit():
        from bot.handlers.tests import show_card

        test = await tests_repo.get(int(arg[2:]))
        if test is not None:
            await message.answer("👋", reply_markup=menu.main_menu(message.from_user.id, lang))
            await show_card(bot, message.chat.id, test, db_user, is_admin)
            return
    await media.send_banner(
        bot, message.chat.id,
        t(lang, "welcome", name=escape(message.from_user.first_name or "")),
        reply_markup=menu.main_menu(message.from_user.id, lang),
    )


@router.message(Command("help"))
@router.message(btn("btn_help"))
async def cmd_help(message: Message, db_user: User) -> None:
    lang = lang_of(db_user)
    await message.answer(t(lang, "help"), reply_markup=menu.main_menu(message.from_user.id, lang))


@router.message(Command("natijalar"))
@router.message(btn("btn_results"))
async def cmd_results(message: Message, db_user: User) -> None:
    s = await progress.summary(message.from_user.id)
    await message.answer(texts.summary(s.tests, s.answered, s.correct, s.percent, s.mistakes, s.recent, lang_of(db_user)))


@router.message(Command("til", "lang", "settings"))
@router.message(btn("btn_settings"))
async def cmd_settings(message: Message, db_user: User) -> None:
    from bot.handlers.pay import status_text

    lang = lang_of(db_user)
    await message.answer(
        t(lang, "settings", language=LANG_TITLES.get(lang, lang), sub=status_text(db_user, lang)),
        reply_markup=menu.settings_kb(lang, get_catalog().multi),
    )


@router.callback_query(LangCb.filter())
async def on_lang(call: CallbackQuery, callback_data: LangCb) -> None:
    code = callback_data.code if callback_data.code in LANG_TITLES else "uz"
    await access.set_lang(call.from_user.id, code)
    await call.answer(t(code, "lang_saved"))
    try:
        await call.message.delete()
    except Exception:
        pass
    await call.message.answer(t(code, "lang_saved"), reply_markup=menu.main_menu(call.from_user.id, code))


@router.message(Command("fan"))
async def cmd_subject(message: Message, db_user: User) -> None:
    current = get_catalog().bank(db_user.subject).slug
    await message.answer(t(lang_of(db_user), "choose_subject"), reply_markup=menu.subjects(subject_items(), current))


@router.callback_query(ActionCb.filter(F.name == "subjects"))
async def on_subjects(call: CallbackQuery, db_user: User) -> None:
    current = get_catalog().bank(db_user.subject).slug
    await call.message.answer(t(lang_of(db_user), "choose_subject"), reply_markup=menu.subjects(subject_items(), current))
    await call.answer()


@router.callback_query(SubjectCb.filter())
async def on_subject(call: CallbackQuery, callback_data: SubjectCb, db_user: User) -> None:
    from bot.handlers.quiz import show_ready

    bank = get_catalog().bank(callback_data.slug)
    await access.set_subject(call.from_user.id, bank.slug)
    db_user.subject = bank.slug
    await call.message.edit_text(t(lang_of(db_user), "subject_chosen", name=escape(bank.name)))
    await call.answer()
    await show_ready(call.message, db_user)


@router.message(F.text)
async def on_text(message: Message, bot: Bot, db_user: User, is_admin: bool = False) -> None:
    from bot.handlers.tests import handle_awaiting, try_text_test

    if await handle_awaiting(message, bot, db_user, is_admin):
        return
    if await try_text_test(message, bot, db_user, is_admin):
        return
    lang = lang_of(db_user)
    await message.answer(t(lang, "fallback"), reply_markup=menu.main_menu(message.from_user.id, lang))


@router.message()
async def fallback(message: Message, db_user: User) -> None:
    lang = lang_of(db_user)
    await message.answer(t(lang, "fallback"), reply_markup=menu.main_menu(message.from_user.id, lang))
