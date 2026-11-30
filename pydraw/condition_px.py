"""Conditions drawn on any object (pixel renderer): the parser's attrs["cond"] (pydraw/language.py) -> a pass over the
object's own pixels (its id mask) right after it is drawn, before the pixel-art finish. Rules, per condition class:

  torn       ragged silhouette: bites out of the edge and a few holes show what was behind (snapshot), dark hem
  rusty      orange-brown corrosion blotches (low-frequency noise), darker pits
  weathered  colour drains toward grey-beige, vertical streaks of grime, lighter top
  broken     dark cracks (random walks from a few seeds) with a lit lip; dents as dark blotches
  mossy      green moss on top faces and the bottom, a few leaf tufts past the silhouette
  moldy      grey-green spots
  shiny      more contrast + saturation, a hard specular streak on the lit side, a sparkle or two
  glowing    lighter body and a soft halo of its own colour around it
  withered   colour toward dry brown, desaturated
  dirty      brown-grey grime, heavier near the ground
  burnt      charred black from the edges in, a few embers
  frosty     white-blue rime on top faces, cooler overall
  wet        darker, richer, short highlight streaks
  twisted    the shape bends: rows shift sideways along a wave that grows with height (base stays put)
  stout/thin the shape widens / narrows about its centre line
  scruffy    a fuzzy outline: pixels stick out and bite in along the edge
Every class works from the mask alone, so it applies to any concept (hand-drawn, open-vocabulary, derived).
Knob: PYDRAW_LANG_OFF=condpx (or PYDRAW_LANG=0) turns the drawing off; the parse still records the conditions.
"""
import math

import numpy as np


def snapshot(cv):
    return [[p[:] for p in row] for row in cv.px], [row[:] for row in cv.ids]


def _noise(h, w, scale, seed):
    """smooth value noise in [0, 1] at a pixel scale (cells of `scale` px)"""
    rs = np.random.RandomState(seed)
    gh, gw = int(h / scale) + 3, int(w / scale) + 3
    g = rs.rand(gh, gw)
    ys = np.arange(h) / scale
    xs = np.arange(w) / scale
    y0, x0 = ys.astype(int), xs.astype(int)
    fy, fx = ys - y0, xs - x0
    fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
    a = g[y0][:, x0]
    b = g[y0][:, x0 + 1]
    c = g[y0 + 1][:, x0]
    d = g[y0 + 1][:, x0 + 1]
    top = a + (b - a) * fx[None, :]
    bot = c + (d - c) * fx[None, :]
    return top + (bot - top) * fy[:, None]


def _fbm(h, w, scale, seed):
    return (.6 * _noise(h, w, scale, seed) + .3 * _noise(h, w, scale / 2.3, seed + 1) + .1 * _noise(h, w, scale / 5, seed + 2))


def _edge(m):
    e = np.zeros_like(m)
    e[1:-1, 1:-1] = m[1:-1, 1:-1] & ~(m[:-2, 1:-1] & m[2:, 1:-1] & m[1:-1, :-2] & m[1:-1, 2:])
    return e


def _top(m):
    """mask pixels with empty space above (top faces)"""
    t = np.zeros_like(m)
    t[1:] = m[1:] & ~m[:-1]
    t[0] = m[0]
    return t


def _grow(m, r=1):
    o = m.copy()
    for _ in range(r):
        n = o.copy()
        n[1:] |= o[:-1]
        n[:-1] |= o[1:]
        n[:, 1:] |= o[:, :-1]
        n[:, :-1] |= o[:, 1:]
        o = n
    return o


def _mix(A, m, col, t):
    t = np.clip(t, 0, 1)
    if np.ndim(t):
        t = t[..., None]
    A[m] = A[m] * (1 - (t[m] if np.ndim(t) else t)) + np.asarray(col, float) * (t[m] if np.ndim(t) else t)


def _shade(A, m):
    """per-pixel shading of an object relative to its median: a recolour keeps windows, wheels and form shadows"""
    L = _lum(A)
    med = max(1.0, float(np.median(L[m])))
    return np.clip(L / med, .35, 1.35)


def _lum(A):
    return A[..., 0] * .3 + A[..., 1] * .59 + A[..., 2] * .11


def apply(cv, oid, conds, snap, inst, trace, seed=0):
    if not conds:
        return
    rig = getattr(inst, "rig", None)
    if isinstance(rig, dict) and rig.get("B") is not None and (rig["B"].C.get("build") or "normal") != "normal":
        # (wave 16 form) the rig already built the body chubby / heavyset / slim (per-region girth, figures.md 23):
        # stretching the finished pixels again would double it and smear the head
        conds = [c for c in conds if c not in ("stout", "thin")]
        if not conds:
            return
    A = np.asarray(cv.px, float)
    I = np.asarray(cv.ids, float)
    m = np.floor(I) == oid
    if m.sum() < 6:
        return
    S = np.asarray(snap[0], float)
    SI = np.asarray(snap[1], float)
    H, W = m.shape
    ys, xs = np.nonzero(m)
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    bh, bw = y1 - y0 + 1, x1 - x0 + 1
    sz = max(bh, bw)
    seed = (seed * 131 + oid * 17) % 100000
    lx = getattr(cv, "light_dx", None)
    lit_left = True if lx is None else lx < 0
    yy, xx = np.mgrid[0:H, 0:W]
    rel_h = np.clip((y1 - yy) / max(1, bh), 0, 1)   # 0 at the base, 1 at the top
    done = []
    for c in conds:
        if c in ("twisted", "stout", "thin"):
            # geometry: resample the object's pixels; uncovered pixels get what was behind (snapshot)
            obj, oids = A.copy(), I.copy()
            cx = (x0 + x1) / 2
            src_y = yy
            if c == "twisted":
                amp = max(2.0, bw * .13)
                dx = amp * np.sin(rel_h * math.pi * 2.2 + (seed % 7)) * rel_h ** .7
                dx = dx + amp * .7 * rel_h * (1 if seed % 2 else -1)   # a lean
                src_x = np.rint(xx - dx).astype(int)
            elif bh >= bw * .8:
                # tall things (people, penguins, bottles, trees): wider / narrower, most at the middle (a belly, a waist)
                K = 1.34 if c == "stout" else .72
                prof = .45 + .55 * np.sin(math.pi * np.clip(rel_h * 1.05, 0, 1))
                k = 1 + (K - 1) * prof
                src_x = np.rint(cx + (xx - cx) / k).astype(int)
            else:
                # wide things (animals side on, cars): the body above the legs gets deeper / shallower, legs untouched
                K = 1.25 if c == "stout" else .78
                ya = y1 - .38 * bh
                src_x = xx
                src_y = np.where(yy < ya, np.rint(ya - (ya - yy) / K), yy).astype(int)
                src_x = np.rint(cx + (xx - cx) / (1 + (K - 1) * .25)).astype(int)
            src_x = np.clip(src_x, 0, W - 1)
            src_y = np.clip(src_y, 0, H - 1)
            take = m[src_y, src_x]
            region = m | take
            A[region] = S[region]
            I[region] = SI[region]
            A[take] = obj[src_y[take], src_x[take]]
            I[take] = oids[src_y[take], src_x[take]]
            m = np.floor(I) == oid
            done.append(c)
            continue
        e = _edge(m)
        if c == "torn":
            from scipy.ndimage import distance_transform_edt
            thick = _grow(distance_transform_edt(m) >= 2.5, 2) & m   # rule: thin parts (a pole, a string) stay whole
            n = _noise(H, W, max(1.5, sz / 12), seed)
            bite = e & (n > .58) & thick
            bite = _grow(bite, max(1, int(sz / 22))) & thick
            hn = _fbm(H, W, max(2, sz / 7), seed + 5)
            holes = thick & (hn > .8) & (rel_h < .95) & ~_grow(e, 2)
            cut = bite | holes
            if cut.sum() > .25 * m.sum():
                cut = bite
            A[cut] = S[cut]
            I[cut] = SI[cut]
            hem = _grow(cut, 1) & m & ~cut
            A[hem] *= .62
        elif c == "rusty":
            n = _fbm(H, W, max(2, sz / 6), seed)
            t = np.where(m, np.clip((n - .45) * 3.2, 0, .85), 0)
            _mix(A, m, (150, 72, 30), t)
            pit = m & (_noise(H, W, 1.2, seed + 3) > .9)
            A[pit] *= .55
        elif c == "weathered":
            L = _lum(A)[..., None]
            A[m] = (A * .45 + L * .55 * np.array([1.02, 1.0, .94]))[m]
            streak = m & (_noise(H, W, 1, seed)[0][None, :].repeat(H, 0) > .7) & (_noise(H, W, max(2, sz / 5), seed + 1) > .45)
            A[streak] *= .8
            A[m & _top(m)] = np.minimum(255, A[m & _top(m)] * 1.12)
        elif c == "broken":
            rs = np.random.RandomState(seed)
            crack = np.zeros_like(m)
            for _ in range(2 + sz // 60):
                py, px_ = ys[rs.randint(len(ys))], xs[rs.randint(len(xs))]
                ang = rs.uniform(0, 2 * math.pi)
                for step in range(int(sz * .45)):
                    ang += rs.uniform(-.7, .7)
                    py, px_ = py + math.sin(ang), px_ + math.cos(ang)
                    iy, ix = int(round(py)), int(round(px_))
                    if not (0 <= iy < H and 0 <= ix < W) or not m[iy, ix]:
                        break
                    crack[iy, ix] = True
            lip = np.zeros_like(m)
            lip[:-1] = crack[1:]
            lip &= m & ~crack
            A[crack] = A[crack] * .3
            A[lip] = np.minimum(255, A[lip] * 1.25 + 12)
            dn = m & (_noise(H, W, max(2, sz / 9), seed + 9) > .78)
            A[dn] *= .75
        elif c == "mossy":
            n = _fbm(H, W, max(2, sz / 8), seed)
            bias = np.maximum(1 - rel_h * 2.2, 0) * .5 + _grow(_top(m), max(1, sz // 30)) * .45
            t = np.where(m, np.clip((n + bias - .62) * 3, 0, .9), 0)
            moss = np.array([68, 112, 44]) * (.8 + .4 * _noise(H, W, 1.5, seed + 2))[..., None]
            A[m] = A[m] * (1 - t[m][:, None]) + moss[m] * t[m][:, None]
            # a few tufts past the top edge
            tufts = _grow(_top(m) & (_noise(H, W, 1.3, seed + 4) > .8), 1) & ~m & (yy < y1)
            A[tufts] = moss[tufts] * .9
            I[tufts] = oid
        elif c == "moldy":
            spots = m & (_noise(H, W, max(1.2, sz / 20), seed) > .72)
            _mix(A, spots, (150, 160, 120), .75)
            A[m & ~spots] = A[m & ~spots] * .9 + 8
        elif c == "shiny":
            mean = A[m].mean(0)
            A[m] = np.clip(mean + (A[m] - mean) * 1.25, 0, 255)
            L = _lum(A)[..., None]
            A[m] = np.clip(L[m] + (A[m] - L[m]) * 1.2, 0, 255)
            u = (xx - x0) / max(1, bw)
            u = u if lit_left else 1 - u
            spec = m & ~e & (np.abs(u - .22 - (1 - rel_h) * .1) < max(.05, 1.2 / bw)) & (rel_h > .35) & (rel_h < .9)
            A[spec] = A[spec] * .25 + 230
            rs = np.random.RandomState(seed)
            for _ in range(1 + sz // 70):
                k_ = rs.randint(len(ys))
                sy, sx = ys[k_], xs[k_]
                if rel_h[sy, sx] < .5:
                    continue
                r = max(1, sz // 30)
                for d in range(-r, r + 1):
                    for (py, px_) in ((sy + d, sx), (sy, sx + d)):
                        if 0 <= py < H and 0 <= px_ < W:
                            A[py, px_] = (255, 255, 245)
        elif c == "glowing":
            L_ = _lum(A)[m]
            col = np.minimum(255, A[m][L_ >= np.percentile(L_, 75)].mean(0) * 1.15 + 60)   # its light colours, not the mean
            from scipy.ndimage import distance_transform_edt
            from . import formlight as _fl
            if _fl.on("fl_glow") and getattr(inst, "concept", None) in _fl.LIGHTS:
                # wave 13 (form, glow shape): a lamp glows at its bulb - the halo hugs the bright head, the pole keeps
                # its colour (the whole post glowed inside a tall pale capsule)
                LA = _lum(A)
                src = m & (LA >= np.percentile(LA[m], 85))
                A[src] = np.minimum(255, A[src] * 1.1 + 30)
                d = distance_transform_edt(~src)
                R = max(3, sz * .1)
            else:
                A[m] = np.minimum(255, A[m] * 1.1 + 30)
                d = distance_transform_edt(~m)
                R = max(3, sz * .16)
                if _fl.on("fl_glow"):
                    # rule (form): the halo is round round the glowing thing's centre, not an offset copy of its
                    # outline (that read as a sticker's white border)
                    yy_, xx_ = np.mgrid[0:H, 0:W]
                    ys_, xs_ = np.nonzero(m)
                    rad = np.hypot(yy_ - ys_.mean(), xx_ - xs_.mean())
                    r0 = np.percentile(np.hypot(ys_ - ys_.mean(), xs_ - xs_.mean()), 80)
                    d = np.maximum(0, rad - r0)
                    R = max(3, sz * .2)
            # rule: a pixel-art glow = two flat stepped rings, not a smooth gradient the palette would dither away
            for r_, t_ in (((R, .18), (R * .66, .3), (R * .33, .45)) if _fl.on("fl_glow") else ((R, .35), (R * .5, .6))):
                ring = ~m & (d < r_) & (np.floor(I) != oid)
                A[ring] = A[ring] * (1 - t_) + col * t_
        elif c == "withered":
            L = _lum(A)[..., None]
            dry = np.array([150, 112, 62]) * (L / 140)
            A[m] = (A * .35 + dry * .65)[m]
        elif c == "dirty":
            n = _fbm(H, W, max(2, sz / 7), seed)
            t = np.where(m, np.clip((n + (1 - rel_h) * .35 - .55) * 2.5, 0, .7), 0)
            _mix(A, m, (92, 76, 58), t)
        elif c == "burnt":
            from scipy.ndimage import distance_transform_edt
            d = distance_transform_edt(m)
            n = _fbm(H, W, max(2, sz / 8), seed)
            t = np.where(m, np.clip(1.1 - d / max(2, sz * .12) + (n - .5) * .9, 0, .92), 0)
            _mix(A, m, (26, 20, 18), t)
            emb = m & (t > .6) & (_noise(H, W, 1.1, seed + 3) > .9)
            A[emb] = (255, 120, 30)
        elif c == "frosty":
            A[m] = np.minimum(255, A[m] * .75 + np.array([50, 62, 78]))
            rime = _grow(_top(m), max(1, sz // 40)) & m
            A[rime] = (236, 244, 255)
        elif c == "wet":
            L = _lum(A)[..., None]
            A[m] = np.clip((L + (A - L) * 1.25) * .78, 0, 255)[m]
            hl = m & ~e & (_noise(H, W, 1, seed)[0][None, :].repeat(H, 0) > .88) & (_noise(H, W, 2, seed + 1) > .6)
            A[hl] = np.minimum(255, A[hl] * .4 + 170)
        elif c == "scruffy":
            n = _noise(H, W, 1, seed)
            out_ = _grow(m, 1) & ~m & (n > .6) & (yy < y1 - 1)
            near = np.clip(np.rint(np.stack([yy, xx], -1)), 0, None)
            A[out_] = A[m].mean(0) * .8
            I[out_] = oid
            bite = e & (n < .25)
            A[bite] = S[bite]
            I[bite] = SI[bite]
        elif c.startswith("skin_"):
            # "made of X" stuff the pixel renderer only tinted: X's own marks on the tinted object (rule: chips on
            # cookie, icing lines on gingerbread, holes in cheese, frosting + drips on cake, stripes on candy,
            # rind + seeds on watermelon, crust on bread)
            k_ = c[5:]
            rs = np.random.RandomState(seed)
            r_ = max(1, int(round(sz / 40)))
            if k_ == "cookie":
                # rule: a cookie = warm golden-brown dough, a few big round chips (critic: small specks read as bugs)
                sh = _shade(A, m)
                A[m] = np.clip(np.array([214, 156, 84]) * np.clip(sh[m], .7, 1.2)[:, None], 0, 255)
                from scipy.ndimage import distance_transform_edt
                R = max(1.5, sz / 32)
                inner = np.argwhere(m & (distance_transform_edt(m) > R + 1))
                rs_ = np.random.RandomState(seed)
                nchip = max(3, int(m.sum() / (R * R * 40)))
                for _ in range(min(nchip, len(inner))):
                    cy, cx = inner[rs_.randint(len(inner))]
                    disc = ((yy - cy) ** 2 + (xx - cx) ** 2 <= R * R) & m
                    A[disc] = (72, 42, 24)
                    hl = (yy == cy - int(R * .5)) & (np.abs(xx - cx + int(R * .4)) <= 0) & disc
                    A[hl] = (120, 80, 50)
            elif k_ == "gingerbread":
                from scipy.ndimage import distance_transform_edt
                dt = distance_transform_edt(m)
                # rule: piped icing = a zigzag line just inside the top edge of the thick parts, plus a few dots
                top = _top(m) & (dt[np.clip(yy + 3, 0, H - 1), xx] >= 3)
                ys_, xs_ = np.nonzero(top)
                for y_, x_ in zip(ys_, xs_):
                    yz = y_ + 2 + (x_ // 2) % 2
                    if yz < H and m[yz, x_]:
                        A[yz, x_] = (250, 246, 240)
                pts = m & (dt >= 3) & (np.random.RandomState(seed).rand(H, W) < .01)
                A[pts] = (250, 246, 240)
            elif k_ == "cheese":
                holes = m & ~_grow(e, 1) & (_noise(H, W, max(1.5, sz / 9), seed) > .76)
                A[holes] = A[holes] * .78
                lip = _grow(holes, 1) & m & ~holes
                lip[1:] &= holes[:-1]
                A[lip] = np.minimum(255, A[lip] * 1.12)
            elif k_ in ("cake", "frosting", "ice cream"):
                # rule: frosting = a cap over the top faces with a few short drips, keeping the form's shading
                cap = _grow(_top(m), max(2, int(sz / 12))) & m
                cols = np.nonzero(cap.any(0))[0]
                drip = np.zeros_like(m)
                for x_ in cols[::max(3, int(sz / 9))]:
                    ys_ = np.nonzero(cap[:, x_])[0]
                    y_ = ys_.max()
                    drip[y_:y_ + 2 + (x_ * 7 % 5), x_] = True
                fr = (cap | drip) & m
                sh = _shade(A, m)
                col_ = np.array((250, 200, 220) if k_ != "cake" else (252, 246, 236))
                A[fr] = np.clip(col_ * np.clip(sh[fr], .8, 1.15)[:, None], 0, 255)
                sprk = fr & (np.random.RandomState(seed + 5).rand(H, W) < .05)
                A[sprk] = [(230, 60, 90), (70, 150, 230), (250, 210, 60)][seed % 3]
            elif k_ == "candy":
                u = (xx + yy) / max(2.0, sz / 9)
                stripe = m & ((np.floor(u) % 2) == 0)
                sh = _shade(A, m)
                A[stripe] = np.clip(np.array([226, 40, 60]) * sh[stripe][:, None], 0, 255)
                A[m & ~stripe] = np.clip(np.array([250, 246, 246]) * sh[m & ~stripe][:, None], 0, 255)
            elif k_ == "watermelon":
                rind = _grow(e, r_) & m
                sh = _shade(A, m)
                A[m] = np.clip(np.array([232, 62, 74]) * sh[m][:, None], 0, 255)
                A[rind] = np.clip(np.array([46, 128, 52]) * sh[rind][:, None], 0, 255)
                A[_edge(rind) & m & ~e] = (190, 230, 150)
                seeds = m & ~rind & (_noise(H, W, max(1.5, sz / 12), seed) > .84)
                A[seeds] = (30, 24, 22)
            elif k_ == "bread":
                A[_grow(e, r_) & m] *= .72
            else:
                continue
        else:
            continue
        done.append(c)
    cv.px = A.tolist()
    cv.ids = [[int(v) if v == int(v) else v for v in row] for row in I.tolist()]
    if done:
        trace.append("condition: %s drawn %s" % (getattr(inst, "concept", "?"), "+".join(done)))
