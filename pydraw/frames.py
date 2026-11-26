"""Whole-picture frames named by the prompt (language shift 2): "a postcard of the eiffel tower" is the picture of the
tower printed on a postcard - a cream card border, a perforated stamp in the corner and a wavy postmark over it.
Pure numpy drawing on the finished image; both renderers (pixel: cv.px rows, 3D: the PIL image).
Knob: PYDRAW_LANG_OFF=frame."""
import os
import numpy as np

CARD = (246, 240, 226)
INK = (55, 55, 85)


def _on():
    return os.environ.get("PYDRAW_LANG", "1") != "0" and "frame" not in os.environ.get("PYDRAW_LANG_OFF", "").split(",")


def postcard(a, seed=0):
    """a: (H, W, 3) float array 0-255 -> the postcard version (same size)"""
    H, W = a.shape[:2]
    m = max(2, int(round(min(H, W) * .055)))
    ih, iw = H - 2 * m, W - 2 * m
    ys = (np.arange(ih) * H / ih).astype(int).clip(0, H - 1)
    xs = (np.arange(iw) * W / iw).astype(int).clip(0, W - 1)
    inner = a[ys][:, xs]
    out = np.empty_like(a)
    out[:] = CARD
    # rule: the card is paper - a faint fibre noise and a slightly darker rim
    rng = np.random.default_rng(seed)
    out += rng.normal(0, 2.2, (H, W, 1))
    yy, xx = np.mgrid[0:H, 0:W]
    rim = np.minimum(np.minimum(yy, H - 1 - yy), np.minimum(xx, W - 1 - xx)) < max(1, m // 5)
    out[rim] *= .93
    out[m:m + ih, m:m + iw] = inner
    # thin shadow line under the printed picture
    out[m + ih:m + ih + 1, m:m + iw] *= .85
    out[m:m + ih, m + iw:m + iw + 1] *= .85
    # stamp: top-right corner of the picture, perforated white edge, coloured inside with a little motif
    s = max(8, int(min(H, W) * .15))
    sx1, sy0 = m + iw - max(2, m // 2), m + max(2, m // 2)
    sx0, sy1 = sx1 - s, sy0 + int(s * 1.2)
    out[sy0:sy1, sx0:sx1] = (250, 248, 242)
    per = max(2, s // 7)
    for k in range(sx0, sx1, per):   # perforation notches
        out[sy0:sy0 + max(1, per // 2), k:k + max(1, per // 2)] = inner[0, 0] * .5 + 120
        out[sy1 - max(1, per // 2):sy1, k:k + max(1, per // 2)] = inner[0, 0] * .5 + 120
    b = max(2, s // 8)
    pal = [(190, 50, 60), (50, 100, 170), (60, 140, 90)][seed % 3]
    out[sy0 + b:sy1 - b, sx0 + b:sx1 - b] = pal
    cy, cx = (sy0 + sy1) / 2, (sx0 + sx1) / 2
    r = (sx1 - sx0) / 2 - b
    sub = (yy[sy0:sy1, sx0:sx1] - cy) ** 2 / (r * .55) ** 2 + (xx[sy0:sy1, sx0:sx1] - cx) ** 2 / (r * .45) ** 2 < 1
    blk = out[sy0:sy1, sx0:sx1]
    blk[sub] = (250, 236, 200)   # motif: a pale oval (a sun / a portrait)
    # postmark: a ring left of the stamp + wavy cancellation lines across the stamp
    pr = s * .42
    pcx, pcy = sx0 - pr * .5, sy0 + s * .55
    d = np.sqrt((yy - pcy) ** 2 + (xx - pcx) ** 2)
    ring = (np.abs(d - pr) < max(.8, s * .035)) | (np.abs(d - pr * .72) < max(.6, s * .02))
    wav = np.zeros_like(ring)
    for k in range(4):
        yk = pcy - pr * .5 + k * pr * .33 + np.sin((xx - pcx) / max(2.0, s * .12)) * s * .05
        wav |= (np.abs(yy - yk) < max(.7, s * .025)) & (xx > pcx + pr * .9) & (xx < sx1 + s * .1)
    mark = ring | wav
    out[mark] = out[mark] * .35 + np.array(INK) * .65
    return np.clip(out, 0, 255)


def apply_px(scene, px, trace):
    """pixel renderer: px = rows of [r, g, b] lists (drawing resolution)"""
    if scene.get("frame") != "postcard" or not _on():
        return
    a = postcard(np.asarray(px, float), scene.get("seed", 0) or 0)
    for y in range(len(px)):
        row = px[y]
        for x in range(len(row)):
            row[x] = [int(v) for v in a[y, x]]
    trace.append("frame: printed on a postcard (border, stamp, postmark)")


def apply_pil(scene, im, trace):
    if scene.get("frame") != "postcard" or not _on():
        return im
    from PIL import Image
    a = postcard(np.asarray(im.convert("RGB"), float), scene.get("seed", 0) or 0)
    trace.append("frame: printed on a postcard (border, stamp, postmark)")
    return Image.fromarray(a.astype(np.uint8))
