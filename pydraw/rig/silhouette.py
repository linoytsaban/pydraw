"""The silhouette test as code (wave 16, tetrapod lane; docs/research16/animals.md rule 15, Walt Disney Family Museum
"Silhouette"): an artist blacks in the figure and asks whether every part still reads in the outline - legs
separated, head and tail sticking out of the body, no blob.

mask(prims, cam) rasterises the rig's prims as a flat binary silhouette (orthographic projection of each ellipsoid =
an ellipse, each tapered tube = a 2D capsule) on a coarse grid (~64 px tall), with a group label per pixel, cheap
enough to test a few dozen candidate frames / views. score(...) measures it:

  legs      number of separate solid runs crossing a scanline at mid-leg and low-leg height (4 = every leg reads)
  gap       the narrowest background gap between neighbouring leg runs (in leg widths, capped)
  head      fraction of the head's pixels outside the trunk's hull (a head drawn over the body is lost)
  tail      the same for the tail

Pure numpy, rules only (no model). The gesture lane's pydraw/rig/check.py is the shared critic for people; this module
is the four-legged part of it (legs counted per scanline need the ground plane of a quadruped)."""
import numpy as np


def _proj(cam, p):
    v = cam.R @ np.asarray(p, float)
    return v[0], v[1]


def mask(prims, cam, rows=64, groups=None):
    """(M, L, info): M bool (rows x cols) silhouette, L int8 group label per pixel (0 none, 1 trunk, 2 head, 3 tail,
    4 leg), info = (x0, y1, px) to map model-screen coords to pixels (y up)"""
    xs, ys = [], []
    items = []
    for pr in prims:
        g = _group(pr.tag)
        if pr.kind == "ell":
            M3 = cam.R @ (pr.axes.T * pr.r[None, :])
            M2 = M3[:2]
            Q = M2 @ M2.T
            c = cam.R @ pr.c
            ext = np.sqrt(np.diag(Q))
            items.append(("e", g, c[:2], np.linalg.inv(Q + np.eye(2) * 1e-12), ext))
            xs += [c[0] - ext[0], c[0] + ext[0]]
            ys += [c[1] - ext[1], c[1] + ext[1]]
        else:
            a, b = cam.R @ pr.a, cam.R @ pr.b
            r = max(pr.ra, pr.rb)
            items.append(("t", g, a[:2], b[:2], pr.ra, pr.rb))
            xs += [min(a[0], b[0]) - r, max(a[0], b[0]) + r]
            ys += [min(a[1], b[1]) - r, max(a[1], b[1]) + r]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    px = max(y1 - y0, 1e-6) / rows
    W = int((x1 - x0) / px) + 2
    H = rows + 2
    M = np.zeros((H, W), bool)
    L = np.zeros((H, W), np.int8)
    for it in items:
        if it[0] == "e":
            _, g, c, Qi, ext = it
            i0, i1 = int((y1 - c[1] - ext[1]) / px), int((y1 - c[1] + ext[1]) / px) + 2
            j0, j1 = int((c[0] - ext[0] - x0) / px), int((c[0] + ext[0] - x0) / px) + 2
            i0, j0 = max(i0, 0), max(j0, 0)
            i1, j1 = min(i1, H), min(j1, W)
            if i1 <= i0 or j1 <= j0:
                continue
            yy, xx = np.mgrid[i0:i1, j0:j1]
            dx = x0 + (xx + .5) * px - c[0]
            dy = y1 - (yy + .5) * px - c[1]
            m = (Qi[0, 0] * dx * dx + 2 * Qi[0, 1] * dx * dy + Qi[1, 1] * dy * dy) <= 1.0
        else:
            _, g, a, b, ra, rb = it
            r = max(ra, rb)
            i0, i1 = int((y1 - max(a[1], b[1]) - r) / px), int((y1 - min(a[1], b[1]) + r) / px) + 2
            j0, j1 = int((min(a[0], b[0]) - r - x0) / px), int((max(a[0], b[0]) + r - x0) / px) + 2
            i0, j0 = max(i0, 0), max(j0, 0)
            i1, j1 = min(i1, H), min(j1, W)
            if i1 <= i0 or j1 <= j0:
                continue
            yy, xx = np.mgrid[i0:i1, j0:j1]
            X = x0 + (xx + .5) * px
            Y = y1 - (yy + .5) * px
            ba = b - a
            l2 = float(ba @ ba) + 1e-12
            t = np.clip(((X - a[0]) * ba[0] + (Y - a[1]) * ba[1]) / l2, 0, 1)
            d2 = (X - a[0] - t * ba[0]) ** 2 + (Y - a[1] - t * ba[1]) ** 2
            rr = ra + (rb - ra) * t
            m = d2 <= rr * rr
        M[i0:i1, j0:j1] |= m
        sub = L[i0:i1, j0:j1]
        # trunk wins over legs (a leg melts into the body), head / tail over the trunk (they are what we test)
        put = m & ((sub == 0) | ((g in (2, 3)) & (sub == 1)) | ((g == 1) & (sub == 4)))
        sub[put] = g
    return M, L, (x0, y1, px)


def _group(tag):
    t = str(tag)
    if t.startswith("leg"):
        return 4
    if t in ("head", "nose", "horn", "mane") or t.startswith("ear"):
        return 2
    if t == "tail":
        return 3
    if t in ("trunk", "collar"):
        return 1
    return 1


def runs(row):
    """(starts, ends) of the solid runs of a boolean row"""
    r = np.concatenate([[False], row, [False]]).astype(np.int8)
    d = np.diff(r)
    return np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]


def _hull(Mt):
    """row-and-column convex fill of a mask (the body 'hull' a head or tail must stick out of)"""
    H = np.zeros_like(Mt)
    for i in np.nonzero(Mt.any(1))[0]:
        j = np.nonzero(Mt[i])[0]
        H[i, j[0]:j[-1] + 1] = True
    V = np.zeros_like(Mt)
    for j in np.nonzero(Mt.any(0))[0]:
        i = np.nonzero(Mt[:, j])[0]
        V[i[0]:i[-1] + 1, j] = True
    return H & V


def score(M, L, info, cam=None, fr=(.3, .65)):
    """the silhouette metrics (see module doc) + a total (higher = reads better). The leg scanlines sit at fractions
    `fr` of the way from the lowest solid pixel (the feet) up to the belly line (the lowest trunk pixel), so a lifted
    gallop is tested on its legs, not on the empty ground"""
    out = {}
    nl, gaps = [], []
    rows = np.nonzero(M.any(1))[0]
    trows = np.nonzero((L == 1).any(1))[0]
    lo = rows[-1] if len(rows) else 0
    belly = trows[-1] if len(trows) else lo
    for h in fr:
        i = int(round(lo - (lo - belly) * h))
        if belly >= lo - 2 or not 0 <= i < M.shape[0]:
            nl.append(0)
            continue
        s, e = runs(M[i])
        nl.append(len(s))
        if len(s) > 1:
            w = np.median(e - s) + 1e-6
            gaps.append(float(np.min(s[1:] - e[:-1])) / w)
    out["legs"] = nl
    out["gap"] = min(gaps) if gaps else 0.0
    trunk = L == 1
    hull = _hull(trunk) if trunk.any() else trunk
    for g, k in ((2, "head"), (3, "tail")):
        m = L == g
        n = int(m.sum())
        out[k] = float((m & ~hull).sum()) / n if n else 1.0
    out["total"] = (sum(min(n, 4) for n in nl) + .6 * min(out["gap"], 1.0) + 1.5 * out["head"] + .5 * out["tail"])
    return out
