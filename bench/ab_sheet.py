"""before | after pair sheet from a bench/speed3d.py --ab output dir (OUT/before, OUT/after, timing.json captions).
    python bench/ab_sheet.py OUTDIR SHEET.png [--res 256] [--pairs 2]"""
import json
import os
import sys

from PIL import Image, ImageDraw


def main(a):
    d, out = a[0], a[1]
    res = int(a[a.index("--res") + 1]) if "--res" in a else 256
    pairs = int(a[a.index("--pairs") + 1]) if "--pairs" in a else 2
    try:
        names = list(json.load(open(os.path.join(d, "after", "timing.json"))).keys())
    except Exception:
        names = []
    fs = sorted(f for f in os.listdir(os.path.join(d, "after")) if f.endswith(".png"))
    ch = res + 14
    rows = (len(fs) + pairs - 1) // pairs
    W = pairs * (2 * res + 8)
    sheet = Image.new("RGB", (W, rows * ch), (255, 255, 255))
    dr = ImageDraw.Draw(sheet)
    for k, f in enumerate(fs):
        x, y = (k % pairs) * (2 * res + 8), (k // pairs) * ch
        for j, v in enumerate(("before", "after")):
            p = os.path.join(d, v, f)
            if os.path.exists(p):
                sheet.paste(Image.open(p).convert("RGB").resize((res, res)), (x + j * res, y + 14))
        i = int(f[:2])
        dr.text((x + 2, y + 1), ("[%02d] " % i) + (names[i] if i < len(names) else f)[:2 * res // 6], fill=(0, 0, 0))
    sheet.save(out)


if __name__ == "__main__":
    main(sys.argv[1:])
