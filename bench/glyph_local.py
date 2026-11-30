"""Dev check (glyphs lane): glyph=1 must change only figure pixels (critic8 17:13). Prints changed pixels per prompt and how
many of them are outside every person's bounding box. usage: python bench/glyph_local.py prompts.txt [env_on]"""
import os, sys
import numpy as np
sys.path.insert(0, os.getcwd())
import pydraw
from pydraw import plot
CAP = {}
_lay = pydraw.layout


def _layout(*a, **k):
    r = _lay(*a, **k)
    CAP["i"] = r[0]
    return r


pydraw.layout = _layout
on = sys.argv[2] if len(sys.argv) > 2 else ""   # glyph is on by default
for p in [l.strip() for l in open(sys.argv[1]) if l.strip() and not l.startswith("#")]:
    os.environ["PYDRAW_EXP"] = "glyph=0"
    plot(p, seed=0, size=384)
    a = np.array(plot(p, seed=0, size=384).pixels)[::2, ::2]
    os.environ["PYDRAW_EXP"] = on
    b = np.array(plot(p, seed=0, size=384).pixels)[::2, ::2]
    d = (a != b).any(-1)
    box = np.zeros_like(d)
    for it in CAP["i"]:
        if getattr(it, "head", None) is not None:
            x0, x1 = int(it.x - it.h * .5), int(it.x + it.h * .5) + 1
            y0, y1 = int(it.y - it.h * 1.05), int(it.y + 2)
            box[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = True
    print("%5d changed, %5d outside figures  %s" % (d.sum(), (d & ~box).sum(), p), flush=True)
