"""wave 19 plan lane: before/after sheet. usage: python bench/pp_sheet.py <before_dir> <after_dir> <out.png> <names...>
(names like 00_s0) -> rows of [before | after] pairs at 256 px, 2 pairs per row, labelled with the file name."""
import sys
from PIL import Image, ImageDraw

a, b, out = sys.argv[1:4]
names = sys.argv[4:]
T = 512
cols = 2
rows = (len(names) + cols - 1) // cols
S = Image.new("RGB", (cols * (2 * T + 12), rows * (T + 14)), (255, 255, 255))
d = ImageDraw.Draw(S)
for i, n in enumerate(names):
    x, y = (i % cols) * (2 * T + 12), (i // cols) * (T + 14)
    for j, dd in enumerate((a, b)):
        try:
            im = Image.open("%s/%s.png" % (dd, n)).convert("RGB").resize((T, T), Image.NEAREST)
            S.paste(im, (x + j * T, y + 14))
        except FileNotFoundError:
            pass
    d.text((x + 2, y + 1), n, fill=(0, 0, 0))
S.save(out)
