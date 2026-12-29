"""Generate transparent PNG stickers with PIL. All artwork is drawn here,
nothing copied from CapCut or anywhere else."""
from __future__ import annotations
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
OUT = Path(__file__).resolve().parent.parent / "stickers"


def _canvas(w=512, h=512):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img)


def _font(size):
    return ImageFont.truetype(FONT, size)


def heart(color=(255, 45, 85, 255)):
    img, d = _canvas()
    d.ellipse([86, 110, 256, 280], fill=color)
    d.ellipse([256, 110, 426, 280], fill=color)
    d.polygon([(96, 215), (416, 215), (256, 440)], fill=color)
    d.ellipse([140, 150, 205, 205], fill=(255, 255, 255, 90))
    return img


def star(color=(255, 190, 0, 255), points=5):
    img, d = _canvas()
    cx, cy, r1, r2 = 256, 256, 210, 88
    pts = []
    for i in range(points * 2):
        r = r1 if i % 2 == 0 else r2
        a = math.pi * i / points - math.pi / 2
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    d.polygon(pts, fill=color, outline=(200, 130, 0, 255), width=6)
    return img


def sparkle(color=(255, 220, 80, 255)):
    img, d = _canvas()
    for cx, cy, r in [(256, 256, 200), (110, 120, 70), (410, 400, 60)]:
        pts = [(cx, cy - r), (cx + r * 0.22, cy - r * 0.22), (cx + r, cy),
               (cx + r * 0.22, cy + r * 0.22), (cx, cy + r),
               (cx - r * 0.22, cy + r * 0.22), (cx - r, cy),
               (cx - r * 0.22, cy - r * 0.22)]
        d.polygon(pts, fill=color)
    return img


def arrow(color=(0, 200, 120, 255)):
    img, d = _canvas()
    d.polygon([(110, 200), (310, 200), (310, 120), (440, 256),
               (310, 392), (310, 312), (110, 312)], fill=color,
              outline=(0, 140, 85, 255), width=6)
    return img


def button(text, bg, fg=(255, 255, 255, 255)):
    img, d = _canvas(640, 220)
    d.rounded_rectangle([10, 30, 630, 190], radius=80, fill=bg)
    f = _font(72)
    tw = d.textlength(text, font=f)
    d.text(((640 - tw) / 2, 68), text, font=f, fill=fg)
    return img


def badge(text, bg=(255, 45, 85, 255)):
    img, d = _canvas(640, 260)
    d.rounded_rectangle([10, 40, 630, 220], radius=36, fill=bg,
                        outline=(255, 255, 255, 255), width=8)
    f = _font(84)
    tw = d.textlength(text, font=f)
    d.text(((640 - tw) / 2, 82), text, font=f, fill=(255, 255, 255, 255))
    return img


def music_note(color=(120, 80, 255, 255)):
    img, d = _canvas()
    d.ellipse([120, 340, 270, 450], fill=color)
    d.ellipse([320, 300, 470, 410], fill=color)
    d.rectangle([245, 110, 275, 380], fill=color)
    d.rectangle([445, 80, 475, 340], fill=color)
    d.polygon([(245, 110), (475, 80), (475, 170), (245, 200)], fill=color)
    return img


def crown(color=(255, 190, 0, 255)):
    img, d = _canvas()
    d.polygon([(70, 400), (90, 170), (190, 300), (256, 130),
               (322, 300), (422, 170), (442, 400)], fill=color,
              outline=(200, 130, 0, 255), width=6)
    d.rectangle([70, 400, 442, 445], fill=(230, 160, 0, 255))
    for cx in (150, 256, 362):
        d.ellipse([cx - 26, 320, cx + 26, 372], fill=(255, 45, 85, 255))
    return img


STICKERS = {
    "heart": lambda: heart(),
    "heart_pink": lambda: heart((255, 120, 180, 255)),
    "star": lambda: star(),
    "sparkle": lambda: sparkle(),
    "arrow": lambda: arrow(),
    "follow_button": lambda: button("FOLLOW +", (255, 45, 85, 255)),
    "like_button": lambda: button("LIKE", (30, 140, 255, 255)),
    "share_button": lambda: button("SHARE", (0, 190, 110, 255)),
    "new_look_badge": lambda: badge("NEW LOOK"),
    "trending_badge": lambda: badge("TRENDING", (255, 140, 0, 255)),
    "music_note": lambda: music_note(),
    "crown": lambda: crown(),
}


def build_all(out_dir: Path = OUT) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, fn in STICKERS.items():
        p = out_dir / f"{name}.png"
        fn().save(p)
        paths.append(p)
    return paths


if __name__ == "__main__":
    for p in build_all():
        print(p)
