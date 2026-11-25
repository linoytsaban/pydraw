"""Art styles over the 3D render's buffers (colour, object ids, ray depth). Pure numpy/scipy, no learned anything.
The 3D renderer gives a clean "reference photo" plus G-buffers; each style re-paints it the way an artist (or a
printing / craft process) would. Every style is a function f(img, ids, depth, seed) -> img, all arrays HxW(x3),
img in [0,1]; ids: >=0 objects, -1 ground, -2 sky, -3 street facades; depth: ray distance (inf = sky).

Sources (classic non-photorealistic rendering, re-implemented from the papers' ideas, vectorised):
  oil / impressionist / pointillism : Hertzmann 1998 (coarse-to-fine layers, refine where the canvas is still wrong),
        Litwinowicz 1997 (strokes along the isophotes, clipped at edges), Haeberli 1990 (paint by numbers, dabs);
        strokes are splatted with a jittered-grid / nearest-stroke-wins rasteriser instead of a Python loop.
  vangogh     : line integral convolution (Cabral & Leedom 1993) of noise along isophotes + curl-noise vortices in
        the sky (Hays & Essa 2004 style stroke orientation field).
  watercolor  : Curtis et al. 1997 / Bousseau et al. 2006 in image space: transparent pigment layers
        (transmittance), edge darkening, blooms, granulation, paper white left unpainted, deckled margin.
  stainedglass: Voronoi pieces (weighted seed density) split at object / colour boundaries, lead came, backlight glow.
  mosaic      : Hausner 2001 / Elber & Wolberg 2003 idea: tile seeds on offset curves of the edges -> Voronoi tiles
        that follow contours (opus vermiculatum), grout lines, bevel.
  lowpoly     : Delaunay triangulation of edge + random points, flat facets.
  ukiyoe      : flat traditional pigments, sumi key-block contours, bokashi gradient sky, woodgrain + washi paper.
  inkwash     : sumi-e: few ink tones, wet edges, dry-brush contours, rice paper, red seal.
  crossstitch : Aida grid, palette (k-means floss colours), two-strand X stitches.
  riso        : spot-colour separation (Beer-Lambert ink densities), rotated halftone screens, misregistration.
  others      : papercut (depth layers + drop shadows), clay (soft re-lit plasticine), charcoal, crayon, blueprint,
        neon, nouveau (Mucha-style poster), chalkboard, pop (Lichtenstein), sketch, comic, bw, sepia, pastel.
"""
import math
import numpy as np
from scipy import ndimage as ndi


# ================================================================ helpers
def _blur(a, s):
    if s <= 0:
        return a
    if a.ndim == 3:
        return np.stack([ndi.gaussian_filter(a[..., c], s) for c in range(a.shape[2])], -1)
    return ndi.gaussian_filter(a, s)


def _lum(a):
    return a[..., 0] * .3 + a[..., 1] * .59 + a[..., 2] * .11


def _noise(shape, scale, seed, sy=None):
    """Smooth value noise with feature size `scale` px (sy: different vertical scale = stretched fibres)."""
    sy = sy or scale
    rng = np.random.default_rng(seed)
    n = rng.random((max(2, int(shape[0] // sy) + 3), max(2, int(shape[1] // scale) + 3)))
    z = ndi.zoom(n, (shape[0] / (n.shape[0] - 2), shape[1] / (n.shape[1] - 2)), order=3)
    return z[:shape[0], :shape[1]]


def _fbm(shape, scale, seed, oct=4):
    tot, a, s = 0, .5, scale
    for o in range(oct):
        tot = tot + a * _noise(shape, max(1, int(s)), seed + o)
        a *= .5
        s /= 2
    return tot


def _sat(c, s):
    m = c.mean(-1, keepdims=True)
    return np.clip(m + (c - m) * s, 0, 1)


def _grid(H, W):
    return np.mgrid[0:H, 0:W].astype(np.float32)


def _smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _edges(ids, depth, img, dthr=.08, cthr=.12):
    """Contour mask: object id changes, depth jumps (relative), strong colour edges."""
    H, W = ids.shape
    e = np.zeros((H, W), bool)
    dep = np.where(np.isfinite(depth), depth, 1e4)
    L = _lum(img) if cthr < 9 else None
    for ax in (0, 1):
        a = np.diff(ids, axis=ax) != 0
        d0 = np.take(dep, range(dep.shape[ax] - 1), axis=ax)
        d1 = np.take(dep, range(1, dep.shape[ax]), axis=ax)
        m = a | (np.abs(d0 - d1) / np.minimum(d0, d1) > dthr)
        if L is not None:
            # rule: colour edges count on objects / facades only; ground texture (meadow flowers, pebbles) would
            # turn into dotted noise
            g = np.take(ids, range(ids.shape[ax] - 1), axis=ax) == -1
            m |= (np.abs(np.diff(L, axis=ax)) > cthr) & ~g
        if ax == 0:
            e[:-1] |= m
        else:
            e[:, :-1] |= m
    return e


def _id_edges(ids):
    e = np.zeros(ids.shape, bool)
    e[:-1] |= ids[:-1] != ids[1:]
    e[:, :-1] |= ids[:, :-1] != ids[:, 1:]
    return e


def _line(e, width, soft=.8):
    """Anti-aliased line coverage of width `width` px around the mask e (distance transform)."""
    d = ndi.distance_transform_edt(~e)
    return np.clip((width / 2 + soft / 2 - d) / soft, 0, 1)


def _region_flat(img, ids, s):
    """Edge-aware abstraction: blur within each id region only (normalised convolution)."""
    out = np.zeros_like(img)
    for v in np.unique(ids):
        m = (ids == v)
        mf = m.astype(np.float32)
        num = _blur(img * mf[..., None], s)
        den = _blur(mf, s)[..., None]
        out[m] = (num / np.maximum(den, 1e-4))[m]
    return out


def _kmeans(img, k, seed, it=8, mask=None, n=6000):
    px = img.reshape(-1, 3)
    if mask is not None:
        px = px[mask.reshape(-1)]
    rng = np.random.default_rng(seed)
    sm = px[rng.integers(0, len(px), min(n, len(px)))]
    c = sm[rng.choice(len(sm), k, replace=False)]
    for _ in range(it):
        lab = ((sm[:, None, :] - c[None]) ** 2).sum(-1).argmin(1)
        for j in range(k):
            if (lab == j).any():
                c[j] = sm[lab == j].mean(0)
    return c


def _nearest(img, pal, w=(1.0, 1.2, .8)):
    w = np.asarray(w, np.float32)
    d = (((img[..., None, :] - pal[None, None]) ** 2) * w).sum(-1)
    return d.argmin(-1)


def _bbox_main(ids):
    """Bounding box (y0, y1, x0, x1) of all objects, or None."""
    m = ids >= 0
    if not m.any():
        return None
    ys, xs = np.nonzero(m)
    return ys.min(), ys.max(), xs.min(), xs.max()


def _orient(img, s=4.0, fallback=0.0):
    """Stroke direction field: the tangent of the isophotes from the smoothed structure tensor; flat areas take the
    fallback angle. Returns (angle, strength 0..1)."""
    L = _blur(_lum(img), 1.0)
    gy, gx = np.gradient(L)
    jxx, jxy, jyy = _blur(gx * gx, s), _blur(gx * gy, s), _blur(gy * gy, s)
    th = .5 * np.arctan2(2 * jxy, jxx - jyy) + np.pi / 2       # tangent = gradient + 90 deg
    mag = np.sqrt(jxx + jyy)
    st = _smooth(mag, .004, .03)
    # blend with the fallback in doubled-angle space (orientations are mod pi)
    fb = np.broadcast_to(np.asarray(fallback, np.float32), th.shape)
    c2 = st * np.cos(2 * th) + (1 - st) * np.cos(2 * fb)
    s2 = st * np.sin(2 * th) + (1 - st) * np.sin(2 * fb)
    return .5 * np.arctan2(s2, c2), st


def _normals(depth, ids, s=2.0):
    """Approximate image-space normals (x right, y down, z toward camera) from the ray-depth buffer, smoothed within
    each object."""
    H, W = depth.shape
    z = np.where(np.isfinite(depth), depth, np.nan)
    zf = np.where(np.isfinite(z), z, np.nanmax(z) if np.isfinite(z).any() else 1.0)
    zs = np.zeros_like(zf)
    for v in np.unique(ids):
        m = (ids == v).astype(np.float32)
        zs = np.where(m > 0, _blur(zf * m, s) / np.maximum(_blur(m, s), 1e-4), zs)
    gy, gx = np.gradient(zs)
    f = float(W)
    sx, sy = gx * f / np.maximum(zs, 1e-3), gy * f / np.maximum(zs, 1e-3)
    sx, sy = np.clip(sx, -6, 6), np.clip(sy, -6, 6)
    sky = ~np.isfinite(depth)
    sx[sky] = 0
    sy[sky] = 0
    n = np.stack([-sx, -sy, np.ones_like(sx)], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def _paper(H, W, seed, k, tone=(.965, .95, .915), amt=.05):
    fib = (_noise((H, W), max(1, int(2 * k)), seed + 71, sy=max(1, int(14 * k))) - .5) * .5 + \
          (_noise((H, W), max(1, int(14 * k)), seed + 72, sy=max(1, int(2 * k))) - .5) * .5
    grain = _fbm((H, W), max(1, int(5 * k)), seed + 73) - .5
    p = 1 + (fib * .6 + grain) * amt
    return np.asarray(tone, np.float32)[None, None] * p[..., None]


def _warp(arrs, H, W, amp, scale, seed, orders=None):
    """Hand tremor: displace images by low-frequency noise."""
    dx = (_noise((H, W), max(1, int(scale)), seed) - .5) * 2 * amp
    dy = (_noise((H, W), max(1, int(scale)), seed + 1) - .5) * 2 * amp
    yy, xx = _grid(H, W)
    coords = [np.clip(yy + dy, 0, H - 1), np.clip(xx + dx, 0, W - 1)]
    out = []
    for a, o in zip(arrs, orders or [1] * len(arrs)):
        if a.ndim == 3:
            out.append(np.stack([ndi.map_coordinates(a[..., c], coords, order=o) for c in range(a.shape[2])], -1))
        else:
            out.append(ndi.map_coordinates(a.astype(np.float64), coords, order=o).astype(a.dtype))
    return out


def _lic(tex, ang, steps, seed=0, h=1.0, vec=None):
    """Line integral convolution: average `tex` along the streamlines of the orientation field (nearest-neighbour
    lookups, direction kept consistent between steps)."""
    H, W = tex.shape[:2]
    if vec is None:
        vx, vy = np.cos(ang), np.sin(ang)
    else:
        vx, vy = vec
    yy, xx = _grid(H, W)
    acc = tex.astype(np.float32).copy()
    n = 1
    for sgn in (1.0, -1.0):
        px, py = xx.copy(), yy.copy()
        lx, ly = vx[yy.astype(int), xx.astype(int)] * sgn, vy[yy.astype(int), xx.astype(int)] * sgn
        for _ in range(steps):
            ix = np.clip(px, 0, W - 1).astype(np.int32)
            iy = np.clip(py, 0, H - 1).astype(np.int32)
            dx, dy = vx[iy, ix], vy[iy, ix]
            flip = (dx * lx + dy * ly) < 0
            dx, dy = np.where(flip, -dx, dx), np.where(flip, -dy, dy)
            px, py = px + dx * h, py + dy * h
            lx, ly = dx, dy
            acc += tex[np.clip(py, 0, H - 1).astype(np.int32), np.clip(px, 0, W - 1).astype(np.int32)]
            n += 1
    return acc / n


def _splat(canvas, ref, ids, cell, length, width, ang, seed, mask=None, cols=None, clip_ids=True, tex=.12,
           alpha=.95, height=None, lenjit=.35):
    """Vectorised stroke rasteriser. One stroke per jittered grid cell (centre, direction from `ang`, colour from
    `ref` or `cols`), capsule shaped (length x width px); every pixel takes the topmost (random priority) stroke that
    covers it, searching the neighbouring cells. clip_ids: a stroke stops at object boundaries (Litwinowicz).
    Returns the new canvas (and the impasto height map if `height` is given)."""
    H, W = ref.shape[:2]
    rng = np.random.default_rng(seed)
    gh, gw = int(math.ceil(H / cell)) + 1, int(math.ceil(W / cell)) + 1
    cy = (np.arange(gh)[:, None] + rng.random((gh, gw))) * cell
    cx = (np.arange(gw)[None, :] + rng.random((gh, gw))) * cell
    iy, ix = np.clip(cy.astype(int), 0, H - 1), np.clip(cx.astype(int), 0, W - 1)
    th = (ang[iy, ix] if np.ndim(ang) else np.full((gh, gw), ang)) + rng.normal(0, .12, (gh, gw))
    col = ref[iy, ix] if cols is None else cols(iy, ix, rng)
    act = np.ones((gh, gw), bool) if mask is None else mask[iy, ix]
    pri = np.where(act, rng.random((gh, gw)), -1.0).ravel()
    Ls = (length * (1 + (rng.random((gh, gw)) - .5) * 2 * lenjit)).ravel() / 2
    Ws = (width * (.85 + rng.random((gh, gw)) * .3)).ravel() / 2
    cxf, cyf = cx.ravel(), cy.ravel()
    cs, sn = np.cos(th).ravel(), np.sin(th).ravel()
    sid = ids[iy, ix].ravel()
    ph = rng.random(gh * gw) * 6.28
    nb = int(math.ceil((length * (1 + lenjit) / 2 + width * .6) / cell))
    # only pixels some active stroke can reach are rasterised (fine layers touch a small part of the canvas)
    reach = ndi.binary_dilation(act, iterations=nb) if nb > 0 else act
    yy, xx = _grid(H, W)
    ci, cj = (yy // cell).astype(np.int32), (xx // cell).astype(np.int32)
    sel = reach[np.minimum(ci, gh - 1), np.minimum(cj, gw - 1)]
    pidx = np.nonzero(sel.ravel())[0]
    xs, ys = xx.ravel()[pidx], yy.ravel()[pidx]
    ci, cj = ci.ravel()[pidx], cj.ravel()[pidx]
    idp = ids.ravel()[pidx]
    n = len(pidx)
    best = np.full(n, -.5, np.float32)
    bk = np.zeros(n, np.int64)
    bd = np.ones(n, np.float32)
    bv = np.zeros(n, np.float32)
    for dy in range(-nb, nb + 1):
        a = np.clip(ci + dy, 0, gh - 1)
        for dx in range(-nb, nb + 1):
            kk = a * gw + np.clip(cj + dx, 0, gw - 1)
            p = pri[kk]
            cand = np.nonzero(p > best)[0]
            if not len(cand):
                continue
            kc = kk[cand]
            px, py = xs[cand] - cxf[kc], ys[cand] - cyf[kc]
            u = px * cs[kc] + py * sn[kc]
            v = -px * sn[kc] + py * cs[kc]
            du = np.maximum(np.abs(u) - Ls[kc], 0)
            d = np.sqrt(du * du + v * v) / Ws[kc]
            ok = d < 1
            if clip_ids:
                ok &= sid[kc] == idp[cand]
            ci_ = cand[ok]
            best[ci_] = p[ci_]
            bk[ci_] = kc[ok]
            bd[ci_] = d[ok]
            bv[ci_] = (v / Ws[kc])[ok]
    cov = best >= 0
    colf = col.reshape(-1, 3)
    # rule: bristle streaks run along the stroke (a function of the across-stroke coordinate)
    bri = 1 + tex * (np.sin(bv * 7.0 + ph[bk]) * .6 + np.sin(bv * 17.0 + ph[bk] * 2) * .4)
    c = colf[bk] * bri[:, None]
    a = np.clip((1 - bd) * Ws[bk] / 1.0, 0, 1) * alpha * cov
    out = canvas.reshape(-1, 3).copy()
    out[pidx] += (c - out[pidx]) * a[:, None]
    out = out.reshape(canvas.shape)
    if height is not None:
        h = ((1 - bd ** 2) * (.85 + .15 * np.sin(bv * 5.0 + ph[bk])) * cov) * width / 10.0
        hf = height.reshape(-1).copy()
        hf[pidx] = np.where(a > .5, h, hf[pidx])
        return out, hf.reshape(height.shape)
    return out


def _seal(out, H, W, k, seed, corner="br"):
    """A red artist's seal (hanko) with carved white strokes."""
    s = int(34 * k)
    m = int(16 * k)
    y0 = H - m - s if corner[0] == "b" else m
    x0 = W - m - s if corner[1] == "r" else m
    rng = np.random.default_rng(seed + 99)
    blk = np.ones((s, s), np.float32)
    yy, xx = np.mgrid[0:s, 0:s] / s
    for _ in range(5):   # carved strokes: short horizontal / vertical bars
        if rng.random() < .5:
            y, xa, xb = rng.uniform(.2, .8), rng.uniform(.15, .45), rng.uniform(.55, .85)
            blk[(np.abs(yy - y) < .05) & (xx > xa) & (xx < xb)] = 0
        else:
            x, ya, yb = rng.uniform(.2, .8), rng.uniform(.15, .45), rng.uniform(.55, .85)
            blk[(np.abs(xx - x) < .05) & (yy > ya) & (yy < yb)] = 0
    blk[(yy < .08) | (yy > .92) | (xx < .08) | (xx > .92)] = 1
    blk *= (np.random.default_rng(seed).random((s, s)) > .12)
    red = np.array([.78, .14, .12], np.float32)
    sub = out[y0:y0 + s, x0:x0 + s]
    out[y0:y0 + s, x0:x0 + s] = sub * (1 - blk[..., None] * .9) + red * blk[..., None] * .9
    return out


# ================================================================ oil
def oil(img, ids, depth, seed=0):
    """Rich oil: warm toned ground, three coarse-to-fine layers of long curved strokes along the isophotes (later
    layers only where the canvas still differs from the reference), saturated colour with warm lights and cool
    shadows, impasto relief lit from the upper left, canvas weave."""
    H, W = img.shape[:2]
    k = H / 512.0
    L = _lum(img)
    # colour: richer chroma, warm lights, cool (ultramarine) shadows
    ref = _sat(img, 1.3)
    ref = ref + (np.array([.06, .03, -.04]) * _smooth(L, .5, .9)[..., None]) + \
        (np.array([-.04, -.02, .05]) * (1 - _smooth(L, .15, .5))[..., None])
    ref = np.clip(ref, 0, 1)
    ang, st = _orient(img, 5 * k, fallback=0.0)
    ang = ang + (_noise((H, W), int(60 * k) or 1, seed + 3) - .5) * .5 * (1 - st)
    ground = np.array([.55, .36, .22], np.float32)
    canvas = _blur(ref, 10 * k) * .6 + ground * .4
    hgt = np.zeros((H, W), np.float32)
    for li, (cell, ln, wd) in enumerate(((13, 36, 15), (7, 20, 8), (3.6, 10, 4.2))):
        cell, ln, wd = cell * k, ln * k, wd * k
        r = _blur(ref, .5 * wd)
        # rule (Hertzmann): a finer layer only where the canvas (seen at this brush size) still misses the reference
        err = np.sqrt(((_blur(canvas, .8 * wd) - r) ** 2).sum(-1))
        mask = None if li == 0 else _blur(err, cell * .5) > (.06 if li == 1 else .08)

        def cols(iy, ix, rng, r=r):
            c = r[iy, ix]
            return np.clip(c * (1 + (rng.random(c.shape[:2] + (1,)) - .5) * .2) + (rng.random(c.shape) - .5) * .08, 0, 1)
        canvas, hgt = _splat(canvas, r, ids, cell, ln, wd, ang, seed + li * 11, mask=mask, cols=cols,
                             clip_ids=li > 0, tex=.10, height=hgt)
    # rule: impasto light: emboss the paint relief toward the upper-left light, small specular glints on ridges
    hb = _blur(hgt, 1.4 * k)
    ey, ex = np.gradient(hb)
    sh = (-ex - ey) * .55
    out = canvas * (1 + np.clip(sh, -.12, .12)[..., None]) + np.clip(sh - .06, 0, .1)[..., None] * .5
    yy, xx = _grid(H, W)
    weave = (np.sin(xx * 1.9 / k) * np.sin(yy * 1.9 / k)) * .02 + (_noise((H, W), 2, seed + 5) - .5) * .03
    out = out * (1 + weave[..., None] * (1 - _smooth(hgt, 0, .5))[..., None])
    return np.clip(out, 0, 1)


# ================================================================ impressionist (Monet)
def impressionist(img, ids, depth, seed=0):
    """Monet / Renoir: short broken dabs of vivid unmixed colour, lights warmed toward yellow, shadows coloured
    violet-blue (never black), soft edges (strokes cross object boundaries), a light ground showing between dabs."""
    H, W = img.shape[:2]
    k = H / 512.0
    L = _lum(img)
    ref = _sat(img, 1.35)
    lights = _smooth(L, .45, .9)[..., None]
    shadows = (1 - _smooth(L, .1, .5))[..., None]
    ref = ref * (1 - .25 * lights) + np.array([1, .93, .7]) * .25 * lights * np.maximum(ref.max(-1, keepdims=True), .6)
    ref = ref * (1 - .45 * shadows) + np.array([.38, .32, .62]) * .45 * shadows * (.5 + L[..., None])
    ref = np.clip(ref * 1.06, 0, 1)
    ang, st = _orient(img, 4 * k, fallback=0.15)
    ang = ang + (_noise((H, W), int(30 * k) or 1, seed + 2) - .5) * .9
    canvas = np.ones_like(img) * np.array([.92, .88, .78]) * .5 + _blur(ref, 6 * k) * .5

    def cols(iy, ix, rng, r=ref):
        c = r[iy, ix]
        # rule: broken colour: each dab shifts hue a little (swap a bit of energy between channels)
        jit = (rng.random(c.shape) - .5) * .3
        return np.clip(c + jit - jit.mean(-1, keepdims=True) * .5, 0, 1)
    for li, (cell, ln, wd) in enumerate(((10, 18, 10), (6, 12, 6.5), (3.6, 7, 4))):
        cell, ln, wd = cell * k, ln * k, wd * k
        r = _blur(ref, .4 * wd)
        mask = None if li < 2 else _blur(np.sqrt(((canvas - r) ** 2).sum(-1)), cell) > .06
        canvas = _splat(canvas, r, ids, cell, ln, wd, ang, seed + li * 7, mask=mask, cols=lambda a, b, g, r=r: cols(a, b, g, r),
                        clip_ids=False, tex=.12, alpha=1.0)
    yy, xx = _grid(H, W)
    weave = (np.sin(xx * 1.9 / k) * np.sin(yy * 1.9 / k)) * .015
    return np.clip(canvas * (1 + weave[..., None]), 0, 1)


# ================================================================ pointillism (Seurat)
POINT_PAL = np.array([[.95, .93, .85], [.98, .85, .2], [.95, .55, .12], [.85, .18, .15], [.88, .4, .6],
                      [.5, .25, .6], [.15, .25, .7], [.25, .55, .85], [.15, .55, .35], [.55, .75, .25],
                      [.35, .22, .15], [.7, .85, .95]], np.float32)


def pointillism(img, ids, depth, seed=0):
    """Seurat / Signac: round dots of a few pure pigments; each dot picks a pigment at random weighted by how close
    it is to the local colour, so neighbouring dots mix optically; light canvas between the dots."""
    H, W = img.shape[:2]
    k = H / 512.0
    ref = _sat(img, 1.25)
    pal = POINT_PAL
    canvas = np.ones_like(img) * np.array([.95, .93, .86]) * .7 + _blur(ref, 6 * k) * .3

    def cols(iy, ix, rng, r=None):
        c = r[iy, ix]
        d = ((c[..., None, :] - pal) ** 2).sum(-1)
        p = np.exp(-d / .012)
        p /= p.sum(-1, keepdims=True)
        cum = p.cumsum(-1)
        pick = (rng.random(c.shape[:2] + (1,)) < cum).argmax(-1)
        out = pal[pick]
        # rule: half the dots keep the true local colour, so shapes still read at a distance
        keep = rng.random(c.shape[:2]) < .45
        return np.where(keep[..., None], np.clip(c * 1.05, 0, 1), out * (.85 + .3 * c.mean(-1, keepdims=True)))
    for li, (cell, wd) in enumerate(((6.5, 7.0), (5.0, 5.6))):
        r = _blur(ref, 1.2 * k)
        canvas = _splat(canvas, r, ids, cell * k, 0.0, wd * k, 0.0, seed + li * 5,
                        cols=lambda a, b, g, r=r: cols(a, b, g, r), clip_ids=False, tex=.05, alpha=1.0, lenjit=0)
    return np.clip(canvas, 0, 1)


# ================================================================ van Gogh
def vangogh(img, ids, depth, seed=0):
    """Van Gogh: thick parallel strokes that flow along the forms (line integral convolution of stroke noise along
    the isophotes), the sky churned by curl-noise vortices, a saturated palette pulled toward cobalt / ultramarine /
    chrome yellow / viridian, dark blue contour strokes."""
    H, W = img.shape[:2]
    k = H / 512.0
    rng = np.random.default_rng(seed)
    sky = ids == -2
    ang, st = _orient(img, 6 * k, fallback=0.0)
    vx, vy = np.cos(ang), np.sin(ang)
    # curl noise swirls (stream function psi -> velocity (dpsi/dy, -dpsi/dx)) + a few vortices in the sky
    psi = _fbm((H, W), int(110 * k) or 1, seed + 4, oct=3) * 60 * k
    yy, xx = _grid(H, W)
    for _ in range(3):
        cyv, cxv = rng.uniform(.05, .45) * H, rng.uniform(.1, .9) * W
        rr = rng.uniform(.08, .16) * W
        psi = psi + rr * np.exp(-((yy - cyv) ** 2 + (xx - cxv) ** 2) / (2 * rr * rr)) * rng.choice([-1, 1]) * 1.6
    gy, gx = np.gradient(psi)
    cvx, cvy = gy, -gx
    n = np.hypot(cvx, cvy) + 1e-6
    cvx, cvy = cvx / n, cvy / n
    w = np.where(sky, .9, .35 * (1 - st))[...]
    w = _blur(w.astype(np.float32), 3 * k)
    # align curl to the orientation sign before blending
    sgn = np.sign(cvx * vx + cvy * vy + 1e-6)
    fx, fy = vx * sgn * (1 - w) + cvx * w, vy * sgn * (1 - w) + cvy * w
    n = np.hypot(fx, fy) + 1e-6
    fx, fy = fx / n, fy / n
    # palette pull
    pal = np.array([[.07, .14, .42], [.15, .3, .7], [.4, .6, .9], [.85, .9, .95], [.98, .85, .2], [.95, .62, .12],
                    [.75, .3, .1], [.1, .4, .3], [.35, .6, .25], [.65, .75, .3], [.55, .35, .2], [.9, .9, .7]], np.float32)
    ref = _sat(_region_flat(img, ids, 2 * k) * .6 + img * .4, 1.45)
    q = pal[_nearest(ref, pal)]
    base = ref * .55 + q * .45
    # stroke texture: sparse noise smeared along the field
    noise = (rng.random((H, W)) < .12).astype(np.float32) + rng.random((H, W)) * .3
    noise = _blur(noise, .6 * k)
    strokes = _lic(noise, None, int(9 * k) + 3, vec=(fx, fy), h=1.0)
    strokes = (strokes - strokes.mean()) / (strokes.std() + 1e-6)
    colsmear = np.stack([_lic(base[..., c], None, int(5 * k) + 2, vec=(fx, fy)) for c in range(3)], -1)
    # rule: each stroke alternates between a lighter and a darker version of the local colour (paint ridges)
    out = colsmear * (1 + strokes[..., None] * .16)
    lighter = np.clip(colsmear * 1.25 + .08, 0, 1)
    out = np.where((strokes > 1.1)[..., None], lighter, out)
    # contours in dark ultramarine
    e = _edges(ids, depth, img, cthr=.25)
    line = _line(e, 2.6 * k)
    line = line * (_noise((H, W), int(12 * k) or 1, seed + 8) > .3)
    out = out * (1 - line[..., None] * .75) + np.array([.08, .12, .35]) * line[..., None] * .75
    # impasto relief
    ey, ex = np.gradient(_blur(strokes, .8 * k))
    out = out * (1 + np.clip(-(ex + ey) * .25, -.15, .15)[..., None])
    return np.clip(out, 0, 1)


# ================================================================ watercolor
def watercolor(img, ids, depth, seed=0):
    """Transparent watercolour: bright clean washes (colour as transmittance raised to the pigment concentration, so
    thin paint = paper white), darker pigment pooled at the wet edges, blooms (cauliflower backruns), granulation in
    the paper tooth, highlights left unpainted, a graded sky wash, faint pencil underdrawing and a deckled
    unpainted margin."""
    H, W = img.shape[:2]
    k = H / 512.0
    im, idw = _warp([img, ids], H, W, 2.2 * k, 45 * k, seed, orders=[1, 0])
    L = _lum(im)
    flat = _region_flat(im, idw, 4 * k)
    base = _sat(flat * .7 + _blur(im, 1.5 * k) * .3, 1.55)
    # rule: pigment colour = the hue at full strength; the wash's lightness comes from concentration, not grey
    pig = np.clip(base / np.maximum(base.max(-1, keepdims=True), .25) * np.clip(base.max(-1, keepdims=True) * 1.1, .35, 1), .02, 1)
    sky = idw == -2
    obj = idw >= 0
    conc = np.clip(.55 + (1 - L) * .9, .3, 1.6)
    # shadow glaze: a second transparent layer where the render is darker than its region
    rel = L / np.maximum(_lum(flat), 1e-3)
    conc = conc + np.clip(.9 - rel, 0, .6) * 1.2
    # wet edges: pigment pools inside every wash border
    e = _id_edges(idw)
    edist = ndi.distance_transform_edt(~e)
    conc = conc + np.exp(-edist / (1.8 * k)) * .55
    # blooms: backruns push pigment outwards leaving a pale centre and a dark frilly rim
    bl = _fbm((H, W), int(34 * k) or 1, seed + 11)
    thr = np.percentile(bl, 80)
    fr = (_noise((H, W), max(1, int(3 * k)), seed + 12) - .5) * .03
    rim = np.exp(-np.abs(bl - thr + fr) / .006) * (~sky)
    conc = conc * np.where(bl > thr, .55, 1.0) + rim * .5
    # granulation and uneven flow
    gran = _fbm((H, W), max(1, int(3 * k)), seed + 3) - .5
    flow = _fbm((H, W), int(70 * k) or 1, seed + 4) - .5
    conc = conc * (1 + gran * .45 + flow * .5)
    # highlights left as paper
    conc = conc * np.where(obj, 1 - _smooth(L, .78, .95) * .9, 1.0)
    # sky: a graded wash from the top, clouds left white
    yy, xx = _grid(H, W)
    skyrows = np.where(sky.any(1))[0]
    hz = skyrows.max() if len(skyrows) else H * .4
    grad = np.clip(1 - yy / max(hz, 1), 0, 1) ** .8
    cloud = _smooth(L - _blur(L, 30 * k), .02, .12) * _smooth(L, .75, .95)
    conc = np.where(sky, (.25 + .95 * grad) * (1 - cloud * .9) * (1 + flow * .8), conc)
    # background (ground, walls) paler than the subject
    conc = np.where((idw < 0) & ~sky, conc * .75, conc)
    # deckled unpainted margin
    dm = np.minimum(np.minimum(yy, H - 1 - yy), np.minimum(xx, W - 1 - xx)) / (22 * k)
    conc = conc * _smooth(dm + (_fbm((H, W), int(30 * k) or 1, seed + 5) - .5) * 1.1, .3, .9)
    conc = np.clip(_blur(conc, .7 * k), 0, 2.2)
    paper = _paper(H, W, seed, k, tone=(.985, .975, .95), amt=.05)
    out = paper * np.power(pig, conc[..., None] * .95)
    # faint pencil underdrawing
    pe = _line(_edges(idw, depth, im, cthr=9), 1.0 * k) * (_noise((H, W), int(8 * k) or 1, seed + 6) > .35)
    out = out * (1 - pe[..., None] * .22)
    return np.clip(out, 0, 1)


# ================================================================ sketch (pencil)
def sketch(img, ids, depth, seed=0):
    H, W = img.shape[:2]
    k = H / 512.0
    L = _blur(_lum(img), .8 * k)
    e = _edges(ids, depth, img, cthr=.09)
    e = ndi.binary_dilation(e, iterations=max(1, int(round(.8 * k))))
    ink = ndi.gaussian_filter(e.astype(float), .6 * k)
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    wob = (_noise((H, W), int(30 * k) or 1, seed) - .5) * 6 * k
    sp = max(3.0, 5 * k)
    h1 = (np.abs(((xx + yy + wob) / sp) % 1 - .5) < .12)
    h2 = (np.abs(((xx - yy + wob) / sp) % 1 - .5) < .12)
    h3 = (np.abs(((xx + wob * .5) / (sp * .8)) % 1 - .5) < .1)
    obj = ids >= 0
    tone = np.zeros((H, W))
    tone += h1 * (L < .62) * .55
    tone += h2 * (L < .42) * .6
    tone += h3 * (L < .25) * .6
    tone *= np.where(obj, 1.0, .45)   # rule: the background is only lightly hatched
    paper = .97 + (_fbm((H, W), int(6 * k) or 1, seed + 2) - .5) * .05
    g = np.clip(paper - np.clip(ink * 1.4, 0, .9) - tone * .5, 0, 1)
    return np.stack([g * .99, g * .97, g * .93], -1)


# ================================================================ comic / cel
def comic(img, ids, depth, seed=0):
    H, W = img.shape[:2]
    k = H / 512.0
    out = np.zeros_like(img)
    L = _lum(img)
    for v in np.unique(ids):
        m = ids == v
        base = np.median(img[m], 0) if m.sum() > 10 else img[m].mean(0)
        lb = max(_lum(base[None])[0], 1e-3)
        rel = L[m] / lb
        f = np.where(rel > 1.18, 1.18, np.where(rel > .72, 1.0, .62))
        out[m] = np.clip(base[None] * f[:, None], 0, 1)
    sat = out.mean(-1, keepdims=True)
    out = np.clip(sat + (out - sat) * 1.35, 0, 1)
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    sp = max(4.0, 6 * k)
    cx, cy = (xx + yy) / sp, (xx - yy) / sp
    dots = np.hypot((cx % 1) - .5, (cy % 1) - .5) < .22
    shade = (L < np.percentile(L, 30)) & (ids >= 0)
    out = np.where((dots & shade)[..., None], out * .7, out)
    e = _edges(ids, depth, img, cthr=.2)
    e = ndi.binary_dilation(e, iterations=max(1, int(round(1.2 * k))))
    return np.where(e[..., None], .06, out)


# ================================================================ ukiyo-e
UKIYO_PAL = np.array([[.15, .23, .42], [.24, .38, .58], [.55, .69, .76], [.80, .27, .17], [.86, .62, .30],
                      [.17, .15, .14], [.45, .54, .36], [.66, .71, .48], [.85, .60, .55], [.55, .36, .24],
                      [.56, .55, .51], [.93, .89, .78], [.33, .40, .27], [.75, .45, .30]], np.float32)


def ukiyoe(img, ids, depth, seed=0):
    """Japanese woodblock print (Hokusai / Hiroshige): every region flattened to two tones of a traditional pigment
    set (Prussian blue, indigo, vermilion, ochre, sage), a black key-block line, a bokashi (graded) sky from deep
    Prussian blue to the paper colour, a pink band at the horizon at dusk, woodgrain in the flat colour areas,
    slight misregistration and washi paper."""
    H, W = img.shape[:2]
    k = H / 512.0
    sky = ids == -2
    flat = _region_flat(img, ids, 3 * k)
    L = _lum(img)
    rel = L / np.maximum(_lum(flat), 1e-3)
    tone = np.where(rel < .78, .74, np.where(rel > 1.2, 1.12, 1.0))
    col = _sat(flat, 1.1) * tone[..., None]
    q = UKIYO_PAL[_nearest(col, UKIYO_PAL)]
    q = q * .8 + col * .2
    # bokashi sky
    yy, xx = _grid(H, W)
    rows = np.where(sky.any(1))[0]
    hz = rows.max() + 1 if len(rows) else H * .4
    t = np.clip(yy / max(hz, 1), 0, 1)
    skym = img[sky].mean(0) if sky.any() else np.array([.5, .6, .8])
    warm = skym[0] > skym[2] * 1.05
    top = np.array([.13, .22, .43])
    paperc = np.array([.93, .88, .76])
    band = np.array([.88, .55, .45]) if warm else np.array([.75, .82, .82])
    g = np.clip(t / .55, 0, 1)
    skyc = top * (1 - g[..., None]) + paperc * g[..., None]
    skyc = skyc * (1 - (_smooth(t, .7, .98) * .6)[..., None]) + band * (_smooth(t, .7, .98) * .6)[..., None]
    # stylised cloud bands: thin horizontal paper-coloured streaks where the render has clouds
    cl = _smooth(_blur(L, 4 * k) - _blur(L, 25 * k), .015, .06)
    skyc = skyc * (1 - cl[..., None] * .7) + paperc * cl[..., None] * .7
    q = np.where(sky[..., None], skyc, q)
    # water / ground: horizontal pattern lines like carved wave/grass marks
    gnd = ids == -1
    marks = (np.abs(((yy + (_noise((H, W), int(30 * k) or 1, seed + 9) - .5) * 14 * k) / (9 * k)) % 1 - .5) < .08) & gnd
    marks &= _noise((H, W), int(40 * k) or 1, seed + 10, sy=int(6 * k) or 1) > .55
    q = np.where(marks[..., None], q * .8, q)
    # woodgrain in flat areas
    grain = _noise((H, W), int(40 * k) or 1, seed + 3, sy=max(1, int(2 * k))) - .5
    q = q * (1 + grain[..., None] * .07)
    # misregistration: colour block shifted 1px against the key block
    sh = max(1, int(round(1.2 * k)))
    q = np.roll(q, (sh, -sh), axis=(0, 1))
    # key block lines (sumi)
    e = _edges(ids, depth, img, dthr=.06, cthr=.22)
    wv = 1.6 * k + (_noise((H, W), int(20 * k) or 1, seed + 7)) * 1.4 * k
    d = ndi.distance_transform_edt(~e)
    line = np.clip((wv - d) / .8, 0, 1)
    paper = _paper(H, W, seed, k, tone=(.95, .91, .8), amt=.06)
    out = q * paper / .93
    out = out * (1 - line[..., None]) + np.array([.12, .1, .1]) * line[..., None]
    # rule: ink is absorbed by the paper: soften slightly, add fibre speckle
    out = _blur(out, .45 * k)
    return np.clip(out, 0, 1)


# ================================================================ stained glass
def stainedglass(img, ids, depth, seed=0):
    """Stained glass: Voronoi glass pieces (smaller on the subject), split again at object and colour boundaries,
    each piece one saturated glass colour that glows brighter at its centre (backlit), mottled 'cathedral glass'
    texture, dark lead came between pieces with a soft halo of light."""
    from scipy.spatial import cKDTree
    H, W = img.shape[:2]
    k = H / 512.0
    rng = np.random.default_rng(seed)
    obj = ids >= 0
    pts = []
    for sp, m in ((40 * k, ~obj), (18 * k, obj)):
        gy, gx = np.mgrid[0:H:sp, 0:W:sp]
        py = gy.ravel() + rng.random(gy.size) * sp
        px = gx.ravel() + rng.random(gx.size) * sp
        ok = (py < H) & (px < W)
        py, px = py[ok], px[ok]
        keep = m[py.astype(int), px.astype(int)]
        pts.append(np.c_[px[keep], py[keep]])
    pts = np.concatenate(pts)
    yy, xx = _grid(H, W)
    P = np.c_[xx.ravel(), yy.ravel()]
    _, lab = cKDTree(pts).query(P, k=1)
    lab = lab.reshape(H, W)
    sm = _blur(img, 2.5 * k)
    cen = _kmeans(sm, 7, seed)
    q = _nearest(sm, cen)
    q = ndi.median_filter(q, size=max(3, int(5 * k) | 1))
    key = (lab.astype(np.int64) * 64 + (np.clip(ids, -3, 50) + 3)) * 8 + q
    _, inv = np.unique(key, return_inverse=True)
    inv = inv.reshape(H, W)
    n = inv.max() + 1
    cnt = np.bincount(inv.ravel(), minlength=n)
    col = np.stack([np.bincount(inv.ravel(), img[..., c].ravel(), minlength=n) for c in range(3)], -1) / np.maximum(cnt, 1)[:, None]
    # glass colour: saturated, value lifted
    mx = col.max(-1, keepdims=True)
    col = _sat(col[None], 1.9)[0]
    col = col / np.maximum(col.max(-1, keepdims=True), 1e-3) * np.clip(mx * 1.1 + .1, .35, .95)
    # rule: near-white / grey pieces become pale tinted cathedral glass (amber, sea green, pale blue), never dull grey
    chroma = col.max(-1) - col.min(-1)
    tints = np.array([[.98, .88, .6], [.75, .9, .8], [.75, .85, .98], [.95, .8, .75]], np.float32)
    tc = tints[rng.integers(0, 4, n)] * np.clip(mx * 1.05, .4, .95)
    pale = (chroma < .12)[:, None]
    col = np.where(pale, tc * .7 + col * .3, col)
    col = col * (1 + (rng.random((n, 1)) - .5) * .18)
    c = col[inv]
    e = _id_edges(inv)
    d = ndi.distance_transform_edt(~e)
    lw = 1.7 * k
    glow = _smooth(d, lw, lw + 9 * k)
    mott = _fbm((H, W), max(1, int(7 * k)), seed + 2) - .5
    streak = _noise((H, W), max(1, int(3 * k)), seed + 3, sy=max(1, int(25 * k))) - .5
    c = c * (.72 + .4 * glow[..., None]) * (1 + (mott * .35 + streak * .15)[..., None])
    lead = np.clip((lw - d) / .9 + .5, 0, 1)
    halo = _blur(np.clip(c - .55, 0, 1), 5 * k) * .5
    out = c + halo
    hl = np.clip(1 - np.abs(d - lw * .4) / (.6 * k), 0, 1) * .12
    out = out * (1 - lead[..., None]) + (np.array([.07, .07, .08]) + hl[..., None]) * lead[..., None]
    return np.clip(out, 0, 1)


# ================================================================ mosaic
def mosaic(img, ids, depth, seed=0):
    """Mosaic: tile seeds laid on offset curves of the image's edges (rows of tesserae follow the contours, as in
    Roman / Byzantine opus vermiculatum), Voronoi tiles, colours from a limited stone/glass palette, light grout,
    bevelled tile faces with a little gloss."""
    from scipy.spatial import cKDTree
    H, W = img.shape[:2]
    k = H / 512.0
    rng = np.random.default_rng(seed)
    s = 11.0 * k
    e = _edges(ids, depth, _blur(img, 1.5 * k), cthr=.07)
    d = ndi.distance_transform_edt(~e)
    band = np.abs((d % s) - s / 2) < .75
    ys, xs = np.nonzero(band)
    cell = s * .82
    key = (ys / cell).astype(np.int64) * 100000 + (xs / cell).astype(np.int64)
    order = rng.permutation(len(key))
    _, first = np.unique(key[order], return_index=True)
    sel = order[first]
    pts = np.c_[xs[sel], ys[sel]].astype(np.float32) + rng.random((len(sel), 2)) * .5
    yy, xx = _grid(H, W)
    dd, lab = cKDTree(pts).query(np.c_[xx.ravel(), yy.ravel()], k=2)
    d1, d2 = dd[:, 0].reshape(H, W), dd[:, 1].reshape(H, W)
    lab = lab[:, 0].reshape(H, W)
    ref = _sat(_blur(img, 1.0 * k), 1.45)
    pal = _kmeans(ref, 18, seed)
    tc = ref[np.clip(pts[:, 1].astype(int), 0, H - 1), np.clip(pts[:, 0].astype(int), 0, W - 1)]
    tc = pal[_nearest(tc[None], pal)[0]] * .35 + tc * .65
    tc = tc * (1 + (rng.random((len(tc), 1)) - .5) * .14)
    c = tc[lab]
    gap = (d2 - d1)
    grout_w = 1.0 * k
    inside = _smooth(gap, grout_w * .6, grout_w * 1.2) * (1 - _smooth(d1, s * .62, s * .8))
    bevel = _smooth(gap, grout_w, grout_w + 2.5 * k)
    c = c * (.82 + .18 * bevel[..., None]) * (1 + (_noise((H, W), max(1, int(2 * k)), seed + 4) - .5)[..., None] * .08)
    gloss = np.clip(1 - np.abs(gap - grout_w - 1.2 * k) / (1.0 * k), 0, 1) * (np.gradient(d1)[0] < 0) * .15
    c = c + gloss[..., None]
    grout = np.array([.62, .6, .56]) * (1 + (_noise((H, W), max(1, int(2 * k)), seed + 5) - .5)[..., None] * .1)
    out = grout * (1 - inside[..., None]) + c * inside[..., None]
    return np.clip(out, 0, 1)


# ================================================================ low poly
def lowpoly(img, ids, depth, seed=0):
    """Low-poly: Delaunay triangulation of points sampled on the edges (so facets follow silhouettes) plus scattered
    points (denser on the subject), each triangle filled with its mean colour; facet brightness from the surface
    normal so the planes read."""
    from scipy.spatial import Delaunay
    H, W = img.shape[:2]
    k = H / 512.0
    rng = np.random.default_rng(seed)
    e = _edges(ids, depth, _blur(img, 1.5 * k), cthr=.08)
    ey, ex = np.nonzero(e)
    ne = min(len(ey), int(420 * (1 + (ids >= 0).mean() * 2)))
    sel = rng.choice(len(ey), ne, replace=False) if len(ey) else []
    pts = [np.c_[ex[sel], ey[sel]]] if len(ey) else []
    obj = ids >= 0
    u = rng.random((2500, 2)) * [W, H]
    oi = obj[u[:, 1].astype(int), u[:, 0].astype(int)]
    keep = np.where(oi, rng.random(len(u)) < .35, rng.random(len(u)) < .06)
    pts.append(u[keep])
    b = np.linspace(0, 1, 9)
    pts.append(np.r_[np.c_[b * (W - 1), b * 0], np.c_[b * (W - 1), b * 0 + H - 1], np.c_[b * 0, b * (H - 1)], np.c_[b * 0 + W - 1, b * (H - 1)]])
    pts = np.concatenate(pts).astype(np.float64)
    tri = Delaunay(pts)
    yy, xx = _grid(H, W)
    s = tri.find_simplex(np.c_[xx.ravel() + .5, yy.ravel() + .5]).reshape(H, W)
    s = np.where(s < 0, 0, s)
    n = len(tri.simplices)
    cnt = np.bincount(s.ravel(), minlength=n)
    col = np.stack([np.bincount(s.ravel(), img[..., c].ravel(), minlength=n) for c in range(3)], -1) / np.maximum(cnt, 1)[:, None]
    nm = _normals(depth, ids, 3 * k)
    lit = np.clip((nm * np.array([-.45, -.6, .66])).sum(-1), 0, 1)
    lt = np.bincount(s.ravel(), lit.ravel(), minlength=n) / np.maximum(cnt, 1)
    col = _sat(col[None], 1.15)[0] * (.9 + .2 * lt[:, None])
    out = col[s]
    return np.clip(out, 0, 1)


# ================================================================ papercut
def papercut(img, ids, depth, seed=0):
    """Layered cut paper: the scene split into stacked sheets (sky bands, ground bands by depth, each object, and a
    lighter sheet for its lit part), each a flat paper colour with fibre texture and slightly wobbly hand-cut edges;
    every sheet casts a soft drop shadow on the sheets behind it."""
    H, W = img.shape[:2]
    k = H / 512.0
    rng = np.random.default_rng(seed)
    im, idw, dep = _warp([img, ids, np.where(np.isfinite(depth), depth, 1e6)], H, W, 1.5 * k, 22 * k, seed, orders=[1, 0, 0])
    lay = np.zeros((H, W), np.float32)
    yy, xx = _grid(H, W)
    sky = idw == -2
    # sky: 3 horizontal bands with wavy cut edges
    rows = np.where(sky.any(1))[0]
    hz = rows.max() + 1 if len(rows) else 1
    wav = (_noise((H, W), int(60 * k) or 1, seed + 2) - .5) * 30 * k
    skyb = np.clip(((yy + wav) / max(hz, 1) * 3).astype(int), 0, 2)
    lay = np.where(sky, skyb.astype(np.float32), lay)
    # ground: bands by depth (log), wavy hills
    gnd = (idw < 0) & (idw != -3)
    gnd &= ~sky
    lay = np.where(idw == -3, 8.0 + (_lum(im) > np.median(_lum(im)[idw == -3]) * 1.1 if (idw == -3).any() else 0), lay)
    if gnd.any():
        ld = np.log(np.maximum(dep, 1e-3))
        lo, hi = np.percentile(ld[gnd], 2), np.percentile(ld[gnd], 98)
        gb = np.clip(((hi - ld + wav / (40 * k) * (hi - lo) * .3) / max(hi - lo, 1e-3) * 4).astype(int), 0, 3)
        lay = np.where(gnd, 4 + gb.astype(np.float32), lay)
    # objects: farther first; the lit half of each object is its own sheet on top
    objs = [v for v in np.unique(idw) if v >= 0]
    objs.sort(key=lambda v: -np.median(dep[idw == v]))
    L = _lum(im)
    for r, v in enumerate(objs):
        m = idw == v
        med = np.median(L[m])
        lay = np.where(m, 10 + 2 * r + (L > med * 1.12) * 1.0, lay)
    lay = ndi.median_filter(lay, size=max(3, int(3 * k) | 1))
    levels = np.unique(lay)
    out = np.zeros_like(img)
    for lv in levels:
        m = lay == lv
        c = np.median(im[m], 0)
        c = _sat(c[None, None], 1.25)[0, 0]
        c = c * .85 + np.array([.95, .93, .88]) * .15
        out[m] = c * (1 + (rng.random() - .5) * .06)
    # drop shadows: every nearer sheet shades the ones behind, offset down-right
    sh = np.zeros((H, W), np.float32)
    off = max(1, int(round(4 * k)))
    for lv in levels[:-1]:
        above = (lay > lv).astype(np.float32)
        s = _blur(np.roll(above, (off, off // 2 + 1), axis=(0, 1)), 3.0 * k)
        sh = np.where(lay == lv, np.maximum(sh, s * (1 - above)), sh)
    out = out * (1 - sh[..., None] * .45)
    # cut edge highlight (paper thickness catching the light on the upper-left edge of each sheet)
    hi_e = (lay > np.roll(lay, (1, 1), axis=(0, 1))).astype(np.float32)
    out = out + _blur(hi_e, .6 * k)[..., None] * .12
    fib = _paper(H, W, seed, k, tone=(1, 1, 1), amt=.07)
    return np.clip(out * fib, 0, 1)


# ================================================================ clay / plasticine
def clay(img, ids, depth, seed=0):
    """Claymation: colours simplified to a few saturated plasticine colours, rounded puffy shading from smoothed
    depth normals (wrap diffuse + soft sheen), fingerprint ripples and small dents, creases where pieces meet, and a
    shallow-focus miniature-set background."""
    H, W = img.shape[:2]
    k = H / 512.0
    rng = np.random.default_rng(seed)
    obj = ids >= 0
    sm = _region_flat(img, ids, 2.5 * k)
    pal = _kmeans(sm, 10, seed, mask=obj if obj.sum() > 200 else None)
    q = _nearest(sm, pal)
    q = ndi.median_filter(q, size=max(3, int(7 * k) | 1))
    alb = _sat(pal[q], 1.55)
    # rule: plasticine is never dark: lift the albedo's value
    alb = alb / np.maximum(alb.max(-1, keepdims=True), 1e-3) * np.clip(alb.max(-1, keepdims=True) * 1.15 + .12, 0, .95)
    nm = _normals(depth, ids, 6 * k)
    # fingerprints and dents as bumps on the normal
    yy, xx = _grid(H, W)
    bump = (_fbm((H, W), max(1, int(9 * k)), seed + 5) - .5) * 1.2
    ys, xs = np.nonzero(obj) if obj.any() else (np.array([0]), np.array([0]))
    for _ in range(14):
        j = rng.integers(len(ys))
        r = np.hypot(yy - ys[j], xx - xs[j])
        bump = bump + np.sin(r / (1.6 * k)) * np.exp(-r / (9 * k)) * .5
    by, bx = np.gradient(_blur(bump, .8 * k))
    nb = nm + np.stack([-bx, -by, np.zeros_like(bx)], -1) * .5 * obj[..., None]
    nb = nb / np.linalg.norm(nb, axis=-1, keepdims=True)
    l = np.array([-.5, -.6, .62])
    l = l / np.linalg.norm(l)
    ndl = (nb * l).sum(-1)
    wrap = np.clip((ndl + .45) / 1.45, 0, 1)
    hv = l + np.array([0, 0, 1.0])
    hv = hv / np.linalg.norm(hv)
    spec = np.clip((nb * hv).sum(-1), 0, 1) ** 18 * .22
    # keep the render's cast shadows / AO (ratio of the render to its flattened colour)
    L = _lum(img)
    occ = np.clip(_blur(L, 1.5 * k) / np.maximum(_lum(sm), 1e-3), .45, 1.1)
    shade = (.35 + .75 * wrap) * (occ * .6 + .4)
    c = alb * shade[..., None] + spec[..., None]
    # creases where pieces of clay meet
    e = _id_edges(ids)
    cr = np.exp(-ndi.distance_transform_edt(~e) / (1.3 * k))
    c = c * (1 - cr[..., None] * .35)
    # background: soft focus miniature set
    bg = _blur(_sat(img, 1.15), 3.5 * k)
    out = np.where(obj[..., None], c, bg)
    edge = _blur(obj.astype(np.float32), 1.0 * k)[..., None]
    out = np.where(obj[..., None], out, out * (1 - edge * .3))
    return np.clip(out, 0, 1)


# ================================================================ charcoal
def charcoal(img, ids, depth, seed=0):
    """Charcoal on toned paper: smudged tone laid with directional strokes, deposit only on the paper's tooth (grainy),
    heavy broken contours, white chalk on the highlights, a smudged blank background."""
    H, W = img.shape[:2]
    k = H / 512.0
    rng = np.random.default_rng(seed)
    L = _blur(_lum(img), 1.0 * k)
    obj = ids >= 0
    tone = np.clip(1 - L * 1.1, 0, 1) ** 1.15
    tone = np.where(obj, tone, tone * .45 * (_noise((H, W), int(50 * k) or 1, seed + 2) * .8 + .4))
    sky = ids == -2
    tone = np.where(sky, tone * .25, tone)
    ang, _ = _orient(img, 5 * k, fallback=.7)
    streak = _lic((rng.random((H, W)) < .2).astype(np.float32), ang, int(8 * k) + 2)
    streak = (streak - streak.mean()) / (streak.std() + 1e-6)
    tone = np.clip(tone * (1 + streak * .22), 0, 1)
    tooth = _fbm((H, W), max(1, int(2.5 * k)), seed + 3) + (rng.random((H, W)) - .5) * .25
    tooth = (tooth - tooth.min()) / (np.ptp(tooth) + 1e-6)
    dep_ = np.clip((tone * 1.35 - tooth * .65) / .35, 0, 1)
    dep_ = _blur(dep_, .5 * k) * .9 + _blur(tone, 3 * k) * .25
    e = _edges(ids, depth, img, cthr=.14)
    wv = 1.3 * k + _noise((H, W), int(10 * k) or 1, seed + 4) * 2.2 * k
    line = np.clip((wv - ndi.distance_transform_edt(~e)) / (.8 * k), 0, 1)
    line *= np.clip((rng.random((H, W)) * .6 + .6 - tooth * .3), 0, 1)
    dark = np.clip(dep_ * .85 + line * .9, 0, 1)
    paper = _paper(H, W, seed, k, tone=(.86, .83, .77), amt=.05)
    out = paper * (1 - dark[..., None] * .92)
    chalk = (_smooth(_lum(img), .82, .97) * obj * (tooth > .45))
    out = out + chalk[..., None] * .2
    return np.clip(out, 0, 1)


# ================================================================ ink wash (sumi-e)
def inkwash(img, ids, depth, seed=0):
    """Sumi-e ink wash: the subject in three ink tones laid as wet washes (darker wet edges, soft bleeding), a
    dry-brush contour of varying width, the background mostly empty rice paper with a pale distant wash, and a red
    seal in the corner."""
    H, W = img.shape[:2]
    k = H / 512.0
    rng = np.random.default_rng(seed)
    im, idw = _warp([img, ids], H, W, 1.5 * k, 30 * k, seed, orders=[1, 0])
    obj = idw >= 0
    sky = idw == -2
    L = _lum(_region_flat(im, idw, 2 * k)) * .5 + _lum(_blur(im, 1.5 * k)) * .5
    c = 1 - L
    lv = np.where(c > .62, .85, np.where(c > .4, .5, np.where(c > .22, .25, .06)))
    lv = np.where(obj, lv, np.where(sky, 0.0, lv * .45))
    # distant ground: only a few soft horizontal washes fading downward
    gnd = (idw == -1)
    yy, xx = _grid(H, W)
    # rule: the ground is mostly empty paper; only the shadows under the subject and a few horizontal strokes
    fade = _smooth(_noise((H, W), int(120 * k) or 1, seed + 6, sy=int(10 * k) or 1), .62, .8) * .5
    near = _blur(obj.astype(np.float32), 18 * k) * 2.5
    lv = np.where(gnd | (idw == -3), np.where(c > .45, lv * np.clip(near, 0, 1), lv * fade), lv)
    # wet edges in each tone region
    lab = (lv * 10).astype(int) * 100 + np.clip(idw, -3, 90) + 3
    e = _id_edges(lab)
    wet = np.exp(-ndi.distance_transform_edt(~e) / (1.5 * k))
    lvb = _blur(lv, 1.6 * k) * (1 + (_fbm((H, W), max(1, int(6 * k)), seed + 2) - .5) * .5)
    ink = np.clip(lvb + wet * lv * .35, 0, 1)
    # dry brush contours on the subject
    oe = _edges(idw, depth, im, cthr=.2) & (ndi.binary_dilation(obj, iterations=2))
    w = (1.0 + 2.5 * _noise((H, W), int(25 * k) or 1, seed + 3)) * k
    line = np.clip((w - ndi.distance_transform_edt(~oe)) / (.7 * k), 0, 1)
    ang, _ = _orient(im, 3 * k)
    dry = _lic((rng.random((H, W)) < .55).astype(np.float32), ang, int(5 * k) + 2)
    line = line * _smooth(dry, .35, .6)
    ink = np.clip(np.maximum(ink, line * .95), 0, 1)
    paper = _paper(H, W, seed, k, tone=(.95, .93, .87), amt=.06)
    out = paper * (1 - ink[..., None] * np.array([.88, .88, .86]))
    return np.clip(_seal(out, H, W, k, seed), 0, 1)


# ================================================================ crayon / child's drawing
CRAYON_PAL = np.array([[.9, .15, .15], [1, .5, .1], [1, .85, .1], [.3, .7, .2], [.1, .45, .2], [.2, .45, .9],
                       [.45, .7, 1], [.5, .25, .7], [1, .5, .7], [.55, .3, .15], [.1, .1, .1], [.55, .55, .55],
                       [.98, .95, .9], [.85, .65, .45]], np.float32)


def crayon(img, ids, depth, seed=0):
    """A child's crayon drawing: wobbly thick outlines, bright crayon-box colours scribbled back and forth in one
    direction per shape (gaps of white paper), the sky a blue strip at the top with a sun in the corner, green
    scribble ground, waxy texture caught on the paper grain."""
    H, W = img.shape[:2]
    k = H / 512.0
    rng = np.random.default_rng(seed)
    im, idw = _warp([img, ids], H, W, 6 * k, 55 * k, seed, orders=[1, 0])
    flat = _region_flat(im, idw, 4 * k)
    q = CRAYON_PAL[_nearest(_sat(flat, 1.6), CRAYON_PAL)]
    yy, xx = _grid(H, W)
    sky = idw == -2
    gnd = idw == -1
    obj = idw >= 0
    # scribble direction per region
    ang = np.zeros((H, W), np.float32)
    for v in np.unique(idw):
        ang[idw == v] = rng.uniform(0, np.pi)
    ang = np.where(sky, .05, ang)
    sp = 5.5 * k
    ph = (xx * np.cos(ang + np.pi / 2) + yy * np.sin(ang + np.pi / 2)) / sp + (_noise((H, W), int(20 * k) or 1, seed + 2) - .5) * 2 \
        + (_noise((H, W), int(6 * k) or 1, seed + 8) - .5) * 1.2
    scrib = np.abs(np.sin(ph * np.pi))
    grain = _fbm((H, W), max(1, int(2 * k)), seed + 3)
    cov = np.clip((scrib - .25) * 2.0 - (grain - .5) * 1.6, 0, 1)
    # sky: only a strip at the top
    rows = np.where(sky.any(1))[0]
    hz = rows.max() if len(rows) else H * .3
    skycov = 1 - _smooth(yy / max(hz, 1) + (_noise((H, W), int(40 * k) or 1, seed + 4) - .5) * .25, .25, .4)
    q = np.where(sky[..., None], np.array([.2, .45, .9]), q)
    cov = np.where(sky, cov * skycov, cov)
    q = np.where(gnd[..., None] & (_lum(flat) > .25)[..., None] & (flat[..., 1] > flat[..., 2])[..., None], np.array([.3, .7, .2]), q)
    cov = np.where(gnd, cov * .85, cov)
    paper = _paper(H, W, seed, k, tone=(.99, .985, .97), amt=.03)
    out = paper * (1 - cov[..., None]) + q * cov[..., None]
    # sun in the top corner if there is sky up there
    if sky[:int(H * .3), int(W * .65):].mean() > .6 and _lum(img[sky]).mean() > .45:
        cx, cy, r = W * .84, H * .14, 32 * k
        rr = np.hypot(xx - cx, yy - cy)
        a = np.arctan2(yy - cy, xx - cx)
        sun = (rr < r) * np.clip((np.abs(np.sin(ph * np.pi)) - .1) * 3, 0, 1)
        rays = (rr > r * 1.25) & (rr < r * 1.9) & (np.abs(((a / (2 * np.pi) * 12) % 1) - .5) < .07)
        ring = np.abs(rr - r) < 2 * k
        out = np.where((sun > .3)[..., None], np.array([1, .85, .1]), out)
        out = np.where((rays | ring)[..., None], np.array([1, .6, .05]), out)
    # thick wobbly outlines in a darker crayon
    e = _edges(idw, depth, im, cthr=.3)
    w = 2.2 * k + _noise((H, W), int(15 * k) or 1, seed + 5) * 1.6 * k
    line = np.clip((w - ndi.distance_transform_edt(~e)) / (.8 * k), 0, 1) * np.clip(1.4 - grain * .9, 0, 1)
    lc = np.where(obj[..., None], q * .45, np.array([.15, .15, .15]))
    out = out * (1 - line[..., None]) + lc * line[..., None]
    return np.clip(out, 0, 1)


# ================================================================ blueprint
def blueprint(img, ids, depth, seed=0):
    """Blueprint: white technical line work (silhouettes, depth breaks and creases from the normal buffer, detail
    edges finer) on Prussian-blue paper with a drafting grid, centre lines, dimension lines with arrowheads around
    the subject, a double border and a title block."""
    H, W = img.shape[:2]
    k = H / 512.0
    yy, xx = _grid(H, W)
    bg = np.array([.09, .27, .55]) * (1 + (_fbm((H, W), int(40 * k) or 1, seed) - .5)[..., None] * .12)
    g1 = (np.minimum(yy % (16 * k), xx % (16 * k)) < .8 * k).astype(np.float32) * .1
    g2 = (np.minimum(yy % (80 * k), xx % (80 * k)) < 1.0 * k).astype(np.float32) * .12
    ink = np.maximum(g1, g2)
    nm = _normals(depth, ids, 1.5 * k)
    ny, nx = np.gradient(nm[..., 0])[0], np.gradient(nm[..., 1])[1]
    crease = (np.hypot(ny, nx) > .18) & (ids >= 0)
    e = _edges(ids, depth, img, dthr=.05, cthr=9) | (_id_edges(ids) & (ids != -2))
    main = _line(e, 1.7 * k)
    det = _line(crease | (_edges(ids, depth, _blur(img, 1), dthr=9, cthr=.12) & (ids >= 0)), 1.0 * k) * .6
    ink = np.maximum(ink, np.maximum(main, det))
    # faint hatch fill on the objects
    hat = (np.abs(((xx + yy) / (7 * k)) % 1 - .5) < .07) & (ids >= 0)
    ink = np.maximum(ink, hat * .18)
    bb = _bbox_main(ids)
    if bb is not None:
        y0, y1, x0, x1 = [float(v) for v in bb]
        m = 10 * k
        lw = .7 * k
        def hline(y, a, b, w=lw):
            return ((np.abs(yy - y) < w) & (xx >= a) & (xx <= b)).astype(np.float32)

        def vline(x, a, b, w=lw):
            return ((np.abs(xx - x) < w) & (yy >= a) & (yy <= b)).astype(np.float32)
        dy = min(y1 + 2.5 * m, H - 6 * m)
        dx = min(x1 + 2.5 * m, W - 6 * m)
        dims = hline(dy, x0, x1) + vline(x0, y1 + m * .5, dy + m * .6) + vline(x1, y1 + m * .5, dy + m * .6)
        dims += vline(dx, y0, y1) + hline(y0, x1 + m * .5, dx + m * .6) + hline(y1, x1 + m * .5, dx + m * .6)
        # arrowheads (small triangles)
        for (ax, ay, sx, sy) in ((x0, dy, 1, 0), (x1, dy, -1, 0), (dx, y0, 0, 1), (dx, y1, 0, -1)):
            u = (xx - ax) * sx + (yy - ay) * sy
            v = np.abs((xx - ax) * sy - (yy - ay) * sx)
            dims += ((u >= 0) & (u < 3 * m / 4) & (v < u * .3 + .3)).astype(np.float32)
        # dash-dot centre line
        cxl = (x0 + x1) / 2
        dash = ((yy % (14 * k)) < 8 * k) | (np.abs((yy % (14 * k)) - 11 * k) < 1 * k)
        dims += vline(cxl, y0 - m, y1 + m, .5 * k) * dash
        ink = np.maximum(ink, np.clip(dims, 0, 1) * .85)
    # border + title block
    b1 = 8 * k
    fr = ((np.minimum(np.minimum(yy, H - 1 - yy), np.minimum(xx, W - 1 - xx)) - b1) ** 2 < (1 * k) ** 2)
    tb = (xx > W * .66) & (yy > H * .86) & (xx < W - b1) & (yy < H - b1)
    tbl = tb & ((np.abs(xx - W * .66) < 1 * k) | (np.abs(yy - H * .86) < 1 * k) | (np.abs(yy - H * .92) < .6 * k) | (np.abs(xx - W * .82) < .6 * k))
    ticks = tb & (np.abs(((xx - W * .67) / (5 * k)) % 1 - .5) < .2) & (np.abs(yy - H * .89) < 1.2 * k) & (xx < W * .8)
    ink = np.maximum(ink, (fr | tbl).astype(np.float32) * .9)
    ink = np.maximum(ink, ticks * .6)
    ink = _blur(ink, .35 * k) * (1 - (_noise((H, W), max(1, int(2 * k)), seed + 3) - .5) * .25)
    out = bg * (1 - ink[..., None]) + np.array([.92, .95, 1.0]) * ink[..., None]
    return np.clip(out, 0, 1)


# ================================================================ neon line art
def neon(img, ids, depth, seed=0):
    """Neon sign line art: the scene almost black, every contour a glowing gas tube in its object's colour pushed to
    full saturation (white-hot core, coloured bloom at three radii), the horizon a cyan tube."""
    H, W = img.shape[:2]
    k = H / 512.0
    rng = np.random.default_rng(seed)
    obj = ids >= 0
    hues = np.array([[1, .2, .6], [.1, .9, 1], [1, .85, .2], [.6, .3, 1], [.3, 1, .4], [1, .45, .1]], np.float32)
    col = np.zeros_like(img)
    for j, v in enumerate(np.unique(ids)):
        m = ids == v
        c = np.median(img[m], 0)
        mx, mn = c.max(), c.min()
        if v < 0:
            c = np.array([.1, .9, 1.0]) if v == -1 else np.array([.6, .3, 1.0])
        elif mx - mn < .12:
            c = hues[(j + seed) % len(hues)]
        else:
            c = (c - mn) / (mx - mn + 1e-6)
            c = np.clip(c * .9 + .1, 0, 1)
        col[m] = c
    e = _edges(ids, depth, img, cthr=9)
    det = _edges(ids, depth, _blur(img, 1.0), dthr=9, cthr=.16) & obj
    core = _line(e, 2.2 * k)
    core2 = _line(det, 1.4 * k) * .7
    tube = np.maximum(core, core2)
    # dilate colour so a line on the boundary takes the object's colour
    big = ndi.grey_dilation(np.where(obj, ids, -9), size=max(3, int(5 * k) | 1))
    colx = col.copy()
    upd = (big >= 0) & ~obj
    if upd.any():
        uid = np.unique(big[upd])
        for v in uid:
            mm = upd & (big == v)
            colx[mm] = col[ids == v][0] if (ids == v).any() else col[mm]
    lc = colx * tube[..., None]
    glow = _blur(lc, 2.5 * k) * 1.6 + _blur(lc, 7 * k) * 1.6 + _blur(lc, 18 * k) * 1.2
    base = _blur(_lum(img), 2 * k)[..., None] * np.array([.05, .05, .1])
    wall = (1 + (_fbm((H, W), int(6 * k) or 1, seed) - .5) * .4)[..., None]
    out = base * wall + glow + lc * .6 + (tube ** 2)[..., None] * .55
    # flicker: a few tube segments slightly dimmer
    out = out * (1 - (_noise((H, W), int(40 * k) or 1, seed + 1) > .78)[..., None] * .25)
    return np.clip(out, 0, 1)


# ================================================================ cross-stitch / embroidery
def crossstitch(img, ids, depth, seed=0):
    """Cross-stitch: the picture reduced to a grid of stitches in a small set of floss colours (k-means), each cell an
    X of two thread strands (the top strand over the bottom one, round thread shading, twisted fibres), on Aida cloth
    with its holes; near-white cells are left as bare fabric."""
    H, W = img.shape[:2]
    k = H / 512.0
    cs = max(4, int(round(8 * k)))
    gh, gw = H // cs, W // cs
    sm = img[:gh * cs, :gw * cs].reshape(gh, cs, gw, cs, 3).mean((1, 3))
    pal = _kmeans(_sat(sm, 1.2), 14, seed, n=4000)
    q = _nearest(_sat(sm, 1.2), pal)
    fl = pal[q]
    fabric = np.array([.93, .91, .85])
    bare = (np.abs(fl - fabric).sum(-1) < .14)
    yy, xx = _grid(H, W)
    gi, gj = np.minimum((yy // cs).astype(int), gh - 1), np.minimum((xx // cs).astype(int), gw - 1)
    u, v = (xx % cs) / cs, (yy % cs) / cs
    c = fl[gi, gj]
    b = bare[gi, gj]
    w = .2
    d1 = np.abs(u - v) / math.sqrt(2)          # top strand "\"
    d2 = np.abs(u + v - 1) / math.sqrt(2)      # bottom strand "/"
    in1, in2 = d1 < w, d2 < w
    prof1 = np.sqrt(np.clip(1 - (d1 / w) ** 2, 0, 1))
    prof2 = np.sqrt(np.clip(1 - (d2 / w) ** 2, 0, 1))
    tw1 = 1 + .12 * np.sin(((u + v) * 9 + d1 * 30) * np.pi)
    tw2 = 1 + .12 * np.sin(((u - v) * 9 + d2 * 30) * np.pi)
    s2 = c * (.55 + .5 * prof2[..., None]) * tw2[..., None]
    s1 = c * (.6 + .55 * prof1[..., None]) * tw1[..., None]
    # fabric with weave and holes at the cell corners
    weave = 1 + (np.sin(xx * np.pi / (cs / 4)) * np.sin(yy * np.pi / (cs / 4))) * .03
    hole = np.hypot(np.minimum(u, 1 - u), np.minimum(v, 1 - v)) < .09
    fab = fabric * weave[..., None] * np.where(hole, .72, 1.0)[..., None]
    out = fab
    st = ~b
    shadow = (d1 < w * 1.5) & ~in1 & in2
    out = np.where((in2 & st)[..., None], s2 * np.where(shadow, .8, 1.0)[..., None], out)
    out = np.where((in1 & st)[..., None], s1, out)
    return np.clip(out, 0, 1)


# ================================================================ art nouveau poster
NOUVEAU_PAL = np.array([[.93, .87, .72], [.85, .72, .50], [.78, .60, .32], [.62, .66, .50], [.42, .50, .38],
                        [.80, .55, .48], [.62, .33, .26], [.36, .42, .50], [.55, .62, .66], [.30, .24, .20],
                        [.95, .80, .60], [.70, .48, .55]], np.float32)


def nouveau(img, ids, depth, seed=0):
    """Art nouveau poster (Mucha): flat muted colours, a thick flowing brown contour, the background replaced by a
    cream panel with a large gold halo ring and radiating lines behind the subject, an ornamental frame with an
    arched top and whiplash vine curves in the corners."""
    H, W = img.shape[:2]
    k = H / 512.0
    yy, xx = _grid(H, W)
    obj = ids >= 0
    sky = ids == -2
    flat = _region_flat(img, ids, 3 * k)
    rel = _lum(img) / np.maximum(_lum(flat), 1e-3)
    tone = np.where(rel < .8, .82, 1.0)
    q = NOUVEAU_PAL[_nearest(flat * tone[..., None], NOUVEAU_PAL)] * .75 + flat * tone[..., None] * .25
    bb = _bbox_main(ids)
    if bb is not None:
        y0, y1, x0, x1 = bb
        cx, cy = (x0 + x1) / 2, y0 + (y1 - y0) * .4
        R = max(y1 - y0, x1 - x0) * .62 + 20 * k
    else:
        cx, cy, R = W / 2, H * .4, W * .3
    rr = np.hypot(xx - cx, yy - cy)
    an = np.arctan2(yy - cy, xx - cx)
    bgc = np.where((rr < R)[..., None], np.array([.86, .78, .58]), np.array([.93, .88, .74]))
    rays = (rr > R) & (np.abs(((an / (2 * np.pi) * 36) % 1) - .5) < .08)
    bgc = np.where(rays[..., None], np.array([.88, .8, .62]), bgc)
    ring = (np.abs(rr - R) < 5 * k) | (np.abs(rr - R * .9) < 1.5 * k)
    bgc = np.where(ring[..., None], np.array([.76, .58, .27]), bgc)
    dots = (np.abs(rr - R * .95) < 2.2 * k) & (np.abs(((an / (2 * np.pi) * 48) % 1) - .5) < .18)
    bgc = np.where(dots[..., None], np.array([.42, .5, .38]), bgc)
    q = np.where(sky[..., None], bgc, q)
    # contours: smooth thick brown
    e = _edges(ids, depth, img, cthr=.22)
    d = ndi.distance_transform_edt(~e)
    w = np.where(_blur(obj.astype(np.float32), 2) > .02, 2.4 * k, 1.4 * k)
    line = np.clip((w - d) / .8, 0, 1)
    out = q * (1 - line[..., None]) + np.array([.28, .19, .13]) * line[..., None]
    # ornamental frame: outer border, inner gold line, arched top panel
    bd = 14 * k
    dist_b = np.minimum(np.minimum(yy, H - 1 - yy), np.minimum(xx, W - 1 - xx))
    arch_r = W / 2 - bd * 1.6
    arch_cy = bd * 1.6 + arch_r * .55
    in_arch = np.where(yy < arch_cy, np.hypot((xx - W / 2), (yy - arch_cy) * 1.8) < arch_r, True)
    frame = (dist_b < bd) | ~in_arch
    # whiplash vines in the corners outside the arch
    vine = np.zeros((H, W), bool)
    for sx in (1, -1):
        ox = W / 2 - sx * W / 2
        t = np.linspace(0, 1, 400)
        px = ox + sx * (bd + t * W * .32 + np.sin(t * 9) * 10 * k)
        py = bd + t * arch_cy * .9 + np.cos(t * 7) * 12 * k
        from scipy.spatial import cKDTree
        tr = cKDTree(np.c_[px, py])
        dd, _ = tr.query(np.c_[xx.ravel(), yy.ravel()], k=1, distance_upper_bound=4 * k)
        vine |= (dd.reshape(H, W) < 1.6 * k)
    fc = np.array([.42, .5, .38]) * (1 + (_noise((H, W), int(8 * k) or 1, seed) - .5)[..., None] * .1)
    out = np.where(frame[..., None], fc, out)
    out = np.where((frame & vine)[..., None], np.array([.78, .62, .32]), out)
    fl = (np.abs(dist_b - bd) < 1.4 * k) | (~in_arch & (dist_b >= bd) & ndi.binary_dilation(in_arch, iterations=max(1, int(2 * k))))
    out = np.where(fl[..., None], np.array([.78, .6, .3]), out)
    out = np.where((dist_b < 2 * k)[..., None], np.array([.28, .19, .13]), out)
    return np.clip(out * _paper(H, W, seed, k, tone=(1, 1, 1), amt=.05), 0, 1)


# ================================================================ risograph
RISO_INKS = np.array([[1.0, .36, .62], [.0, .47, .75], [1.0, .86, .1]], np.float32)


def riso(img, ids, depth, seed=0):
    """Risograph print: the image separated into three fluorescent spot inks (Beer-Lambert densities), each printed as
    a rotated halftone screen, slightly misregistered, with ink grain and overprinting (multiply) on off-white paper."""
    H, W = img.shape[:2]
    k = H / 512.0
    rng = np.random.default_rng(seed)
    A = -np.log(np.clip(RISO_INKS, .03, 1)).T          # channels x inks
    t = -np.log(np.clip(_blur(img, .8 * k), .04, 1)).reshape(-1, 3)
    dens = np.clip(np.linalg.lstsq(A, t.T, rcond=None)[0].T * 1.35, 0, 1.6).reshape(H, W, 3)
    yy, xx = _grid(H, W)
    cs = 5.2 * k
    paper = _paper(H, W, seed, k, tone=(.97, .955, .93), amt=.04)
    out = paper.copy()
    for i, deg in enumerate((15, 75, 45)):
        dx, dy = rng.integers(-2, 3, 2) * k
        d = np.roll(dens[..., i], (int(dy), int(dx)), axis=(0, 1))
        a = np.deg2rad(deg)
        u = (xx * np.cos(a) + yy * np.sin(a)) / cs
        v = (-xx * np.sin(a) + yy * np.cos(a)) / cs
        r = np.hypot(u - np.round(u), v - np.round(v))
        rad = np.sqrt(np.clip(d / 1.0, 0, 1)) * .68
        cov = np.clip((rad - r) * cs / 1.0 + .5, 0, 1)
        cov = cov * (_fbm((H, W), max(1, int(3 * k)), seed + 10 + i) > .28)
        ink = RISO_INKS[i]
        out = out * (1 - cov[..., None] * (1 - ink))
    return np.clip(out, 0, 1)


# ================================================================ pop art (Lichtenstein)
POP_PAL = np.array([[.9, .12, .12], [1, .85, .1], [.12, .35, .8], [.98, .97, .92], [.08, .08, .08],
                    [.98, .78, .68], [.15, .65, .3]], np.float32)


def pop(img, ids, depth, seed=0):
    """Pop art (Lichtenstein): flat primaries, Ben-Day dots for the lighter tones and the sky, heavy black outlines."""
    H, W = img.shape[:2]
    k = H / 512.0
    flat = _region_flat(img, ids, 3 * k)
    q = POP_PAL[_nearest(_sat(flat, 1.6), POP_PAL, w=(1, 1, 1))]
    yy, xx = _grid(H, W)
    sp = 7 * k
    u, v = (xx + yy) / sp, (xx - yy) / sp
    r = np.hypot(u - np.round(u), v - np.round(v))
    L = _lum(img)
    rel = L / np.maximum(_lum(flat), 1e-3)
    sky = ids == -2
    light = (rel > 1.12) | sky
    dotc = np.where(sky[..., None], POP_PAL[2], q)
    dots = r < .3
    out = np.where(light[..., None], np.where(dots[..., None], dotc, POP_PAL[3]), q)
    shade = (rel < .78) & (ids >= 0)
    out = np.where((shade & (r < .25))[..., None], out * .35, out)
    e = _edges(ids, depth, img, cthr=.2)
    line = _line(e, 3.0 * k)
    return np.clip(out * (1 - line[..., None]) + .05 * line[..., None], 0, 1)


# ================================================================ chalkboard
def chalkboard(img, ids, depth, seed=0):
    """Chalk on a blackboard: dark green slate with eraser smudges, pastel chalk fills laid in hatching that breaks on
    the board's grain, bright chalk contours, a wooden frame."""
    H, W = img.shape[:2]
    k = H / 512.0
    rng = np.random.default_rng(seed)
    im, idw = _warp([img, ids], H, W, 2 * k, 40 * k, seed, orders=[1, 0])
    yy, xx = _grid(H, W)
    board = np.array([.13, .2, .17]) * (1 + (_fbm((H, W), int(40 * k) or 1, seed) - .5)[..., None] * .25)
    smudge = _smooth(_fbm((H, W), int(90 * k) or 1, seed + 1), .5, .9) * .07
    board = board + smudge[..., None]
    flat = _region_flat(im, idw, 3 * k)
    chalk = _sat(flat / np.maximum(flat.max(-1, keepdims=True), .3), 1.3) * .6 + .4      # pastel chalk colour
    sky = idw == -2
    L = _lum(im)
    ang = np.zeros((H, W), np.float32)
    for v in np.unique(idw):
        ang[idw == v] = rng.uniform(.3, 1.2)
    ph = (xx * np.cos(ang + np.pi / 2) + yy * np.sin(ang + np.pi / 2)) / (4 * k)
    hatch = np.clip((np.abs(np.sin(ph * np.pi)) - .35) * 2, 0, 1)
    grain = _fbm((H, W), max(1, int(1.5 * k)), seed + 3) + (rng.random((H, W)) - .5) * .3
    # rule: chalk goes on the subject; the ground gets a few sparse strokes, the sky stays board
    dens = np.clip(L * .8 + .45, 0, 1) * np.where(idw >= 0, 1.0, .14)
    dens = np.where(sky, dens * .4, dens)
    cov = np.clip(hatch * dens * 1.8 - (grain - .5) * .9, 0, 1) * .9
    out = board * (1 - cov[..., None]) + chalk * cov[..., None]
    e = _edges(idw, depth, im, cthr=.18)
    line = _line(e, 2.0 * k) * np.clip(1.2 - (grain - .3) * 1.2, 0, 1)
    out = out * (1 - line[..., None] * .9) + np.array([.95, .95, .92]) * line[..., None] * .9
    # wooden frame
    fw = 12 * k
    dist_b = np.minimum(np.minimum(yy, H - 1 - yy), np.minimum(xx, W - 1 - xx))
    wood = np.array([.55, .36, .2]) * (1 + (_noise((H, W), int(30 * k) or 1, seed + 5, sy=int(2 * k) or 1) - .5)[..., None] * .3)
    out = np.where((dist_b < fw)[..., None], wood * (.8 + .2 * _smooth(dist_b, 0, fw))[..., None], out)
    return np.clip(out, 0, 1)


# ================================================================ tone styles (photographic finishes)
def bw(img, ids, depth, seed=0):
    H, W = img.shape[:2]
    L = _lum(img)
    L = _smooth(L, .02, .98) * .9 + L * .1
    g = (np.random.default_rng(seed).random((H, W)) - .5) * .05
    v = 1 - .25 * (np.hypot(*(np.mgrid[0:H, 0:W] / np.array([H, W])[:, None, None] - .5)) ** 2) * 2
    return np.clip(((L + g) * v)[..., None] * np.ones(3), 0, 1)


def sepia(img, ids, depth, seed=0):
    H, W = img.shape[:2]
    L = _lum(img) * .9 + .05
    v = 1 - .35 * (np.hypot(*(np.mgrid[0:H, 0:W] / np.array([H, W])[:, None, None] - .5)) ** 2) * 2
    c = np.stack([L * 1.07 + .03, L * .9 + .02, L * .68], -1) * v[..., None]
    return np.clip(c * (1 + (_noise((H, W), 2, seed) - .5)[..., None] * .06), 0, 1)


def pastel(img, ids, depth, seed=0):
    k = img.shape[0] / 512.0
    c = _sat(_blur(img, .8 * k), .7)
    return np.clip(c * .62 + .38 * np.array([1, .97, .96]), 0, 1)


STYLES = {"oil": oil, "impressionist": impressionist, "pointillism": pointillism, "vangogh": vangogh,
          "watercolor": watercolor, "sketch": sketch, "comic": comic, "ukiyoe": ukiyoe, "stainedglass": stainedglass,
          "mosaic": mosaic, "lowpoly": lowpoly, "papercut": papercut, "clay": clay, "charcoal": charcoal,
          "inkwash": inkwash, "crayon": crayon, "blueprint": blueprint, "neon": neon, "crossstitch": crossstitch,
          "nouveau": nouveau, "riso": riso, "pop": pop, "chalkboard": chalkboard, "bw": bw, "sepia": sepia,
          "pastel": pastel}
