"""Side-by-side: compiled render with the hand-tuned ambient (left) vs one-bounce path-traced GI (right).

    PYTHONPATH=. python -m pydraw3d.compile.gi_demo [K] [prompt ...]   -> out/compiler/gi_<slug>.png
"""
import re, sys, time
import numpy as np
from PIL import Image
from pydraw3d import plot3d

PROMPTS = ["two red apples on a table", "a teapot and a violin in a room", "a red cube next to a white sphere",
           "a lamp and a cat in a room at night"]


def main():
    a = sys.argv[1:]
    K = int(a[0]) if a and a[0].isdigit() else 32
    prompts = [x for x in a if not x.isdigit()] or PROMPTS
    for p in prompts:
        slug = re.sub(r"[^a-z0-9]+", "_", p.lower()).strip("_")[:40]
        ims, ts = [], []
        for gi in ("0", str(K)):
            t = time.time()
            im = plot3d(p, seed=0, exp={"compile": "1", "gi": gi, "res": "512"})
            ts.append(time.time() - t)
            ims.append(np.asarray(im))
        Image.fromarray(np.concatenate(ims, 1)).save("out/compiler/gi_%s.png" % slug)
        print("%-45s ambient %.1fs  gi=%d %.1fs" % (p, ts[0], K, ts[1]), flush=True)


if __name__ == "__main__":
    main()
