# Diskret matematika test — Telegram quiz bot

Diskret matematika (2-kurs) fanidan yakuniy testga tayyorlanish uchun Telegram bot. Bazada 450 ta savol bor, ular «Diskret matematika 2-kurs testlar» PDF faylidan olingan (tuzuvchi: Erkin Aliyev).

Savollar Telegram'ning quiz-soʻrovnomasi koʻrinishida keladi: variant bosilishi bilan toʻgʻri javob yashil, xatosi qizil boʻlib koʻrinadi va keyingi savol oʻzi yuboriladi. Test oxirida ball, baho va sarflangan vaqt chiqadi.

## Imkoniyatlar

- **Aralash test**: barcha mavzulardan 10, 20, 30, 50 ta yoki hamma 450 ta savol.
- **Mavzu boʻyicha test**: 11 ta mavzudan biri (toʻplamlar, akslantirishlar, munosabatlar, mulohazalar mantiqi, isbotlash usullari, kombinatorika, graflar, yoʻnaltirilgan graflar va daraxtlar, modulli arifmetika, ehtimollar, algoritmlar murakkabligi).
- **Oʻrta va qiyin savollar**: PDF'da `??` va `???` bilan belgilangan savollargina.
- **Xatolar ustida ishlash**: xato qilingan har bir savol saqlanadi va qayta beriladi. Toʻgʻri javob berilsa, roʻyxatdan oʻchadi. Koʻp xato qilingan savol birinchi keladi.
- **Natijalar**: ishlangan testlar, umumiy foiz va oxirgi 5 ta test.
- Variantlar har safar aralashtiriladi, shuning uchun javobni joyidan emas, mazmunidan eslab qolishga toʻgʻri keladi.
- Har bir savolga vaqt berish mumkin (`QUESTION_TIME`). Vaqt tugasa, savol xato hisoblanadi.
- Baho OTMlardagi 100 ballik tizim boʻyicha: 86% dan — aʼlo, 71% — yaxshi, 56% — qoniqarli.

## Savollar bazasi haqida

PDF'da toʻgʻri javoblar belgilanmagan edi, shuning uchun har bir savol qoʻlda yechib chiqilgan. Javoblar `tools/build.py` ichidagi `ANSWERS` roʻyxatida turibdi. PDF'dan matn chiqarilganda ustki va pastki indekslar (x², f⁻¹, Aᶜ, K₄, P₅, kasrlar) yoʻqolib qolgan edi, ular ham shu faylda qoʻlda tiklangan.

Agar biror javob xato deb topilsa:

1. `tools/build.py` dagi `ANSWERS` roʻyxatida shu savolning raqamini toʻgʻrilang (savol `id` si minus 1, variantlar 0 dan sanaladi).
2. Bazani qayta yigʻing: `python tools/build.py tools/raw.json`
3. Testlarni ishga tushiring: `pytest`

`tools/extract.py` — PDF'dan `raw.json` ni qayta chiqarish uchun (PyMuPDF kerak, bot ishlashi uchun shart emas).

## Loyiha tuzilmasi

```
bot/
  config.py              sozlamalar (.env)
  texts.py               botdagi barcha matnlar
  database/              SQLite: foydalanuvchilar, natijalar, xatolar
  handlers/
    quiz.py              test tanlash, soʻrovnomalar, javoblar, yakun
    common.py            /start, yordam, natijalar, /admin
  keyboards/menu.py      menyu va inline tugmalar
  middlewares/           foydalanuvchini bazaga yozish
  quiz/
    bank.py              savollar bazasi (data/questions.json)
    engine.py            test holati, variantlarni aralashtirish
  services/progress.py   natija va xatolarni saqlash
data/questions.json      450 ta savol javoblari bilan
tools/                   PDF'dan bazani tayyorlash skriptlari
tests/                   pytest testlari
run.py                   ishga tushirish (Render uchun health server bilan)
```

## Ishga tushirish

```powershell
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
copy .env.example .env   # BOT_TOKEN ni yozing
.\.venv\Scripts\pytest.exe
.\.venv\Scripts\python.exe run.py
```

`.env` dagi sozlamalar:

| Oʻzgaruvchi | Vazifasi |
|---|---|
| `BOT_TOKEN` | BotFather bergan token |
| `ADMIN_IDS` | `/admin` statistikasini koʻra oladiganlar, vergul bilan |
| `DATABASE_URL` | standart: `sqlite+aiosqlite:///quiz.db` |
| `QUESTION_TIME` | har bir savolga vaqt, soniyada (5–600). `0` — cheklanmagan |

Oʻz Telegram ID'ingizni bilish uchun `@userinfobot` ga yozing.

## Render'ga joylash

`render.yaml` tayyor: bepul web-servis, `/health` manzili va oʻzini 10 daqiqada bir chaqiradigan keep-alive bor. Render'da `BOT_TOKEN` va `ADMIN_IDS` ni kiritish kifoya.

Eslatma: Render bepul tarifida disk doimiy emas, qayta deploy qilinganda SQLite fayli (natijalar va xatolar roʻyxati) tozalanadi. Savollar bazasi bunga bogʻliq emas.

Docker orqali: `docker compose up -d --build` (baza `storage/` papkasida saqlanadi).

## Buyruqlar

| Buyruq | Vazifasi |
|---|---|
| `/start` | bosh menyu |
| `/test` | aralash test |
| `/mavzu` | mavzu boʻyicha test |
| `/xatolar` | xatolar ustida ishlash |
| `/natijalar` | natijalarim |
| `/stop` | joriy testni toʻxtatish |
| `/admin` | bot statistikasi (faqat adminlar) |

Bot ishga tushganda buyruqlar roʻyxatini, nomini va tavsifini Telegram'da oʻzi yangilaydi.
