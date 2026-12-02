"""Model-free composition critic (research19 lane comp). Pure numpy/scipy/skimage, no learned models.

usage: python critic.py <img_glob_or_dir> [--json out.json]
Each metric is described in docs/research19/composition.md (section 'Measurement recipes').
"""
import sys, json, glob, os
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from skimage.color import rgb2lab
from skimage.filters import threshold_otsu, threshold_multiotsu


def load(p, size=256):
    im = Image.open(p).convert("RGB")
    if im.size != (size, size):
        im = im.resize((size, int(size * im.size[1] / im.size[0])), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32) / 255.0
    lab = rgb2lab(a)
    return a, lab[..., 0] / 100.0, lab


def components(mask, min_frac):
    lab, n = ndi.label(mask)
    if n == 0:
        return []
    areas = ndi.sum(np.ones_like(mask, dtype=float), lab, index=np.arange(1, n + 1))
    tot = mask.size
    return sorted([a / tot for a in areas if a / tot >= min_frac], reverse=True)


def notan(L):
    """2-value poster: Otsu split of a squinted (blurred) luminance. Returns dark share, big-shape counts, mass sizes."""
    Ls = ndi.gaussian_filter(L, 2.0)                       # squint
    t = threshold_otsu(Ls)
    dark = Ls < t
    dark = ndi.binary_opening(ndi.binary_closing(dark, iterations=2), iterations=2)
    dcomp = components(dark, .005)
    lcomp = components(~dark, .005)
    masses = sorted(dcomp + lcomp, reverse=True)
    # how far apart the two notan families are (squint separation): median L of each
    sep = float(np.median(Ls[~dark]) - np.median(Ls[dark])) if dark.any() and (~dark).any() else 0.0
    return dict(dark=float(dark.mean()), n_shapes=len(masses), m1=masses[0] if masses else 0,
                m2=masses[1] if len(masses) > 1 else 0, m3=masses[2] if len(masses) > 2 else 0, sep=sep,
                thr=float(t)), dark


def three_value(L):
    Ls = ndi.gaussian_filter(L, 2.0)
    try:
        t1, t2 = threshold_multiotsu(Ls, classes=3)
    except Exception:
        t1, t2 = np.quantile(Ls, [.33, .66])
    cls = np.digitize(Ls, [t1, t2])
    fr = [float((cls == k).mean()) for k in range(3)]
    return dict(v_dark=fr[0], v_mid=fr[1], v_light=fr[2], dominant=max(fr), smallest=min(fr)), cls


def local_contrast(L, r=4):
    """RMS contrast in a (2r+1)^2 window at full res, then the value RANGE at a coarser 'squint' scale"""
    m = ndi.uniform_filter(L, 2 * r + 1)
    m2 = ndi.uniform_filter(L * L, 2 * r + 1)
    return np.sqrt(np.clip(m2 - m * m, 0, None))


def focal(L, lab):
    """Where the strongest squint-scale value contrast sits, and how much it dominates.
    Squint first (gaussian sigma 3 at 256 px), so grass speckle and 1px texture do not count; then local range in 15 px."""
    H, W = L.shape
    Ls = ndi.gaussian_filter(L, 3.0)
    rng = ndi.maximum_filter(Ls, 15) - ndi.minimum_filter(Ls, 15)
    # colour contrast adds a little (chroma difference at squint scale)
    a = ndi.gaussian_filter(lab[..., 1], 3.0) / 100
    b = ndi.gaussian_filter(lab[..., 2], 3.0) / 100
    crng = (ndi.maximum_filter(a, 15) - ndi.minimum_filter(a, 15)) + (ndi.maximum_filter(b, 15) - ndi.minimum_filter(b, 15))
    s = rng + .35 * crng
    # ignore a 4% frame margin (frame edges are not focal points)
    mg = int(.04 * W)
    s2 = s.copy(); s2[:mg] = 0; s2[-mg:] = 0; s2[:, :mg] = 0; s2[:, -mg:] = 0
    sb = ndi.gaussian_filter(s2, 6)
    y, x = np.unravel_index(np.argmax(sb), sb.shape)
    # focal contrast ratio: peak window vs the median window
    peak = float(sb[y, x]); med = float(np.median(sb[mg:-mg, mg:-mg])) + 1e-4
    # concentration: share of top-decile contrast mass that lies within r = 0.18 W of the peak
    yy, xx = np.mgrid[:H, :W]
    near = (yy - y) ** 2 + (xx - x) ** 2 < (.18 * W) ** 2
    top = s2 > np.quantile(s2[mg:-mg, mg:-mg], .9)
    conc = float((top & near).sum() / max(1, top.sum()))
    # competitors: other local maxima >= 0.85 of the peak, farther than 0.25 W
    mx = (sb == ndi.maximum_filter(sb, 31)) & (sb >= .85 * peak)
    pts = np.argwhere(mx)
    comp = sum(1 for (py, px) in pts if (py - y) ** 2 + (px - x) ** 2 > (.25 * W) ** 2)
    fx, fy = x / W, y / H
    d3 = min(abs(fx - 1 / 3), abs(fx - 2 / 3)) + min(abs(fy - 1 / 3), abs(fy - 2 / 3))
    dc = abs(fx - .5) + abs(fy - .5)
    return dict(fx=fx, fy=fy, fratio=peak / med, conc=conc, competitors=int(comp), d_thirds=d3, d_centre=dc)


def horizon(lab):
    """The strongest long horizontal value/colour step between 8% and 92% of the height (sky/ground, wall/floor)."""
    H, W = lab.shape[:2]
    rows = ndi.gaussian_filter1d(lab.mean(axis=1), 1.5, axis=0)   # H x 3 row-mean colour
    best, by = 0, None
    g = 4
    prof = np.zeros(H)
    for y in range(int(.08 * H), int(.92 * H)):
        up = rows[max(0, y - g):y].mean(0); dn = rows[y:y + g].mean(0)
        d = np.sqrt(((up - dn) * np.array([1, .5, .5])) ** 2).sum()
        # require the step to be long: share of columns where the vertical L gradient at y is the same sign
        prof[y] = d
        if d > best:
            best, by = d, y
    # straightness/length: fraction of columns with a strong vertical step within +-3 px of by
    Lc = lab[..., 0]
    gy = np.abs(Lc[min(H - 1, by + 3), :] - Lc[max(0, by - 3), :]) if by else np.zeros(W)
    span = float((gy > 4).mean())
    return dict(hy=(by / H) if by else None, hstep=float(best), hspan=span)


def frame_tangents(L):
    """Shape edges running parallel to the frame within 1-5% of it (Mateu-Mestre / Poore 'stolen edge').
    For each side: for offsets 2..13 px, the share of that line where the perpendicular L step > 0.06.
    Report the worst side and its share."""
    H, W = L.shape
    Ls = ndi.gaussian_filter(L, 1.0)
    gy = np.abs(np.diff(Ls, axis=0)); gx = np.abs(np.diff(Ls, axis=1))
    out = {}
    lo, hi = max(2, int(.008 * W)), int(.05 * W)
    for side in ("top", "bottom", "left", "right"):
        best = 0.0
        for o in range(lo, hi):
            if side == "top": line = gy[o]
            elif side == "bottom": line = gy[H - 2 - o]
            elif side == "left": line = gx[:, o]
            else: line = gx[:, W - 2 - o]
            best = max(best, float((line > .06).mean()))
        out[side] = best
    worst = max(out, key=out.get)
    return dict(tan_side=worst, tan_share=out[worst])


def point_tangents(cls):
    """Near-kisses in the 3-value map: two regions of the SAME value class separated by a sliver of another class
    thinner than 1.2% W (they almost touch), counted as connected sliver blobs."""
    H, W = cls.shape
    k = max(1, int(.012 * W))
    n = 0
    for c in range(3):
        m = cls == c
        closed = ndi.binary_closing(m, structure=np.ones((2 * k + 1, 2 * k + 1)))
        gap = closed & ~m
        # only gaps that join two separate components of class c
        lab, nl = ndi.label(m)
        gl, ng = ndi.label(gap)
        for g in range(1, ng + 1):
            gm = gl == g
            if gm.sum() < 3:
                continue
            ring = ndi.binary_dilation(gm, iterations=1) & m
            ids = set(np.unique(lab[ring])) - {0}
            if len(ids) >= 2:
                n += 1
    return n


def balance(L, lab):
    """Poore's steelyard: visual weight = squint contrast + chroma + darkness; the weighted centroid and its moment."""
    H, W = L.shape
    Ls = ndi.gaussian_filter(L, 3)
    con = np.abs(Ls - Ls.mean())
    chroma = np.hypot(lab[..., 1], lab[..., 2]) / 100
    w = con + .5 * ndi.gaussian_filter(chroma, 3)
    yy, xx = np.mgrid[:H, :W]
    cx = float((w * xx).sum() / w.sum() / W); cy = float((w * yy).sum() / w.sum() / H)
    return dict(bx=cx - .5, by=cy - .5)


def depth_layers(L, hy):
    """Aerial perspective: contrast near the horizon (far band) vs the bottom quarter (near band);
    and the value gap between them."""
    H, W = L.shape
    lc = local_contrast(L, 3)
    if hy is None:
        hy = .5
    y = int(hy * H)
    far = slice(max(0, y - int(.06 * H)), min(H, y + int(.08 * H)))
    near = slice(int(.75 * H), H)
    cf, cn = float(lc[far].mean()), float(lc[near].mean())
    return dict(c_far=cf, c_near=cn, depth_ratio=cn / (cf + 1e-4),
                L_far=float(L[far].mean()), L_near=float(L[near].mean()), L_sky=float(L[:max(1, y - int(.06 * H))].mean()))


def busyness(L, fx, fy):
    """Simplification: high-frequency energy (pixel speckle) away from the focus vs near it."""
    H, W = L.shape
    hf = np.abs(L - ndi.median_filter(L, 3))
    yy, xx = np.mgrid[:H, :W]
    d = np.hypot(yy / H - fy, xx / W - fx)
    near = d < .18; far = d > .35
    a, b = float(hf[near].mean()), float(hf[far].mean()) if far.any() else 0.0
    return dict(hf_focus=a, hf_away=b, detail_ratio=a / (b + 1e-4), hf_all=float(hf.mean()))


def value_range(L):
    return dict(L2=float(np.quantile(L, .02)), L98=float(np.quantile(L, .98)))


def measure(p):
    a, L, lab = load(p)
    out = {"file": os.path.basename(p)}
    n, dark = notan(L); out.update(n)
    tv, cls = three_value(L); out.update(tv)
    f = focal(L, lab); out.update(f)
    h = horizon(lab); out.update(h)
    out.update(frame_tangents(L))
    out["kiss"] = point_tangents(cls)
    out.update(balance(L, lab))
    out.update(depth_layers(L, h["hy"]))
    out.update(busyness(L, f["fx"], f["fy"]))
    out.update(value_range(L))
    return out


if __name__ == "__main__":
    src = sys.argv[1]
    files = sorted(glob.glob(src) if any(c in src for c in "*?") else glob.glob(os.path.join(src, "*.png")))
    rows = [measure(p) for p in files]
    if "--json" in sys.argv:
        json.dump(rows, open(sys.argv[sys.argv.index("--json") + 1], "w"), indent=1)
    for r in rows:
        print(" ".join(f"{k}={v:.2f}" if isinstance(v, float) else f"{k}={v}" for k, v in r.items()))
