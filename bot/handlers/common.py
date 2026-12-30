from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import CallbackQuery, Message

from bot import texts
from bot.database.models import User
from bot.keyboards import menu
from bot.keyboards.menu import SubjectCb
from bot.quiz.bank import get_catalog
from bot.services import media
from bot.services.access import access
from bot.services.progress import progress

router = Router(name="common")


def btn(text: str):
    """Tugma matni (eski, emoji'siz klaviatura ham qabul qilinadi)."""
    return F.text.in_({text, texts.LEGACY.get(text, text)})


def subject_items():
    return [(b.slug, b.name, len(b)) for b in get_catalog().banks]


@router.message(CommandStart())
async def cmd_start(message: Message, db_user: User) -> None:
    catalog = get_catalog()
    await media.send_banner(
        message.bot,
        message.chat.id,
        texts.welcome(message.from_user.first_name or "", [(b.name, len(b), len(b.topics)) for b in catalog.banks]),
        reply_markup=menu.main_menu(message.from_user.id),
    )
    if catalog.multi and db_user.subject not in {b.slug for b in catalog.banks}:
        await message.answer(texts.CHOOSE_SUBJECT, reply_markup=menu.subjects(subject_items()))


@router.message(Command("fan"))
@router.message(btn(texts.BTN_SUBJECT))
async def cmd_subject(message: Message, db_user: User) -> None:
    current = get_catalog().bank(db_user.subject).slug
    await message.answer(texts.CHOOSE_SUBJECT, reply_markup=menu.subjects(subject_items(), current))


@router.callback_query(SubjectCb.filter())
async def on_subject(call: CallbackQuery, callback_data: SubjectCb) -> None:
    bank = get_catalog().bank(callback_data.slug)
    await access.set_subject(call.from_user.id, bank.slug)
    await call.message.edit_text(texts.subject_chosen(bank.name))
    await call.answer()
    await call.message.answer(texts.NEXT_STEP, reply_markup=menu.after_result(0))


@router.message(Command("help"))
@router.message(btn(texts.BTN_HELP))
async def cmd_help(message: Message) -> None:
    await message.answer(texts.HELP, reply_markup=menu.main_menu(message.from_user.id))


@router.message(Command("natijalar"))
@router.message(btn(texts.BTN_RESULTS))
async def cmd_results(message: Message) -> None:
    s = await progress.summary(message.from_user.id)
    await message.answer(texts.summary(s.tests, s.answered, s.correct, s.percent, s.mistakes, s.recent))


@router.message()
async def fallback(message: Message) -> None:
    await message.answer("Menyudan tanlang yoki /help buyrugʻini yuboring.", reply_markup=menu.main_menu(message.from_user.id))
