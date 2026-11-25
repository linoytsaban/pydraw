"""Before / after contact sheet from two pose_sheet.py sheets of the same prompt list (same --res / --cols).
    python bench/pair_sheet.py before.png after.png out.png [--res 224] [--cols 6] [--pairs 3]"""
import sys
from PIL import Image, ImageDraw


def main(a):
    b, f, out = Image.open(a[0]), Image.open(a[1]), a[2]
    opt = lambda k, d: int(a[a.index(k) + 1]) if k in a else d
    res, cols, pairs = opt("--res", 224), opt("--cols", 6), opt("--pairs", 3)
    ch = res + 16
    n = (b.height // ch) * cols
    cells = []
    for i in range(n):
        x, y = (i % cols) * res, (i // cols) * ch
        cb, cf = b.crop((x, y, x + res, y + ch)), f.crop((x, y, x + res, y + ch))
        if cf.getextrema() == ((255, 255), (255, 255), (255, 255)):
            break
        cells.append((cb, cf))
    rows = (len(cells) + pairs - 1) // pairs
    gap = 10
    W = pairs * (2 * res + gap)
    sheet = Image.new("RGB", (W, rows * ch + 18), "white")
    d = ImageDraw.Draw(sheet)
    for j in range(pairs):
        d.text((j * (2 * res + gap) + 4, 3), "BEFORE", fill=(150, 40, 40))
        d.text((j * (2 * res + gap) + res + 4, 3), "AFTER (wave 11 poses)", fill=(40, 120, 40))
    for i, (cb, cf) in enumerate(cells):
        x, y = (i % pairs) * (2 * res + gap), 18 + (i // pairs) * ch
        sheet.paste(cb, (x, y))
        sheet.paste(cf, (x + res, y))
    sheet.save(out)


if __name__ == "__main__":
    main(sys.argv[1:])
