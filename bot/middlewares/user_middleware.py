from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, User as TgUser

from bot.config import settings
from bot.database.models import User
from bot.database.session import async_session_maker


class UserMiddleware(BaseMiddleware):
    """Foydalanuvchini bazaga yozadi (yoki maʼlumotini yangilaydi)."""

    def __init__(self) -> None:
        self._known: set[int] = set()

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        tg_user: TgUser | None = data.get("event_from_user")
        if tg_user and tg_user.id not in self._known:
            async with async_session_maker() as session:
                db_user = await session.get(User, tg_user.id)
                if db_user is None:
                    db_user = User(id=tg_user.id)
                    session.add(db_user)
                db_user.username = tg_user.username
                db_user.full_name = tg_user.full_name or ""
                db_user.is_admin = tg_user.id in settings.ADMIN_IDS
                await session.commit()
            self._known.add(tg_user.id)

        data["is_admin"] = bool(tg_user and tg_user.id in settings.ADMIN_IDS)
        return await handler(event, data)
