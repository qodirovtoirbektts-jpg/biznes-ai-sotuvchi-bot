# AI Quiz Bot — Telegram test boti

![AI Quiz Bot](assets/banner.jpg)

Diskret matematika (2-kurs) fanidan yakuniy testga tayyorlanish uchun Telegram bot. Bazada 450 ta savol bor, ular «Diskret matematika 2-kurs testlar» PDF faylidan olingan (tuzuvchi: Erkin Aliyev).

Savollar Telegram'ning quiz-soʻrovnomasi koʻrinishida keladi: variant bosilishi bilan toʻgʻri javob yashil, xatosi qizil boʻlib koʻrinadi va keyingi savol oʻzi yuboriladi. Test oxirida ball, baho va sarflangan vaqt chiqadi.

## Imkoniyatlar

- **Aralash test**: barcha mavzulardan 10, 20, 30, 50 ta yoki hamma 450 ta savol.
- **Mavzu boʻyicha test**: 11 ta mavzudan biri (toʻplamlar, akslantirishlar, munosabatlar, mulohazalar mantiqi, isbotlash usullari, kombinatorika, graflar, yoʻnaltirilgan graflar va daraxtlar, modulli arifmetika, ehtimollar, algoritmlar murakkabligi).
- **Oʻrta va qiyin savollar**: PDF'da `??` va `???` bilan belgilangan savollargina.
- **Xatolar ustida ishlash**: xato qilingan har bir savol saqlanadi va qayta beriladi. Toʻgʻri javob berilsa, roʻyxatdan oʻchadi. Koʻp xato qilingan savol birinchi keladi.
- **Natijalar**: ishlangan testlar, umumiy foiz va oxirgi 5 ta test.
- Variantlar har safar aralashtiriladi, shuning uchun javobni joyidan emas, mazmunidan eslab qolishga toʻgʻri keladi.
- Baho OTMlardagi 100 ballik tizim boʻyicha: 86% dan — aʼlo, 71% — yaxshi, 56% — qoniqarli.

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

- Vercel muhit oʻzgaruvchilari: `BOT_TOKEN`, `WEBHOOK_SECRET`, doimiy baza uchun `DATABASE_URL` (Neon Postgres).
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
| `/start` | bosh menyu |
| `/test` | aralash test |
| `/mavzu` | mavzu boʻyicha test |
| `/xatolar` | xatolar ustida ishlash |
| `/natijalar` | natijalarim |
| `/stop` | joriy testni toʻxtatish |
| `/admin` | bot statistikasi (faqat adminlar) |

Bot ishga tushganda buyruqlar roʻyxatini, nomini va tavsifini Telegram'da oʻzi yangilaydi.
