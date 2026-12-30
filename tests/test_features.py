"""Tarjimalar, formulalar, toʻlov va oflayn test."""
import re
import string

from bot.i18n import LANGS, S, t
from bot.quiz import latex
from bot.quiz.offline import build_html
from bot.services import payments


def test_every_text_has_three_languages_with_same_placeholders():
    fmt = string.Formatter()
    for key, variants in S.items():
        assert len(variants) == len(LANGS), key
        names = [sorted({f for _, f, _, _ in fmt.parse(v) if f}) for v in variants]
        assert names[0] == names[1] == names[2], key


def test_t_falls_back_and_formats():
    assert "Ali" in t("ru", "welcome", name="Ali")
    assert t("xx", "btn_help") == t("uz", "btn_help")


def test_latex_to_unicode():
    assert latex.plain(r"$x^2 + \frac{1}{2}$") == "x² + 1/2"
    assert latex.plain(r"$\sqrt{x} \leq \alpha_1$") == "√x ≤ α₁"
    assert latex.plain("formulasiz") == "formulasiz"


def test_payload_roundtrip_and_amounts():
    plan = payments.PLANS["m"]
    p = payments.payload(plan, "XTR", 42)
    assert payments.parse_payload(p) == (plan, "XTR", 42)
    assert payments.parse_payload("sub:zz:XTR:1") is None
    assert payments.amount(plan, "UZS") == plan.uzs * 100


def test_offline_html_contains_only_answered():
    html = build_html("T<1>", [{"q": "A?", "o": ["x", "y"], "a": 1}, {"q": "B?", "o": ["x", "y"], "a": -1}]).decode()
    assert "T&lt;1&gt;" in html and '"A?"' in html and '"B?"' not in html
    assert not re.search(r"</script>.*</script>", html.split("<script>")[1], re.S)
