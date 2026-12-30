"""Bot profilini yangilaydi: nom, tavsif, buyruqlar va «AI QUIZ BOT» surati (assets/avatar.jpg).

Webhook'ga tegmaydi. Ishlatish (BOT_TOKEN .env'da):
    python tools/update_profile.py
"""
import asyncio
import json
import os
import sys

import aiohttp

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bot.app import create_bot, setup_bot_profile  # noqa: E402
from bot.config import PROJECT_ROOT, settings  # noqa: E402

AVATAR = PROJECT_ROOT / "assets" / "avatar.jpg"


async def set_photo() -> None:
    """setMyProfilePhoto — yangi Bot API metodi, shuning uchun toʻgʻridan-toʻgʻri soʻrov."""
    url = f"https://api.telegram.org/bot{settings.BOT_TOKEN}/setMyProfilePhoto"
    form = aiohttp.FormData()
    form.add_field("photo", json.dumps({"type": "static", "photo": "attach://avatar"}))
    form.add_field("avatar", AVATAR.read_bytes(), filename="avatar.jpg", content_type="image/jpeg")
    async with aiohttp.ClientSession() as s:
        async with s.post(url, data=form) as r:
            body = await r.json()
    print("Profil surati:", "oʻrnatildi" if body.get("ok") else body.get("description"))


async def main() -> None:
    bot = create_bot()
    try:
        await setup_bot_profile(bot)
        me = await bot.get_me()
        print(f"@{me.username}: {me.first_name}")
    finally:
        await bot.session.close()
    await set_photo()


if __name__ == "__main__":
    asyncio.run(main())
