"""wave 16 tetrapod dev: the silhouettes of every stride phase of a gait (frame_ok flag + silhouette score)
    PYTHONPATH=. python bench/tetra_strip.py species gait yaw out.png"""
import sys
import numpy as np
from PIL import Image, ImageDraw
from pydraw.rig import creature as C, silhouette as SI

name, g, yaw, out = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]
S = C.species_row(name)
ims = []
for i in range(16):
    t = i / 16
    B = C.build(S, g, t)
    ok, pref = C.frame_ok(S, g, B.P, B)
    cam = C._cam(yaw, 1, 9, 1.0, (0, 0))
    M, L, info = SI.mask(B.prims, cam, rows=64)
    sc = SI.score(M, L, info, cam)
    cols = np.array([[255, 255, 255], [90, 90, 90], [200, 50, 50], [50, 50, 200], [30, 140, 30]], np.uint8)
    im = Image.fromarray(cols[L]).resize((M.shape[1] * 2, M.shape[0] * 2), Image.NEAREST)
    c = Image.new("RGB", (220, 160), "white")
    c.paste(im, (0, 22))
    d = ImageDraw.Draw(c)
    d.text((2, 0), f"t={t:.2f} {'OK' if ok else 'BAN'} p{pref:+.1f} s{sc['total']+pref:.1f}", fill="black")
    d.text((2, 10), f"legs {sc['legs']} st {''.join(sorted(B.P.get('stance', [])))}", fill="black")
    ims.append(c)
sh = Image.new("RGB", (220 * 4, 160 * 4), "white")
for k, c in enumerate(ims):
    sh.paste(c, ((k % 4) * 220, (k // 4) * 160))
sh.save(out)
