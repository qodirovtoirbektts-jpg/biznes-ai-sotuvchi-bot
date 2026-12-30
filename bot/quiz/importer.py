"""Matn, TXT, Word (.docx) va PDF fayllardan test savollarini ajratib olish.

Qoʻllab-quvvatlanadigan formatlar (aralash ham boʻlishi mumkin):

1) Raqamlangan:
       1. Savol matni            (yoki 1) Savol)
       A) variant                (A. / a) / А) — kirillcha ham)
       *B) toʻgʻri variant       (* + # belgisi variant oldida yoki oxirida)
       Javob: B                  (ixtiyoriy, belgi oʻrniga)

2) HEMIS / «++++ ====» formati:
       Savol matni
       ====
       #toʻgʻri variant
       ====
       xato variant
       ++++

3) «?» formati:
       ? Savol matni
       + toʻgʻri variant
       - xato variant

4) Boʻsh qator bilan ajratilgan bloklar: birinchi qator — savol, qolganlari — variantlar
   (toʻgʻrisi * yoki + bilan belgilangan).

Oxirida javoblar kaliti ham boʻlishi mumkin: «1-B 2-A 3-D» yoki «1.B, 2.A».
"""
import io
import re
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

MAX_OPTIONS = 10  # Telegram quiz cheklovi
LETTERS = "ABCDEFGHIJ"
_CYR = {"А": "A", "В": "B", "С": "C", "Д": "D", "Е": "E", "Б": "B", "Г": "D"}

_Q_NUM = re.compile(r"^\s*(?:savol|вопрос|question)?\s*(\d{1,4})\s*(?:[.)]|-\s)\s*(.*\S.*)$", re.I)
_Q_MARK = re.compile(r"^\s*\?\s*(.+)$")
_OPT = re.compile(
    r"^\s*([*+#]?)\s*([A-Ja-jАВСДЕБГавсдебг])\s*[).]\s*([*+#]?)\s*(.*?)\s*([*+#]?)\s*$"
)
_OPT_SIGN = re.compile(r"^\s*([+\-*#])\s*(\S.*)$")
_ANSWER_LINE = re.compile(
    r"^\s*(?:to[ʻ'`’]?g[ʻ'`’]?ri\s+|правильный\s+|correct\s+)?(?:javob|answer|ответ|kalit)\s*[:\-]\s*([A-Ja-jАВСДЕ])\b",
    re.I,
)
_KEY_PAIR = re.compile(r"(\d{1,4})\s*[-.)=:]\s*([A-Ja-jАВСДЕ])\b")
_INLINE = re.compile(r"\s+(?=[*+#]?[A-J]\s*\)\s*\S)")


@dataclass
class Parsed:
    q: str
    options: List[str]
    answer: int = -1  # -1 — belgilanmagan
    marks: int = 0  # nechta variant belgilangan (1 dan koʻp boʻlsa — noaniq)

    def as_dict(self) -> dict:
        return {"q": self.q, "o": self.options, "a": self.answer, "e": ""}


@dataclass
class ImportResult:
    questions: List[Parsed] = field(default_factory=list)
    skipped: int = 0  # variantlari yetarli boʻlmagan bloklar
    ambiguous: int = 0  # bir nechta toʻgʻri javob belgilangan

    @property
    def unanswered(self) -> int:
        return sum(1 for q in self.questions if q.answer < 0)


def _letter_index(ch: str) -> int:
    ch = _CYR.get(ch.upper(), ch.upper())
    return LETTERS.index(ch) if ch in LETTERS else -1


def _clean(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def normalize(text: str) -> str:
    text = text.replace("\ufeff", "").replace("\r\n", "\n").replace("\r", "\n").replace("\u00a0", " ")
    text = text.replace("\u2028", "\n").replace("\t", " ")
    return text


def _finish(cur: Optional[Parsed], res: ImportResult) -> None:
    if cur is None:
        return
    cur.q = _clean(cur.q)
    cur.options = [_clean(o) for o in cur.options if _clean(o)][:MAX_OPTIONS]
    if not cur.q or len(cur.options) < 2:
        res.skipped += 1
        return
    if cur.marks > 1:
        res.ambiguous += 1
        cur.answer = -1
    if cur.answer >= len(cur.options):
        cur.answer = -1
    res.questions.append(cur)


def _parse_hemis(text: str) -> ImportResult:
    res = ImportResult()
    for block in re.split(r"\n\s*\+{4,}\s*\n?", "\n" + text + "\n"):
        parts = [p.strip() for p in re.split(r"\n\s*={4,}\s*\n?", block) if p.strip()]
        if not parts:
            continue
        q = Parsed(q=re.sub(r"^\s*\d{1,4}\s*[.)]\s*", "", parts[0]), options=[])
        for opt in parts[1:]:
            if opt.startswith("#"):
                q.answer = len(q.options)
                q.marks += 1
                opt = opt[1:]
            q.options.append(opt)
        _finish(q, res)
    return res


def _apply_key(text: str, res: ImportResult) -> None:
    """Oxiridagi «1-B 2-A ...» kalitini belgilanmagan savollarga qoʻllaydi."""
    tail = "\n".join(text.strip().splitlines()[-40:])
    pairs = _KEY_PAIR.findall(tail)
    if len(pairs) < max(2, len(res.questions) // 2):
        return
    key = {int(n): _letter_index(l) for n, l in pairs}
    for i, q in enumerate(res.questions, start=1):
        if q.answer < 0 and key.get(i, -1) >= 0 and key[i] < len(q.options):
            q.answer = key[i]


def _split_inline(line: str) -> List[str]:
    """«1. Savol A) x B) y C) z» yoki «A) x B) y» — bir qatordagi variantlarni ajratadi."""
    if not re.search(r"(^|\s)[*+#]?A\s*\)\s*\S", line) or not re.search(r"\s[*+#]?B\s*\)\s*\S", line):
        return [line]
    parts = _INLINE.split(line)
    # faqat A, B, C... ketma-ketligi saqlansa boʻlamiz
    letters = [re.match(r"[*+#]?([A-J])", p.strip()) for p in parts[1:]]
    seq = [m.group(1) for m in letters if m]
    start = "A" if parts[0].lstrip("*+#").startswith("A") else None
    expected = list(LETTERS[1 if start else 0: (1 if start else 0) + len(seq)])
    if seq != expected:
        return [line]
    return [p.strip() for p in parts if p.strip()]


def _structured(text: str) -> ImportResult:
    """1-3 formatlar: raqamli savollar, harfli yoki +/- variantlar."""
    res = ImportResult()
    cur: Optional[Parsed] = None
    sign_mode = False
    last = None  # "q" | "o"
    lines: List[str] = []
    for raw in text.split("\n"):
        lines.extend(_split_inline(raw.strip()) if raw.strip() else [""])
    for line in lines:
        if not line:
            continue
        m_ans = _ANSWER_LINE.match(line)
        if m_ans and cur is not None:
            idx = _letter_index(m_ans.group(1))
            if idx >= 0 and cur.marks == 0:
                cur.answer = idx
            continue
        m_opt = _OPT.match(line)
        if cur is not None and m_opt and _letter_index(m_opt.group(2)) == len(cur.options) and not sign_mode:
            pre, _, mid, body, post = m_opt.groups()
            if pre or mid or post:
                cur.answer = len(cur.options)
                cur.marks += 1
            cur.options.append(body)
            last = "o"
            continue
        m_sign = _OPT_SIGN.match(line)
        signs_used = sign_mode or (cur is not None and cur.options and last == "o" and getattr(cur, "_signs", False))
        if cur is not None and m_sign and not _Q_NUM.match(line) and (signs_used or (last == "q" and not cur.options)):
            sign, body = m_sign.groups()
            if sign in "+*#":
                cur.answer = len(cur.options)
                cur.marks += 1
            cur.options.append(body)
            cur._signs = True
            last = "o"
            continue
        m_q = _Q_NUM.match(line)
        m_mark = _Q_MARK.match(line)
        if m_q or m_mark:
            _finish(cur, res)
            cur = Parsed(q=(m_q.group(2) if m_q else m_mark.group(1)), options=[])
            sign_mode = bool(m_mark and not m_q)
            last = "q"
            continue
        if cur is None:
            cur = Parsed(q=line, options=[])
            last = "q"
        elif last == "o":
            cur.options[-1] += " " + line
        else:
            cur.q += " " + line
    _finish(cur, res)
    return res


def _blocks(text: str) -> ImportResult:
    """4-format: boʻsh qator bilan ajratilgan bloklar, birinchi qator — savol."""
    res = ImportResult()
    for block in re.split(r"\n\s*\n", text):
        rows = [r.strip() for r in block.split("\n") if r.strip()]
        if len(rows) < 3:
            if rows:
                res.skipped += 1
            continue
        m_q = _Q_NUM.match(rows[0])
        q = Parsed(q=m_q.group(2) if m_q else rows[0], options=[])
        for r in rows[1:]:
            m_opt = _OPT.match(r)
            body = m_opt.group(4) if m_opt else r
            mark = r[:1] in "*+#" or (m_opt and (m_opt.group(3) or m_opt.group(5)))
            if mark:
                q.answer = len(q.options)
                q.marks += 1
                body = body.lstrip("*+#").strip()
            q.options.append(body)
        _finish(q, res)
    return res


def parse_text(text: str) -> ImportResult:
    text = normalize(text)
    if re.search(r"^\s*\+{4,}\s*$", text, re.M) and re.search(r"^\s*={4,}\s*$", text, re.M):
        res = _parse_hemis(text)
    else:
        a, b = _structured(text), _blocks(text)
        def score(r):
            return (len(r.questions) - r.unanswered * 0.5, len(r.questions))
        res = a if score(a) >= score(b) else b
    if res.unanswered:
        _apply_key(text, res)
    return res


# ---------- fayllar ----------

def read_txt(data: bytes) -> str:
    for enc in ("utf-8-sig", "cp1251", "latin-1"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", "ignore")


def _para_marked(paragraph) -> bool:
    """Wordʼda toʻgʻri javob koʻpincha qalin, rangli yoki ajratib (highlight) yoziladi."""
    runs = [r for r in paragraph.runs if r.text.strip()]
    if not runs:
        return False
    def styled(r):
        color = r.font.color.rgb if r.font.color is not None and r.font.color.type is not None else None
        return bool(r.bold) or r.font.highlight_color is not None or (color is not None and str(color) not in ("000000", "None"))
    return all(styled(r) for r in runs)


def read_docx(data: bytes) -> str:
    import docx  # python-docx

    doc = docx.Document(io.BytesIO(data))
    lines: List[str] = []
    styled_options: List[Tuple[int, bool]] = []

    def add_par(p):
        text = p.text.strip()
        if not text:
            lines.append("")
            return
        if _OPT.match(text) and _para_marked(p) and not _OPT.match(text).group(1):
            styled_options.append((len(lines), True))
        lines.append(text)

    body = doc.element.body
    for child in body.iterchildren():
        tag = child.tag.rsplit("}", 1)[-1]
        if tag == "p":
            add_par(docx.text.paragraph.Paragraph(child, doc))
        elif tag == "tbl":
            table = docx.table.Table(child, doc)
            for row in table.rows:
                seen = set()
                for cell in row.cells:
                    if id(cell._tc) in seen:
                        continue
                    seen.add(id(cell._tc))
                    for p in cell.paragraphs:
                        add_par(p)
                lines.append("")

    # rang/qalinlik bilan belgilangan variantlar — faqat savolda bittasi belgilangan boʻlsa ishonamiz
    if styled_options:
        marked = {i for i, _ in styled_options}
        total_opts = sum(1 for l in lines if _OPT.match(l))
        if len(marked) < total_opts * 0.6:  # hammasi qalin boʻlsa — bu shunchaki uslub
            for i in marked:
                lines[i] = "*" + lines[i]
    return "\n".join(lines)


def read_pdf(data: bytes) -> str:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(data))
    return "\n".join((page.extract_text() or "") for page in reader.pages)


SUPPORTED = (".txt", ".docx", ".pdf")


def read_file(name: str, data: bytes) -> str:
    low = (name or "").lower()
    if low.endswith(".docx"):
        return read_docx(data)
    if low.endswith(".pdf"):
        return read_pdf(data)
    return read_txt(data)


def to_text(questions: List[dict]) -> str:
    """Tartiblangan .txt — foydalanuvchi toʻgʻri javobni belgilab qayta yuborishi uchun."""
    out = []
    for n, q in enumerate(questions, 1):
        out.append(f"{n}. {q['q']}")
        for i, o in enumerate(q["o"]):
            mark = "*" if q.get("a", -1) == i else ""
            out.append(f"{mark}{LETTERS[i]}) {o}")
        out.append("")
    return "\n".join(out)
