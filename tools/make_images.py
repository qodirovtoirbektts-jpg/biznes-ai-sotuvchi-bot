"""«AI QUIZ BOT» rasmlarini yasaydi: assets/banner.png (start xabari) va assets/avatar.png (bot surati).

    python tools/make_images.py
"""
import os
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
FONTS = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"

TOP = (18, 22, 58)
BOTTOM = (76, 29, 149)
GOLD = (251, 191, 36)
WHITE = (255, 255, 255)


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    for candidate in (name, "arialbd.ttf", "arial.ttf"):
        path = FONTS / candidate
        if path.exists():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default(size)


def gradient(w: int, h: int) -> Image.Image:
    img = Image.new("RGB", (w, h))
    px = img.load()
    for y in range(h):
        for x in range(w):
            t = min(1.0, (y / h) * 0.75 + (x / w) * 0.35)
            px[x, y] = tuple(int(a + (b - a) * t) for a, b in zip(TOP, BOTTOM))
    return img


def glow(img: Image.Image, center, radius: int, color, alpha: int) -> None:
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    x, y = center
    d.ellipse((x - radius, y - radius, x + radius, y + radius), fill=(*color, alpha))
    layer = layer.filter(ImageFilter.GaussianBlur(radius // 2))
    img.alpha_composite(layer)


def scatter_marks(img: Image.Image, count: int, seed: int, keep_out) -> None:
    """Fon boʻylab xira «?» va «✓» belgilar."""
    rng = random.Random(seed)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    w, h = img.size
    placed = 0
    while placed < count:
        x, y = rng.randint(0, w), rng.randint(0, h)
        kx0, ky0, kx1, ky1 = keep_out
        if kx0 < x < kx1 and ky0 < y < ky1:
            continue
        size = rng.randint(h // 18, h // 8)
        mark = rng.choice("?+×÷=√π∑")
        d.text((x, y), mark, font=font("arialbd.ttf", size), fill=(255, 255, 255, rng.randint(18, 45)), anchor="mm")
        placed += 1
    img.alpha_composite(layer)


def badge(d: ImageDraw.ImageDraw, center, r: int) -> None:
    """Oltin doira ichida savol belgisi — logotip."""
    x, y = center
    d.ellipse((x - r, y - r, x + r, y + r), fill=GOLD)
    d.ellipse((x - r + r // 9, y - r + r // 9, x + r - r // 9, y + r - r // 9), outline=TOP, width=max(3, r // 18))
    d.text((x, y + r // 20), "?", font=font("arialbd.ttf", int(r * 1.35)), fill=TOP, anchor="mm")


def check(d: ImageDraw.ImageDraw, x: int, y: int, s: int) -> None:
    d.rounded_rectangle((x, y, x + s, y + s), radius=s // 4, fill=(34, 197, 94))
    d.line([(x + s * 0.24, y + s * 0.52), (x + s * 0.43, y + s * 0.72), (x + s * 0.77, y + s * 0.3)],
           fill=WHITE, width=max(3, s // 8), joint="curve")


def banner() -> Image.Image:
    w, h = 1280, 720
    img = gradient(w, h).convert("RGBA")
    glow(img, (220, 160), 260, (99, 102, 241), 110)
    glow(img, (1120, 620), 300, (236, 72, 153), 80)
    scatter_marks(img, 38, seed=7, keep_out=(140, 150, 1180, 590))
    d = ImageDraw.Draw(img)

    badge(d, (300, 330), 150)
    title = font("bahnschrift.ttf", 150)
    d.text((490, 260), "AI QUIZ", font=title, fill=WHITE, anchor="lm")
    d.text((490, 410), "BOT", font=title, fill=GOLD, anchor="lm")

    sub = font("arialbd.ttf", 40)
    d.text((560, 600), "Testlar  •  Bilim  •  Natija", font=sub, fill=(226, 232, 240), anchor="mm")
    for i, (x, y) in enumerate([(990, 420), (1040, 490), (990, 560)]):
        check(d, x, y - 24, 48)
        d.rounded_rectangle((x + 64, y - 10, x + 64 + (130 - i * 25), y + 10), radius=10, fill=(255, 255, 255, 200))
    return img.convert("RGB")


def avatar() -> Image.Image:
    s = 640
    img = gradient(s, s).convert("RGBA")
    glow(img, (s // 2, s // 2 - 40), 230, (99, 102, 241), 120)
    scatter_marks(img, 14, seed=3, keep_out=(90, 70, 550, 590))
    d = ImageDraw.Draw(img)
    badge(d, (s // 2, 235), 140)
    d.text((s // 2, 465), "AI QUIZ", font=font("bahnschrift.ttf", 124), fill=WHITE, anchor="mm")
    d.rounded_rectangle((s // 2 - 120, 540, s // 2 + 120, 552), radius=6, fill=GOLD)
    return img.convert("RGB")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    banner().save(OUT / "banner.jpg", quality=90, optimize=True)
    avatar().save(OUT / "avatar.jpg", quality=92, optimize=True)
    print("tayyor:", OUT / "banner.jpg", OUT / "avatar.jpg")
