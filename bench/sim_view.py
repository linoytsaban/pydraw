"""Render simulated composites alone (toon sprite, fast) for eyeballing.
    python bench/sim_view.py out.png '{"kind":"pile","item":"book","n":7,"mode":"pile"}' [...more specs]"""
import json, sys, time
import numpy as np
from PIL import Image
import pydraw3d  # noqa: F401
from pydraw3d.sim.composites import KINDS
from pydraw3d.sprite import render_sprite

ims = []
for s in sys.argv[2:]:
    spec = json.loads(s)
    t = time.time()
    K = KINDS[spec["kind"]]
    P = K.prepare(spec)
    t1 = time.time() - t
    parts = K.parts(spec, tuple(spec["col"]) if spec.get("col") else None, None)
    spr, _ = render_sprite(parts, P["aspect"], int(spec.get("px", 160)), yaw=float(spec.get("yaw", .35)))
    print(spec, "sim %.2fs  height %.2fm aspect %.2f  total %.2fs" % (t1, P["height"], P["aspect"], time.time() - t))
    a = spr[..., 3:]
    rgb = spr[..., :3] * a + 235 * (1 - a)
    ims.append(Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)))
W = sum(i.width for i in ims) + 10 * len(ims)
H = max(i.height for i in ims)
sh = Image.new("RGB", (W, H), (235, 235, 235))
x = 0
for i in ims:
    sh.paste(i, (x, H - i.height))
    x += i.width + 10
sh.save(sys.argv[1])
