import random

from bot.quiz.bank import get_bank
from bot.quiz.engine import POLL_OPTION_LIMIT, POLL_QUESTION_LIMIT, build_poll_texts, shuffle_options


def test_bank_loaded():
    bank = get_bank()
    assert len(bank) == 450
    assert len(bank.topics) == 11
    assert sum(bank.topic_count(t) for t in bank.topics) == 450


def test_every_question_is_valid():
    for q in get_bank().questions:
        assert len(q.options) == 4, q.id
        assert len(set(q.options)) == 4, q.id
        assert 0 <= q.answer < 4, q.id
        assert q.level in (1, 2, 3), q.id
        assert all(0 < len(o) <= POLL_OPTION_LIMIT for o in q.options), q.id


def test_no_broken_text_left():
    """PDF'dan chiqqan buzuqliklar qolmagan boʻlishi kerak."""
    for q in get_bank().questions:
        for s in (q.text, *q.options):
            assert "‘" not in s and "’" not in s, (q.id, s)  # oʻ/gʻ U+02BB bilan yozilgan
            assert " −1 −1" not in s and " c c" not in s, (q.id, s)


def test_poll_texts_fit_telegram_limits():
    bank = get_bank()
    for q in bank.questions:
        pre, poll_q = build_poll_texts(q, 450, 450)
        assert len(poll_q) <= POLL_QUESTION_LIMIT + 50  # HTML ekranlash biroz uzaytirishi mumkin
        if pre:
            assert q.text.split()[0] in pre


def test_shuffle_keeps_correct_answer():
    rng = random.Random(1)
    for q in get_bank().questions:
        options, correct = shuffle_options(q, rng)
        assert sorted(options) == sorted(q.options)
        assert options[correct] == q.options[q.answer]


def test_known_answers():
    bank = get_bank()
    right = lambda qid: bank.get(qid).options[bank.get(qid).answer]  # noqa: E731
    assert right(1) == "{1,3,5,7}"
    assert right(3) == "Sinf eshigini yoping."
    assert right(243) == "108"  # 5 ga boʻlinadigan toʻrt xonali sonlar
    assert right(423) == "5/36"
    assert right(450) == "222"


def test_kompyuter_subject_is_second_and_consistent():
    from bot.quiz.bank import get_catalog

    cat = get_catalog()
    assert [b.slug for b in cat.banks] == ["diskret", "kompyuter"] and cat.multi
    bank = cat.bank("kompyuter")
    assert len(bank) == 450 and len(bank.topics) == 15
    assert all(0 <= q.answer < len(q.options) and q.explanation for q in bank.questions)
    q = cat.question(10001)
    assert q.options[q.answer] == "hisoblashlarni bajaradi"
    assert len(bank.ids(min_level=3)) == 150
