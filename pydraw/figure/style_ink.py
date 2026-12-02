"""pydraw.figure.style_ink (wave 18, ink lane): a pen-and-ink portrait (and pencil / charcoal variants) drawn the way the
Gibson master copy was drawn (out/copy17/ink, rules docs/research18/copy_rules.md I1-I4, O1-O3, H1-H3, R1-R3, F1-F3), from
a LAYOUT (landmarks, contours, light, pose) and a HAIR LAYOUT (style, parting, lift, length), for ANY person.

Nothing here is typed from one picture. Every number is a head-unit range (H = crown to chin = 1) taken from the rules
docs (copy_rules.md, research16/illustration.md, research17/units/hair2.md) and varied by the person's params and seed.

Artist's order (C9): 1 feature accents, 2 shadow-side form hatching, 3 hair (flow field + value field streamlines),
4 contours decided by light (the lit contour is left out), 5 neck / shoulders / clothes, the bottom fading out.

Knobs (PYDRAW_EXP name=0 turns one off): figink (the whole path), inkomit (O1: leave out the lit contour etc; off = the
old closed outline), inkhatch (H1-H3 hatching), inkflow (R1-R3 streamline hair; off = outline + rails), inkaccent (F1-F3
accent weights; off = all features at form-line weight), inktaper (I3 pen profiles; off = even width), inkweight (I2 three
weights; off = one weight).

Mediums: pen (black ink, max coverage), pencil (graphite, additive, paper grain skips), charcoal (toned paper, smudged
value masses under fewer heavier lines, a few chalk lifts on the lit side)."""
import math
import os

import numpy as np
from matplotlib.path import Path


def knob(name, default="1"):
    """PYDRAW_EXP name=0 turns a rule off; read at call time"""
    ev = dict(kv.split("=", 1) for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
    return ev.get(name, default) != "0"


# =====================================================================================================================
# curves
def bez(P, n=None, t0=0.0, t1=1.0):
    P = np.asarray(P, float)
    if n is None:
        n = int(max(8, np.linalg.norm(np.diff(P, axis=0), axis=1).sum() / 2))
    t = np.linspace(t0, t1, n)[:, None]
    return ((1 - t) ** 3) * P[0] + 3 * ((1 - t) ** 2) * t * P[1] + 3 * (1 - t) * t * t * P[2] + t ** 3 * P[3]


def spline(pts, closed=False, step=2.0):
    """Catmull-Rom through the points (open, or closed)"""
    p = np.asarray(pts, float)
    if len(p) < 2:
        return p
    if closed:
        p = np.vstack([p[-1], p, p[0], p[1]])
    else:
        p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1], p[i], p[i + 1], p[i + 2]
        m = max(2, int(np.linalg.norm(c - b) / step))
        t = np.linspace(0, 1, m, endpoint=False)[:, None]
        out.append(0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3))
    out.append(p[-2][None])
    return np.vstack(out)


def resample(c, step=1.0):
    c = np.asarray(c, float)
    if len(c) < 2:
        return c
    seg = np.linalg.norm(np.diff(c, axis=0), axis=1)
    s = np.r_[0, np.cumsum(seg)]
    if s[-1] < 1e-6:
        return c[:1]
    n = max(2, int(s[-1] / step) + 1)
    t = np.linspace(0, s[-1], n)
    return np.stack([np.interp(t, s, c[:, 0]), np.interp(t, s, c[:, 1])], 1)


def tangents(c):
    t = np.gradient(c, axis=0)
    return t / (np.linalg.norm(t, axis=1, keepdims=True) + 1e-9)


def offset_curve(c, d):
    """offset a polyline by d (scalar or per point) along its left normal (y down: left of travel)"""
    t = tangents(c)
    nrm = np.stack([t[:, 1], -t[:, 0]], 1)
    return c + nrm * np.asarray(d, float).reshape(-1, 1) if np.ndim(d) else c + nrm * d


def sub(c, a, b):
    """the part of a polyline between arc-length fractions a and b"""
    c = np.asarray(c, float)
    n = len(c)
    i0, i1 = int(np.clip(a, 0, 1) * (n - 1)), int(np.clip(b, 0, 1) * (n - 1))
    return c[i0:i1 + 1]


# =====================================================================================================================
# the pen: strokes are stamped as anti-aliased discs every half pixel (fast: numpy ufunc.at), with pen profiles
def profile(n, kind):
    t = np.linspace(0, 1, n)
    if kind == "even" or not knob("inktaper"):
        return np.ones(n)
    if kind == "swell":     # pen pressure: in thin, full in the middle, flicked out thin (I3)
        return 0.2 + 0.8 * np.sin(np.pi * t) ** 0.7
    if kind == "flick":     # firm start (the dark edge / the root), lifted off at the end (I3, H: start firm at the dark edge)
        return 0.22 + 0.78 * (1 - t) ** 0.8
    if kind == "rflick":
        return 0.22 + 0.78 * t ** 0.8
    if kind == "ends":      # the mouth slit: darkest at the corners (F2)
        return 0.45 + 0.75 * np.abs(2 * t - 1)
    if kind == "soft":      # a long swell that stays fuller (contours)
        return 0.35 + 0.65 * np.sin(np.pi * t) ** 0.4
    return np.ones(n)


class Pen:
    """an ink buffer. medium: pen (max coverage), pencil / charcoal (per-stroke max, summed density, paper grain).
    s = the weight scale (px per reference px: the Gibson weights were measured at head height ~410 px, I2)."""

    def __init__(self, W, H, s=1.0, medium="pen", seed=0):
        self.W, self.H, self.s, self.medium = W, H, s, medium
        self.rng = np.random.default_rng(seed)
        self._x, self._y, self._r, self._a, self._id = [], [], [], [], []
        self.sid = 0
        self.ink = np.zeros(H * W, np.float32)       # pen coverage (max), or pencil density (sum)
        self.clip = None                             # optional bool HxW mask: samples outside are dropped
        self.weights = knob("inkweight")

    # ---- marks
    def stroke(self, pts, w, kind="swell", alpha=1.0, clip=None):
        pts = np.asarray(pts, float)
        if len(pts) < 2:
            return
        if not self.weights:
            w = 1.1
        p = resample(pts, 0.5)
        if len(p) < 2:
            return
        ww = np.interp(np.linspace(0, 1, len(p)), np.linspace(0, 1, len(pts)), np.broadcast_to(np.asarray(w, float), (len(pts),)))
        ww = ww * self.s * profile(len(p), kind)
        self.sid += 1
        m = clip if clip is not None else self.clip
        if m is not None:
            ix = np.clip(p[:, 0].astype(int), 0, self.W - 1)
            iy = np.clip(p[:, 1].astype(int), 0, self.H - 1)
            keep = m[iy, ix]
            p, ww = p[keep], ww[keep]
            if len(p) == 0:
                return
        self._x.append(p[:, 0]); self._y.append(p[:, 1]); self._r.append(ww / 2)
        self._a.append(np.full(len(p), alpha, np.float32)); self._id.append(np.full(len(p), self.sid, np.int64))

    def dot(self, x, y, r, alpha=1.0):
        self.sid += 1
        self._x.append(np.array([x], float)); self._y.append(np.array([y], float)); self._r.append(np.array([r * self.s]))
        self._a.append(np.array([alpha], np.float32)); self._id.append(np.array([self.sid], np.int64))

    def fill(self, poly, alpha=1.0, smooth=True):
        """a spotted black: a filled shape with 4x4 sub-sample edges"""
        p = spline(list(poly), closed=True, step=1.0) if smooth else np.asarray(poly, float)
        cov, (x0, y0) = poly_cover(p, self.W, self.H)
        if cov is None:
            return
        self.flush()
        img = self.ink.reshape(self.H, self.W)
        h, w = cov.shape
        if self.medium == "pen":
            img[y0:y0 + h, x0:x0 + w] = np.maximum(img[y0:y0 + h, x0:x0 + w], cov * alpha)
        else:
            img[y0:y0 + h, x0:x0 + w] += cov * alpha * 1.4

    def erase(self, mask, keep=0.0):
        """later layers hide lines (C9): paper over a region (pen) before the layer on top is inked"""
        self.flush()
        img = self.ink.reshape(self.H, self.W)
        img[mask] *= keep

    # ---- stamping
    def flush(self):
        if not self._x:
            return
        x = np.concatenate(self._x); y = np.concatenate(self._y); r = np.concatenate(self._r)
        a = np.concatenate(self._a); sid = np.concatenate(self._id)
        self._x, self._y, self._r, self._a, self._id = [], [], [], [], []
        W, H = self.W, self.H
        R = np.ceil(r + 1.0).astype(int)
        idx_all, cov_all, sid_all = [], [], []
        for Rv in np.unique(R):
            sel = R == Rv
            xs, ys, rs, as_, ss = x[sel], y[sel], r[sel], a[sel], sid[sel]
            bx, by = np.floor(xs).astype(int), np.floor(ys).astype(int)
            for dy in range(-Rv, Rv + 1):
                for dx in range(-Rv, Rv + 1):
                    px, py = bx + dx, by + dy
                    d = np.hypot(px + .5 - xs, py + .5 - ys)
                    cov = np.clip(rs + .5 - d, 0, 1) * as_
                    ok = (cov > 0.004) & (px >= 0) & (px < W) & (py >= 0) & (py < H)
                    if not ok.any():
                        continue
                    idx_all.append(py[ok] * W + px[ok]); cov_all.append(cov[ok].astype(np.float32)); sid_all.append(ss[ok])
        if not idx_all:
            return
        idx = np.concatenate(idx_all); cov = np.concatenate(cov_all)
        if self.medium == "pen":
            np.maximum.at(self.ink, idx, cov)
            return
        # pencil / charcoal: max within one stroke, then the strokes add up (graphite builds), the grain decides
        sid = np.concatenate(sid_all)
        key = sid * (W * H) + idx
        o = np.lexsort((cov, key))
        k = key[o]
        last = np.r_[k[1:] != k[:-1], True]
        ii, cc = idx[o][last], cov[o][last]
        np.add.at(self.ink, ii, cc * self.grain.ravel()[ii])

    def image(self):
        self.flush()
        return self.ink.reshape(self.H, self.W)


def poly_cover(p, W, H, ss=4):
    p = np.asarray(p, float)
    x0, y0 = np.floor(p.min(0)).astype(int)
    x1, y1 = np.ceil(p.max(0)).astype(int) + 1
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if x1 <= x0 or y1 <= y0:
        return None, (0, 0)
    path = Path(p)
    o = (np.arange(ss) + .5) / ss
    ys, xs = np.mgrid[y0:y1, x0:x1]
    acc = np.zeros(xs.shape, np.float32)
    for dy in o:
        for dx in o:
            acc += path.contains_points(np.stack([(xs + dx).ravel(), (ys + dy).ravel()], 1)).reshape(xs.shape)
    return acc / ss / ss, (x0, y0)


def poly_mask(p, W, H):
    """a 1-sample-per-pixel boolean mask of a polygon"""
    p = np.asarray(p, float)
    m = np.zeros((H, W), bool)
    x0, y0 = np.floor(p.min(0)).astype(int)
    x1, y1 = np.ceil(p.max(0)).astype(int) + 1
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if x1 <= x0 or y1 <= y0:
        return m
    ys, xs = np.mgrid[y0:y1, x0:x1]
    m[y0:y1, x0:x1] = Path(p).contains_points(np.stack([xs.ravel() + .5, ys.ravel() + .5], 1)).reshape(xs.shape)
    return m


def blur(a, r):
    """a cheap separable box blur x3 (~gaussian) of radius r px"""
    r = int(max(1, r))
    out = a.astype(np.float32)
    for _ in range(3):
        for ax in (0, 1):
            c = np.cumsum(np.pad(out, [(r + 1, r) if i == ax else (0, 0) for i in range(2)], mode="edge"), axis=ax)
            if ax == 0:
                out = (c[2 * r + 1:] - c[:-2 * r - 1]) / (2 * r + 1)
            else:
                out = (c[:, 2 * r + 1:] - c[:, :-2 * r - 1]) / (2 * r + 1)
    return out


def value_noise(H, W, cell, rng):
    """smooth value noise in [0, 1] with features ~cell px"""
    gh, gw = H // cell + 3, W // cell + 3
    g = rng.random((gh, gw)).astype(np.float32)
    ys = np.arange(H) / cell
    xs = np.arange(W) / cell
    y0, x0 = ys.astype(int), xs.astype(int)
    fy, fx = ys - y0, xs - x0
    fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
    a = g[y0][:, x0]; b = g[y0][:, x0 + 1]; c = g[y0 + 1][:, x0]; d = g[y0 + 1][:, x0 + 1]
    return (a * (1 - fx) + b * fx) * (1 - fy)[:, None] + (c * (1 - fx) + d * fx) * fy[:, None]


# =====================================================================================================================
# hatching: form-following families (H1), shadow side only (H2), never ruled (H3)
def hatch_family(pen, base, n, step, w0, w1, trim0=(0, 0), trim1=(0, 0), kind="flick", jit=0.15, alpha=1.0, bow=0.0,
                 clip=None, rng=None):
    """n lines parallel to the base curve, offset k*step (+-15% jitter, H3), weight w0 -> w1 across the family, each line
    trimmed at both ends by a fraction growing from trim0 (first) to trim1 (last): the band narrows away from the edge
    (H2). Each line bows a little on its own and its ends are staggered."""
    if not knob("inkhatch"):
        return
    rng = pen.rng if rng is None else rng
    c = resample(base, 1.0)
    if len(c) < 4:
        return
    s = np.linspace(0, 1, len(c))
    off = 0.0
    for k in range(n):
        f = k / max(1, n - 1)
        off += step * (1 + rng.normal(0, jit)) if k else 0.0
        b = rng.normal(0, 1) * (abs(step) * .5 + bow)
        line = offset_curve(c, off + b * np.sin(np.pi * s))
        a0 = trim0[0] + (trim1[0] - trim0[0]) * f + rng.uniform(0, .07)
        a1 = trim0[1] + (trim1[1] - trim0[1]) * f + rng.uniform(0, .07)
        if a0 + a1 > 0.92:
            continue
        pen.stroke(sub(line, a0, 1 - a1), (w0 + (w1 - w0) * f) * rng.uniform(.85, 1.15), kind, alpha, clip=clip)


def patch(pen, poly, ang, sp, w, alpha=1.0, bow=0.0, kind="flick", trim=.15, clip=None, rng=None, flip=False):
    """a tone patch: hatch lines at `ang` degrees, `sp` px apart (+-15%), clipped to the polygon, bowed by `bow` px to
    follow a round form, ends trimmed at random so the patch edge is soft (H3). flip: the firm end on the other side."""
    if not knob("inkhatch"):
        return
    rng = pen.rng if rng is None else rng
    pp = np.asarray(poly, float)
    if len(pp) < 3:
        return
    path = Path(pp)
    c = pp.mean(0)
    ext = np.linalg.norm(pp - c, axis=1).max() + 2
    a = np.radians(ang)
    d = np.array([np.cos(a), np.sin(a)])
    nrm = np.array([-d[1], d[0]])
    sp = max(sp, 0.8)
    o = -ext
    while o < ext:
        o2 = o + rng.normal(0, sp * .15)
        o += sp * rng.uniform(.88, 1.12)
        t = np.linspace(-ext, ext, int(2 * ext / 1.0) + 2)
        bowv = bow * (1 - (t / ext) ** 2)
        pts = c + nrm * (o2 + bowv)[:, None] + d * t[:, None]
        ins = path.contains_points(pts)
        if not ins.any():
            continue
        idx = np.nonzero(ins)[0]
        for run in np.split(idx, np.nonzero(np.diff(idx) > 1)[0] + 1):
            m = len(run)
            if m < 3:
                continue
            i0 = run[0] + int(rng.uniform(0, trim) * m)
            i1 = run[-1] - int(rng.uniform(0, trim) * m)
            if i1 - i0 >= 2:
                seg = pts[i0:i1 + 1]
                pen.stroke(seg[::-1] if flip else seg, w * rng.uniform(.8, 1.15), kind, alpha, clip=clip)


# =====================================================================================================================
# people from words (a fallback: the kit lane's layout.Person.from_text is the real parser)
HAIR_VALUE = {  # base darkness of the hair mass in ink (0 paper .. 1 black); C1: dark hair holds the darkest darks
    "black": .66, "dark": .58, "brunette": .55, "brown": .48, "chestnut": .48, "auburn": .42, "red": .38, "ginger": .36,
    "blond": .20, "blonde": .20, "fair": .22, "golden": .22, "grey": .24, "gray": .24, "silver": .18, "white": .10}


class Who:
    """the person the stand-in draws (the kit's layout.Person carries the same names)"""

    def __init__(self, **kw):
        self.age, self.sex, self.build = 30.0, 0.0, 0.5
        self.hair_style, self.hair_color, self.seed = "short", None, 0
        self.__dict__.update(kw)


def person_from_prompt(prompt, seed=0):
    w = " " + prompt.lower().replace(",", " ") + " "
    has = lambda *ws: any((" " + x + " ") in w for x in ws)
    rng = np.random.default_rng(seed * 7 + 1)
    sex = 1.0 if has("man", "boy", "male", "gentleman", "grandfather", "father", "he", "his", "king", "sailor") else 0.0
    age = 30.0 + rng.uniform(-6, 8)
    if has("boy", "girl", "child", "kid"):
        age = 8.0 + rng.uniform(-1, 2)
    elif "teen" in w:
        age = 15.0
    elif has("young"):
        age = 22.0 + rng.uniform(-2, 4)
    elif has("old", "elderly", "grandmother", "grandfather", "aged"):
        age = 72.0 + rng.uniform(-4, 8)
    elif "middle-aged" in w or "middle aged" in w:
        age = 48.0 + rng.uniform(-3, 4)
    style = None
    for t, st in (("ponytail", "ponytail"), ("bun", "bun"), ("curly", "curly"), ("afro", "curly"), ("curls", "curly"),
                  ("bob", "bob"), ("long", "long"), ("short", "short"), ("cropped", "short"), ("wavy", "long")):
        if t in w:
            style = st
            break
    if style is None:
        style = "short" if sex > .5 else ("long", "bob")[int(rng.integers(0, 2))]
    col = next((k for k in HAIR_VALUE if has(k)), None)
    return Who(age=age, sex=sex, build=0.5 + (0.4 if has("stocky", "broad", "burly") else 0), hair_style=style,
               hair_color=col, seed=seed, wavy=has("wavy"))


def pose_from_prompt(prompt, seed=0):
    w = prompt.lower()
    rng = np.random.default_rng(seed * 13 + 5)
    yaw = 0.0
    if "three-quarter" in w or "three quarter" in w or "3/4" in w or "turned" in w:
        yaw = 30.0 * (1 if rng.random() < .5 else -1)
        if "left" in w.split("turned")[-1][:12] if "turned" in w else False:
            yaw = -30.0
        if "right" in w.split("turned")[-1][:12] if "turned" in w else False:
            yaw = 30.0
    light = 1 if rng.random() < .5 else -1
    if "from the left" in w or "lit from the left" in w:
        light = -1
    if "from the right" in w or "lit from the right" in w:
        light = 1
    medium = "charcoal" if "charcoal" in w else ("pencil" if ("pencil" in w or "graphite" in w) else "pen")
    return dict(yaw=yaw, light=light, medium=medium, smile=0.6 if "smil" in w else 0.0)


# =====================================================================================================================
# LAYOUT STAND-IN (kit.layout owns the real one; this produces the same field names so the ink style reads either).
# A 3D-assisted 2D layout: per-row head cross-sections (half width a(Y), front/back depth), turned by yaw, projected.
# Head units: X across (+ = image right in a front view), Y down from the crown (chin = 1), Z toward the viewer.
class HeadModel:
    def __init__(self, sex, age, rng):
        f = 1.0 - sex
        child = float(np.clip((16 - age) / 10, 0, 1))
        old = float(np.clip((age - 45) / 30, 0, 1))
        j = lambda s: rng.normal(0, s)
        # half widths in H. Ranges: cranium 0.36-0.39 (head width 0.72-0.78 H, research17 units), cheekbones 0.33-0.36;
        # illustration idealisation (copy_rules): jaw narrower - female 0.25-0.28, male 0.29-0.32; chin 0.07-0.13
        crA = 0.372 + 0.012 * sex + 0.02 * child + j(.006)
        cheek = 0.345 + 0.01 * sex + j(.006)
        jaw = 0.262 + 0.045 * sex - 0.01 * child + 0.012 * old + j(.008)
        chin = 0.08 + 0.045 * sex + 0.02 * child + j(.008)
        self.eye_y = 0.48 + 0.07 * child + j(.006)
        self.brow_y = self.eye_y - (0.078 + 0.012 * f) + j(.004)     # illustration: brows a little higher
        self.nose_y = 0.70 + 0.045 * child - 0.008 * sex + j(.006)
        self.mouth_y = 0.80 + 0.035 * child + j(.006)
        self.hair_y = 0.17 + 0.03 * child + 0.05 * old * sex + j(.008)
        ey = self.eye_y
        self.rows = [(0.0, 0.0), (0.02, 0.17), (0.06, 0.26), (0.12, 0.32), (0.22, crA - .005), (0.32, crA), (0.42, crA - .01),
                     (ey, cheek + .008), (ey + 0.08, cheek), (ey + 0.18, cheek - .03 + (jaw - .28) * .3),
                     (0.80, jaw + 0.01), (0.87, jaw - 0.025 - 0.015 * f), (0.93, chin + 0.07), (0.975, chin + .025), (1.0, chin * .5)]
        self.depth_f = 0.42 + j(.01)
        self.depth_b = 0.50 + 0.03 * child + j(.01)
        self.sex, self.age, self.child, self.old = sex, age, child, old

    def a(self, Y):
        k = np.array(self.rows)
        return np.interp(Y, k[:, 0], k[:, 1])

    def bf(self, Y):
        return self.depth_f * np.interp(Y, [0, .1, .3, .45, .7, .85, 1.0, 1.1], [.05, .6, .9, 1.0, 1.0, .92, .78, .5])

    def bb(self, Y):
        return np.where(Y < 0.72, self.depth_b * np.interp(Y, [0, .1, .3, .5, .72], [.1, .8, 1.0, .9, .6]), self.bf(Y) * .9)


def _proj(X, Y, Z, yaw):
    """orthographic turn about the vertical axis: screen x = X cos + Z sin (yaw > 0: the face turns to image right)"""
    cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return X * cy + Z * sy, Y, -X * sy + Z * cy


class Layout:
    """kit-compatible field names (see pydraw/figure/layout.py docstring): size, H, yaw, light_side, person, pt, face,
    midline, eyes[s], brows[s], mouth, nose, ears[s], neck, torso, neckline. s = 'L' (the subject's left = image +x in
    a front view) / 'R'."""


def build_layout(person, pose, size=640):
    rng = np.random.default_rng(person.seed * 7919 + 13)
    sex, age = person.sex, person.age
    yaw = float(pose.get("yaw", 0.0))
    hm = HeadModel(sex, age, rng)
    L = Layout()
    L.size, L.yaw, L.light_side, L.person = size, yaw, int(pose.get("light", 1)), person
    W = H = size
    Hh = H * (0.40 + 0.03 * hm.child)
    L.H = Hh
    top = H * 0.12
    cx = W * 0.5 - math.sin(math.radians(yaw)) * Hh * 0.12
    sm = Layout()                          # stand-in private data (for the stand-in hair)
    sm.hm, sm.top, sm.cx = hm, top, cx
    L._sm = sm

    def P(X, Y, Z):
        x, y, z = _proj(X, Y, Z, yaw)
        return np.array([cx + x * Hh, top + y * Hh])

    sm.P = P

    def surf(X, Y, inset=0.0, out=0.0):
        a = max(float(hm.a(Y)), abs(X) + 1e-3)
        Z = float(hm.bf(Y)) * math.sqrt(max(0.0, 1 - (X / a) ** 2)) - inset + out
        return P(X, Y, Z)

    def facing(X, Y):
        a = max(float(hm.a(Y)), abs(X) + 1e-3)
        t = math.asin(float(np.clip(X / a, -1, 1)))
        return max(0.1, math.cos(t + math.radians(yaw)))

    sm.surf = surf
    # the face plate silhouette: front surface rows between the ear limits
    Ys = np.linspace(0.12, 1.0, 89)
    fl, fr = [], []
    for Y in Ys:
        tt = np.radians(np.linspace(-96, 96, 97))
        X = hm.a(Y) * np.sin(tt)
        Z = hm.bf(Y) * np.cos(tt)
        x, _, _ = _proj(X, Y, Z, yaw)
        fl.append(x.min()); fr.append(x.max())
    left = np.stack([cx + np.array(fl) * Hh, top + Ys * Hh], 1)
    right = np.stack([cx + np.array(fr) * Hh, top + Ys * Hh], 1)
    L.face = np.vstack([left, right[::-1]]).astype(np.float32)
    sm.rows_Y, sm.face_l, sm.face_r = Ys, np.array(fl), np.array(fr)
    pt = {}
    pt["crown"] = P(0, 0, 0.05)
    pt["hairline"] = surf(0, hm.hair_y)
    pt["stoss"] = surf(0, hm.brow_y + .02)
    pt["chin"] = surf(0, 0.995)
    pt["head_c"] = P(0, 0.55, 0.2)
    # eyes: spacing ~0.31 H centre to centre (illustration idealisation; anatomy ~0.27)
    es = 0.31 / 2 + rng.normal(0, .004)
    ew = 0.112 + 0.012 * hm.child + rng.normal(0, .004)
    eo = 0.36 + 0.07 * hm.child - 0.06 * hm.old + rng.normal(0, .02)
    L.eyes, L.brows = {}, {}
    for s, side in (("L", 1), ("R", -1)):
        X = side * es
        fc = facing(X, hm.eye_y)
        c = surf(X, hm.eye_y, inset=0.035)
        inner = surf(X - side * ew / 2, hm.eye_y + 0.003, inset=0.04)
        outer = surf(X + side * ew / 2, hm.eye_y - 0.004, inset=0.045)
        hh = ew * eo * Hh
        up, lo = [], []
        for f in np.linspace(0, 1, 9):
            p = inner + (outer - inner) * f
            arch = math.sin(math.pi * f) ** 0.8 * (1 - 0.25 * f)
            up.append(p + [0, -hh * (0.62 * arch)])
            lo.append(p + [0, hh * (0.40 * math.sin(math.pi * f) ** 1.1 * (0.8 + 0.3 * f))])
        L.eyes[s] = dict(c=c, upper=np.array(up), lower=np.array(lo), outline=np.vstack([up, lo[::-1]]), w=ew * Hh * fc,
                         h=hh, fs=fc, far=(side * yaw > 0), inner=inner, outer=outer, roll=0.0)
        pts = []
        for f in np.linspace(0, 1, 7):
            Xb = side * (0.045 + f * 0.205)
            Yb = hm.brow_y - 0.03 * math.sin(math.pi * min(1, f * 1.2)) + 0.012 * f
            pts.append(surf(Xb, Yb, out=0.01))
        L.brows[s] = np.array(pts)
        pt["eye_" + s] = c
        pt["brow_in_" + s], pt["brow_out_" + s] = pts[0], pts[-1]
        pt["cheekbone_" + s] = surf(side * 0.27, hm.eye_y + 0.1)
        pt["jaw_angle_" + s] = surf(side * float(hm.a(0.8)) * .98, 0.80)
        pt["temple_" + s] = surf(side * 0.33, hm.brow_y - .04)
    # nose (F3)
    nl = 0.085 + 0.012 * sex - 0.03 * hm.child + 0.01 * hm.old
    nw = 0.072 + 0.012 * sex + rng.normal(0, .004)
    bfn = float(hm.bf(hm.nose_y))
    L.nose = dict(tip=P(0, hm.nose_y - 0.012, bfn + nl), base=P(0, hm.nose_y + 0.004, bfn + nl * 0.4),
                  wing_L=P(nw, hm.nose_y - 0.008, bfn * .95), wing_R=P(-nw, hm.nose_y - 0.008, bfn * .95),
                  bridge=np.array([surf(0, hm.brow_y + .03, out=.01 + .003 * k) * 0 + P(0, hm.brow_y + .03 + k * (hm.nose_y - hm.brow_y - .04) / 5,
                                                                                         float(hm.bf(hm.brow_y)) + .01 + nl * k / 5) for k in range(6)]))
    L.nose["nos_L"] = P(nw * .42, hm.nose_y + 0.0, bfn + nl * .28)
    L.nose["nos_R"] = P(-nw * .42, hm.nose_y + 0.0, bfn + nl * .28)
    pt["nose_root"] = L.nose["bridge"][0]
    pt["nose_tip"], pt["nose_base"] = L.nose["tip"], L.nose["base"]
    pt["nose_wing_L"], pt["nose_wing_R"] = L.nose["wing_L"], L.nose["wing_R"]
    # mouth (F2)
    mw = 0.098 + 0.012 * sex - 0.015 * hm.child + rng.normal(0, .004)
    ul = (0.024 + 0.008 * (1 - sex) - 0.008 * hm.old) * (1 + rng.normal(0, .08))
    ll = ul * 1.3
    smile = float(pose.get("smile", 0.0))
    my = hm.mouth_y
    line = np.array([surf(f * mw, my - smile * 0.014 * f * f + 0.004 * (1 - f * f) - 0.003 * math.exp(-(f / .15) ** 2))
                     for f in np.linspace(-1, 1, 13)])
    upper_top = np.array([surf(f * mw * .96, my - ul * (1 - abs(f)) ** .55 + ul * .22 * math.exp(-(f / .12) ** 2))
                          for f in np.linspace(-1, 1, 13)])
    lower_bot = np.array([surf(f * mw * .82, my + ll * (1 - f * f) ** .6) for f in np.linspace(-1, 1, 13)])
    L.mouth = dict(line=line, upper=np.vstack([line, upper_top[::-1]]), lower=np.vstack([line, lower_bot[::-1]]),
                   w=mw * Hh, c=surf(0, my), top=upper_top[6], bot=lower_bot[6], smile=smile)
    pt["mouth_R"], pt["mouth_L"] = line[0], line[-1]
    pt["mouth_c"] = surf(0, my)
    # midline: stoss -> nose -> mouth -> chin
    L.midline = np.array([pt["stoss"], L.nose["tip"], L.nose["base"], L.mouth["top"], pt["mouth_c"], L.mouth["bot"],
                          surf(0, 0.9), pt["chin"]])
    # ears on the side of the head: top at the brow line, bottom at the nose base
    L.ears = {}
    for s, side in (("L", 1), ("R", -1)):
        vis = math.cos(math.radians(90 * side + yaw))  # > 0 toward the viewer... the near ear shows broad
        a_e = float(hm.a(0.58))
        top_e = P(side * a_e, hm.brow_y + .015, -0.02)
        bot_e = P(side * a_e, hm.nose_y + .01, -0.05)
        open_ = float(np.clip(0.3 + 1.2 * max(0.0, -side * math.sin(math.radians(yaw))), 0.3, 1.0))
        hgt = bot_e[1] - top_e[1]
        wd = hgt * (0.18 + 0.32 * open_)
        o = np.array([side * wd, 0])
        out = bez([top_e + [0, hgt * .05], top_e + o * 1.25 + [0, -hgt * .12], bot_e + o * 1.1 + [0, -hgt * .25], bot_e + o * .15])
        L.ears[s] = dict(outline=np.vstack([out, [top_e + [0, hgt * .5]]]), c=(top_e + bot_e) / 2, visible=(side * yaw <= 12),
                         over_face=False, top=top_e, bot=bot_e, open=open_, side=side)
    # neck: a cylinder behind the head centre, rising from behind the jaw under the ear
    nr = 0.20 + 0.05 * sex + rng.normal(0, .006) - 0.02 * hm.child
    nzc = -0.10
    nY = np.linspace(0.62, 1.34, 14)
    flare = lambda Y: 1 + 0.5 * max(0.0, (Y - 1.12) / 0.22) ** 2
    nl_ = np.array([P(-nr * flare(Y), Y, nzc) for Y in nY])
    nr_ = np.array([P(nr * flare(Y), Y, nzc) for Y in nY])
    L.neck = np.vstack([nl_, nr_[::-1]]).astype(np.float32)
    pt["neck_top_R"], pt["neck_top_L"] = nl_[0], nr_[0]
    pt["neck_base_R"], pt["neck_base_L"] = nl_[-1], nr_[-1]
    # shoulders: the torso turns ~0.4 of the head (P-R8); shoulder half width 0.85-1.05 H
    by = 0.4 * yaw
    sw = 0.86 + 0.18 * sex + 0.06 * (person.build - .5) - 0.2 * hm.child + rng.normal(0, .02)
    sy = 1.36

    def PB(X, Y, Z=0.0):
        x, y, z = _proj(X, Y, Z, by)
        return np.array([cx + x * Hh + math.sin(math.radians(yaw)) * Hh * 0.06, top + y * Hh])

    # the trapezius leaves the neck side ~0.2 H above the pit and slopes to the acromion (no tube neck)
    tz = 0.10 * sex
    shl = np.array([PB(-nr * 1.08, sy - .2 - tz * .3, -.08), PB(-nr * 1.7, sy - .08, -.06), PB(-sw * .6, sy - .01), PB(-sw * .86, sy + .05),
                    PB(-sw * 0.98, sy + .16), PB(-sw * 1.04, sy + .45), PB(-sw * 1.06, sy + .95)])
    shr = np.array([PB(nr * 1.08, sy - .2 - tz * .3, -.08), PB(nr * 1.7, sy - .08, -.06), PB(sw * .6, sy - .01), PB(sw * .86, sy + .05),
                    PB(sw * 0.98, sy + .16), PB(sw * 1.04, sy + .45), PB(sw * 1.06, sy + .95)])
    L.torso = np.vstack([shl[::-1], shr]).astype(np.float32)
    pt["shoulder_R"], pt["shoulder_L"] = shl[3], shr[3]
    dv = 0.12 + 0.08 * (1 - sex) + rng.uniform(-.03, .05)
    nw_ = nr * (1.5 + 0.5 * (1 - sex))
    L.neckline = np.array([PB(-nw_, sy - .03, .1), PB(-nw_ * .55, sy + dv * .75, .2), PB(0, sy + dv, .25),
                           PB(nw_ * .55, sy + dv * .75, .2), PB(nw_, sy - .03, .1)])
    pt["pit"] = PB(0, sy + .02, .2)
    L.pt = pt
    return L


# =====================================================================================================================
# hair stand-in: masks + flow + value directly (kit.hairlayout gives polygons + guides + troughs + crests instead;
# InkHair.from_kit reads those). Recipes: research17/units/hair2.md section 10 (lift, length, gravity, curl)
HAIR_RECIPES = {
    "short": dict(lift=(0.08, 0.02), tip=0.50, grav=0.15, part=0.07),
    "long": dict(lift=(0.05, 0.03), tip=1.75, grav=0.85, part=0.06),
    "bob": dict(lift=(0.06, 0.035), tip=0.98, grav=0.7, part=0.07),
    "ponytail": dict(lift=(0.035, 0.015), tip=0.52, grav=0.0, part=None),
    "curly": dict(lift=(0.14, 0.10), tip=0.95, grav=0.35, part=0.05),
    "bun": dict(lift=(0.035, 0.015), tip=0.50, grav=0.0, part=None),
}


# =====================================================================================================================
# 2D helpers on the layout
def split_face(face, chin):
    """the face outline -> (left arc, right arc), each from the top down to the chin, in image terms"""
    f = np.asarray(face, float)
    it = int(np.argmin(f[:, 1]))
    ic = int(np.argmin(np.linalg.norm(f - chin, axis=1)))
    n = len(f)
    a = f[[(it + k) % n for k in range((ic - it) % n + 1)]]
    b = f[[(it - k) % n for k in range((it - ic) % n + 1)]]
    return (a, b) if a[:, 0].mean() < b[:, 0].mean() else (b, a)


def x_at(curve, y):
    """x of a top-down polyline at height y (clamped)"""
    c = np.asarray(curve, float)
    o = np.argsort(c[:, 1])
    return float(np.interp(y, c[o, 1], c[o, 0]))


class FaceFrame:
    """2D face coordinates: u in [-1, 1] across (0 = the midline, -1 = the left contour, +1 the right), y in px.
    Follows a turned face: the far half is narrow, the near half wide (no 3D needed once the layout is drawn)."""

    def __init__(self, left, right, midline):
        self.l, self.r, self.m = left, right, midline

    def __call__(self, u, y):
        m = x_at(self.m, y)
        if u >= 0:
            return np.array([m + u * (x_at(self.r, y) - m), y])
        return np.array([m + u * (m - x_at(self.l, y)), y])

    def width(self, y):
        return x_at(self.r, y) - x_at(self.l, y)


# =====================================================================================================================
# THE INK STYLE
class InkPortrait:
    """draw(L, hair) in the artist's order. L = a kit Layout (or the stand-in); hair = an InkHair."""

    def __init__(self, L, medium="pen", seed=0, W=None, Hgt=None):
        self.L = L
        self.W = W or L.size
        self.H = Hgt or L.size
        self.medium = medium
        self.Hh = float(L.H)
        s = self.Hh / 410.0                         # I2: the Gibson weights were measured at head height ~410 px
        self.s = s
        self.rng = np.random.default_rng(seed * 31 + 5)
        self.pen = Pen(self.W, self.H, s=s, medium=medium, seed=seed * 17 + 3)
        self.ls = 1 if L.light_side > 0 else -1      # +1: light from image right
        self.sh = -self.ls                           # the shadow side (image x sign)
        self.acc = 1.0 if knob("inkaccent") else 0.45
        if medium != "pen":
            g = value_noise(self.H, self.W, 3, np.random.default_rng(seed + 99)) * .6 + \
                value_noise(self.H, self.W, 1, np.random.default_rng(seed + 98)) * .4
            self.pen.grain = np.clip(0.25 + 1.1 * g, 0, 1.2).astype(np.float32)
        yy, xx = np.mgrid[0:self.H, 0:self.W]
        self.xx, self.yy = xx + .5, yy + .5
        p = L.person
        self.age, self.sex = float(p.age), float(p.sex)
        self.child = float(np.clip((16 - self.age) / 10, 0, 1))
        self.old = float(np.clip((self.age - 40) / 35, 0, 1))
        pt = L.pt
        self.left, self.right = split_face(L.face, pt["chin"])
        self.ff = FaceFrame(self.left, self.right, L.midline)
        self.face_m = poly_mask(L.face, self.W, self.H)
        self.neck_m = poly_mask(L.neck, self.W, self.H) & ~self.face_m
        self.torso_m = poly_mask(L.torso, self.W, self.H) & ~self.face_m & ~self.neck_m
        # image side of each subject side
        self.side_x = {s: (1 if L.eyes[s]["c"][0] > L.midline[:, 0].mean() else -1) for s in ("L", "R")}

    def u(self, v):
        return v * self.Hh

    def sname(self, xsign):
        """the subject side name ('L'/'R') on image side xsign"""
        return "L" if self.side_x["L"] == xsign else "R"

    # ---------------------------------------------------------------- 1 features: the accents (F1-F3)
    def eye(self, s):
        pen, sc, acc, rng = self.pen, self.s, self.acc, self.rng
        e = self.L.eyes[s]
        o = self.side_x[s]                             # the outer corner points this way on screen
        up, lo = np.asarray(e["upper"], float), np.asarray(e["lower"], float)
        c = np.asarray(e["c"], float)
        w, h, fs = float(e["w"]), float(e["h"]), float(e.get("fs", 1.0))
        shade = (o == self.sh)
        # make sure the curves run inner -> outer
        if (up[-1, 0] - up[0, 0]) * o < 0:
            up = up[::-1]
        if (lo[-1, 0] - lo[0, 0]) * o < 0:
            lo = lo[::-1]
        upc = spline(up, step=1.0)
        # F1: the upper lid is the eye: heavy, arched, thickest at the outer corner, running into the lashes
        k = 0.9 + 0.1 * fs
        pen.stroke(upc, 2.2 * acc * k, "rflick" if acc == 1 else "even")
        pen.stroke(sub(upc, .4, 1.0), 4.4 * acc * k * (1.0 - 0.25 * self.child), "rflick" if acc == 1 else "even")
        oc = upc[-1]
        nl = 3 + int(3 * (1 - self.sex))
        for i in range(nl):                            # the lashes run on past the outer corner
            f = i / max(1, nl - 1)
            q0 = sub(upc, .74 + .22 * f, 1.0)[0]
            pen.stroke([q0, q0 + np.array([o * (3.5 + 5 * f) * sc * fs, (-3.2 + 2.2 * f) * sc])], 1.1 * acc, "flick")
        # iris: dark, its top third under the lid, clipped by the opening; a catchlight toward the light
        r = 0.43 * h + 0.10 * w
        ic = c + [o * 0.03 * w, 0.06 * h]
        outline = np.vstack([up, lo[::-1]])
        opening = poly_mask(outline, self.W, self.H)
        x0, x1 = int(ic[0] - r - 3), int(ic[0] + r + 4)
        y0, y1 = int(ic[1] - r - 3), int(ic[1] + r + 4)
        x0, y0 = max(0, x0), max(0, y0)
        xx, yy = self.xx[y0:y1, x0:x1], self.yy[y0:y1, x0:x1]
        d = np.hypot((xx - ic[0]) / max(.35, fs), yy - ic[1])
        inside = opening[y0:y1, x0:x1]
        cov = np.clip(r + .5 - d, 0, 1) * (0.78 if acc == 1 else .4)
        # the lid's shadow on the top of the iris, the pupil
        cov = np.maximum(cov, np.clip(r + .5 - d, 0, 1) * (yy < ic[1] - r * .25) * 0.95 * acc)
        cov = np.maximum(cov, np.clip(r * .45 + .5 - d, 0, 1) * .97 * acc)
        cov *= ~(np.hypot(xx - (ic[0] + self.ls * r * .38), yy - (ic[1] - r * .35)) < max(0.9, r * .22))
        cov *= inside
        pen.flush()
        img = pen.ink.reshape(self.H, self.W)
        if self.medium == "pen":
            img[y0:y1, x0:x1] = np.maximum(img[y0:y1, x0:x1], cov)
        else:
            img[y0:y1, x0:x1] += cov * 1.3
        # the lower lid: the outer half only, darker toward the corner (O1: the inner half is left out)
        loc = spline(lo, step=1.0)
        pen.stroke(sub(loc, .5, 1.0), 1.0 * (1 + .3 * self.old), "rflick", .85)
        # crease: an arc above the lid, and a hatched band between them on the outer half (F1)
        cr = upc.copy() + [0, -h * (0.55 - 0.15 * self.child)]
        cr[:, 1] -= np.sin(np.linspace(0, np.pi, len(cr))) * h * .15
        pen.stroke(sub(cr, .2, 1.0), 0.8 + .3 * shade, "soft", .75)
        hatch_family(pen, sub(upc, .35, 1.0) + [0, -h * .22], 2 + 2 * shade + int(2 * self.old), -1.3 * sc, .6, .45,
                     (0, 0), (.2, .1), "swell", alpha=.75, rng=rng)
        # socket shadow by the nose: short arcs between the brow and the inner corner, following the orbit (H1)
        b_in = np.asarray(self.L.brows[s][0], float)
        inner = np.asarray(e["inner"], float)
        n_s = 3 + 3 * shade
        for i in range(n_s):
            f = i / max(1, n_s - 1)
            a = b_in + (inner - b_in) * (0.35 + .1 * f) + [-o * w * (0.12 + .18 * f), 0]
            bb = inner + [-o * w * (0.18 + .12 * f), -h * .1 + h * .6 * f]
            m = (a + bb) / 2 + [-o * w * .08, 0]
            pen.stroke(bez([a, m, m, bb]), .55, "swell", .75 if shade else .5)
        # under the eye: on the shadow side and with age, a few short strokes (the eye sits inside tone, O3)
        if shade or self.old > .3:
            for i in range(2 + 2 * shade + int(2 * self.old)):
                q = sub(loc, .3 + .12 * i, .3 + .12 * i + .01)[0] + [0, h * (0.45 + .05 * i)]
                pen.stroke([q - [o * w * .12, 0], q + [o * w * .15, -h * .08]], .5, "swell", .55)

    def brows(self):
        pen, sc, rng = self.pen, self.s, self.rng
        for s in ("L", "R"):
            b = np.asarray(self.L.brows[s], float)
            o = self.side_x[s]
            if (b[-1, 0] - b[0, 0]) * o < 0:
                b = b[::-1]
            c = spline(b, step=1.0)
            fs = float(self.L.eyes[s].get("fs", 1.0))
            lit = (o == self.ls)
            heavy = 0.85 + 0.55 * self.sex - 0.3 * self.child + 0.1 * self.old
            n = int((16 + 12 * self.sex) * (0.5 + 0.5 * fs) + 4)
            t = tangents(c)
            for i in range(n):                         # irregular slanted hairs (never an even comb, H3)
                j = int(rng.uniform(0.0, .97) * (len(c) - 1))
                f = j / (len(c) - 1)
                ang = math.radians(-(22 + rng.normal(0, 10)) * (1 if True else -1))
                tx, ty = t[j]
                dv = np.array([tx * math.cos(ang) - ty * math.sin(ang), tx * math.sin(ang) + ty * math.cos(ang)])
                Ln = rng.uniform(5, 12) * sc * (1.25 - .55 * f) * heavy
                p0 = c[j] + rng.normal(0, 1.1 * sc, 2) + np.array([0, 1.8 * sc * (1 - f)])
                pen.stroke([p0, p0 + dv * Ln * .5, p0 + dv * Ln], 0.8 * heavy * (1.1 - .4 * f), "flick", .95)
            # one firm arc on the lit brow's middle, a broken lighter one on the shadow brow (I1)
            pen.stroke(sub(c, .08, .92), (1.4 if lit else .9) * heavy, "swell", .85)

    def nose(self):
        pen, sc, rng, L = self.pen, self.s, self.rng, self.L
        N = L.nose
        sh = self.sh
        tip, base = np.asarray(N["tip"], float), np.asarray(N["base"], float)
        wings = {self.side_x["L"]: np.asarray(N["wing_L"], float), self.side_x["R"]: np.asarray(N["wing_R"], float)}
        wing_s, wing_l = wings[sh], wings[-sh]
        nw = abs(wings[1][0] - wings[-1][0]) / 2 + 1e-3
        u = self.u
        root = np.asarray(L.pt.get("nose_root", L.nose["bridge"][0]), float)
        # F3: the shadow side of the nose, from the lower half of the bridge to the wing (no bridge line). In a turned
        # head whose far side is the shadow side, the nose's own side plane shows: a slightly wider patch.
        far_shadow = (L.yaw * sh > 5)
        wd = nw * (0.55 + 0.35 * far_shadow)
        side_line = bez([root + (tip - root) * 0.35 + [sh * wd * .35, 0], root + (tip - root) * 0.6 + [sh * wd * .55, 0],
                         wing_s + [-sh * nw * .1, -u(.05)], wing_s + [-sh * nw * .05, -u(.012)]])
        n_ = 3 + int(2 * far_shadow) + int(self.old * 2)
        hatch_family(pen, side_line, n_, sh * 1.6 * sc * (1 if side_line[-1, 1] > side_line[0, 1] else -1) * -1, .75, .45,
                     (.25, 0), (.55, .1), "rflick", alpha=.8, rng=rng)
        # the wing: a curved stroke round the wing, firm on the shadow side, a light comma on the lit side
        wc = bez([tip + [sh * nw * .25, u(.012)], wing_s + [sh * nw * .05, u(.022)], wing_s + [sh * nw * .3, -u(.002)],
                  wing_s + [sh * nw * .1, -u(.03)]])
        pen.stroke(wc, 1.3, "swell", .95)
        hatch_family(pen, wc, 3, -1.3 * sc * sh, .8, .5, (0, 0), (.2, .3), "swell", rng=rng)
        wl = bez([tip + [-sh * nw * .3, u(.014)], wing_l + [-sh * nw * .0, u(.02)], wing_l + [-sh * nw * .25, u(.0)],
                  wing_l + [-sh * nw * .1, -u(.02)]])
        pen.stroke(sub(wl, .3, .85), .8, "swell", .7)
        # nostrils: dark spots inside the tone (O3), the shadow-side one larger
        nos = {self.side_x["L"]: N.get("nos_L"), self.side_x["R"]: N.get("nos_R")}
        for xs_, k in ((sh, 1.0), (-sh, .75)):
            p = nos[xs_]
            if p is None:
                p = base + [xs_ * nw * .42, -u(.004)]
            p = np.asarray(p, float)
            rw, rh = nw * .30 * k, u(.010) * k
            tilt = -xs_ * 0.35
            pts = [p + [math.cos(a) * rw, math.sin(a) * rh + math.cos(a) * rw * tilt] for a in np.linspace(0, 2 * math.pi, 9)[:-1]]
            pen.fill(pts, (0.95 if k == 1 else .6) * self.acc)
        ns = np.asarray(nos[sh] if nos[sh] is not None else base + [sh * nw * .42, 0], float)
        hatch_family(pen, bez([ns + [-sh * nw * .5, u(.018)], ns + [0, u(.024)], ns + [sh * nw * .5, u(.016)], ns + [sh * nw * .7, -u(.004)]]),
                     3, 1.4 * sc, .55, .4, (0, 0), (.2, .2), "swell", alpha=.7, rng=rng)
        # the under-plane of the tip: a short band; the cast shadow of the nose on the lip, away from the light
        under = [tip + [-nw * .55, u(.018)], tip + [nw * .55, u(.018)], base + [nw * .45, u(.012)], base + [-nw * .45, u(.012)]]
        patch(pen, under, 4 * sh, 1.9 * sc, .55, .55, kind="swell", rng=rng)
        cast = [base + [sh * nw * .15, u(.018)], base + [sh * nw * 1.2, u(.005)], base + [sh * nw * 1.3, u(.045)],
                base + [sh * nw * .1, u(.05)]]
        patch(pen, cast, 70 * sh, 2.1 * sc, .55, .5, kind="flick", rng=rng)

    def mouth(self):
        pen, sc, rng, L = self.pen, self.s, self.rng, self.L
        M = L.mouth
        sh = self.sh
        line = np.asarray(M["line"], float)
        if line[0, 0] > line[-1, 0]:
            line = line[::-1]
        if len(line) < 6:
            # a sparse mouth line: the slit as a pen line with a small dip under the lip's tubercle and corners that
            # turn a little (F2), shortened so the corners fade into the cheeks
            a, b = line[0], line[-1]
            m_ = line[len(line) // 2]
            d = np.linalg.norm(b - a)
            dip = d * 0.03
            line = np.array([a + (b - a) * .04, a + (b - a) * .3 + [0, -dip * .2], m_ + [0, dip], a + (b - a) * .7 + [0, -dip * .2],
                             b - (b - a) * .04])
        slit = spline(line, step=1.0)
        upper = np.asarray(M["upper"], float)
        lower = np.asarray(M["lower"], float)
        top = np.asarray(M.get("top", upper[:, 1].argmin() and upper[upper[:, 1].argmin()]), float)
        bot = np.asarray(M.get("bot", lower[lower[:, 1].argmax()]), float)
        ul = max(2.0, float(np.linalg.norm(top - M.get("c", slit[len(slit) // 2]))))
        lw = slit[-1, 0] - slit[0, 0]
        # F2: the upper lip in shadow: strokes across the lip that fan with its curve, denser on the shadow side
        if self.acc == 1 and knob("inkhatch"):
            m = int(lw / (1.9 * sc)) + 3
            up_mask = poly_mask(upper, self.W, self.H)
            for k in range(m):
                f = k / (m - 1)
                q = slit[int(f * (len(slit) - 1))]
                g = 2 * f - 1
                lit = (g * self.ls > 0.15)
                if rng.random() < (.6 if lit else .15):
                    continue
                lean = -g * 0.4 * ul
                a = q + [0, .5]
                b = q + [lean, -ul * 1.6 * rng.uniform(.55, 1.0)]
                al = (.85 if not lit else .55) * (1 - .35 * self.sex)
                pen.stroke([a, (a + b) / 2, b], (1.0 if not lit else .7) * (1.15 - .4 * self.sex), "flick", al, clip=up_mask)
        else:
            pen.stroke(sub(spline(upper[len(line):], step=1.0), .1, .9), .9, "even", .8)
        # the slit: the darkest line, heaviest at the corners; small dark corner spots inside the lip tone
        pen.stroke(slit, 2.2 * self.acc * (1 + .15 * M.get("smile", 0)), "ends")
        for end, xs_ in ((slit[0], -1), (slit[-1], 1)):
            pen.stroke([end, end + [xs_ * 2.0 * sc, -.6 * sc * (1 + 2 * M.get("smile", 0))]], 2.0 * self.acc, "flick", .9)
        # the lower lip: no outline (O1); a few strokes on its lower half on the shadow side; the shadow under it
        if knob("inkhatch"):
            lo_mask = poly_mask(lower, self.W, self.H)
            for k in range(int(5 + 3 * (1 - self.sex))):
                f = rng.uniform(0.05, .6)
                x = (slit[0, 0] + slit[-1, 0]) / 2 + sh * f * lw * .45
                y = bot[1] - ul * rng.uniform(.15, .55)
                pen.stroke([(x - lw * .1, y), (x, y + ul * .12), (x + lw * .1, y)], .6, "swell", .55, clip=lo_mask)
        ush = bez([bot + [-lw * .28, ul * .35], bot + [-lw * .1, ul * .75], bot + [lw * .1, ul * .75], bot + [lw * .28, ul * .35]])
        if sh > 0:
            ush = ush[::-1]
        pen.stroke(sub(ush, .15, 1.0), .8, "flick", .7)
        hatch_family(pen, ush, 3, 1.5 * sc * -sh, .6, .45, (0, 0), (.2, .3), "flick", alpha=.6, rng=rng)

    def ears(self):
        pen, sc = self.pen, self.s
        for s in ("L", "R"):
            e = self.L.ears[s]
            if not e.get("visible", True):
                continue
            o = self.side_x[s]
            ol = np.asarray(e["outline"], float)
            c = np.asarray(e["c"], float)
            # the helix: the outline's outer half; the inner C; under hair it is papered later
            far = ol[:, 0] * o
            k = np.argsort(ol[:, 1])
            out_pts = ol[(far >= np.median(far))]
            out_pts = out_pts[np.argsort(out_pts[:, 1])]
            if len(out_pts) < 3:
                continue
            shade = (o == self.sh)
            pen.stroke(spline(out_pts, step=1.0), 1.2 if shade else .75, "soft", 1.0 if shade else .7)
            hgt = out_pts[-1, 1] - out_pts[0, 1]
            wd = abs(out_pts[:, 0] - c[0]).max()
            inner = bez([c + [o * wd * .15, -hgt * .3], c + [o * wd * .7, -hgt * .3], c + [o * wd * .65, hgt * .12],
                         c + [o * wd * .25, hgt * .08]])
            pen.stroke(inner, .75, "swell", .8)
            if shade:
                hatch_family(pen, spline(out_pts, step=1.0), 3, -o * 1.6 * sc, .6, .45, (0.1, 0.1), (.3, .3), "flick",
                             alpha=.8, rng=self.rng)

    # ---------------------------------------------------------------- 2 form hatching on the shadow side (H1-H3)
    def face_tone(self):
        """the face's value plan (C1, O2): 0 paper .. 1 dark, in face-frame terms (u across from the midline, y down).
        The shadow side turns dark toward its contour (widest at the cheek and jaw, H2); the socket under the brow and
        beside the nose; under the cheekbone (adults; more for men and the old); the side of the mouth barrel; the
        chin's under-plane; the hair's cast shadow under the hairline. The lit side stays paper (I4)."""
        L, H, W, u = self.L, self.H, self.W, self.u
        sh = self.sh
        ys = np.arange(H) + .5
        o = lambda c: np.argsort(c[:, 1])
        lx = np.interp(ys, self.left[o(self.left), 1], self.left[o(self.left), 0])
        rx = np.interp(ys, self.right[o(self.right), 1], self.right[o(self.right), 0])
        m = np.asarray(L.midline, float)
        mx = np.interp(ys, m[o(m), 1], m[o(m), 0])
        X = self.xx
        uu = np.where(X >= mx[:, None], (X - mx[:, None]) / np.maximum(1, rx - mx)[:, None],
                      (X - mx[:, None]) / np.maximum(1, mx - lx)[:, None])
        us = uu * sh                                         # +1 at the shadow contour, -1 at the lit one
        ytop = float(L.face[:, 1].min())
        ychin = float(L.pt["chin"][1])
        yn = (self.yy - ytop) / max(1.0, ychin - ytop)
        g = lambda x, c, w: np.exp(-((x - c) / w) ** 2)
        # the turning side: a ramp from ~0.35 of the half width to the contour; strongest at the cheek / jaw
        vert = 0.55 + 0.45 * np.clip((yn - 0.35) / 0.35, 0, 1) - 0.25 * np.clip((yn - 0.93) / 0.07, 0, 1)
        # the band is measured from the shadow contour in head units too (<= ~0.2 H): a turned head whose broad
        # near side is in shadow keeps a lit core instead of being scribbled over
        cx_s = rx if sh > 0 else lx
        dist = (cx_s[:, None] - X) * sh
        # a turned head's far side is foreshortened: its shadow band is narrower on the page (and stops short of the eye)
        bw = 0.26 if L.yaw * sh <= 8 else 0.26 - 0.1 * min(1.0, abs(L.yaw) / 35)
        band = np.clip(1 - dist / u(bw), 0, 1) ** 1.1
        t = np.clip((us - 0.08) / 0.84, 0, 1) ** 0.8 * band * 0.9 * vert
        # darker skin: the whole face a middle value (C1), a light even tone the hatching carries everywhere but the
        # lit planes (forehead, cheekbone, nose ridge stay lighter)
        skin = float(getattr(L.person, "skin", 0.2) or 0.0)
        if skin > 0.6:
            t += (skin - 0.6) * 0.8 * np.clip((us + 0.35) / 0.6, 0, 1)
        ey = float(L.pt["eye_L"][1]); by = float(L.brows["L"][:, 1].mean())
        nb = float(L.pt["nose_base"][1]); my = float(L.mouth["c"][1]) if "c" in L.mouth else float(L.pt["mouth_c"][1])
        # sockets: between the brow and the eye beside the nose (both sides, the shadow side darker)
        for s_ in ("L", "R"):
            e = L.eyes[s_]
            inner = np.asarray(e["inner"], float)
            k = 0.42 if self.side_x[s_] == sh else 0.18
            t += k * g(X, inner[0] - self.side_x[s_] * e["w"] * .25, e["w"] * .35) * g(self.yy, (inner[1] + by) / 2, (inner[1] - by) * .55 + 1)
        # under the cheekbone: a soft band from the cheekbone toward the mouth corner, shadow side (adults)
        cb = L.pt.get("cheekbone_" + self.sname(sh))
        if cb is not None:
            k = (0.10 + 0.22 * self.sex + 0.22 * self.old) * (1 - self.child)
            yb = np.clip((self.yy - cb[1]) / max(1, my - cb[1]), 0, 1)
            band = g(us, 0.62 - 0.12 * yb, 0.14) * (self.yy > cb[1] + u(.03)) * (self.yy < my + u(.02))
            t += k * band
        # the mouth barrel turning on the shadow side; the under-lip hollow; the chin's under-plane
        t += 0.22 * g(us, 0.45, 0.15) * g(self.yy, my, u(.05))
        t += 0.30 * g(self.yy, ychin - u(0.015), u(0.022)) * (np.abs(uu) < 0.7)
        # the hair's cast shadow under the hairline on the shadow side, and the forehead's turning plane
        hl = self.hair.hairline
        if hl is not None and len(hl) > 2:
            h = np.asarray(hl, float)
            hy = np.interp(X, h[np.argsort(h[:, 0]), 0], h[np.argsort(h[:, 0]), 1], left=np.nan, right=np.nan)
            hy = np.where(np.isnan(hy), float(L.pt.get("hairline", [0, ytop])[1]), hy)
            t += (0.30 + 0.25 * self.hair.value) * np.clip(us + .4, 0, 1) * g(self.yy - hy, u(.025), u(.035)) * (self.yy > hy)
        # break the band's edge (never a ruled wedge, H3): low-frequency noise, and the cheekbone plane catches a
        # little light even on the shadow side
        t += (value_noise(H, W, max(6, int(u(.06))), self.rng) - .5) * 0.22 * (t > 0.05)
        if cb is not None:
            t -= 0.18 * g(X, cb[0], u(.06)) * g(self.yy, cb[1], u(.04))
        # lines never run through the eye openings or the mouth slit: the accents sit inside the tone (O3), the tone
        # breaks round them
        for s_ in ("L", "R"):
            e = L.eyes[s_]
            c = np.asarray(e["c"], float)
            t *= 1 - 0.95 * g(X, c[0], e["w"] * .62) * g(self.yy, c[1], e["h"] * 1.0 + 1)
        mc = np.asarray(L.mouth.get("c", L.pt["mouth_c"]), float)
        t *= 1 - 0.8 * g(X, mc[0], float(L.mouth["w"]) * .45) * g(self.yy, mc[1], u(.012))
        t *= self.face_m
        return np.clip(t, 0, 1).astype(np.float32)

    def face_tone_hatch(self, con, inward, cross=True):
        """draw the face tone with form-following lines (H1): offsets of the shadow-side contour across the face, each
        kept only where the tone is dark enough; light tone keeps every 2nd / 3rd line (density from value), the
        weight follows the tone, the ends lift where the tone fades (H2, H3); the darkest ~5% gets a crossing layer"""
        pen, sc, rng = self.pen, self.s, self.rng
        if not knob("inkhatch"):
            return
        tone = getattr(self, "tone", None)
        if tone is None:
            tone = self.face_tone()
            self.tone = tone
        c = resample(con, 1.0)
        step = 2.35 * sc
        width = float(np.ptp(self.L.face[:, 0]))
        n = int(width * 0.62 / step)
        off = 0.0
        for k in range(n):
            off += step * (1 + rng.normal(0, .15))
            bow = rng.normal(0, 1) * step * .6
            line = offset_curve(c, inward * off + bow * np.sin(np.linspace(0, np.pi, len(c))))
            ix = np.clip(line[:, 0].astype(int), 0, self.W - 1)
            iy = np.clip(line[:, 1].astype(int), 0, self.H - 1)
            tv = tone[iy, ix]
            need = 0.14 if k % 3 == 0 else (0.26 if k % 3 == 1 else 0.40)    # density from value
            keep = tv > need + rng.normal(0, .025)
            if keep.sum() < 4:
                continue
            idx = np.nonzero(keep)[0]
            for run in np.split(idx, np.nonzero(np.diff(idx) > 2)[0] + 1):
                if len(run) < 5:
                    continue
                i0 = run[0] + int(rng.uniform(0, .12) * len(run))
                i1 = run[-1] - int(rng.uniform(0, .12) * len(run))
                if i1 - i0 < 4:
                    continue
                seg = line[i0:i1 + 1]
                wv = 0.35 + 0.85 * tv[i0:i1 + 1]
                pen.stroke(seg, wv, "swell", 0.9, clip=self.face_m)
        # the darkest ~5%: a second layer crossing at ~60 deg (separated by a large angle: no moire, research16 #7)
        if not cross:
            return
        dark = tone > np.quantile(tone[self.face_m], 0.95) if self.face_m.any() else tone > 1
        dark &= tone > 0.8
        if dark.sum() > 20:
            ys, xs = np.nonzero(dark)
            t = tangents(c)
            ang = math.degrees(math.atan2(t[len(t) // 2, 1], t[len(t) // 2, 0])) + 65 * inward
            poly = np.array([[xs.min(), ys.min()], [xs.max(), ys.min()], [xs.max(), ys.max()], [xs.min(), ys.max()]], float)
            patch(pen, poly, ang, 3.0 * sc, .45, .45, kind="swell", rng=rng, trim=.35, clip=dark)

    def face_hatching(self):
        pen, sc, L, rng, ff, u = self.pen, self.s, self.L, self.rng, self.ff, self.u
        sh = self.sh
        pt = L.pt
        con = self.left if sh < 0 else self.right
        lit = self.right if sh < 0 else self.left
        ytop = float(L.face[:, 1].min())
        ychin = float(pt["chin"][1])
        Y = lambda f: ytop + (ychin - ytop) * f
        hair_y = float(pt.get("hairline", [0, Y(.1)])[1])
        # the shadow-side contour from below the hairline to the chin (the hair covers the rest later)
        c = resample(con[(con[:, 1] > hair_y + u(0.04)) & (con[:, 1] < ychin - u(0.005))], 1.0)
        if len(c) < 10:
            return
        t = tangents(c)
        nrm = np.stack([t[:, 1], -t[:, 0]], 1)
        inward = float(np.sign(np.mean(nrm[:, 0]) * -sh)) or 1.0
        # H1-H3 from a VALUE PLAN of the face (C1): a tone field drawn with lines parallel to the shadow contour
        base, inw = c, inward
        sn = self.sname(sh)
        jaw = getattr(L, "jaw", None)
        if isinstance(jaw, dict) and sn in jaw and L.yaw * sh < -8:
            # the shadow side is the NEAR side of a turned head: its outer contour is the skull, not the cheek; the
            # cheek lines run parallel to the jaw instead (H1, the Gibson cheek), offset up into the face
            j = resample(np.asarray(jaw[sn], float), 1.0)
            if len(j) > 10:
                j = j if j[0, 1] < j[-1, 1] else j[::-1]
                tj = tangents(j)
                up = float(np.sign(np.mean(np.stack([tj[:, 1], -tj[:, 0]], 1)[:, 1]))) or 1.0
                base, inw = j, -up
        self.face_tone_hatch(base, inw)
        if base is not c:
            # the upper cheek / temple of the near shadow side: the contour family above the jaw lines
            self.face_tone_hatch(c[c[:, 1] < float(np.mean(base[:, 1]))], inward, cross=False)
        # the contour itself: the shadow-side line, firm, in two or three pen lifts (I1)
        a = 0.0
        cc = resample(con[(con[:, 1] > hair_y) & (con[:, 1] <= ychin + 1)], 1.0)
        while a < .98 and len(cc) > 4:
            b = min(1.0, a + rng.uniform(.3, .55))
            pen.stroke(sub(cc, a, b), 1.45 + .35 * self.sex, "soft")
            a = b + rng.uniform(.0, .025)
        # the lit contour: omitted (I1, O1) - a broken light touch at the jaw / chin turn only, 0.3-0.5 weight
        if not knob("inkomit"):
            pen.stroke(spline(L.face, closed=True), 2.0, "even")
        else:
            lc = resample(lit[(lit[:, 1] > Y(.74)) & (lit[:, 1] < Y(.97))], 1.0)
            if len(lc) > 8:
                a = rng.uniform(.25, .45)
                pen.stroke(sub(lc, a, a + rng.uniform(.25, .4)), .55, "swell", .75)
        # the age marks, all as hatched transitions, firm on the shadow side (crow's feet, folds, forehead lines)
        if self.age > 38:
            k = float(np.clip((self.age - 38) / 30, 0, 1))
            for xs_ in (-1, 1):
                shd = xs_ == sh
                sn = self.sname(xs_)
                w_ = np.asarray(L.nose["wing_" + sn], float)
                mc = np.asarray(L.pt["mouth_" + sn], float)
                fold = bez([w_ + [xs_ * u(.022), -u(.005)], w_ + [xs_ * u(.05), u(.05)], mc + [xs_ * u(.035), -u(.02)],
                            mc + [xs_ * u(.025), u(.03)]])
                pen.stroke(fold, (1.0 if shd else .55) * (.6 + .5 * k), "swell", .85 if shd else .5)
                if shd:
                    hatch_family(pen, fold, int(2 + 3 * k), xs_ * 1.5 * sc, .55, .4, (0, 0), (.2, .3), "flick", alpha=.65, rng=rng)
                e = L.eyes[sn]
                oc = np.asarray(e["outer"], float)
                for j in range(int(2 + 3 * k)):
                    a = math.radians(-28 + 22 * j)
                    q = oc + [xs_ * u(.012), 0]
                    pen.stroke([q, q + [xs_ * math.cos(a) * u(.035), math.sin(a) * u(.035)]], .5, "swell", .5 + .3 * shd)
            by = float(min(L.brows["L"][:, 1].min(), L.brows["R"][:, 1].min()))
            for j in range(int(1 + 2.5 * k)):
                y = by - u(0.04 + 0.032 * j)
                if y < hair_y + u(.02):
                    break
                fl = resample(np.array([ff(x, y - u(.012) * math.cos(x * 2.2)) for x in np.linspace(-.6, .6, 9)]))
                a0 = rng.uniform(0, .25)
                while a0 < .85:
                    a1 = a0 + rng.uniform(.15, .35)
                    pen.stroke(sub(fl, a0, min(1, a1)), .45, "swell", .45 + .15 * k)
                    a0 = a1 + rng.uniform(.04, .15)
        # the hair's cast shadow on the forehead: a band under the hairline on the shadow side
        hl = self.hair.hairline
        if hl is not None and len(hl) > 3:
            c2 = resample(hl, 1.0)
            keep = (c2[:, 0] - self.ff(0, c2[:, 1].mean())[0]) * sh > -u(.06)
            c2 = c2[keep]
            if len(c2) > 5:
                c2 = c2 if c2[0, 0] < c2[-1, 0] else c2[::-1]
                t2 = tangents(c2)
                dn = float(np.sign(np.mean(t2[:, 1] * 0 + np.stack([t2[:, 1], -t2[:, 0]], 1)[:, 1]))) or 1.0
                hatch_family(pen, c2, 3 + int(3 * self.hair.value), dn * 2.3 * sc, .6, .42, (0.0, 0), (.25, .35), "flick",
                             alpha=.7, clip=self.face_m & ~self.hair.front_m, rng=rng)

    # ---------------------------------------------------------------- neck, shoulders, clothes (O1: the bottom fades)
    def neck_and_body(self):
        pen, sc, L, rng, u = self.pen, self.s, self.L, self.rng, self.u
        sh = self.sh
        neck = np.asarray(L.neck, float)
        ncx = neck[:, 0].mean()
        ln = neck[neck[:, 0] < ncx]
        rn = neck[neck[:, 0] >= ncx]
        ln, rn = ln[np.argsort(ln[:, 1])], rn[np.argsort(rn[:, 1])]
        ns, nlit = (ln, rn) if sh < 0 else (rn, ln)
        clip = ~self.face_m & ~self.hair.front_m
        ychin = float(L.pt["chin"][1])
        ybase = float(neck[:, 1].max())
        fade = lambda y: float(np.clip(1 - (y - ychin) / (ybase - ychin + 1e-3), 0, 1))
        # the shadow-side neck edge: a firm line that fades out toward the base (O1); the lit edge a short touch
        cs = resample(ns, 1.0)
        cs = cs[cs[:, 1] < ychin + (ybase - ychin) * .8]
        if len(cs) > 4:
            pen.stroke(cs, 1.3, "flick", clip=clip)
        cl = resample(nlit, 1.0)
        cl = cl[cl[:, 1] < ychin + (ybase - ychin) * .3]
        if len(cl) > 4:
            pen.stroke(cl, .55, "flick", .7, clip=clip)
        # the jaw's cast shadow on the neck: lines parallel to the jaw, under it (H1)
        con = self.left if sh < 0 else self.right
        lit = self.right if sh < 0 else self.left
        jy = ychin - u(.2)
        litpart = lit[lit[:, 1] > jy][::-1]
        jaw = np.vstack([con[con[:, 1] > jy], litpart[:max(2, len(litpart) // 3)]])
        jaw = resample(jaw, 1.0)
        if len(jaw) > 8:
            t = tangents(jaw)
            dn = float(np.sign(np.mean(np.stack([t[:, 1], -t[:, 0]], 1)[:, 1]))) or 1.0
            hatch_family(pen, jaw, int(7 + 3 * self.sex), dn * 2.3 * sc, .95, .5, (0.0, 0.3), (.15, .6), "flick",
                         clip=self.neck_m & clip, rng=rng)
        # neck rings: sagging with the cylinder, firm at the shadow edge, lifting off toward the light, fewer and paler
        # downward; nothing in the lowest ~0.2 H (O1)
        if knob("inkhatch"):
            y = ychin + u(.06)
            y1 = ychin + (ybase - ychin) * .6
            while y < y1:
                f = (y - ychin) / (y1 - ychin)
                xa = x_at(ns, y)
                xb = x_at(nlit, y)
                span = xb - xa
                xe = xa + span * (0.6 - 0.35 * f) * rng.uniform(.8, 1.15)
                mid = (xa + xe) / 2
                pen.stroke(bez([(xa, y), (mid - span * .08, y + u(.012)), (mid + span * .08, y + u(.012)), (xe, y + rng.normal(0, sc))]),
                           .9 - .45 * f, "flick", .95 - .5 * f, clip=clip & self.neck_m)
                y += 2.7 * sc * rng.uniform(.85, 1.2) * (1 + 1.2 * f)
        # shoulders: one line each, the shadow side firm, the lit side faint and broken; lifting off downward (O1)
        tor = np.asarray(L.torso, float)
        pit = np.asarray(L.pt.get("pit", [ncx, ybase]), float)
        topline = tor[tor[:, 1] < self.H - 1]
        for xs_ in (-1, 1):
            sd = topline[(topline[:, 0] - pit[0]) * xs_ > 0]
            if len(sd) < 2:
                continue
            sd = sd[np.argsort(np.abs(sd[:, 0] - pit[0]))]
            c = spline(sd, step=1.5)
            shd = xs_ == sh
            yl = c[:, 1]
            al = np.clip(1 - (yl - yl.min()) / (self.H - yl.min() + 1e-3) * 1.3, 0, 1)
            cut = int(len(c) * (0.85 if shd else 0.55))
            pen.stroke(c[:cut], 1.35 if shd else .55, "flick", 1.0 if shd else .6, clip=clip)
            if shd:
                # the shadow side of the torso / sleeve: a family along the shoulder, fading downward
                cc = c[int(len(c) * .25):]
                t = tangents(cc)
                inw = float(np.sign(np.mean(np.stack([t[:, 1], -t[:, 0]], 1)[:, 0]) * -xs_)) or 1.0
                hatch_family(pen, cc, 7, inw * 2.5 * sc, .75, .4, (0, .35), (.3, .6), "flick", clip=clip & self.torso_m, rng=rng)
        nl_ = np.asarray(L.neckline, float)
        pen.stroke(spline(nl_, step=1.0), .9, "swell", .85, clip=clip)
        # the pocket where the neck meets the collar on the shadow side: the darkest few strokes, crossed
        side_pts = nl_[(nl_[:, 0] - pit[0]) * sh > 0]
        if len(side_pts) >= 2:
            pk = side_pts[np.argsort(np.abs(side_pts[:, 0] - pit[0]))]
            hatch_family(pen, spline(pk, step=1.0), 4, -2.0 * sc, .65, .45, (0, 0), (.2, .3), "flick",
                         clip=self.neck_m & clip, rng=rng)

    # ---------------------------------------------------------------- 3 hair (R1-R3)
    def hair_strokes(self):
        pen, sc, L, rng, hr = self.pen, self.s, self.L, self.rng, self.hair
        Hh = self.Hh
        allm = hr.front_m | hr.back_m
        if not knob("inkflow"):
            for p in hr.outlines:
                pen.stroke(spline(p, closed=True), 1.6, "even")
            return
        ins = _sample(allm, *_grid(self.W, self.H, hr.step))
        if hr.style == "curly":
            self.curls(hr.val, ins, hr.step)
        else:
            self.streamlines(hr.theta, hr.val, ins, hr.step)
        # R3: break the silhouette - a long broken wavy outer line (firm on the shadow side), and wisps
        out = resample(hr.outline, 1.0)
        n = len(out)
        i = 0
        while i < n - 5:
            seg = int(rng.uniform(30, 90) * sc)
            j = min(n - 1, i + seg)
            piece = out[i:j]
            shd = (piece[:, 0].mean() - self.ff(0, piece[:, 1].mean())[0]) * self.sh > 0
            inface = self.face_m[np.clip(piece[:, 1].astype(int), 0, self.H - 1), np.clip(piece[:, 0].astype(int), 0, self.W - 1)].mean()
            if (shd or rng.random() < .25) and len(piece) > 4 and inface < .3:
                wob = offset_curve(piece, rng.normal(0, 1.4 * sc) + 1.4 * sc * np.sin(np.linspace(0, rng.uniform(2, 6), len(piece))))
                pen.stroke(wob, (1.5 if shd else .65) * (0.5 + hr.value), "swell", .9)
            i = j + int(rng.uniform(8, 30) * sc)
        # wisps: start inside the mass and run past the edge (5-8 per area, H2-5)
        nw = int(9 + 7 * (hr.style in ("long", "curly", "bob")))
        cen = np.asarray(L.pt.get("head_c", [self.W / 2, self.H / 2]), float)
        for k in range(nw * 3):
            if nw <= 0:
                break
            p = out[int(rng.uniform(0, n))]
            if self.face_m[int(np.clip(p[1], 0, self.H - 1)), int(np.clip(p[0], 0, self.W - 1))]:
                continue
            o = p - cen
            o = o / (np.linalg.norm(o) + 1e-6)
            tdir = np.array([-o[1], o[0]]) * (1 if rng.random() < .5 else -1)
            Lw = Hh * rng.uniform(.05, .14)
            q0 = p - o * Lw * .3
            P4 = [q0, q0 + tdir * Lw * .3 + o * Lw * .25, q0 + tdir * Lw * .6 + o * Lw * .45, q0 + tdir * Lw * .9 + o * Lw * .3]
            pen.stroke(bez(P4), .75, "swell", .85)
            nw -= 1

    def streamlines(self, theta, val, inside, st):
        pen, sc, rng = self.pen, self.s, self.rng
        H, W = self.H, self.W
        gh, gw = theta.shape
        occ = np.zeros((H // 3 + 2, W // 3 + 2), np.int32)
        sp = 6
        seeds = [(x + rng.uniform(0, sp), y + rng.uniform(0, sp)) for y in range(0, H, sp) for x in range(0, W, sp)]
        rng.shuffle(seeds)
        sid = 0
        cos_t, sin_t = np.cos(theta), np.sin(theta)
        stepl = 2.0 * max(.7, sc)
        allm = self.hair.front_m | self.hair.back_m
        # light hair (blond, grey, white) still reads as hair: its strokes stop at a lower value (thin, sparse lines)
        stop = min(.11, 0.45 * (0.15 + 0.36 * self.hair.value))
        for sx, sy in seeds:
            i, j = int(sy // st), int(sx // st)
            if not (0 <= i < gh and 0 <= j < gw) or not inside[i, j]:
                continue
            v0 = val[i, j]
            if v0 < stop + .03 or rng.random() > .25 + .75 * v0:
                continue
            # density from value (R2): light areas keep the hairs apart (up to ~4 cells), dark ones pack them
            rr = int(round(3.2 * (1 - min(1.0, v0 * 1.4)) ** 1.5))
            oi0, oj0 = int(sy // 3), int(sx // 3)
            if occ[max(0, oi0 - rr):oi0 + rr + 1, max(0, oj0 - rr):oj0 + rr + 1].any():
                continue
            sid += 1
            Lmax = rng.uniform(50, 170) * sc * (1.7 if self.hair.style == "long" else 1.0)   # R1: 50-170 px at H 410
            pts_all = []
            for sgn in (1, -1):
                p = np.array([sx, sy], float)
                prev = None
                pts = []
                n = 0
                while n * stepl < Lmax / 2:
                    i, j = int(p[1] // st), int(p[0] // st)
                    if not (0 <= i < gh and 0 <= j < gw) or not inside[i, j] or val[i, j] < stop:
                        break
                    d = np.array([cos_t[i, j], sin_t[i, j]]) * sgn
                    if prev is not None and d @ prev < 0:
                        d = -d
                    oi, oj = int(p[1] // 3), int(p[0] // 3)
                    if n > 2 and occ[oi, oj] not in (0, sid):
                        break
                    pts.append((p.copy(), val[i, j]))
                    prev = d
                    p = p + d * stepl
                    n += 1
                pts_all = pts[::-1] + pts_all if sgn == -1 else pts
            if len(pts_all) < 5:
                continue
            P = np.array([a for a, _ in pts_all])
            V = np.array([v for _, v in pts_all])
            for a in P:
                occ[int(a[1] // 3), int(a[0] // 3)] = sid
            wv = (0.45 + 3.9 * V ** 1.5) * rng.uniform(.8, 1.15)     # R2: dark = thick, blacks come from density
            pen.stroke(P, wv, "swell", 1.0, clip=allm)

    def curls(self, val, inside, st):
        """curly hair (H2-23): C/S arcs, dark inside each coil, density and weight from the value field"""
        pen, sc, rng, Hh = self.pen, self.s, self.rng, self.Hh
        gh, gw = val.shape
        sp = max(4, int(Hh * 0.02))
        allm = self.hair.front_m | self.hair.back_m
        for y in range(0, self.H, sp):
            for x in range(0, self.W, sp):
                px, py = x + rng.uniform(0, sp), y + rng.uniform(0, sp)
                i, j = int(py // st), int(px // st)
                if not (0 <= i < gh and 0 <= j < gw) or not inside[i, j]:
                    continue
                v = val[i, j]
                if v < .12 or rng.random() > .2 + .8 * v:
                    continue
                R = Hh * rng.uniform(.016, .032)
                a0 = rng.uniform(0, 2 * np.pi)
                span = rng.uniform(2.2, 4.4)
                aa = np.linspace(a0, a0 + span, 16)
                rr = R * (1 - .35 * (aa - a0) / span)
                c = np.stack([px + np.cos(aa) * rr, py + np.sin(aa) * rr * .8], 1)
                pen.stroke(c, (0.45 + 3.0 * v ** 1.4), "swell", 1.0, clip=allm)

    # ---------------------------------------------------------------- the whole portrait in the artist's order
    def draw(self, hair):
        self.hair = hair
        # 1 features (accents)
        for s in ("L", "R"):
            self.eye(s)
        self.brows()
        self.nose()
        self.mouth()
        if getattr(self.L, "fx", None) is not None:      # wave 20 faces lane hook (fx_face, default OFF)
            from .face_draw import ink_extras
            ink_extras(self)
        # 2 form hatching on the shadow side
        self.face_hatching()
        # neck / shoulders / ears
        self.neck_and_body()
        self.ears()
        # 3 hair on top; the lines it covers are papered out first (C9: later layers hide lines)
        self.pen.erase(hair.front_m | hair.back_m)
        self.hair_strokes()
        if knob("inkbeard"):
            self.beard()
            self.glasses()
        return self.finish()

    def beard(self):
        """kit2 (CLAIMed on the board 15:20): the kit layout's beard (L.beard) as short tapered flicks that run down and
        out from the moustache and along the jaw (R1 flow, R2 density from value: dark beards dense, white beards a
        few light flicks + the shadow-side edge), the mouth left open (F2 keeps its slit). knob inkbeard"""
        L, pen, rng, Hh = self.L, self.pen, self.rng, self.Hh
        b = getattr(L, "beard", None)
        if b is None:
            return
        m = poly_mask(np.asarray(b["outline"], float), self.W, self.H)
        mo = L.mouth
        mc = np.asarray(mo["c"], float)
        mw = float(mo["w"])
        hole = ((self.xx - mc[0]) / (0.62 * mw + 0.02 * Hh)) ** 2 + ((self.yy - mc[1]) / (0.035 * Hh)) ** 2 < 1
        m &= ~hole
        if not m.any():
            return
        pen.erase(m, keep=0.35)
        col = getattr(L.person, "beard_color", None) or getattr(L.person, "hair_color", None) or \
            ("grey" if L.person.age > 55 else "dark")
        val = HAIR_VALUE.get(col, .45)
        cx = float(np.mean(L.midline[:, 0]))
        up = mc[1] - 0.05 * Hh
        step = Hh * (0.020 if val > .4 else 0.028)
        ys, xs = np.nonzero(m[::max(1, int(step)), ::max(1, int(step))])
        ys = ys * max(1, int(step)) + .5
        xs = xs * max(1, int(step)) + .5
        for x, y in zip(xs, ys):
            x += rng.normal(0, step * .35)
            y += rng.normal(0, step * .35)
            dx = (x - cx) / max(1.0, 0.5 * mw + 0.1 * Hh)
            shade = 0.5 + 0.5 * np.clip((x - cx) * self.sh / (0.3 * Hh), -1, 1)       # the shadow side denser
            if rng.random() > 0.35 + 0.65 * val * (0.6 + 0.6 * shade):
                continue
            if y < up + 0.03 * Hh and abs(x - mc[0]) < 0.6 * mw:                     # moustache: out from the philtrum
                d = np.array([np.sign(dx) * 1.0, 0.55])
            else:                                                                   # beard: down, out along the jaw
                d = np.array([0.45 * np.clip(dx, -1.2, 1.2), 1.0])
            d = d / np.linalg.norm(d)
            ln = Hh * rng.uniform(0.035, 0.065)
            a = np.array([x, y])
            mid = a + d * ln * .5 + np.array([-d[1], d[0]]) * rng.normal(0, .12) * ln
            pen.stroke(np.array([a, mid, a + d * ln]), 0.7 + 1.1 * val, kind="taper", alpha=0.55 + 0.45 * val,
                       clip=m)
        # the beard's lower edge on the shadow side: a broken firm line (I1)
        o = np.asarray(b["outline"], float)
        low = o[o[:, 1] > mc[1] + 0.06 * Hh]
        low = low[(low[:, 0] - cx) * self.sh > -0.05 * Hh]
        if len(low) > 2:
            low = low[np.argsort(low[:, 0])]
            pen.stroke(low, 1.2 + 0.8 * val, kind="swell", alpha=0.7)

    def glasses(self):
        """kit2: the kit layout's glasses (L.glasses lens outlines + bridge + the visible arms), one even form line"""
        L, pen = self.L, self.pen
        g = getattr(L, "glasses", None)
        if g is None:
            return
        for lens in g["lens"].values():
            P = np.asarray(lens, float)
            pen.stroke(np.vstack([P, P[:1]]), 1.8, kind="even", alpha=0.9)
        pen.stroke(np.asarray(g["bridge"], float), 1.8, kind="even", alpha=0.9)
        for s_, a in g["arms"].items():
            if L.ears[s_]["visible"]:
                pen.stroke(np.asarray(a, float), 1.5, kind="even", alpha=0.8)

    def finish(self):
        ink = self.pen.image()
        if self.medium == "pen":
            paper, inkc = np.array([.95, .94, .91]), np.array([.06, .05, .05])
            img = paper - (paper - inkc) * np.clip(ink, 0, 1)[..., None]
        elif self.medium == "pencil":
            dens = 1 - np.exp(-ink * 1.1)
            paper, gr = np.array([.95, .95, .93]), np.array([.22, .22, .24])
            img = paper - (paper - gr) * (np.clip(dens, 0, 1)[..., None] * .92)
            img = img - 0.025 * (self.pen.grain[..., None] - .8)
        else:   # charcoal: toned paper, a smudged value mass under the lines, chalk lifts on the lit side
            dens = 1 - np.exp(-ink * 1.6)
            smudge = blur(dens, max(2, int(self.Hh * 0.012)))
            tone = np.clip(0.35 * smudge + 0.85 * dens, 0, 1)
            paper, ch = np.array([.86, .83, .77]), np.array([.10, .09, .09])
            k = tone[..., None] * (0.75 + 0.25 * np.clip(self.pen.grain[..., None], 0, 1.2))
            img = paper - (paper - ch) * np.clip(k, 0, 1)
            cx = self.ff(0, float(self.L.pt["nose_tip"][1]))[0]
            lit = self.face_m & (((self.xx - cx) * self.ls) > self.Hh * .05)
            chalk = blur(lit.astype(np.float32), int(self.Hh * .03)) * (dens < .1)
            img = img + (np.array([.97, .96, .93]) - img) * (chalk[..., None] * .45)
        return (np.clip(img, 0, 1) * 255).astype(np.uint8)


# =====================================================================================================================
# the hair as the ink style needs it: masks (front: over the face / in front of the shoulders; back: behind the head,
# neck and torso), a flow field (theta), a value field, an outline for the broken silhouette line
class InkHair:
    pass


def _grid(W, H, step):
    ys, xs = np.mgrid[0:H:step, 0:W:step].astype(np.float32) + step / 2
    return xs, ys


def _sample(mask, xs, ys):
    H, W = mask.shape
    return mask[np.clip(ys.astype(int), 0, H - 1), np.clip(xs.astype(int), 0, W - 1)]


def _dist_to(c, X, Y):
    c = resample(c, 3.0)
    d = np.full(X.shape, 1e12, np.float32)
    for q in c:
        d = np.minimum(d, (X - q[0]) ** 2 + (Y - q[1]) ** 2)
    return np.sqrt(d)


def _common_value(ip, hr, xs, ys):
    """the value terms every hair layout shares: base from the colour, the shadow side, the underside, the darkest dark
    beside the face's shadow side (C1)"""
    L, Hh, sh = ip.L, ip.Hh, ip.sh
    # base: the Gibson copy's hair base was 0.30 under troughs 0.5-1.3 and crests -0.9 (copy_b.py hair_fields);
    # colour words move it: black ~0.38, brown ~0.30, blond / grey ~0.19, white ~0.14
    v = np.full(xs.shape, 0.15 + 0.36 * hr.value, np.float32)
    hc = np.asarray(L.pt.get("head_c", [ip.W / 2, ip.H / 2]), float)
    nx = np.clip((xs - hc[0]) / (Hh * 0.5), -1.3, 1.3)
    v += 0.2 * (-nx * ip.ls)
    ytop = float(L.face[:, 1].min())
    Yn = (ys - ytop) / Hh
    v += 0.16 * np.clip((Yn - 0.5) / 0.45, 0, 1)
    con = ip.left if sh < 0 else ip.right
    o = np.argsort(con[:, 1])
    cxr = np.interp(ys, con[o, 1], con[o, 0], left=np.nan, right=np.nan)
    dd = (xs - cxr) * sh
    near = np.where(np.isnan(dd), 0, np.exp(-np.clip(dd, 0, None) / (Hh * 0.08)) * (dd > -Hh * 0.03))
    eye_y = float(L.pt["eye_L"][1])
    v += 0.32 * near * (ys > eye_y - Hh * 0.2)
    return v, nx, Yn


def _shape_value(v, hr):
    """the modulations (light, seams, troughs, crests) scale with the hair's own darkness: light hair keeps the same
    structure in fewer, finer lines instead of vanishing on its lit side; dark hair reaches the blacks (R2)"""
    base = 0.15 + 0.36 * hr.value
    f = min(1.0, base / 0.37)
    return np.clip(base + (v - base) * f, 0, 1).astype(np.float32)


def hair_standin(ip, person, seed=0):
    """the stand-in hair (masks + analytic flow + value) for the stand-in layout"""
    L, W, H = ip.L, ip.W, ip.H
    sm = L._sm
    hm, top, cx, Hh = sm.hm, sm.top, sm.cx, ip.Hh
    rng = np.random.default_rng(seed * 104729 + 7)
    st = person.hair_style if person.hair_style in HAIR_RECIPES else "short"
    R = HAIR_RECIPES[st]
    hr = InkHair()
    hr.style = st
    hr.value = HAIR_VALUE.get(person.hair_color or ("grey" if person.age > 60 else "brown"), .45)
    hr.wavy = bool(getattr(person, "wavy", False))
    side = 1 if rng.random() < .5 else -1
    part = None if R["part"] is None else side * R["part"] * rng.uniform(.6, 1.4)
    lt, lsd = R["lift"][0] * rng.uniform(.85, 1.2), R["lift"][1] * rng.uniform(.85, 1.2)
    tipY = R["tip"] * rng.uniform(.94, 1.08)
    if st == "short" and person.sex < .5:
        tipY = 0.62
    yaw = L.yaw
    cyw, syw = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    capY = {"long": 1.18}.get(st, tipY if st in ("bob", "curly", "short") else 0.56)
    a55 = float(hm.a(0.55))
    ts = np.linspace(-np.pi, np.pi, 121)
    Ys = np.linspace(-lt, capY, 150)
    left, right = [], []
    for Y in Ys:
        up = float(np.clip(1 - max(Y, 0) / 0.5, 0, 1))
        lift = lsd + (lt - lsd) * up ** 1.5
        if Y < 0.02:
            q = float(np.clip((Y + lt) / (lt + 0.02), 0, 1))
            A = (float(hm.a(0.02)) + lift) * math.sqrt(max(0.0, 1 - (1 - q) ** 2))
            bfr, bbk = float(hm.bf(0.05)) * q, float(hm.bb(0.05)) * q
        elif Y <= 0.55:
            A = float(hm.a(Y)) + lift
            bfr = float(hm.bf(min(Y, .3))) * (1 if Y < .3 else max(.2, 1 - (Y - .3) / .4))
            bbk = float(hm.bb(Y))
        else:
            f = (Y - 0.55) / max(0.05, capY - 0.55)
            bfr, bbk = float(hm.bf(.3)) * .2, float(hm.bb(.55)) * .9
            if st == "short":
                A = (a55 + lsd) * max(0.0, 1 - f) ** .6
            elif st in ("ponytail", "bun"):
                A = (a55 + lsd) * max(0.0, 1 - f * 1.5) ** .5
            elif st == "bob":
                A = (a55 + lsd) * (1.0 + 0.09 * math.sin(min(1, f) * 2.4))
            elif st == "curly":
                A = (a55 + lsd) * (1.04 + 0.12 * math.sin(min(1, f) * math.pi * .85))
            else:
                A = (a55 + lsd) * (1.0 + 0.10 * f)
        X = A * np.sin(ts)
        Z = np.where(np.cos(ts) > 0, bfr + lift * .8, bbk + lift) * np.cos(ts)
        x = X * cyw + Z * syw
        left.append(x.min() if A > 1e-4 else np.nan); right.append(x.max() if A > 1e-4 else np.nan)
    left, right = np.array(left), np.array(right)
    ok = ~np.isnan(left)
    Ys, left, right = Ys[ok], left[ok], right[ok]
    amp = 0.045 if st == "curly" else 0.010
    left = left - amp * 2 * (value_noise(1, len(Ys) + 4, 5, rng)[0, :len(Ys)] - .5) - (amp if st == "curly" else 0)
    right = right + amp * 2 * (value_noise(1, len(Ys) + 4, 5, rng)[0, :len(Ys)] - .5) + (amp if st == "curly" else 0)
    lp = np.stack([cx + left * Hh, top + Ys * Hh], 1)
    rp = np.stack([cx + right * Hh, top + Ys * Hh], 1)

    def tips_between(a, b, depth, period):
        n = max(2, int(np.linalg.norm(b - a) / (Hh * period)))
        out = []
        for i in range(n + 1):
            f = i / n
            out.append(a + (b - a) * f + [rng.normal(0, Hh * .006), depth * rng.uniform(.35, 1.25)])
            if i < n:
                out.append(a + (b - a) * (f + .5 / n) + [0, -Hh * 0.025 * rng.uniform(.2, 1.0)])
        return np.array(out)

    polys, front_polys = [], []
    if st in ("bob", "curly"):
        polys.append(np.vstack([lp, tips_between(lp[-1], rp[-1], Hh * (0.04 if st == "curly" else 0.022), 0.06), rp[::-1]]))
    else:
        polys.append(np.vstack([lp, rp[::-1]]))
    if st == "long":
        for sgn, edge in ((-1, lp), (1, rp)):
            Yc = np.linspace(0.75, tipY, 40)
            rest = np.clip((Yc - 1.1) / 0.35, 0, 1)
            xo = edge[-1, 0] + sgn * Hh * (0.06 * rest ** 1.5 + 0.02 * np.sin(Yc * 3 + rng.uniform(0, 6)))
            cw = Hh * (0.30 - 0.06 * (Yc - 0.75) / max(.1, tipY - .75)) * rng.uniform(.9, 1.1)
            outer = np.stack([xo, top + Yc * Hh], 1)
            inner = np.stack([xo - sgn * cw, top + Yc * Hh], 1)
            front_polys.append(np.vstack([outer, tips_between(outer[-1], inner[-1], Hh * 0.06, 0.07), inner[::-1]]))
    hr.outline = polys[0]
    mass = np.zeros((H, W), bool)
    for p in polys:
        mass |= poly_mask(p, W, H)
    back_extra = np.zeros((H, W), bool)
    bun_c = tie = None
    if st == "bun":
        r = 0.15 * Hh * rng.uniform(.9, 1.1)
        bun_c = sm.P(rng.normal(0, .03), 0.0, -0.22) + [0, -lt * Hh - r * .35]
        th = np.linspace(0, 2 * np.pi, 48)
        wob = 1 + 0.04 * np.sin(th * 5 + rng.uniform(0, 6))
        bun = np.stack([bun_c[0] + np.cos(th) * r * 1.1 * wob, bun_c[1] + np.sin(th) * r * .85 * wob], 1)
        back_extra |= poly_mask(bun, W, H)
        hr.bun_poly = bun
    if st == "ponytail":
        sd = (-1 if yaw > 0 else 1) if abs(yaw) > 1 else side
        # tied at the back (H2-15, slightly to one side): it shows only where it swings out behind the jaw and the
        # neck toward the shoulder; the head and the neck hide the rest
        p = sm.P(sd * 0.12, 0.62, -0.42)
        Lt = Hh * rng.uniform(.75, .95)
        spine = bez([p, p + [sd * Hh * .16, Hh * .15], p + [sd * Hh * .26, Hh * .45], p + [sd * Hh * .2, Lt]])
        f = np.linspace(0, 1, len(spine))
        wv = Hh * (0.07 * (1 - f ** 1.6) + 0.012 + 0.02 * np.sin(np.pi * np.clip(f * 1.6, 0, 1)))
        tt = tangents(spine)
        nrm = np.stack([tt[:, 1], -tt[:, 0]], 1)
        tail = np.vstack([spine + nrm * wv[:, None], tips_between(spine[-1] + nrm[-1] * wv[-1], spine[-1] - nrm[-1] * wv[-1], Hh * .05, .03),
                          (spine - nrm * wv[:, None])[::-1]])
        back_extra |= poly_mask(tail, W, H)
        hr.tail_spine, hr.tail_poly = spine, tail
    # the face window: the hairline is high at the centre and curves down at the temples (H2-8); on the side away from
    # the part the hair sweeps lower across the forehead; long hair / bob / curls frame the cheeks a little
    hair_y = top + float(hm.hair_y) * Hh
    cover = {"long": 0.03, "bob": 0.04, "curly": 0.05}.get(st, 0.0)
    xs1 = np.arange(W) + .5
    mid_x = cx + float(np.mean(sm.face_l + sm.face_r) / 2) * Hh
    part_x = mid_x + (part if part is not None else 0) * Hh * cyw
    swoop = (0.05 if (part is not None and st in ("long", "bob", "curly")) else 0.02 if part is not None else 0.0) * rng.uniform(.6, 1.3)
    face_open = np.zeros((H, W), bool)
    hl_pts = []
    for i, Y in enumerate(sm.rows_Y):
        yp = top + Y * Hh
        xl, xr = cx + sm.face_l[i] * Hh, cx + sm.face_r[i] * Hh
        xm = (xl + xr) / 2
        wv = max(1.0, (xr - xl) / 2)
        d = np.clip(np.abs(xs1 - xm) / wv, 0, 1.5)
        away = np.clip((xs1 - part_x) * (-side) / (wv * 1.2), 0, 1) if part is not None else 0
        hl_y = hair_y + (d ** 2.2) * Hh * 0.22 + swoop * Hh * np.sin(np.pi * np.clip(away, 0, 1)) ** 0.8
        cv = cover * Hh * (1 if Y > hm.brow_y else 0.3) * (1 if Y < 0.9 else 0.5)
        row = (xs1 > xl + cv) & (xs1 < xr - cv) & (yp > hl_y)
        face_open[int(max(0, yp - Hh * .006)):int(min(H, yp + Hh * .011 + 1))] |= row[None, :]
    face_open &= ip.face_m
    # the hairline curve (for the forehead shadow): the top edge of the open face per column
    cols = np.nonzero(face_open.any(0))[0]
    if len(cols) > 4:
        ytop_c = face_open[:, cols].argmax(0)
        hr.hairline = np.stack([cols + .5, ytop_c + .5], 1)[::3]
    else:
        hr.hairline = None
    hair = (mass | back_extra) & ~face_open
    front = np.zeros((H, W), bool)
    for p in front_polys:
        front |= poly_mask(p, W, H)
    front &= ~face_open & (ip.yy > top + 0.95 * Hh)
    body = (ip.neck_m | ip.torso_m)
    head_over = hair & ~body & ~(back_extra & ~mass)        # cap + side masses: in front of the face plate edge
    hr.front_m = (head_over | front)
    head_sil = poly_mask(np.vstack([np.stack([cx + sm.face_l * Hh, top + sm.rows_Y * Hh], 1),
                                    np.stack([cx + sm.face_r * Hh, top + sm.rows_Y * Hh], 1)[::-1]]), W, H)
    hr.back_m = (back_extra & ~body & ~ip.face_m & ~head_sil & ~hr.front_m)
    hr.outlines = polys + front_polys
    # FLOW (R1): wrap the dome from the part (tangent of ellipses round the skull centre, away from the part), into
    # gravity below the temples; bob turns in under the jaw; pulled-back styles run up toward the crown
    step = 3
    xs, ys = _grid(W, H, step)
    C = sm.P(0, 0.42, 0)
    A, B = 0.42 * Hh, 0.50 * Hh
    dx, dy = xs - C[0], ys - C[1]
    t1 = np.stack([-dy / B ** 2, dx / A ** 2], -1)
    t1 /= np.linalg.norm(t1, axis=-1, keepdims=True) + 1e-9
    wrap = t1 * np.where(xs >= part_x, 1.0, -1.0)[..., None]
    wrap[..., 1] = np.where(dy > 0, np.abs(wrap[..., 1]), wrap[..., 1])
    Yn = (ys - top) / Hh
    down = np.zeros_like(wrap); down[..., 1] = 1
    if st in ("ponytail", "bun"):
        flow = -wrap
        flow[..., 1] = np.where(dy > 0, -np.abs(flow[..., 1]), flow[..., 1])
    else:
        g = np.clip((Yn - 0.18) / 0.4, 0, 1) ** 1.2 * R["grav"]
        flow = wrap * (1 - g[..., None]) + down * g[..., None]
    if st == "bob":
        k = np.clip((Yn - (tipY - 0.2)) / 0.2, 0, 1)
        inward = np.stack([np.sign(C[0] - xs) * 0.8, np.full_like(xs, .6)], -1)
        flow = flow * (1 - .8 * k[..., None]) + inward * .8 * k[..., None]
    if st == "short" and person.sex > .5:
        k = np.clip(1 - np.abs(Yn - (hm.hair_y - .02)) / 0.07, 0, 1) * (np.abs(xs - C[0]) < 0.3 * Hh)
        sweep = np.stack([np.where(xs >= part_x, 1.0, -1.0) * .8, -np.ones_like(xs) * .6], -1)
        flow = flow * (1 - .6 * k[..., None]) + sweep * .6 * k[..., None]
    if st == "ponytail":
        sp_ = hr.tail_spine
        tm = _sample(poly_mask(hr.tail_poly, W, H), xs, ys)
        d2 = (xs[..., None] - sp_[None, None, :, 0]) ** 2 + (ys[..., None] - sp_[None, None, :, 1]) ** 2
        flow = np.where(tm[..., None], tangents(sp_)[d2.argmin(-1)], flow)
    if st == "bun":
        bm = _sample(poly_mask(hr.bun_poly, W, H), xs, ys)
        bdx, bdy = xs - bun_c[0], ys - bun_c[1]
        circ = np.stack([-bdy, bdx], -1) / (np.hypot(bdx, bdy)[..., None] + 1e-6)
        flow = np.where(bm[..., None], circ, flow)
    flow /= np.linalg.norm(flow, axis=-1, keepdims=True) + 1e-9
    inside = _sample(hr.front_m | hr.back_m, xs, ys)
    # each cell's lock: trace upstream to the root (the lock coordinate) and the distance along the hair
    gh, gw = xs.shape
    Pp = np.stack([xs[inside], ys[inside]], 1)
    alive = np.ones(len(Pp), bool)
    dist = np.zeros(len(Pp), np.float32)
    for _ in range(int(1.6 * Hh / 3)):
        i = np.clip((Pp[:, 1] // step).astype(int), 0, gh - 1)
        j = np.clip((Pp[:, 0] // step).astype(int), 0, gw - 1)
        alive &= inside[i, j]
        if not alive.any():
            break
        Pp[alive] -= flow[i[alive], j[alive]] * 3.0
        dist[alive] += 3.0
    root_ang = np.zeros(xs.shape, np.float32)
    root_q = np.zeros(xs.shape, np.float32)
    sdist = np.zeros(xs.shape, np.float32)
    root_ang[inside] = np.arctan2(Pp[:, 1] - C[1], Pp[:, 0] - C[0])
    root_q[inside] = np.hypot((Pp[:, 0] - C[0]) / A, (Pp[:, 1] - C[1]) / B) + 0.15 * np.sign(Pp[:, 0] - part_x)
    sdist[inside] = dist
    if hr.wavy and st != "curly":
        ph = sdist / (Hh * 0.14) * 2 * np.pi + root_ang * 3
        perp = np.stack([-flow[..., 1], flow[..., 0]], -1)
        flow = flow + perp * (0.4 * np.sin(ph))[..., None]
    hr.theta = np.arctan2(flow[..., 1], flow[..., 0])
    # VALUE: common terms + lock seams along the flow, wave troughs across it, the highlight band (H2-7)
    v, nx, Yn2 = _common_value(ip, hr, xs, ys)
    # lock seams: the lock coordinate is the ring the hair's root sits on (hairs keep their ring as they wrap the
    # dome, then fall); lock width ~0.04-0.06 H, jittered so no two locks match
    lw_q = rng.uniform(.085, .12)
    ph3 = rng.uniform(0, 6.28, 3)
    lc = root_q / lw_q * 2 * np.pi + value_noise(gh, gw, 11, rng) * 2.5
    seam = np.sin(lc + ph3[0]) * .7 + np.sin(lc * 2.3 + ph3[1]) * .3
    v += 0.24 * seam
    wl = Hh * (0.15 if hr.wavy else 0.26) * rng.uniform(.85, 1.2)
    v += (0.22 if hr.wavy else 0.14) * np.sin(sdist / wl * 2 * np.pi + ph3[2] + root_q / lw_q * 1.3)
    q = np.sqrt((dx / A) ** 2 + (dy / B) ** 2)
    hb = np.exp(-((q - 0.86) / (0.09 if st not in ("short",) else 0.05)) ** 2) * (dy < 0) * np.clip(.45 + .9 * nx * ip.ls, 0, 1) * np.clip(.35 + .65 * seam, 0, 1)
    v -= 0.85 * hb * (1.0 if st != "curly" else .5) * min(1.0, 0.45 + hr.value)
    v += 0.12 * (value_noise(gh, gw, 5, rng) - .5)
    tent = _sample(hr.front_m & ~front, xs, ys) & (Yn > 0.88)
    v += 0.22 * tent
    hr.val = _shape_value(v, hr)
    hr.step = step
    return hr


def hair_from_kit(ip, HL):
    """the kit's hair layout (polygons + guides + troughs + crests, R1) -> InkHair. Flow = the inverse-distance blend of
    the guide tangents (orientation, doubled angles); value = common terms + troughs - crests."""
    L, W, H, Hh = ip.L, ip.W, ip.H, ip.Hh
    hr = InkHair()
    hr.style = HL.style
    col = getattr(L.person, "hair_color", None)
    hr.value = HAIR_VALUE.get(col or ("grey" if L.person.age > 60 else "brown"), .45)
    hr.wavy = HL.style == "curly"
    front, back = np.zeros((H, W), bool), np.zeros((H, W), bool)
    if HL.cap is not None:
        front |= poly_mask(HL.cap, W, H)
    if HL.back is not None:
        back |= poly_mask(HL.back, W, H)
    if getattr(HL, "bun", None) is not None:
        back |= poly_mask(HL.bun["outline"], W, H)
    for lk in HL.locks:
        m = poly_mask(lk.poly(), W, H)
        if lk.group in ("back", "tail", "bun"):
            back |= m
        else:
            front |= m
    body = ip.neck_m | ip.torso_m | ip.face_m
    # guard: hair never hides the features (a lock polygon that spans the eyes, nose and mouth is a layout slip): the
    # face below the brows stays open except a strip along the face contour (side locks may frame the cheek)
    by = min(float(np.min(L.brows["L"][:, 1])), float(np.min(L.brows["R"][:, 1]))) - Hh * 0.02
    yy = ip.yy
    ys_ = np.arange(H) + .5
    o = lambda c: np.argsort(c[:, 1])
    lx = np.interp(ys_, ip.left[o(ip.left), 1], ip.left[o(ip.left), 0])[:, None]
    rx = np.interp(ys_, ip.right[o(ip.right), 1], ip.right[o(ip.right), 0])[:, None]
    strip = Hh * 0.06
    core = ip.face_m & (yy > by) & (ip.xx > lx + strip) & (ip.xx < rx - strip)
    front &= ~core
    hr.front_m = front
    hr.back_m = back & ~body & ~front
    hr.outlines = HL.silhouette()
    hr.outline = HL.cap_outer if getattr(HL, "cap_outer", None) is not None else (HL.cap if HL.cap is not None else hr.outlines[0])
    hr.hairline = getattr(HL, "hairline", None)
    step = 3
    xs, ys = _grid(W, H, step)
    acc = np.zeros(xs.shape + (2,), np.float32)
    for g in HL.guides:
        c = resample(g, 3.0)
        if len(c) < 2:
            continue
        t = tangents(c)
        ang = np.arctan2(t[:, 1], t[:, 0])
        d2 = np.full(xs.shape, 1e12, np.float32)
        a2 = np.zeros(xs.shape, np.float32)
        for q, an in zip(c, ang):
            dd = (xs - q[0]) ** 2 + (ys - q[1]) ** 2
            m = dd < d2
            d2[m] = dd[m]
            a2[m] = an
        wgt = 1.0 / (d2 + 60.0) ** 1.5
        acc[..., 0] += wgt * np.cos(2 * a2)
        acc[..., 1] += wgt * np.sin(2 * a2)
    hr.theta = 0.5 * np.arctan2(acc[..., 1], acc[..., 0])
    v, nx, Yn = _common_value(ip, hr, xs, ys)
    tr = np.zeros(xs.shape, np.float32)
    for c, amp, sg in getattr(HL, "troughs", []) or []:
        tr = np.maximum(tr, float(amp) * 1.4 * np.exp(-(_dist_to(c, xs, ys) / max(2.0, float(sg) * 0.6)) ** 2))
    v += tr
    # lock structure from the kit's locks (C5, R1): the shadow-side edge of each lock is a dark seam, its lit-side
    # body lighter, so a mass of rails reads as clumps
    for lk in HL.locks:
        sp = np.asarray(lk.spine, float)
        if len(sp) < 2 or lk.w0 < 3:
            continue
        sp = resample(sp, 4.0)
        if len(sp) < 2:
            continue
        t = tangents(sp)
        nrm = np.stack([t[:, 1], -t[:, 0]], 1)
        f = np.linspace(0, 1, len(sp))[:, None]
        w = (lk.w0 + (lk.w1 - lk.w0) * f) / 2
        side = np.sign(nrm[:, :1] * ip.sh + 1e-6)
        edge = sp + nrm * w * side * 0.85
        v += 0.22 * np.exp(-(_dist_to(edge, xs, ys) / max(2.0, Hh * 0.012)) ** 2)
        v -= 0.10 * np.exp(-(_dist_to(sp - nrm * w * side * 0.3, xs, ys) / max(2.0, Hh * 0.02)) ** 2)
    for c, amp, sg in getattr(HL, "crests", []) or []:
        v -= float(amp) * 1.4 * np.exp(-(_dist_to(c, xs, ys) / max(2.0, float(sg))) ** 2) * np.clip(.5 + .8 * nx * ip.ls, 0, 1)
    v += 0.12 * (value_noise(xs.shape[0], xs.shape[1], 5, ip.rng) - .5)
    hr.val = _shape_value(v, hr)
    hr.step = step
    return hr


# =====================================================================================================================
# entry points
def draw(layout, hair_layout=None, medium="pen", seed=0, hair_fn=None):
    """the ink portrait: layout = kit figure.layout.build(...) (or the stand-in), hair_layout = kit hairlayout.build(...)
    -> uint8 HxWx3. medium: pen | pencil | charcoal."""
    ip = InkPortrait(layout, medium=medium, seed=seed)
    if hair_layout is not None:
        hr = hair_from_kit(ip, hair_layout)
    else:
        hr = hair_standin(ip, layout.person, seed)
    img = ip.draw(hr)
    draw.last = ip
    return img


def stats(ip):
    """the ink lane's own region numbers (C8; critic10's figcritic is the judge): ink coverage of the face (O2 target
    .10-.18 with ~60% paper), of the hair (Gibson .32), lit / shadow face ink (I1 < 0.5)"""
    ink = np.clip(ip.pen.image(), 0, 1)
    hair = ip.hair.front_m | ip.hair.back_m
    face = ip.face_m & ~hair
    mid = np.array([ip.ff(0, y)[0] for y in range(ip.H)])[:, None]
    lit = face & ((ip.xx - mid) * ip.ls > 0)
    shd = face & ((ip.xx - mid) * ip.ls < 0)
    f = lambda m: float(ink[m].mean()) if m.any() else 0.0
    return dict(ink_face=f(face), paper_face=float((ink[face] < .1).mean()) if face.any() else 0, ink_hair=f(hair),
                lit_shadow=f(lit) / max(1e-6, f(shd)))


KNOB = "figink"          # PYDRAW_EXP figink=0 -> the kit's flat demo / old path for ink words


def work_size(size, framing):
    """ink wants room for pen weights: draw at >= 768 px (<= 1024, WAVE18 limit), the kit resizes to `size`"""
    return int(min(1024, max(size, 768)))


def render(fig, size, seed, trace):
    """kit contract: fig.layout (L), fig.hair (HL), fig.variant ('pencil', 'charcoal', 'pen and ink', ...)"""
    from . import ink2
    if ink2.active():              # wave 20 styles lane: design stage + pen / pencil / charcoal finishers (st_ink)
        return ink2.render(fig, size, seed, trace)
    var = (getattr(fig, "variant", "") or "") + " " + (getattr(fig, "text", "") or "")
    medium = medium_from_text(var)
    if knob("inkstand", "0"):
        # the stand-in layout (dev / A-B only): same prompt, the ink lane's own 2D layout
        img = render_prompt(fig.text, seed, size, use_kit=False)
    else:
        img = draw(fig.layout, fig.hair, medium=medium, seed=seed)
    if trace is not None:
        trace.append("style_ink: %s portrait (I1-I4 O1-O3 H1-H3 R1-R3 F1-F3)" % medium)
    return img


def medium_from_text(text):
    w = text.lower()
    return "charcoal" if "charcoal" in w else ("pencil" if ("pencil" in w or "graphite" in w) else "pen")


def render_prompt(prompt, seed=0, size=896, use_kit=None):
    """prompt -> ink portrait. use_kit: None = the kit layout when importable and PYDRAW_EXP inkkit is not 0"""
    if use_kit is None:
        use_kit = not knob("inkstand", "0")
    if use_kit:
        try:
            from pydraw import figure as FG
            fig = FG.build_figure(prompt, "ink", size, seed)
            return draw(fig.layout, fig.hair, medium=medium_from_text(prompt), seed=seed)
        except ImportError:
            pass
    person = person_from_prompt(prompt, seed)
    pose = pose_from_prompt(prompt, seed)
    L = build_layout(person, pose, size=size)
    return draw(L, None, medium=pose["medium"], seed=seed)


if __name__ == "__main__":
    import sys
    import time
    from PIL import Image
    t = time.time()
    pr = sys.argv[1] if len(sys.argv) > 1 else "a pen and ink portrait of a young woman with long dark hair"
    out = sys.argv[2] if len(sys.argv) > 2 else "out/wave18_ink/test.png"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    Image.fromarray(render_prompt(pr, int(sys.argv[3]) if len(sys.argv) > 3 else 0)).save(out)
    print("saved", out, "%.1fs" % (time.time() - t))
