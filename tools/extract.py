"""PDF'dan savollarni ajratib olish (bir martalik yordamchi skript).

Ishlatish:  python tools/extract.py <pdf> <chiqish.json>
Ustki/pastki indekslar (x², K₄) span o'lchami va joylashuvi bo'yicha aniqlanadi.
"""
import json
import re
import sys

import pymupdf

SUP = str.maketrans("0123456789+-−()nkic", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁻⁽⁾ⁿᵏⁱᶜ")
SUB = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")


def page_lines(page):
    out = []
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            spans = [s for s in line["spans"] if s["text"].strip() or s["text"] == " "]
            if not spans:
                continue
            base = max(s["size"] for s in spans)
            base_y = max(spans, key=lambda s: s["size"])["origin"][1]
            text = ""
            for s in spans:
                t = s["text"]
                if s["size"] < base * 0.8 and t.strip():
                    dy = s["origin"][1] - base_y
                    if dy < -1:
                        t = t.translate(SUP)
                    elif dy > 1:
                        t = t.translate(SUB)
                text += t
            out.append((round(line["bbox"][1], 1), text))
    return out


def main(pdf, dst):
    doc = pymupdf.open(pdf)
    lines = []
    for page in doc:
        lines += [t for _, t in page_lines(page)]
    questions, cur = [], None
    for raw in lines:
        t = raw.strip()
        if not t or t.isdigit() and len(t) < 3 and cur and cur["options"] == []:
            pass
        m = re.match(r"^(\?{1,3})\s+(.*)$", t)
        if m:
            cur = {"level": len(m.group(1)), "q": m.group(2), "options": []}
            questions.append(cur)
        elif t.startswith("= ") or t == "=":
            if cur is not None:
                cur["options"].append(t[1:].strip())
        elif cur is not None and t:
            if cur["options"]:
                cur["options"][-1] += " " + t
            else:
                cur["q"] += " " + t
    with open(dst, "w", encoding="utf-8") as f:
        json.dump(questions, f, ensure_ascii=False, indent=1)
    print(len(questions), "ta savol;", sum(len(q["options"]) != 4 for q in questions), "tasida 4 variant emas")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
