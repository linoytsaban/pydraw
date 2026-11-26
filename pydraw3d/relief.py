"""Per-object fallback for concepts with no 3D model (night wave): the pixel renderer's own drawing of the thing,
turned into a puffy relief ("cookie" / plush) SDF the 3D renderer can light, shadow and place like any model.

rule (parity): before, ONE concept without a 3D model (sunglasses on a snowman, a sandcastle, a ladder) sent the WHOLE
picture to the pixel renderer. Now only that object borrows its pixel drawing: the concept's draw function paints it
alone on a smooth canvas, its silhouette becomes a 2D signed distance field, and the relief is that silhouette
extruded with a rounded, pillowy depth (thickest at the middle, thin at the rims). Its colours are the drawing's
colours (a texture lookup), so the pixel drawing's details (stripes, windows, faces) stay.
Knob: PYDRAW3D_EXP=...,relief=0 restores the whole-picture pixel fallback."""
import copy
import math

import numpy as np

PX_H = 150   # canvas height of the drawing (pixels); the drawing is resolution independent


def draw_sprite(it, scene, ss=2):
    """the concept's pixel drawing alone: (rgb (H, W, 3) 0-255 float, mask (H, W) bool, (x0, y_base, h_px))"""
    from pydraw.canvas import Canvas
    from pydraw.compose import Ctx, make_light
    from pydraw.registry import CONCEPTS
    info = CONCEPTS[it.concept]
    asp = max(.2, float(info.get("aspect", 1.0)))
    h = PX_H
    w = h * asp
    pad = int(h * .25)
    W, H = int(w + 2 * pad), int(h + 2 * pad)
    cv = Canvas(W, H, bg=(0, 0, 0), ss=ss)
    cv.id_concept = {}
    cv.unit = H / 128.0
    ctx = Ctx()
    sc = dict(scene)
    sc["time"] = "day"   # rule: the drawing is lit by the 3D lights; paint it in neutral daylight
    ctx.time, ctx.place, ctx.season, ctx.y0 = "day", scene.get("place") or "field", scene.get("season"), H * .5
    ctx.W, ctx.H = W, H
    ctx.sun = (W * .2, -H)
    ctx.L = make_light(sc, ctx.sun[0], ctx.sun[1], W, H, [])
    ctx.haze_color = (200, 220, 240)
    ctx.deco_flowers = False
    ctx.colored_ids, ctx.organic_ids = set(), set()
    t = copy.copy(it)
    t.x, t.y, t.w, t.h = W / 2.0, H - pad, w, h
    t.bound = None
    t.pose = None if getattr(t, "pose", None) == "flying" else getattr(t, "pose", None)
    cv.cur_id = 1
    info["draw"](cv, ctx, t)
    rgb = np.array(cv.px, float)
    ids = np.array(cv.ids)
    mask = ids > 0
    return rgb, mask, (W / 2.0 - w / 2.0, H - pad, h)


def relief_parts(it, scene, col=None):
    """-> (parts, aspect) in the model frame (base y=0, height 1, width ~aspect, facing -z), or None"""
    from scipy import ndimage
    from . import lin
    from .models import Part
    try:
        rgb, mask, (x0, yb, hp) = draw_sprite(it, scene)
    except Exception:
        return None
    if mask.sum() < 30:
        return None
    ys, xs = np.nonzero(mask)
    # crop to the drawing's bounds
    r0, r1, c0, c1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    m = mask[r0:r1, c0:c1]
    img = rgb[r0:r1, c0:c1]
    hpx = max(r1 - r0, 1)
    unit = 1.0 / hpx                       # model units per pixel (height normalised to 1)
    aspect = (c1 - c0) * unit
    # silhouette distance field (model units), padded so lookups outside the crop see "outside"
    P = 6
    mp = np.pad(m, P)
    din = ndimage.distance_transform_edt(mp) * unit
    dout = ndimage.distance_transform_edt(~mp) * unit
    d2 = np.where(mp, -din + .5 * unit, dout - .5 * unit)
    Hn, Wn = d2.shape
    # depth profile: half thickness grows with the distance inside the silhouette (pillow), capped
    thick = .09 * min(1.0, aspect + .25)
    R = max(.06, .5 * float(din.max()))
    zt = thick * np.sqrt(np.clip(din / R, 0, 1)) + .012
    # colours: fill the outside with the nearest inside colour (smooth edges under lookups)
    imgp = np.pad(img, ((P, P), (P, P), (0, 0)))
    idx = ndimage.distance_transform_edt(~mp, return_distances=False, return_indices=True)
    imgp = imgp[idx[0], idx[1]]
    lc = lin(np.clip(imgp, 0, 255))

    def uv(q):
        # model frame: x in [-aspect/2, aspect/2], y in [0, 1] -> grid columns / rows (row 0 = top)
        u = (q[:, 0] + aspect / 2) / unit + P - .5
        v = (1 - q[:, 1]) / unit + P - .5
        return u, v

    def look(T, u, v):
        u = np.clip(u, 0, Wn - 1.001)
        v = np.clip(v, 0, Hn - 1.001)
        iu, iv = u.astype(int), v.astype(int)
        fu, fv = u - iu, v - iv
        if T.ndim == 3:
            fu, fv = fu[:, None], fv[:, None]
        return (T[iv, iu] * (1 - fu) * (1 - fv) + T[iv, iu + 1] * fu * (1 - fv) + T[iv + 1, iu] * (1 - fu) * fv
                + T[iv + 1, iu + 1] * fu * fv)

    span_x, span_y = (Wn - 1) * unit, (Hn - 1) * unit

    def fn(q):
        u, v = uv(q)
        from .sim.fields import lerp2   # (traceable: reliefs compile to C)
        d = lerp2(d2, u, v)
        # outside the padded grid: add the distance to the grid rectangle (the field there is a lower bound)
        ox = np.maximum(np.maximum(-(u * unit), (u - (Wn - 1)) * unit), 0)
        oy = np.maximum(np.maximum(-(v * unit), (v - (Hn - 1)) * unit), 0)
        d = d + np.hypot(ox, oy)
        z = np.abs(q[:, 2]) - lerp2(zt, u, v)
        # rule: the rounded union of the 2D field and the depth (a soft pillow edge, Lipschitz-safe scale)
        a, b = np.maximum(d, 0), np.maximum(z, 0)
        out = np.where((d > 0) & (z > 0), np.hypot(a, b), np.maximum(d, z))
        return out * .8

    def tex(q, base, seed):
        u, v = uv(q)
        return look(lc, u, v)
    return [Part(fn, col or (200, 200, 200), rough=.6, spec=.15, tex=tex)], aspect
