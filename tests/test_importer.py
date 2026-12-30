"""Turli formatdagi testlarni oʻqish."""
import io

from bot.quiz.importer import parse_text, read_docx, to_text


def answers(res):
    return [(q.q, q.options, q.answer) for q in res.questions]


def test_numbered_with_star_marks():
    r = parse_text("1. 2+2=?\nA) 3\n*B) 4\nC) 5\nD) 6\n\n2) Poytaxt?\na) Buxoro\nb) Toshkent*\nc) Xiva\n")
    assert answers(r) == [("2+2=?", ["3", "4", "5", "6"], 1), ("Poytaxt?", ["Buxoro", "Toshkent", "Xiva"], 1)]


def test_plus_hash_and_cyrillic_letters():
    r = parse_text("1. Suv formulasi?\nА) CO2\n+В) H2O\nС) O2\n2. Savol ikki\nA) bir\nB) ikki\n#C) uch\n")
    assert [q.answer for q in r.questions] == [1, 2]


def test_answer_line_and_unmarked():
    r = parse_text("1. Savol bir\nA) x\nB) y\nJavob: B\n2. Savol ikki\nA) p\nB) q\n")
    assert [q.answer for q in r.questions] == [1, -1]
    assert r.unanswered == 1


def test_answer_key_at_the_end():
    r = parse_text("1. A?\nA) a\nB) b\n2. B?\nA) a\nB) b\n3. C?\nA) a\nB) b\n\nJavoblar: 1-B 2-A 3-B")
    assert [q.answer for q in r.questions] == [1, 0, 1]


def test_hemis_format():
    t = "Savol bir?\n====\n#togri\n====\nxato\n====\nxato2\n++++\nSavol ikki?\n====\nnoto\n====\n#ha\n++++\n"
    r = parse_text(t)
    assert answers(r) == [("Savol bir?", ["togri", "xato", "xato2"], 0), ("Savol ikki?", ["noto", "ha"], 1)]


def test_question_mark_format():
    r = parse_text("? Eng katta sayyora\n- Mars\n+ Yupiter\n- Yer\n? Eng kichik son\n+ 1\n- 5\n")
    assert answers(r) == [("Eng katta sayyora", ["Mars", "Yupiter", "Yer"], 1), ("Eng kichik son", ["1", "5"], 0)]


def test_blank_separated_blocks():
    r = parse_text("Qaysi son juft?\n3\n*4\n5\n\nQaysi rang?\n+Qizil\nOt\nStol\n")
    assert answers(r) == [("Qaysi son juft?", ["3", "4", "5"], 1), ("Qaysi rang?", ["Qizil", "Ot", "Stol"], 0)]


def test_inline_options_and_multiline_question():
    r = parse_text("1. Uzun savol matni\nikkinchi qatori? A) bir B) *ikki C) uch\n2. Keyingi A) x *B) y")
    assert answers(r) == [("Uzun savol matni ikkinchi qatori?", ["bir", "ikki", "uch"], 1), ("Keyingi", ["x", "y"], 1)]


def test_two_marks_is_ambiguous_and_short_block_skipped():
    r = parse_text("1. S?\n*A) a\n*B) b\n2. Bitta variantli?\nA) faqat\n")
    assert r.ambiguous == 1 and r.questions[0].answer == -1 and r.skipped == 1


def test_option_continuation_line():
    r = parse_text("1. S?\nA) birinchi variant\ndavomi bor\n*B) ikkinchi\n")
    assert r.questions[0].options == ["birinchi variant davomi bor", "ikkinchi"]


def test_roundtrip_to_text():
    qs = [{"q": "S?", "o": ["a", "b"], "a": 1}]
    assert answers(parse_text(to_text(qs))) == [("S?", ["a", "b"], 1)]


def test_docx_bold_answer_and_table():
    import docx

    d = docx.Document()
    d.add_paragraph("1. Qaysi biri metal?")
    d.add_paragraph("A) Yogʻoch")
    d.add_paragraph().add_run("B) Temir").bold = True
    d.add_paragraph("C) Shisha")
    t = d.add_table(rows=1, cols=4)
    for cell, txt in zip(t.rows[0].cells, ["2. 3*3=?", "A) 6", "*B) 9", "C) 12"]):
        cell.text = txt
    buf = io.BytesIO()
    d.save(buf)
    r = parse_text(read_docx(buf.getvalue()))
    assert answers(r) == [("Qaysi biri metal?", ["Yogʻoch", "Temir", "Shisha"], 1), ("3*3=?", ["6", "9", "12"], 1)]
