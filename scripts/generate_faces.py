#!/usr/bin/env python3
from pathlib import Path
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "build" / "faces"
OUT.mkdir(parents=True, exist_ok=True)
SIZE = 512


def base_img():
    return Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))


def draw_eyes(d, style="normal", color=(24, 24, 30, 255)):
    lx, rx, y = 165, 347, 210
    if style == "blink":
        d.line([(lx - 32, y), (lx + 32, y)], fill=color, width=14)
        d.line([(rx - 32, y), (rx + 32, y)], fill=color, width=14)
    elif style == "happy":
        d.arc([lx - 34, y - 26, lx + 34, y + 34], 180, 360, fill=color, width=14)
        d.arc([rx - 34, y - 26, rx + 34, y + 34], 180, 360, fill=color, width=14)
    elif style == "wide":
        for x in (lx, rx):
            d.ellipse([x - 42, y - 48, x + 42, y + 48], fill=(255, 255, 255, 255), outline=color, width=10)
            d.ellipse([x - 16, y - 16, x + 16, y + 16], fill=color)
            d.ellipse([x - 24, y - 28, x - 10, y - 14], fill=(255, 255, 255, 255))
    elif style == "dizzy":
        for x in (lx, rx):
            d.line([(x - 28, y - 28), (x + 28, y + 28)], fill=color, width=14)
            d.line([(x + 28, y - 28), (x - 28, y + 28)], fill=color, width=14)
    else:
        for x in (lx, rx):
            d.ellipse([x - 30, y - 40, x + 30, y + 40], fill=color)
            d.ellipse([x - 12, y - 26, x + 6, y - 6], fill=(255, 255, 255, 255))
            d.ellipse([x + 6, y + 8, x + 16, y + 18], fill=(255, 255, 255, 200))


def draw_brows(d, tilt=0, color=(24, 24, 30, 255)):
    lx, rx, y = 165, 347, 145
    d.line([(lx - 38, y + tilt), (lx + 38, y - tilt)], fill=color, width=13)
    d.line([(rx - 38, y - tilt), (rx + 38, y + tilt)], fill=color, width=13)


def draw_blush(d):
    d.ellipse([75, 245, 145, 285], fill=(255, 110, 130, 145))
    d.ellipse([367, 245, 437, 285], fill=(255, 110, 130, 145))


def draw_mouth(d, style="smile", color=(30, 20, 24, 255)):
    cx, y = 256, 330
    if style == "smile":
        d.arc([cx - 58, y - 35, cx + 58, y + 35], 10, 170, fill=color, width=14)
    elif style == "smirk":
        d.arc([cx - 40, y - 25, cx + 70, y + 35], 15, 140, fill=color, width=14)
    elif style == "open_laugh":
        d.chord([cx - 66, y - 40, cx + 66, y + 58], 0, 180, fill=(210, 60, 75, 255), outline=color, width=12)
        d.rectangle([cx - 48, y - 4, cx + 48, y + 14], fill=(255, 255, 255, 255))
    elif style == "shock":
        d.ellipse([cx - 44, y - 40, cx + 44, y + 52], fill=(200, 50, 65, 255), outline=color, width=12)
    elif style == "sad":
        d.arc([cx - 52, y + 5, cx + 52, y + 70], 195, 345, fill=color, width=14)
    elif style == "wavy":
        pts = [(cx - 55, y + 6), (cx - 28, y - 10), (cx, y + 8), (cx + 28, y - 10), (cx + 55, y + 6)]
        d.line(pts, fill=color, width=13)
    elif style == "scream":
        d.rounded_rectangle([cx - 58, y - 46, cx + 58, y + 60], radius=24, fill=(195, 40, 55, 255), outline=color, width=12)
        d.rectangle([cx - 44, y - 36, cx + 44, y - 14], fill=(255, 255, 255, 255))


EXPRESSIONS = {
    "smile": ("normal", 0, "smile", False, False),
    "proud": ("happy", -6, "smile", False, False),
    "smirk": ("normal", 8, "smirk", False, False),
    "blush": ("normal", -10, "wavy", True, False),
    "confused": ("normal", 14, "wavy", False, False),
    "nervous": ("wide", -12, "wavy", False, False),
    "sad": ("normal", -18, "sad", False, False),
    "cry": ("happy", -20, "sad", True, True),
    "laugh": ("happy", -6, "open_laugh", True, False),
    "shock": ("wide", -14, "shock", False, False),
    "panic": ("wide", -22, "scream", True, False),
    "terror": ("wide", -24, "scream", False, False),
    "scream": ("wide", -20, "scream", False, False),
    "dizzy": ("dizzy", 0, "wavy", False, False),
    "blink": ("blink", 0, "smile", False, False),
}


def main():
    for name, (eyes, brow, mouth, blush, tears) in EXPRESSIONS.items():
        img = base_img()
        d = ImageDraw.Draw(img)
        if blush:
            draw_blush(d)
        draw_eyes(d, eyes)
        draw_brows(d, brow)
        draw_mouth(d, mouth)
        if tears:
            d.ellipse([138, 240, 168, 295], fill=(95, 195, 255, 230))
            d.ellipse([344, 240, 374, 295], fill=(95, 195, 255, 230))
        img.save(OUT / f"{name}.png")
    print(f"Generated {len(EXPRESSIONS)} face decals in {OUT}")


if __name__ == "__main__":
    main()
