"""Dev helper (form lane, wave 16): the rig alone, poses x ages x builds, rows A (PYDRAW_EXP a) over B (b) for each spec.
usage: python bench/form_raw.py out.png "a_env" "b_env" "[dict(pose=..., ...), ...]" [h]"""
import os, sys
sys.path.insert(0, os.getcwd())
from PIL import Image, ImageDraw
import bench.rig_raw as rr

out, ea, eb, specs = sys.argv[1], sys.argv[2], sys.argv[3], eval(sys.argv[4])
h = int(sys.argv[5]) if len(sys.argv) > 5 else 200
scale = 2 if h <= 120 else 1
rows = []
for env in (ea, eb):
    ims = []
    for s in specs:
        os.environ["PYDRAW_EXP"] = env + ",prig=1"
        s = dict(s)
        hh = s.pop("h", h)
        ims.append(rr.one(h=hh, W=int(h * .8), H=int(h * 1.15), **s))
    rows.append(ims)
W0, H0 = rows[0][0].size
sh = Image.new("RGB", (W0 * len(specs), H0 * 2 + 4), (255, 255, 255))
for r, ims in enumerate(rows):
    for i, im in enumerate(ims):
        sh.paste(im, (i * W0, r * (H0 + 4)))
sh = sh.resize((sh.width * scale, sh.height * scale), Image.NEAREST)
sh.save(out)
print(out, sh.size)
