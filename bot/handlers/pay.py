"""Obuna: tariflar, hisob (invoice), toʻlovni tasdiqlash va ruxsatni avtomatik uzaytirish."""
import logging
from html import escape
from typing import Optional

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, LabeledPrice, Message, PreCheckoutQuery

from bot import texts
from bot.config import settings
from bot.database.models import STATUS_APPROVED, User
from bot.handlers.filters import btn, lang_of
from bot.i18n import t
from bot.keyboards import menu
from bot.keyboards.menu import ProCb
from bot.services import payments
from bot.services.access import access
from bot.services.payments import PLANS, payments_repo

router = Router(name="pay")
log = logging.getLogger(__name__)


def status_text(user: Optional[User], lang: str) -> str:
    if user is None or user.status != STATUS_APPROVED or user.expired:
        return t(lang, "sub_none")
    if user.access_until is None:
        return t(lang, "sub_unlimited")
    return t(lang, "sub_until", d=texts.local(user.access_until, "%d.%m.%Y"))


def _enabled(user_id: int) -> bool:
    return settings.PAYMENTS_ENABLED or user_id in settings.ADMIN_IDS


async def show_plans(message: Message, user: Optional[User], user_id: int) -> None:
    lang = lang_of(user)
    if not _enabled(user_id):
        await message.answer(t(lang, "pro_off"))
        return
    text = t(lang, "pro", status=status_text(user, lang))
    if not settings.PAYMENTS_ENABLED:
        text += "\n\n🧪 <i>Toʻlovlar hozircha faqat admin uchun ochiq (sinov). Hammaga ochish: PAYMENTS_ENABLED=true.</i>"
    await message.answer(text, reply_markup=menu.plans(lang, payments.card_enabled()))


@router.message(F.chat.type == "private", Command("pro"))
@router.message(F.chat.type == "private", btn("btn_pro"))
async def cmd_pro(message: Message, db_user: Optional[User] = None) -> None:
    await show_plans(message, db_user, message.from_user.id)


@router.callback_query(ProCb.filter())
async def on_pro(call: CallbackQuery, callback_data: ProCb, bot: Bot, db_user: Optional[User] = None) -> None:
    user = db_user or await access.get(call.from_user.id)
    lang = lang_of(user, call.from_user)
    if not callback_data.plan:
        await call.answer()
        await show_plans(call.message, user, call.from_user.id)
        return
    plan = PLANS.get(callback_data.plan)
    currency = callback_data.cur if callback_data.cur in ("XTR", "UZS") else "XTR"
    if plan is None or not _enabled(call.from_user.id) or (currency == "UZS" and not payments.card_enabled()):
        await call.answer()
        return
    await call.answer()
    name = t(lang, f"plan_{plan.code}")
    await bot.send_invoice(
        chat_id=call.message.chat.id,
        title=t(lang, "invoice_title", name=name),
        description=t(lang, "invoice_desc", name=name),
        payload=payments.payload(plan, currency, call.from_user.id),
        provider_token="" if currency == "XTR" else settings.PAYMENT_PROVIDER_TOKEN,
        currency=currency,
        prices=[LabeledPrice(label=name, amount=payments.amount(plan, currency))],
    )


@router.pre_checkout_query()
async def on_pre_checkout(query: PreCheckoutQuery) -> None:
    parsed = payments.parse_payload(query.invoice_payload)
    ok = parsed is not None and parsed[2] == query.from_user.id and query.total_amount == payments.amount(parsed[0], parsed[1])
    await query.answer(ok=ok, error_message=None if ok else "Hisob eskirgan. Iltimos, tarifni qaytadan tanlang.")


@router.message(F.successful_payment)
async def on_paid(message: Message, bot: Bot, db_user: Optional[User] = None) -> None:
    sp = message.successful_payment
    parsed = payments.parse_payload(sp.invoice_payload)
    if parsed is None:
        return
    plan, currency, _ = parsed
    uid = message.from_user.id
    fresh = await payments_repo.record(uid, plan, currency, sp.total_amount, sp.telegram_payment_charge_id)
    if not fresh:
        return  # bu toʻlov allaqachon hisobga olingan
    unlimited = db_user is not None and db_user.status == STATUS_APPROVED and db_user.access_until is None
    # cheksiz ruxsati borlarning muddati qisqartirilmaydi; qolganlarga kunlar qoʻshiladi
    user = db_user if unlimited else await access.approve(uid, days=plan.days)
    lang = lang_of(user, message.from_user)
    until = texts.local(user.access_until, "%d.%m.%Y") if user and user.access_until else "♾"
    await message.answer(t(lang, "paid", d=until), reply_markup=menu.main_menu(uid, lang))
    price = payments.price_label(plan, currency)
    for admin_id in settings.ADMIN_IDS:
        try:
            await bot.send_message(
                admin_id,
                f"💰 <b>Yangi toʻlov</b>\n👤 {texts.user_link(user) if user else uid}\n"
                f"📦 {plan.days} kun · {escape(price)}\n📅 Muddat: {until}",
            )
        except Exception as exc:
            log.warning("Adminga toʻlov xabari bormadi: %s", exc)
