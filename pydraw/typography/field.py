"""Stroke-font faces, line breaking / fitting, and a vectorised text distance field.

A TextBlock is laid-out text in font units (x right, y up; first line's cap height at y=0, lines go down).
TextBlock.field(u, v) evaluates, for arrays of points in those units:
    sd   signed distance to the ink outline (negative inside the letters), in font units
    cd   distance to the nearest stroke centre line
    ang  direction of that stroke (radians) - for stitches, chalk streaks, tube highlights
    rad  local stroke half-width
Renderers (2D canvas, 3D textures, neon tube geometry, the legibility reader) all read this one field.
"""
import math
import random
import numpy as np
from .fonts import stroke_glyph, CAP, XH, ASC, DESC

# rule: a face = how the shared centre-line strokes are inked. weight = half stroke width (font units);
# contrast = broad-nib thick/thin ratio at nib angle `nib`; slant = shear; serif = auto serifs at stroke ends on
# the baseline / x-height / cap line; jitter = hand wobble; track = extra letter spacing.
FACES = {
    "sans":   dict(weight=.8, contrast=0.0, nib=0, slant=0.0, serif=False, jitter=0.0, track=1.6),
    "bold":   dict(weight=1.35, contrast=0.0, nib=0, slant=0.0, serif=False, jitter=0.0, track=2.0),
    "serif":  dict(weight=1.0, contrast=.7, nib=-8, slant=0.0, serif=True, jitter=0.0, track=1.8),
    "script": dict(weight=1.05, contrast=.75, nib=40, slant=.28, serif=False, jitter=.12, track=.9, tails=True),
    "hand":   dict(weight=.75, contrast=0.0, nib=0, slant=.12, serif=False, jitter=.35, track=1.4),
    "mono":   dict(weight=.6, contrast=0.0, nib=0, slant=0.0, serif=False, jitter=0.0, track=1.6),
}


class Line:
    def __init__(self, text, segs, width, has_desc, has_asc):
        self.text, self.segs, self.width, self.has_desc, self.has_asc = text, segs, width, has_desc, has_asc


def _glyph_segments(ch, x0, face, rng):
    """-> list of (ax, ay, bx, by, r) and the advance, for one glyph at pen position x0 (baseline y=0)."""
    adv, strokes = stroke_glyph(ch)
    w0, con, nib = face["weight"], face["contrast"], math.radians(face["nib"])
    jit = face["jitter"]
    segs = []
    lo = min([p[0] for s in strokes for p in s] or [0])
    for s in strokes:
        pts = [(x0 + x - lo, y) for x, y in s]
        if jit:
            # rule: handwriting = each stroke wobbles a little (smooth per-point offsets) and drifts off the line
            dx, dy = rng.uniform(-jit, jit), rng.uniform(-jit, jit)
            pts = [(x + dx + rng.uniform(-jit, jit) * .5, y + dy + rng.uniform(-jit, jit) * .5) for x, y in pts]
        if len(pts) == 1:
            pts = pts * 2
        for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
            th = math.atan2(by - ay, bx - ax)
            r = w0 * ((1 - con) + con * abs(math.sin(th - nib))) if con else w0
            segs.append([ax, ay, bx, by, max(r, w0 * .28)])
        if face["serif"]:
            for (px, py), (qx, qy) in ((pts[0], pts[1]), (pts[-1], pts[-2])):
                # rule: auto serifs - a thin bar across every stroke end that sits on the baseline, x-height or cap
                # line and leaves it steeply (verticals and diagonals; arcs end off these lines, so they get none)
                slen = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts[:-1], pts[1:]))
                if slen > 1.5 and min(abs(py - h) for h in (0, XH, CAP, ASC, DESC)) < .25 and abs(qy - py) > .8 * abs(qx - px):
                    L = 1.5 + .5 * w0
                    segs.append([px - L, py, px + L, py, w0 * .38])
        if face.get("tails") and s is strokes[-1] and ch.islower() and pts[-1][1] < .3 and ch not in "fgjpqy":
            # rule: script lower case ends in an exit stroke toward the next letter
            px, py = pts[-1]
            segs.append([px, py, px + 1.6, py + 1.0, w0 * .5])
    hi = max([p[0] for s in strokes for p in s] or [adv])
    return segs, (hi - lo) if strokes else adv


def layout_line(text, face, seed=0):
    rng = random.Random(seed)
    x = 0.0
    segs = []
    for i, ch in enumerate(text):
        g, adv = _glyph_segments(ch, x + face["weight"], face, rng)
        segs += g
        x += adv + 2 * face["weight"] + face["track"]
    x -= face["track"]
    sl = face["slant"]
    if sl:
        for s in segs:
            s[0] += sl * s[1]
            s[2] += sl * s[3]
    has_desc = any(c in "gjpqy,;" for c in text)
    has_asc = any(c.isupper() or c.isdigit() or c in "bdfhklt'\"!?" for c in text)
    return Line(text, segs, x + sl * CAP * .5, has_desc, has_asc)


def _balanced_breaks(words, k, wfun):
    """split words into k lines minimising the widest line (DP over break points)"""
    n = len(words)
    best = {}

    def go(i, k):
        if (i, k) in best:
            return best[(i, k)]
        if k == 1:
            r = (wfun(" ".join(words[i:])), [" ".join(words[i:])])
        else:
            r = (1e18, None)
            for j in range(i + 1, n - k + 2):
                w1 = wfun(" ".join(words[i:j]))
                sub = go(j, k - 1)
                if sub[1] is not None and max(w1, sub[0]) < r[0]:
                    r = (max(w1, sub[0]), [" ".join(words[i:j])] + sub[1])
        best[(i, k)] = r
        return r
    return go(0, k)[1]


class TextBlock:
    """Text laid out to fit a box of aspect `aspect` (width / height) as large as possible."""

    LINE = 14.5   # rule: line pitch = cap 10 + descender 3 + 1.5 gap

    def __init__(self, text, face="sans", aspect=3.0, max_lines=5, seed=0, align="center", lines=None):
        self.face_name = face
        self.face = dict(FACES[face]) if isinstance(face, str) else dict(face)
        words = text.split()
        # rule: explicit line breaks ("\n" in the spec, e.g. menu items) are kept as given
        if lines is None and "\n" in text:
            lines = [l.strip() for l in text.split("\n") if l.strip()]
        wf = lambda s: layout_line(s, self.face).width
        cands = []
        if lines is not None:
            cands.append(lines)
        else:
            for k in range(1, min(len(words), max_lines) + 1):
                cands.append(_balanced_breaks(words, k, wf))
        best = None
        for c in cands:
            ls = [layout_line(s, self.face, seed + i) for i, s in enumerate(c)]
            bw = max(l.width for l in ls) + 2 * self.face["weight"]
            bh = self.LINE * (len(ls) - 1) + CAP + (-DESC if ls[-1].has_desc else 0) + 2 * self.face["weight"]
            # rule: text is as big as the box allows; fewer lines win ties (a 10% bonus per line saved)
            sc = min(aspect / bw, 1.0 / bh) * (1 - .06 * (len(ls) - 1))
            if best is None or sc > best[0]:
                best = (sc, ls, bw, bh)
        _, self.lines, self.w, self.h = best
        self.align = align
        segs = []
        for i, l in enumerate(self.lines):
            ox = (self.w - l.width) / 2 if align == "center" else 0.0
            oy = -(CAP + self.face["weight"]) - i * self.LINE
            for s in l.segs:
                segs.append((s[0] + ox, s[1] + oy, s[2] + ox, s[3] + oy, s[4]))
        self.segs = np.array(segs, float) if segs else np.zeros((0, 5))
        # block coordinates: x in [0, w], y in [-h, 0] (y up). Ink bbox for exact centring:
        if len(self.segs):
            r = self.segs[:, 4]
            self.ink = (min(self.segs[:, [0, 2]].min(1) - r), min(self.segs[:, [1, 3]].min(1) - r),
                        max(self.segs[:, [0, 2]].max(1) + r), max(self.segs[:, [1, 3]].max(1) + r))
        else:
            self.ink = (0, -1, 1, 0)
        self._groups()

    def _groups(self):
        """per-glyph-ish spatial buckets of segments for culling"""
        S = self.segs
        self.buckets = []
        if not len(S):
            return
        cx = (S[:, 0] + S[:, 2]) / 2
        cy = (S[:, 1] + S[:, 3]) / 2
        bw = 8.0
        keys = np.floor(cx / bw).astype(int) * 1000 + np.floor(-cy / self.LINE).astype(int)
        for k in np.unique(keys):
            idx = np.nonzero(keys == k)[0]
            ss = S[idx]
            r = ss[:, 4].max()
            box = (min(ss[:, 0].min(), ss[:, 2].min()) - r, min(ss[:, 1].min(), ss[:, 3].min()) - r,
                   max(ss[:, 0].max(), ss[:, 2].max()) + r, max(ss[:, 1].max(), ss[:, 3].max()) + r)
            self.buckets.append((box, ss))

    def fit(self, W, H, pad=.08):
        """-> (scale, ox, oy): block units -> box units, centring the INK in a W x H box (y down from the box top),
        keeping a `pad` fraction margin. box_x = ox + scale * u, box_y = oy - scale * v."""
        x0, y0, x1, y1 = self.ink
        iw, ih = x1 - x0, y1 - y0
        s = min(W * (1 - 2 * pad) / max(iw, 1e-6), H * (1 - 2 * pad) / max(ih, 1e-6))
        ox = W / 2 - s * (x0 + x1) / 2
        oy = H / 2 + s * (y0 + y1) / 2
        return s, ox, oy

    def field(self, u, v, reach=4.0):
        """u, v: arrays (block units). -> sd, cd, ang, rad (arrays). Points farther than `reach` from every
        stroke bucket get sd = cd = reach + 1."""
        u = np.asarray(u, float).ravel()
        v = np.asarray(v, float).ravel()
        n = len(u)
        big = reach + 1.0
        sd = np.full(n, big)
        cd = np.full(n, big)
        ang = np.zeros(n)
        rad = np.zeros(n)
        for (bx0, by0, bx1, by1), ss in self.buckets:
            m = (u > bx0 - reach) & (u < bx1 + reach) & (v > by0 - reach) & (v < by1 + reach)
            if not m.any():
                continue
            idx = np.nonzero(m)[0]
            for c0 in range(0, len(idx), 60000):
                ii = idx[c0:c0 + 60000]
                px, py = u[ii][:, None], v[ii][:, None]
                ax, ay, bx, by, r = (ss[:, k][None, :] for k in range(5))
                dx, dy = bx - ax, by - ay
                L2 = np.maximum(dx * dx + dy * dy, 1e-9)
                t = np.clip(((px - ax) * dx + (py - ay) * dy) / L2, 0, 1)
                ex, ey = px - (ax + t * dx), py - (ay + t * dy)
                d = np.sqrt(ex * ex + ey * ey)
                s_ = d - r
                j = s_.argmin(1)
                rows = np.arange(len(ii))
                sbest = s_[rows, j]
                better = sbest < sd[ii]
                sd[ii] = np.where(better, sbest, sd[ii])
                dmin = d.min(1)
                cd[ii] = np.minimum(cd[ii], dmin)
                angj = np.arctan2(dy[0, j], dx[0, j])
                ang[ii] = np.where(better, angj, ang[ii])
                rad[ii] = np.where(better, ss[j, 4], rad[ii])
        return sd, cd, ang, rad
