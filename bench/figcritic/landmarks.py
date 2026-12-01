"""portrait landmarks + alignment for figcritic.

Landmarks (image pixels of the scored crop): eye_a (the eye on the image's LEFT), eye_b, nose (base), mouth (centre),
chin, crown (top of the head/hair), face_a / face_b (left / right cheek contour at nose height).
References carry hand-marked landmarks (refs.json). Renders get them from `detect` (the SAME detector for every render:
no help from the renderer), or from a sidecar <png>.lm.json that the detector then has to CONFIRM (`verify`): a placed
landmark that is not drawn does not count. A missing eye / mouth = FAIL (copy_rules.md, measuring critic)."""
import numpy as np
from scipy import ndimage as ndi
from .imgio import lum, resize

KEYS = ["eye_a", "eye_b", "nose", "mouth", "chin", "crown", "face_a", "face_b"]
CORE = ["eye_a", "eye_b", "mouth"]


def _blobs(D, thr, amin, amax):
    m = D > thr
    lb, n = ndi.label(m)
    if n == 0:
        return []
    idx = np.arange(1, n + 1)
    area = ndi.sum(m, lb, idx)
    com = ndi.center_of_mass(m, lb, idx)
    dark = ndi.mean(D, lb, idx)
    sl = ndi.find_objects(lb)
    out = []
    for k in range(n):
        if amin <= area[k] <= amax:
            ys, xs = sl[k]
            out.append(dict(y=com[k][0], x=com[k][1], a=float(area[k]), d=float(dark[k]),
                            w=xs.stop - xs.start, h=ys.stop - ys.start))
    return out


def _log_blobs(Lb, h, w):
    """dark blobs by scale-normalised LoG maxima: (x, y, sigma, response)"""
    out = []
    for sg in h * np.array([.010, .014, .019, .026, .035]):
        R = sg * sg * ndi.gaussian_laplace(Lb, sg)                 # dark blob -> positive
        mx = ndi.maximum_filter(R, size=int(2 * sg) + 1)
        ys, xs = np.nonzero((R == mx) & (R > 4.0))
        for y, x in zip(ys, xs):
            if .1 * h < y < .8 * h and .06 * w < x < .94 * w:
                out.append((float(x), float(y), float(sg), float(R[y, x])))
    out.sort(key=lambda b: -b[3])
    # non-maximum suppression across scales
    keep = []
    for b in out:
        if all(np.hypot(b[0] - k[0], b[1] - k[1]) > 1.2 * max(b[2], k[2]) for k in keep):
            keep.append(b)
        if len(keep) >= 60:
            break
    return keep


def detect(rgb, H=384):
    """heuristic landmark detector (the same for every image): eye pair = two similar dark LoG blobs side by side with
    lighter skin between and below them, scored with a mouth mark below. Returns (lm with None for missing, info)."""
    h0, w0 = rgb.shape[:2]
    s = H / h0
    small = resize(rgb, size=(max(8, int(round(w0 * s))), H), nearest=max(h0, w0) < 160)
    L = lum(small)
    h, w = L.shape
    Lb = ndi.gaussian_filter(L, 1.0)
    blobs = _log_blobs(Lb, h, w)
    info = {"scale": s, "n_blobs": len(blobs)}
    lm = {k: None for k in KEYS}
    rowline = ndi.gaussian_filter(Lb, (1.0, 3.0))
    lineR = np.maximum(0, ndi.gaussian_filter1d(ndi.gaussian_filter1d(rowline, 1.5, axis=0, order=2), 1, axis=1))
    best = None
    for i in range(len(blobs)):
        for j in range(len(blobs)):
            a, b = blobs[i], blobs[j]
            if a[0] >= b[0]:
                continue
            dx, dy = b[0] - a[0], b[1] - a[1]
            iod = np.hypot(dx, dy)
            if not (.08 * w <= dx <= .5 * w) or abs(dy) > .25 * dx:
                continue
            sgm = max(a[2], b[2])
            if not (2.2 * sgm <= iod <= 14 * sgm):
                continue
            mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            def med(x0, y0, x1, y1):
                x0, x1 = int(max(0, x0)), int(min(w, x1)); y0, y1 = int(max(0, y0)), int(min(h, y1))
                return float(np.median(Lb[y0:y1, x0:x1])) if x1 > x0 and y1 > y0 else 0.0
            eyeL = max(float(Lb[int(a[1]), int(a[0])]), float(Lb[int(b[1]), int(b[0])]))
            bridge = med(mx - .12 * iod, my - .1 * iod, mx + .12 * iod, my + .15 * iod)
            cheek_a = med(a[0] - .2 * iod, a[1] + .35 * iod, a[0] + .2 * iod, a[1] + .6 * iod)
            cheek_b = med(b[0] - .2 * iod, b[1] + .35 * iod, b[0] + .2 * iod, b[1] + .6 * iod)
            lift = min(bridge, cheek_a, cheek_b) - eyeL
            if lift < 6:
                continue
            sim = min(a[3], b[3]) / max(a[3], b[3]) * min(a[2], b[2]) / max(a[2], b[2])
            # mouth: strongest horizontal dark line / blob in the band below
            y0, y1 = int(my + .6 * iod), int(min(h - 1, my + 1.45 * iod))
            x0, x1 = int(max(0, mx - .35 * iod)), int(min(w, mx + .35 * iod))
            mscore, mo = 0.0, None
            if y1 > y0 + 1 and x1 > x0 + 1:
                sub = lineR[y0:y1, x0:x1]
                yy, xx = np.unravel_index(np.argmax(sub), sub.shape)
                mscore = float(sub[yy, xx])
                mo = (x0 + xx, y0 + yy)
            mterm = 1.0 + min(mscore, 20.0) / 20.0
            centre = 1.0 - .8 * abs(mx / w - .5)
            score = sim * min(lift, 50) / 50 * mterm * centre * min(a[3], b[3]) ** .3
            if best is None or score > best[0]:
                best = (score, a, b, mo, iod)
    if best is None:
        info["fail"] = "no eye pair"
        return lm, info
    score, a, b, mo, iod = best
    info["score"] = round(float(score), 3)
    inv = 1.0 / s
    P = lambda x, y: [float(x * inv), float(y * inv)]
    lm["eye_a"], lm["eye_b"] = P(a[0], a[1]), P(b[0], b[1])
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    if mo is not None:
        lm["mouth"] = P(*mo)
        mox, moy = mo
    else:
        mox, moy = mx, my + iod
    D = ndi.grey_closing(Lb, size=(int(.3 * iod) | 1, int(.3 * iod) | 1)) - Lb
    y0, y1 = int(my + .35 * (moy - my)), int(my + .85 * (moy - my))
    x0, x1 = int(mx - .3 * iod), int(mx + .3 * iod)
    if y1 > y0 + 1 and x1 > x0 + 1:
        sub = ndi.gaussian_filter(D, 1.5)[y0:y1, x0:x1]
        yy, xx = np.unravel_index(np.argmax(sub), sub.shape)
        lm["nose"] = P(x0 + xx, y0 + yy) if sub.max() > 4 else P(mx, my + .6 * (moy - my))
    y0, y1 = int(moy + .15 * iod), int(min(h - 2, moy + .8 * iod))
    if y1 > y0 + 2:
        col = ndi.gaussian_filter1d(Lb[:, int(max(0, mox - .12 * iod)):int(min(w, mox + .12 * iod + 1))].mean(1), 1.0)
        g = np.abs(np.diff(col))[y0:y1] + np.maximum(0, D[y0:y1, int(mox)] * .5)
        lm["chin"] = P(mox, y0 + int(np.argmax(g)))
    ny = int(lm["nose"][1] * s) if lm["nose"] else int(my + .5 * (moy - my))
    ny = min(max(ny, 2), h - 3)
    row = ndi.gaussian_filter1d(Lb[ny - 2:ny + 3].mean(0), 1.0)
    gr = np.abs(np.gradient(row)) + np.maximum(0, D[ny] * .5)
    thr = max(4.0, float(np.percentile(gr, 85)))
    for side, key in ((-1, "face_a"), (1, "face_b")):
        xs = np.arange(int(mx + side * .5 * iod), int(mx + side * 1.2 * iod), side)
        xs = xs[(xs > 0) & (xs < w - 1)]
        hit = [x for x in xs if gr[x] >= thr]
        if hit:
            lm[key] = P(hit[0], ny)
    from .imgio import figure_mask
    fm = figure_mask(small)
    c0, c1 = int(max(0, mx - .6 * iod)), int(min(w, mx + .6 * iod + 1))
    rows = np.nonzero(fm[:int(my), c0:c1].any(1))[0]
    if len(rows):
        lm["crown"] = P(mx, rows[0])
    return lm, info


def verify(rgb, lm, H=384):
    """feature-present test for sidecar / detected landmarks: each eye and the mouth must be darker than the face around
    it, or lighter (whites on dark skin): max((ring median - window p4) / median, (window p96 - median) / (100 - median)). Returns {key: rel} (None if the landmark is missing)."""
    out = {}
    s = H / rgb.shape[0]
    L = ndi.gaussian_filter(lum(resize(rgb, size=(max(8, int(round(rgb.shape[1] * s))), H))), 0.7)
    if lm.get("eye_a") is None or lm.get("eye_b") is None:
        return {k: None for k in CORE}
    iod = np.hypot(lm["eye_b"][0] - lm["eye_a"][0], lm["eye_b"][1] - lm["eye_a"][1]) * s
    for k in CORE:
        p = lm.get(k)
        if p is None:
            out[k] = None
            continue
        x, y = p[0] * s, p[1] * s
        r = max(2, int(.2 * iod))
        R = max(r + 2, int(.45 * iod))
        win = L[max(0, int(y - r)):int(y + r + 1), max(0, int(x - r)):int(x + r + 1)]
        ring = L[max(0, int(y - R)):int(y + R + 1), max(0, int(x - R)):int(x + R + 1)]
        if win.size == 0 or ring.size == 0:
            out[k] = None
            continue
        m = float(np.median(ring))
        dark = (m - float(np.percentile(win, 4))) / max(m, 5.0)
        light = (float(np.percentile(win, 96)) - m) / max(100.0 - m, 5.0)    # eyes on dark skin read by their whites
        out[k] = round(max(dark, light), 3)
    return out


def similarity(src, dst, keys=("eye_a", "eye_b", "mouth", "chin", "nose")):
    """least-squares similarity transform (scale, rotation, shift) mapping src landmarks onto dst. Returns 2x3 matrix."""
    ks = [k for k in keys if src.get(k) is not None and dst.get(k) is not None]
    if len(ks) < 2:
        return None
    A = np.array([src[k] for k in ks], float)
    B = np.array([dst[k] for k in ks], float)
    ma, mb = A.mean(0), B.mean(0)
    a, b = A - ma, B - mb
    n = (a ** 2).sum()
    c = (a * b).sum()
    d = (a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).sum()
    sc, rot = np.hypot(c, d) / n, np.arctan2(d, c)
    R = sc * np.array([[np.cos(rot), -np.sin(rot)], [np.sin(rot), np.cos(rot)]])
    t = mb - R @ ma
    return np.hstack([R, t[:, None]])


def warp(rgb, M, shape, fill=255.0):
    """apply the 2x3 forward transform M (src -> dst) to rgb, output of `shape` (h, w)"""
    Ainv = np.linalg.inv(np.vstack([M, [0, 0, 1]]))
    h, w = shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    sx = Ainv[0, 0] * xx + Ainv[0, 1] * yy + Ainv[0, 2]
    sy = Ainv[1, 0] * xx + Ainv[1, 1] * yy + Ainv[1, 2]
    out = np.stack([ndi.map_coordinates(rgb[..., c], [sy, sx], order=1, cval=fill) for c in range(rgb.shape[2])], -1)
    return out.astype(np.float32)


def apply_pt(M, p):
    return [float(M[0, 0] * p[0] + M[0, 1] * p[1] + M[0, 2]), float(M[1, 0] * p[0] + M[1, 1] * p[1] + M[1, 2])]


def pose(lm):
    """yaw proxy: (nose - eye midpoint) / IOD (0 = frontal, |.| > .15 ~ three-quarter); roll in degrees"""
    if lm.get("eye_a") is None or lm.get("eye_b") is None:
        return None
    ea, eb = np.array(lm["eye_a"]), np.array(lm["eye_b"])
    iod = np.linalg.norm(eb - ea)
    ref = lm.get("nose") or lm.get("mouth")
    yaw = float((ref[0] - (ea[0] + eb[0]) / 2) / iod) if ref else 0.0
    roll = float(np.degrees(np.arctan2(eb[1] - ea[1], eb[0] - ea[0])))
    return {"yaw": round(yaw, 3), "roll": round(roll, 1), "iod": round(float(iod), 1)}
