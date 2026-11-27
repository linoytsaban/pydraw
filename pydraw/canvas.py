"""Raster canvas, PNG writer and the Image type that plot() returns. Stdlib only."""
import math, struct, zlib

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

        def inside(x, y):
            dx, dy = x - cx, y - cy
            u, v = (dx * co + dy * si) * irx, (-dx * si + dy * co) * iry
            return u * u + v * v <= 1
        r = max(rx, ry)
        self.fill(inside, (cx - r, cy - r, cx + r, cy + r), color, alpha)

    def poly(self, pts, color, alpha=1.0):
        n = len(pts)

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

        def inside(x, y):
            t = ((x - ax) * dx + (y - ay) * dy) / l2
            t = 0 if t < 0 else 1 if t > 1 else t
            ex, ey = x - ax - t * dx, y - ay - t * dy
            return ex * ex + ey * ey <= r2
        self.fill(inside, (min(ax, bx) - r, min(ay, by) - r, max(ax, bx) + r, max(ay, by) + r), color, alpha)

    def rows(self, y0, y1, color_fn):
        """Fast full-width fill, no anti-aliasing (backgrounds)."""
        for y in range(max(0, int(y0)), min(self.h, int(y1))):
            row = self.px[y]
            for x in range(self.w):
                c = color_fn(x + .5, y + .5)
                p = row[x]
                p[0], p[1], p[2] = c[0], c[1], c[2]


def png_bytes(px, w, h):
    raw = b"".join(b"\x00" + bytes(max(0, min(255, int(v))) for p in row for v in p) for row in px)

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


class Image:
    """What plot() returns: pixels plus the parsed scene and the trace of rules that fired."""

    def __init__(self, pixels, scene, trace):
        self.width, self.height = len(pixels[0]), len(pixels)
        self.pixels = [[tuple(max(0, min(255, int(v))) for v in p) for p in row] for row in pixels]
        self.scene = scene
        self.trace = trace

    def to_png(self):
        return png_bytes(self.pixels, self.width, self.height)

    def save(self, path):
        with open(path, "wb") as f:
            f.write(self.to_png())
        return path

    def _repr_png_(self):  # shows inline in Jupyter
        return self.to_png()

    def __repr__(self):
        return "<pydraw.Image %dx%d, %d entities, %d rules fired>" % (
            self.width, self.height, len(self.scene.get("entities", [])), len(self.trace))
