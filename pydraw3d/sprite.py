"""Render one 3D model alone as a small RGBA sprite (orthographic, toon-lit). Lets the pixel renderer draw any
concept that only exists as a 3D model / generator family. Pure numpy."""
import math
import numpy as np

from . import sdf as S


def _lin(c):
    return (np.asarray(c, float) / 255.0) ** 2.2


def render_sprite(parts, aspect, h_px, yaw=.45, light=(-.5, .75, -.45), ss=2):
    """parts: model parts (local frame, base y=0, height ~1). Returns ((H, W, 4) float array of sRGB 0-255 + alpha 0-1,
    base_row): the model's height fills h_px rows and its base sits on row base_row."""
    from . import Obj, Scene3D, march, normals, texture
    try:   # wave 15 (gbuf): inside a full-size G-buffer march 1 sample / px (= the rays plot() spends at half size)
        from pydraw.canvas import CAPTURE as _cap
        if _cap[0]:
            ss = 1
    except Exception:
        pass
    h_px = max(4, int(round(h_px)))
    pad = .08
    w_units = max(aspect, .3) * 1.15 + 2 * pad
    H = h_px + int(math.ceil(2 * pad * h_px))
    W = max(4, int(math.ceil(w_units * h_px)))
    ob = Obj(parts, (0.0, 0.0, 0.0), 1.0, yaw, "sprite", aspect)
    sc = Scene3D([ob], ground=False)
    n = H * ss, W * ss
    ys = (np.arange(n[0]) + .5) / ss
    xs = (np.arange(n[1]) + .5) / ss
    X = (xs / h_px) - w_units / 2
    Y = (h_px + pad * h_px - ys) / h_px
    gx, gy = np.meshgrid(X, Y)
    O = np.stack([gx.ravel(), gy.ravel(), np.full(gx.size, -4.0)], -1)
    # rule: a slightly high camera (looking 12 degrees down) shows tops of things, like the pixel concepts do
    tilt = math.radians(12)
    D = np.array([0.0, -math.sin(tilt), math.cos(tilt)])
    O[:, 1] += 4.0 * math.sin(tilt)
    Dm = np.tile(D, (len(O), 1))
    t, hit = march(sc, O, Dm, 9.0, steps=120)
    rgb = np.zeros((len(O), 3))
    hi = np.nonzero(hit)[0]
    if len(hi):
        Ph = O[hi] + Dm[hi] * t[hi, None]
        N = normals(sc, Ph, 1e-3)
        pi, q = ob.part_index(Ph)
        alb = np.zeros((len(hi), 3))
        spec = np.zeros(len(hi))
        rough = np.ones(len(hi))
        em = np.zeros(len(hi))
        for j, pt in enumerate(ob.parts):
            m = pi == j
            if m.any():
                alb[m] = texture(pt.tex, q[m], _lin(pt.color), j)
                pat = getattr(pt, "pat", None)
                if pat:
                    from . import pattern
                    alb[m] = pattern(pat, q[m], alb[m])
                spec[m], rough[m], em[m] = pt.spec, pt.rough, getattr(pt, "emit", 0.0)
        L = np.asarray(light, float)
        L /= np.linalg.norm(L)
        dif = np.clip(N @ L, 0, 1)
        # rule: toon-ish light: 3 soft bands, so the pixel pipeline's palette gets clean shading steps
        dif = np.round(dif * 3) / 3 * .8 + dif * .2
        Hh = L - D
        Hh /= np.linalg.norm(Hh)
        shin = 2 / np.maximum(rough, .05) ** 2
        sp = spec * np.clip(N @ Hh, 0, 1) ** shin * .6
        c = alb * (1.25 * dif[:, None] + .45 * np.clip(.6 + .4 * N[:, 1], 0, 1)[:, None]) + sp[:, None]
        c = c * (1 - em[:, None]) + alb * em[:, None] * 1.4
        rgb[hi] = c
    a = hit.astype(float).reshape(n)
    rgb = rgb.reshape(n[0], n[1], 3)
    # downsample (box filter), premultiplied
    a2 = a.reshape(H, ss, W, ss).mean((1, 3))
    rgb2 = (rgb * a[..., None]).reshape(H, ss, W, ss, 3).sum((1, 3)) / np.maximum(a.reshape(H, ss, W, ss).sum((1, 3)), 1e-6)[..., None]
    srgb = np.clip(rgb2, 0, 1) ** (1 / 2.2) * 255
    return np.concatenate([srgb, a2[..., None]], -1), h_px * (1 + pad)


def blit(cv, spr, base_row, cx, base_y):
    """Paste a sprite onto a pydraw Canvas: centred on cx, the model's base (sprite row base_row) on base_y;
    writes object ids where opaque."""
    H, W = spr.shape[:2]
    x0 = int(round(cx - W / 2))
    y0 = int(round(base_y - base_row))
    cid = cv.cur_id
    for yy in range(H):
        Y = y0 + yy
        if Y < 0 or Y >= cv.h or (cv.clip_y is not None and Y > cv.clip_y):
            continue
        row, idr = cv.px[Y], cv.ids[Y]
        for xx in range(W):
            X = x0 + xx
            a = spr[yy, xx, 3]
            if a <= .02 or X < 0 or X >= cv.w:
                continue
            p = row[X]
            c = spr[yy, xx]
            p[0] += (c[0] - p[0]) * a
            p[1] += (c[1] - p[1]) * a
            p[2] += (c[2] - p[2]) * a
            if cid is not None and a >= .5:
                idr[X] = cid
