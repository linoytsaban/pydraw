"""Shared 2D kit for the creature2d drawers (wave 20; quad lane owns it, the bird lane may use it read-only).

Everything is drawn in a local box (x0, y0, w, h) of the canvas, at canvas pixels:

  R = Raster(x0, y0, w, h, ss=3)        supersampled coverage masks: R.ellipse / circle / capsule / poly / tube
  m = R.get()                           -> float32 HxW coverage 0..1 (anti-aliased)
  shadow_band(m, l, k), lit_band(...)   DESIGNED value shapes (research 20 copy_animals A5): the shadow family is the
                                        part of a shape not covered by itself shifted k px toward the light
  Light2D(ctx)                          the scene light as three value families (lit / local / shadow) of a colour,
                                        from ctx.L, so the key colour and the time of day come from the scene
  composite(cv, inst, rgb, alpha, ...)  writes the finished figure into cv.px and the G-buffer side channels the rig
                                        writes (cv.ids, cv.part, cv.nbuf, cv.zbuf, cv.fdir), so pixel, smooth and every
                                        gbuf medium see the same animal
  style_of(ctx, cv)                     "pixel" | "paint" | "ink" | "cartoon" | "plain"
  tier(px)                              size tier of a figure from its size in canvas px (animal-076..080)
Rules only, numpy + PIL. No image files."""
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def knob(name, default="1"):
    ev = dict(kv.split("=", 1) for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
    return ev.get(name, default)


def on(name, default="1"):
    return knob(name, default) != "0"


# ------------------------------------------------------------------------------------------------ masks
class Raster:
    """coverage masks in a canvas-px box, drawn at ss x supersampling"""

    def __init__(self, x0, y0, w, h, ss=3):
        self.x0, self.y0, self.w, self.h, self.ss = x0, y0, int(w), int(h), ss
        self.im = Image.new("L", (self.w * ss, self.h * ss), 0)
        self.d = ImageDraw.Draw(self.im)

    def _p(self, p):
        return ((float(p[0]) - self.x0) * self.ss, (float(p[1]) - self.y0) * self.ss)

    def poly(self, pts, v=255):
        if len(pts) >= 3:
            self.d.polygon([self._p(p) for p in pts], fill=v)

    def circle(self, c, r, v=255):
        x, y = self._p(c)
        r = max(float(r), .35) * self.ss
        self.d.ellipse([x - r, y - r, x + r, y + r], fill=v)

    def ellipse(self, c, rx, ry, ang=0.0, v=255):
        t = np.linspace(0, 2 * np.pi, 48, endpoint=False)
        a = math.radians(ang)
        x, y = rx * np.cos(t), ry * np.sin(t)
        self.poly(list(zip(c[0] + x * math.cos(a) - y * math.sin(a), c[1] + x * math.sin(a) + y * math.cos(a))), v)

    def capsule(self, p0, p1, r0, r1, v=255):
        p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
        d = p1 - p0
        L = float(np.linalg.norm(d))
        if L > 1e-6:
            n = np.array([-d[1], d[0]]) / L
            self.poly([p0 + n * r0, p1 + n * r1, p1 - n * r1, p0 - n * r0], v)
        self.circle(p0, r0, v)
        self.circle(p1, r1, v)

    def tube(self, pts, radii, v=255):
        """a tapered tube through points (radius per point)"""
        for i in range(len(pts) - 1):
            self.capsule(pts[i], pts[i + 1], radii[i], radii[i + 1], v)

    def get(self):
        if self.ss == 1:
            return np.asarray(self.im, np.float32) / 255
        m = self.im.resize((self.w, self.h), Image.BOX)
        return np.asarray(m, np.float32) / 255


def spline(pts, n=8, closed=False):
    """Catmull-Rom through pts (list of xy) -> denser list"""
    P = [np.asarray(p, float) for p in pts]
    if len(P) < 3:
        return [tuple(p) for p in P]
    if closed:
        P = [P[-1]] + P + [P[0], P[1]]
    else:
        P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for t in np.linspace(0, 1, n, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(tuple(.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                                   + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)))
    if not closed:
        out.append(tuple(P[-2]))
    return out


# ------------------------------------------------------------------------------------------------ mask ops
def shift(m, dx, dy):
    """mask moved by (dx, dy) px (bilinear, zero fill)"""
    h, w = m.shape
    ix, fx = int(math.floor(dx)), dx - math.floor(dx)
    iy, fy = int(math.floor(dy)), dy - math.floor(dy)

    def sh(a, sx, sy):
        o = np.zeros_like(a)
        ys0, ys1 = max(0, sy), min(h, h + sy)
        xs0, xs1 = max(0, sx), min(w, w + sx)
        if ys1 > ys0 and xs1 > xs0:
            o[ys0:ys1, xs0:xs1] = a[ys0 - sy:ys1 - sy, xs0 - sx:xs1 - sx]
        return o
    return (sh(m, ix, iy) * (1 - fx) * (1 - fy) + sh(m, ix + 1, iy) * fx * (1 - fy)
            + sh(m, ix, iy + 1) * (1 - fx) * fy + sh(m, ix + 1, iy + 1) * fx * fy)


def shadow_band(m, l, k):
    """designed form shadow: the part of the shape NOT covered by itself shifted k px toward the light (l = unit 2D
    vector pointing toward the light, screen coords)"""
    return np.clip(m - shift(m, l[0] * k, l[1] * k), 0, 1) * m


def lit_band(m, l, k):
    """the lit top planes: the part not covered by itself shifted AWAY from the light"""
    return np.clip(m - shift(m, -l[0] * k, -l[1] * k), 0, 1) * m


def blur(m, s):
    if s <= 0:
        return m
    from scipy import ndimage
    return ndimage.gaussian_filter(m, s)


def dilate(m, r):
    from scipy import ndimage
    if r <= 0:
        return m
    return ndimage.grey_dilation(m, size=(2 * r + 1, 2 * r + 1))


def edge_in(m, r=1):
    """inner edge band of a 0..1 mask (r px)"""
    from scipy import ndimage
    b = m > .5
    return (b & ~ndimage.binary_erosion(b, iterations=r)).astype(np.float32)


def hashn(x, y, seed=0):
    """cheap per-pixel hash noise 0..1"""
    return ((np.sin(x * 12.9898 + y * 78.233 + seed * 37.719) * 43758.5453) % 1.0).astype(np.float32)


def vnoise(x, y, scale, seed=0):
    """smooth value noise on a grid of `scale` px (0..1)"""
    gx, gy = x / scale, y / scale
    x0, y0 = np.floor(gx), np.floor(gy)
    fx, fy = gx - x0, gy - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = hashn(x0, y0, seed), hashn(x0 + 1, y0, seed)
    c, d = hashn(x0, y0 + 1, seed), hashn(x0 + 1, y0 + 1, seed)
    return a * (1 - fx) * (1 - fy) + b * fx * (1 - fy) + c * (1 - fx) * fy + d * fx * fy


# ------------------------------------------------------------------------------------------------ light / value
class Light2D:
    """the scene light as value families. ctx.L.shade(base, n) gives the colour of a plane with normal n; we ask it
    for three designed planes (lit / local / shadow) instead of lighting every pixel from a computed normal."""

    def __init__(self, ctx):
        L = getattr(ctx, "L", None)
        self.L = L
        d = getattr(L, "d", (-.5, -.65, .55)) if L is not None else (-.5, -.65, .55)
        lx, ly = float(d[0]), float(d[1])
        n = math.hypot(lx, ly) or 1.0
        self.l2 = (lx / n, ly / n) if n > .15 else (0.0, -1.0)   # toward the light, screen coords (y down)
        self.d3 = np.array(d, float) / (np.linalg.norm(d) or 1)
        # three plane normals: facing the light, facing the viewer, turned away
        dl = self.d3
        self.n_lit = dl * .75 + np.array([0, 0, 1.0]) * .25
        self.n_lit /= np.linalg.norm(self.n_lit)
        self.n_loc = np.array([dl[0] * .35, dl[1] * .35, 1.0])
        self.n_loc /= np.linalg.norm(self.n_loc)
        self.n_sh = np.array([-dl[0] * .7, -dl[1] * .2 + .25, .45])
        self.n_sh /= np.linalg.norm(self.n_sh)

    def _shade(self, base, n):
        """vectorised ctx.L.shade for an HxWx3 base with one normal"""
        L = self.L
        if L is None:
            k = max(0.0, float(n @ self.d3))
            return base * (.5 + .6 * k)
        d = max(0.0, float(n[0] * L.d[0] + n[1] * L.d[1] + n[2] * L.d[2]))
        sky = (-n[1] if n[1] < 0 else 0) * L.sky_amount
        key = np.array(L.key, float)
        out = base * (L.ambient + L.strength * d * key) + np.array(L.sky, float) * sky
        return np.clip(out, 0, 255)

    def families(self, base):
        """(lit, local, shadow) colour fields of an HxWx3 albedo"""
        return self._shade(base, self.n_lit), self._shade(base, self.n_loc), self._shade(base, self.n_sh)


# ------------------------------------------------------------------------------------------------ style + size
def style_of(ctx, cv):
    """the drawing manner the scene asks for (the medium renderers re-paint afterwards; this only picks the
    construction: canon vs cute ladder, crisp vs soft value edges, mark density)"""
    sc = getattr(ctx, "scene", None) or {}
    st = (sc.get("style") or "") if isinstance(sc, dict) else ""
    art = (sc.get("art") or "") if isinstance(sc, dict) else ""
    text = (sc.get("text") or sc.get("prompt") or "") if isinstance(sc, dict) else ""
    low = " %s " % str(text).lower()
    if any(w in low for w in (" cartoon", " chibi", " kawaii", " cute ", " children's book", " childrens book",
                               " storybook", " mascot", " anime", " manga", " cel shaded", " comic")):
        return "cartoon"
    if cv.ss == 1 or st == "pixel":
        return "pixel"
    if st in ("sketch", "bw") or art in ("sketch",):
        return "ink"
    if st in ("oil", "watercolor", "pastel") or art:
        return "paint"
    return "plain"


def tier(px):
    """size tier of a figure from its withers height in canvas px: 0 tiny <20, 1 small 20-40, 2 mid 40-100,
    3 big 100-300, 4 huge 300+ (canvas px; the output is 1-2x that). animal-077..080"""
    return 0 if px < 20 else 1 if px < 40 else 2 if px < 100 else 3 if px < 300 else 4


# ------------------------------------------------------------------------------------------------ composite
def composite(cv, inst, rgb, alpha, x0, y0, part=None, z=None, nrm=None, fdir=None, crisp=False, part_ids=None):
    """write an HxW figure (rgb 0..255, alpha 0..1) whose top-left is canvas (x0, y0) into cv; side channels as the
    rig writes them. part: HxW int part codes (mapped through part_ids to cv.part ints)."""
    h, w = alpha.shape
    X0, Y0 = int(x0), int(y0)
    cid = cv.cur_id
    if cid is not None and getattr(cv, "part", None) is None and part is not None:
        cv.part = [[0] * cv.w for _ in range(cv.h)]
    nb = getattr(cv, "nbuf", None)
    if nb is None and nrm is not None:
        nb = np.zeros((cv.h, cv.w, 3), np.float32)
        cv.nbuf = nb
    zb = getattr(cv, "zbuf", None)
    if zb is None and z is not None:
        zb = np.zeros((cv.h, cv.w), np.float32)
        cv.zbuf = zb
    fd = getattr(cv, "fdir", None)
    if fd is None and fdir is not None:
        fd = np.zeros((cv.h, cv.w, 2), np.float32)
        cv.fdir = fd
    clip = getattr(cv, "clip_y", None)
    ys, xs = np.nonzero(alpha > (.5 if crisp else .004))
    for yy, xx in zip(ys.tolist(), xs.tolist()):
        Y, X = Y0 + yy, X0 + xx
        if Y < 0 or Y >= cv.h or X < 0 or X >= cv.w:
            continue
        if clip is not None and Y > clip:
            continue
        a = 1.0 if crisp else float(alpha[yy, xx])
        c = rgb[yy, xx]
        p = cv.px[Y][X]
        p[0] += (float(c[0]) - p[0]) * a
        p[1] += (float(c[1]) - p[1]) * a
        p[2] += (float(c[2]) - p[2]) * a
        if a >= .5:
            if cid is not None:
                cv.ids[Y][X] = cid
                if part is not None:
                    k = int(part[yy, xx])
                    cv.part[Y][X] = int(part_ids.get(k, k)) if part_ids else k
            if nrm is not None:
                nb[Y, X] = nrm[yy, xx]
            if z is not None:
                zb[Y, X] = float(z[yy, xx])
            if fdir is not None:
                fd[Y, X] = fdir[yy, xx]
