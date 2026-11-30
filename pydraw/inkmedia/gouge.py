"""Linocut gouge marks as a carver cuts them (wave 16 plan lane; illustration.md rule 12).

The wave-15 linocut cut the open backdrop as a line screen: full-width stripes at one spacing = a barcode. The carving
guides (handprinted.co.uk, hickmandesign.co.uk) describe something else:
  - every cut is a gouge mark: it enters, widens and leaves - a tapered LENS (wide in the middle, pointed at both ends),
    and its length is the carver's stroke (jittered), never the width of the block
  - the marks follow a flow: on the ground they run along the perspective contours (iso-depth lines of the ground plane:
    level, closer and shorter toward the horizon); in an open sky they sweep in long arcs ("lines sweeping across an open
    sky"); water keeps level, slightly waving cuts
  - tone = cut density and width: a light area is cleared with many wide cuts (or left paper with a few standing black
    lenses), a dark area is black with a few fine cuts
  - the marks thin out toward the subject (the carver clears round the figure and keeps the busy cutting away from it);
    occasional uncut peaks are left only far from it
lenses(gb, D, seed) -> (black, white, M): black lenses to print, white lenses cut out, M = where this carving applies.
Knob (PYDRAW_EXP): lino_lens (on via plan16=1).
"""
import numpy as np
from scipy import ndimage

from .common import noise, smoothstep

_DISCS = {}


def _disc(r):
    k = max(.5, round(r * 2) / 2)
    if k not in _DISCS:
        n = int(np.ceil(k))
        yy, xx = np.mgrid[-n:n + 1, -n:n + 1]
        m = xx * xx + yy * yy <= k * k + .25
        _DISCS[k] = (yy[m], xx[m])
    return _DISCS[k]


def _stamp(S, px, py, rad):
    """union of discs (px, py, rad) -> bool SxS (grouped by radius, vectorised)"""
    out = np.zeros(S * S, bool)
    rk = np.maximum(.5, np.round(rad * 2) / 2)
    for r in np.unique(rk):
        sel = rk == r
        oy, ox = _disc(r)
        X = np.round(px[sel])[:, None].astype(np.int64) + ox[None]
        Y = np.round(py[sel])[:, None].astype(np.int64) + oy[None]
        ok = (X >= 0) & (X < S) & (Y >= 0) & (Y < S)
        out[(Y * S + X)[ok]] = True
    return out.reshape(S, S)


def _marks(S, cx, cy, dx, dy, L, w, K=None):
    """lenses: centre, unit direction, length, max width -> sample points + radii (sampled every ~.7 px: solid cuts)"""
    if K is None:
        K = int(np.clip((L.max() if len(L) else 1) / .7, 8, 400))
    t = np.linspace(-.5, .5, K, dtype=np.float32)
    prof = np.sqrt(np.clip(1 - (2 * t) ** 2, 0, 1)) ** 1.3          # pointed ends, full in the middle
    px = cx[:, None] + dx[:, None] * L[:, None] * t[None]
    py = cy[:, None] + dy[:, None] * L[:, None] * t[None]
    rad = (w[:, None] / 2) * prof[None]
    keep = rad > .35
    return px[keep], py[keep], rad[keep]


def lenses(gb, D, seed=0, sp=7.0, D_raw=None):
    obj = gb["obj"]
    S = obj.shape[0]
    sc = S / 512.0
    rng = np.random.default_rng(seed + 501)
    hz = float(gb.get("horizon", S * .5))
    bg = obj == 0
    sky = bg & (np.arange(S)[:, None] < hz).repeat(S, 1)
    ground = bg & ~sky
    if "mat" in gb and "layer" in gb:
        # only open sky and open ground are swept / carved on the flow; walls, far scenery, rooms keep the old cutting
        from ..gbuf import MAT
        mat, lay = gb["mat"], gb["layer"]
        sky = sky & ((lay == 1) | np.isin(mat, [MAT["sky"], MAT["cloud"]]))
        ground = ground & np.isin(mat, [MAT[n] for n in ("grass", "soil", "sand", "snow", "water", "ice", "road", "ground", "floor", "wood")])
        scene = gb.get("scene") or {}
        if scene.get("place") == "studio" or scene.get("framing") == "close" or scene.get("shot") == "close":
            ground = ground & ~np.isin(mat, [MAT["floor"], MAT["wood"]])   # a portrait's backdrop is a wall, not a floor
    if "mat" in gb:   # the moon, the sun, lamps: never carved over (the old cut keeps them)
        from ..gbuf import MAT as _M2
        dark_sky = (gb.get("scene") or {}).get("time") in ("night", "midnight") or (sky.any() and float(np.median(D[sky])) > .45)
        lit = np.isin(gb["mat"], [_M2["light"], _M2["flame"]])
        if dark_sky:
            lit |= (gb["tone"] > .62) & (obj == 0) & (np.arange(S)[:, None] < hz)
        lit = ndimage.binary_dilation(lit, iterations=max(1, int(3 * sc)))   # + stars, a crescent, pale clouds
        sky, ground = sky & ~lit, ground & ~lit
    bg = sky | ground
    things = obj > 0
    dsub = ndimage.distance_transform_edt(~things) if things.any() else np.full((S, S), 1e3, np.float32)
    near = smoothstep(4 * sc, 46 * sc, dsub)              # 0 at the subject .. 1 away from it: marks thin toward it
    Ds = ndimage.gaussian_filter(D, 3 * sc)
    # an open sky is paper with a few long standing sweeps; an open ground at least a light field of cuts (a carver
    # never leaves a big area un-worked: "lines sweeping across an open sky")
    if D_raw is not None and "mat" in gb:   # water keeps its own value (a dark river is not cleared like a field)
        from ..gbuf import MAT as _M
        wat = np.isin(gb["mat"], [_M["water"], _M["ice"]])
        # ... but a reflection is never one solid black mass: capped so the level cuts always break it (critic8 18:16)
        Ds = np.where(wat, np.minimum(ndimage.gaussian_filter(D_raw, 3 * sc), .62), Ds)
    # a dark (night) sky stays black with white cuts; a day sky is paper with a few standing sweeps
    skyv = float(np.median(Ds[sky])) if sky.any() else 0
    night = (gb.get("scene") or {}).get("time") in ("night", "midnight") or skyv > .45
    if night:
        Ds = np.where(sky, np.maximum(Ds, .6), np.where(ground, np.maximum(Ds, .1), Ds))
    else:
        Ds = np.where(sky, np.clip(Ds, .1, .38), np.where(ground, np.maximum(Ds, .1), Ds))
    blackL = [np.zeros(0)] * 3
    whiteL = [np.zeros(0)] * 3
    sp = sp * sc
    acc_b, acc_w = [], []

    def place(cx, cy, dx, dy, L, region, ws=1.0):
        ix = np.clip(cx.astype(int), 0, S - 1)
        iy = np.clip(cy.astype(int), 0, S - 1)
        ok = region[iy, ix]
        cx, cy, dx, dy, L = cx[ok], cy[ok], dx[ok], dy[ok], L[ok]
        ix, iy = ix[ok], iy[ok]
        d = Ds[iy, ix]
        nr = near[iy, ix]
        # light: paper with standing black lenses (width ~ darkness); dark: black with white cuts (width ~ lightness)
        lightside = d < .42
        wmax = sp * .78 * ws
        wb = wmax * np.clip(.3 + d * 1.5, 0, 1) * (.45 + .55 * nr) * (d > .06)
        ww = wmax * np.clip((1 - d) * 1.5, 0, 1) * (.45 + .55 * nr)
        # density thins toward the subject: drop some marks near it
        keep = rng.random(len(cx)) < (.35 + .65 * nr)
        b = lightside & keep & (wb > .6)
        w = ~lightside & keep & (ww > .6)
        acc_b.append(_marks(S, cx[b], cy[b], dx[b], dy[b], L[b], wb[b]))
        acc_w.append(_marks(S, cx[w], cy[w], dx[w], dy[w], L[w], ww[w]))

    # ---- ground: rows on the perspective contours (equal steps of log distance below the horizon)
    if ground.any():
        y1 = S - 1
        g0 = max(1.0, 2 * sc)
        lo, hi = np.log(g0), np.log(max(y1 - hz, g0 + 1))
        nrow = int((hi - lo) * S * .07 / sp) + 2
        for i in range(nrow):
            v = lo + (i + rng.uniform(-.2, .2)) * (hi - lo) / nrow
            gy = np.exp(v)
            y = hz + gy
            if y >= S:
                continue
            persp = np.clip(gy / max(y1 - hz, 1), .08, 1)      # nearer = longer, wider marks
            Lm = (18 + 50 * persp) * sc
            n = int(S / (Lm * .9)) + 2
            x = np.cumsum(rng.uniform(.75, 1.35, n) * Lm) - rng.uniform(0, Lm)
            L = Lm * rng.uniform(.55, 1.15, n)
            wav = noise(1, S, seed + i, 80 * sc, 2)[0]
            yy = y + wav[np.clip(x.astype(int), 0, S - 1)] * 6 * sc * persp
            ang = rng.normal(0, .05, n)
            place(x.astype(np.float32), yy.astype(np.float32), np.cos(ang).astype(np.float32),
                  np.sin(ang).astype(np.float32), L.astype(np.float32), ground)
    # ---- sky: long sweeping arcs round a centre far below the horizon
    if sky.any():
        cxa, cya = S * rng.uniform(.3, .7), hz + S * rng.uniform(2.2, 3.2)
        r0 = cya - hz
        r1 = np.hypot(max(cxa, S - cxa), cya)
        nrow = int((r1 - r0) / (sp * 2.4)) + 1
        for i in range(nrow):
            r = r0 + (i + .5 + rng.uniform(-.3, .3)) * sp * 2.4
            Lm = (60 + 80 * rng.random()) * sc
            arc = 2 * np.arcsin(min(1.0, S / r)) * r
            n = int(arc / (Lm * 1.0)) + 2
            s = np.cumsum(rng.uniform(1.2, 2.6, n) * Lm) - arc / 2 - rng.uniform(0, Lm)
            th = -np.pi / 2 + s / r
            x = cxa + r * np.cos(th)
            y = cya + r * np.sin(th)
            dx, dy = -np.sin(th), np.cos(th)
            L = Lm * rng.uniform(.6, 1.2, n)
            place(x.astype(np.float32), y.astype(np.float32), dx.astype(np.float32), dy.astype(np.float32),
                  L.astype(np.float32), sky, ws=.6)
    bx = [a for a in acc_b if len(a[0])]
    wx = [a for a in acc_w if len(a[0])]
    black = _stamp(S, *[np.concatenate(z) for z in zip(*bx)]) if bx else np.zeros((S, S), bool)
    white = _stamp(S, *[np.concatenate(z) for z in zip(*wx)]) if wx else np.zeros((S, S), bool)
    # base: dark areas are black block (white cuts), light areas paper (black lenses left standing)
    base = Ds >= .42
    ink = np.where(base, ~white, black)
    # uncut peaks: a few specks of ink far from the subject only, in the cleared areas
    pk = (rng.random((S, S)) < .00006 / max(sc * sc, .25)) & (near > .95) & ~base & (Ds > .12)
    pk = ndimage.binary_dilation(pk, iterations=max(1, int(round(sc))))
    ink = ink | pk
    return ink.astype(np.float32), bg
