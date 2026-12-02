"""contact sheet: rows = prompts, columns = dirs x seeds, labelled. usage: contract_sheet.py LIST OUT.png DIR [DIR...]"""
import sys, os
from PIL import Image, ImageDraw
lst, outp, dirs = sys.argv[1], sys.argv[2], sys.argv[3:]
ps = [l.strip().split("|", 1)[-1] for l in open(lst) if l.strip() and not l.startswith("#")]
T, LBL = int(os.environ.get("TILE", 192)), 14
cols = [(d, s) for d in dirs for s in (0, 1)]
sheet = Image.new("RGB", (len(cols) * T, len(ps) * (T + LBL) + LBL), "white")
dr = ImageDraw.Draw(sheet)
for c, (d, s) in enumerate(cols):
    dr.text((c * T + 3, 1), "%s s%d" % (os.path.basename(d.rstrip("/")), s), fill="black")
for r, p in enumerate(ps):
    y = LBL + r * (T + LBL)
    dr.text((3, y + 1), "%02d %s" % (r, p[:110]), fill="black")
    for c, (d, s) in enumerate(cols):
        fn = os.path.join(d, "%02d_s%d.png" % (r, s))
        if os.path.exists(fn):
            sheet.paste(Image.open(fn).convert("RGB").resize((T, T)), (c * T, y + LBL))
sheet.save(outp)
