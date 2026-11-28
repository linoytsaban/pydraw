"""Dev helper (people lane): pydraw3d L|R sheet for env A vs B."""
import os, sys, time
from PIL import Image, ImageDraw
sys.path.insert(0, os.getcwd())
from pydraw3d import plot3d
pf, outp, ea, eb = sys.argv[1:5]
size = int(sys.argv[5]) if len(sys.argv) > 5 else 256
prompts = [l.strip() for l in open(pf) if l.strip()]
T = 192
tiles = []
for p in prompts:
    pair = []
    for env in (ea, eb):
        os.environ["PYDRAW_EXP"] = env
        t0 = time.time()
        try:
            im = plot3d(p, seed=0, size=size)
            pim = im.convert("RGB")
        except Exception:
            import traceback; traceback.print_exc(); pim = Image.new("RGB", (T, T), (255, 0, 255))
        pair.append(pim.resize((T, T)))
        print("%.1fs" % (time.time() - t0), env, p, flush=True)
    tiles.append((p, pair))
rows = (len(tiles) + 1) // 2
sh = Image.new("RGB", (2 * (2 * T + 12), rows * (T + 14)), (255, 255, 255))
d = ImageDraw.Draw(sh)
for i, (p, (a, b)) in enumerate(tiles):
    cx, cy = (i % 2) * (2 * T + 12), (i // 2) * (T + 14)
    sh.paste(a, (cx, cy + 12)); sh.paste(b, (cx + T + 2, cy + 12)); d.text((cx + 2, cy), p[:60], fill=(0, 0, 0))
sh.save(outp)
print("sheet", outp)
