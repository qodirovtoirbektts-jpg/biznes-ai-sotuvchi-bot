import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Iterable, List, Optional, Tuple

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


class QuestionBank:
    def __init__(self, questions: Iterable[Question]):
        self.questions: List[Question] = list(questions)
        self._by_id = {q.id: q for q in self.questions}
        # mavzular PDF'dagi tartibda
        self.topics: List[str] = list(dict.fromkeys(q.topic for q in self.questions))

    @classmethod
    def from_file(cls, path: str | Path) -> "QuestionBank":
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(
            Question(
                id=item["id"],
                topic=item["topic"],
                level=item["level"],
                text=item["q"],
                options=tuple(item["options"]),
                answer=item["answer"],
            )
            for item in raw
        )

    def __len__(self) -> int:
        return len(self.questions)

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


@lru_cache(maxsize=1)
def get_bank() -> QuestionBank:
    return QuestionBank.from_file(settings.QUESTIONS_PATH)
