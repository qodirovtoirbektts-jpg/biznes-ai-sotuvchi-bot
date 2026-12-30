"""Har bir xabarda: foydalanuvchini bazaga yozadi va ruxsatini tekshiradi.

Ruxsati yoʻq odam (yangi, kutayotgan, muddati tugagan yoki chiqarilgan) botning
hech bir boʻlimiga kira olmaydi. Yangi odam kirganda adminga ruxsat soʻrovi boradi.
"""
import logging
from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware, Bot
from aiogram.types import CallbackQuery, Message, TelegramObject, User as TgUser

from bot import texts
from bot.config import settings
from bot.database.models import STATUS_BLOCKED, User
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
    if user.status == STATUS_BLOCKED:
        text = texts.ACCESS_BLOCKED
    else:
        notify = await access.should_notify(user.id)
        if notify:
            await notify_admins(bot, user)
        if user.expired:
            text = texts.ACCESS_EXPIRED if notify else texts.REQUEST_WAITING
        else:
            text = texts.REQUEST_SENT if created else texts.REQUEST_WAITING

    if isinstance(event, CallbackQuery):
        await event.answer(texts.ACCESS_DENIED_ALERT, show_alert=True)
    elif isinstance(event, Message):
        if created:
            await media.send_banner(bot, event.chat.id, text, reply_markup=menu.REMOVE)
        else:
            await event.answer(text, reply_markup=menu.REMOVE)
    # PollAnswer va boshqalar — jim eʼtiborsiz qoldiriladi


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
        user, created = await access.register(tg_user.id, tg_user.username, tg_user.full_name, is_admin)
        data["is_admin"] = is_admin
        data["db_user"] = user

        if is_admin or user.has_access():
            return await handler(event, data)
        await deny(event, user, created, data["bot"])
        return None
