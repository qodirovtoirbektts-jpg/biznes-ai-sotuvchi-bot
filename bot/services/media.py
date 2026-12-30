"""«AI QUIZ BOT» rasmini yuborish. Telegram file_id keshlanadi, rasm har safar qayta yuklanmaydi."""
import logging
from pathlib import Path
from typing import Optional

from aiogram import Bot
from aiogram.types import FSInputFile

from bot.config import PROJECT_ROOT

BANNER = PROJECT_ROOT / "assets" / "banner.jpg"
CAPTION_LIMIT = 1024
log = logging.getLogger(__name__)

_file_id: Optional[str] = None


async def send_banner(bot: Bot, chat_id: int, caption: str, reply_markup=None, path: Path = BANNER) -> None:
    global _file_id
    if len(caption) > CAPTION_LIMIT or not (_file_id or path.exists()):
        await bot.send_message(chat_id, caption, reply_markup=reply_markup)
        return
    try:
        msg = await bot.send_photo(chat_id, _file_id or FSInputFile(path), caption=caption, reply_markup=reply_markup)
        if msg.photo:
            _file_id = msg.photo[-1].file_id
    except Exception as exc:
        log.warning("Rasm yuborilmadi: %s", exc)
        _file_id = None
        await bot.send_message(chat_id, caption, reply_markup=reply_markup)
