"""AI yordamchi (Claude): toʻgʻri javobni topish va har bir savolga qisqa tushuntirish.

ANTHROPIC_API_KEY muhit oʻzgaruvchisi boʻlmasa, AI tugmalari koʻrsatilmaydi.
Savollar 15 tadan boʻlib, parallel soʻrovlarda yechiladi (Vercel'da vaqt cheklovi bor).
"""
import asyncio
import json
import logging
from dataclasses import dataclass
from typing import List, Optional

from bot.config import settings

log = logging.getLogger(__name__)

MODEL = "claude-opus-5-5"
BATCH = 15
PARALLEL = 6
EXPLANATION_MAX = 190  # Telegram quiz tushuntirishi 200 belgigacha

LANG_NAMES = {"uz": "Uzbek (Latin script)", "ru": "Russian", "en": "English"}

SYSTEM = (
    "You are an expert university teacher who checks multiple-choice exam questions. "
    "For every question pick the single best option and write a short explanation a student "
    "would find genuinely helpful: why the answer is right (formula, rule, definition or a one-line "
    "calculation). Never mention option letters or numbers in the explanation, because options are "
    "shuffled for each student. Plain text only, no Markdown, no LaTeX. Keep each explanation under "
    f"{EXPLANATION_MAX} characters."
)

SCHEMA = {
    "type": "object",
    "properties": {
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "n": {"type": "integer"},
                    "answer": {"type": "integer"},
                    "explanation": {"type": "string"},
                },
                "required": ["n", "answer", "explanation"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["items"],
    "additionalProperties": False,
}


@dataclass
class Solved:
    answer: int
    explanation: str


def available() -> bool:
    return bool(settings.ANTHROPIC_API_KEY)


_client = None


def _get_client():
    global _client
    if _client is None:
        import anthropic

        _client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY, timeout=120.0, max_retries=2)
    return _client


def _prompt(batch: List[dict], lang: str) -> str:
    lines = [
        f"Write every explanation in {LANG_NAMES.get(lang, LANG_NAMES['uz'])}.",
        "If a question already has a 'given' answer, keep that answer and only explain it.",
        "Return one item per question with its number n, the 0-based index of the correct option, "
        "and the explanation.",
        "",
        json.dumps(
            [
                {"n": i, "question": q["q"], "options": q["o"],
                 **({"given": q["a"]} if q.get("a", -1) >= 0 else {})}
                for i, q in batch
            ],
            ensure_ascii=False,
        ),
    ]
    return "\n".join(lines)


async def _solve_batch(batch: List[tuple], lang: str) -> dict:
    import anthropic

    client = _get_client()
    try:
        resp = await client.beta.messages.create(
            model=MODEL,
            max_tokens=16000,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            output_config={"effort": "medium", "format": {"type": "json_schema", "schema": SCHEMA}},
            system=SYSTEM,
            messages=[{"role": "user", "content": _prompt(batch, lang)}],
        )
    except anthropic.RateLimitError:
        log.warning("AI: soʻrovlar limiti")
        return {}
    except anthropic.APIStatusError as e:
        log.warning("AI xatosi %s: %s", e.status_code, e.message)
        return {}
    except anthropic.APIConnectionError:
        log.warning("AI: tarmoq xatosi")
        return {}
    if resp.stop_reason in ("refusal", "max_tokens"):
        log.warning("AI javobi toʻliq emas: %s", resp.stop_reason)
        return {}
    text = next((b.text for b in resp.content if b.type == "text"), "")
    try:
        items = json.loads(text)["items"]
    except (ValueError, KeyError, TypeError):
        return {}
    out = {}
    by_n = dict(batch)
    for it in items:
        n = it.get("n")
        q = by_n.get(n)
        if q is None:
            continue
        ans = it.get("answer", -1)
        if not isinstance(ans, int) or not 0 <= ans < len(q["o"]):
            continue
        if q.get("a", -1) >= 0:
            ans = q["a"]
        expl = " ".join(str(it.get("explanation", "")).split())[:EXPLANATION_MAX]
        out[n] = Solved(ans, expl)
    return out


async def solve(questions: List[dict], lang: str = "uz", only: Optional[List[int]] = None) -> dict:
    """{indeks: Solved}. only — faqat shu indekslar (masalan, javobi yoʻqlari)."""
    idx = only if only is not None else list(range(len(questions)))
    items = [(i, questions[i]) for i in idx]
    batches = [items[k:k + BATCH] for k in range(0, len(items), BATCH)]
    sem = asyncio.Semaphore(PARALLEL)

    async def run(b):
        async with sem:
            return await _solve_batch(b, lang)

    results = await asyncio.gather(*(run(b) for b in batches))
    merged = {}
    for r in results:
        merged.update(r)
    return merged
