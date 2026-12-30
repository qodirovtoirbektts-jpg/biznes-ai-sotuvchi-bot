"""«Kompyuter arxitekturasi» testini (Word) bot formatiga oʻtkazadi: data/kompyuter.json.

Faylda toʻgʻri javoblar belgilanmagan. Tuzilma shunday:
- 1–150: «X nima yoki qanday vazifani bajaradi?» (tushuncha → taʼrif), daraja ?
- 151–300: «Quyidagi taʼrif qaysi tushunchaga mos: …» — oʻsha 150 juftlik teskari, daraja ??
- 301–450: «Quyidagi holat uchun …» — oʻsha 150 tushunchaning amaliy holati, daraja ???
k-savol, 150+k va 300+k bir xil tushunchaga tegishli. Shu bogʻlanishdan javoblar chiqariladi
va qoʻlda yechilgan 1–150 javoblari (MANUAL) bilan solishtiriladi.

Ishlatish: python tools/build_kompyuter.py "Kompyuter_arxitekturasi.docx"
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bot.quiz.importer import read_docx  # noqa: E402

ID_BASE = 10001
TOPICS = [
    "Kompyuterning asosiy qurilmalari", "Hisoblash texnikasi tarixi", "Kompyuterning tarkibiy qismlari",
    "Shinalar va interfeyslar", "Axborot birliklari va xotira turlari", "Kesh xotira",
    "Tashqi xotira qurilmalari", "Virtual xotira", "Protsessor tuzilishi", "Mashina buyruqlari",
    "Buyruq formati va manzillash", "Dasturlash asoslari", "Kiritish-chiqarish qurilmalari",
    "Unumdorlik koʻrsatkichlari", "Buyruqlar konveyeri",
]
# 1–150 savollarga qoʻlda yechilgan javoblar (tekshiruv uchun)
MANUAL = (
    "cdccabadbb" "aacadccaca" "adcbcddbac" "ddacdbccc d" "cdcdbcbbcd" "aabdaababb"
    "cbbbbdaaad" "ababaadabc" "cdcccaabcd" "babaaadcab" "ddbbdcdccb" "acacacadaa"
    "cccbddcdab" "adcaabbdab" "adbadbbbaa"
).replace(" ", "")


def parse(path: str):
    text = read_docx(Path(path).read_bytes())
    items, cur = [], None
    for line in (ln.strip() for ln in text.splitlines()):
        if line.startswith("?"):
            m = re.match(r"(\?+)\s*(.*)", line)
            cur = {"level": len(m.group(1)), "q": m.group(2).strip(), "options": []}
            items.append(cur)
        elif line.startswith("=") and cur is not None:
            cur["options"].append(line[1:].strip())
    return items


def main(path: str) -> None:
    items = parse(path)
    assert len(items) == 450 and all(len(i["options"]) == 4 for i in items), "kutilgan tuzilma emas"
    terms, defs = [], []
    for k in range(150):
        m = re.match(r"(.+?) nima yoki qanday vazifani bajaradi\?$", items[k]["q"])
        terms.append(m.group(1))
        m2 = re.match(r"Quyidagi taʼrif qaysi tushunchaga mos: (.+)\?$".replace("ʼ", "[’ʼ']"), items[150 + k]["q"])
        defs.append(m2.group(1))
    out, problems = [], []
    for n, it in enumerate(items):
        k = n % 150
        want = defs[k] if n < 150 else terms[k]
        hits = [i for i, o in enumerate(it["options"]) if o == want]
        if len(hits) != 1:
            problems.append((n + 1, it["q"], want, it["options"]))
            continue
        ans = hits[0]
        if n < 150 and "abcd".index(MANUAL[n]) != ans:
            problems.append((n + 1, "qoʻlda yechilgan javob mos emas", MANUAL[n], it["options"]))
        if n < 300:
            expl = f"{terms[k]} — {defs[k]}."
        else:
            situation = re.sub(r"^Quyidagi holat uchun qaysi tushuncha yoki vosita mos: ", "", it["q"]).rstrip("?")
            expl = f"«{situation}» — bu {terms[k]}: {defs[k]}."
        out.append({"id": ID_BASE + n, "topic": TOPICS[k // 10], "level": it["level"], "q": it["q"],
                    "options": it["options"], "answer": ans, "e": expl[:200]})
    if problems:
        for p in problems:
            print("MUAMMO:", p)
        raise SystemExit(1)
    dest = Path(__file__).resolve().parents[1] / "data" / "kompyuter.json"
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(out)} ta savol yozildi: {dest}")


if __name__ == "__main__":
    main(sys.argv[1])
