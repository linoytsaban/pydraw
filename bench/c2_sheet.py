"""craft2: before|after sheet: python bench/c2_sheet.py prompts.txt dirA dirB out.png [tile=192]"""
import sys, os
from PIL import Image, ImageDraw
pf, a, b, out = sys.argv[1:5]
T = int(sys.argv[5]) if len(sys.argv) > 5 else 192
P = [l.strip() for l in open(pf) if l.strip() and not l.startswith("#")]
idx = [i for i in range(len(P)) if os.path.exists(f"{a}/{i:02d}.png") and os.path.exists(f"{b}/{i:02d}.png")]
def tile(p):
    im = Image.open(p); w, h = im.size; s = T / max(w, h)
    return im.resize((round(w * s), round(h * s)), Image.NEAREST)
t0 = tile(f"{a}/{idx[0]:02d}.png"); tw, th = t0.size
C = 2
rows = (len(idx) + C - 1) // C
sheet = Image.new("RGB", (C * (2 * tw + 10), rows * (th + 14)), "white")
d = ImageDraw.Draw(sheet)
for k, i in enumerate(idx):
    x, y = (k % C) * (2 * tw + 10), (k // C) * (th + 14)
    sheet.paste(tile(f"{a}/{i:02d}.png"), (x, y + 14)); sheet.paste(tile(f"{b}/{i:02d}.png"), (x + tw, y + 14))
    d.text((x + 2, y + 2), f"{i}: {P[i][:60]}", fill="black")
sheet.save(out); print(out)
