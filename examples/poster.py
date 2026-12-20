"""A fictional launch poster, including the small print, drawn entirely in Python."""

from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from pydraw import plot
from pydraw.typography.field import FACES, layout_line
from .portrait_study import COVER

WHITE = (251, 241, 225)
RED = (255, 65, 66)
MINT = (116, 238, 184)
GOLD = (254, 195, 77)
DARK = (9, 12, 24)


def letters(words, *, weight=0.825, track=1.5, face="sans"):
    """Make a stencil from PyDraw's own glyph strokes. No system fonts."""
    line = layout_line(words, dict(FACES[face], weight=weight, track=track))
    scale = 26
    left = min(min(x, a) - r for x, y, a, b, r in line.segs)
    high = max(max(y, b) + r for x, y, a, b, r in line.segs)
    low = min(min(y, b) - r for x, y, a, b, r in line.segs)
    mask = Image.new("L", (round((line.width + 3) * scale), round((high - low + 1) * scale)))
    d = ImageDraw.Draw(mask)
    for x, y, a, b, r in line.segs:
        x, y, a, b, rad = (round(v * scale) for v in (x - left, high - y, a - left, high - b, r))
        d.line((x, y, a, b), fill=255, width=2 * rad)
        for cx, cy in ((x, y), (a, b)):
            d.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=255)
    return mask.crop(mask.getbbox())


def press(sheet, words, col, x, y, width, height, **face):
    """Set a line in fractions of the poster width."""
    n = sheet.width
    ink = letters(words, **face).resize((round(n * width), round(n * height)), Image.Resampling.LANCZOS)
    left, top = round(n * x), round(n * y)
    sheet.paste(col, (left, top, left + ink.width, top + ink.height), ink)


def compose(pixels):
    """Typeset a 4 by 5 still. The test report is the punchline."""
    h, w, _ = pixels.shape
    sheet = Image.new("RGB", (w, round(w * 1.25)), DARK)
    # Fade the black turtleneck into the title area.
    y = np.arange(h, dtype=np.float32) / h
    fade = np.clip((y - 0.701) / 0.236, 0, 1)
    fade = (fade * fade * (3 - 2 * fade))[:, None, None]
    rgb = pixels * (1 - fade) + np.array(DARK) * fade
    sheet.paste(Image.fromarray(np.uint8(rgb + 0.5)))
    press(sheet, "A PYDRAW SATIRE", WHITE, 0.049, 0.039, 0.285, 0.017, weight=0.69, track=3.3)
    press(sheet, "ONE DROP.", WHITE, 0.066, 0.81, 0.868, 0.124, weight=1.446, track=1.23)
    press(sheet, "A MILLION TESTS.", RED, 0.066, 0.959, 0.868, 0.082, weight=1.22, track=1.44)
    press(sheet, "1 passed", MINT, 0.103, 1.105, 0.24, 0.051, weight=0.73, track=1.24)
    press(sheet, "999,999 skipped", GOLD, 0.461, 1.105, 0.438, 0.051, weight=0.73, track=1.24)
    draw = ImageDraw.Draw(sheet)
    draw.line(
        (round(0.401 * w), round(1.102 * w), round(0.401 * w), round(1.156 * w)),
        (88, 93, 112),
        max(1, round(0.0016 * w)),
    )
    return sheet


def render(size=1080):
    """No image dependencies. Generate the portrait from text on the CPU."""
    image = plot(COVER, style="studio-hq", size=size, seed=3)
    return compose(np.asarray(image.to_pil()))


if __name__ == "__main__":
    render().save(Path("one-drop-poster.png"))
