"""Botni polling rejimida ishga tushirish (oʻz kompyuter, VPS, Docker yoki Render).

Asosiy joylashuv — Vercel (webhook, api/webhook.py). Agar webhook oʻrnatilgan boʻlsa,
bu skript uni buzmaslik uchun ishga tushmaydi; majburlash uchun: FORCE_POLLING=1.
"""
import asyncio
import logging
import os
import sys

import aiohttp
from aiohttp import web

from bot import texts
from bot.app import ALLOWED_UPDATES, create_bot, create_dispatcher, setup_bot_profile
from bot.config import settings
from bot.database.session import init_db
from bot.quiz.bank import get_catalog

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger("quiz_bot")


async def health_handler(request: web.Request) -> web.Response:
    return web.json_response({"status": "ok", "service": texts.BOT_NAME, "questions": len(get_catalog())})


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


async def main() -> None:
    if not settings.BOT_TOKEN:
        logger.error("BOT_TOKEN berilmagan (.env yoki muhit oʻzgaruvchisi).")
        return

    bot = create_bot()
    hook = await bot.get_webhook_info()
    if hook.url and os.getenv("FORCE_POLLING") != "1":
        logger.error(
            "Bot hozir webhook orqali ishlayapti (%s). Polling uni oʻchirib qoʻyadi. "
            "Baribir ishga tushirish uchun FORCE_POLLING=1 qiling.", hook.url,
        )
        await bot.session.close()
        return

    catalog = get_catalog()
    logger.info("Savollar yuklandi: %s ta, %s ta fan", len(catalog), len(catalog.banks))
    await init_db()
    dp = create_dispatcher()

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
                await dp.start_polling(bot, allowed_updates=ALLOWED_UPDATES)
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
