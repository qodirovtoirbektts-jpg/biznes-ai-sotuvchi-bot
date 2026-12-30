"""Vercel serverless funksiyasi: Telegram webhook soʻrovlarini qabul qiladi.

Kompyuter oʻchiq boʻlsa ham bot ishlayveradi: Telegram har bir yangi xabarni
shu manzilga yuboradi, funksiya uni ishlab, javob qaytaradi.
"""
import asyncio
import hmac
import json
import logging
import os
import sys
from http.server import BaseHTTPRequestHandler

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bot import texts  # noqa: E402
from bot.app import create_bot, create_dispatcher  # noqa: E402
from bot.config import settings  # noqa: E402
from bot.database.session import init_db  # noqa: E402
from bot.quiz.bank import get_catalog  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
log = logging.getLogger("webhook")

_dp = create_dispatcher()
_db_ready = False


async def _process(update: dict) -> None:
    global _db_ready
    if not _db_ready:
        await init_db()
        _db_ready = True
    bot = create_bot()
    try:
        await _dp.feed_raw_update(bot, update)
    finally:
        await bot.session.close()


class handler(BaseHTTPRequestHandler):
    def _reply(self, code: int, body: dict) -> None:
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        db = "postgres" if settings.database_url.startswith("postgres") else "sqlite"
        self._reply(200, {"status": "ok", "service": texts.BOT_NAME, "questions": len(get_catalog()), "db": db})

    def do_POST(self) -> None:
        secret = settings.WEBHOOK_SECRET
        got = self.headers.get("X-Telegram-Bot-Api-Secret-Token") or ""
        if secret and not hmac.compare_digest(got, secret):
            self._reply(403, {"ok": False})
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
            update = json.loads(self.rfile.read(length) or b"{}")
            asyncio.run(_process(update))
        except Exception:
            # 200 qaytaramiz: aks holda Telegram bitta buzuq xabarni toʻxtovsiz qayta yuboradi
            log.exception("Update ishlanmadi")
        self._reply(200, {"ok": True})
