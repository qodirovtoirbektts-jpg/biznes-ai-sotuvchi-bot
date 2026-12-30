"""Savollar bazasi: bir nechta fan, har birida mavzular.

Fanlar roʻyxati — data/subjects.json:
    [{"slug": "diskret", "name": "Diskret matematika", "file": "questions.json"}, ...]
Yangi fan qoʻshish: savollar faylini data/ ichiga qoʻying va roʻyxatga bitta qator yozing.
Savol ID'lari barcha fanlar boʻyicha takrorlanmasligi kerak (xatolar jadvali ID boʻyicha ishlaydi):
masalan 2-fan 10001 dan, 3-fan 20001 dan boshlansin.
"""
import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

from bot.config import settings

LEVEL_NAMES = {1: "oson", 2: "oʻrta", 3: "qiyin"}


@dataclass(frozen=True)
class Question:
    id: int
    topic: str
    level: int  # PDF'dagi ?, ??, ??? belgilari: 1 — oson, 2 — oʻrta, 3 — qiyin
    text: str
    options: Tuple[str, ...]
    answer: int  # options ichidagi toʻgʻri javob indeksi
    explanation: str = ""  # quiz tushuntirishi (💡), 200 belgigacha


class QuestionBank:
    def __init__(self, questions: Iterable[Question], slug: str = "", name: str = ""):
        self.slug = slug
        self.name = name
        self.questions: List[Question] = list(questions)
        self._by_id = {q.id: q for q in self.questions}
        # mavzular fayldagi tartibda
        self.topics: List[str] = list(dict.fromkeys(q.topic for q in self.questions))

    @classmethod
    def from_file(cls, path: str | Path, slug: str = "", name: str = "") -> "QuestionBank":
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(
            (
                Question(
                    id=item["id"],
                    topic=item["topic"],
                    level=item.get("level", 1),
                    text=item["q"],
                    options=tuple(item["options"]),
                    answer=item["answer"],
                    explanation=item.get("e", ""),
                )
                for item in raw
            ),
            slug=slug,
            name=name,
        )

    def __len__(self) -> int:
        return len(self.questions)

    def __contains__(self, question_id: int) -> bool:
        return question_id in self._by_id

    def get(self, question_id: int) -> Optional[Question]:
        return self._by_id.get(question_id)

    def ids(self, topic: Optional[str] = None, min_level: int = 1) -> List[int]:
        return [
            q.id
            for q in self.questions
            if (topic is None or q.topic == topic) and q.level >= min_level
        ]

    def topic_count(self, topic: str) -> int:
        return sum(1 for q in self.questions if q.topic == topic)


class Catalog:
    """Barcha fanlar. Birinchisi — standart fan."""

    def __init__(self, banks: List[QuestionBank]):
        if not banks:
            raise ValueError("Birorta ham fan yoʻq")
        self.banks = banks
        self._by_slug: Dict[str, QuestionBank] = {b.slug: b for b in banks}
        self._question_bank: Dict[int, QuestionBank] = {}
        for b in banks:
            for q in b.questions:
                if q.id in self._question_bank:
                    raise ValueError(f"Savol ID {q.id} ikki fanda takrorlangan: {self._question_bank[q.id].slug}, {b.slug}")
                self._question_bank[q.id] = b

    @classmethod
    def from_dir(cls, data_dir: Path) -> "Catalog":
        manifest = data_dir / "subjects.json"
        items = json.loads(manifest.read_text(encoding="utf-8"))
        return cls([QuestionBank.from_file(data_dir / i["file"], i["slug"], i["name"]) for i in items])

    @property
    def default(self) -> QuestionBank:
        return self.banks[0]

    @property
    def multi(self) -> bool:
        return len(self.banks) > 1

    def bank(self, slug: Optional[str]) -> QuestionBank:
        return self._by_slug.get(slug or "", self.default)

    def question(self, question_id: int) -> Optional[Question]:
        b = self._question_bank.get(question_id)
        return b.get(question_id) if b else None

    def __len__(self) -> int:
        return sum(len(b) for b in self.banks)


@lru_cache(maxsize=1)
def get_catalog() -> Catalog:
    return Catalog.from_dir(Path(settings.DATA_DIR))


def get_bank(slug: Optional[str] = None) -> QuestionBank:
    return get_catalog().bank(slug)
