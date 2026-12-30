"""Umumiy yordamchilar: tugma filtrlari (uch tilda) va foydalanuvchi tili."""
from typing import Iterable, Optional

from aiogram import F

from bot import texts
from bot.database.models import User
from bot.i18n import all_langs, detect

_LEGACY = {
    "btn_ready": texts.LEGACY_START | texts.LEGACY_TOPIC | texts.LEGACY_SUBJECT,
    "btn_mistakes": texts.LEGACY_MISTAKES,
    "btn_results": texts.LEGACY_RESULTS,
    "btn_help": texts.LEGACY_HELP,
    "btn_stop": texts.LEGACY_STOP,
}


def btn(*keys: str):
    """Reply-tugma matni: barcha tillardagi varianti va eski klaviatura matnlari."""
    values: set = set()
    for k in keys:
        values |= all_langs(k)
        values |= _LEGACY.get(k, set())
    return F.text.in_(values)


def lang_of(user: Optional[User], tg_user=None) -> str:
    if user is not None and user.lang:
        return user.lang
    return detect(getattr(tg_user, "language_code", None))


def first(items: Iterable, default=None):
    return next(iter(items), default)
