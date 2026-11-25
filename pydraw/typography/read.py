"""Legibility check: read rendered writing back with a template matcher against our own fonts.

Not used in generation - it is the measuring stick (a tiny OCR that knows only our fonts).
    locate   the writing = pixels that change between the picture and the same picture rendered without
             writing (PYDRAW_TEXT=0; renders are deterministic). Only the bounding box comes from this.
    binarise two ways: "diff" = the change mask itself (reads the letter SHAPES as rendered: perspective, curvature,
             pixel snapping, lighting, camera noise); "image" = 2-means on the colours of the crop of the final
             picture alone (also needs the writing to contrast with what is behind it - the honest number).
    segment  lines by row projection, glyphs by connected components (dots / accents merged into their letter,
             over-wide blobs split at the thinnest column), spaces by gap width.
    match    every glyph is normalised to the line's cap height / baseline band and compared with every
             character of the font (stroke face or pixel font used) rendered the same way; best IoU wins.
    score    char accuracy = 1 - Levenshtein(read, truth) / len(truth), spaces and line breaks ignored;
             reported case-sensitive and case-insensitive.
"""
import numpy as np
from scipy import ndimage
from .field import TextBlock
from .fonts import PIXEL_FONTS, STROKE_GLYPHS

CHARSET = [c for c in STROKE_GLYPHS if c not in "♥"]
N = 24


def _otsu(v):
    v = np.asarray(v, float).ravel()
    hist, edges = np.histogram(v, 64)
    w = np.cumsum(hist)
    mu = np.cumsum(hist * (edges[:-1] + edges[1:]) / 2)
    tot, mt = w[-1], mu[-1]
    best, th = -1, edges[32]
    for i in range(1, 63):
        w0, w1 = w[i], tot - w[i]
        if w0 == 0 or w1 == 0:
            continue
        m0, m1 = mu[i] / w0, (mt - mu[i]) / w1
        b = w0 * w1 * (m0 - m1) ** 2
        if b > best:
            best, th = b, edges[i + 1]
    return th


def _thresh(d):
    v = d[d > 8]
    if len(v) < 20:
        return 30.0
    return max(30.0, min(_otsu(v), .45 * np.percentile(v, 99)))


def locate(a, b, pad=4):
    """a, b: HxWx3 arrays with / without writing -> (bbox, diff magnitude)"""
    d = np.abs(a.astype(float) - b.astype(float)).sum(-1)
    th = _thresh(d)
    m = d > th
    m = ndimage.binary_opening(m, iterations=0) if False else m
    if m.sum() < 10:
        return None, d
    ys, xs = np.nonzero(m)
    # rule: ignore far stray changes (lights / reflections the writing causes): keep the 1st-99th percentile box
    y0, y1 = np.percentile(ys, [.5, 99.5]).astype(int)
    x0, x1 = np.percentile(xs, [.5, 99.5]).astype(int)
    H, W = d.shape
    return (max(0, x0 - pad), max(0, y0 - pad), min(W, x1 + pad + 1), min(H, y1 + pad + 1)), d


def binarise_diff(d, box):
    x0, y0, x1, y1 = box
    c = d[y0:y1, x0:x1]
    th = _thresh(c)
    return c > th


def binarise_image(a, box, dmask):
    """2-means on the crop's colours; the writing is the cluster that covers the changed pixels best"""
    x0, y0, x1, y1 = box
    c = a[y0:y1, x0:x1].astype(float).reshape(-1, 3)
    lum = c @ np.array([.3, .59, .11])
    # initialise with the luminance extremes, then iterate
    m0, m1 = c[lum <= np.percentile(lum, 20)].mean(0), c[lum >= np.percentile(lum, 80)].mean(0)
    for _ in range(12):
        lab = (((c - m1) ** 2).sum(1) < ((c - m0) ** 2).sum(1))
        if lab.all() or (~lab).all():
            break
        m0, m1 = c[~lab].mean(0), c[lab].mean(0)
    lab = lab.reshape(y1 - y0, x1 - x0)
    # which cluster is the ink? the one that overlaps the changed pixels more than its share
    f1 = (lab & dmask).sum() / max(1, lab.sum())
    f0 = (~lab & dmask).sum() / max(1, (~lab).sum())
    return lab if f1 >= f0 else ~lab


def _lines(mask):
    rows = mask.sum(1)
    on = rows > max(1, .02 * mask.shape[1] * 0 + rows.max() * .04)
    out, y = [], 0
    while y < len(on):
        if on[y]:
            y0 = y
            while y < len(on) and on[y]:
                y += 1
            out.append((y0, y))
        y += 1
    # rule: merge slivers (dots of i/j, descenders cut off) into the nearest real line
    big = [l for l in out if l[1] - l[0] >= .35 * max(l2[1] - l2[0] for l2 in out)] if out else []
    merged = []
    for l in out:
        if l in big:
            merged.append(list(l))
    for l in out:
        if l not in big and merged:
            k = min(range(len(merged)), key=lambda i: min(abs(l[0] - merged[i][1]), abs(l[1] - merged[i][0])))
            merged[k][0], merged[k][1] = min(merged[k][0], l[0]), max(merged[k][1], l[1])
    return [tuple(l) for l in sorted(merged)]


def _glyphs(lm):
    """connected components of one line -> list of (x0, x1, y0, y1, mask) left to right"""
    lab, n = ndimage.label(lm, structure=np.ones((3, 3)))
    objs = ndimage.find_objects(lab)
    comps = []
    H = lm.shape[0]
    for i, sl in enumerate(objs):
        if sl is None:
            continue
        sub = lab[sl] == i + 1
        if sub.sum() < max(2, H * H * .0015):
            continue
        comps.append([sl[1].start, sl[1].stop, sl[0].start, sl[0].stop, i + 1])
    comps.sort()
    # rule: merge components that overlap horizontally by most of the narrower one (i dot, ", =, :, %)
    out = []
    for c in comps:
        if out:
            p = out[-1]
            ov = min(p[1], c[1]) - max(p[0], c[0])
            if ov > .5 * min(p[1] - p[0], c[1] - c[0]):
                p[0], p[1], p[2], p[3] = min(p[0], c[0]), max(p[1], c[1]), min(p[2], c[2]), max(p[3], c[3])
                p.append(c[4])
                continue
        out.append(c)
    res = []
    for c in out:
        m = np.isin(lab[:, c[0]:c[1]], c[4:])
        res.append((c[0], c[1], m))
    return res


def _split_wide(glyphs, h):
    """split blobs much wider than a letter at the thinnest columns (touching letters)"""
    out = []
    for x0, x1, m in glyphs:
        w = x1 - x0
        if w > 1.35 * h and m.shape[1] > 4:
            k = int(round(w / (.72 * h)))
            cols = m.sum(0).astype(float)
            cuts = []
            for j in range(1, k):
                c = int(w * j / k)
                lo, hi = max(1, c - int(.2 * h)), min(w - 1, c + int(.2 * h))
                if hi > lo:
                    cuts.append(lo + int(np.argmin(cols[lo:hi])))
            prev = 0
            for c in cuts + [w]:
                if c - prev >= 2:
                    out.append((x0 + prev, x0 + c, m[:, prev:c]))
                prev = c
        else:
            out.append((x0, x1, m))
    return out


def _norm(m, top, base, cap):
    """glyph mask -> N x N image of the band [base - 1.1 cap, base + .4 cap], keeping the glyph's aspect"""
    y0 = int(round(base - 1.1 * cap))
    y1 = int(round(base + .4 * cap))
    H = y1 - y0
    pad = np.zeros((H, m.shape[1]), float)
    for yy in range(m.shape[0]):
        ty = yy + top - y0
        if 0 <= ty < H:
            pad[ty] = m[yy]
    cols = np.nonzero(pad.sum(0))[0]
    if len(cols):
        pad = pad[:, cols[0]:cols[-1] + 1]
    w = pad.shape[1]
    zx, zy = N / max(H, w), N / H
    z = min(zx, zy)
    img = ndimage.zoom(pad, (N / H, max(1, w) * z / max(1, w)), order=1)
    out = np.zeros((N, N))
    ww = min(N, img.shape[1])
    off = (N - ww) // 2
    out[:img.shape[0], off:off + ww] = img[:N, :ww]
    return ndimage.gaussian_filter(out, .8), w / H


class Templates:
    def __init__(self, face=None, pixel_font=None, charset=CHARSET):
        self.t = {}
        for ch in charset:
            if pixel_font:
                f = PIXEL_FONTS[pixel_font]
                g = f.glyph(ch)
                if g is None:
                    continue
                m = np.array(g, bool)
                k = 6
                m = np.kron(m, np.ones((k, k), bool))
                img, asp = _norm(m, 0, f.cap * k, f.cap * k)
            else:
                b = TextBlock(ch, face, aspect=3, max_lines=1, lines=[ch])
                s = 4.0
                x0, y0, x1, y1 = b.ink
                xs = np.arange(int((x0 - 1) * s), int((x1 + 1) * s)) / s + .5 / s
                ys = np.arange(-2 * s, 17 * s) / s + .5 / s          # y down; block v = -y
                X, Y = np.meshgrid(xs, ys)
                m = b.field(X.ravel(), -Y.ravel())[0].reshape(X.shape) < 0
                # rule: metrics like the reader measures them on a picture: ink bottom / ink height of an 'H'
                bw = b.face["weight"]
                base_row = int(np.argmin(np.abs(-ys + (10 + 2 * bw))))
                img, asp = _norm(m, 0, base_row, (10 + 2 * bw) * s)
            self.t[ch] = (img, asp)

    def match(self, img, asp, top=3):
        sc = []
        for ch, (t, a) in self.t.items():
            inter = np.minimum(img, t).sum()
            uni = np.maximum(img, t).sum() + 1e-6
            s = inter / uni - .25 * abs(np.log((asp + .05) / (a + .05)))
            sc.append((s, ch))
        sc.sort(reverse=True)
        return sc[:top]


def _components(mask):
    lab, n = ndimage.label(mask, structure=np.ones((3, 3)))
    objs = ndimage.find_objects(lab)
    comps = []
    for i, sl in enumerate(objs):
        if sl is None:
            continue
        area = (lab[sl] == i + 1).sum()
        comps.append({"x0": sl[1].start, "x1": sl[1].stop, "y0": sl[0].start, "y1": sl[0].stop, "ids": [i + 1], "area": area})
    if not comps:
        return lab, []
    big = np.percentile([c["y1"] - c["y0"] for c in comps], 80)
    comps = [c for c in comps if c["area"] >= max(3, .002 * big * big)]
    return lab, comps


def read_mask(mask, tpl):
    """binary crop -> read string (lines joined by '\n'). Lines are clusters of glyph centres, so curved
    writing (a mug, a cake) still splits into lines; each line's baseline is a robust quadratic fit of the glyph
    bottoms, so letters are normalised against the LOCAL baseline."""
    lab, comps = _components(mask)
    if not comps:
        return ""
    hs = np.array([c["y1"] - c["y0"] for c in comps])
    big = [c for c in comps if c["y1"] - c["y0"] >= .45 * np.percentile(hs, 85)]
    small = [c for c in comps if c not in big]
    # rule: dots, accents, quote marks join the glyph they overlap horizontally (i, j, !, ?, ", :, ;)
    for c in small:
        cx = (c["x0"] + c["x1"]) / 2
        host = [g for g in big if g["x0"] - 1 <= cx <= g["x1"] + 1 and min(abs(c["y1"] - g["y0"]), abs(c["y0"] - g["y1"])) < 1.2 * (g["y1"] - g["y0"])]
        if host:
            g = min(host, key=lambda g: abs((g["y0"] + g["y1"]) / 2 - (c["y0"] + c["y1"]) / 2))
            g["x0"], g["x1"], g["y0"], g["y1"] = min(g["x0"], c["x0"]), max(g["x1"], c["x1"]), min(g["y0"], c["y0"]), max(g["y1"], c["y1"])
            g["ids"] += c["ids"]
        else:
            big.append(c)
    comps = big
    # lines: cluster by vertical centre
    comps.sort(key=lambda c: (c["y0"] + c["y1"]) / 2)
    medh = float(np.median([c["y1"] - c["y0"] for c in comps]))
    lines = [[comps[0]]]
    for c in comps[1:]:
        prev = np.mean([(g["y0"] + g["y1"]) / 2 for g in lines[-1]])
        if (c["y0"] + c["y1"]) / 2 - prev > .62 * medh:
            lines.append([c])
        else:
            lines[-1].append(c)
    out = []
    for ln in lines:
        ln.sort(key=lambda c: c["x0"])
        cx = np.array([(c["x0"] + c["x1"]) / 2 for c in ln], float)
        bot = np.array([c["y1"] for c in ln], float)
        hh = np.array([c["y1"] - c["y0"] for c in ln], float)
        cap = float(np.percentile(hh, 75))
        keep = np.ones(len(ln), bool)
        coef = np.array([0, 0, np.median(bot)])
        for _ in range(3):
            deg = 2 if keep.sum() >= 5 else (1 if keep.sum() >= 3 else 0)
            coef = np.polyfit(cx[keep], bot[keep], deg) if keep.sum() > deg else np.array([np.median(bot)])
            res = bot - np.polyval(coef, cx)
            keep = np.abs(res) < max(2.0, .2 * cap)
            if keep.sum() < 2:
                keep = np.ones(len(ln), bool)
                break
        s = ""
        prev_x1 = None
        glyphs = []
        for c in ln:
            sub = np.isin(lab[c["y0"]:c["y1"], c["x0"]:c["x1"]], c["ids"])
            glyphs.append((c["x0"], c["x1"], c["y0"], sub))
        # split blobs much wider than a letter (touching letters)
        g2 = []
        for x0, x1, y0, m in glyphs:
            parts = _split_wide([(x0, x1, m)], cap)
            for a0, a1, mm in parts:
                g2.append((a0, a1, y0, mm))
        for x0, x1, y0, m in g2:
            if prev_x1 is not None and x0 - prev_x1 > .42 * cap:
                s += " "
            base = float(np.polyval(coef, (x0 + x1) / 2)) - y0
            img, asp = _norm(m, 0, base, cap)
            s += tpl.match(img, asp)[0][1]
            prev_x1 = x1
        out.append(s)
    return "\n".join(out)


def lev(a, b):
    d = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        p, d[0] = d[0], i
        for j, cb in enumerate(b, 1):
            p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (ca != cb))
    return d[-1]


def accuracy(read, truth, case=True):
    r = "".join(read.split())
    t = "".join(truth.split())
    if not case:
        r, t = r.lower(), t.lower()
    return max(0.0, 1 - lev(r, t) / max(1, len(t)))


def read_pair(a, b, face=None, pixel_font=None):
    """a, b: arrays (with / without writing) -> dict(read_diff, read_image, box)"""
    box, d = locate(a, b)
    if box is None:
        return {"box": None, "diff": "", "image": ""}
    tpl = Templates(face=face, pixel_font=pixel_font)
    dm = binarise_diff(d, box)
    im = binarise_image(a, box, dm)
    return {"box": box, "diff": read_mask(dm, tpl), "image": read_mask(im, tpl), "dmask": dm, "imask": im}
