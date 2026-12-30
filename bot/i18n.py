"""Uch tilli matnlar: oʻzbek (asosiy), rus, ingliz.

t(lang, "kalit", **qiymatlar) — matnni beradi. Tarjima boʻlmasa, oʻzbekchasi qaytadi.
Matnlar HTML (botda parse_mode=HTML), qiymatlar chaqiruvchi tomonda ekranlanadi.
"""
from typing import Dict, Tuple

LANGS = ("uz", "ru", "en")
LANG_TITLES = {"uz": "🇺🇿 Oʻzbekcha", "ru": "🇷🇺 Русский", "en": "🇬🇧 English"}

S: Dict[str, Tuple[str, str, str]] = {
    # ---------- asosiy menyu ----------
    "btn_catalog": ("🏛 Universitet testlari", "🏛 Тесты университетов", "🏛 University tests"),
    "btn_create": ("➕ Test yaratish", "➕ Создать тест", "➕ Create a test"),
    "btn_my": ("🗂 Mening testlarim", "🗂 Мои тесты", "🗂 My tests"),
    "btn_ready": ("📚 Tayyor fanlar", "📚 Готовые предметы", "📚 Ready subjects"),
    "btn_mistakes": ("🔁 Xatolarim", "🔁 Мои ошибки", "🔁 My mistakes"),
    "btn_results": ("📊 Natijalarim", "📊 Мои результаты", "📊 My results"),
    "btn_pro": ("💎 Obuna", "💎 Подписка", "💎 Subscription"),
    "btn_settings": ("⚙️ Sozlamalar", "⚙️ Настройки", "⚙️ Settings"),
    "btn_help": ("ℹ️ Yordam", "ℹ️ Помощь", "ℹ️ Help"),
    "btn_stop": ("⛔ Testni toʻxtatish", "⛔ Остановить тест", "⛔ Stop the test"),
    "btn_back": ("⬅️ Orqaga", "⬅️ Назад", "⬅️ Back"),
    "btn_menu": ("🏠 Bosh menyu", "🏠 Главное меню", "🏠 Main menu"),

    # ---------- start ----------
    "welcome": (
        "👋 Assalomu alaykum, <b>{name}</b>!\n\n"
        "<b>AI Quiz Bot</b> — imtihonlarga tayyorlanishning eng qulay yoʻli.\n\n"
        "📥 <b>Test yuklang</b> — Word, PDF, TXT fayl yoki oddiy matn yuboring, bot uni quizga aylantiradi.\n"
        "🏛 <b>Universitet testlari</b> — tayyor katalogdan kerakli fanni toping.\n"
        "🤖 <b>AI yordamchi</b> — toʻgʻri javobni topadi va har savolni tushuntirib beradi.\n"
        "👥 <b>Guruhda musobaqa</b> — doʻstlaringiz bilan bellashing.\n\n"
        "Boshlash uchun pastdagi menyudan tanlang 👇",
        "👋 Здравствуйте, <b>{name}</b>!\n\n"
        "<b>AI Quiz Bot</b> — самый удобный способ подготовиться к экзаменам.\n\n"
        "📥 <b>Загрузите тест</b> — отправьте файл Word, PDF, TXT или просто текст, бот превратит его в квиз.\n"
        "🏛 <b>Тесты университетов</b> — найдите нужный предмет в каталоге.\n"
        "🤖 <b>AI-помощник</b> — найдёт правильный ответ и объяснит каждый вопрос.\n"
        "👥 <b>Соревнование в группе</b> — проверьте себя вместе с друзьями.\n\n"
        "Выберите раздел в меню ниже 👇",
        "👋 Hello, <b>{name}</b>!\n\n"
        "<b>AI Quiz Bot</b> is the easiest way to get ready for exams.\n\n"
        "📥 <b>Upload a test</b> — send a Word, PDF or TXT file or plain text and the bot turns it into a quiz.\n"
        "🏛 <b>University tests</b> — find your subject in the catalog.\n"
        "🤖 <b>AI helper</b> — finds the right answer and explains every question.\n"
        "👥 <b>Group battles</b> — compete with your friends.\n\n"
        "Pick a section in the menu below 👇",
    ),

    # ---------- yordam ----------
    "help": (
        "<b>ℹ️ Qanday foydalaniladi</b>\n\n"
        "<b>1. Test yaratish.</b> Faylni (Word, PDF, TXT) yoki matnni shu chatga yuboring. Toʻgʻri javob oldiga "
        "<code>*</code> yoki <code>+</code> qoʻying:\n"
        "<code>1. 2 + 2 = ?\nA) 3\n*B) 4\nC) 5</code>\n"
        "Universitetlardagi <code>++++ / ====</code> (toʻgʻrisi <code>#</code> bilan) va <code>? / + / -</code> "
        "formatlari ham tushuniladi. Javob belgilanmagan boʻlsa, AI topib beradi.\n\n"
        "<b>2. Rejimlar.</b> 🎯 Toʻliq · ✂️ Boʻlib (masalan 1–25) · 🎲 Tasodifiy · 📝 Imtihon (vaqt bilan, oxirida baho).\n\n"
        "<b>3. Guruhda.</b> Botni guruhga qoʻshing va <code>/quiz ID</code> yuboring — hamma birga yechadi, "
        "oxirida reyting chiqadi.\n\n"
        "<b>4. Xatolar.</b> Xato qilgan savollaringiz saqlanadi, «🔁 Xatolarim»da qayta yeching.\n\n"
        "💡 Savoldan keyin chiqadigan lampochka belgisini bossangiz — tushuntirish koʻrinadi.",
        "<b>ℹ️ Как пользоваться</b>\n\n"
        "<b>1. Создание теста.</b> Отправьте в этот чат файл (Word, PDF, TXT) или текст. Перед правильным ответом "
        "поставьте <code>*</code> или <code>+</code>:\n"
        "<code>1. 2 + 2 = ?\nA) 3\n*B) 4\nC) 5</code>\n"
        "Также понимаются форматы <code>++++ / ====</code> (правильный с <code>#</code>) и <code>? / + / -</code>. "
        "Если ответы не отмечены, их найдёт AI.\n\n"
        "<b>2. Режимы.</b> 🎯 Полностью · ✂️ Частями (например 1–25) · 🎲 Случайные · 📝 Экзамен (с таймером и оценкой).\n\n"
        "<b>3. В группе.</b> Добавьте бота в группу и отправьте <code>/quiz ID</code> — все решают вместе, "
        "в конце рейтинг.\n\n"
        "<b>4. Ошибки.</b> Вопросы с ошибками сохраняются — решайте их снова в «🔁 Мои ошибки».\n\n"
        "💡 Нажмите на значок лампочки после вопроса — увидите объяснение.",
        "<b>ℹ️ How to use</b>\n\n"
        "<b>1. Create a test.</b> Send a file (Word, PDF, TXT) or text to this chat. Put <code>*</code> or "
        "<code>+</code> before the right answer:\n"
        "<code>1. 2 + 2 = ?\nA) 3\n*B) 4\nC) 5</code>\n"
        "The <code>++++ / ====</code> (right one with <code>#</code>) and <code>? / + / -</code> formats work too. "
        "If answers are not marked, AI will find them.\n\n"
        "<b>2. Modes.</b> 🎯 Full · ✂️ In parts (e.g. 1–25) · 🎲 Random · 📝 Exam (timed, with a grade).\n\n"
        "<b>3. In a group.</b> Add the bot to a group and send <code>/quiz ID</code> — everyone plays together, "
        "with a leaderboard at the end.\n\n"
        "<b>4. Mistakes.</b> Questions you got wrong are saved — retry them in «🔁 My mistakes».\n\n"
        "💡 Tap the light bulb after a question to see the explanation.",
    ),
    "fallback": (
        "Menyudan boʻlim tanlang yoki test faylini yuboring 📎",
        "Выберите раздел в меню или отправьте файл с тестом 📎",
        "Pick a section in the menu or send a test file 📎",
    ),

    # ---------- test yaratish ----------
    "create_hint": (
        "<b>➕ Yangi test</b>\n\n"
        "Shu chatga <b>fayl</b> (Word .docx, PDF, TXT) yoki <b>matn</b> yuboring.\n\n"
        "Namuna:\n<code>1. Oʻzbekiston poytaxti?\nA) Samarqand\n*B) Toshkent\nC) Buxoro\n\n"
        "2. 5 × 6 = ?\nA) 30*\nB) 35\nC) 11</code>\n\n"
        "✅ Toʻgʻri javob: <code>*</code>, <code>+</code> yoki <code>#</code> belgisi, yoki «Javob: B» qatori.\n"
        "🤖 Belgilanmagan boʻlsa — AI topib beradi.\n"
        "📐 Formulalar: <code>$x^2+1$</code> koʻrinishida yozing — chiroyli rasm boʻlib chiqadi.",
        "<b>➕ Новый тест</b>\n\n"
        "Отправьте в этот чат <b>файл</b> (Word .docx, PDF, TXT) или <b>текст</b>.\n\n"
        "Пример:\n<code>1. Столица Узбекистана?\nA) Самарканд\n*B) Ташкент\nC) Бухара\n\n"
        "2. 5 × 6 = ?\nA) 30*\nB) 35\nC) 11</code>\n\n"
        "✅ Правильный ответ: знак <code>*</code>, <code>+</code> или <code>#</code>, либо строка «Ответ: B».\n"
        "🤖 Если не отмечено — найдёт AI.\n"
        "📐 Формулы пишите как <code>$x^2+1$</code> — они превратятся в красивую картинку.",
        "<b>➕ New test</b>\n\n"
        "Send a <b>file</b> (Word .docx, PDF, TXT) or <b>text</b> to this chat.\n\n"
        "Example:\n<code>1. Capital of Uzbekistan?\nA) Samarkand\n*B) Tashkent\nC) Bukhara\n\n"
        "2. 5 × 6 = ?\nA) 30*\nB) 35\nC) 11</code>\n\n"
        "✅ Right answer: a <code>*</code>, <code>+</code> or <code>#</code> mark, or an «Answer: B» line.\n"
        "🤖 Not marked? AI will find it.\n"
        "📐 Write formulas like <code>$x^2+1$</code> — they become a neat picture.",
    ),
    "reading_file": ("📖 Faylni oʻqiyapman…", "📖 Читаю файл…", "📖 Reading the file…"),
    "bad_file": (
        "😕 Bu turdagi faylni oʻqiy olmayman. Word (.docx), PDF yoki TXT yuboring.\n"
        "Eski .doc boʻlsa, Wordʼda «Saqlash → .docx» qilib qayta yuboring.",
        "😕 Такой файл я прочитать не могу. Отправьте Word (.docx), PDF или TXT.\n"
        "Если это старый .doc — пересохраните его в Word как .docx.",
        "😕 I can't read this file type. Please send Word (.docx), PDF or TXT.\n"
        "For an old .doc file, re-save it in Word as .docx.",
    ),
    "file_too_big": ("📦 Fayl juda katta (10 MB gacha).", "📦 Файл слишком большой (до 10 МБ).", "📦 The file is too big (up to 10 MB)."),
    "no_questions": (
        "🤔 Bu yerda savollarni topa olmadim.\n\nSavollar raqamlangan, variantlar <code>A) B) C)</code> bilan "
        "boshlanganiga ishonch hosil qiling. Namuna: «➕ Test yaratish».",
        "🤔 Не нашёл здесь вопросов.\n\nПроверьте, что вопросы пронумерованы, а варианты начинаются с "
        "<code>A) B) C)</code>. Пример — в «➕ Создать тест».",
        "🤔 I couldn't find any questions here.\n\nMake sure questions are numbered and options start with "
        "<code>A) B) C)</code>. See «➕ Create a test» for an example.",
    ),
    "created": (
        "✅ <b>Test tayyor!</b> {n} ta savol topildi.",
        "✅ <b>Тест готов!</b> Найдено вопросов: {n}.",
        "✅ <b>Your test is ready!</b> {n} questions found.",
    ),
    "created_skipped": (
        "ℹ️ {n} ta blokda variantlar yetarli emas edi — ular tashlab ketildi.",
        "ℹ️ В {n} блоках не хватало вариантов — они пропущены.",
        "ℹ️ {n} blocks had too few options and were skipped.",
    ),
    "created_unanswered": (
        "⚠️ <b>{n} ta savolda</b> toʻgʻri javob belgilanmagan.",
        "⚠️ В <b>{n} вопросах</b> не отмечен правильный ответ.",
        "⚠️ <b>{n} questions</b> have no right answer marked.",
    ),
    "created_ambiguous": (
        "⚠️ {n} ta savolda bir nechta javob belgilangan — ularni ham tekshirish kerak.",
        "⚠️ В {n} вопросах отмечено несколько ответов — их тоже нужно проверить.",
        "⚠️ {n} questions have several answers marked — they need checking too.",
    ),
    "fix_file_caption": (
        "📄 Tartiblangan fayl. Toʻgʻri javoblar oldiga <b>*</b> qoʻyib, shu faylni qayta yuboring.",
        "📄 Упорядоченный файл. Поставьте <b>*</b> перед правильными ответами и отправьте файл обратно.",
        "📄 A cleaned-up file. Put <b>*</b> before the right answers and send it back.",
    ),
    "default_title": ("Mening testim", "Мой тест", "My test"),

    # ---------- test kartochkasi ----------
    "card": (
        "📝 <b>{title}</b>\n\n"
        "📊 Savollar: <b>{n}</b>{unanswered}\n"
        "⏱ Har savolga: {sec}\n"
        "🔀 Aralashtirish: {shuffle}\n"
        "👤 Muallif: {author}\n"
        "▶️ Ishlangan: {plays} marta\n"
        "🆔 ID: <code>{id}</code>\n\n"
        "👥 Guruhda: <code>/quiz {id}</code>",
        "📝 <b>{title}</b>\n\n"
        "📊 Вопросов: <b>{n}</b>{unanswered}\n"
        "⏱ На вопрос: {sec}\n"
        "🔀 Перемешивание: {shuffle}\n"
        "👤 Автор: {author}\n"
        "▶️ Решали: {plays} раз\n"
        "🆔 ID: <code>{id}</code>\n\n"
        "👥 В группе: <code>/quiz {id}</code>",
        "📝 <b>{title}</b>\n\n"
        "📊 Questions: <b>{n}</b>{unanswered}\n"
        "⏱ Per question: {sec}\n"
        "🔀 Shuffle: {shuffle}\n"
        "👤 Author: {author}\n"
        "▶️ Played: {plays} times\n"
        "🆔 ID: <code>{id}</code>\n\n"
        "👥 In a group: <code>/quiz {id}</code>",
    ),
    "card_unanswered": (" (⚠️ {n} tasida javob yoʻq)", " (⚠️ без ответа: {n})", " (⚠️ {n} without an answer)"),
    "sec_value": ("{n} soniya", "{n} сек", "{n} sec"),
    "sec_none": ("cheklanmagan", "без ограничения", "no limit"),
    "yes": ("ha", "да", "yes"),
    "no": ("yoʻq", "нет", "no"),
    "author_system": ("AI Quiz Bot", "AI Quiz Bot", "AI Quiz Bot"),
    "author_you": ("siz", "вы", "you"),
    "test_not_found": ("😕 Test topilmadi yoki oʻchirilgan.", "😕 Тест не найден или удалён.", "😕 Test not found or deleted."),
    "not_owner": ("Bu amal faqat test muallifi uchun.", "Это действие доступно только автору теста.", "Only the test's author can do this."),
    "tb_play": ("▶️ Testni boshlash", "▶️ Начать тест", "▶️ Start the test"),
    "tb_group": ("👥 Guruhda oʻynash", "👥 Играть в группе", "👥 Play in a group"),
    "tb_share": ("↗️ Ulashish", "↗️ Поделиться", "↗️ Share"),
    "tb_copy": ("📥 Oʻzimga nusxalash", "📥 Скопировать себе", "📥 Copy to my tests"),
    "tb_html": ("📄 Oflayn test (HTML)", "📄 Офлайн-тест (HTML)", "📄 Offline test (HTML)"),
    "tb_settings": ("⚙️ Sozlash", "⚙️ Настроить", "⚙️ Settings"),
    "tb_ai_solve": ("🤖 AI bilan javob topish", "🤖 Найти ответы с AI", "🤖 Find answers with AI"),
    "tb_ai_explain": ("🤖 AI tushuntirishlar qoʻshish", "🤖 Добавить объяснения AI", "🤖 Add AI explanations"),
    "tb_fix": ("📄 Tuzatish uchun fayl", "📄 Файл для исправления", "📄 File to fix"),
    "tb_stats": ("📊 Statistika", "📊 Статистика", "📊 Statistics"),
    "tb_catalog": ("📂 Katalogga joylash", "📂 В каталог", "📂 Put in catalog"),
    "tb_delete": ("🗑 Oʻchirish", "🗑 Удалить", "🗑 Delete"),
    "copied": ("✅ Test «Mening testlarim»ga nusxalandi.", "✅ Тест скопирован в «Мои тесты».", "✅ The test was copied to «My tests»."),
    "share_text": ("Shu testni birga yechamizmi? 🎯", "Порешаем этот тест? 🎯", "Shall we take this test? 🎯"),
    "confirm_delete": ("🗑 «{title}» testini oʻchiraymi? Buni qaytarib boʻlmaydi.", "🗑 Удалить тест «{title}»? Это нельзя отменить.", "🗑 Delete «{title}»? This can't be undone."),
    "btn_yes_delete": ("Ha, oʻchirish", "Да, удалить", "Yes, delete"),
    "btn_cancel": ("Bekor qilish", "Отмена", "Cancel"),
    "deleted": ("🗑 Test oʻchirildi.", "🗑 Тест удалён.", "🗑 The test was deleted."),

    # ---------- sozlash ----------
    "settings_title": ("⚙️ <b>{title}</b> — sozlash", "⚙️ <b>{title}</b> — настройки", "⚙️ <b>{title}</b> — settings"),
    "set_time": ("⏱ Har savolga vaqt:", "⏱ Время на вопрос:", "⏱ Time per question:"),
    "set_shuffle_on": ("🔀 Aralashtirish: yoqilgan", "🔀 Перемешивание: вкл", "🔀 Shuffle: on"),
    "set_shuffle_off": ("🔀 Aralashtirish: oʻchiq", "🔀 Перемешивание: выкл", "🔀 Shuffle: off"),
    "set_rename": ("✏️ Nomini oʻzgartirish", "✏️ Переименовать", "✏️ Rename"),
    "ask_title": ("✏️ Yangi nomni yozing:", "✏️ Напишите новое название:", "✏️ Type the new title:"),
    "renamed": ("✅ Nomi oʻzgartirildi.", "✅ Название изменено.", "✅ Renamed."),
    "saved": ("✅ Saqlandi", "✅ Сохранено", "✅ Saved"),

    # ---------- rejimlar ----------
    "modes": (
        "📚 <b>{title}</b> — {n} ta savol\n\nQaysi rejimda yechamiz?\n\n"
        "🎯 <b>Toʻliq</b> — barcha savollar.\n"
        "✂️ <b>Boʻlib</b> — kerakli oraliq (masalan 1–25).\n"
        "🎲 <b>Tasodifiy</b> — tanlangan sondagi aralash savollar.\n"
        "📝 <b>Imtihon</b> — umumiy vaqt bilan, xuddi haqiqiy imtihondek.",
        "📚 <b>{title}</b> — вопросов: {n}\n\nВ каком режиме решаем?\n\n"
        "🎯 <b>Полностью</b> — все вопросы.\n"
        "✂️ <b>Частями</b> — нужный диапазон (например 1–25).\n"
        "🎲 <b>Случайные</b> — выбранное число случайных вопросов.\n"
        "📝 <b>Экзамен</b> — с общим временем, как настоящий экзамен.",
        "📚 <b>{title}</b> — {n} questions\n\nWhich mode?\n\n"
        "🎯 <b>Full</b> — all questions.\n"
        "✂️ <b>In parts</b> — a range you pick (e.g. 1–25).\n"
        "🎲 <b>Random</b> — a set number of shuffled questions.\n"
        "📝 <b>Exam</b> — with a total time limit, just like the real thing.",
    ),
    "m_full": ("🎯 Toʻliq", "🎯 Полностью", "🎯 Full"),
    "m_range": ("✂️ Boʻlib", "✂️ Частями", "✂️ In parts"),
    "m_random": ("🎲 Tasodifiy", "🎲 Случайные", "🎲 Random"),
    "m_exam": ("📝 Imtihon", "📝 Экзамен", "📝 Exam"),
    "choose_range": ("✂️ Oraliqni tanlang (yoki <code>26-50</code> deb yozing):", "✂️ Выберите диапазон (или напишите <code>26-50</code>):", "✂️ Pick a range (or type <code>26-50</code>):"),
    "bad_range": ("Oraliqni <code>1-25</code> koʻrinishida yozing.", "Напишите диапазон как <code>1-25</code>.", "Type the range like <code>1-25</code>."),
    "choose_random": ("🎲 Nechta tasodifiy savol?", "🎲 Сколько случайных вопросов?", "🎲 How many random questions?"),
    "choose_exam": (
        "📝 <b>Imtihon rejimi</b>\n\nUmumiy vaqt tugashi bilan test yakunlanadi. Oxirida ball va baho chiqadi.",
        "📝 <b>Режим экзамена</b>\n\nТест закончится, когда выйдет общее время. В конце — баллы и оценка.",
        "📝 <b>Exam mode</b>\n\nThe test ends when the total time runs out. You get a score and a grade at the end.",
    ),
    "exam_option": ("{n} savol · {m} daqiqa", "{n} вопр. · {m} мин", "{n} questions · {m} min"),
    "count_option": ("{n} ta", "{n}", "{n}"),
    "all_option": ("Hammasi ({n})", "Все ({n})", "All ({n})"),
    "only_answered": ("▶️ Faqat javobi borlari bilan", "▶️ Только с ответами", "▶️ Only answered ones"),
    "need_answers": (
        "Bu testda toʻgʻri javoblar belgilanmagan. Avval AI bilan toping yoki faylni tuzatib qayta yuboring.",
        "В этом тесте не отмечены правильные ответы. Сначала найдите их с AI или исправьте файл.",
        "This test has no right answers marked. Find them with AI first or fix the file.",
    ),

    # ---------- test jarayoni ----------
    "quiz_started": (
        "🚀 <b>{title}</b>\n{n} ta savol{timer}. Omad! 🍀\nToʻxtatish: pastdagi «{stop}» tugmasi.",
        "🚀 <b>{title}</b>\nВопросов: {n}{timer}. Удачи! 🍀\nОстановить: кнопка «{stop}» внизу.",
        "🚀 <b>{title}</b>\n{n} questions{timer}. Good luck! 🍀\nTo stop: the «{stop}» button below.",
    ),
    "timer_each": (", har biriga {s} soniya", ", по {s} сек на вопрос", ", {s} sec each"),
    "timer_exam": (", umumiy vaqt {m} daqiqa", ", общее время {m} мин", ", total time {m} min"),
    "choose_label": ("Javobni tanlang:", "Выберите ответ:", "Choose the answer:"),
    "time_up": ("⌛ Vaqt tugadi!", "⌛ Время вышло!", "⌛ Time is up!"),
    "no_active_quiz": ("Hozir faol test yoʻq. Menyudan test tanlang.", "Сейчас нет активного теста. Выберите тест в меню.", "There is no active test. Pick one in the menu."),
    "result_done": ("🏁 Test yakunlandi", "🏁 Тест завершён", "🏁 Test finished"),
    "result_stopped": ("⛔ Test toʻxtatildi", "⛔ Тест остановлен", "⛔ Test stopped"),
    "result_exam": ("🎓 Imtihon yakunlandi", "🎓 Экзамен завершён", "🎓 Exam finished"),
    "result_none": ("Test toʻxtatildi. Birorta savolga javob berilmadi.", "Тест остановлен. Ни на один вопрос не дан ответ.", "Test stopped. No questions were answered."),
    "r_correct": ("✅ Toʻgʻri javoblar: <b>{c}</b> / {a} ({p}%)", "✅ Правильных ответов: <b>{c}</b> / {a} ({p}%)", "✅ Correct answers: <b>{c}</b> / {a} ({p}%)"),
    "r_grade": ("🎓 Baho: <b>{g}</b>", "🎓 Оценка: <b>{g}</b>", "🎓 Grade: <b>{g}</b>"),
    "r_time": ("⏱ Sarflangan vaqt: {t}", "⏱ Затрачено времени: {t}", "⏱ Time spent: {t}"),
    "r_partial": ("Javob berilgan savollar: {a} / {n}", "Отвечено вопросов: {a} / {n}", "Questions answered: {a} / {n}"),
    "r_skipped": ("⌛ Vaqt tugab javobsiz qolgan: {n}", "⌛ Без ответа (вышло время): {n}", "⌛ Unanswered (time ran out): {n}"),
    "r_wrong": ("Xato qilingan {n} ta savol «🔁 Xatolarim» boʻlimiga saqlandi.", "{n} вопросов с ошибками сохранены в «🔁 Мои ошибки».", "{n} wrong answers were saved to «🔁 My mistakes»."),
    "r_perfect": ("Birorta ham xato yoʻq — barakalla! 🎉", "Ни одной ошибки — отлично! 🎉", "Not a single mistake — well done! 🎉"),
    "grade_5": ("aʼlo (5)", "отлично (5)", "excellent (A)"),
    "grade_4": ("yaxshi (4)", "хорошо (4)", "good (B)"),
    "grade_3": ("qoniqarli (3)", "удовлетворительно (3)", "satisfactory (C)"),
    "grade_2": ("qoniqarsiz (2)", "неудовлетворительно (2)", "unsatisfactory (F)"),
    "dur_ms": ("{m} daq {s} soniya", "{m} мин {s} сек", "{m} min {s} sec"),
    "dur_s": ("{s} soniya", "{s} сек", "{s} sec"),
    "next_step": ("Keyingi qadam:", "Что дальше:", "What next:"),
    "ab_retry_wrong": ("🔁 Shu testdagi xatolar ({n})", "🔁 Ошибки этого теста ({n})", "🔁 This test's mistakes ({n})"),
    "ab_again": ("🔄 Qayta yechish", "🔄 Решить снова", "🔄 Try again"),
    "ab_menu": ("🏠 Bosh menyu", "🏠 Главное меню", "🏠 Main menu"),

    # ---------- natijalar va xatolar ----------
    "summary_empty": ("Hali birorta test ishlanmagan. Birinchisini boshlang! 🚀", "Вы ещё не решили ни одного теста. Начните первый! 🚀", "You haven't taken any tests yet. Start your first! 🚀"),
    "summary": (
        "📊 <b>Natijalaringiz</b>\n\n"
        "📝 Ishlangan testlar: {tests}\n✍️ Javob berilgan savollar: {answered}\n"
        "✅ Toʻgʻri javoblar: {correct} ({percent}%)\n🔁 Xatolar roʻyxatida: {mistakes} ta savol\n\n"
        "<b>Oxirgi testlar</b>",
        "📊 <b>Ваши результаты</b>\n\n"
        "📝 Решено тестов: {tests}\n✍️ Отвечено вопросов: {answered}\n"
        "✅ Правильных: {correct} ({percent}%)\n🔁 В списке ошибок: {mistakes}\n\n"
        "<b>Последние тесты</b>",
        "📊 <b>Your results</b>\n\n"
        "📝 Tests taken: {tests}\n✍️ Questions answered: {answered}\n"
        "✅ Correct: {correct} ({percent}%)\n🔁 In the mistakes list: {mistakes}\n\n"
        "<b>Recent tests</b>",
    ),
    "no_mistakes": (
        "🎉 Xatolar roʻyxati boʻsh. Test ishlang — xato qilgan savollaringiz shu yerga tushadi.",
        "🎉 Список ошибок пуст. Решайте тесты — вопросы с ошибками попадут сюда.",
        "🎉 Your mistakes list is empty. Take tests — questions you miss will land here.",
    ),
    "mistakes_title": (
        "🔁 Xatolar roʻyxatida <b>{n}</b> ta savol. Koʻp xato qilinganlari birinchi beriladi. Nechtasini ishlaysiz?",
        "🔁 В списке ошибок <b>{n}</b> вопросов. Чаще ошибочные идут первыми. Сколько решаем?",
        "🔁 There are <b>{n}</b> questions in your mistakes list, most-missed first. How many?",
    ),
    "mistakes_clear": ("🧹 Roʻyxatni tozalash", "🧹 Очистить список", "🧹 Clear the list"),
    "mistakes_cleared": ("🧹 Xatolar roʻyxati tozalandi.", "🧹 Список ошибок очищен.", "🧹 Mistakes list cleared."),
    "title_mistakes": ("Xatolar ustida ishlash", "Работа над ошибками", "Working on mistakes"),
    "title_wrong": ("Xatolarni qayta ishlash", "Повтор ошибок", "Retrying mistakes"),

    # ---------- mening testlarim ----------
    "my_empty": (
        "🗂 Hali test yaratmagansiz.\n\nFayl yoki matn yuboring — bir daqiqada tayyor boʻladi. Namuna: «➕ Test yaratish».",
        "🗂 Вы ещё не создали тестов.\n\nОтправьте файл или текст — тест будет готов за минуту. Пример: «➕ Создать тест».",
        "🗂 You haven't created any tests yet.\n\nSend a file or text — it's ready in a minute. See «➕ Create a test».",
    ),
    "my_title": ("🗂 <b>Mening testlarim</b> ({n})", "🗂 <b>Мои тесты</b> ({n})", "🗂 <b>My tests</b> ({n})"),

    # ---------- tayyor fanlar ----------
    "ready_title": ("📚 <b>{name}</b> — {n} ta savol, {t} ta mavzu\n\nQanday yechamiz?", "📚 <b>{name}</b> — {n} вопросов, {t} тем\n\nКак решаем?", "📚 <b>{name}</b> — {n} questions, {t} topics\n\nHow shall we practise?"),
    "rb_mixed": ("🎲 Aralash test", "🎲 Смешанный тест", "🎲 Mixed test"),
    "rb_topic": ("📂 Mavzu boʻyicha", "📂 По темам", "📂 By topic"),
    "rb_hard": ("🔥 Oʻrta va qiyin", "🔥 Средние и сложные", "🔥 Medium and hard"),
    "rb_exam": ("📝 Imtihon: 25 savol, 30 daqiqa", "📝 Экзамен: 25 вопросов, 30 мин", "📝 Exam: 25 questions, 30 min"),
    "choose_count_all": ("Nechta savol boʻlsin? Savollar barcha mavzulardan aralash tanlanadi.", "Сколько вопросов? Они выбираются из всех тем.", "How many questions? They are picked from all topics."),
    "choose_topic": ("Mavzuni tanlang (qavs ichida — savollar soni):", "Выберите тему (в скобках — число вопросов):", "Pick a topic (number of questions in brackets):"),
    "choose_count_topic": ("<b>{topic}</b> — {n} ta savol. Nechtasini ishlaysiz?", "<b>{topic}</b> — вопросов: {n}. Сколько решаем?", "<b>{topic}</b> — {n} questions. How many?"),
    "choose_subject": ("📚 Qaysi fandan test ishlaysiz?", "📚 По какому предмету тест?", "📚 Which subject?"),
    "subject_chosen": ("✅ Fan tanlandi: <b>{name}</b>", "✅ Предмет выбран: <b>{name}</b>", "✅ Subject chosen: <b>{name}</b>"),
    "title_mixed": ("Aralash test", "Смешанный тест", "Mixed test"),
    "title_hard": ("Oʻrta va qiyin savollar", "Средние и сложные вопросы", "Medium and hard questions"),
    "title_exam": ("Imtihon", "Экзамен", "Exam"),
    "no_questions_left": ("Bu boʻlimda savol qolmagan.", "В этом разделе нет вопросов.", "No questions left here."),

    # ---------- katalog ----------
    "cat_root": ("🏛 <b>Universitet testlari</b>\n\nUniversitetingizni tanlang:", "🏛 <b>Тесты университетов</b>\n\nВыберите университет:", "🏛 <b>University tests</b>\n\nPick your university:"),
    "cat_empty": ("🏛 Katalog hozircha toʻldirilmoqda. Tez orada shu yerda universitetlar testlari boʻladi!", "🏛 Каталог пока наполняется. Скоро здесь появятся тесты университетов!", "🏛 The catalog is being filled. University tests will appear here soon!"),
    "cat_node": ("🏛 <b>{path}</b>\n\nKerakli boʻlim yoki fanni tanlang:", "🏛 <b>{path}</b>\n\nВыберите раздел или предмет:", "🏛 <b>{path}</b>\n\nPick a section or subject:"),
    "cat_node_empty": ("Bu boʻlim hali boʻsh.", "Этот раздел пока пуст.", "This section is still empty."),

    # ---------- sozlamalar ----------
    "settings": ("⚙️ <b>Sozlamalar</b>\n\n🌐 Til: {language}\n💎 Obuna: {sub}", "⚙️ <b>Настройки</b>\n\n🌐 Язык: {language}\n💎 Подписка: {sub}", "⚙️ <b>Settings</b>\n\n🌐 Language: {language}\n💎 Subscription: {sub}"),
    "choose_lang": ("🌐 Tilni tanlang:", "🌐 Выберите язык:", "🌐 Choose a language:"),
    "lang_saved": ("✅ Til saqlandi: Oʻzbekcha", "✅ Язык сохранён: Русский", "✅ Language saved: English"),
    "sub_unlimited": ("cheksiz ♾", "без ограничений ♾", "unlimited ♾"),
    "sub_until": ("{d} gacha", "до {d}", "until {d}"),
    "sub_none": ("yoʻq", "нет", "none"),

    # ---------- ruxsat ----------
    "request_sent": (
        "👋 Assalomu alaykum!\n\n<b>AI Quiz Bot</b>dan foydalanish uchun ruxsat kerak.\n"
        "✉️ Soʻrovingiz adminga yuborildi — ruxsat berilishi bilan shu yerga xabar keladi.",
        "👋 Здравствуйте!\n\nДля работы с <b>AI Quiz Bot</b> нужен доступ.\n"
        "✉️ Ваша заявка отправлена администратору — как только доступ откроют, придёт сообщение.",
        "👋 Hello!\n\nYou need access to use <b>AI Quiz Bot</b>.\n"
        "✉️ Your request has been sent to the admin — you'll get a message here once it's approved.",
    ),
    "request_waiting": ("⏳ Soʻrovingiz koʻrib chiqilmoqda. Ruxsat berilgach, xabar keladi.", "⏳ Ваша заявка рассматривается. Мы сообщим, когда доступ откроют.", "⏳ Your request is being reviewed. We'll message you once it's approved."),
    "access_expired": ("⌛ Botdan foydalanish muddatingiz tugadi.\nAdminga uzaytirish soʻrovi yuborildi.", "⌛ Срок доступа закончился.\nАдминистратору отправлена заявка на продление.", "⌛ Your access has expired.\nA renewal request was sent to the admin."),
    "access_blocked": ("🚫 Sizga botdan foydalanish ruxsati berilmagan.", "🚫 У вас нет доступа к боту.", "🚫 You don't have access to this bot."),
    "access_denied_alert": ("Botdan foydalanish uchun ruxsat kerak.", "Для работы с ботом нужен доступ.", "You need access to use the bot."),
    "or_buy": ("\n\n💎 Kutishni istamasangiz — obunani hoziroq sotib oling.", "\n\n💎 Не хотите ждать — оформите подписку прямо сейчас.", "\n\n💎 Don't want to wait? Get a subscription right now."),
    "rejected": ("❌ Botdan foydalanish soʻrovingiz rad etildi.", "❌ Ваша заявка на доступ отклонена.", "❌ Your access request was declined."),
    "kicked": ("🚫 Siz botdan chiqarildingiz. Endi botdan foydalana olmaysiz.", "🚫 Вас отключили от бота.", "🚫 You have been removed from the bot."),
    "approved": ("✅ <b>Sizga ruxsat berildi!</b>{term}\n\nBotdan foydalanishingiz mumkin. Omad! 🍀", "✅ <b>Доступ открыт!</b>{term}\n\nМожно пользоваться ботом. Удачи! 🍀", "✅ <b>Access granted!</b>{term}\n\nYou can use the bot now. Good luck! 🍀"),
    "approved_term": ("\n📅 Muddat: <b>{d}</b> gacha", "\n📅 Срок: до <b>{d}</b>", "\n📅 Valid until <b>{d}</b>"),

    # ---------- AI ----------
    "ai_off": ("🤖 AI yordamchi hozircha ulanmagan.", "🤖 AI-помощник пока не подключён.", "🤖 The AI helper isn't connected yet."),
    "ai_limit": ("🤖 Bugungi AI limiti tugadi ({n} ta). Ertaga yana urinib koʻring.", "🤖 Дневной лимит AI исчерпан ({n}). Попробуйте завтра.", "🤖 Today's AI limit is used up ({n}). Try again tomorrow."),
    "ai_busy": ("🤖 AI bu test ustida ishlayapti, biroz kuting…", "🤖 AI уже работает над этим тестом, подождите…", "🤖 AI is already working on this test, please wait…"),
    "ai_working": ("🤖 AI {n} ta savolni yechmoqda… Bu bir daqiqacha vaqt oladi ⏳", "🤖 AI решает вопросы ({n})… Это займёт около минуты ⏳", "🤖 AI is solving {n} questions… This takes about a minute ⏳"),
    "ai_done_solve": ("✅ AI {n} ta savolga javob topdi va tushuntirish yozdi.", "✅ AI нашёл ответы на {n} вопросов и добавил объяснения.", "✅ AI found answers to {n} questions and added explanations."),
    "ai_done_explain": ("✅ {n} ta savolga tushuntirish qoʻshildi. Javobdan keyin 💡 belgisini bosing.", "✅ Объяснения добавлены к {n} вопросам. После ответа нажмите 💡.", "✅ Explanations added to {n} questions. Tap 💡 after answering."),
    "ai_partial": ("⚠️ {n} ta savolni AI yecha olmadi — ularni qoʻlda belgilang.", "⚠️ {n} вопросов AI решить не смог — отметьте их вручную.", "⚠️ AI couldn't solve {n} questions — please mark them by hand."),
    "ai_failed": ("😕 AI hozir javob bera olmadi. Birozdan keyin qayta urinib koʻring.", "😕 AI сейчас не ответил. Попробуйте чуть позже.", "😕 AI couldn't answer right now. Please try again a bit later."),
    "ai_warn": ("ℹ️ AI javoblari ham xato boʻlishi mumkin — muhim imtihon oldidan tekshirib chiqing.", "ℹ️ AI тоже может ошибаться — перед важным экзаменом проверьте ответы.", "ℹ️ AI can make mistakes too — double-check before an important exam."),

    # ---------- obuna ----------
    "pro": (
        "💎 <b>AI Quiz Bot obunasi</b>\n\nHolatingiz: {status}\n\n"
        "Obuna bilan:\n• ♾ cheksiz testlar — shaxsiy va guruhda\n• 🤖 AI javob topish va tushuntirishlar\n"
        "• 🏛 universitetlar katalogi\n• 📝 imtihon rejimi va batafsil statistika\n• 📄 oflayn HTML testlar\n\n"
        "📌 Tarifni tanlang:",
        "💎 <b>Подписка AI Quiz Bot</b>\n\nВаш статус: {status}\n\n"
        "С подпиской:\n• ♾ безлимитные тесты — лично и в группах\n• 🤖 поиск ответов и объяснения AI\n"
        "• 🏛 каталог университетов\n• 📝 режим экзамена и подробная статистика\n• 📄 офлайн-тесты HTML\n\n"
        "📌 Выберите тариф:",
        "💎 <b>AI Quiz Bot subscription</b>\n\nYour status: {status}\n\n"
        "With a subscription:\n• ♾ unlimited tests — solo and in groups\n• 🤖 AI answers and explanations\n"
        "• 🏛 the university catalog\n• 📝 exam mode and detailed statistics\n• 📄 offline HTML tests\n\n"
        "📌 Pick a plan:",
    ),
    "pro_off": ("💎 Toʻlovlar tez orada ochiladi. Hozircha ruxsat uchun admin bilan bogʻlaning.", "💎 Оплата скоро откроется. Пока по доступу обращайтесь к администратору.", "💎 Payments are coming soon. For now, contact the admin for access."),
    "plan_w": ("7 kun", "7 дней", "7 days"),
    "plan_m": ("30 kun", "30 дней", "30 days"),
    "plan_q": ("90 kun", "90 дней", "90 days"),
    "plan_btn": ("{name} — {price}", "{name} — {price}", "{name} — {price}"),
    "invoice_title": ("AI Quiz Bot — {name}", "AI Quiz Bot — {name}", "AI Quiz Bot — {name}"),
    "invoice_desc": ("{name} davomida botning barcha imkoniyatlari: AI, katalog, imtihon rejimi va guruh testlari.", "Все возможности бота на {name}: AI, каталог, режим экзамена и групповые тесты.", "All bot features for {name}: AI, catalog, exam mode and group tests."),
    "paid": ("🎉 <b>Toʻlov qabul qilindi!</b>\nObunangiz <b>{d}</b> gacha faol. Rahmat! 💎", "🎉 <b>Оплата получена!</b>\nПодписка активна до <b>{d}</b>. Спасибо! 💎", "🎉 <b>Payment received!</b>\nYour subscription is active until <b>{d}</b>. Thank you! 💎"),
    "pay_stars": ("⭐ Telegram Stars", "⭐ Telegram Stars", "⭐ Telegram Stars"),
    "pay_card": ("💳 Click / Payme", "💳 Click / Payme", "💳 Click / Payme"),

    # ---------- guruh ----------
    "g_lobby": (
        "🎯 <b>{title}</b>\n📊 {n} ta savol · ⏱ har biriga {s} soniya\n\n"
        "Hamma qatnasha oladi — savollarga javob bering, oxirida reyting chiqadi 🏆\n"
        "Testni boshlagan: {who}",
        "🎯 <b>{title}</b>\n📊 вопросов: {n} · ⏱ по {s} сек\n\n"
        "Участвовать могут все — отвечайте на вопросы, в конце будет рейтинг 🏆\n"
        "Запустил: {who}",
        "🎯 <b>{title}</b>\n📊 {n} questions · ⏱ {s} sec each\n\n"
        "Everyone can join — answer the questions, a leaderboard comes at the end 🏆\n"
        "Started by: {who}",
    ),
    "g_start_n": ("▶️ {n} ta savol", "▶️ {n} вопросов", "▶️ {n} questions"),
    "g_start_all": ("▶️ Hammasi ({n})", "▶️ Все ({n})", "▶️ All ({n})"),
    "g_only_starter": ("Buni faqat testni boshlagan odam boshqaradi.", "Управлять может только тот, кто запустил тест.", "Only the person who started the test can do this."),
    "g_usage": ("👥 Guruhda test: <code>/quiz ID</code> (ID test kartochkasida yozilgan).", "👥 Тест в группе: <code>/quiz ID</code> (ID указан в карточке теста).", "👥 Group test: <code>/quiz ID</code> (the ID is on the test card)."),
    "g_running": ("Bu guruhda test allaqachon ketyapti. Toʻxtatish: /stop", "В этой группе уже идёт тест. Остановить: /stop", "A test is already running in this group. To stop: /stop"),
    "g_go": ("🚀 Boshladik! Birinchi savol…", "🚀 Начали! Первый вопрос…", "🚀 Here we go! First question…"),
    "g_board": ("🏆 <b>{title}</b> — natijalar\n\n{rows}\n\n👥 Qatnashchilar: {n}", "🏆 <b>{title}</b> — результаты\n\n{rows}\n\n👥 Участников: {n}", "🏆 <b>{title}</b> — results\n\n{rows}\n\n👥 Players: {n}"),
    "g_board_empty": ("🏁 Test tugadi, lekin hech kim javob bermadi 🙂", "🏁 Тест окончен, но никто не ответил 🙂", "🏁 The test is over, but nobody answered 🙂"),
    "g_row": ("{medal} {name} — <b>{c}</b>/{t} ({p}%)", "{medal} {name} — <b>{c}</b>/{t} ({p}%)", "{medal} {name} — <b>{c}</b>/{t} ({p}%)"),
    "g_stopped": ("⛔ Test toʻxtatildi.", "⛔ Тест остановлен.", "⛔ The test was stopped."),
    "g_play_private": ("Bu tugma guruh uchun. Testni guruhda boshlash uchun botni guruhga qoʻshing.", "Эта кнопка для групп. Добавьте бота в группу, чтобы начать тест там.", "This button is for groups. Add the bot to a group to start the test there."),

    # ---------- statistika ----------
    "stats": (
        "📊 <b>{title}</b> — statistika\n\n▶️ Ishlangan: {plays} marta\n👥 Yechganlar: {players} kishi\n"
        "✅ Oʻrtacha natija: {avg}%\n\n<b>Eng yaxshilar</b>\n{rows}",
        "📊 <b>{title}</b> — статистика\n\n▶️ Решали: {plays} раз\n👥 Участников: {players}\n"
        "✅ Средний результат: {avg}%\n\n<b>Лучшие</b>\n{rows}",
        "📊 <b>{title}</b> — statistics\n\n▶️ Played: {plays} times\n👥 Players: {players}\n"
        "✅ Average score: {avg}%\n\n<b>Top players</b>\n{rows}",
    ),
    "stats_empty": ("Hali hech kim yechmagan.", "Пока никто не решал.", "Nobody has taken it yet."),
}


def t(lang: str, key: str, **kw) -> str:
    variants = S.get(key)
    if variants is None:
        return key
    i = LANGS.index(lang) if lang in LANGS else 0
    text = variants[i] or variants[0]
    return text.format(**kw) if kw else text


def all_langs(key: str) -> set:
    return set(S.get(key, ()))


def detect(code: str | None) -> str:
    code = (code or "").lower()
    if code.startswith(("ru", "uk", "be", "kk")):
        return "ru"
    if code.startswith("en"):
        return "en"
    return "uz"
