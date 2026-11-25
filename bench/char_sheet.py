"""Dev helper (wave 12 characters): before/after contact sheet from two char_render.py folders.
    python bench/char_sheet.py prompts.txt before_dir after_dir out.png [--only 0,1,2] [--tile 200]
One row per prompt: pixel before | pixel after | 3d before | 3d after. Uses PIL for inspection only."""
import os
import sys
from PIL import Image, ImageDraw


def main(argv):
    src, bdir, adir, out = argv[:4]
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    T = int(opt("--tile", 200))
    prompts = [l.strip() for l in open(src) if l.strip() and not l.startswith("#")]
    idx = [int(i) for i in opt("--only", ",".join(map(str, range(len(prompts))))).split(",")]
    cols = [(bdir, "pixel", "pixel before"), (adir, "pixel", "pixel after"), (bdir, "3d", "3d before"), (adir, "3d", "3d after")]
    H = 18
    sheet = Image.new("RGB", (len(cols) * T, H + len(idx) * (T + H)), (255, 255, 255))
    dr = ImageDraw.Draw(sheet)
    for c, (_, _, lab) in enumerate(cols):
        dr.text((c * T + 4, 3), lab, fill=(0, 0, 0))
    for r, i in enumerate(idx):
        y = H + r * (T + H)
        dr.text((4, y + 3), "%d: %s" % (i, prompts[i]), fill=(0, 0, 0))
        for c, (d, kind, _) in enumerate(cols):
            f = os.path.join(d, "%02d_%s.png" % (i, kind))
            if os.path.exists(f):
                sheet.paste(Image.open(f).convert("RGB").resize((T, T), Image.LANCZOS), (c * T, y + H))
    sheet.save(out)


if __name__ == "__main__":
    main(sys.argv[1:])
