"""Writing on the pydraw canvas: carriers drawn with the canvas API, and text laid onto their surfaces.

Hook: compose.draw() calls draw(cv, ctx, inst, concept_draw) for an instance whose entity carries writing.
A known carrier kind is drawn here (its writing surface is then known exactly); any other concept is drawn by its
own function and the writing goes onto the largest flat-coloured rectangle of its pixels (auto surface).
Text pixels are recorded on the canvas (cv.text_stamps) and re-applied after the pixel-art finish, so the
cel-banding / palette pass can never merge letters into the board; things drawn in front still hide them.
"""
import math
import numpy as np
from ..shading import mix, scale
from .field import TextBlock
from .fonts import PIXEL_FONTS
from . import ink as INK


# ------------------------------------------------------------------------------------------------ surfaces
class Planar:
    """an axis-aligned rectangle of the canvas (optionally a slanted parallelogram: `shear` px per px of height)"""

    def __init__(self, x0, y0, x1, y1, shear=0.0):
        self.x0, self.y0, self.x1, self.y1, self.shear = x0, y0, x1, y1, shear
        self.W, self.H = x1 - x0, y1 - y0

    def region(self):
        return self.x0 - abs(self.shear) * self.H - 1, self.y0 - 1, self.x1 + abs(self.shear) * self.H + 1, self.y1 + 1

    def inv(self, x, y):
        t = y - self.y0
        s = x - self.x0 - self.shear * (self.H - t)
        ok = (s >= 0) & (s <= self.W) & (t >= 0) & (t <= self.H)
        return s, t, ok, np.ones_like(s)


class Cylinder:
    """the front of an upright cylinder (mug, cake) seen a little from above: horizontal lines of writing curve
    down at the middle (rule: e = ry/rx of the rim ellipse), letters shrink and darken toward the sides"""

    def __init__(self, cx, ytop, ybot, R, e, arc=1.05):
        self.cx, self.ytop, self.ybot, self.R, self.e, self.arc = cx, ytop, ybot, R, e, arc
        self.W, self.H = 2 * R * arc, ybot - ytop

    def region(self):
        return self.cx - self.R, self.ytop - self.e * self.R, self.cx + self.R, self.ybot + 1

    def inv(self, x, y):
        q = np.clip((x - self.cx) / self.R, -.999, .999)
        ph = np.arcsin(q)
        s = self.R * (ph + self.arc)
        t = y - self.ytop + self.e * self.R * (1 - np.cos(ph)) - self.e * self.R * .0
        ok = (np.abs(ph) <= self.arc) & (t >= 0) & (t <= self.H)
        return s, t, ok, np.cos(ph) ** .5


# ------------------------------------------------------------------------------------------------ text raster
def _bitmap_layout(text, font_name, W, H, case=None, align="center"):
    """lay out a pixel font in a W x H flat box; -> (mask HxW bool, cap px) or None if it can't fit"""
    f = PIXEL_FONTS[font_name]
    words = text.split()
    lines_given = [l.strip() for l in text.split("\n") if l.strip()] if "\n" in text else None
    from .field import _balanced_breaks
    best = None
    cands = [lines_given] if lines_given else [_balanced_breaks(words, k, f.width) for k in range(1, min(len(words), 5) + 1)]
    for ls in cands:
        lw = max(f.width(l) for l in ls)
        lh = len(ls) * (f.cap + max(1, f.rows - f.cap) + 1) - 1
        if lw <= W and lh <= H:
            if best is None or len(ls) < len(best):
                best = ls
    if best is None:
        return None
    ls = best
    pitch = f.cap + max(1, f.rows - f.cap) + 1
    desc_last = any(c in "gjpqy,;" for c in ls[-1]) and f.case
    tot = len(ls) * pitch - (pitch - f.cap) + (f.rows - f.cap if desc_last else 0)
    mask = np.zeros((int(math.ceil(H)) + 2, int(math.ceil(W)) + 2), bool)
    y = int(round((H - tot) / 2))
    for l in ls:
        lw = f.width(l)
        x = int(round((W - lw) / 2)) if align == "center" else 1
        for ch in l:
            g = f.glyph(ch)
            if g is None:
                x += f.space + f.tracking
                continue
            for gy, row in enumerate(g):
                for gx, b in enumerate(row):
                    if b and 0 <= y + gy < mask.shape[0] and 0 <= x + gx < mask.shape[1]:
                        mask[y + gy, x + gx] = True
            x += len(g[0]) + f.tracking
        y += pitch
    return mask, f.cap


def _apply_case(t, case):
    return t.upper() if case == "upper" else t.lower() if case == "lower" else t


def write(cv, ctx, surf, spec, carrier_id, surface_rgb=None, pad=.1, ink=None, material=None, face=None, seed=0):
    """lay `spec` text onto surface `surf` of canvas `cv`; records stamps for the post-finish re-apply"""
    import os
    if os.environ.get("PYDRAW_TEXT", "1") == "0":
        return None   # (legibility bench: the same picture without its writing)
    text = _apply_case(spec["text"], spec.get("case"))
    material = material or spec.get("material", "painted")
    face = face or spec.get("face", "bold")
    crisp = cv.ss == 1
    x0, y0, x1, y1 = [int(v) for v in surf.region()]
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(cv.w - 1, x1), min(cv.h - 1, y1)
    if x1 <= x0 or y1 <= y0:
        return None
    ys, xs = np.mgrid[y0:y1 + 1, x0:x1 + 1]
    xs, ys = xs.ravel().astype(float) + .5, ys.ravel().astype(float) + .5
    s, t, ok, kshade = surf.inv(xs, ys)
    if carrier_id is not None:
        ids = np.array([cv.ids[int(yy)][int(xx)] for xx, yy in zip(xs, ys)])
        ok &= ids == carrier_id   # rule: writing only lands on the carrier's own pixels
    if material == "neon":
        ok = (s >= -surf.W * .15) & (s <= surf.W * 1.15) & (t >= -surf.H * .3) & (t <= surf.H * 1.3)
        if carrier_id is not None:
            ok &= ids == carrier_id
    if not ok.any():
        return None
    xs, ys, s, t, kshade = xs[ok], ys[ok], s[ok], t[ok], kshade[ok]
    base = np.array([cv.px[int(yy)][int(xx)] for xx, yy in zip(xs, ys)], float)
    if surface_rgb is None:
        surface_rgb = tuple(np.median(base, 0))
    inkc = ink or INK.default_ink(material, surface_rgb, spec.get("color"))
    Ld = getattr(ctx.L, "d", (-.5, -.7, .5))
    lx, ly = Ld[0], Ld[1]
    ln = math.hypot(lx, ly) or 1
    lx, ly = lx / ln, ly / ln
    W, H = surf.W, surf.H
    blk = TextBlock(text, face, aspect=W / max(H, 1e-6), seed=seed, align=spec.get("align", "center"))
    sc, ox, oy = blk.fit(W, H, pad=pad)
    cap_px = sc * 10
    f = {"x": xs, "y": ys}
    use_bitmap = crisp and cap_px < 11 and material != "neon" or (crisp and cap_px < 7)
    trace_note = ""
    if use_bitmap:
        # rule (pixel art): small writing uses the hand-made pixel fonts, the largest one that fits; bold faces use
        # the bold cut. Distances for the material come from the bitmap's distance transform.
        from scipy import ndimage
        bold = face in ("bold",)
        mk = None
        for fn in (("large_bold" if bold else "large"), ("small_bold" if bold else "small"), "small", ("tiny_bold" if bold else "tiny"), "tiny"):
            mk = _bitmap_layout(text, fn, W * (1 - pad), H * (1 - pad), align=spec.get("align", "center"))
            if mk is not None:
                break
        if mk is None:
            return None
        mask, cap_px = mk
        offx, offy = (W - W * (1 - pad)) / 2, (H - H * (1 - pad)) / 2
        din = ndimage.distance_transform_edt(mask)
        dout = ndimage.distance_transform_edt(~mask)
        sdg = np.where(mask, -din + .5, dout - .5)

        def samp(ss, tt):
            ix = np.clip(np.floor(ss - offx).astype(int), 0, mask.shape[1] - 1)
            iy = np.clip(np.floor(tt - offy).astype(int), 0, mask.shape[0] - 1)
            inside = (ss - offx >= 0) & (ss - offx < mask.shape[1]) & (tt - offy >= 0) & (tt - offy < mask.shape[0])
            return np.where(inside, sdg[iy, ix], 9.0)
        f["sd"] = samp(s, t)
        f["sdl"] = samp(s + lx, t + ly)
        f["sdd"] = samp(s - lx, t - ly)
        f["cd"] = np.maximum(f["sd"] + .6, 0)
        f["ang"] = np.full(len(s), .8)
        f["rad"] = np.full(len(s), .7)
        trace_note = "pixel font %s" % fn
    else:
        u = (s - ox) / sc
        v = (oy - t) / sc
        reach = 6.0 if material != "neon" else 3.0 + 30.0 / max(sc, .1)
        sd, cd, ang, rad = blk.field(u, v, reach=reach)
        step = max(1.0, min(2.5, cap_px * .07))
        f["sd"], f["cd"], f["ang"], f["rad"] = sd * sc, cd * sc, ang, rad * sc
        if material in ("carved", "engraved", "embossed", "icing"):
            f["sdl"] = blk.field(u + lx * step / sc, v - ly * step / sc)[0] * sc
            f["sdd"] = blk.field(u - lx * step / sc, v + ly * step / sc)[0] * sc
        else:
            f["sdl"] = f["sdd"] = f["sd"]
        trace_note = "stroke face %s" % face
    out, a = INK.composite(material, f, base, inkc, crisp=crisp, seed=seed)
    if isinstance(surf, Cylinder) and material != "neon":
        # rule: writing on a cylinder darkens toward the sides like the body under it
        out = np.where(a[:, None] > 0, out * (.72 + .28 * kshade[:, None]), out)
    changed = np.abs(out - base).sum(1) > 1.5
    stamps = getattr(cv, "text_stamps", None)
    if stamps is None:
        cv.text_stamps = stamps = []
    for xx, yy, c, ch in zip(xs, ys, out, changed):
        if ch:
            if cv.ss != 1:
                # smooth renderer: no pixel finish follows, the writing goes straight in
                p = cv.px[int(yy)][int(xx)]
                p[0], p[1], p[2] = c[0], c[1], c[2]
            # rule (pixel art): the writing is NOT put in yet - the cel-band / palette pass must see the carrier
            # without it (else letters re-cluster the whole object's colours); restamp() adds it afterwards
            stamps.append((int(xx), int(yy), (float(c[0]), float(c[1]), float(c[2])), carrier_id))
    return {"cap_px": cap_px, "note": trace_note, "ink": inkc, "material": material, "face": face}


def restamp(cv, trace=None):
    """after pixelart.finish: put the writing back exactly where its carrier is still visible"""
    st = getattr(cv, "text_stamps", None)
    if not st:
        return
    n = 0
    for x, y, c, cid in st:
        if cid is None or cv.ids[y][x] == cid:
            p = cv.px[y][x]
            p[0], p[1], p[2] = c
            n += 1
    if trace is not None:
        trace.append("typography: re-applied %d writing pixels after the pixel finish" % n)


# ------------------------------------------------------------------------------------------------ drawing helpers
def rrect(x0, y0, x1, y1, r, n=4):
    r = max(0.0, min(r, (x1 - x0) / 2, (y1 - y0) / 2))
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def _wood(base, x, y, seed=0):
    from ..shading import noise
    g = noise(x * .08, y * .9, seed) * .6 + noise(x * .02, y * .25, seed + 1) * .4
    k = .82 + .3 * g
    if (int(y) % 9) == 0:
        k *= .8   # rule: plank seams every few pixels
    return (base[0] * k, base[1] * k, base[2] * k)


def _cyl_col(L, base, cx, R):
    """rule: a cylinder lit from the light's side: a gentle value ramp (no hue shift, which bands into stripes)"""
    lx = L.d[0]
    def f(x, y):
        q = max(-1, min(1, (x - cx) / max(R, 1e-6)))
        lit = max(0.0, q * lx + math.sqrt(max(0, 1 - q * q)) * .6)
        k = .7 + .38 * min(1.0, lit)
        return (min(255, base[0] * k), min(255, base[1] * k), min(255, base[2] * k))
    return f


# ------------------------------------------------------------------------------------------------ carriers
def _sign(cv, ctx, it, spec):
    L, x, y, h, w = ctx.L, it.x, it.y, it.h, it.w
    word = (it.word or "")
    wood = "wood" in word or spec.get("material") == "carved" or not it.color
    c = (178, 122, 70) if not it.color else None
    if it.color:
        from ..kit import color_of
        c = color_of(it)
    post = (120, 80, 45)
    pw = max(1.2, w * .045)
    bt, bb = y - h, y - h * .42
    # rule: a standalone sign = a board on two posts; the board is the top 58% (writing surface + frame)
    for px_ in (x - w * .32, x + w * .32) if not getattr(it, "mounted", False) else ():   # (night: a mounted sign has no posts)
        cv.poly([(px_ - pw, bt + h * .1), (px_ + pw, bt + h * .1), (px_ + pw, y), (px_ - pw, y)], L.shade(post, -.3, 0, .9))
    fr = max(1.5, w * .045)
    cv.poly(rrect(x - w * .5, bt, x + w * .5, bb, w * .03), L.shade(scale(c, .62), 0, 0, 1))
    if wood:
        col = lambda xx, yy: L.shade(_wood(c, xx - x, yy - bt, 3), 0, 0, 1)
    else:
        col = L.shade(c, 0, 0, 1)
    cv.poly(rrect(x - w * .5 + fr, bt + fr, x + w * .5 - fr, bb - fr, w * .02), col)
    # nail heads at the corners
    for dx in (-1, 1):
        for yy in (bt + fr * 2, bb - fr * 2):
            cv.ellipse(x + dx * (w * .5 - fr * 2), yy, max(.6, w * .012), max(.6, w * .012), (70, 60, 50))
    return Planar(x - w * .5 + fr * 2.2, bt + fr * 1.6, x + w * .5 - fr * 2.2, bb - fr * 1.6), c


def _street(cv, ctx, it, spec):
    L, x, y, h, w = ctx.L, it.x, it.y, it.h, it.w
    from ..kit import color_of
    c = color_of(it) if it.color else (30, 120, 70)
    pw = max(1.2, w * .035)
    cv.poly([(x - pw, y - h * .9), (x + pw, y - h * .9), (x + pw, y), (x - pw, y)],
            lambda xx, yy: L.shade((150, 156, 166), (xx - x) / pw, 0, .8))
    cv.ellipse(x, y - h * .91, pw * 1.4, pw * .8, (120, 126, 136))
    bh = w * .3
    bt = y - h
    cv.poly(rrect(x - w * .5, bt, x + w * .5, bt + bh, bh * .12), (245, 245, 240))
    b = max(1.0, bh * .07)
    cv.poly(rrect(x - w * .5 + b, bt + b, x + w * .5 - b, bt + bh - b, bh * .1), L.shade(c, 0, 0, 1))
    cv.poly([(x - pw * 1.6, bt + bh), (x + pw * 1.6, bt + bh), (x + pw * 1.6, bt + bh + pw * 2), (x - pw * 1.6, bt + bh + pw * 2)], (110, 115, 125))
    return Planar(x - w * .5 + b * 2.5, bt + b * 2, x + w * .5 - b * 2.5, bt + bh - b * 2), c


def _neon(cv, ctx, it, spec):
    L, x, y, h, w = ctx.L, it.x, it.y, it.h, it.w
    # rule: a neon sign hangs on a dark brick wall; the wall fills the carrier box so the glow has something to light
    x0, x1, y0, y1 = x - w * .5, x + w * .5, y - h, y
    bw_, bh_ = max(3.0, w * .07), max(2.0, w * .035)

    def brick(xx, yy):
        row = int((yy - y0) // bh_)
        off = (row % 2) * bw_ * .5
        mort = ((yy - y0) % bh_) < 1 or ((xx - x0 + off) % bw_) < 1
        k = .55 if mort else .85 + .15 * ((int((xx - x0 + off) // bw_) * 7 + row * 13) % 5) / 5
        return (70 * k, 38 * k, 36 * k)
    cv.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], brick)
    # backboard: dark panel with a neon border tube drawn by write() (second colour)
    m = w * .06
    cv.poly(rrect(x0 + m, y0 + h * .12, x1 - m, y1 - h * .12, w * .04), (22, 20, 28))
    return Planar(x0 + m * 1.6, y0 + h * .2, x1 - m * 1.6, y1 - h * .2), (22, 20, 28)


def _banner(cv, ctx, it, spec):
    L, x, y, h, w = ctx.L, it.x, it.y, it.h, it.w
    from ..kit import color_of
    c = color_of(it) if it.color else (200, 40, 50)
    pw = max(1.2, w * .018)
    for px_ in (x - w * .48, x + w * .48):
        cv.poly([(px_ - pw, y - h), (px_ + pw, y - h), (px_ + pw, y), (px_ - pw, y)], L.shade((120, 85, 50), -.2, 0, .9))
        cv.ellipse(px_, y - h, pw * 1.6, pw * 1.6, (220, 180, 60))
    ct, cb = y - h * .93, y - h * .5
    # rule: cloth banner = straight top on a rope, bottom edge with a gentle wave, soft vertical folds
    pts = [(x - w * .46, ct), (x + w * .46, ct)]
    for k in range(21):
        t = 1 - k / 20
        xx = x - w * .46 + w * .92 * t
        pts.append((xx, cb + h * .02 * math.sin(t * math.pi * 3)))
    cv.poly(pts, lambda xx, yy: L.shade(c, .25 * math.sin((xx - x) / w * 18), 0, 1))
    cv.capsule(x - w * .48, ct, x + w * .48, ct, max(.6, pw * .5), (230, 220, 190))
    return Planar(x - w * .43, ct + h * .03, x + w * .43, cb - h * .02), c


def _billboard(cv, ctx, it, spec):
    L, x, y, h, w = ctx.L, it.x, it.y, it.h, it.w
    from ..kit import color_of
    c = color_of(it) if it.color else (250, 205, 60)
    pw = max(1.5, w * .03)
    for px_ in (x - w * .25, x + w * .25):
        cv.poly([(px_ - pw, y - h * .5), (px_ + pw, y - h * .5), (px_ + pw, y), (px_ - pw, y)], L.shade((120, 126, 136), -.3, 0, .9))
    bt, bb = y - h, y - h * .42
    cv.poly([(x - w * .5, bt), (x + w * .5, bt), (x + w * .5, bb), (x - w * .5, bb)], (230, 230, 228))
    b = max(1.0, w * .02)
    cv.poly([(x - w * .5 + b, bt + b), (x + w * .5 - b, bt + b), (x + w * .5 - b, bb - b), (x - w * .5 + b, bb - b)],
            lambda xx, yy: mix(L.shade(c, 0, 0, 1), L.shade(scale(c, .75), 0, 0, 1), (yy - bt) / (bb - bt)))
    cv.poly([(x - w * .45, bb + h * .02), (x + w * .45, bb + h * .02), (x + w * .45, bb + h * .045), (x - w * .45, bb + h * .045)], (90, 95, 105))
    return Planar(x - w * .5 + b * 3, bt + b * 3, x + w * .5 - b * 3, bb - b * 3), c


def _poster(cv, ctx, it, spec):
    L, x, y, h, w = ctx.L, it.x, it.y, it.h, it.w
    from ..kit import color_of
    word = it.word or ""
    movie = any(k in word for k in ("movie", "film", "cinema"))
    c = color_of(it) if it.color else ((25, 22, 48) if movie else (240, 234, 220))
    x0, x1, y0, y1 = x - w * .5, x + w * .5, y - h, y
    cv.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], (245, 243, 236))
    b = max(1.0, w * .04)
    ix0, ix1, iy0, iy1 = x0 + b, x1 - b, y0 + b, y1 - b
    # rule: a poster = an illustration (sky gradient + a motif) with the title in a band; movie posters are dark
    top, bot = (c, scale(c, .45)) if movie else ((110, 170, 225), (245, 190, 120))
    cv.poly([(ix0, iy0), (ix1, iy0), (ix1, iy1), (ix0, iy1)], lambda xx, yy: mix(top, bot, (yy - iy0) / (iy1 - iy0)))
    seed = sum(map(ord, spec["text"]))
    import random
    r = random.Random(seed)
    if movie:
        for _ in range(int(w * h / 60)):
            sx, sy = r.uniform(ix0, ix1), r.uniform(iy0, iy0 + (iy1 - iy0) * .6)
            cv.ellipse(sx, sy, .5, .5, (255, 250, 220))
        # comet / light streak motif
        cx_, cy_ = x + w * .18, y0 + h * .3
        for k in range(12):
            t = k / 11
            cv.capsule(cx_ - w * .45 * t, cy_ - h * .15 * t, cx_ - w * .45 * t, cy_ - h * .15 * t, max(.6, w * .05 * (1 - t)),
                       mix((255, 245, 200), (120, 180, 255), t), alpha=.8 - .6 * t)
        cv.ellipse(cx_, cy_, w * .05, w * .05, (255, 252, 235))
        cv.poly([(ix0, y0 + h * .62), (x - w * .1, y0 + h * .5), (x + w * .15, y0 + h * .58), (ix1, y0 + h * .48), (ix1, y0 + h * .66), (ix0, y0 + h * .66)], (12, 10, 25))
    else:
        cv.ellipse(x, y0 + h * .4, w * .2, w * .2, (255, 225, 120))
        cv.poly([(ix0, y0 + h * .62), (x - w * .15, y0 + h * .42), (x + w * .05, y0 + h * .55), (x + w * .25, y0 + h * .45), (ix1, y0 + h * .6), (ix1, y0 + h * .66), (ix0, y0 + h * .66)], (70, 110, 90))
    band = (12, 10, 25) if movie else (250, 248, 240)
    cv.poly([(ix0, y0 + h * .66), (ix1, y0 + h * .66), (ix1, iy1), (ix0, iy1)], band)
    if not movie:
        spec.setdefault("color", None)
    return Planar(ix0 + b * .5, y0 + h * .68, ix1 - b * .5, iy1 - b * .4), band


def _chalkboard(cv, ctx, it, spec):
    L, x, y, h, w = ctx.L, it.x, it.y, it.h, it.w
    white = spec.get("kind") == "whiteboard"
    wood = (150, 100, 58)
    lw_ = max(1.2, w * .045)
    # rule: an A-frame sandwich board: two splayed legs, wooden frame, dark slate (chalk) or white board (marker)
    cv.capsule(x - w * .42, y - h * .1, x - w * .5, y, lw_, L.shade(scale(wood, .8), -.3, 0, .9))
    cv.capsule(x + w * .42, y - h * .1, x + w * .5, y, lw_, L.shade(scale(wood, .8), .3, 0, .9))
    x0, x1, y0, y1 = x - w * .46, x + w * .46, y - h, y - h * .1
    cv.poly(rrect(x0, y0, x1, y1, w * .03), L.shade(wood, 0, 0, 1))
    b = max(1.5, w * .055)
    slate = (245, 246, 244) if white else (38, 58, 50)
    from ..shading import noise
    cv.poly([(x0 + b, y0 + b), (x1 - b, y0 + b), (x1 - b, y1 - b), (x0 + b, y1 - b)],
            (lambda xx, yy: scale(slate, .92 + .12 * noise(xx * .15, yy * .15, 5))) if not white else slate)
    if not white:
        # rule: old chalk smudges make it read as a real chalkboard
        for k in range(3):
            cv.ellipse(x0 + b + (x1 - x0) * (.2 + .3 * k), y0 + (y1 - y0) * (.3 + .2 * (k % 2)), w * .12, h * .04, (75, 95, 88), alpha=.25)
    if white:
        spec["material"] = spec.get("material") if spec.get("material") != "chalk" else "marker"
    return Planar(x0 + b * 1.6, y0 + b * 1.4, x1 - b * 1.6, y1 - b * 1.4), slate


def _mug(cv, ctx, it, spec):
    L, x, y, h, w = ctx.L, it.x, it.y, it.h, it.w
    from ..kit import color_of
    c = color_of(it) if it.color else (240, 238, 232)
    f = -1 if it.facing == "left" else 1
    R = h * .44
    bx = x - f * w * .1
    e = .26
    top, bot = y - h + R * e, y - R * e * .6
    # handle first (behind the body edge)
    hr = max(1.2, h * .07)
    pts = [(bx + f * R * .85, top + h * .18), (bx + f * (R + h * .2), top + h * .2), (bx + f * (R + h * .26), top + h * .4),
           (bx + f * (R + h * .17), top + h * .62), (bx + f * R * .85, top + h * .66)]
    for a, b in zip(pts, pts[1:]):
        cv.capsule(a[0], a[1], b[0], b[1], hr, L.shade(c, f * .6, -.2, .7))
    cv.ellipse(bx, bot, R, R * e, _cyl_col(L, scale(c, .9), bx, R))
    cv.poly([(bx - R, top), (bx + R, top), (bx + R, bot), (bx - R, bot)], _cyl_col(L, c, bx, R))
    cv.ellipse(bx, top, R, R * e, L.shade(scale(c, .95), 0, -1, .4))
    cv.ellipse(bx, top + R * e * .15, R * .86, R * e * .78, (70, 42, 28))   # coffee
    return Cylinder(bx, top + R * e * .9 + h * .04, bot - h * .06, R, e, arc=.95), c


def _cake(cv, ctx, it, spec):
    L, x, y, h, w = ctx.L, it.x, it.y, it.h, it.w
    from ..kit import color_of
    c = color_of(it) if it.color else (250, 232, 236)
    R = w * .45
    e = .3
    top, bot = y - h * .72, y - R * e * .4
    plate = (235, 238, 242)
    cv.ellipse(x, y - R * e * .35, R * 1.12, R * e * 1.05, L.shade(plate, 0, -.8, .6))
    cv.ellipse(x, bot, R, R * e, _cyl_col(L, scale(c, .92), x, R))
    cv.poly([(x - R, top), (x + R, top), (x + R, bot), (x - R, bot)], _cyl_col(L, c, x, R))
    cv.ellipse(x, top, R, R * e, L.shade(scale(c, 1.03), 0, -1, .5))
    # rule: frosting rim of piped beads + drips; candles if it is a birthday cake
    trim = (240, 110, 150) if sum(c) > 600 else (255, 250, 250)
    n = 14
    for k in range(n + 1):
        a = math.pi * k / n
        bx_, by_ = x + R * .96 * math.cos(a), top + R * e * .96 * math.sin(a)
        cv.ellipse(bx_, by_, max(.8, R * .07), max(.8, R * .06), L.shade(trim, math.cos(a) * .5, -.4, .8))
        cv.ellipse(bx_, bot - R * e * math.sin(a) * 0 + R * e * math.sin(a) * .0, 0, 0, trim)
    for k in range(n + 1):
        a = math.pi * k / n
        cv.ellipse(x + R * .99 * math.cos(a), bot + R * e * math.sin(a) * .95 - R * .02, max(.8, R * .06), max(.8, R * .05), L.shade(trim, math.cos(a) * .5, .2, .8))
    if "birthday" in (it.word or "") or "birthday" in spec["text"].lower() or True:
        cols = [(250, 120, 160), (120, 190, 250), (250, 220, 90), (150, 220, 140)]
        for k, dx in enumerate((-.5, -.17, .17, .5)):
            cx_ = x + R * dx
            cy_ = top + R * e * .1 * (1 - abs(dx))
            ch = h * .2
            cv.poly([(cx_ - R * .035, cy_ - ch), (cx_ + R * .035, cy_ - ch), (cx_ + R * .035, cy_), (cx_ - R * .035, cy_)], cols[k])
            cv.ellipse(cx_, cy_ - ch - h * .04, R * .035, h * .045, (255, 200, 80))
            cv.ellipse(cx_, cy_ - ch - h * .035, R * .018, h * .022, (255, 250, 220))
    return Cylinder(x, top + R * e * 1.0 + h * .03, bot - h * .02, R, e, arc=1.0), c


def _book(cv, ctx, it, spec):
    L, x, y, h, w = ctx.L, it.x, it.y, it.h, it.w
    from ..kit import color_of
    c = color_of(it) if it.color else (30, 80, 120)
    x0, x1, y0, y1 = x - w * .5, x + w * .5, y - h, y
    sp = w * .12
    # rule: a standing hardback seen from the front: page block edge at the right, spine shadow at the left,
    # a framed title panel in the upper half and a simple motif below
    cv.poly([(x0 + sp * .4, y0 + h * .01), (x1, y0 + h * .01), (x1, y1), (x0 + sp * .4, y1)], (240, 232, 210))
    cv.poly([(x0, y0), (x1 - w * .04, y0), (x1 - w * .04, y1), (x0, y1)], L.shade(c, 0, 0, 1))
    cv.poly([(x0, y0), (x0 + sp, y0), (x0 + sp, y1), (x0, y1)], L.shade(scale(c, .75), -.6, 0, .8))
    cv.capsule(x0 + sp, y0, x0 + sp, y1, max(.5, w * .01), scale(c, .5))
    gold = (225, 185, 90)
    b = w * .08
    px0, px1, py0, py1 = x0 + sp + b * .6, x1 - w * .04 - b * .6, y0 + h * .1, y0 + h * .48
    lwid = max(.6, w * .012)
    for (a1, a2) in (((px0, py0), (px1, py0)), ((px1, py0), (px1, py1)), ((px1, py1), (px0, py1)), ((px0, py1), (px0, py0))):
        cv.capsule(a1[0], a1[1], a2[0], a2[1], lwid, gold)
    tl = spec["text"].lower()
    my = y0 + h * .72
    if any(k in tl for k in ("ocean", "sea", "wave", "water", "tide")):
        for k in range(3):
            yy = my + k * h * .06
            pts = [(px0 + (px1 - px0) * t / 12, yy + h * .018 * math.sin(t * 1.4)) for t in range(13)]
            for a1, a2 in zip(pts, pts[1:]):
                cv.capsule(a1[0], a1[1], a2[0], a2[1], max(.6, w * .015), (150, 200, 230))
    else:
        cv.ellipse((px0 + px1) / 2, my, w * .12, w * .12, gold)
        cv.ellipse((px0 + px1) / 2, my, w * .08, w * .08, L.shade(c, 0, 0, 1))
    if not spec.get("material") or spec.get("material") == "printed":
        spec["material"] = "gold" if not spec.get("color") else "printed"
    return Planar(px0 + lwid * 2.5, py0 + lwid * 2.5, px1 - lwid * 2.5, py1 - lwid * 2.5), c


def _shirt(cv, ctx, it, spec):
    L, x, y, h, w = ctx.L, it.x, it.y, it.h, it.w
    from ..kit import color_of
    c = color_of(it) if it.color else (245, 245, 242)
    hw = w * .5
    top = y - h * .92
    # hanger
    cv.capsule(x, top - h * .07, x, top - h * .02, max(.6, w * .012), (150, 150, 160))
    cv.capsule(x - hw * .5, top + h * .02, x, top - h * .03, max(.6, w * .012), (150, 150, 160))
    cv.capsule(x + hw * .5, top + h * .02, x, top - h * .03, max(.6, w * .012), (150, 150, 160))
    # rule: t-shirt silhouette - body, two short sleeves angled out, a round neck
    body = [(x - hw * .62, top + h * .04), (x - hw * .2, top), (x + hw * .2, top), (x + hw * .62, top + h * .04),
            (x + hw * .62, y), (x - hw * .62, y)]
    sl = [(x - hw * .62, top + h * .04), (x - hw * 1.0, top + h * .2), (x - hw * .82, top + h * .34), (x - hw * .62, top + h * .27)]
    sr = [(2 * x - a, b) for a, b in sl]
    from ..shading import noise
    fab = lambda xx, yy: L.shade(c, (xx - x) / hw * .2, 0, 1)
    cv.poly(sl, lambda xx, yy: L.shade(scale(c, .9), -.4, 0, .9))
    cv.poly(sr, lambda xx, yy: L.shade(scale(c, .9), .4, 0, .9))
    cv.poly(body, fab)
    cv.ellipse(x, top + h * .005, hw * .22, h * .06, scale(c, .6))
    cv.ellipse(x, top - h * .01, hw * .2, h * .05, (235, 230, 225) if sum(c) < 500 else (120, 115, 120))
    return Planar(x - hw * .5, top + h * .2, x + hw * .5, top + h * .62), c


def _storefront(cv, ctx, it, spec):
    L, x, y, h, w = ctx.L, it.x, it.y, it.h, it.w
    from ..kit import color_of
    c = color_of(it) if it.color else (180, 70, 60)
    x0, x1, y0, y1 = x - w * .5, x + w * .5, y - h, y
    cv.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], L.shade(c, 0, 0, 1))
    # cornice
    cv.poly([(x0 - w * .02, y0), (x1 + w * .02, y0), (x1 + w * .02, y0 + h * .05), (x0 - w * .02, y0 + h * .05)], L.shade((230, 225, 210), 0, -.5, .9))
    # sign board
    sb0, sb1 = y0 + h * .08, y0 + h * .3
    cv.poly([(x0 + w * .06, sb0), (x1 - w * .06, sb0), (x1 - w * .06, sb1), (x0 + w * .06, sb1)], (35, 45, 40))
    # awning stripes
    aw0, aw1 = sb1 + h * .03, sb1 + h * .16
    for k in range(10):
        xa, xb = x0 + w * .04 + (w * .92) * k / 10, x0 + w * .04 + (w * .92) * (k + 1) / 10
        cv.poly([(xa, aw0), (xb, aw0), (xb + w * .01, aw1), (xa + w * .01, aw1)], (245, 242, 235) if k % 2 else (200, 50, 60))
    # window + door
    wy0 = aw1 + h * .04
    cv.poly([(x0 + w * .08, wy0), (x + w * .1, wy0), (x + w * .1, y1 - h * .08), (x0 + w * .08, y1 - h * .08)], (60, 80, 100))
    gx0, gx1, gy0, gy1 = x0 + w * .1, x + w * .08, wy0 + h * .02, y1 - h * .1
    cv.poly([(gx0, gy0), (gx1, gy0), (gx1, gy1), (gx0, gy1)], (120, 165, 195))
    # rule: shop glass = a sky reflection with one bright diagonal streak, and a shelf of goods behind it
    cv.poly([(gx0 + (gx1 - gx0) * .15, gy0), (gx0 + (gx1 - gx0) * .35, gy0), (gx0 + (gx1 - gx0) * .05, gy1), (gx0, gy1), (gx0, gy1 - (gy1 - gy0) * .2)], (175, 210, 230))
    for k in range(5):
        cv.ellipse(gx0 + (gx1 - gx0) * (.15 + .18 * k), gy1 - (gy1 - gy0) * .25, (gx1 - gx0) * .07, (gy1 - gy0) * .08, ((220, 170, 90), (190, 120, 70), (240, 200, 120))[k % 3])
    cv.poly([(gx0, gy1 - (gy1 - gy0) * .17), (gx1, gy1 - (gy1 - gy0) * .17), (gx1, gy1 - (gy1 - gy0) * .12), (gx0, gy1 - (gy1 - gy0) * .12)], (150, 100, 60))
    cv.poly([(x + w * .2, wy0), (x1 - w * .1, wy0), (x1 - w * .1, y1), (x + w * .2, y1)], (90, 55, 40))
    cv.ellipse(x + w * .23, (wy0 + y1) / 2, w * .012, w * .012, (220, 190, 90))
    spec.setdefault("color", None)
    if not spec.get("color") and spec.get("material") in (None, "painted"):
        spec["material"] = "gold"
    return Planar(x0 + w * .09, sb0 + h * .015, x1 - w * .09, sb1 - h * .015), (35, 45, 40)


def _gravestone(cv, ctx, it, spec):
    L, x, y, h, w = ctx.L, it.x, it.y, it.h, it.w
    stone = (150, 150, 148)
    from ..shading import noise
    x0, x1, y0 = x - w * .45, x + w * .45, y - h
    R = w * .45
    pts = [(x0, y)] + [(x + R * math.cos(math.pi - math.pi * k / 16), y0 + R - R * math.sin(math.pi - math.pi * k / 16) * .9) for k in range(17)] + [(x1, y)]
    cv.poly(pts, lambda xx, yy: L.shade(scale(stone, .9 + .15 * noise(xx * .2, yy * .2, 7)), (xx - x) / w * .3, 0, 1))
    cv.ellipse(x, y, w * .55, h * .05, (80, 120, 60))
    return Planar(x0 + w * .1, y0 + h * .25, x1 - w * .1, y - h * .2), stone


def _card(cv, ctx, it, spec):
    L, x, y, h, w = ctx.L, it.x, it.y, it.h, it.w
    from ..kit import color_of
    c = color_of(it) if it.color else (252, 248, 236)
    x0, x1, y0, y1 = x - w * .5, x + w * .5, y - h, y
    cv.poly([(x0 + w * .06, y0 + h * .02), (x1 + w * .02, y0 + h * .03), (x1 + w * .02, y1), (x0 + w * .06, y1)], scale(c, .8))
    cv.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], L.shade(c, 0, 0, 1))
    return Planar(x0 + w * .08, y0 + h * .1, x1 - w * .08, y1 - h * .1), c


CARRIERS2D = {"sign": _sign, "plaque": _sign, "generic": _sign, "street": _street, "neon": _neon, "banner": _banner,
              "billboard": _billboard, "poster": _poster, "chalkboard": _chalkboard, "whiteboard": _chalkboard,
              "mug": _mug, "cake": _cake, "book": _book, "shirt": _shirt, "storefront": _storefront,
              "gravestone": _gravestone, "card": _card}


def auto_surface(cv, cid, bbox):
    """the largest rectangle of the object's own pixels whose colour stays close to its dominant colour
    (maximal-rectangle-in-histogram over a mask) -> Planar or None"""
    x0, y0, x1, y1 = [int(v) for v in bbox]
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(cv.w - 1, x1), min(cv.h - 1, y1)
    if x1 - x0 < 4 or y1 - y0 < 4:
        return None
    ids = np.array([row[x0:x1 + 1] for row in cv.ids[y0:y1 + 1]])
    px = np.array([[p for p in row[x0:x1 + 1]] for row in cv.px[y0:y1 + 1]], float)
    mine = ids == cid
    if mine.sum() < 20:
        return None
    med = np.median(px[mine], 0)
    m = mine & (np.abs(px - med).sum(-1) < 110)   # rule: tolerate the object's own shading
    H, W = m.shape
    hist = np.zeros(W, int)
    best = (0, None)
    for yy in range(H):
        hist = np.where(m[yy], hist + 1, 0)
        st = []
        for xx in range(W + 1):
            hh = hist[xx] if xx < W else 0
            start = xx
            while st and st[-1][1] >= hh:
                s0, sh = st.pop()
                area = sh * (xx - s0) * min(1.0, (xx - s0) / max(sh, 1) * .6)   # rule: prefer wide surfaces
                if area > best[0]:
                    best = (area, (s0, yy - sh + 1, xx, yy + 1))
                start = s0
            st.append((start, hh))
    if best[1] is None:
        return None
    a, b, c, d = best[1]
    return Planar(x0 + a, y0 + b, x0 + c, y0 + d)


def draw(cv, ctx, it, concept_draw, trace=None):
    spec = it.attrs["text"]
    kind = spec.get("kind", "generic")
    fn = CARRIERS2D.get(kind)
    known = fn is not None and (kind != "generic" or it.concept == "sign")
    if known:
        surf, surface_rgb = fn(cv, ctx, it, spec)
    else:
        concept_draw(cv, ctx, it)
        surf = auto_surface(cv, cv.cur_id, (it.x - it.w / 2, it.y - it.h, it.x + it.w / 2, it.y))
        surface_rgb = None
        if surf is None:
            if trace is not None:
                trace.append("typography: no flat surface on %s for %r" % (it.concept, spec["text"]))
            return
    import os
    if kind == "neon":
        # rule: the classic neon sign has a border tube in a second colour around the writing
        ncol = INK.default_ink("neon", (0, 0, 0), spec.get("color"))
        bcol = (90, 220, 255) if ncol[2] < 200 or ncol[0] > 200 else (255, 90, 160)
        b = Planar(surf.x0 - surf.W * .05, surf.y0 - surf.H * .12, surf.x1 + surf.W * .05, surf.y1 + surf.H * .12)
        _neon_border(cv, ctx, b, bcol, cv.cur_id)
    info = write(cv, ctx, surf, spec, cv.cur_id, surface_rgb=surface_rgb, seed=it.k)
    if info and trace is not None:
        trace.append("typography: wrote %r on %s (%s, %s, %s, cap %.0f px)" % (spec["text"], kind, info["material"], info["face"],
                                                                              info["note"], info["cap_px"]))


def _neon_border(cv, ctx, b, col, cid):
    """a rounded-rectangle neon tube (same glow model as the letters, from the tube's distance field)"""
    x0, y0, x1, y1 = [int(v) for v in (b.x0 - 6, b.y0 - 6, b.x1 + 6, b.y1 + 6)]
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(cv.w - 1, x1), min(cv.h - 1, y1)
    ys, xs = np.mgrid[y0:y1 + 1, x0:x1 + 1]
    xs, ys = xs.ravel() + .5, ys.ravel() + .5
    ids = np.array([cv.ids[int(yy)][int(xx)] for xx, yy in zip(xs, ys)])
    ok = ids == cid
    xs, ys = xs[ok], ys[ok]
    cx, cy = (b.x0 + b.x1) / 2, (b.y0 + b.y1) / 2
    hx, hy = b.W / 2, b.H / 2
    r = min(hx, hy) * .3
    qx, qy = np.abs(xs - cx) - (hx - r), np.abs(ys - cy) - (hy - r)
    d = np.abs(np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r)
    rad = max(.7, min(hx, hy) * .03)
    base = np.array([cv.px[int(yy)][int(xx)] for xx, yy in zip(xs, ys)], float)
    f = {"sd": d - rad, "cd": d, "ang": np.zeros(len(d)), "rad": np.full(len(d), rad), "x": xs, "y": ys}
    out, _ = INK.composite("neon", f, base, col, crisp=cv.ss == 1)
    stamps = getattr(cv, "text_stamps", None)
    if stamps is None:
        cv.text_stamps = stamps = []
    for xx, yy, c in zip(xs, ys, out):
        if cv.ss != 1:
            p = cv.px[int(yy)][int(xx)]
            p[0], p[1], p[2] = c
        stamps.append((int(xx), int(yy), (float(c[0]), float(c[1]), float(c[2])), cid))
