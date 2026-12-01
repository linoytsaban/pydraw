"""pydraw.anatomy.hooks (wave 17, depict lane): the adapters that carry an assembled anatomy person into the existing
renderers. Nothing here is called by the main drawing path until a lane's person is accepted by critic9 and the
one-line hooks in the hot files are claimed and switched on behind knobs (PYDRAW_EXP anat=0 turns all of it off).

  to_pydraw3d(part, height=1.0, colors=None) -> [pydraw3d.models.Part, ...]
      one pydraw3d Part per material, all sharing ONE cached evaluation of the sculpt, in pydraw3d's model frame
      (standing height 1, base y=0, faces -z). pydraw3d's tracer, light and media then see an ordinary model.
  sprite(part, size, yaw=0, pitch=0, oversample=8, style="pixel"|"cel"|"line"|"shade", skin=None)
      -> (rgb uint8 HxWx3, alpha bool HxW, landmarks {name: (x, y, visible)}) at the target size, for compositing
      into a pixel / 2D canvas (the pixel path renders at 4-8x and reduces, then redraws the features).
  gbuffer_arrays(part, size, yaw=0, pitch=0, skin=None) -> dict with the pydraw.gbuf field names (rgb, albedo,
      value, part, mat, depth, normal, lightmap, shadow) for the G-buffer media renderers.
"""
import numpy as np
from . import core as C
from . import render as R


def _frame(part, height):
    """Placed transform: anatomy (+z forward, metres or H units) -> pydraw3d model frame (faces -z, base y=0,
    height 1)"""
    lo, hi = part.bounds()
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    s = height / max(hi[1] - lo[1], 1e-9)
    Rm = C.rot(yaw=180)
    t = np.array([0.0, -lo[1] * s, 0.0])
    cx, cz = (lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2
    t = t - (np.array([cx, 0, cz]) * s) @ Rm
    return C.Placed(part, R=Rm, t=t, scale=s)


class _Cache:
    """one evaluation of the sculpt per point array, shared by the per-material parts"""

    def __init__(self, part):
        self.part, self.key, self.val = part, None, None

    def get(self, p):
        key = (p.shape, p.__array_interface__["data"][0], float(p.ravel()[0]) if p.size else 0.0,
               float(p.ravel()[-1]) if p.size else 0.0)
        if key != self.key:
            self.val = self.part.eval(np.asarray(p, float), True)
            self.key = key
        return self.val


def to_pydraw3d(part, height=1.0, colors=None, spec=None):
    from pydraw3d.models import Part as P3
    placed = _frame(part, height)
    cache = _Cache(placed)
    lo, hi = placed.bounds()
    mats = _materials(placed, lo, hi)
    colors = colors or {}
    out = []
    big = 1.0

    def fn_for(m):
        def fn(p):
            d, mm = cache.get(p)
            # rule: the material's own surface is the sculpt where it owns the point; elsewhere a value that never
            # wins the nearest-part test at the surface but keeps min() over all materials == the sculpt
            return np.where(mm == m, d, d + big * .02).astype(np.float32)
        return fn
    for m in mats:
        c = colors.get(m, tuple(int(v * 255) for v in R.MAT_RGB.get(m, (.8, .8, .8))))
        sp = (spec or {}).get(m, .35 if m in (C.LIP, C.SCLERA, C.IRIS, C.CORNEA) else .15)
        out.append(P3(fn_for(m), c, spec=sp, rough=.5, sss=1 if m in (C.SKIN, C.LID, C.LIP) else 0))
    return out


def _materials(part, lo, hi, n=24):
    g = np.linspace(0, 1, n)
    X, Y, Z = np.meshgrid(g, g, g, indexing="ij")
    p = lo + np.stack([X.ravel(), Y.ravel(), Z.ravel()], -1) * (hi - lo)
    d, m = part.eval(p, True)
    step = float((hi - lo).max()) / n
    ms = set(int(v) for v in np.unique(m[np.abs(d) < step * 1.5]))
    # small materials (iris, pupil, nails) can fall between samples: ask the part's own draw list too
    ms |= {C.SKIN}
    return sorted(x for x in ms if x > 0) or [C.SKIN]


def sprite(part, size, yaw=0.0, pitch=0.0, oversample=8, style="pixel", skin=None, light=None, min_px=48):
    """None below min_px (D12: under ~48 px of figure the sculpt cannot keep head / neck / legs apart; the caller
    keeps the wave-16 glyph table there, byte-identical)"""
    if size < min_px:
        return None
    over = max(4, min(8, int(oversample)))
    S = size * over
    while S > 1024:                      # rule (resource limit): never trace above 1024 px
        over -= 1
        S = size * over
    G = C.trace(part, C.View(yaw=yaw, pitch=pitch, size=S, margin=.02), size=S, light=light)
    if style == "pixel":
        rgb = R.pixel(G, size, skin=skin)
        alpha = G["hit"].reshape(size, over, size, over).mean((1, 3)) >= .4
    else:
        img = {"cel": R.cel, "shade": R.shade}.get(style, None)
        img = img(G, skin=skin) if img is not None else R.lineart(G)
        rgb = (np.clip(img.reshape(size, over, size, over, 3).mean((1, 3)), 0, 1) * 255 + .5).astype(np.uint8)
        alpha = G["hit"].reshape(size, over, size, over).mean((1, 3)) >= .5
    lm = {k: (x / over, y / over, v) for k, (x, y, v) in G["lm2d"].items()}
    return rgb, alpha, lm


def gbuffer_arrays(part, size, yaw=0.0, pitch=0.0, skin=None, light=None):
    G = C.trace(part, C.View(yaw=yaw, pitch=pitch, size=size), size=size, light=light)
    rgb = R.shade(G, skin) * 255
    alb = R.albedo(G, skin) * 255
    Nv = G["Nv"].copy()
    Nv[..., 1] *= -1                     # pydraw.gbuf normals: y down
    d = np.where(G["hit"], G["depth"], np.nan)
    if np.isfinite(d).any():
        lo, hi = np.nanmin(d), np.nanmax(d)
        dn = np.where(G["hit"], .5 - .1 * (d - lo) / max(hi - lo, 1e-6), 1.0)
    else:
        dn = np.ones_like(G["depth"])
    L = np.asarray(G["light"], float)
    lightmap = np.clip((G["Nv"] * L).sum(-1) * .5 + .5, 0, 1) * G["hit"]
    return dict(rgb=rgb.astype(np.float32), albedo=alb.astype(np.float32),
                value=(rgb @ np.array((.3, .59, .11))).astype(np.float32) / 255,
                mat=G["mat"], part=G["mat"].astype(np.int16), hit=G["hit"], depth=dn.astype(np.float32),
                normal=Nv.astype(np.float32), lightmap=lightmap.astype(np.float32),
                shadow=(1 - G["shadow"]).astype(np.float32) * G["hit"], lm2d=G["lm2d"])


# material -> the pixel renderer's people part ids (pydraw.concepts.people.PARTS), so formlight / gbuf / outlines see
# the same parts the old drawer wrote
_PX_PART = {C.SKIN: 14, C.LID: 100, C.LIP: 100, C.SCLERA: 100, C.IRIS: 100, C.PUPIL: 100, C.CORNEA: 100, C.LASH: 100,
            C.BROW: 100, C.TEETH: 100, C.MOUTH: 100, C.NAIL: 14, C.HAIR: 1, C.CLOTH: 2, C.CLOTH2: 3, C.SHOE: 4}


def paste(cv, rgb, alpha, x0, y0, obj_id=None, mats=None):
    """write a sprite (from sprite()) into a pydraw Canvas at its top-left (x0, y0): colour, object id and the
    people part per pixel (mats = the reduced material map, optional). Not called by the main path until wired."""
    H, W = alpha.shape
    oid = obj_id if obj_id is not None else getattr(cv, "cur_id", None)
    for j in range(H):
        y = y0 + j
        if y < 0 or y >= cv.h or (getattr(cv, "clip_y", None) is not None and y >= cv.clip_y):
            continue
        row = cv.px[y]
        for i in range(W):
            x = x0 + i
            if x < 0 or x >= cv.w or not alpha[j, i]:
                continue
            row[x] = [int(v) for v in rgb[j, i]]
            if oid is not None:
                cv.ids[y][x] = oid
            if cv.part is not None and mats is not None:
                cv.part[y][x] = _PX_PART.get(int(mats[j, i]), 14)
