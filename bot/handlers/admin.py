"""Admin panel: foydalanuvchilar roʻyxati, ruxsat berish, muddat, chiqarib tashlash."""
import logging
from datetime import datetime, timezone

from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandObject, Filter
from aiogram.types import CallbackQuery, Message

from bot import texts
from bot.i18n import t
from bot.keyboards import menu
from bot.keyboards.menu import AdminCb
from bot.quiz.bank import get_catalog
from bot.services import media
from bot.services.access import PAGE_SIZE, access
from bot.services.progress import progress

router = Router(name="admin")
log = logging.getLogger(__name__)


class IsAdmin(Filter):
    async def __call__(self, event, is_admin: bool = False) -> bool:
        return is_admin


router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


async def panel_view():
    c = await access.counts()
    today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    st = await progress.admin_stats(since=today)
    catalog = get_catalog()
    text = texts.admin_panel(c, st["tests"], st["answers"], st["today_tests"], len(catalog), len(catalog.banks))
    return text, menu.admin_panel(c)


@router.message(Command("admin"))
@router.message(F.text == texts.BTN_ADMIN)
async def cmd_admin(message: Message) -> None:
    text, kb = await panel_view()
    await message.answer(text, reply_markup=kb)


@router.message(Command("user"))
async def cmd_user(message: Message, command: CommandObject) -> None:
    if not command.args:
        await message.answer("Ishlatish: <code>/user 123456789</code> yoki <code>/user @username</code>")
        return
    user = await access.find(command.args)
    if user is None:
        await message.answer("Bunday foydalanuvchi topilmadi (u botga hech boʻlmasa bir marta kirgan boʻlishi kerak).")
        return
    row = await access.user_row(user.id)
    await message.answer(texts.user_card(row), reply_markup=menu.user_card(user, is_self=user.id == message.from_user.id))


async def _edit(call: CallbackQuery, text: str, kb) -> None:
    try:
        await call.message.edit_text(text, reply_markup=kb, disable_web_page_preview=True)
    except Exception as exc:  # «message is not modified» va h.k.
        log.debug("Tahrirlanmadi: %s", exc)


async def _show_list(call: CallbackQuery, kind: str, page: int) -> None:
    rows, total = await access.list_users(kind, page)
    pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
    if rows == [] and page > 0:  # oxirgi sahifadagi odam oʻchgan boʻlsa
        page = pages - 1
        rows, total = await access.list_users(kind, page)
    await _edit(
        call,
        texts.user_list(kind, rows, total, page, PAGE_SIZE),
        menu.user_list(kind, [r.user.id for r in rows], page, pages, page * PAGE_SIZE + 1),
    )


async def _show_card(call: CallbackQuery, uid: int, kind: str, page: int) -> None:
    row = await access.user_row(uid)
    if row is None:
        await call.answer("Foydalanuvchi topilmadi", show_alert=True)
        return
    await _edit(call, texts.user_card(row), menu.user_card(row.user, kind, page, is_self=uid == call.from_user.id))


async def _tell(bot: Bot, uid: int, text: str, keyboard=None, banner: bool = False) -> None:
    try:
        if banner:
            await media.send_banner(bot, uid, text, reply_markup=keyboard)
        else:
            await bot.send_message(uid, text, reply_markup=keyboard)
    except Exception as exc:  # foydalanuvchi botni bloklagan boʻlishi mumkin
        log.info("Foydalanuvchiga (%s) xabar bormadi: %s", uid, exc)


@router.callback_query(AdminCb.filter())
async def on_admin(call: CallbackQuery, callback_data: AdminCb, bot: Bot) -> None:
    a, uid, kind, page = callback_data.action, callback_data.uid, callback_data.kind or "", callback_data.page

    if a == "panel":
        text, kb = await panel_view()
        await _edit(call, text, kb)
    elif a == "list":
        await _show_list(call, kind, page)
    elif a == "view":
        await _show_card(call, uid, kind, page)
    elif uid == call.from_user.id:
        await call.answer("Oʻzingizga bu amalni qoʻllab boʻlmaydi.", show_alert=True)
        return
    elif a in ("ok", "ext"):
        user = await access.approve(uid, callback_data.days)
        if user is None:
            await call.answer("Foydalanuvchi topilmadi", show_alert=True)
            return
        await _tell(bot, uid, texts.approved_notice(user.access_until, user.lang or "uz"), menu.main_menu(uid, user.lang or "uz"), banner=True)
        await call.answer("✅ Ruxsat berildi" if a == "ok" else "➕ Muddat uzaytirildi")
        await _show_card(call, uid, kind, page)
        return
    elif a == "no":
        user = await access.block(uid)
        if user:
            await _tell(bot, uid, t(user.lang or "uz", "rejected"), menu.REMOVE)
        await call.answer("❌ Rad etildi")
        await _show_card(call, uid, kind, page)
        return
    elif a == "kickq":
        user = await access.get(uid)
        if user:
            await _edit(call, texts.confirm_kick(user), menu.confirm_kick(uid, kind, page))
    elif a == "kick":
        user = await access.block(uid)
        if user:
            await _tell(bot, uid, t(user.lang or "uz", "kicked"), menu.REMOVE)
        await call.answer("🚫 Chiqarib tashlandi")
        await _show_card(call, uid, kind, page)
        return
    await call.answer()
