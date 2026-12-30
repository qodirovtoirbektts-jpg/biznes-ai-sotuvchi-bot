"""Matematik formulalar ($...$, \\(...\\)): savol uchun rasm, variantlar uchun oddiy belgilar.

Telegram quiz matnida formula chiqmaydi, shuning uchun:
- savol matnidagi formula chiroyli rasm qilib (matplotlib mathtext) savoldan oldin yuboriladi;
- variantlar va savol matnidagi formulalar Unicode'ga oʻgiriladi (x², √x, ∫, ≤ ...).
"""
import io
import re
from functools import lru_cache
from typing import Optional

_INLINE = re.compile(r"\$\$(.+?)\$\$|\$(.+?)\$|\\\((.+?)\\\)|\\\[(.+?)\\\]", re.S)

_SYMBOLS = {
    r"\int": "∫", r"\iint": "∬", r"\oint": "∮", r"\sum": "∑", r"\prod": "∏", r"\infty": "∞",
    r"\leq": "≤", r"\le": "≤", r"\geq": "≥", r"\ge": "≥", r"\neq": "≠", r"\ne": "≠", r"\approx": "≈",
    r"\cdot": "·", r"\times": "×", r"\div": "÷", r"\pm": "±", r"\mp": "∓", r"\to": "→",
    r"\rightarrow": "→", r"\Rightarrow": "⇒", r"\Leftrightarrow": "⇔", r"\leftrightarrow": "↔",
    r"\in": "∈", r"\notin": "∉", r"\subset": "⊂", r"\subseteq": "⊆", r"\supset": "⊃", r"\cup": "∪",
    r"\cap": "∩", r"\emptyset": "∅", r"\varnothing": "∅", r"\forall": "∀", r"\exists": "∃",
    r"\neg": "¬", r"\lnot": "¬", r"\land": "∧", r"\wedge": "∧", r"\lor": "∨", r"\vee": "∨",
    r"\oplus": "⊕", r"\equiv": "≡", r"\partial": "∂", r"\nabla": "∇", r"\angle": "∠", r"\perp": "⊥",
    r"\parallel": "∥", r"\degree": "°", r"\circ": "°",
    r"\alpha": "α", r"\beta": "β", r"\gamma": "γ", r"\delta": "δ", r"\Delta": "Δ", r"\epsilon": "ε",
    r"\varepsilon": "ε", r"\theta": "θ", r"\lambda": "λ", r"\mu": "μ", r"\pi": "π", r"\rho": "ρ",
    r"\sigma": "σ", r"\Sigma": "Σ", r"\tau": "τ", r"\phi": "φ", r"\varphi": "φ", r"\omega": "ω",
    r"\Omega": "Ω", r"\ln": "ln", r"\log": "log", r"\sin": "sin", r"\cos": "cos", r"\tan": "tan",
    r"\tg": "tg", r"\ctg": "ctg", r"\lim": "lim", r"\max": "max", r"\min": "min",
    r"\left": "", r"\right": "", r"\,": " ", r"\;": " ", r"\!": "", r"\quad": " ",
}
_SUP = str.maketrans("0123456789+-=()nxyi", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁿˣʸⁱ")
_SUB = str.maketrans("0123456789+-=()aeoxijkn", "₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ₐₑₒₓᵢⱼₖₙ")


def has_formula(text: str) -> bool:
    return bool(_INLINE.search(text or ""))


def _unbrace(s: str) -> str:
    return s[1:-1] if s.startswith("{") and s.endswith("}") else s


def to_unicode(expr: str) -> str:
    """LaTeX ifodani oddiy matnga yaqinlashtiradi (variantlar uchun)."""
    s = expr
    for _ in range(3):
        s = re.sub(r"\\[dt]?frac\s*\{([^{}]*)\}\s*\{([^{}]*)\}", r"(\1)/(\2)", s)
        s = re.sub(r"\\sqrt\s*\[([^\]]*)\]\s*\{([^{}]*)\}", lambda m: f"{m.group(1).translate(_SUP)}√({m.group(2)})", s)
        s = re.sub(r"\\sqrt\s*\{([^{}]*)\}", r"√(\1)", s)
    s = re.sub(r"\(([A-Za-z0-9])\)/\(([A-Za-z0-9])\)", r"\1/\2", s)
    s = re.sub(r"√\(([A-Za-z0-9])\)", r"√\1", s)
    for k in sorted(_SYMBOLS, key=len, reverse=True):
        s = s.replace(k, _SYMBOLS[k])

    def sup(m):
        body = _unbrace(m.group(1))
        conv = body.translate(_SUP)
        return conv if all(c not in body for c in "abcdfghjklmopqrstuvwz") else "^(" + body + ")"

    def sub(m):
        body = _unbrace(m.group(1))
        conv = body.translate(_SUB)
        return conv if all(c not in body for c in "bcdfghlmpqrstuvwyz") else "_(" + body + ")"

    s = re.sub(r"\^(\{[^{}]*\}|.)", sup, s)
    s = re.sub(r"_(\{[^{}]*\}|.)", sub, s)
    s = s.replace("{", "").replace("}", "").replace("\\", "")
    return re.sub(r"\s+", " ", s).strip()


def plain(text: str) -> str:
    """Matndagi barcha formulalarni Unicode'ga oʻgiradi."""
    return _INLINE.sub(lambda m: to_unicode(next(g for g in m.groups() if g)), text or "")


def _one(expr: str) -> Optional[bytes]:
    from matplotlib import mathtext
    from matplotlib.font_manager import FontProperties

    buf = io.BytesIO()
    mathtext.math_to_image(f"${expr.strip()}$", buf, prop=FontProperties(size=22), dpi=200, format="png",
                           color="#111827")
    return buf.getvalue()


@lru_cache(maxsize=256)
def render(text: str) -> Optional[bytes]:
    """Savoldagi formulalarni (koʻpi bilan 4 ta) bitta oq fonli PNG rasmga chizadi. Imkon boʻlmasa — None."""
    formulas = [next(g for g in m.groups() if g) for m in _INLINE.finditer(text or "")]
    if not formulas:
        return None
    try:
        import matplotlib

        matplotlib.use("Agg")
        from PIL import Image
    except Exception:
        return None
    parts = []
    for f in formulas[:4]:
        try:
            parts.append(Image.open(io.BytesIO(_one(f))).convert("RGBA"))
        except Exception:
            continue
    if not parts:
        return None
    pad, gap = 36, 28
    width = max(p.width for p in parts) + 2 * pad
    height = sum(p.height for p in parts) + gap * (len(parts) - 1) + 2 * pad
    canvas = Image.new("RGB", (max(width, 360), height), "white")
    y = pad
    for p in parts:
        canvas.paste(p, (pad, y), p)
        y += p.height + gap
    out = io.BytesIO()
    canvas.save(out, format="PNG", optimize=True)
    return out.getvalue()
