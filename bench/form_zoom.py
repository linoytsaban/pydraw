"""Dev helper (form lane, wave 16): render prompts under PYDRAW_EXP A and B, crop both to the box where they differ
(+ margin) and enlarge it: a before|after zoom of the figure only. Optional C env adds a third column.
usage: python bench/form_zoom.py prompts.txt out.png "A_env" "B_env" [size] [seed] [C_env]
Each env renders in its own sequential process (FORMZOOM_ONE=env -> an .npy cache): in-process plot() calls leak state
(lead 17:01), so A and B must not share a process."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.getcwd())
from pydraw import plot
pf, outp, ea, eb = sys.argv[1:5]
size = int(sys.argv[5]) if len(sys.argv) > 5 else 192
seed = int(sys.argv[6]) if len(sys.argv) > 6 else 0
envs = [ea, eb] + ([sys.argv[7]] if len(sys.argv) > 7 else [])
prompts = [l.strip() for l in open(pf) if l.strip() and not l.startswith("#")]
TH = 220
tiles = []
import subprocess, hashlib
one = os.environ.get("FORMZOOM_ONE")
if one is not None:
    os.environ["PYDRAW_EXP"] = one
    arr = []
    for p in prompts:
        try:
            im = plot(p, seed=seed, size=size)
            arr.append(np.array([[c for c in row] for row in im.pixels], np.uint8))
        except Exception:
            import traceback; traceback.print_exc()
            arr.append(np.zeros((size, size, 3), np.uint8))
    np.save(outp, np.stack(arr))
    sys.exit(0)
caches = []
for env in envs:
    cp_ = outp + ".%s.npy" % hashlib.md5(env.encode()).hexdigest()[:8]
    subprocess.run([sys.executable] + sys.argv[:3] + sys.argv[3:], env=dict(os.environ, FORMZOOM_ONE=env), check=True) \
        if False else subprocess.run([sys.executable, sys.argv[0], pf, cp_, ea, eb, str(size), str(seed)],
                                     env=dict(os.environ, FORMZOOM_ONE=env), check=True)
    caches.append(np.load(cp_))
    os.remove(cp_)
for pi, p in enumerate(prompts):
    ims = [c[pi] for c in caches]
    d = np.zeros(ims[0].shape[:2], bool)
    for b in ims[1:]:
        d |= np.abs(ims[0].astype(int) - b.astype(int)).sum(-1) > 90
    # drop isolated palette-shift pixels: keep diff pixels with >= 4 diff neighbours (3x3)
    nb = sum(np.roll(np.roll(d, dy, 0), dx, 1) for dy in (-1, 0, 1) for dx in (-1, 0, 1))
    d &= nb >= 5
    if d.any():
        ys, xs = np.nonzero(d)
        y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    else:
        y0, y1, x0, x1 = 0, size - 1, 0, size - 1
    m = max(28, int(max(y1 - y0, x1 - x0) * .35))
    y0, y1, x0, x1 = max(0, y0 - m), min(size, y1 + m), max(0, x0 - m), min(size, x1 + m)
    k = max(1, TH // max(1, (y1 - y0)))
    crops = [Image.fromarray(a[y0:y1, x0:x1]).resize(((x1 - x0) * k, (y1 - y0) * k), Image.NEAREST) for a in ims]
    full = [Image.fromarray(a).resize((TH // 2, TH // 2), Image.NEAREST) for a in ims[:1]]
    tiles.append((p, crops, full[0], bool(d.any())))
    print(p, "changed" if d.any() else "same", flush=True)
Wt = sum(c.width for c in tiles[0][1])
rows_h = [max(c.height for c in t[1]) + 14 for t in tiles]
Wmax = max(sum(c.width for c in t[1]) + TH // 2 + 8 * len(envs) for t in tiles)
sh = Image.new("RGB", (Wmax, sum(rows_h)), (255, 255, 255))
dr = ImageDraw.Draw(sh)
y = 0
for (p, crops, full, ch), rh in zip(tiles, rows_h):
    dr.text((2, y), p[:90] + ("" if ch else "  (no change)"), fill=(0, 0, 0))
    sh.paste(full, (0, y + 13))
    x = TH // 2 + 6
    for c in crops:
        sh.paste(c, (x, y + 13))
        x += c.width + 6
    y += rh
sh.save(outp)
print("sheet", outp, sh.size)
