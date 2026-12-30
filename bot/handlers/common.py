from datetime import datetime, timezone

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

from bot import texts
from bot.keyboards import menu
from bot.quiz.bank import get_bank
from bot.services.progress import progress

router = Router(name="common")


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    bank = get_bank()
    await message.answer(
        texts.welcome(message.from_user.first_name or "", len(bank), len(bank.topics)),
        reply_markup=menu.main_menu(),
    )


@router.message(Command("help"))
@router.message(F.text == texts.BTN_HELP)
async def cmd_help(message: Message) -> None:
    await message.answer(texts.HELP, reply_markup=menu.main_menu())


@router.message(Command("natijalar"))
@router.message(F.text == texts.BTN_RESULTS)
async def cmd_results(message: Message) -> None:
    s = await progress.summary(message.from_user.id)
    await message.answer(texts.summary(s.tests, s.answered, s.correct, s.percent, s.mistakes, s.recent))


@router.message(Command("admin"))
async def cmd_admin(message: Message, is_admin: bool) -> None:
    if not is_admin:
        return
    today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    st = await progress.admin_stats(since=today)
    await message.answer(texts.admin_stats(st["users"], st["tests"], st["answers"], st["today_tests"], len(get_bank())))


@router.message()
async def fallback(message: Message) -> None:
    await message.answer("Menyudan tanlang yoki /help buyrugʻini yuboring.", reply_markup=menu.main_menu())
