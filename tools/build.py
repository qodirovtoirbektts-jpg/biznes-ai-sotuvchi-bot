"""raw.json (extract.py natijasi) + qo'lda tuzatishlar + javoblar -> data/questions.json

Ishlatish:  python tools/build.py <raw.json>
PDF'da to'g'ri javob belgilanmagan, shuning uchun ANSWERS qo'lda yechib chiqilgan
(variantlar PDF'dagi tartibda, 0 dan boshlab sanaladi).
"""
import json
import re
import sys
from pathlib import Path

TOPICS = [
    (0, 58, "To‘plamlar"),
    (59, 85, "Akslantirishlar"),
    (86, 118, "Munosabatlar"),
    (119, 182, "Mulohazalar mantiqi"),
    (183, 210, "Isbotlash usullari"),
    (211, 279, "Kombinatorika"),
    (280, 331, "Graflar"),
    (332, 363, "Yo‘naltirilgan graflar va daraxtlar"),
    (364, 393, "Modulli arifmetika"),
    (394, 422, "Ehtimollar"),
    (423, 449, "Algoritmlar murakkabligi"),
]

# fmt: off
ANSWERS = [
    0, 0, 2, 3, 1, 3, 3, 2, 3, 3,   3, 2, 0, 1, 0, 3, 3, 2, 3, 1,      # 0-19
    1, 1, 1, 1, 1, 3, 0, 2, 2, 0,   1, 0, 1, 3, 0, 2, 2, 0, 2, 3,      # 20-39
    0, 1, 2, 3, 2, 2, 3, 0, 2, 3,   0, 3, 1, 0, 3, 1, 1, 2, 0, 2,      # 40-59
    0, 2, 3, 0, 1, 1, 1, 1, 2, 2,   2, 2, 3, 3, 2, 0, 1, 2, 3, 3,      # 60-79
    3, 0, 2, 1, 2, 3, 2, 2, 2, 1,   2, 3, 1, 3, 2, 2, 3, 0, 1, 3,      # 80-99
    2, 3, 2, 2, 0, 3, 2, 1, 1, 1,   1, 2, 3, 3, 1, 3, 3, 2, 3, 1,      # 100-119
    1, 3, 1, 1, 1, 1, 0, 3, 0, 0,   3, 2, 2, 3, 3, 3, 3, 2, 3, 2,      # 120-139
    3, 1, 1, 2, 2, 1, 3, 0, 1, 3,   3, 3, 0, 1, 1, 1, 1, 0, 1, 3,      # 140-159
    0, 0, 1, 1, 2, 3, 0, 2, 1, 2,   2, 1, 1, 2, 1, 2, 0, 2, 0, 0,      # 160-179
    3, 3, 0, 3, 1, 1, 1, 0, 2, 2,   3, 3, 1, 3, 2, 3, 0, 1, 2, 1,      # 180-199
    1, 0, 3, 3, 2, 2, 0, 0, 0, 3,   1, 1, 0, 3, 1, 3, 0, 0, 2, 3,      # 200-219
    0, 2, 0, 3, 1, 2, 2, 2, 0, 1,   1, 0, 2, 0, 0, 3, 1, 3, 3, 3,      # 220-239
    0, 3, 0, 1, 2, 0, 0, 1, 1, 3,   3, 3, 1, 3, 0, 1, 0, 1, 0, 0,      # 240-259
    1, 0, 2, 2, 2, 3, 0, 0, 2, 2,   2, 1, 2, 2, 0, 1, 3, 3, 0, 1,      # 260-279
    1, 3, 1, 0, 0, 3, 1, 1, 2, 1,   2, 3, 1, 3, 3, 1, 3, 3, 2, 1,      # 280-299
    1, 1, 1, 1, 3, 0, 1, 1, 1, 1,   2, 3, 2, 0, 3, 3, 0, 3, 1, 3,      # 300-319
    3, 2, 0, 1, 3, 3, 3, 3, 1, 3,   2, 3, 2, 3, 1, 0, 3, 2, 0, 3,      # 320-339
    3, 2, 2, 1, 0, 1, 1, 3, 3, 2,   2, 3, 0, 3, 1, 1, 1, 1, 2, 0,      # 340-359
    0, 0, 2, 2, 3, 3, 1, 2, 3, 3,   0, 2, 1, 3, 1, 2, 3, 2, 2, 0,      # 360-379
    1, 2, 2, 3, 3, 3, 2, 3, 1, 0,   1, 2, 0, 3, 1, 0, 0, 1, 0, 0,      # 380-399
    0, 1, 0, 2, 2, 1, 3, 1, 3, 2,   3, 2, 2, 3, 3, 0, 3, 0, 1, 3,      # 400-419
    0, 1, 0, 2, 1, 2, 0, 1, 3, 0,   0, 0, 0, 3, 2, 3, 3, 0, 1, 1,      # 420-439
    1, 3, 0, 3, 0, 1, 0, 3, 2, 1,                                      # 440-449
]
# fmt: on

INV = "f⁻¹"
PRE_INV = "Bu yerda f⁻¹(Y) = {x : f(x) ∈ Y} — Y to‘plamning f akslantirishdagi asli (proobrazi). "
PRE_C = ("X ⊆ Y yozuvi X to‘plam Y ning qism to‘plami ekanini bildiradi. Bu yerda U — universal "
         "to‘plam; Xᶜ = U\\X (X ⊆ U) — X ning U dagi to‘ldiruvchisi. Xususan, Aᶜ = U\\A. ")
SUM = "1+2+⋯+n = n(n+1)/2"

# PDF'dagi ustki/pastki indekslar alohida qatorga tushib qolgan savollar
FIX = {
    19: {"q": "A = {x² : x ∈ {1,…,5}} to‘plamni aniqlang."},
    20: {"o": {3: "{1}"}},
    49: {"q": PRE_C + "Quyidagi tenglikdagi bo‘sh joyni to‘ldiring: A∩B = ?.", "o": {0: "Aᶜ∪Bᶜ"}},
    50: {"q": PRE_C + "Agar A ⊆ U bo‘lsa, (Aᶜ)ᶜ nimaga teng?", "o": {1: "Aᶜ"}},
    55: {"o": {3: "{1,2,3,4}"}},
    63: {"q": PRE_INV + f"f(x) = 5−x, X = {{1,2,3,4,5}}. {INV}({{0}}) ni toping."},
    69: {"o": {3: "Faqat inyektiv"}},
    70: {"q": PRE_INV + f"f(x) = x+2 bo‘lsa, {INV}({{6}}) ni toping."},
    71: {"q": PRE_INV + f"Bu yerda ℤ — butun sonlar to‘plami. f: {{1,2,3}} → ℤ, f(x) = x+2 bo‘lsin. {INV}({{3}}) ni aniqlang."},
    72: {"q": PRE_INV + f"f(x) = x+2 bo‘lsa, {INV}({{5}}) ni toping."},
    74: {"q": "f(x) = x² bo‘lsa, f(2) ni toping."},
    76: {"o": {3: "5"}},
    77: {"q": "f(x) = x² bo‘lsa, f(3) ni toping."},
    79: {"q": PRE_INV + f"f(x) = x+2 bo‘lsa, {INV}({{7}}) ni toping."},
    81: {"q": "Bu yerda (g∘f)(x) = g(f(x)) — avval f, keyin g akslantirishni qo‘llash. f(x) = 2x+1 va g(x) = x² bo‘lsa, (g∘f)(2) ni hisoblang."},
    82: {"q": PRE_INV + f"f(x) = 5−x, X = {{1,2,3}}. {INV}({{4}}) ni toping."},
    83: {"q": "f(x) = x² bo‘lsa, f(5) ni toping.", "o": {3: "5"}},
    85: {"q": "f(x) = x² bo‘lsa, f(4) ni toping."},
    90: {"o": {3: "(a,b) ∈ R ⇒ a = b"}},
    190: {"q": f"{SUM} tenglikni induksiya bilan isbotlashda n = k uchun formula rost deb olingan. n = k+1 bosqichida qaysi tenglikni asoslash zarur?",
          "o": {0: "k(k−1)/2 + (k+1) = (k+1)(k+2)/2", 1: "k(k+1)/2 + k = (k+1)(k+2)/2",
                2: "k(k+1)/2 + 1 = (k+1)(k+2)/2", 3: "k(k+1)/2 + (k+1) = (k+1)(k+2)/2"}},
    191: {"q": "Butun n uchun «agar n² soni 3 ga bo‘linsa, n ham 3 ga bo‘linadi» da’vosini kontrapozitsiya orqali isbotlashda qaysi fakt asos bo‘ladi?",
          "o": {0: "n ning qoldig‘i 1 bo‘lsa, n² ning qoldig‘i 2 bo‘ladi",
                1: "n ning qoldig‘i 2 bo‘lsa, n² ning qoldig‘i 0 bo‘ladi",
                2: "Har bir n uchun n² soni 3 ga bo‘linadi",
                3: "n ning 3 ga bo‘lgandagi qoldig‘i 1 yoki 2 bo‘lsa, n² ning qoldig‘i 1 bo‘ladi"}},
    196: {"o": {3: "Faqat xulosani qayta yozishdan"}},
    203: {"q": f"{SUM} tenglikning n = 1 holatini tekshirishda o‘ng tomondan nima hosil bo‘ladi?"},
    209: {"q": "n² toq bo‘lsa, n ham toq ekanini isbotlashning qulay usuli qaysinisi?",
          "o": {3: "Kontrapozitsiya: n juft bo‘lsa, n² juft"}},
    210: {"q": f"{SUM} tenglikni induksiya orqali isbotlashda n = k+1 uchun qaysi yig‘indi olinadi?",
          "o": {0: "k(k+1)/2 + k", 1: "k(k+1)/2 + (k+1)", 2: "k(k+1)/2 + 1", 3: "k(k−1)/2 + (k+1)"}},
    273: {"q": "C(n,k) («n dan k bo‘yicha») belgisida n ≥ k ≥ 0 bo‘lganda qanday tanlovlar soni ifodalanadi?"},
    280: {"q": "K₄ — har ikki turli uchi qirra bilan tutashtirilgan to‘liq oddiy graf. Undagi qirralar sonini toping.", "o": {3: "7"}},
    283: {"q": "P₅ — 5 ta uchi ketma-ket tutashtirilgan yo‘l-graf. U nechta qirraga ega?"},
    284: {"q": "P₆ — 6 ta uchi ketma-ket tutashtirilgan yo‘l-graf. U nechta qirraga ega?"},
    285: {"q": "P₇ — yetti uchi ketma-ket tutashgan yo‘l-graf. Uning ikki chetki uchini tutashtiruvchi eng qisqa yo‘l nechta qirradan iborat?"},
    286: {"q": "P₈ — 8 ta uchi ketma-ket tutashtirilgan yo‘l-graf. U nechta qirraga ega?"},
    287: {"q": "C₄ — 4 ta uchdan tashkil topgan oddiy sikl-graf. Bu grafda nechta qirra bor?", "o": {3: "8"}},
    323: {"q": "v₀,v₁,…,v₃ ketma-ketlikda har bir qo‘shni juft uch qirra bilan tutashgan. Bu ketma-ketlik nimani ifodalaydi?"},
    324: {"q": "v₀,v₁,…,v₄ ketma-ketlikda har bir qo‘shni juft uch qirra bilan tutashgan. Bu ketma-ketlik nimani ifodalaydi?"},
    325: {"q": "v₀,v₁,…,v₅ ketma-ketlikda har bir qo‘shni juft uch qirra bilan tutashgan. Bu ketma-ketlik nimani ifodalaydi?"},
    326: {"q": "v₀,v₁,…,v₆ ketma-ketlikda har bir qo‘shni juft uch qirra bilan tutashgan. Bu ketma-ketlik nimani ifodalaydi?"},
    329: {"o": {3: "4"}},
    392: {"q": "Hafta kunlari dushanbadan yakshanbagacha mos ravishda 0,1,…,6 bilan belgilangan. 7 kunlik haftada bugun payshanba bo‘lsa, 100 kundan keyin haftaning qaysi kuni bo‘ladi?"},
    402: {"q": "3 ta tanga mustaqil tashlanganda aynan 1 marta gerb tushish ehtimoli nechaga teng? Barcha 2³ natija teng imkoniyatli."},
    403: {"q": "4 ta tanga mustaqil tashlanganda aynan 1 marta gerb tushish ehtimoli nechaga teng? Barcha 2⁴ natija teng imkoniyatli."},
    404: {"q": "4 ta tanga mustaqil tashlanganda aynan 2 marta gerb tushish ehtimoli nechaga teng? Barcha 2⁴ natija teng imkoniyatli."},
    405: {"q": "5 ta tanga mustaqil tashlanganda aynan 2 marta gerb tushish ehtimoli nechaga teng? Barcha 2⁵ natija teng imkoniyatli.", "o": {3: "22/32"}},
    430: {"o": {2: "O(n³)", 3: "O(n²)"}},
    431: {"o": {2: "O(n³)", 3: "O(n²)"}},
    432: {"q": "T(n) = 3n²+7n+9 amallar sonining katta n lar uchun o‘sish tartibi qaysinisi?", "o": {0: "O(n²)", 3: "O(n³)"}},
    433: {"o": {0: "O(n²)", 2: "O(n³)"}},
    434: {"q": "T(n) = n²+n amallar soni berilgan. n = 6 uchun T(n) ni hisoblang."},
    435: {"q": "T(n) = n²+n amallar soni berilgan. n = 8 uchun T(n) ni hisoblang."},
    436: {"q": "T(n) = n²+n amallar soni berilgan. n = 10 uchun T(n) ni hisoblang."},
    437: {"q": "T(n) = n²+n amallar soni berilgan. n = 12 uchun T(n) ni hisoblang."},
    438: {"q": "n qiymati 6 dan 12 ga ortganda n² amallar soni necha marta ortadi?", "o": {3: "2"}},
    440: {"q": "n qiymati 20 dan 40 ga ortganda n² amallar soni necha marta ortadi?"},
    441: {"q": "n qiymati 50 dan 100 ga ortganda n² amallar soni necha marta ortadi?"},
    445: {"o": {3: "60"}},
    446: {"o": {2: "O(n²)", 3: "O(2ⁿ)"}},
    447: {"o": {0: "O(n³)", 1: "O(n²)"}},
    448: {"o": {1: "O(n³)", 2: "O(n²)"}},
    449: {"o": {3: "144"}},
}

SUPDIG = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")
FRAC = re.compile(r"^([⁰¹²³⁴⁵⁶⁷⁸⁹]+) (\d+)$")


def tidy(s: str) -> str:
    m = FRAC.match(s)
    if m:  # "¹⁵ 16" -> "15/16"
        return f"{m.group(1).translate(SUPDIG)}/{m.group(2)}"
    # "a ∈A" -> "a ∈ A" kabi belgilar atrofidagi bo'shliqlarni tekislash
    s = re.sub(r"\s*([∈∉⊆⇒⇔≤≥≠≡→∣])\s*", r" \1 ", s)
    s = re.sub(r"ℕ=", "ℕ =", s).replace("⌀=", "⌀ =").replace(" ∧B ⊆", " ∧ B ⊆")
    # oʻzbek imlosi: oʻ, gʻ (U+02BB) va tutuq belgisi ʼ (U+02BC)
    s = s.replace("‘", "ʻ").replace("’", "ʼ")
    return re.sub(r"\s{2,}", " ", s).strip()


def topic_of(i: int) -> str:
    return next(name for a, b, name in TOPICS if a <= i <= b)


def main(raw_path: str):
    raw = json.load(open(raw_path, encoding="utf-8"))
    assert len(raw) == len(ANSWERS) == 450, (len(raw), len(ANSWERS))
    out = []
    for i, item in enumerate(raw):
        q, opts = item["q"], list(item["options"])
        fx = FIX.get(i, {})
        q = fx.get("q", q)
        for j, text in fx.get("o", {}).items():
            opts[j] = text
        out.append({
            "id": i + 1,
            "topic": topic_of(i),
            "level": item["level"],
            "q": tidy(q),
            "options": [tidy(o) for o in opts],
            "answer": ANSWERS[i],
        })
    for x in out:
        assert len(x["options"]) == 4 and 0 <= x["answer"] < 4, x
        assert len(set(x["options"])) == 4, ("takror variant", x["id"], x["options"])
        assert all(len(o) <= 100 for o in x["options"]), ("variant >100", x["id"])
    dst = Path(__file__).resolve().parent.parent / "data" / "questions.json"
    dst.parent.mkdir(exist_ok=True)
    dst.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    long_q = sum(len(x["q"]) > 300 for x in out)
    print(f"{len(out)} ta savol yozildi -> {dst}; 300 belgidan uzun savollar: {long_q}")


if __name__ == "__main__":
    main(sys.argv[1])
