# AI Quiz Bot — Telegram test boti

![AI Quiz Bot](assets/banner.jpg)

Imtihonlarga tayyorlanish uchun Telegram bot. Foydalanuvchi Word, PDF yoki TXT faylni yuboradi, bot uni Telegram quiz-soʻrovnomalariga aylantiradi. Toʻgʻri javobni topish va tushuntirishni AI (Claude) yozadi. Imtihon rejimi, guruhda musobaqa, universitetlar katalogi va obuna bor. Bot uch tilda ishlaydi: oʻzbek, rus va ingliz.

Ichida ikkita tayyor fan bor:

1. **Diskret matematika** (2-kurs), 450 ta savol. Ular «Diskret matematika 2-kurs testlar» PDF faylidan olingan, tuzuvchi Erkin Aliyev.
2. **Kompyuter arxitekturasi**, 450 ta savol, 15 mavzu. Ular «Kompyuter_arxitekturasi.docx» faylidan olingan. Faylda javoblar belgilanmagan edi: ular `tools/build_kompyuter.py` da ikki tomonlama tekshiruv bilan aniqlangan. Har savolning tushuntirishi bor.

## Imkoniyatlar

**Test yaratish**
- Fayl (Word .docx, PDF, TXT) yoki oddiy matn yuboriladi, bot savollarni oʻzi ajratadi.
- Tushunadigan formatlar:
  - raqamlangan savollar va `A) B) C)` variantlar (lotin yoki kirill harflari);
  - variantlar bir qatorda yozilgan boʻlsa ham;
  - universitetlardagi `++++ / ====` formati (toʻgʻri javob `#` bilan);
  - `? / + / -` formati;
  - boʻsh qator bilan ajratilgan bloklar.
- Toʻgʻri javob belgilari:
  - variant oldida yoki oxirida `*`, `+`, `#`;
  - «Javob: B» qatori;
  - oxiridagi javoblar kaliti (`1-B 2-A …`);
  - Word'da qalin yoki rangli qilingan variant.
- Javob belgilanmagan savollar uchun uch yoʻl bor:
  - 🤖 AI toʻgʻri javobni topadi;
  - 📄 tartiblangan .txt yuboriladi, uni tuzatib qayta yuborsangiz, oʻsha test yangilanadi;
  - faqat javobi borlari bilan boshlash.
- Formulalar (`$x^2$`, `\frac`, `\sqrt`, `\int` …) savoldan oldin chiroyli rasm boʻlib chiqadi. Variantlarda ular `x²`, `√x`, `≤` kabi belgilarga aylanadi.

**Test kartochkasi**
- ▶️ boshlash, 👥 guruhda oʻynash, ↗️ ulashish (havola `?start=t_ID`), 📥 oʻziga nusxalash.
- 📄 oflayn HTML: internetsiz brauzerda ishlaydigan test, oxirida baho chiqadi.
- ⚙️ sozlash: har savolga vaqt (∞, 15–120 s), aralashtirish, nom.
- 📊 statistika (oʻqituvchi uchun): necha marta ishlangan, necha kishi yechgan, oʻrtacha natija, eng yaxshilar.

**Rejimlar**
- 🎯 Toʻliq.
- ✂️ Boʻlib: 1–25, 26–50 … yoki `26-50` deb yozish mumkin.
- 🎲 Tasodifiy: 10, 20, 30, 50, 100 ta.
- 📝 Imtihon: 10 savol / 12 daqiqa, 25 / 30 yoki 50 / 60. Vaqt tugashi bilan test yopiladi, baho umumiy savollar soniga nisbatan hisoblanadi.
- Har savolga taymer qoʻyilsa, vaqt tugagan savol javobsiz qoladi va xatolar roʻyxatiga tushadi.

**AI (Claude Opus 5.5)**
- Javobi yoʻq savollarga toʻgʻri javob topadi.
- Har savolga 200 belgigacha tushuntirish yozadi. U Telegram quiz'ida 💡 belgisi ostida koʻrinadi.
- Oddiy foydalanuvchi uchun kuniga `AI_DAILY_LIMIT` marta (sukut boʻyicha 3), admin uchun cheksiz.

**Guruhda musobaqa**
- Botni guruhga qoʻshib, `/quiz ID` yuboriladi yoki kartochkadagi «👥 Guruhda oʻynash» bosiladi.
- Lobbida 10, 20, 30 ta yoki hamma savol tanlanadi.
- Savollar taymer bilan keladi, oxirida 🥇🥈🥉 reyting chiqadi.
- Qatnashish uchun botdan ruxsat olish shart emas.

**Universitetlar katalogi**
- 🏛 Universitet → yoʻnalish → kurs → fan → testlar.
- Admin boʻlim qoʻshadi, nomini oʻzgartiradi va testni kartochkadagi «📂 Katalogga joylash» orqali kerakli joyga qoʻyadi.
- Oʻrnatilgan fan (Diskret matematika) mavzulari boʻyicha «🌐 Umumiy fanlar» boʻlimiga avtomatik joylanadi.

**Tayyor fanlar va natijalar**
- Aralash test, mavzu boʻyicha, faqat oʻrta va qiyin savollar, imtihon (25 savol / 30 daqiqa).
- 🔁 Xatolar ustida ishlash: barcha testlardagi xatolar bir joyda. Koʻp xato qilingani birinchi keladi.
- Baho OTMlardagi 100 ballik tizim boʻyicha: 86% dan aʼlo, 71% dan yaxshi, 56% dan qoniqarli.

**Obuna**
- Telegram Stars orqali, tokeni boʻlsa Click/Payme orqali ham. Toʻlovdan keyin ruxsat avtomatik ochiladi yoki uzaytiriladi.
- Tariflar `bot/services/payments.py` faylida: 7 kun 50⭐ / 7 000 soʻm, 30 kun 150⭐ / 19 000 soʻm, 90 kun 350⭐ / 45 000 soʻm.
- `PAYMENTS_ENABLED=false` (sukut) boʻlsa, tariflarni faqat admin koʻradi (sinov uchun). Hammaga ochish uchun `true` qilinadi.
- Click/Payme uchun BotFather → Payments boʻlimidan olingan token `PAYMENT_PROVIDER_TOKEN` ga yoziladi.

## Ruxsat tizimi va admin panel

Botdan faqat admin ruxsat bergan odamlar foydalana oladi. Adminlar `ADMIN_IDS` muhit oʻzgaruvchisida (Telegram ID, vergul bilan).

- Yangi odam /start bosganda unga «soʻrovingiz yuborildi» xabari chiqadi, adminga esa ismi, username'i va ID'si bilan kartochka keladi: **Ruxsat (cheksiz)**, **30 kun** yoki **Rad etish**.
- Ruxsati yoʻq odam botning hech bir boʻlimiga kira olmaydi, test javoblari ham hisoblanmaydi.
- **⚙️ Admin panel** (yoki /admin): foydalanuvchilar soni, kutayotganlar, ruxsat berilganlar, bugungi faollar, chiqarilganlar roʻyxati. Har bir odamni ochib, muddatini uzaytirish (+30 kun, cheksiz) yoki **chiqarib tashlash** mumkin — unga xabar boradi va ketayotgan testi toʻxtaydi.
- `/user ID` yoki `/user @username` — foydalanuvchini topish.
- Muddat tugasa, odam yana kutish roʻyxatiga tushadi va adminga uzaytirish soʻrovi boradi (pullik obuna uchun asos).
- Ruxsat tizimidan oldin botga kirganlar avtomatik «ruxsat berilgan» deb belgilangan.

## Fanlar qoʻshish

Fanlar roʻyxati — `data/subjects.json`. Yangi fan uchun savollarni `data/<fan>.json` ga yozing (formati `questions.json` bilan bir xil: `id`, `topic`, `level`, `q`, `options`, `answer`) va roʻyxatga qator qoʻshing:

```json
{"slug": "fizika", "name": "Fizika", "file": "fizika.json"}
```

Savol `id` lari fanlar orasida takrorlanmasligi kerak (masalan 2-fan 10001 dan boshlansin). Fan ikkita va undan koʻp boʻlsa, menyuda **📚 Fanni tanlash** tugmasi oʻzi paydo boʻladi.

## Bot surati

`assets/banner.jpg` — /start xabaridagi rasm, `assets/avatar.jpg` — bot profil surati. Ikkalasi `python tools/make_images.py` bilan yasaladi (Pillow kerak). Profil surati, nom va buyruqlarni Telegram'da yangilash: `python tools/update_profile.py`.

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
api/webhook.py           Vercel serverless funksiyasi (webhook)
run.py                   polling rejimida ishga tushirish (VPS, Docker, Render)
```

## Ishga tushirish

```powershell
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements-dev.txt
copy .env.example .env   # BOT_TOKEN ni yozing
.\.venv\Scripts\pytest.exe
.\.venv\Scripts\python.exe run.py
```

`.env` dagi sozlamalar:

| Oʻzgaruvchi | Vazifasi |
|---|---|
| `BOT_TOKEN` | BotFather bergan token |
| `ADMIN_IDS` | `/admin` statistikasini koʻra oladiganlar, vergul bilan |
| `DATABASE_URL` | standart: `sqlite+aiosqlite:///quiz.db`. Postgres manzili ham boʻladi (`postgresql://...`) |
| `WEBHOOK_SECRET` | faqat Vercel rejimi uchun: Telegram soʻrovlarini tekshiruvchi maxfiy kalit |

Oʻz Telegram ID'ingizni bilish uchun `@userinfobot` ga yozing.

## Vercel'da ishlashi (asosiy)

Bot `https://diskret-quiz-bot.vercel.app` da webhook orqali ishlaydi, kompyuter oʻchiq boʻlsa ham. Telegram har bir xabarni `api/webhook.py` funksiyasiga yuboradi.

- Vercel muhit oʻzgaruvchilari: `BOT_TOKEN`, `WEBHOOK_SECRET`, `ADMIN_IDS`, doimiy baza uchun `DATABASE_URL` (Neon Postgres). Ixtiyoriy oʻzgaruvchilar:
  - `ANTHROPIC_API_KEY` — AI yordamchi;
  - `AI_DAILY_LIMIT`;
  - `PAYMENTS_ENABLED`;
  - `PAYMENT_PROVIDER_TOKEN`.
- Funksiya vaqti 300 soniyagacha. AI katta testni yechishi uchun shuncha vaqt kerak boʻladi.
- Joriy test holati ham bazada saqlanadi, shuning uchun har bir xabar alohida ishlansa ham test uzilmaydi.
- Doimiy baza ulanmagan boʻlsa, bot `/tmp` dagi vaqtinchalik SQLite bilan ishlaydi: test ishlaydi, lekin natijalar va xatolar roʻyxati vaqti-vaqti bilan tozalanib turadi.
- Kod oʻzgarsa: `vercel deploy --prod`. Webhook manzilini qayta oʻrnatish: `python tools/set_webhook.py https://diskret-quiz-bot.vercel.app`.
- Holatni tekshirish: brauzerda `https://diskret-quiz-bot.vercel.app/` — `"db"` maydoni qaysi baza ulanganini koʻrsatadi.

## Polling rejimi (VPS, Docker, Render)

`run.py` botni oddiy polling bilan ishga tushiradi. Webhook oʻrnatilgan boʻlsa, uni buzmaslik uchun ishga tushmaydi (majburlash: `FORCE_POLLING=1`, bunda Vercel webhook'i oʻchadi).

- Render: `render.yaml` tayyor (bepul web-servis, `/health`, keep-alive).
- Docker: `docker compose up -d --build` (baza `storage/` papkasida saqlanadi).

## Buyruqlar

| Buyruq | Vazifasi |
|---|---|
| `/start` | bosh menyu (`/start t_ID` — testni ochish) |
| `/test` | tayyor fanlar |
| `/xatolar` | xatolar ustida ishlash |
| `/natijalar` | natijalarim |
| `/pro` | obuna |
| `/til` | til va sozlamalar |
| `/stop` | joriy testni toʻxtatish (guruhda ham) |
| `/quiz ID` | guruhda test |
| `/admin`, `/user ID` | admin panel |

Bot ishga tushganda buyruqlar roʻyxatini, nomini va tavsifini Telegram'da oʻzi yangilaydi.
