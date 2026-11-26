"""Imagination engine (3D side): impossible pictures from signed-distance fields. Pure code, no learned weights.

Every rule here works on a model's list of SDF parts, so it applies to ANY concept (hand-made model or generator
family) rather than to named prompts:
  - skins:     "X made of Y" / "a Y X" -> X's geometry, Y's material (colour, gloss, texture, surface detail: cheese
               holes, chocolate drips, knit stitches, wood grain, marble veins, ice cracks, cloud puffs, lego voxels...)
  - morph:     "X shaped like Y" -> Y's body with X's function parts (spout, door, windows) moved onto Y's surface
  - chimeras:  griffin, centaur, mermaid, "a cat with butterfly wings", "a fish with legs": parts cut out of one
               family model (by region, using the eyes to find the head) and grafted onto another
  - surreal:   things on an animal's back, floating islands, upside-down and melting things
The parser side (pydraw/imagine.py) decides WHAT to do; this module only transforms parts.
"""
import math
import numpy as np

from . import sdf as S
from .models import Part, V, MODELS


# ------------------------------------------------------------------ part utilities
def clone(pt, fn=None, color=None, **kw):
    q = Part(fn or pt.fn, pt.color if color is None else color, k=pt.k, spec=pt.spec, rough=pt.rough, tex=pt.tex,
             emit=getattr(pt, "emit", 0.0), pat=getattr(pt, "pat", None))
    q.metal = getattr(pt, "metal", 0.0)
    q.glass = getattr(pt, "glass", 0.0)
    for k, v in kw.items():
        setattr(q, k, v)
    return q


def union(parts):
    def f(p):
        d = None
        for pt in parts:
            e = pt.fn(p)
            d = e if d is None else S.smin(d, e, pt.k)
        return d
    return f


def moved(parts, offset=(0, 0, 0), scale=1.0, yaw=0.0, flip=False, sxyz=None):
    """Parts translated / uniformly scaled / turned about y (and optionally flipped upside down about y=.5*scale).
    sxyz: a mild non-uniform scale (the SDF is divided by the largest factor -> an under-estimate, safe to march)."""
    o = np.asarray(offset, np.float32)
    s = np.asarray(sxyz if sxyz is not None else (scale, scale, scale), np.float32)
    smin_ = float(s.min())
    out = []
    for pt in parts:
        def fn(p, _f=pt.fn):
            q = (p - o)
            if yaw:
                q = S.rot_y(q, -yaw)
            q = q / s
            if flip:
                q = q.copy()
                q[:, 1] = 1.0 - q[:, 1]
            return _f(q.astype(np.float32)) * smin_
        tex = pt.tex
        if callable(tex):
            def tex(q, base, seed, _t=pt.tex):
                q2 = q - o
                if yaw:
                    q2 = S.rot_y(q2, -yaw)
                q2 = q2 / s
                if flip:
                    q2 = q2.copy()
                    q2[:, 1] = 1.0 - q2[:, 1]
                return _t(q2, base, seed)
        out.append(clone(pt, fn=fn, k=pt.k * smin_, tex=tex))
    return out


def clipped(parts, region, keep="out", soft=0.0):
    """Cut parts with a region SDF: keep="out" removes what is inside the region, keep="in" keeps only that."""
    out = []
    for pt in parts:
        if keep == "out":
            fn = lambda p, _f=pt.fn: np.maximum(_f(p), -region(p))
        else:
            fn = lambda p, _f=pt.fn: np.maximum(_f(p), region(p))
        out.append(clone(pt, fn=fn))
    return out


def lum(c):
    c = np.asarray(c, float)
    return float(.3 * c[0] + .59 * c[1] + .11 * c[2])


_STATS = {}


def analyze(parts, aspect=1.0, n=30, bounds=None):
    """Sample a grid around the model: per part volume (share of inside points it owns), centroid and bbox of the
    points within half a cell of the part (so thin parts and small eyes are seen), the union's bbox, eye positions
    (tiny dark glossy parts) and the biggest part ("body"). Cached per parts list."""
    key = (id(parts), bounds)
    if key in _STATS and _STATS[key][0] is parts:
        return _STATS[key][1]
    if bounds is None:
        w = max(aspect, .6) * .5 + .35
        bounds = ((-w, w), (-.25, 1.45), (-w * .9, w * .9))
    (x0, x1), (y0, y1), (z0, z1) = bounds
    xs = np.linspace(x0, x1, n)
    ys = np.linspace(y0, y1, n)
    zs = np.linspace(z0, z1, max(12, n * 3 // 4))
    cell = np.array([xs[1] - xs[0], ys[1] - ys[0], zs[1] - zs[0]])
    eps = .5 * float(np.linalg.norm(cell))
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
    P = np.stack([X.ravel(), Y.ravel(), Z.ravel()], -1).astype(np.float32)
    ds = np.stack([np.asarray(pt.fn(P), float) for pt in parts], -1)
    du = union(parts)(P)
    inside = du < 0
    own = ds.argmin(-1)
    res = {"parts": [], "inside": int(inside.sum()), "eps": eps}
    tot = max(1, inside.sum())
    for j, pt in enumerate(parts):
        m = inside & (own == j)
        m2 = ds[:, j] < eps
        if m2.sum() == 0:
            res["parts"].append(dict(vol=0.0, c=np.zeros(3), lo=np.zeros(3), hi=np.zeros(3), n=0))
            continue
        # rule: inside points give the extent (SDFs may under-estimate, so "near" can reach far); thin parts with
        # no inside sample fall back to the near-surface points
        m3 = ds[:, j] < 0
        q = P[m3] if m3.sum() >= 3 else P[m2]
        pad = cell * .5 if m3.sum() >= 3 else -cell * .25
        res["parts"].append(dict(vol=m.sum() / tot, c=q.mean(0), lo=q.min(0) - pad, hi=q.max(0) + pad, n=int(m2.sum())))
    live = [s_ for s_ in res["parts"] if s_["n"]]
    if live:
        res["lo"] = np.min([s_["lo"] for s_ in live], 0)
        res["hi"] = np.max([s_["hi"] for s_ in live], 0)
        res["c"] = P[inside].mean(0) if inside.any() else np.mean([s_["c"] for s_ in live], 0)
    else:
        res["lo"], res["hi"], res["c"] = np.array([-.5, 0, -.3]), np.array([.5, 1, .3]), np.array([0, .5, 0])
    eyes = []
    for j, pt in enumerate(parts):
        st = res["parts"][j]
        if st["n"] == 0 or st["vol"] > .02:
            continue
        ext = st["hi"] - st["lo"]
        if max(ext[0], ext[1]) > .2:
            continue
        if lum(pt.color) < 70 and pt.spec >= .45:
            eyes.append(st)
    if eyes:   # rule: the eyes are the highest cluster of small dark glossy parts (not a belt buckle)
        ytop = max(e["c"][1] for e in eyes)
        eyes = [e for e in eyes if e["c"][1] > ytop - .08]
    res["eyes"] = np.array([e["c"] for e in eyes]) if eyes else None
    res["eye_span"] = max([max(e["hi"][0] - e["lo"][0], e["hi"][2] - e["lo"][2]) for e in eyes]) if eyes else 0.0
    order = np.argsort([-s["vol"] for s in res["parts"]])
    res["body"] = int(order[0])
    _STATS[key] = (parts, res)
    return res


def probe(fn, origin, direction, tmax=3.0):
    """Sphere-trace one ray; returns the hit point or None."""
    o = np.asarray(origin, np.float32)[None, :]
    d = np.asarray(direction, np.float32)
    d = d / np.linalg.norm(d)
    t = 0.0
    for _ in range(200):
        p = o + d[None, :] * t
        e = float(fn(p.astype(np.float32))[0])
        if e < 1e-3:
            return p[0]
        t += max(e * .8, 1e-3)
        if t > tmax:
            return None
    return None


def top_at(fn, x, z, ytop=2.5):
    h = probe(fn, (x, ytop, z), (0, -1, 0), ytop + .5)
    return None if h is None else float(h[1])


def head_center(st):
    """Head position from the eyes (mean of the eye parts, moved to the midline and a bit back)."""
    e = st["eyes"]
    if e is None or not len(e):
        return None
    c = e.mean(0).copy()
    c[2] = 0.0
    return c


# ------------------------------------------------------------------ material textures (callable tex)
def _smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _lin(c):
    return (np.asarray(c, float) / 255.0) ** 2.2


def _thin_glow(fn, amount):
    """rule (translucency hint): thin parts of glass / ice / jelly glow brighter, as light passes through them.
    Thickness is read from the part's own SDF a short way inside the surface."""
    def g(q, a):
        e = 2e-3
        k = np.array([[1, -1, -1], [-1, -1, 1], [-1, 1, -1], [1, 1, 1]], np.float32)
        n = sum(kk[None, :] * fn((q + kk * e).astype(np.float32))[:, None] for kk in k)
        n = n / np.maximum(S.length(n)[:, None], 1e-9)
        inner = fn((q - n * .07).astype(np.float32))
        thin = np.clip(1 + inner / .07, 0, 1)   # 1 = thin (inner point already outside), 0 = thick
        return a * (1 + amount * thin[:, None])
    return g


def thin_glow_tex(fn, amount):
    g = _thin_glow(fn, amount)
    return lambda q, base, seed: g(q, base[None, :] * np.ones((len(q), 1)))


def tex_knit(c2=None, scale=1.0):
    K = 26.0 * scale

    def t(q, base, seed):
        u = (q[:, 0] + .65 * q[:, 2]) * K
        v = q[:, 1] * K * 1.35
        fu = (u % 1.0) - .5
        fv = (v % 1.0) - .5
        # rule: a knit stitch is a V of two leaning loops; brightness peaks along each loop's ridge
        a = np.abs(fu)
        ridge = 1 - np.clip(np.abs((fv + .1) - (a * 1.3 - .35)) * 3.2, 0, 1)
        gap = _smooth(.38, .5, a)
        sh = (.5 + .6 * ridge) * (1 - .45 * gap)
        col = base[None, :] * sh[:, None]
        if c2 is not None:
            row = np.floor(v / 5).astype(np.int64) % 2 == 1
            col[row] = _lin(c2)[None, :] * sh[row][:, None]
        return col
    return t


def tex_wood(light=(205, 150, 95), dark=(125, 78, 42)):
    def t(q, base, seed):
        n = S.fbm(q * np.array([1.5, 6, 1.5], np.float32), 3, seed)
        r = (q[:, 0] * 1.0 + q[:, 2] * .6) * 22 + n * 5
        g = .5 + .5 * np.sin(r)
        g = g ** 3
        fine = S.noise3(q * np.array([60, 4, 60], np.float32), seed + 3)
        c = _lin(light)[None, :] * (1 - g[:, None]) + _lin(dark)[None, :] * g[:, None]
        return c * (.88 + .2 * fine[:, None])
    return t


def tex_marble(vein=(110, 110, 125)):
    def t(q, base, seed):
        w = (q[:, 0] + .7 * q[:, 1] + .3 * q[:, 2]) * 7 + 5 * S.fbm(q * 3, 4, seed)
        v = np.abs(np.sin(w))
        m = 1 - _smooth(.0, .12, v)
        c = base[None, :] * (.95 + .08 * S.noise3(q * 20, seed)[:, None])
        return c * (1 - m[:, None] * .8) + _lin(vein)[None, :] * m[:, None] * .8
    return t


def tex_ice():
    def t(q, base, seed):
        f1, f2, _ = S.worley(q * 7, seed)
        crack = 1 - _smooth(.0, .05, f2 - f1)
        frost = _smooth(.55, .8, S.fbm(q * 5, 3, seed + 2))
        c = base[None, :] * (.9 + .2 * S.noise3(q * 9, seed)[:, None])
        w = np.clip(crack * .8 + frost * .5, 0, 1)[:, None]
        return c * (1 - w) + np.array([.95, .98, 1.0]) * w * 1.2
    return t


def tex_cheese():
    def t(q, base, seed):
        n = S.noise3(q * 30, seed)
        return base[None, :] * (.92 + .14 * n[:, None])
    return t


def tex_coat(top_color, base_color, drip_fn, sprinkles=False):
    """A coating (frosting / chocolate / icing) over the top with drips; colour only (the geometry swells in geo)."""
    def t(q, base, seed):
        m = drip_fn(q)
        c = _lin(base_color)[None, :] * (.92 + .12 * S.noise3(q * 25, seed)[:, None])
        top = _lin(top_color)[None, :] * np.ones((len(q), 1))
        out = c * (1 - m[:, None]) + top * m[:, None]
        if sprinkles:
            f1, f2, cid = S.worley(q * 40, seed + 5)
            sp = (f1 < .22) & (m > .5)
            pal = np.array([_lin(x) for x in ((240, 70, 90), (250, 220, 60), (80, 170, 240), (120, 210, 110), (250, 250, 250))])
            out[sp] = pal[(cid[sp] * 5).astype(int) % 5]
        return out
    return t


def tex_bread():
    def t(q, base, seed):
        n = S.fbm(q * 14, 3, seed)
        pores = S.noise3(q * 70, seed + 1) > .78
        top = np.clip((q[:, 1] - .3) * 1.4, 0, 1)
        c = base[None, :] * (1.05 - .4 * top[:, None]) * (.85 + .3 * n[:, None])
        c[pores] *= .7
        return c
    return t


def tex_chips(chip=(70, 40, 22)):
    def t(q, base, seed):
        f1, _, cid = S.worley(q * 9, seed)
        m = (f1 < .2) & (cid > .4)
        c = base[None, :] * (.85 + .25 * S.fbm(q * 12, 3, seed)[:, None])
        c[m] = _lin(chip)
        return c
    return t


def tex_spiral(c2=(250, 250, 250), turns=7):
    def t(q, base, seed):
        a = np.arctan2(q[:, 2], q[:, 0]) / (2 * math.pi)
        s = np.sin((q[:, 1] * turns + a * 2) * 2 * math.pi)
        m = (s > .25).astype(float)
        return base[None, :] * (1 - m[:, None]) + _lin(c2)[None, :] * m[:, None]
    return t


def tex_lava():
    def t(q, base, seed):
        f1, f2, _ = S.worley(q * 6 + .4 * S.noise3(q * 8, seed)[:, None], seed)
        crack = 1 - _smooth(.0, .09, f2 - f1)
        crust = np.array([.03, .025, .025]) * (.7 + .6 * S.noise3(q * 20, seed)[:, None])
        hot = np.array([1.6, .45, .05]) * (.8 + .4 * S.noise3(q * 5, seed + 1)[:, None])
        return crust * (1 - crack[:, None]) + hot * crack[:, None]
    return t


def tex_fire():
    def t(q, base, seed):
        n = S.fbm(q * np.array([5, 2.5, 5], np.float32) - np.array([0, 1, 0], np.float32), 3, seed)
        h = np.clip(q[:, 1] * 1.15 - .1 + .5 * (n - .5), 0, 1)
        c0, c1, c2 = np.array([1.0, .6, .08]), np.array([.9, .18, .02]), np.array([.45, .03, .02])
        a = np.clip(h * 2, 0, 1)[:, None]
        b = np.clip(h * 2 - 1, 0, 1)[:, None]
        return (c0 * (1 - a) + c1 * a) * (1 - b) + c2 * b
    return t


def tex_rainbow():
    pal = [(230, 60, 60), (245, 150, 50), (245, 220, 60), (90, 190, 90), (70, 140, 230), (140, 90, 210)]

    def t(q, base, seed):
        k = np.clip((q[:, 1] * 6).astype(int), 0, 5)
        return np.array([_lin(c) for c in pal])[k]
    return t


def tex_bricks():
    def t(q, base, seed):
        row = np.floor(q[:, 1] * 18)
        u = (q[:, 0] + q[:, 2]) * 9 + (row % 2) * .5
        mortar = ((q[:, 1] * 18) % 1 < .14) | ((u % 1) < .07)
        c = base[None, :] * (.8 + .35 * S._hash(np.floor(u).astype(np.int64), row.astype(np.int64), np.zeros(len(q), np.int64) + 3, seed)[:, None])
        c[mortar] = _lin((215, 210, 195))
        return c
    return t


def tex_flowers(base_green=(70, 130, 55)):
    pal = [(250, 250, 245), (245, 210, 60), (235, 110, 150), (190, 120, 230), (240, 120, 70)]

    def t(q, base, seed):
        f1, _, cid = S.worley(q * 16, seed)
        m = f1 < .3
        c = _lin(base_green)[None, :] * (.6 + .7 * S.fbm(q * 18, 3, seed)[:, None])
        c[m] = np.array([_lin(x) for x in pal])[(cid[m] * 5).astype(int) % 5]
        return c
    return t


def tex_leaves():
    def t(q, base, seed):
        n = S.fbm(q * 18, 3, seed)
        return base[None, :] * (.55 + .8 * n[:, None]) * np.array([1, 1.05, .9])
    return t


def tex_noise(amount=.15, freq=12):
    def t(q, base, seed):
        return base[None, :] * (1 - amount / 2 + amount * S.noise3(q * freq, seed)[:, None])
    return t


def tex_weave():
    def t(q, base, seed):
        u = (q[:, 0] + .6 * q[:, 2]) * 30
        v = q[:, 1] * 30
        over = ((np.floor(u) + np.floor(v)) % 2 == 0)
        f = np.where(over, np.abs((u % 1) - .5), np.abs((v % 1) - .5))
        return base[None, :] * (1.1 - .6 * f[:, None] ** 1.5)
    return t


def tex_facets(base_col):
    """rule (papercraft / low poly): each lattice cell of a coarse grid is one flat-looking facet of slightly
    different brightness."""
    def t(q, base, seed):
        c = np.floor(q * 7).astype(np.int64)
        h = S._hash(c[:, 0], c[:, 1], c[:, 2], seed)
        return base[None, :] * (.82 + .3 * h[:, None])
    return t


# ------------------------------------------------------------------ geometric surface detail (fn wrappers)
def geo_holes(fn, cell=.13, rmax=.045, density=.55, seed=3):
    """Swiss-cheese holes: one jittered sphere per lattice cell (kept inside its cell -> exact under-estimate)."""
    def f(p):
        d = fn(p)
        c = np.floor(p / cell)
        ci = c.astype(np.int64)
        j = np.stack([S._hash(ci[:, 0], ci[:, 1], ci[:, 2], seed + k) for k in range(4)], -1)
        cen = (c + .5 + (j[:, :3] - .5) * .25) * cell
        r = rmax * (.45 + .55 * j[:, 3]) * (j[:, 3] > (1 - density))
        h = r - S.length(p - cen)
        return np.maximum(d, h)
    return f


def geo_bumps(fn, amp=.02, freq=12.0, seed=0):
    return lambda p: fn(p) * .8 - amp * (S.fbm(p * freq, 3, seed) - .35)


def geo_puffs(fn, amp=.07, seed=0):
    """Cloud / topiary puffs: big rounded lumps from cellular noise, plus a little fine fluff."""
    def f(p):
        d = fn(p)
        f1, _, _ = S.worley(p * 7, seed)
        return d * .75 - amp * (1 - np.clip(f1 * 1.6, 0, 1)) - .012 * S.noise3(p * 28, seed)
    return f


def geo_swell(fn, mask, amp=.014):
    return lambda p: fn(p) - amp * mask(p)


def drip_mask(ytop, depth=.2, n=14, seed=1):
    """Coating mask: 1 above a wavy line under the top, with rounded drips running down."""
    def m(q):
        a = np.arctan2(q[:, 2], q[:, 0]) / (2 * math.pi) * n + 2 * (q[:, 0] + q[:, 2])
        ia = np.floor(a)
        fa = a - ia
        L = depth * (.4 + 1.2 * S._hash(ia.astype(np.int64), np.zeros(len(q), np.int64), np.zeros(len(q), np.int64), seed))
        w = .3
        prof = L * np.sqrt(np.clip(1 - ((fa - .5) / w) ** 2, 0, 1))
        line = ytop - depth * .45 - prof + .015 * np.sin(a * 6.3)
        return _smooth(-.01, .01, q[:, 1] - line)
    return m


def geo_voxel(fn, s=.075, studs=True):
    """rule (lego / minecraft / pixelated): the shape becomes a stack of cubes on a lattice; cells whose centre is
    inside the original shape are filled. Under-estimate: an empty cell is at least its own face distance away."""
    def f(p):
        c = (np.floor(p / s) + .5) * s
        fill = fn(c.astype(np.float32)) < 0
        q = np.abs(p - c)
        box = S.rbox(p - c, np.zeros(3), (s * .49, s * .49, s * .49), s * .08)
        if studs:
            up = (np.floor(p / s) + .5) * s + np.array([0, s, 0], np.float32)
            top_free = fn(up.astype(np.float32)) >= 0
            st = S.cylinder(p - c, np.array([0, s * .55, 0], np.float32), s * .22, s * .08, s * .02)
            box = np.where(top_free, np.minimum(box, st), box)
        bnd = s * .5 - q.max(-1)
        empty = np.maximum(np.maximum(bnd, .03 * s), fn(p) - .9 * s)
        return np.where(fill, box, empty)
    return f


def geo_lowpoly(fn, s=.09):
    """rule (origami / papercraft / low poly): the SDF is sampled on a coarse lattice and interpolated linearly,
    which flattens curved surfaces into facets with creases."""
    def f(p):
        g = p / s
        i = np.floor(g)
        t = g - i
        acc = 0
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    w = (t[:, 0] if dx else 1 - t[:, 0]) * (t[:, 1] if dy else 1 - t[:, 1]) * (t[:, 2] if dz else 1 - t[:, 2])
                    acc = acc + w * fn(((i + np.array([dx, dy, dz])) * s).astype(np.float32))
        return acc * .8
    return f


def geo_melt(fn, amount=.35, floor=0.0):
    """rule (Dali): melting = the upper part sags down and spreads, pooling on the ground. Domain warp: a point at
    height y samples the shape higher up (stretching it down), more toward the edges."""
    def f(p):
        q = p.copy()
        r = np.sqrt(q[:, 0] ** 2 + q[:, 2] ** 2)
        sag = amount * np.clip(1 - q[:, 1], 0, 1) ** 1.5
        q[:, 1] = q[:, 1] + sag * (.6 + .6 * S.noise3(p * np.array([5, 1, 5], np.float32), 4))
        q[:, 0] = q[:, 0] / (1 + .6 * sag)
        q[:, 2] = q[:, 2] / (1 + .6 * sag)
        return fn(q.astype(np.float32)) * .55
    return f


# ------------------------------------------------------------------ skins
# A skin is (colour, spec, rough, emit, tex-maker, geo-maker, keep_eyes, extra). Colours are sRGB.
def _skin(color, spec=.2, rough=.5, emit=0.0, tex=None, geo=None, eyes="same", tint=True, glow=0.0, details=None, metal=0.0,
          glass=0.0):
    return dict(color=color, spec=spec, rough=rough, emit=emit, tex=tex, geo=geo, eyes=eyes, tint=tint, glow=glow,
                details=details, metal=metal, glass=glass)


SKINS = {
    "cheese": _skin((246, 196, 72), spec=.25, rough=.45, tex=lambda c, st: tex_cheese(),
                    geo=lambda fn, st, k: geo_holes(fn, seed=3 + k)),
    "chocolate": _skin((98, 56, 30), spec=.55, rough=.25, tex="coat:(62,34,20)",
                       geo="coat"),
    "white chocolate": _skin((240, 228, 205), spec=.5, rough=.3, tex="coat:(120,70,38)", geo="coat"),
    "cake": _skin((238, 205, 150), spec=.15, rough=.7, tex="coat:(248,170,200):sprinkles", geo="coat"),
    "frosting": _skin((248, 190, 210), spec=.3, rough=.5, tex="coat:(250,250,250)", geo="coat"),
    "ice cream": _skin((250, 200, 215), spec=.3, rough=.6, tex="coat:(250,245,235)", geo="coat"),
    "candy": _skin((240, 90, 130), spec=.85, rough=.08, tex=lambda c, st: tex_spiral((250, 250, 250))),
    "gingerbread": _skin((175, 105, 55), spec=.15, rough=.8, tex=lambda c, st: tex_noise(.2, 25), details=(252, 250, 245)),
    "bread": _skin((200, 130, 62), spec=.12, rough=.8, tex=lambda c, st: tex_bread()),
    "cookie": _skin((205, 150, 85), spec=.1, rough=.85, tex=lambda c, st: tex_chips()),
    "jelly": _skin((170, 25, 50), spec=.9, rough=.05, emit=.1, glow=.8, glass=.7),
    "honey": _skin((180, 105, 15), spec=.9, rough=.08, emit=.1, glow=.6, glass=.5),
    "sugar": _skin((250, 250, 250), spec=.3, rough=.6, tex=lambda c, st: tex_noise(.12, 60)),
    "marshmallow": _skin((252, 240, 245), spec=.1, rough=.9, geo=lambda fn, st, k: geo_bumps(fn, .012, 6, k)),
    "glass": _skin((70, 105, 120), spec=1.0, rough=.03, emit=.0, glow=.6, tint=False, glass=.9),
    "crystal": _skin((185, 150, 235), spec=1.0, rough=.04, emit=.1, glow=.8, glass=.5, tex=lambda c, st: tex_facets(c),
                     geo=lambda fn, st, k: geo_lowpoly(fn, .1)),
    "ice": _skin((120, 160, 185), spec=.9, rough=.1, emit=.05, glow=.6, glass=.55, tex=lambda c, st: tex_ice()),
    "water": _skin((45, 95, 150), spec=1.0, rough=.04, emit=.05, glow=.6, glass=.8, geo=lambda fn, st, k: geo_bumps(fn, .006, 9, k)),
    "bubble": _skin((120, 135, 150), spec=1.0, rough=.03, emit=.05, glow=.6, glass=.9, tex=lambda c, st: tex_rainbow()),
    "gold": _skin((230, 170, 60), spec=.95, rough=.12, tint=False, metal=1.0),
    "silver": _skin((215, 218, 226), spec=.95, rough=.1, tint=False, metal=1.0),
    "metal": _skin((185, 190, 200), spec=.9, rough=.16, tint=False, metal=.8),
    "bronze": _skin((175, 105, 50), spec=.85, rough=.18, tint=False, metal=.9),
    "copper": _skin((205, 110, 65), spec=.9, rough=.15, tint=False, metal=.9),
    "chrome": _skin((235, 238, 242), spec=1.0, rough=.04, tint=False, metal=1.0),
    "rust": _skin((150, 75, 40), spec=.15, rough=.9, tex=lambda c, st: tex_noise(.4, 18)),
    "stone": _skin((165, 162, 152), spec=.08, rough=.92, tex=lambda c, st: tex_noise(.3, 9), tint=False,
                   geo=lambda fn, st, k: geo_bumps(fn, .006, 14, k)),
    "marble": _skin((225, 222, 215), spec=.5, rough=.2, tex=lambda c, st: tex_marble((80, 80, 95)), tint=False),
    "jade": _skin((90, 170, 120), spec=.7, rough=.15, emit=.12, glow=.7, tex=lambda c, st: tex_marble((40, 110, 70)), tint=False),
    "clay": _skin((195, 105, 65), spec=.08, rough=.92, tex=lambda c, st: tex_noise(.12, 20), tint=False),
    "porcelain": _skin((246, 246, 248), spec=.8, rough=.1, tint=False, details=(40, 75, 165)),
    "wood": _skin((185, 130, 80), spec=.25, rough=.55, tex=lambda c, st: tex_wood(), tint=False),
    "bamboo": _skin((200, 190, 110), spec=.3, rough=.5, tex=lambda c, st: tex_wood((215, 205, 125), (150, 140, 70)), tint=False),
    "wicker": _skin((200, 160, 100), spec=.1, rough=.85, tex=lambda c, st: tex_weave(), tint=False),
    "straw": _skin((220, 190, 110), spec=.08, rough=.9, tex=lambda c, st: tex_weave(), tint=False),
    "paper": _skin((246, 243, 236), spec=.05, rough=.95, tex=lambda c, st: tex_facets(c), geo=lambda fn, st, k: geo_lowpoly(fn, .1)),
    "cardboard": _skin((190, 150, 100), spec=.05, rough=.95, tex=lambda c, st: tex_facets(c), geo=lambda fn, st, k: geo_lowpoly(fn, .1)),
    "plastic": _skin((230, 60, 50), spec=.7, rough=.15),
    "lego": _skin((225, 45, 40), spec=.6, rough=.2, geo=lambda fn, st, k: geo_voxel(fn, .085, True)),
    "voxel": _skin((110, 170, 80), spec=.1, rough=.8, geo=lambda fn, st, k: geo_voxel(fn, .085, False), tex=lambda c, st: tex_facets(c)),
    "balloon": _skin((235, 60, 80), spec=.95, rough=.08, geo=lambda fn, st, k: (lambda p: fn(p) - .03)),
    "rubber": _skin((240, 200, 40), spec=.7, rough=.25),
    "knit": _skin((205, 60, 70), spec=.05, rough=.95, eyes="button", geo=lambda fn, st, k: (lambda p: fn(p) - .008),
                  tex="knit"),
    "felt": _skin((210, 90, 90), spec=.03, rough=1.0, eyes="button", tex=lambda c, st: tex_noise(.25, 60)),
    "plush": _skin((205, 160, 120), spec=.05, rough=.95, eyes="button", tex=lambda c, st: tex_noise(.3, 45),
                   geo=lambda fn, st, k: (lambda p: fn(p) - .012)),
    "fur": _skin((180, 130, 90), spec=.05, rough=.95, eyes="keep", tex=lambda c, st: tex_noise(.35, 50)),
    "leather": _skin((120, 70, 40), spec=.45, rough=.35, tex=lambda c, st: tex_noise(.15, 40)),
    "denim": _skin((60, 90, 150), spec=.05, rough=.9, tex=lambda c, st: tex_weave()),
    "cloud": _skin((250, 251, 254), spec=.0, rough=1.0, emit=.32, eyes="keep", geo=lambda fn, st, k: geo_puffs(fn, .075, k), tint=False),
    "smoke": _skin((150, 150, 158), spec=.0, rough=1.0, emit=.15, geo=lambda fn, st, k: geo_puffs(fn, .06, k)),
    "snow": _skin((245, 248, 252), spec=.1, rough=.8, emit=.1, tex=lambda c, st: tex_noise(.08, 40), tint=False,
                  geo=lambda fn, st, k: geo_bumps(fn, .008, 10, k)),
    "sand": _skin((222, 196, 140), spec=.03, rough=1.0, tex=lambda c, st: tex_noise(.25, 80), tint=False,
                  geo=lambda fn, st, k: geo_bumps(fn, .005, 20, k)),
    "leaves": _skin((70, 135, 55), spec=.08, rough=.9, eyes="keep", tex=lambda c, st: tex_leaves(), geo=lambda fn, st, k: geo_puffs(fn, .03, k)),
    "moss": _skin((95, 140, 50), spec=.05, rough=.95, tex=lambda c, st: tex_leaves(), geo=lambda fn, st, k: geo_bumps(fn, .012, 25, k)),
    "flowers": _skin((70, 130, 55), spec=.08, rough=.85, eyes="keep", tex=lambda c, st: tex_flowers(), geo=lambda fn, st, k: geo_puffs(fn, .03, k), tint=False),
    "fire": _skin((255, 150, 40), spec=.0, rough=1.0, emit=.6, tex=lambda c, st: tex_fire(), tint=False,
                  geo=lambda fn, st, k: geo_bumps(fn, .03, 7, k)),
    "lava": _skin((40, 30, 30), spec=.3, rough=.6, emit=.7, tex=lambda c, st: tex_lava(), tint=False,
                  geo=lambda fn, st, k: geo_bumps(fn, .008, 10, k)),
    "neon": _skin((255, 60, 200), spec=.3, rough=.3, emit=.8),
    "light": _skin((255, 235, 160), spec=.2, rough=.4, emit=.85),
    "rainbow": _skin((250, 250, 250), spec=.4, rough=.3, tex=lambda c, st: tex_rainbow(), tint=False),
    "brick": _skin((175, 75, 55), spec=.05, rough=.9, tex=lambda c, st: tex_bricks(), tint=False),
    "bone": _skin((232, 222, 196), spec=.2, rough=.6, tex=lambda c, st: tex_noise(.12, 20), tint=False),
    "coral": _skin((245, 120, 110), spec=.1, rough=.8, geo=lambda fn, st, k: geo_holes(fn, .08, .025, .7, k), tint=False),
    "food": _skin((200, 140, 80), spec=.3, rough=.5, tex=lambda c, st: tex_noise(.18, 20)),
}
# rule: food-family stuff paints with its own pattern when it has one (watermelon stripes, strawberry seeds) -> "food"
# skins built from a model's dominant part are made in derive()


def _resolve_tex(sk, c, st, ytop):
    t = sk["tex"]
    if t is None:
        return None
    if callable(t):
        return t(c, st)
    if t == "knit":
        return tex_knit(None)
    if isinstance(t, str) and t.startswith("coat:"):
        bits = t.split(":")
        top = tuple(int(v) for v in bits[1].strip("()").split(","))
        return tex_coat(top, c, drip_mask(ytop), sprinkles="sprinkles" in bits)
    return None


HARD_SKINS = {"wood", "metal", "gold", "bronze", "stone", "marble", "brick", "rust", "jade", "clay", "chocolate", "ice"}
KEEP_CLOTH = [__import__("os").environ.get("PYDRAW3D_EXP", "").find("keepcloth=0") < 0]


def apply_skin(parts, skin, color=None, aspect=1.0, seed=0, trace=None):
    """Re-skin a model: every part takes the skin's material; X's own colours survive only as brightness (so a
    chocolate house still shows its door and windows); eyes stay readable where the skin says so."""
    sk = SKINS[skin] if isinstance(skin, str) else skin
    st = analyze(parts, aspect)
    base = np.asarray(color if color is not None else sk["color"], float)
    body_l = max(30.0, lum(parts[st["body"]].color))
    ytop = float(st["hi"][1])
    eye_ids = set()
    if st["eyes"] is not None:
        for j, s_ in enumerate(st["parts"]):
            if s_["n"] and s_["vol"] < .02 and (s_["hi"] - s_["lo"]).max() < .18 and any(np.linalg.norm(s_["c"] - e) < .06 for e in st["eyes"]):
                eye_ids.add(j)
    tex = _resolve_tex(sk, tuple(base), st, ytop)
    out = []
    for j, pt in enumerate(parts):
        if j in eye_ids and sk["eyes"] in ("keep", "button"):
            if sk["eyes"] == "button":
                out.append(clone(pt, color=(25, 22, 22) if lum(pt.color) < 128 else (245, 240, 230), spec=.6, rough=.2, tex=None, pat=None))
            else:
                out.append(pt)
            continue
        ext_ = st["parts"][j]["hi"] - st["parts"][j]["lo"]
        if KEEP_CLOTH[0] and isinstance(skin, str) and skin in HARD_SKINS and j != st["body"] and lum(pt.color) > 215 \
                and st["parts"][j]["n"] and ext_.min() < .08 * max(ext_.max(), 1e-6):
            # night wave rule (knob keepcloth=0): a hard material ("a wooden boat", "a metal ship") skins the hull, not
            # a thin pale sheet on it - sails, flags, awnings keep their cloth (the old wooden boat had a wooden sail)
            out.append(pt)
            continue
        small = st["parts"][j]["vol"] < .04 and j != st["body"]
        if sk.get("details") is not None and small:
            c = np.asarray(sk["details"], float)
        elif sk["tint"]:
            # rule: keep the original's light/dark structure as a gentle modulation of the new colour
            k = np.clip((lum(pt.color) / body_l) ** .35, .6, 1.25)
            c = np.clip(base * k, 0, 255)
        else:
            k = np.clip((lum(pt.color) / body_l) ** .25, .75, 1.12)
            c = np.clip(base * k, 0, 255)
        fn = pt.fn
        g = sk["geo"]
        if g == "coat":
            fn = geo_swell(fn, drip_mask(ytop), .012)
        elif callable(g):
            fn = g(fn, st, j)
        t = tex
        if sk["glow"]:
            gl = _thin_glow(pt.fn, sk["glow"])
            t0 = t

            def t(q, b, s_, _t0=t0, _gl=gl):
                a = _t0(q, b, s_) if _t0 is not None else b[None, :] * np.ones((len(q), 1))
                return _gl(q, a)
        np_ = Part(fn, tuple(c), k=pt.k, spec=sk["spec"], rough=sk["rough"], tex=t, emit=sk["emit"], pat=sk.get("pat"))
        np_.metal = sk.get("metal", 0.0)
        np_.glass = sk.get("glass", 0.0)
        out.append(np_)
    if trace is not None:
        trace.append("imagine: re-skinned %d parts with %s" % (len(parts), skin if isinstance(skin, str) else "derived skin"))
    return out


# ------------------------------------------------------------------ deriving a skin from any noun
def model_of(word, color=None):
    """(parts, aspect) for a concept name or any noun the open vocabulary can resolve, else None."""
    from pydraw.registry import CONCEPTS
    name = word
    if name not in MODELS:
        try:
            from pydraw.understanding import match_noun
            h, ln = match_noun(word.split(), 0)
            if h and ln == len(word.split()):
                name = h[0]
        except Exception:
            pass
    if name not in MODELS:
        try:
            from pydraw.open_vocab import resolve, family_model
            r = resolve(word, CONCEPTS)
            if r:
                name = r[0]
            if name not in MODELS and name in CONCEPTS:
                fm = family_model(name)
                if fm:
                    MODELS[name] = fm
        except Exception:
            return None
    if name not in MODELS and name in EXTRA_MODELS:
        fn, aspect = EXTRA_MODELS[name]
        return fn(color, None), aspect
    if name not in MODELS:
        return None
    fn, aspect = MODELS[name]
    col = color if color is not None else (CONCEPTS[name].get("default_color") if name in CONCEPTS else None)
    try:
        return fn(col, None), aspect
    except Exception:
        return None


def _shoe(col, inst=None):
    """A sneaker / boot for imagination use only (morph targets: "a house shaped like a shoe"); toe toward +x."""
    up = col or (60, 110, 200)
    from .models_animals import chain

    def upper(p):
        d = S.smin(S.ellipsoid(p, V(.35, .2, 0), V(.42, .2, .27)), S.rbox(p, V(-.35, .38, 0), (.3, .36, .26), .12), .2)
        d = np.maximum(d, p[:, 1] - .78)
        hole = S.ellipsoid(p, V(-.38, .8, 0), V(.22, .14, .17))
        return np.maximum(d, -hole) * .9

    def sole(p):
        return S.rbox(p, V(0, .06, 0), (.82, .065, .29), .05)

    def laces(p):
        return np.minimum.reduce([S.capsule(p, (x, .41 - (x + .1) * .45, -.17), (x, .41 - (x + .1) * .45, .17), .022)
                                  for x in (-.1, .05, .2)])
    return [Part(upper, up, spec=.25, rough=.5), Part(sole, (245, 245, 240), k=.02, spec=.3, rough=.4),
            Part(laces, (250, 250, 250), spec=.3, rough=.5)]


EXTRA_MODELS = {"shoe": (_shoe, 1.7), "boot": (_shoe, 1.7), "sneaker": (_shoe, 1.7)}


def derive(word, kind, color=None):
    """A skin for a stuff word nobody listed, from its WordNet kind (food / plant / mineral / metal / fabric / animal)
    and its own model's dominant colour and pattern (a car made of watermelon is green with dark stripes)."""
    m = model_of(word)
    col, pat, tex = (200, 160, 110), None, None
    if m:
        parts, asp = m
        st = analyze(parts, asp)
        b = parts[st["body"]]
        col, pat, tex = tuple(b.color), getattr(b, "pat", None), b.tex
    if color is not None:
        col = color
    base = dict(SKINS.get({"food": "food", "plant": "leaves", "mineral": "stone", "metal": "metal", "gem": "crystal",
                           "fabric": "knit", "animal": "fur"}.get(kind, "food"), SKINS["food"]))
    base = dict(base)
    base["color"] = col
    base["tint"] = True
    if kind in ("mineral", "metal", "gem"):
        base["tint"] = False
    if pat and kind in ("food", "animal", "plant"):
        base["pat"] = pat
    if kind == "food" and tex:
        base["tex"] = None
    return base


def skin_parts(parts, skin_name, color, aspect, seed=0, trace=None, word=None, kind=None):
    if skin_name in SKINS:
        out = apply_skin(parts, skin_name, color, aspect, seed, trace)
    else:
        sk = derive(word or skin_name, kind or "food", color)
        out = apply_skin(parts, sk, None, aspect, seed, trace)
        if sk.get("pat"):
            st = analyze(parts, aspect)
            for j, pt in enumerate(out):
                if st["parts"][j]["vol"] > .04:
                    pt.pat = sk["pat"]
    return out


# ------------------------------------------------------------------ entry point from the renderer
# parser material names (pydraw/materials.py) -> skins
OLD_MATERIALS = {"wood": "wood", "glass": "glass", "metal": "metal", "gold": "gold", "bronze": "bronze", "stone": "stone",
                 "marble": "marble", "brick": "brick", "ice": "ice", "paper": "paper", "plastic": "plastic", "rust": "rust",
                 "clay": "clay", "chocolate": "chocolate", "neon": "neon", "rainbow": "rainbow", "leather": "leather",
                 "jade": "jade", "cloudstuff": "cloud", "water": "water", "fire": "fire", "sand": "sand", "leafy": "leaves",
                 "fur": "plush"}


def apply_entity(parts, e, col, aspect, trace=None):
    """Called by plot3d for every placed model whose entity carries a material or an imagination plan."""
    from pydraw.registry import CONCEPTS
    im = e.get("imagine") or {}
    skin = im.get("skin")
    if not skin:
        m = e.get("material")
        if not m or not isinstance(m, str) or m.startswith(("pattern|", "tint|")):
            return parts
        skin = OLD_MATERIALS.get(m)
        if skin == "plush" and CONCEPTS.get(e["concept"], {}).get("animal"):
            return parts   # rule: "a fluffy dog" is a dog with fur, not a plush toy
        if not skin:
            return parts
    from pydraw.understanding import COLORS
    c = COLORS.get(e.get("color")) if (e.get("color") and e.get("color_explicit", True)) else None
    c = im.get("skin_color") or c
    return skin_parts(parts, skin, c, aspect, trace=trace, word=im.get("skin_word"), kind=im.get("skin_kind"))
