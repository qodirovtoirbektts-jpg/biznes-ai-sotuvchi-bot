"""Telegram'ga webhook manzilini va bot profilini oʻrnatadi.

Ishlatish (BOT_TOKEN va WEBHOOK_SECRET .env yoki muhitda boʻlishi kerak):
    python tools/set_webhook.py https://diskret-quiz-bot.vercel.app
"""
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bot.app import ALLOWED_UPDATES, create_bot, setup_bot_profile  # noqa: E402
from bot.config import settings  # noqa: E402


async def main(base_url: str) -> None:
    bot = create_bot()
    try:
        url = base_url.rstrip("/") + "/api/webhook"
        await bot.set_webhook(
            url,
            secret_token=settings.WEBHOOK_SECRET or None,
            allowed_updates=ALLOWED_UPDATES,
            drop_pending_updates=True,
        )
        await setup_bot_profile(bot)
        info = await bot.get_webhook_info()
        me = await bot.get_me()
        print(f"@{me.username} ({me.first_name}) -> {info.url}; kutayotgan: {info.pending_update_count}")
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
