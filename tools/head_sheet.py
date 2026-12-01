"""Head lane lineup sheet (wave 17): several heads (sex / age / hair) side by side, front / three-quarter / profile,
lit by depict's five-term skin light on ONE common scale, with an optional landmark overlay and construction lines
(the half line, the Loomis thirds). One process, sequential traces.

    PYTHONPATH=. OMP_NUM_THREADS=2 python tools/head_sheet.py --who woman,man --out out/wave17_head/lineup.png [--marks]
        [--hair short,shoulder] [--size 320] [--yaw 0,35,90]
"""
import argparse, os, sys, time
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pydraw.anatomy.core import View, trace       # noqa: E402
from pydraw.anatomy import render as R            # noqa: E402
from pydraw.anatomy import head as hd             # noqa: E402


def lineup(whos, path, hairs=None, size=320, yaws=(0, 35, 90), marks=False, skin=None, neck=True):
    t0 = time.time()
    hairs = hairs or [None] * len(whos)
    rows = []
    lo = np.array([-0.62, -1.0 if neck else -0.6, -0.62])
    hi = np.array([0.62, 0.62, 0.66])
    for who, hair in zip(whos, hairs):
        part = hd.Head(who, hair=hair, neck=neck)
        tiles = []
        for y in yaws:
            v = View(yaw=y, size=size, scale=size / 1.5, centre=np.array([0.0, -0.18 if neck else 0.0, 0.0]))
            G = trace(part, v, size=size)
            im = Image.fromarray((np.clip(R.shade(G, skin), 0, 1) * 255).astype(np.uint8))
            dr = ImageDraw.Draw(im)
            if marks:
                ycr = v.project(np.array([[0, 0.5, 0], [0, -0.5, 0]]))[1]
                for f in (0.0, 1 / 7, 1.5 / 3.5, 0.5, 2.5 / 3.5, 1.0):
                    yy = ycr[0] + (ycr[1] - ycr[0]) * f
                    dr.line([0, yy, size, yy], fill=(255, 0, 0) if f == 0.5 else (120, 160, 255), width=1)
                for k, (x, yv, vis) in G["lm2d"].items():
                    if vis:
                        dr.ellipse([x - 2, yv - 2, x + 2, yv + 2], fill=(0, 90, 255))
            dr.text((4, 4), f"{who}{' / ' + hair if hair else ''} yaw {y}", fill=(40, 40, 40))
            tiles.append(im)
        rows.append(tiles)
    W = Image.new("RGB", (size * len(yaws), size * len(rows)), (238, 238, 238))
    for r, tiles in enumerate(rows):
        for c, t in enumerate(tiles):
            W.paste(t, (c * size, r * size))
    W.save(path, optimize=True)
    print(path, f"{time.time() - t0:.1f}s")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--who", default="woman,man")
    ap.add_argument("--hair", default="")
    ap.add_argument("--out", required=True)
    ap.add_argument("--size", type=int, default=320)
    ap.add_argument("--yaw", default="0,35,90")
    ap.add_argument("--marks", action="store_true")
    ap.add_argument("--noneck", action="store_true")
    ap.add_argument("--skin", default=None)
    a = ap.parse_args()
    whos = a.who.split(",")
    hairs = [h or None for h in a.hair.split(",")] if a.hair else None
    lineup(whos, a.out, hairs, a.size, tuple(float(y) for y in a.yaw.split(",")), a.marks, a.skin, not a.noneck)
