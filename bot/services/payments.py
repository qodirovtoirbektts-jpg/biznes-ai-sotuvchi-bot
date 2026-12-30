"""Obuna tariflari va toʻlovlar (Telegram Stars yoki Click/Payme provayderi orqali)."""
from dataclasses import dataclass
from typing import Dict, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from bot.config import settings
from bot.database.models import Payment
from bot.database.session import async_session_maker as default_maker


@dataclass(frozen=True)
class Plan:
    code: str  # w | m | q
    days: int
    stars: int
    uzs: int  # soʻm


PLANS: Dict[str, Plan] = {
    "w": Plan("w", 7, 50, 7_000),
    "m": Plan("m", 30, 150, 19_000),
    "q": Plan("q", 90, 350, 45_000),
}


def card_enabled() -> bool:
    return bool(settings.PAYMENT_PROVIDER_TOKEN)


def payload(plan: Plan, currency: str, user_id: int) -> str:
    return f"sub:{plan.code}:{currency}:{user_id}"


def parse_payload(value: str) -> Optional[tuple]:
    parts = (value or "").split(":")
    if len(parts) != 4 or parts[0] != "sub" or parts[1] not in PLANS or parts[2] not in ("XTR", "UZS"):
        return None
    try:
        return PLANS[parts[1]], parts[2], int(parts[3])
    except ValueError:
        return None


def amount(plan: Plan, currency: str) -> int:
    """Telegram uchun eng kichik birlikda: Stars — butun, soʻm — tiyin (×100)."""
    return plan.stars if currency == "XTR" else plan.uzs * 100


def price_label(plan: Plan, currency: str) -> str:
    if currency == "XTR":
        return f"{plan.stars} ⭐"
    return f"{plan.uzs:,}".replace(",", " ") + " soʻm"


class PaymentsRepo:
    def __init__(self, session_maker: async_sessionmaker[AsyncSession] = default_maker):
        self._maker = session_maker

    async def record(self, user_id: int, plan: Plan, currency: str, total: int, charge_id: str) -> bool:
        """Toʻlovni yozadi. Takroriy (bir xil charge_id) boʻlsa — False."""
        async with self._maker() as s:
            if await s.scalar(select(Payment.id).where(Payment.charge_id == charge_id)):
                return False
            s.add(Payment(user_id=user_id, plan=plan.code, days=plan.days, currency=currency, amount=total,
                          charge_id=charge_id))
            await s.commit()
            return True


payments_repo = PaymentsRepo()
