"""Har bir xabarda: foydalanuvchini bazaga yozadi va ruxsatini tekshiradi.

Ruxsati yoʻq odam (yangi, kutayotgan, muddati tugagan yoki chiqarilgan) botning
hech bir boʻlimiga kira olmaydi — faqat obuna sotib olishi mumkin. Yangi odam
kirganda adminga ruxsat soʻrovi boradi. Guruh testidagi javoblar roʻyxatdan
oʻtmagan qatnashchilardan ham qabul qilinadi.
"""
import logging
from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware, Bot
from aiogram.types import CallbackQuery, Message, PollAnswer, TelegramObject, User as TgUser

from bot import texts
from bot.config import settings
from bot.database.models import STATUS_BLOCKED, User
from bot.i18n import detect, t
from bot.keyboards import menu
from bot.services import media
from bot.services.access import access

log = logging.getLogger(__name__)


async def notify_admins(bot: Bot, user: User) -> None:
    text = texts.access_request(user, expired=user.expired)
    for admin_id in settings.ADMIN_IDS:
        try:
            await bot.send_message(admin_id, text, reply_markup=menu.request_actions(user.id))
        except Exception as exc:  # admin botni bloklagan yoki hali /start bosmagan
            log.warning("Adminga (%s) xabar yuborilmadi: %s", admin_id, exc)


async def deny(event: TelegramObject, user: User, created: bool, bot: Bot) -> None:
    """Ruxsati yoʻq foydalanuvchiga javob va (kerak boʻlsa) adminga soʻrov."""
    lang = user.lang or "uz"
    if user.status == STATUS_BLOCKED:
        text = t(lang, "access_blocked")
    else:
        notify = await access.should_notify(user.id)
        if notify:
            await notify_admins(bot, user)
        if user.expired:
            text = t(lang, "access_expired") if notify else t(lang, "request_waiting")
        else:
            text = t(lang, "request_sent") if created else t(lang, "request_waiting")

    if isinstance(event, CallbackQuery):
        await event.answer(t(lang, "access_denied_alert"), show_alert=True)
        return
    if not isinstance(event, Message):
        return  # PollAnswer va boshqalar — jim eʼtiborsiz qoldiriladi
    if event.chat.type != "private":
        if created or event.text and event.text.startswith("/"):
            await event.reply(t(lang, "access_denied_alert"))
        return
    kb = menu.REMOVE
    if settings.PAYMENTS_ENABLED and user.status != STATUS_BLOCKED:
        text += t(lang, "or_buy")
        kb = menu.buy_button(lang)
    if created:
        await media.send_banner(bot, event.chat.id, text, reply_markup=kb)
    else:
        await event.answer(text, reply_markup=kb)


def _always_allowed(event: TelegramObject) -> bool:
    """Ruxsatsiz ham oʻtadigan voqealar: obuna sotib olish va toʻlov tasdigʻi."""
    if isinstance(event, CallbackQuery):
        return (event.data or "").startswith("pro:")
    if isinstance(event, Message):
        return event.successful_payment is not None
    return False


class UserMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        tg_user: TgUser | None = data.get("event_from_user")
        if tg_user is None or tg_user.is_bot:
            return None
        is_admin = tg_user.id in settings.ADMIN_IDS
        data["is_admin"] = is_admin

        if isinstance(event, PollAnswer):
            from bot.services.groups import group_store

            if await group_store.has_poll(event.poll_id):
                data["db_user"] = None
                return await handler(event, data)

        user, created = await access.register(
            tg_user.id, tg_user.username, tg_user.full_name, is_admin, lang=detect(tg_user.language_code)
        )
        data["db_user"] = user

        if is_admin or user.has_access() or _always_allowed(event):
            return await handler(event, data)
        await deny(event, user, created, data["bot"])
        return None
