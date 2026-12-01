"""figure.kit: the 2D drawing primitives every figure style shares (wave 18, kit lane). Pure numpy + PIL, CPU only.

Generalised from the wave-17 master-copy kits (out/copy17/anime/code/kit2d.py, painted/code/paint.py, the stroke /
hatch_family / streamline_hair primitives of ink/code/copy_b.py and the pixel Canvas of pixel/code/copyB.py). Only the
METHODS were taken; no coordinate, palette or glyph pattern of those copies is here.

Coordinates are pixels, x right, y down, pixel centres at +0.5. Colours are RGB in 0..1 floats (np.float32).

CURVES
  crv(pts, closed=True, n=10, sharp=())   Catmull-Rom through pts; indices in `sharp` are corners (lock tips)
  resample(P, step) / arclen(P)            even spacing along a polyline
  offset(P, d, closed=True)                every point moved d px along the normal (closed: d > 0 = outward)
  shift(P, dx, dy), scale_about(P, c, s)   designed-shadow helpers (A2: the shape shifted toward/away from the light)
  ribbon(spine, w0, w1, tip='point')       closed outline of a tapered ribbon along a spine (a hair lock)
  profile(n, kind)                         pen pressure profiles: swell, flick, rflick, ends, even, taper
AA CANVAS (analytic anti-aliasing from the exact distance to the outline; no supersampling)
  cv = Canvas(W, H, bg)                    cv.img is HxWx3 float32
  cv.cover(P) -> HxW coverage of a closed shape;   cv.stroke_cov(P, w, kind=None, closed=False)
  cv.fill(P, col, clip=None, alpha=1)      paint a closed shape (returns its coverage, usable as a clip mask)
  cv.stroke(P, w, col, kind='swell', clip=None, alpha=1)    tapered / swelling stroke (w scalar or per point)
  cv.paint(cov, col, alpha) / cv.paint_rgb(cov, rgbfield)   composite any coverage
  cv.soften(mask, radius)                  lose edges inside mask (edge budget, P-R5)
  cv.u8() / cv.save(path)
INK LAYER (one channel, max-composited like a pen on paper)
  ink = Ink(W, H); ink.stroke(P, w, kind, alpha); ink.fill(P, alpha); ink.cov is HxW float32 in 0..1
MASKS: union(a, b), inter(a, b), sub(a, b), shape_mask(P, W, H, aa=True)
HATCHING: hatch_family(base, n, step, w0, w1, trim0, trim1, rng, jit=.15, bow=0) -> [(pts, w)]  (H1-H3: along the form,
  spacing jitter ~15 %, staggered ends, a slight bow; the band narrows away from the dark edge)
FLOW: flow_field(guides, W, H, step) -> theta grid;  value_field(W, H, step, base, troughs, crests) -> value grid;
  streamlines(theta, value, inside, step, rng, min_space, length, ...) -> [(pts, values)]  (R1: strokes never cross)
PIXEL (no AA, palette keys)
  pc = PixCanvas(W, H, palette)            pc.a is an HxW int16 grid of palette indices (-1 = empty)
  pc.poly(P, k, mask=None), pc.px(pts, k, only=None), pc.line(pts, k, only=None) (Bresenham + L-elbow drop, X10),
  pc.stamp(x0, y0, rows, keymap, only=None) (a glyph given as rows of characters, ' ' = leave),
  pc.mask(keys), pc.nb(m, dx, dy), pc.outline_outside(m, k, only=None), pc.rgb(bg) -> HxWx3 uint8
  pixel_line(pts) -> the pixel-perfect pixel list;  upscale_nn(img, k)
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

F32 = np.float32


# ---------------------------------------------------------------------------------------------------------- curves
def _cr_seg(p0, p1, p2, p3, t):
    a = 2 * p1
    b = p2 - p0
    c = 2 * p0 - 5 * p1 + 4 * p2 - p3
    d = -p0 + 3 * p1 - 3 * p2 + p3
    return 0.5 * (a + b * t + c * t * t + d * t * t * t)


def _crv_plain(P, closed, n):
    if len(P) < 2:
        return P.copy()
    if closed:
        Q = np.vstack([P[-1], P, P[0], P[1]])
    else:
        Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    t = np.linspace(0, 1, n, endpoint=False)[:, None]
    out = [_cr_seg(Q[i - 1], Q[i], Q[i + 1], Q[i + 2], t) for i in range(1, len(Q) - 2)]
    if not closed:
        out.append(P[-1][None])
    return np.vstack(out)


def crv(pts, closed=True, n=10, sharp=()):
    """Catmull-Rom through pts (the decided contour). Indices in `sharp` become corners: the curve is split there, so
    one outline can mix smooth arcs with sharp lock tips (kit2d.poly_pts method)."""
    P = np.asarray(pts, float)
    if not len(sharp):
        return _crv_plain(P, closed, n)
    m = len(P)
    sh = sorted(set(int(i) % m for i in sharp))
    if not closed:
        sh = sorted(set([0, m - 1] + sh))
        segs = []
        for s, e in zip(sh, sh[1:]):
            seg = P[s:e + 1]
            segs.append(_crv_plain(seg, False, n)[:-1] if len(seg) > 2 else np.linspace(seg[0], seg[-1], n + 1)[:-1])
        segs.append(P[-1][None])
        return np.vstack(segs)
    segs = []
    for j, s in enumerate(sh):
        e = sh[(j + 1) % len(sh)]
        idx = list(range(s, e + 1)) if e > s else list(range(s, m)) + list(range(0, e + 1))
        seg = P[idx]
        if len(seg) == 2:
            segs.append(np.linspace(seg[0], seg[1], n + 1)[:-1])
        else:
            segs.append(_crv_plain(seg, False, n)[:-1])
    return np.vstack(segs)


def arclen(P):
    P = np.asarray(P, float)
    if len(P) < 2:
        return np.zeros(len(P))
    return np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])


def resample(P, step=2.0, closed=False):
    """points every `step` px along the polyline (closed: round the loop)"""
    P = np.asarray(P, float)
    if closed:
        P = np.vstack([P, P[:1]])
    s = arclen(P)
    if s[-1] < 1e-6:
        return P[:1].copy()
    n = max(2, int(np.ceil(s[-1] / step)) + 1)
    u = np.linspace(0, s[-1], n)
    out = np.stack([np.interp(u, s, P[:, 0]), np.interp(u, s, P[:, 1])], 1)
    return out[:-1] if closed else out


def signed_area(P):
    P = np.asarray(P, float)
    x, y = P[:, 0], P[:, 1]
    return 0.5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))


def normals(P, closed=False):
    """unit left normals of a polyline (y down: the left of travel)"""
    P = np.asarray(P, float)
    if closed:
        t = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    else:
        t = np.gradient(P, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9
    return np.stack([t[:, 1], -t[:, 0]], 1)


def offset(P, d, closed=True):
    """move every point d px along the normal. closed shapes: d > 0 grows the shape (outward), d < 0 shrinks it.
    open curves: d > 0 = the left of travel. d may be per point."""
    P = np.asarray(P, float)
    N = normals(P, closed)
    if closed and signed_area(P) < 0:      # y-down pixels: positive shoelace area -> the left normal points outward
        N = -N
    d = np.asarray(d, float)
    return P + N * (d[:, None] if d.ndim else d)


def shift(P, dx, dy):
    return np.asarray(P, float) + np.array([dx, dy], float)


def scale_about(P, c, s):
    c = np.asarray(c, float)
    return c + (np.asarray(P, float) - c) * np.asarray(s, float)


def rotate_about(P, c, ang):
    c = np.asarray(c, float)
    ca, sa = np.cos(ang), np.sin(ang)
    Q = np.asarray(P, float) - c
    return c + np.stack([Q[:, 0] * ca - Q[:, 1] * sa, Q[:, 0] * sa + Q[:, 1] * ca], 1)


def ellipse(c, rx, ry, n=48, rot=0.0):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    E = np.stack([rx * np.cos(t), ry * np.sin(t)], 1)
    if rot:
        E = rotate_about(E, (0, 0), rot)
    return E + np.asarray(c, float)


def profile(n, kind="swell", ends=0.15):
    """pen pressure along a stroke of n points, peak 1 (ink copy: every stroke a pen stroke, I3)"""
    t = np.linspace(0, 1, max(n, 1))
    if kind in (None, "even"):
        return np.ones(n)
    if kind == "swell":       # in thin, full in the middle, flicked out thin
        return 0.2 + 0.8 * np.sin(np.pi * t) ** 0.7
    if kind == "flick":       # firm start (root / dark edge), lifted off at the end
        return 0.25 + 0.75 * (1 - t) ** 0.8
    if kind == "rflick":
        return 0.25 + 0.75 * t ** 0.8
    if kind == "ends":        # a mouth slit: darkest at the corners
        return 0.45 + 0.55 * np.abs(2 * t - 1)
    if kind == "taper":       # constant body with short tapered ends (an anime outline)
        env = np.clip(np.minimum(t, 1 - t) / max(ends, 1e-3), 0, 1) ** .6
        return .25 + .75 * env
    raise ValueError(kind)


def ribbon(spine, w0, w1=0.0, tip="point", n=8, bulge=0.0):
    """closed outline of a ribbon along `spine` (root -> tip), width w0 at the root easing to w1 at the tip.
    tip: 'point' (a lock tip), 'round', or 'flat' (a scissor cut). bulge > 0 swells the middle (a clump).
    Returns (outline, sharp_indices) ready for crv(..., sharp=...)."""
    S = resample(crv(spine, closed=False, n=n), max(1.0, arclen(spine)[-1] / 40.0)) if len(spine) > 2 else resample(spine, 2.0)
    m = len(S)
    t = np.linspace(0, 1, m)
    w = w0 + (w1 - w0) * t ** 1.2 + bulge * np.sin(np.pi * t) * w0
    if tip == "round":
        w = w * np.clip(np.sqrt(np.clip((1 - t) / 0.12, 0, 1)), 0.25, 1)
    N = normals(S)
    L = S + N * (w / 2)[:, None]
    R = S - N * (w / 2)[:, None]
    if tip == "point":
        out = np.vstack([L[:-1], S[-1:], R[:-1][::-1]])
        return out, [0, m - 1, len(out) - 1]
    out = np.vstack([L, R[::-1]])
    return out, [0, m - 1, m, len(out) - 1]


# ---------------------------------------------------------------------------------------------------------- coverage
def _seg_dist(X, Y, A, B):
    """distance from points (X, Y) (1-D arrays) to segments A->B (Mx2): returns min distance, seg index, param t"""
    best = np.full(X.shape, 1e9, F32)
    bi = np.zeros(X.shape, np.int32)
    bt = np.zeros(X.shape, F32)
    CH = 64
    for s in range(0, len(A), CH):
        a, b = A[s:s + CH], B[s:s + CH]
        dx = (b[:, 0] - a[:, 0])[:, None]
        dy = (b[:, 1] - a[:, 1])[:, None]
        L2 = dx * dx + dy * dy + 1e-9
        px = X[None] - a[:, 0][:, None]
        py = Y[None] - a[:, 1][:, None]
        t = np.clip((px * dx + py * dy) / L2, 0, 1)
        d = np.hypot(px - t * dx, py - t * dy)
        k = np.argmin(d, 0)
        dm = d[k, np.arange(d.shape[1])]
        m = dm < best
        best = np.where(m, dm, best)
        bi = np.where(m, k + s, bi)
        bt = np.where(m, t[k, np.arange(d.shape[1])], bt)
    return best, bi, bt


def shape_mask(P, W, H, aa=True):
    """coverage 0..1 (HxW float32) of the closed shape P. aa=False: the hard pixel-centre test (pixel mode)."""
    P = np.asarray(P, float)
    cov = np.zeros((H, W), F32)
    if len(P) < 3:
        return cov
    x0 = int(max(0, np.floor(P[:, 0].min() - 2)))
    y0 = int(max(0, np.floor(P[:, 1].min() - 2)))
    x1 = int(min(W, np.ceil(P[:, 0].max() + 2)))
    y1 = int(min(H, np.ceil(P[:, 1].max() + 2)))
    if x1 <= x0 or y1 <= y0:
        return cov
    im = Image.new("L", (x1 - x0, y1 - y0), 0)
    pts = [(float(x - x0 - .5), float(y - y0 - .5)) for x, y in P]      # PIL samples pixel centres at integers
    ImageDraw.Draw(im).polygon(pts, fill=255)
    inside = np.asarray(im) > 127
    if not aa:
        cov[y0:y1, x0:x1] = inside
        return cov
    # the band where coverage is fractional: pixels within 1 px of the outline; exact sign + distance only there
    band = Image.new("L", (x1 - x0, y1 - y0), 0)
    ImageDraw.Draw(band).line(pts + [pts[0]], fill=255, width=3)
    bm = np.asarray(band) > 0
    ys, xs = np.nonzero(bm)
    loc = inside.astype(F32)
    if len(xs):
        from matplotlib.path import Path
        X = (xs + x0 + .5).astype(F32)
        Y = (ys + y0 + .5).astype(F32)
        A = P.astype(F32)
        B = np.roll(A, -1, 0)
        d, _, _ = _seg_dist(X, Y, A, B)
        ins = Path(P).contains_points(np.stack([X, Y], 1))
        loc[ys, xs] = np.clip(.5 + np.where(ins, d, -d), 0, 1)
    cov[y0:y1, x0:x1] = loc
    return cov


def stroke_mask(P, w, W, H, kind=None, closed=False):
    """coverage of a stroke along polyline P with width w (scalar or per point), optional pressure profile"""
    P = np.asarray(P, float)
    if closed and len(P) > 2:
        P = np.vstack([P, P[:1]])
    n = len(P)
    cov = np.zeros((H, W), F32)
    if n < 2:
        return cov
    ws = np.broadcast_to(np.asarray(w, float), (n,)).copy()
    if kind:
        ws = ws * profile(n, kind)
    for i in range(n - 1):
        a, b = P[i], P[i + 1]
        w0, w1 = ws[i], ws[i + 1]
        r = max(w0, w1) / 2 + 1.5
        x0, x1 = int(max(0, np.floor(min(a[0], b[0]) - r))), int(min(W, np.ceil(max(a[0], b[0]) + r)))
        y0, y1 = int(max(0, np.floor(min(a[1], b[1]) - r))), int(min(H, np.ceil(max(a[1], b[1]) + r)))
        if x1 <= x0 or y1 <= y0:
            continue
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(F32) + .5
        ba = b - a
        L2 = max(float(ba @ ba), 1e-9)
        h = np.clip(((xx - a[0]) * ba[0] + (yy - a[1]) * ba[1]) / L2, 0, 1)
        d = np.hypot(xx - a[0] - h * ba[0], yy - a[1] - h * ba[1])
        ww = (w0 + (w1 - w0) * h) / 2
        c = np.clip(ww + .5 - d, 0, 1)
        if max(w0, w1) < 1.0:            # thinner than a pixel: keep the width as density, not a fake 1 px line
            c = c * max(w0, w1)
        cov[y0:y1, x0:x1] = np.maximum(cov[y0:y1, x0:x1], c)
    return cov


def union(a, b):
    return np.maximum(a, b)


def inter(a, b):
    return a * b


def sub(a, b):
    return a * (1 - b)


def blur(m, r):
    if r <= 0:
        return m
    im = Image.fromarray(np.clip(m * 255, 0, 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(r)), F32) / 255


def col(c):
    """an (r, g, b) in 0..255 or 0..1, or '#rrggbb', -> float32 0..1"""
    if isinstance(c, str):
        h = c.lstrip("#")
        return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], F32) / 255
    c = np.asarray(c, F32)
    return c / 255 if c.max() > 1.0 else c


class Canvas:
    """float RGB canvas; every primitive returns its coverage so it can be reused as a clip mask"""

    def __init__(self, W, H=None, bg=(1, 1, 1)):
        H = W if H is None else H
        self.W, self.H = int(W), int(H)
        self.img = np.ones((self.H, self.W, 3), F32) * col(bg)[None, None]

    def cover(self, P, aa=True):
        return shape_mask(P, self.W, self.H, aa)

    def stroke_cov(self, P, w, kind=None, closed=False):
        return stroke_mask(P, w, self.W, self.H, kind, closed)

    def paint(self, cov, c, alpha=1.0):
        a = (cov * alpha)[..., None]
        self.img = self.img * (1 - a) + col(c)[None, None] * a

    def paint_rgb(self, cov, rgb, alpha=1.0):
        a = (cov * alpha)[..., None]
        self.img = self.img * (1 - a) + np.asarray(rgb, F32) * a

    def fill(self, P, c, clip=None, alpha=1.0, aa=True):
        cv = self.cover(P, aa)
        if clip is not None:
            cv = cv * clip
        self.paint(cv, c, alpha)
        return cv

    def stroke(self, P, w, c, kind="swell", clip=None, alpha=1.0, closed=False):
        cv = self.stroke_cov(P, w, kind, closed)
        if clip is not None:
            cv = cv * clip
        self.paint(cv, c, alpha)
        return cv

    def soften(self, mask, radius):
        """lose edges: blend toward a blurred copy inside mask (P-R5 edge budget after the fact)"""
        im = Image.fromarray(self.u8()).filter(ImageFilter.GaussianBlur(radius))
        b = np.asarray(im, F32) / 255
        self.img = self.img * (1 - mask[..., None]) + b * mask[..., None]

    def u8(self):
        return (np.clip(self.img, 0, 1) * 255 + .5).astype(np.uint8)

    def save(self, path):
        Image.fromarray(self.u8()).save(path)
        return path


class Ink:
    """one ink channel (0 = paper, 1 = full ink), strokes max-composited like a pen"""

    def __init__(self, W, H=None):
        H = W if H is None else H
        self.W, self.H = int(W), int(H)
        self.cov = np.zeros((self.H, self.W), F32)

    def stroke(self, P, w, kind="swell", alpha=1.0, clip=None):
        c = stroke_mask(P, w, self.W, self.H, kind) * alpha
        if clip is not None:
            c = c * clip
        self.cov = np.maximum(self.cov, c)
        return c

    def fill(self, P, alpha=1.0, clip=None):
        c = shape_mask(P, self.W, self.H) * alpha
        if clip is not None:
            c = c * clip
        self.cov = np.maximum(self.cov, c)
        return c

    def over(self, paper=(.93, .93, .92), ink=(.07, .07, .07)):
        p, k = col(paper), col(ink)
        return p[None, None] * (1 - self.cov[..., None]) + k[None, None] * self.cov[..., None]


# ---------------------------------------------------------------------------------------------------------- hatching
def hatch_family(base, n, step, w0, w1, trim0=(0, 0), trim1=(0, 0), rng=None, jit=0.15, bow=0.0, smooth=True):
    """n lines parallel to `base` (an open curve along the form: H1), offset k*step to its left (negative step = right),
    weight w0 -> w1 across the family, each trimmed at (start, end) fractions growing from trim0 to trim1 so the band
    narrows away from the dark edge (H2). Never ruled (H3): spacing jitter `jit` (fraction of step, ~15 %), staggered
    ends, an optional bow (px) bending each line. Returns [(pts, width)] for Canvas.stroke / Ink.stroke."""
    rng = np.random.default_rng(0) if rng is None else rng
    c = crv(base, closed=False, n=10) if smooth and len(base) > 2 else np.asarray(base, float)
    c = resample(c, 1.5)
    out = []
    t = np.linspace(0, 1, len(c))
    for k in range(n):
        f = k / max(1, n - 1)
        d = k * step + rng.normal(0, abs(step) * jit)
        line = offset(c, d, closed=False)
        if bow:
            line = offset(line, bow * rng.uniform(.5, 1.0) * np.sin(np.pi * t), closed=False)
        a = trim0[0] + (trim1[0] - trim0[0]) * f + rng.uniform(0, .06)
        b = trim0[1] + (trim1[1] - trim0[1]) * f + rng.uniform(0, .06)
        i0, i1 = int(a * len(line)), int((1 - b) * len(line))
        if i1 - i0 < 3:
            continue
        out.append((line[i0:i1], w0 + (w1 - w0) * f))
    return out


# ---------------------------------------------------------------------------------------------------------- flow fields
def flow_field(guides, W, H, step=4, soft=60.0):
    """orientation field (radians, sign-free) on a grid of `step` px from a few guide curves (R1): inverse-distance
    blend of the nearest guide tangent of each guide, blended as doubled angles so opposite directions agree"""
    ys, xs = np.mgrid[0:H:step, 0:W:step].astype(F32)
    acc = np.zeros(xs.shape + (2,), F32)
    for g in guides:
        c = resample(np.asarray(g, float), max(2.0, step))
        if len(c) < 2:
            continue
        t = np.gradient(c, axis=0)
        ang = np.arctan2(t[:, 1], t[:, 0])
        d2 = np.full(xs.shape, 1e12, F32)
        a2 = np.zeros(xs.shape, F32)
        for q, an in zip(c, ang):
            dd = (xs - q[0]) ** 2 + (ys - q[1]) ** 2
            m = dd < d2
            d2[m] = dd[m]
            a2[m] = an
        wgt = 1.0 / (d2 + soft) ** 1.5
        acc[..., 0] += wgt * np.cos(2 * a2)
        acc[..., 1] += wgt * np.sin(2 * a2)
    return 0.5 * np.arctan2(acc[..., 1], acc[..., 0])


def dist_to_curve(c, W, H, step=4):
    ys, xs = np.mgrid[0:H:step, 0:W:step].astype(F32)
    d = np.full(xs.shape, 1e12, F32)
    for q in resample(np.asarray(c, float), max(2.0, step)):
        d = np.minimum(d, (xs - q[0]) ** 2 + (ys - q[1]) ** 2)
    return np.sqrt(d)


def value_field(W, H, step=4, base=0.3, troughs=(), crests=()):
    """darkness field 0..1 on the flow grid: troughs (curve, amp, sigma px) add dark, crests (curve, amp, sigma) lift it"""
    v = np.full(((H + step - 1) // step, (W + step - 1) // step), base, F32)
    for c, amp, sg in troughs:
        v += amp * np.exp(-(dist_to_curve(c, W, H, step) / sg) ** 2)
    for c, amp, sg in crests:
        v -= amp * np.exp(-(dist_to_curve(c, W, H, step) / sg) ** 2)
    return np.clip(v, 0, 1)


def streamlines(theta, value, inside, step, rng, min_space=3.0, length=(50, 170), seed_step=6, vmin=0.12,
                h=2.0, accept=lambda v, r: r < .35 + .65 * v):
    """trace streamlines through the orientation grid, inside the mask (HxW at full res or grid res), each kept
    `min_space` px from the others (occupancy grid: strokes never cross, R1). Returns [(pts Nx2, values N)].
    Width from value is the caller's choice (ink: w = 0.6 + 3.8 v^1.3)."""
    gh, gw = theta.shape
    full = inside.shape != theta.shape
    Hpx, Wpx = (inside.shape if full else (gh * step, gw * step))
    cs = max(1.0, float(min_space))
    occ = np.zeros((int(Hpx / cs) + 2, int(Wpx / cs) + 2), np.int32)

    def look(p):
        i, j = int(p[1] // step), int(p[0] // step)
        if not (0 <= i < gh and 0 <= j < gw):
            return None
        if full:
            yi, xi = int(p[1]), int(p[0])
            if not (0 <= yi < Hpx and 0 <= xi < Wpx):
                return None
            ins = inside[yi, xi] > .5
        else:
            ins = inside[i, j] > .5
        return theta[i, j], value[i, j], ins

    seeds = [(x + rng.uniform(0, seed_step), y + rng.uniform(0, seed_step))
             for y in np.arange(0, Hpx, seed_step) for x in np.arange(0, Wpx, seed_step)]
    rng.shuffle(seeds)
    out = []
    sid = 0
    for sx, sy in seeds:
        q = look((sx, sy))
        if q is None or not q[2] or q[1] < vmin + .03 or not accept(q[1], rng.random()):
            continue
        oi, oj = int(sy // cs), int(sx // cs)
        if occ[oi, oj]:
            continue
        sid += 1
        Lmax = rng.uniform(*length)
        halves = []
        for sgn in (1, -1):
            p = np.array([sx, sy], float)
            prev = None
            pts = []
            n = 0
            while n * h < Lmax / 2:
                q = look(p)
                if q is None or not q[2] or q[1] < vmin:
                    break
                d = np.array([np.cos(q[0]), np.sin(q[0])]) * sgn
                if prev is not None and d @ prev < 0:
                    d = -d
                oi, oj = int(p[1] // cs), int(p[0] // cs)
                if n > 1 and occ[oi, oj] not in (0, sid):
                    break
                pts.append((p.copy(), q[1]))
                prev = d
                p = p + d * h
                n += 1
            halves.append(pts)
        allp = halves[1][::-1] + halves[0][1:] if halves[1] else halves[0]
        if len(allp) < 5:
            continue
        P = np.array([a for a, _ in allp])
        V = np.array([v for _, v in allp])
        for a in P:
            occ[int(a[1] // cs), int(a[0] // cs)] = sid
        out.append((P, V))
    return out


# ---------------------------------------------------------------------------------------------------------- pixel
def pixel_line(pts):
    """pixel-perfect polyline (X10): Bresenham through integer points, then drop L-corner doubles"""
    pts = [(int(round(x)), int(round(y))) for x, y in pts]
    out = []
    if len(pts) == 1:
        return pts
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx, sy = (1 if x1 > x0 else -1), (1 if y1 > y0 else -1)
        e = dx + dy
        x, y = x0, y0
        while True:
            if not out or out[-1] != (x, y):
                out.append((x, y))
            if (x, y) == (x1, y1):
                break
            e2 = 2 * e
            if e2 >= dy:
                e += dy
                x += sx
            if e2 <= dx:
                e += dx
                y += sy
    if len(out) < 3:
        return out
    keep = [out[0]]
    for i in range(1, len(out) - 1):
        p, q, r = keep[-1], out[i], out[i + 1]
        if (p[0] == q[0] or p[1] == q[1]) and (q[0] == r[0] or q[1] == r[1]) and p[0] != r[0] and p[1] != r[1]:
            continue                       # q is an elbow: p and r already touch diagonally
        keep.append(q)
    keep.append(out[-1])
    return keep


class PixCanvas:
    """a palette-index grid: no anti-aliasing anywhere (X10). palette: list of RGB (0..255 or 0..1)."""

    def __init__(self, W, H=None, palette=()):
        H = W if H is None else H
        self.W, self.H = int(W), int(H)
        self.a = np.full((self.H, self.W), -1, np.int16)
        self.palette = [tuple(col(c)) for c in palette]

    def key(self, rgb):
        """add a colour to the palette (if new) and return its index"""
        c = tuple(col(rgb))
        if c not in self.palette:
            self.palette.append(c)
        return self.palette.index(c)

    def poly(self, P, k, mask=None, only=None):
        m = shape_mask(np.asarray(P, float) + .5, self.W, self.H, aa=False) > .5
        if mask is not None:
            m &= mask
        if only is not None:
            m &= np.isin(self.a, list(only))
        self.a[m] = k
        return m

    def px(self, pts, k, only=None):
        for x, y in pts:
            x, y = int(x), int(y)
            if 0 <= x < self.W and 0 <= y < self.H and (only is None or self.a[y, x] in only):
                self.a[y, x] = k

    def line(self, pts, k, only=None):
        self.px(pixel_line(pts), k, only)

    def stamp(self, x0, y0, rows, keymap, only=None, flip=False):
        """a glyph: rows of characters, keymap char -> palette index, ' ' = leave; flip mirrors it"""
        for j, r in enumerate(rows):
            r = r[::-1] if flip else r
            for i, ch in enumerate(r):
                if ch != " ":
                    self.px([(x0 + i, y0 + j)], keymap[ch], only)

    def mask(self, keys):
        return np.isin(self.a, list(keys))

    def nb(self, m, dx, dy):
        """out[y, x] = m[y + dy, x + dx] (False outside)"""
        out = np.zeros_like(m)
        H, W = m.shape
        ys, xs = slice(max(dy, 0), H + min(dy, 0)), slice(max(dx, 0), W + min(dx, 0))
        yd, xd = slice(max(-dy, 0), H + min(-dy, 0)), slice(max(-dx, 0), W + min(-dx, 0))
        out[yd, xd] = m[ys, xs]
        return out

    def outline_outside(self, m, k, only=None, diag=False):
        """1 px ring of key k just outside mask m (4-neighbour; diag=True adds corners)"""
        ring = np.zeros_like(m)
        dirs = [(1, 0), (-1, 0), (0, 1), (0, -1)] + ([(1, 1), (1, -1), (-1, 1), (-1, -1)] if diag else [])
        for dx, dy in dirs:
            ring |= self.nb(m, dx, dy)
        ring &= ~m
        if only is not None:
            ring &= np.isin(self.a, list(only))
        self.a[ring] = k
        return ring

    def rgb(self, bg=(1, 1, 1)):
        pal = np.array(self.palette + [tuple(col(bg))], F32)
        idx = np.where(self.a < 0, len(self.palette), self.a)
        return (pal[idx] * 255 + .5).astype(np.uint8)


def upscale_nn(img, k):
    return np.repeat(np.repeat(np.asarray(img), k, 0), k, 1)


def resize_to(img, size, nearest=False):
    im = Image.fromarray(np.asarray(img, np.uint8))
    if im.size == (size, size):
        return np.asarray(im)
    return np.asarray(im.resize((size, size), Image.NEAREST if nearest else Image.LANCZOS))
