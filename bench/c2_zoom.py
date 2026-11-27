"""craft2: zoom pairs: python bench/c2_zoom.py dirA dirB out.png idx,idx,.. [tile=320]"""
import sys
from PIL import Image
a, b, out, sel = sys.argv[1:5]
T = int(sys.argv[5]) if len(sys.argv) > 5 else 320
idx = [int(x) for x in sel.split(",")]
sh = Image.new("RGB", (2 * T + 8, len(idx) * (T + 6)), "white")
for k, i in enumerate(idx):
    for j, d in enumerate((a, b)):
        sh.paste(Image.open(f"{d}/{i:02d}.png").resize((T, T), Image.NEAREST), (j * (T + 8), k * (T + 6)))
sh.save(out); print(out)
