"""Study sheet for one anatomy part (wave 17, the atelier).

    PYTHONPATH=. OMP_NUM_THREADS=2 python tools/unit_sheet.py pydraw.anatomy.core:EggHead --out out/wave17_depict/egg.png
    python tools/unit_sheet.py pydraw.anatomy.hand:Hand --kw '{"state": "open"}' --yaw 0,35,90 --pitch 0 --skin medium

Row 1: front, three-quarter, profile at 512 px with one key light (the five-term skin light).
Row 2: line art, anime cel, pixel art at 128 px (shown 4x) - all from the three-quarter G-buffer.
Row 3: pixel art at 64 px (shown 8x) and 32 px (shown 16x), and all three pixel sizes at 1x and 2x on one tile.
One process, three traces (no pools). The sheet is saved as a PNG (~1-2 MB); --half saves it at half size.
Library use: from tools.unit_sheet import sheet; sheet(part, "out/x.png", title="eye v1").
"""
import argparse, importlib, json, os, sys, time
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pydraw.anatomy.core import View, trace          # noqa: E402
from pydraw.anatomy import render as R               # noqa: E402

T = 512


def _u8(a):
    return (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8) if a.dtype != np.uint8 else a


def _up(px, k):
    return np.repeat(np.repeat(px, k, 0), k, 1)


def views(part, yaws=(0, 35, 90), pitch=0.0, size=T, light=None):
    """trace the part from each yaw on ONE common scale (so the three views compare), returns G-buffers"""
    lo, hi = part.bounds()
    span = float(np.max(np.asarray(hi) - np.asarray(lo)))
    scale = size * .84 / span
    out = []
    for y in yaws:
        v = View(yaw=y, pitch=pitch, size=size, scale=scale)
        out.append(trace(part, v, size=size, light=light))
    return out


def sheet(part, path, title=None, yaws=(0, 35, 90), pitch=0.0, skin=None, half=False, light=None, pixel_view=1,
          overlay=False):
    t0 = time.time()
    Gs = views(part, yaws, pitch, T, light)
    lit = [R.shade(G, skin) for G in Gs]
    G = Gs[pixel_view]
    la = R.lineart(G)
    ce = R.cel(G, skin)
    sh = lit[pixel_view]
    px = {n: R.pixel(G, n, shaded=sh, skin=skin) for n in (128, 64, 32)}
    W = T * 3
    canvas = np.full((T * 3 + 28, W, 3), 238, np.uint8)
    for i, im in enumerate(lit):
        canvas[28:28 + T, i * T:(i + 1) * T] = _u8(im)
    canvas[28 + T:28 + 2 * T, 0:T] = _u8(la)
    canvas[28 + T:28 + 2 * T, T:2 * T] = _u8(ce)
    canvas[28 + T:28 + 2 * T, 2 * T:3 * T] = _up(px[128], 4)
    canvas[28 + 2 * T:28 + 3 * T, 0:T] = _up(px[64], 8)
    canvas[28 + 2 * T:28 + 3 * T, T:2 * T] = _up(px[32], 16)
    tile = np.full((T, T, 3), 238, np.uint8)
    x = 16
    for n in (128, 64, 32):                  # 1x row
        tile[24:24 + n, x:x + n] = px[n]
        x += n + 16
    x = 16
    for n in (128, 64):                      # 2x row
        tile[176:176 + 2 * n, x:x + 2 * n] = _up(px[n], 2)
        x += 2 * n + 16
    tile[176 + 160:176 + 224, 16 + 256 + 16 + 128 + 16 - 64 - 16:16 + 256 + 16 + 128 + 16 - 16] = _up(px[32], 2)
    canvas[28 + 2 * T:28 + 3 * T, 2 * T:3 * T] = tile
    im = Image.fromarray(canvas)
    d = ImageDraw.Draw(im)
    lab = ["front", "three-quarter", "profile"]
    d.text((6, 8), (title or part.name) + f"   [{time.time() - t0:.0f}s]", fill=(20, 20, 20))
    for i, y in enumerate(yaws):
        d.text((i * T + 6, 32), f"{lab[i] if i < 3 else ''} yaw {y}", fill=(60, 60, 60))
    for i, s in enumerate(["line art", "anime cel", "pixel 128 (x4)"]):
        d.text((i * T + 6, 28 + T + 4), s, fill=(60, 60, 60))
    for i, s in enumerate(["pixel 64 (x8)", "pixel 32 (x16)", "pixel 128/64/32 at 1x and 2x"]):
        d.text((i * T + 6, 28 + 2 * T + 4), s, fill=(60, 60, 60))
    if overlay:
        # landmark dots + names on the three lit views (visible: red, hidden: grey)
        for i, Gi in enumerate(Gs):
            for k, (x, y, vis) in Gi["lm2d"].items():
                X, Y = i * T + x, 28 + y
                c = (200, 30, 30) if vis else (150, 150, 150)
                d.ellipse((X - 2, Y - 2, X + 2, Y + 2), fill=c)
                if i == 0 or vis:
                    d.text((X + 3, Y - 5), k, fill=c)
    if half:
        im = im.resize((im.width // 2, im.height // 2), Image.LANCZOS)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    im.save(path, optimize=True)
    return dict(G=Gs, px=px, path=path, seconds=time.time() - t0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("part", help="module:Class, e.g. pydraw.anatomy.core:EggHead")
    ap.add_argument("--kw", default="{}", help="JSON kwargs for the part constructor")
    ap.add_argument("--out", required=True)
    ap.add_argument("--title", default=None)
    ap.add_argument("--yaw", default="0,35,90")
    ap.add_argument("--pitch", type=float, default=0.0)
    ap.add_argument("--skin", default=None)
    ap.add_argument("--half", action="store_true")
    ap.add_argument("--overlay", action="store_true", help="landmark dots and names on the lit views")
    a = ap.parse_args()
    mod, cls = a.part.split(":")
    part = getattr(importlib.import_module(mod), cls)(**json.loads(a.kw))
    r = sheet(part, a.out, a.title, tuple(float(y) for y in a.yaw.split(",")), a.pitch, a.skin, a.half, overlay=a.overlay)
    print(f"{a.out}  {r['seconds']:.1f}s")


if __name__ == "__main__":
    main()
