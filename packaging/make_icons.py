"""Regenerate the application icons from code.

Run from the repository root:  python packaging/make_icons.py
Requires Pillow. Outputs the PNG used at run time and the .ico/.icns files
used by the installers.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
SIZE = 1024
BACKGROUND_TOP = (24, 94, 110)
BACKGROUND_BOTTOM = (14, 52, 78)
PAPER = (250, 250, 246)
INK = (150, 168, 176)
RIBBON = (240, 168, 48)


def draw_icon() -> Image.Image:
    gradient = Image.new("RGB", (SIZE, SIZE))
    pixels = ImageDraw.Draw(gradient)
    for y in range(SIZE):
        mix = y / (SIZE - 1)
        colour = tuple(
            round(top + (bottom - top) * mix)
            for top, bottom in zip(BACKGROUND_TOP, BACKGROUND_BOTTOM, strict=True)
        )
        pixels.line([(0, y), (SIZE, y)], fill=colour)
    mask = Image.new("L", (SIZE, SIZE), 0)
    ImageDraw.Draw(mask).rounded_rectangle([40, 40, SIZE - 40, SIZE - 40], radius=210, fill=255)
    icon = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    icon.paste(gradient, (0, 0), mask)

    draw = ImageDraw.Draw(icon)
    left, top, right, bottom, fold = 290, 200, 734, 824, 130
    draw.polygon(
        [(left, top), (right - fold, top), (right, top + fold), (right, bottom), (left, bottom)],
        fill=PAPER,
    )
    draw.polygon(
        [(right - fold, top), (right, top + fold), (right - fold, top + fold)], fill=(205, 214, 216)
    )
    for row, width in enumerate((250, 320, 320, 200)):
        y = 440 + row * 78
        draw.rounded_rectangle([left + 62, y, left + 62 + width, y + 30], radius=15, fill=INK)
    # Bookmark ribbon: the "kept" reference.
    draw.polygon([(352, top), (452, top), (452, 400), (402, 352), (352, 400)], fill=RIBBON)
    return icon


def main() -> None:
    icon = draw_icon()
    (ROOT / "docs").mkdir(exist_ok=True)
    icon.resize((256, 256), Image.LANCZOS).save(ROOT / "src/refkeeper/assets/icon.png")
    icon.resize((256, 256), Image.LANCZOS).save(ROOT / "docs/logo.png")
    icon.save(ROOT / "packaging/icon.ico", sizes=[(s, s) for s in (16, 32, 48, 64, 128, 256)])
    icon.save(ROOT / "packaging/icon.icns")


if __name__ == "__main__":
    main()
