import asyncio
import logging
import os
import sys

import aiohttp
from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand

from bot import texts
from bot.config import settings
from bot.database.session import init_db
from bot.handlers import setup_routers
from bot.middlewares.user_middleware import UserMiddleware
from bot.quiz.bank import get_bank

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger("quiz_bot")

COMMANDS = [
    BotCommand(command="start", description="Bosh menyu"),
    BotCommand(command="test", description="Aralash test"),
    BotCommand(command="mavzu", description="Mavzu boʻyicha test"),
    BotCommand(command="xatolar", description="Xatolar ustida ishlash"),
    BotCommand(command="natijalar", description="Natijalarim"),
    BotCommand(command="stop", description="Testni toʻxtatish"),
    BotCommand(command="help", description="Yordam"),
]


async def health_handler(request: web.Request) -> web.Response:
    return web.json_response({"status": "ok", "service": texts.BOT_NAME, "questions": len(get_bank())})


async def start_health_server(port: int) -> web.AppRunner:
    """Render bepul web-servisi port ochiq boʻlishini talab qiladi."""
    app = web.Application()
    app.router.add_get("/", health_handler)
    app.router.add_get("/health", health_handler)
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", port).start()
    logger.info("Health server %s-portda ishga tushdi", port)
    return runner


async def keep_alive_pinger() -> None:
    """Render bepul tarifda servis uxlab qolmasligi uchun oʻzini 10 daqiqada bir chaqiradi."""
    ping_url = os.getenv("RENDER_EXTERNAL_URL") or os.getenv("KEEP_ALIVE_URL")
    if not ping_url:
        return
    if not ping_url.endswith("/health"):
        ping_url = f"{ping_url.rstrip('/')}/health"
    logger.info("Keep-alive: %s", ping_url)
    await asyncio.sleep(60)
    while True:
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(ping_url, timeout=aiohttp.ClientTimeout(total=15)) as resp:
                    logger.info("Keep-alive javobi: HTTP %s", resp.status)
        except Exception as exc:
            logger.debug("Keep-alive xatosi: %s", exc)
        await asyncio.sleep(600)


async def setup_bot_profile(bot: Bot) -> None:
    """Buyruqlar, nom va tavsifni Telegram'da yangilaydi (eski sotuvchi bot matnlari oʻrniga)."""
    try:
        await bot.set_my_commands(COMMANDS)
        me = await bot.get_me()
        if me.first_name != texts.BOT_NAME:
            await bot.set_my_name(name=texts.BOT_NAME)
        await bot.set_my_short_description(short_description=texts.SHORT_DESCRIPTION)
        await bot.set_my_description(description=texts.DESCRIPTION)
    except Exception as exc:  # cheklovga tushsa ham bot ishlayveradi
        logger.warning("Bot profilini yangilab boʻlmadi: %s", exc)


async def main() -> None:
    if not settings.BOT_TOKEN:
        logger.error("BOT_TOKEN berilmagan (.env yoki muhit oʻzgaruvchisi).")
        return

    bank = get_bank()
    logger.info("Savollar yuklandi: %s ta, %s ta mavzu", len(bank), len(bank.topics))
    await init_db()

    bot = Bot(token=settings.BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher(storage=MemoryStorage())

    @dp.error()
    async def on_error(event) -> bool:
        logger.error("Ushlanmagan xato: %s", event.exception, exc_info=event.exception)
        return True

    user_mw = UserMiddleware()
    dp.message.outer_middleware(user_mw)
    dp.callback_query.outer_middleware(user_mw)
    dp.poll_answer.outer_middleware(user_mw)
    dp.include_router(setup_routers())

    web_runner = None
    port = os.getenv("PORT")
    if port and port.isdigit():
        web_runner = await start_health_server(int(port))
    pinger = asyncio.create_task(keep_alive_pinger())

    await bot.delete_webhook(drop_pending_updates=True)
    await setup_bot_profile(bot)
    me = await bot.get_me()
    logger.info("Bot ishga tushdi: @%s", me.username)

    try:
        while True:
            try:
                await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
                break
            except (KeyboardInterrupt, SystemExit):
                break
            except Exception as exc:
                logger.error("Aloqa uzildi: %s. 5 soniyadan keyin qayta ulanadi...", exc)
                await asyncio.sleep(5)
    finally:
        pinger.cancel()
        if web_runner:
            await web_runner.cleanup()
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot toʻxtatildi.")
