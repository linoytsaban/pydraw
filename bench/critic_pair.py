"""side-by-side before|after sheet: python pair.py prompts.txt before_tag after_tag out_tag"""
import sys
from PIL import Image, ImageDraw
OUT = "/home/ubuntu/pydraw/out/night/critic"
pf, a, b, tag = sys.argv[1:5]
P = [l.strip() for l in open(pf) if l.strip()]
import os
idx = [i for i in range(len(P)) if os.path.exists(f"{OUT}/{a}/{i:02d}.png") and os.path.exists(f"{OUT}/{b}/{i:02d}.png")]
s = Image.open(f"{OUT}/{a}/{idx[0]:02d}.png").size[0]
C = 2  # pairs per row
rows = (len(idx) + C - 1) // C
sheet = Image.new("RGB", (C * (2 * s + 12), rows * (s + 24)), "white")
d = ImageDraw.Draw(sheet)
for k, i in enumerate(idx):
    x, y = (k % C) * (2 * s + 12), (k // C) * (s + 24)
    sheet.paste(Image.open(f"{OUT}/{a}/{i:02d}.png").resize((s, s)), (x, y + 24))
    sheet.paste(Image.open(f"{OUT}/{b}/{i:02d}.png").resize((s, s)), (x + s, y + 24))
    d.text((x + 4, y + 6), f"{i}: {P[i][:70]}   (L=before R=after)", fill="black")
sheet.save(f"{OUT}/pair_{tag}.png"); print(f"{OUT}/pair_{tag}.png")
