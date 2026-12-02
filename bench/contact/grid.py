"""grid.py OUT.webp SIZE SEED TILE NCOL dirA[:label] [dirB[:label]] -- ids : each prompt is a cell holding one tile per dir"""
import os, sys
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
a = sys.argv[1:]
out, size, seed, tile, ncol = a[0], int(a[1]), int(a[2]), int(a[3]), int(a[4])
rest, ids = a[5:], []
if "--" in rest:
    i = rest.index("--"); rest, ids = rest[:i], rest[i + 1:]
cols = [(c.split(":")[0], c.split(":")[1] if ":" in c else os.path.basename(c)) for c in rest]
P = [l.strip().split("|", 1) for l in open(os.path.join(HERE, os.environ.get("CX_PROMPTS", "prompts.txt"))) if "|" in l]
P = [p for p in P if not ids or p[0] in ids]
lab = 16
cw = tile * len(cols) + 6
nrow = (len(P) + ncol - 1) // ncol
S = Image.new("RGB", (cw * ncol, (tile + lab) * nrow), (255, 255, 255))
d = ImageDraw.Draw(S)
for i, (pid, txt) in enumerate(P):
    x0, y0 = (i % ncol) * cw, (i // ncol) * (tile + lab)
    d.text((x0 + 2, y0 + 2), ("%s %s" % (pid, txt))[:int(cw / 6)], fill=(0, 0, 0))
    for j, (dd, name) in enumerate(cols):
        f = os.path.join(dd, "%s_s%d_%d.webp" % (pid, seed, size))
        if os.path.exists(f):
            S.paste(Image.open(f).convert("RGB").resize((tile, tile), Image.LANCZOS), (x0 + j * tile, y0 + lab))
            if len(cols) > 1:
                d.text((x0 + j * tile + 3, y0 + lab + 3), name, fill=(255, 0, 0))
S.save(out, quality=85)
print(out, S.size)
