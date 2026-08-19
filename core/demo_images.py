"""Generates flat-illustration product photos for the demo catalogue."""
from __future__ import annotations

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 900, 675
FONT_CANDIDATES = [
    "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/System/Library/Fonts/SFNSRounded.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]

PALETTES = {
    "burger": ((255, 236, 214), (255, 205, 150)),
    "pizza": ((255, 232, 222), (255, 190, 168)),
    "drink": ((219, 241, 255), (168, 214, 255)),
    "dessert": ((255, 231, 244), (255, 196, 224)),
    "set": ((232, 240, 255), (196, 210, 255)),
    "salad": ((230, 250, 228), (182, 232, 178)),
}


def _font(size: int):
    for path in FONT_CANDIDATES:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    return ImageFont.load_default()


def _backdrop(kind: str) -> Image.Image:
    top, bottom = PALETTES.get(kind, PALETTES["set"])
    base = Image.new("RGB", (W, H), top)
    draw = ImageDraw.Draw(base)
    for y in range(H):
        t = y / H
        draw.line(
            [(0, y), (W, y)],
            fill=tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)),
        )
    blob = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(blob)
    rnd = random.Random(hash(kind) & 0xFFFF)
    for _ in range(5):
        r = rnd.randint(90, 190)
        cx, cy = rnd.randint(0, W), rnd.randint(0, H)
        bd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 255, 255, 42))
    blob = blob.filter(ImageFilter.GaussianBlur(28))
    base.paste(blob, (0, 0), blob)
    return base


def _shadow(draw: ImageDraw.ImageDraw, cx: int, cy: int, rx: int = 210, ry: int = 34):
    draw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=(0, 0, 0, 26))


def _burger(img: Image.Image):
    d = ImageDraw.Draw(img, "RGBA")
    cx, cy = W // 2, H // 2 - 10
    _shadow(d, cx, cy + 165)
    d.pieslice([cx - 200, cy - 175, cx + 200, cy + 55], 180, 360, fill=(226, 160, 78))
    d.rectangle([cx - 200, cy - 62, cx + 200, cy - 48], fill=(226, 160, 78))
    rnd = random.Random(7)
    for _ in range(9):
        sx = rnd.randint(cx - 150, cx + 150)
        sy = rnd.randint(cy - 140, cy - 80)
        d.ellipse([sx, sy, sx + 9, sy + 6], fill=(255, 244, 222))
    d.rounded_rectangle([cx - 205, cy - 46, cx + 205, cy - 16], 14, fill=(126, 190, 96))
    for i in range(9):
        x = cx - 205 + i * 46
        d.ellipse([x, cy - 28, x + 52, cy + 4], fill=(140, 205, 108))
    d.rounded_rectangle([cx - 190, cy - 18, cx + 190, cy + 32], 16, fill=(255, 196, 62))
    d.polygon([(cx - 190, cy + 22), (cx - 150, cy + 56), (cx - 110, cy + 22)], fill=(255, 196, 62))
    d.polygon([(cx + 110, cy + 22), (cx + 150, cy + 56), (cx + 190, cy + 22)], fill=(255, 196, 62))
    d.rounded_rectangle([cx - 196, cy + 26, cx + 196, cy + 96], 22, fill=(122, 74, 44))
    d.rounded_rectangle([cx - 200, cy + 92, cx + 200, cy + 160], 26, fill=(226, 160, 78))


def _pizza(img: Image.Image):
    d = ImageDraw.Draw(img, "RGBA")
    cx, cy, r = W // 2, H // 2, 235
    _shadow(d, cx, cy + r - 24, rx=r - 40, ry=26)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(233, 176, 96))
    d.ellipse([cx - r + 30, cy - r + 30, cx + r - 30, cy + r - 30], fill=(226, 92, 62))
    d.ellipse([cx - r + 42, cy - r + 42, cx + r - 42, cy + r - 42], fill=(255, 233, 176))
    rnd = random.Random(11)
    spots = [(0, 0)] + [(i, 1) for i in range(5)] + [(i, 2) for i in range(7)]
    for i, ring in spots:
        count = {0: 1, 1: 5, 2: 7}[ring]
        ang = math.tau * i / count + rnd.uniform(-0.18, 0.18) + ring * 0.4
        dist = [0, r * 0.40, r * 0.72][ring] + rnd.uniform(-10, 10)
        px, py = cx + math.cos(ang) * dist, cy + math.sin(ang) * dist
        pr = rnd.randint(22, 28)
        d.ellipse([px - pr, py - pr, px + pr, py + pr], fill=(198, 58, 52))
        d.ellipse([px - pr + 6, py - pr + 5, px + pr - 10, py + pr - 11], fill=(222, 84, 74))
    for i in range(8):
        ang = math.tau * i / 8
        d.line([(cx, cy), (cx + math.cos(ang) * (r - 32), cy + math.sin(ang) * (r - 32))],
               fill=(255, 255, 255, 70), width=4)


def _drink(img: Image.Image):
    d = ImageDraw.Draw(img, "RGBA")
    cx, cy = W // 2, H // 2 + 20
    _shadow(d, cx, cy + 200, rx=130, ry=26)
    d.line([(cx + 40, cy - 250), (cx + 96, cy - 60)], fill=(255, 118, 140), width=20)
    d.polygon([(cx - 130, cy - 150), (cx + 130, cy - 150), (cx + 96, cy + 200), (cx - 96, cy + 200)],
              fill=(214, 58, 62))
    d.polygon([(cx - 130, cy - 150), (cx + 130, cy - 150), (cx + 118, cy - 30), (cx - 118, cy - 30)],
              fill=(238, 84, 88))
    d.rounded_rectangle([cx - 142, cy - 172, cx + 142, cy - 138], 14, fill=(248, 248, 250))
    for i in range(5):
        x = cx - 96 + i * 44
        d.rounded_rectangle([x, cy - 100, x + 16, cy + 150], 8, fill=(255, 255, 255, 46))


def _dessert(img: Image.Image):
    d = ImageDraw.Draw(img, "RGBA")
    cx, cy = W // 2, H // 2 + 40
    _shadow(d, cx, cy + 150, rx=190, ry=28)
    d.rounded_rectangle([cx - 175, cy + 60, cx + 175, cy + 140], 16, fill=(226, 190, 148))
    d.rounded_rectangle([cx - 175, cy + 10, cx + 175, cy + 66], 10, fill=(255, 246, 226))
    d.rounded_rectangle([cx - 175, cy - 36, cx + 175, cy + 16], 10, fill=(188, 122, 84))
    d.rounded_rectangle([cx - 175, cy - 86, cx + 175, cy - 30], 10, fill=(255, 246, 226))
    d.rounded_rectangle([cx - 182, cy - 132, cx + 182, cy - 76], 18, fill=(255, 122, 158))
    for i in range(7):
        x = cx - 150 + i * 50
        d.ellipse([x, cy - 104, x + 34, cy - 62], fill=(255, 150, 180))
    d.ellipse([cx - 26, cy - 186, cx + 26, cy - 134], fill=(214, 52, 74))
    d.rounded_rectangle([cx - 4, cy - 224, cx + 6, cy - 176], 4, fill=(110, 158, 92))


def _set(img: Image.Image):
    d = ImageDraw.Draw(img, "RGBA")
    cx, cy = W // 2, H // 2 + 20
    _shadow(d, cx, cy + 175, rx=230, ry=30)
    d.polygon([(cx - 230, cy - 20), (cx + 230, cy - 20), (cx + 200, cy + 170), (cx - 200, cy + 170)],
              fill=(196, 142, 96))
    d.polygon([(cx - 240, cy - 60), (cx + 240, cy - 60), (cx + 230, cy - 12), (cx - 230, cy - 12)],
              fill=(224, 172, 122))
    d.rounded_rectangle([cx - 150, cy - 150, cx - 30, cy - 56], 16, fill=(238, 84, 88))
    d.rounded_rectangle([cx + 20, cy - 168, cx + 150, cy - 56], 16, fill=(255, 196, 62))
    d.ellipse([cx - 30, cy - 130, cx + 40, cy - 60], fill=(226, 92, 62))
    d.line([(cx - 230, cy + 70), (cx + 228, cy + 70)], fill=(255, 255, 255, 60), width=6)


DRAWERS = {"burger": _burger, "pizza": _pizza, "drink": _drink,
           "dessert": _dessert, "set": _set, "salad": _pizza}


def render(kind: str, title: str, subtitle: str, out_path: Path) -> Path:
    img = _backdrop(kind)
    DRAWERS.get(kind, _set)(img)

    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle([0, H - 138, W, H], fill=(22, 24, 32, 210))

    title_font, sub_font = _font(48), _font(26)
    text = title if len(title) <= 26 else title[:25] + "…"
    d.text((46, H - 108), text, font=title_font, fill=(255, 255, 255))
    d.text((46, H - 50), subtitle, font=sub_font, fill=(180, 196, 220))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "JPEG", quality=88, optimize=True)
    return out_path
