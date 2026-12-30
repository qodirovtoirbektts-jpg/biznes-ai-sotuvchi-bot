from pathlib import Path
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    BOT_TOKEN: str = Field(default="")
    ADMIN_IDS: List[int] = Field(default_factory=list)
    DATABASE_URL: str = Field(default="sqlite+aiosqlite:///quiz.db")
    QUESTIONS_PATH: str = Field(default=str(PROJECT_ROOT / "data" / "questions.json"))
    # Har bir savolga beriladigan vaqt (soniya). 0 — vaqt cheklanmagan.
    # Telegram 5 dan 600 soniyagacha ruxsat beradi.
    QUESTION_TIME: int = Field(default=0)

    @field_validator("ADMIN_IDS", mode="before")
    @classmethod
    def parse_admin_ids(cls, v):
        if isinstance(v, str):
            return [int(x) for x in (p.strip() for p in v.split(",")) if x.isdigit()]
        if isinstance(v, int):
            return [v]
        return v or []

    @field_validator("QUESTION_TIME")
    @classmethod
    def clamp_question_time(cls, v: int) -> int:
        if v <= 0:
            return 0
        return max(5, min(v, 600))

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


settings = Settings()
