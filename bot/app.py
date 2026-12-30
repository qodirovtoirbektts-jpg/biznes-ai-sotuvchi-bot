"""Dispatcher va bot profilini sozlash: polling (run.py) va webhook (api/webhook.py) uchun umumiy."""
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand, BotCommandScopeAllGroupChats, BotCommandScopeChat, ErrorEvent

from bot import texts
from bot.config import settings
from bot.handlers import setup_routers
from bot.middlewares.user_middleware import UserMiddleware

logger = logging.getLogger("quiz_bot")

ALLOWED_UPDATES = ["message", "callback_query", "poll_answer", "poll", "pre_checkout_query"]

COMMANDS = [
    BotCommand(command="start", description="Bosh menyu"),
    BotCommand(command="test", description="Tayyor fanlar"),
    BotCommand(command="xatolar", description="Xatolar ustida ishlash"),
    BotCommand(command="natijalar", description="Natijalarim"),
    BotCommand(command="pro", description="Obuna"),
    BotCommand(command="til", description="Til va sozlamalar"),
    BotCommand(command="stop", description="Testni toʻxtatish"),
    BotCommand(command="help", description="Yordam"),
]

GROUP_COMMANDS = [
    BotCommand(command="quiz", description="Guruhda test: /quiz ID"),
    BotCommand(command="stop", description="Testni toʻxtatish"),
]

ADMIN_COMMANDS = COMMANDS + [
    BotCommand(command="admin", description="Admin panel"),
    BotCommand(command="user", description="Foydalanuvchini topish: /user ID"),
]


def create_bot() -> Bot:
    return Bot(token=settings.BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))


def create_dispatcher() -> Dispatcher:
    """Bir jarayonda faqat bir marta chaqiriladi (routerlar qayta ulanmaydi)."""
    dp = Dispatcher(storage=MemoryStorage())

    @dp.error()
    async def on_error(event: ErrorEvent) -> bool:
        logger.error("Ushlanmagan xato: %s", event.exception, exc_info=event.exception)
        return True

    user_mw = UserMiddleware()
    dp.message.outer_middleware(user_mw)
    dp.callback_query.outer_middleware(user_mw)
    dp.poll_answer.outer_middleware(user_mw)
    dp.include_router(setup_routers())
    return dp


async def setup_bot_profile(bot: Bot) -> None:
    """Buyruqlar, nom va tavsifni Telegram'da yangilaydi (eski sotuvchi bot matnlari oʻrniga)."""
    try:
        await bot.set_my_commands(COMMANDS)
        await bot.set_my_commands(GROUP_COMMANDS, scope=BotCommandScopeAllGroupChats())
        for admin_id in settings.ADMIN_IDS:
            try:
                await bot.set_my_commands(ADMIN_COMMANDS, scope=BotCommandScopeChat(chat_id=admin_id))
            except Exception as exc:  # admin hali botga /start bosmagan
                logger.warning("Admin buyruqlari oʻrnatilmadi (%s): %s", admin_id, exc)
        me = await bot.get_me()
        if me.first_name != texts.BOT_NAME:
            await bot.set_my_name(name=texts.BOT_NAME)
        await bot.set_my_short_description(short_description=texts.SHORT_DESCRIPTION)
        await bot.set_my_description(description=texts.DESCRIPTION)
    except Exception as exc:  # cheklovga tushsa ham bot ishlayveradi
        logger.warning("Bot profilini yangilab boʻlmadi: %s", exc)
