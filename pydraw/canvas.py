"""Raster canvas, PNG writer and the Image type that plot() returns.

wave 15 (gbuf, knob npcanvas): ellipse / poly / capsule compute their sub-sample coverage with numpy over the bbox
(the same float arithmetic, sample for sample, as the per-pixel `inside` test), then blend the covered pixels in
row-major order exactly as before - pixel output is bit-identical (bench/gbuf_pixhash.py). PYDRAW_EXP npcanvas=0 =
the old per-pixel path. Optional per-pixel backdrop layer tags (cv.layer, cv.cur_layer) feed pydraw/gbuf.py.
"""
from functools import cached_property
import math, os, struct, zlib
try:
    import numpy as np
except ImportError:   # pragma: no cover
    np = None

_EXP = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
NPCANVAS = np is not None and _EXP.get("npcanvas", "1") != "0"
CAPTURE = [False]   # pydraw.gbuf sets this while it builds a G-buffer: new canvases then keep backdrop layer tags

class Canvas:
    """ss = supersampling per axis (1 = crisp pixel art, 2 = anti-aliased).
    ids  = per-pixel object id (0 = background); used for pixel-art outlines."""

    def __init__(self, w, h, bg=(0, 0, 0), ss=2):
        self.w, self.h, self.ss = w, h, ss
        self.px = [[list(bg) for _ in range(w)] for _ in range(h)]
        self.ids = [[0] * w for _ in range(h)]
        self.cur_id = None
        self.part = None       # wave 14 figures2 (pparts): optional per-pixel material part inside an object (HxW ints)
        self.cur_part = None
        self.clip_y = None   # when set, nothing is drawn below this line (used for lying/sitting poses)
        self.unit = 1.0   # pixels per "reference pixel" (minimum stroke width helper)
        # wave 15 (gbuf): backdrop layer tag per pixel (uint8 HxW, only while a G-buffer is captured): what drew it
        self.layer = np.zeros((h, w), np.uint8) if (CAPTURE[0] and np is not None) else None
        self.cur_layer = 0

    def _offs(self):
        SS = self.ss
        step = 1.0 / SS
        return [((sx + .5) * step, (sy + .5) * step) for sy in range(SS) for sx in range(SS)]

    def _grid(self, bbox):
        """clipped integer bbox -> (xs, ys) float sample-free pixel grids, or None if empty (same clipping as fill)"""
        x0, y0, x1, y1 = (int(math.floor(bbox[0])), int(math.floor(bbox[1])),
                          int(math.ceil(bbox[2])), int(math.ceil(bbox[3])))
        if self.clip_y is not None:
            y1 = min(y1, int(self.clip_y))
        ya, yb = max(0, y0), min(self.h, y1 + 1)
        xa, xb = max(0, x0), min(self.w, x1 + 1)
        if ya >= yb or xa >= xb:
            return None
        return xa, ya, np.arange(xa, xb, dtype=np.float64)[None, :], np.arange(ya, yb, dtype=np.float64)[:, None]

    def _blend(self, cov, xa, ya, color, alpha):
        """write the covered pixels (cov: int sub-sample counts) row-major, exactly as fill() does"""
        n = self.ss * self.ss
        call = callable(color)
        cid = self.cur_id
        cpart = self.cur_part or 0
        parts = self.part
        lay = self.layer
        cl = self.cur_layer
        ys, xs = np.nonzero(cov)
        if not len(ys):
            return
        cv_ = cov[ys, xs].tolist()
        px, ids = self.px, self.ids
        for y, x, c_ in zip((ys + ya).tolist(), (xs + xa).tolist(), cv_):
            a = alpha * c_ / n
            if a >= .5:
                if cid is not None:
                    ids[y][x] = cid
                    if parts is not None:
                        parts[y][x] = cpart
                if lay is not None:
                    lay[y, x] = cl if cid is None else 0
            c = color(x + .5, y + .5) if call else color
            p = px[y][x]
            p[0] += (c[0] - p[0]) * a
            p[1] += (c[1] - p[1]) * a
            p[2] += (c[2] - p[2]) * a

    def fill(self, inside, bbox, color, alpha=1.0):
        x0, y0, x1, y1 = (int(math.floor(bbox[0])), int(math.floor(bbox[1])),
                          int(math.ceil(bbox[2])), int(math.ceil(bbox[3])))
        call = callable(color)
        SS = self.ss
        step = 1.0 / SS
        offs = [((sx + .5) * step, (sy + .5) * step) for sy in range(SS) for sx in range(SS)]
        n = len(offs)
        cid = self.cur_id
        cpart = self.cur_part or 0
        parts = self.part
        lay = self.layer
        cl = self.cur_layer
        if self.clip_y is not None:
            y1 = min(y1, int(self.clip_y))
        for y in range(max(0, y0), min(self.h, y1 + 1)):
            row = self.px[y]
            idrow = self.ids[y]
            prow = parts[y] if parts is not None else None
            for x in range(max(0, x0), min(self.w, x1 + 1)):
                cov = 0
                for ox, oy in offs:
                    if inside(x + ox, y + oy):
                        cov += 1
                if cov:
                    a = alpha * cov / n
                    if cid is not None and a >= .5:
                        idrow[x] = cid
                        if prow is not None:
                            prow[x] = cpart
                    if lay is not None and a >= .5:
                        lay[y, x] = cl if cid is None else 0
                    c = color(x + .5, y + .5) if call else color
                    p = row[x]
                    p[0] += (c[0] - p[0]) * a
                    p[1] += (c[1] - p[1]) * a
                    p[2] += (c[2] - p[2]) * a

    def set_part(self, k):
        """wave 14 figures2 (pparts): pixels drawn from now on belong to material part k of the current object (None
        = no part). The pixel finish bands each part with its own small ramp (a pixel artist's per-material ramp)."""
        if k and self.part is None:
            self.part = [[0] * self.w for _ in range(self.h)]
        self.cur_part = k

    def ellipse(self, cx, cy, rx, ry, color, rot=0.0, alpha=1.0):
        if rx <= 0 or ry <= 0:
            return
        if self.ss == 1:
            rx, ry = max(rx, .55), max(ry, .55)
        co, si = math.cos(rot), math.sin(rot)
        irx, iry = 1.0 / rx, 1.0 / ry
        r = max(rx, ry)
        if NPCANVAS:
            g = self._grid((cx - r, cy - r, cx + r, cy + r))
            if g is None:
                return
            xa, ya, X, Y = g
            cov = np.zeros((Y.shape[0], X.shape[1]), np.int32)
            for ox, oy in self._offs():
                dx, dy = (X + ox) - cx, (Y + oy) - cy
                u, v = (dx * co + dy * si) * irx, (-dx * si + dy * co) * iry
                cov += (u * u + v * v <= 1)
            self._blend(cov, xa, ya, color, alpha)
            return

        def inside(x, y):
            dx, dy = x - cx, y - cy
            u, v = (dx * co + dy * si) * irx, (-dx * si + dy * co) * iry
            return u * u + v * v <= 1
        self.fill(inside, (cx - r, cy - r, cx + r, cy + r), color, alpha)

    def poly(self, pts, color, alpha=1.0):
        n = len(pts)
        if NPCANVAS and n:
            xs_ = [p[0] for p in pts]
            ys_ = [p[1] for p in pts]
            g = self._grid((min(xs_), min(ys_), max(xs_), max(ys_)))
            if g is None:
                return
            xa, ya, X, Y = g
            cov = np.zeros((Y.shape[0], X.shape[1]), np.int32)
            E = [(float(pts[i][0]), float(pts[i][1]), float(pts[(i + 1) % n][0]), float(pts[(i + 1) % n][1]))
                 for i in range(n)]
            for ox, oy in self._offs():
                Xs, Ys = X + ox, Y + oy
                c = np.zeros(cov.shape, bool)
                for xa_, ya_, xb_, yb_ in E:
                    cr = (ya_ > Ys) != (yb_ > Ys)   # (rows,1)
                    if not cr.any():
                        continue
                    with np.errstate(divide="ignore", invalid="ignore"):
                        xc = (xb_ - xa_) * (Ys - ya_) / (yb_ - ya_) + xa_
                    c ^= cr & (Xs < xc)
                cov += c
            self._blend(cov, xa, ya, color, alpha)
            return

        def inside(x, y):
            c = False
            for i in range(n):
                xa, ya = pts[i]
                xb, yb = pts[(i + 1) % n]
                if (ya > y) != (yb > y) and x < (xb - xa) * (y - ya) / (yb - ya) + xa:
                    c = not c
            return c
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        self.fill(inside, (min(xs), min(ys), max(xs), max(ys)), color, alpha)

    def capsule(self, ax, ay, bx, by, r, color, alpha=1.0):
        if self.ss == 1 and r < .55:
            r = .55   # rule: in pixel art every stroke is at least one pixel wide
        dx, dy = bx - ax, by - ay
        l2 = dx * dx + dy * dy or 1e-9
        r2 = r * r
        if NPCANVAS:
            g = self._grid((min(ax, bx) - r, min(ay, by) - r, max(ax, bx) + r, max(ay, by) + r))
            if g is None:
                return
            xa, ya, X, Y = g
            cov = np.zeros((Y.shape[0], X.shape[1]), np.int32)
            for ox, oy in self._offs():
                Xs, Ys = X + ox, Y + oy
                t = ((Xs - ax) * dx + (Ys - ay) * dy) / l2
                t = np.where(t < 0, 0.0, np.where(t > 1, 1.0, t))
                ex, ey = Xs - ax - t * dx, Ys - ay - t * dy
                cov += (ex * ex + ey * ey <= r2)
            self._blend(cov, xa, ya, color, alpha)
            return

        def inside(x, y):
            t = ((x - ax) * dx + (y - ay) * dy) / l2
            t = 0 if t < 0 else 1 if t > 1 else t
            ex, ey = x - ax - t * dx, y - ay - t * dy
            return ex * ex + ey * ey <= r2
        self.fill(inside, (min(ax, bx) - r, min(ay, by) - r, max(ax, bx) + r, max(ay, by) + r), color, alpha)

    def rows(self, y0, y1, color_fn):
        """Fast full-width fill, no anti-aliasing (backgrounds)."""
        if self.layer is not None:
            self.layer[max(0, int(y0)):max(0, min(self.h, int(y1)))] = self.cur_layer
        for y in range(max(0, int(y0)), min(self.h, int(y1))):
            row = self.px[y]
            for x in range(self.w):
                c = color_fn(x + .5, y + .5)
                p = row[x]
                p[0], p[1], p[2] = c[0], c[1], c[2]


def png_bytes(px, w, h):
    if NPCANVAS:
        # A finished RGB8 raster already has the exact byte values. Avoid
        # three float copies when exporting large typeset portraits.
        if isinstance(px, np.ndarray) and px.dtype == np.uint8:
            A = px.reshape(h, w * 3)
        else:
            A = np.clip(np.trunc(np.asarray(px, np.float64)), 0, 255).astype(np.uint8).reshape(h, w * 3)
        raw = np.concatenate([np.zeros((h, 1), np.uint8), A], 1).tobytes()
    else:
        raw = b"".join(b"\x00" + bytes(max(0, min(255, int(v))) for p in row for v in p) for row in px)

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


class Image:
    """What plot() returns: pixels plus the parsed scene and the trace of rules that fired."""

    def __init__(self, pixels, scene, trace, *, packed=False):
        self.width, self.height = len(pixels[0]), len(pixels)
        if packed and NPCANVAS and isinstance(pixels, np.ndarray) and pixels.dtype == np.uint8:
            self._rgb = pixels
        elif NPCANVAS:
            A = np.clip(np.trunc(np.asarray(pixels, np.float64)), 0, 255).astype(np.int64).tolist()
            self.pixels = [[tuple(p) for p in row] for row in A]
        else:
            self.pixels = [[tuple(max(0, min(255, int(v))) for v in p) for p in row] for row in pixels]
        self.scene = scene
        self.trace = trace

    @cached_property
    def pixels(self):
        """Materialize packed rasters as the usual mutable rows on first access."""
        return [list(map(tuple, row.tolist())) for row in self._rgb]

    def to_pil(self):
        """Return a Pillow image without expanding packed RGB into Python tuples."""
        from PIL import Image as PILImage

        if "pixels" not in vars(self):
            return PILImage.fromarray(self._rgb)
        image = PILImage.new("RGB", (self.width, self.height))
        image.putdata([pixel for row in self.pixels for pixel in row])
        return image

    def to_png(self):
        # Accessing or replacing .pixels gives the caller ownership of those
        # rows. Their edits must take precedence over the original bytes.
        rows = self.pixels if "pixels" in vars(self) else self._rgb
        return png_bytes(rows, self.width, self.height)

    def save(self, path):
        with open(path, "wb") as f:
            f.write(self.to_png())
        if os.environ.get("PYDRAW_CLAIM", "0") not in ("", "0"):   # wave 19 (plan): <path>.claim.json (pydraw/picplan.py)
            from .picplan import write_claim
            write_claim(self, path)
        return path

    def _repr_png_(self):  # shows inline in Jupyter
        return self.to_png()

    def __repr__(self):
        return "<pydraw.Image %dx%d, %d entities, %d rules fired>" % (
            self.width, self.height, len(self.scene.get("entities", [])), len(self.trace))
