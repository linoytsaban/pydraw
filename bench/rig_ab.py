"""Dev helper (people lane, wave 15): render prompts with PYDRAW_EXP A and B, write L|R pair sheets. PIL only for the sheet.
usage: python bench/rig_ab.py prompts.txt outprefix "A_env" "B_env" [size] [seed]"""
import os, sys, time
from PIL import Image, ImageDraw
sys.path.insert(0, os.getcwd())
from pydraw import plot
pf, outp, ea, eb = sys.argv[1:5]
size = int(sys.argv[5]) if len(sys.argv) > 5 else 384
seed = int(sys.argv[6]) if len(sys.argv) > 6 else 0
T = 192
prompts = [l.strip() for l in open(pf) if l.strip() and not l.startswith("#")]
tiles = []
for p in prompts:
    pair = []
    for env in (ea, eb):
        os.environ["PYDRAW_EXP"] = env
        t0 = time.time()
        try:
            im = plot(p, seed=seed, size=size)
            pim = Image.new("RGB", (im.width, im.height))
            pim.putdata([c for row in im.pixels for c in row])
        except Exception as e:
            import traceback; traceback.print_exc()
            pim = Image.new("RGB", (T, T), (255, 0, 255))
        pair.append(pim.resize((T, T), Image.NEAREST))
        print("%.1fs" % (time.time() - t0), env, p, flush=True)
    tiles.append((p, pair))
per = 4
for si in range(0, len(tiles), per * 2):
    chunk = tiles[si:si + per * 2]
    rows = (len(chunk) + 1) // 2
    sh = Image.new("RGB", (2 * (2 * T + 12), rows * (T + 14)), (255, 255, 255))
    d = ImageDraw.Draw(sh)
    for i, (p, (a, b)) in enumerate(chunk):
        cx, cy = (i % 2) * (2 * T + 12), (i // 2) * (T + 14)
        sh.paste(a, (cx, cy + 12)); sh.paste(b, (cx + T + 2, cy + 12))
        d.text((cx + 2, cy), p[:60], fill=(0, 0, 0))
    sh.save("%s_%d.png" % (outp, si // (per * 2)))
    print("sheet", "%s_%d.png" % (outp, si // (per * 2)))
