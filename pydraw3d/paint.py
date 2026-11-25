"""Painting algorithms over the 3D render's buffers (colour, object ids, depth). Pure numpy/scipy, no learned
anything. The 3D renderer gives a clean "reference photo"; these re-paint it the way an artist would:

oil        : Hertzmann (1998) "Painterly rendering with curved brush strokes of multiple sizes": coarse-to-fine layers,
             long curved strokes that follow the image's isophotes, placed only where the canvas still differs from
             the reference, bristle texture and canvas weave.
watercolor : after Curtis et al. (1997) / Bousseau et al. (2006) in image space: hand-tremor wobble, colour
             abstraction per region, pigment pooling at edges (edge darkening), granulation, transparent glaze over
             paper texture, soft bleeds.
sketch     : ink contours from id / depth / colour discontinuities + tone hatching (cross-hatching in the darks) on paper.
comic      : cel shading (3 tones) + bold ink outlines + halftone dots in shadows.
"""
import math
import numpy as np
from scipy import ndimage as ndi


def _blur(a, s):
    if s <= 0:
        return a
    if a.ndim == 3:
        return np.stack([ndi.gaussian_filter(a[..., c], s) for c in range(a.shape[2])], -1)
    return ndi.gaussian_filter(a, s)


def _lum(a):
    return a[..., 0] * .3 + a[..., 1] * .59 + a[..., 2] * .11


def _noise(shape, scale, seed):
    rng = np.random.default_rng(seed)
    n = rng.random((max(2, shape[0] // scale + 3), max(2, shape[1] // scale + 3)))
    z = ndi.zoom(n, (shape[0] / (n.shape[0] - 2), shape[1] / (n.shape[1] - 2)), order=3)
    return z[:shape[0], :shape[1]]


def _fbm(shape, scale, seed, oct=4):
    tot, a, s = 0, .5, scale
    for o in range(oct):
        tot = tot + a * _noise(shape, max(1, int(s)), seed + o)
        a *= .5
        s /= 2
    return tot


def _edges(ids, depth, img, dthr=.08, cthr=.12):
    """Contour mask: object id changes, depth jumps (relative), strong colour edges."""
    H, W = ids.shape
    e = np.zeros((H, W), bool)
    dep = np.where(np.isfinite(depth), depth, 1e4)
    for ax in (0, 1):
        a = np.diff(ids, axis=ax) != 0
        d0 = np.take(dep, range(dep.shape[ax] - 1), axis=ax)
        d1 = np.take(dep, range(1, dep.shape[ax]), axis=ax)
        b = np.abs(d0 - d1) / np.minimum(d0, d1) > dthr
        L = _lum(img)
        c = np.abs(np.diff(L, axis=ax)) > cthr
        m = a | b | c
        if ax == 0:
            e[:-1] |= m
        else:
            e[:, :-1] |= m
    return e


# ---------------------------------------------------------------- oil (Hertzmann)
def _stroke_raster(canvas, pts, r, col, rng, H, W, tex):
    pts = np.asarray(pts, float)
    x0, y0 = int(max(0, pts[:, 0].min() - r - 1)), int(max(0, pts[:, 1].min() - r - 1))
    x1, y1 = int(min(W, pts[:, 0].max() + r + 2)), int(min(H, pts[:, 1].max() + r + 2))
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(float)
    d = np.full(xx.shape, 1e9)
    along = np.zeros(xx.shape)
    acc = 0.0
    if len(pts) == 1:
        d = np.hypot(xx - pts[0, 0], yy - pts[0, 1])
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        ab = b - a
        L2 = max(ab @ ab, 1e-9)
        h = np.clip(((xx - a[0]) * ab[0] + (yy - a[1]) * ab[1]) / L2, 0, 1)
        di = np.hypot(xx - a[0] - h * ab[0], yy - a[1] - h * ab[1])
        better = di < d
        d = np.where(better, di, d)
        along = np.where(better, acc + h * math.sqrt(L2), along)
        acc += math.sqrt(L2)
    # rule: soft round brush with a slightly ragged edge and bristle streaks along the stroke
    across = d / r
    alpha = np.clip((1.0 - across) * 3.0, 0, 1) * .92
    bristle = 1 + tex * (np.sin(across * 9 + rng.random() * 6) * .5 + (rng.random() - .5) * .3)
    c = np.asarray(col)[None, None, :] * bristle[..., None]
    sub = canvas[y0:y1, x0:x1]
    sub += (c - sub) * alpha[..., None]


def oil(img, ids, depth, seed=0, scale=1.0):
    H, W = img.shape[:2]
    rng = np.random.default_rng(seed)
    k = H / 512.0 * scale
    radii = [max(1.5, r * k) for r in (10, 5, 2.5)]
    canvas = np.zeros_like(img) + _blur(img, 12 * k).mean((0, 1))[None, None, :]
    T = .045
    for li, R in enumerate(radii):
        ref = _blur(img, .7 * R)
        Lr = _lum(ref)
        gy, gx = np.gradient(_blur(Lr, R * .5))
        diff = np.sqrt(((canvas - ref) ** 2).sum(-1))
        grid = max(1, int(R))
        strokes = []
        for y in range(0, H, grid):
            for x in range(0, W, grid):
                cell = diff[y:y + grid, x:x + grid]
                if li == 0 or cell.mean() > T:
                    iy, ix = np.unravel_index(np.argmax(cell), cell.shape)
                    strokes.append((x + ix, y + iy))
        rng.shuffle(strokes)
        maxlen = 10 if li < 2 else 6
        for (x, y) in strokes:
            col = ref[y, x].copy()
            pts = [(x + .5, y + .5)]
            px, py = x + .5, y + .5
            ldx, ldy = 0.0, 0.0
            for n in range(maxlen):
                ix, iy = int(min(W - 1, max(0, px))), int(min(H - 1, max(0, py)))
                if n > 2 and np.abs(ref[iy, ix] - col).sum() > np.abs(canvas[iy, ix] - col).sum():
                    break
                g = math.hypot(gx[iy, ix], gy[iy, ix])
                if g < 1e-4:
                    break
                dx, dy = -gy[iy, ix] / g, gx[iy, ix] / g    # along the isophote
                if dx * ldx + dy * ldy < 0:
                    dx, dy = -dx, -dy
                dx, dy = .6 * dx + .4 * ldx if n else dx, .6 * dy + .4 * ldy if n else dy
                nrm = math.hypot(dx, dy) or 1
                dx, dy = dx / nrm, dy / nrm
                px, py = px + R * dx, py + R * dy
                if not (0 <= px < W and 0 <= py < H):
                    break
                pts.append((px, py))
                ldx, ldy = dx, dy
            jitter = 1 + (rng.random(3) - .5) * .06
            _stroke_raster(canvas, pts, R, np.clip(col * jitter, 0, 1), rng, H, W, .07)
    # rule: canvas weave shows through thin paint
    yy, xx = np.mgrid[0:H, 0:W]
    weave = (np.sin(xx * 1.7) * np.sin(yy * 1.7)) * .018 + (_noise((H, W), 3, seed + 5) - .5) * .03
    out = canvas * (1 + weave[..., None])
    # rule: impasto light: emboss the paint height (luminance of the strokes) toward the upper-left
    hgt = _blur(_lum(canvas), .8)
    ey, ex = np.gradient(hgt)
    out = out * (1 + (-ex - ey)[..., None] * 1.2)
    return np.clip(out, 0, 1)


# ---------------------------------------------------------------- watercolor
def watercolor(img, ids, depth, seed=0):
    H, W = img.shape[:2]
    k = H / 512.0
    # hand-tremor: displace the image by low-frequency noise
    dx = (_noise((H, W), int(40 * k) or 1, seed) - .5) * 5 * k
    dy = (_noise((H, W), int(40 * k) or 1, seed + 1) - .5) * 5 * k
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    coords = [np.clip(yy + dy, 0, H - 1), np.clip(xx + dx, 0, W - 1)]
    im = np.stack([ndi.map_coordinates(img[..., c], coords, order=1) for c in range(3)], -1)
    idw = ndi.map_coordinates(ids.astype(float), coords, order=0).astype(int)
    # colour abstraction: flatten within regions (edge-aware blur: blur, but not across ids)
    flat = np.zeros_like(im)
    for v in np.unique(idw):
        m = (idw == v).astype(float)
        num = _blur(im * m[..., None], 5 * k)
        den = _blur(m, 5 * k)[..., None]
        flat = np.where(m[..., None] > 0, num / np.maximum(den, 1e-4), flat)
    # keep some tonal shading from the render
    base = flat * .65 + _blur(im, 2 * k) * .35
    # pigment density: thinner (lighter) paint, darker where pigment pools at region borders
    e = np.zeros((H, W), bool)
    e[:-1] |= idw[:-1] != idw[1:]
    e[:, :-1] |= idw[:, :-1] != idw[:, 1:]
    edist = ndi.distance_transform_edt(~e)
    pool = np.exp(-edist / (2.5 * k)) * .55
    gran = (_fbm((H, W), int(6 * k) or 1, seed + 3) - .5) * .5 + (_noise((H, W), 1, seed + 9) - .5) * .25
    flow = (_fbm((H, W), int(60 * k) or 1, seed + 4) - .5) * .6   # uneven washes
    density = np.clip(.75 + pool + gran * .5 + flow, .2, 1.6)
    # Kubelka-Munk-lite: transmittance model, paper white shows through thin paint
    absorb = np.clip(1 - base, 0, 1)
    paper = .96 + (_fbm((H, W), int(8 * k) or 1, seed + 7) - .5) * .06
    out = paper[..., None] * np.exp(-absorb * 1.6 * density[..., None]) / np.exp(-0.0)
    # rule: sky/background washes are paler (the subject carries the strongest pigment)
    bg = (idw < 0)[..., None]
    out = np.where(bg, 1 - (1 - out) * .7, out)
    return np.clip(out * np.array([1.0, .995, .975]), 0, 1)


# ---------------------------------------------------------------- sketch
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
    out = np.stack([g * .99, g * .97, g * .93], -1)
    return out


# ---------------------------------------------------------------- comic / cel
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
    out = np.where(e[..., None], .06, out)
    return out


STYLES = {"oil": oil, "watercolor": watercolor, "sketch": sketch, "comic": comic}
