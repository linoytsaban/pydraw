"""Side-by-side panels: compiled render with the hand-tuned ambient (first) vs path-traced GI variants.

    PYTHONPATH=. python -m pydraw3d.compile.gi_demo [K] [--ao a,b] [prompt ...]   -> out/compiler/gi_<slug>.png
panels: ambient | gi=K giao=a | gi=K giao=b ...   (giao: weight of the renderer's short-range AO on the GI term)
"""
import re, sys, time
import numpy as np
from PIL import Image, ImageDraw
from pydraw3d import plot3d

PROMPTS = ["two red apples on a table", "a teapot and a violin in a room", "a red cube next to a white sphere",
           "a lamp and a cat in a room at night", "a candle and a teddy bear on a table at night", "a red car on a street"]


def main():
    a = sys.argv[1:]
    K = 64
    aos = ["1"]
    rest = []
    i = 0
    while i < len(a):
        if a[i].isdigit():
            K = int(a[i])
        elif a[i] == "--ao":
            aos = a[i + 1].split(",")
            i += 1
        else:
            rest.append(a[i])
        i += 1
    prompts = rest or PROMPTS
    for p in prompts:
        slug = re.sub(r"[^a-z0-9]+", "_", p.lower()).strip("_")[:40]
        ims, msg = [], []
        for cfg in [None] + aos:
            exp = {"compile": "1", "res": "512"}
            if cfg is not None:
                exp.update(gi=str(K), giao=cfg)
            t = time.time()
            im = plot3d(p, seed=0, exp=exp)
            dt = time.time() - t
            im = im.copy()
            ImageDraw.Draw(im).text((6, 6), "ambient" if cfg is None else "GI K=%d ao=%s" % (K, cfg), fill=(255, 255, 255))
            ims.append(np.asarray(im))
            msg.append("%s %.1fs" % ("ambient" if cfg is None else "gi ao=" + cfg, dt))
        Image.fromarray(np.concatenate(ims, 1)).save("out/compiler/gi_%s.png" % slug)
        print("%-45s %s" % (p, "  ".join(msg)), flush=True)


if __name__ == "__main__":
    main()
