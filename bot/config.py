import os
from pathlib import Path
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB = "sqlite+aiosqlite:///quiz.db"


class Settings(BaseSettings):
    BOT_TOKEN: str = Field(default="")
    ADMIN_IDS: List[int] = Field(default_factory=list)
    DATABASE_URL: str = Field(default=DEFAULT_DB)
    # Neon/Vercel integratsiyasi beradigan toʻgʻridan-toʻgʻri (pooler'siz) manzil
    DATABASE_URL_UNPOOLED: str = Field(default="")
    # Telegram webhook soʻrovlarini tekshirish uchun maxfiy kalit (Vercel rejimi)
    WEBHOOK_SECRET: str = Field(default="")
    # AI (Claude) — toʻgʻri javobni topish va tushuntirishlar. Boʻsh boʻlsa AI oʻchiq.
    ANTHROPIC_API_KEY: str = Field(default="")
    AI_DAILY_LIMIT: int = Field(default=3)  # oddiy foydalanuvchi uchun kunlik AI ishlari (admin — cheksiz)
    # Click / Payme (BotFather → Payments) provayder tokeni. Boʻsh boʻlsa faqat Telegram Stars.
    PAYMENT_PROVIDER_TOKEN: str = Field(default="")
    PAYMENTS_ENABLED: bool = Field(default=False)  # False — tariflarni faqat admin koʻradi (sinov)
    # fanlar roʻyxati (subjects.json) va savollar fayllari turgan papka
    DATA_DIR: str = Field(default=str(PROJECT_ROOT / "data"))

    @field_validator("ADMIN_IDS", mode="before")
    @classmethod
    def parse_admin_ids(cls, v):
        if isinstance(v, str):
            return [int(x) for x in (p.strip() for p in v.split(",")) if x.isdigit()]
        if isinstance(v, int):
            return [v]
        return v or []

    @property
    def database_url(self) -> str:
        url = self.DATABASE_URL_UNPOOLED or self.DATABASE_URL
        if url == DEFAULT_DB and os.getenv("VERCEL"):
            # Vercel'da faqat /tmp yoziladi. Bu vaqtinchalik zaxira: doimiy baza ulanmagan boʻlsa.
            return "sqlite+aiosqlite:////tmp/quiz.db"
        return url

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


settings = Settings()
