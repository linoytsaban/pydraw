"""Simulation output -> signed distance functions the ray marcher can draw (wave 12).

Simulators produce many small things (hundreds of droplets, thousands of rod segments, a cloth mesh). A plain
union over all of them would cost O(N) per sample point; instead each field keeps a scipy cKDTree over its
elements and evaluates the exact primitive distance only for the k nearest candidates.

rule (marching safety): for points far from every element, the k-th candidate's centre distance minus the largest
element extent is a lower bound of the true distance, so taking min(exact over candidates, that bound) never
over-estimates -> rays never step through a sim surface.
"""
import numpy as np
from scipy.spatial import cKDTree

WORKERS = -1


def _q(tree, p, k):
    k = min(k, tree.n)
    # rule (speed): threads only pay off on big batches (thread start-up dominated small marching batches)
    d, i = tree.query(p, k=k, workers=WORKERS if len(p) > 40000 else 1)
    if k == 1:
        d, i = d[:, None], i[:, None]
    return d, i


def spheres(C, R, k=8):
    """union of spheres C (N,3), radii R (N,) or scalar"""
    C = np.asarray(C, float)
    R = np.broadcast_to(np.asarray(R, float), (len(C),)).copy()
    tree = cKDTree(C)
    rmax = float(R.max())

    def ev(p, kq):
        d, i = _q(tree, p, kq)
        return (d - R[i]).min(1), d[:, -1] - rmax

    def fn(p):
        if len(p) == 0:
            return np.zeros(0)
        return safe_min(ev, p, k, len(C), rmax, tree)
    return fn


def safe_min(ev, p, k, n, rmax, tree=None):
    """exact over the k nearest candidates; where the k-th candidate's lower bound undercuts that (crowded
    elements, mixed sizes) retry with 4k, then all. rule: never return a bound that is <= 0 as a distance, that
    would draw phantom surfaces.
    rule (speed): with the tree given, points whose NEAREST element is still more than one element extent away
    get that lower bound at once (most marching samples are in empty air) and skip the exact evaluation."""
    if tree is not None and len(p) > 256:
        d1, _ = tree.query(p, k=1, workers=WORKERS if len(p) > 40000 else 1)
        lb = d1 - rmax
        far = lb > .5 * rmax
        if far.any():
            out = lb.copy()
            nr = ~far
            if nr.any():
                out[nr] = safe_min(ev, p[nr], k, n, rmax)
            return out
    out, bound = ev(p, min(k, n))
    if k >= n:
        return out
    amb = bound < np.minimum(out, .02 * rmax + 1e-9)
    if amb.any():
        sub = p[amb]
        k2 = min(n, 4 * k)
        o2, b2 = ev(sub, k2)
        if k2 < n:
            a2 = b2 < np.minimum(o2, .02 * rmax + 1e-9)
            if a2.any() and n <= 96:
                o2[a2] = ev(sub[a2], n)[0]
            elif a2.any():
                # too many elements for a full pass: a small positive step keeps the march safe-ish and slow there
                o2[a2] = np.minimum(o2[a2], np.maximum(b2[a2], 2e-4 * rmax))
                a2[:] = False
            o2 = np.where(a2, o2, np.minimum(o2, np.maximum(b2, 0)))
        out[amb] = o2
    return np.where(amb, out, np.minimum(out, np.maximum(bound, 0)))


def _seg_dist(p, A, B):
    """p (M,3), A/B (M,k,3) -> (M,k) distance to segments, and the segment parameter"""
    pa = p[:, None, :] - A
    ba = B - A
    h = np.clip(np.einsum("mkj,mkj->mk", pa, ba) / np.maximum(np.einsum("mkj,mkj->mk", ba, ba), 1e-12), 0, 1)
    v = pa - h[..., None] * ba
    return np.sqrt(np.einsum("mkj,mkj->mk", v, v)), h


def tubes(lines, radii, k=6, max_seg=None):
    """union of round tubes along polylines. lines: list of (n_i, 3) arrays; radii: per line scalar or (n_i,)
    per vertex (linearly interpolated along each segment, so tubes can taper)."""
    A, B, RA, RB = [], [], [], []
    for li, L in enumerate(lines):
        L = np.asarray(L, float)
        r = radii[li] if isinstance(radii, (list, tuple)) or (isinstance(radii, np.ndarray) and radii.ndim) else radii
        r = np.broadcast_to(np.asarray(r, float), (len(L),))
        if len(L) == 1:
            L = np.vstack([L, L + 1e-5])
            r = np.array([r[0], r[0]])
        if max_seg:
            # rule: long segments are split so the nearest-centre candidate search stays exact
            pts, rr = [L[0]], [r[0]]
            for j in range(1, len(L)):
                n = max(1, int(np.ceil(np.linalg.norm(L[j] - L[j - 1]) / max_seg)))
                for s in range(1, n + 1):
                    pts.append(L[j - 1] + (L[j] - L[j - 1]) * s / n)
                    rr.append(r[j - 1] + (r[j] - r[j - 1]) * s / n)
            L, r = np.array(pts), np.array(rr)
        A.append(L[:-1]); B.append(L[1:]); RA.append(r[:-1]); RB.append(r[1:])
    A, B, RA, RB = np.vstack(A), np.vstack(B), np.concatenate(RA), np.concatenate(RB)
    M = (A + B) * .5
    half = np.linalg.norm(B - A, axis=1) * .5
    tree = cKDTree(M)
    ext = float((half + np.maximum(RA, RB)).max())

    def ev(p, kq):
        d, i = _q(tree, p, kq)
        sd, h = _seg_dist(p, A[i], B[i])
        return (sd - (RA[i] * (1 - h) + RB[i] * h)).min(1), d[:, -1] - ext

    def fn(p):
        if len(p) == 0:
            return np.zeros(0)
        return safe_min(ev, p, k, len(M), ext, tree)
    fn.segments = (A, B, RA, RB)
    return fn


def _tri_dist(p, a, b, c):
    """p (M,3); a,b,c (M,k,3) -> (M,k) unsigned distance to triangles"""
    ab, ac = b - a, c - a
    n = np.cross(ab, ac)
    nn = np.sqrt(np.einsum("mkj,mkj->mk", n, n)) + 1e-12
    n = n / nn[..., None]
    pa = p[:, None, :] - a
    dpl = np.einsum("mkj,mkj->mk", pa, n)
    proj = p[:, None, :] - dpl[..., None] * n
    # barycentric inside test via edge cross products
    def side(u, v):
        return np.einsum("mkj,mkj->mk", np.cross(v - u, proj - u), n)
    inside = (side(a, b) >= 0) & (side(b, c) >= 0) & (side(c, a) >= 0)
    e1, _ = _seg_dist(p, a, b)
    e2, _ = _seg_dist(p, b, c)
    e3, _ = _seg_dist(p, c, a)
    return np.where(inside, np.abs(dpl), np.minimum(np.minimum(e1, e2), e3))


def sheet(V, F, thick, k=8):
    """a thin shell of half-thickness `thick` around a triangle mesh V (N,3), F (M,3) (cloth, paper, film)"""
    V, F = np.asarray(V, float), np.asarray(F, int)
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    C = (a + b + c) / 3
    rad = np.max(np.stack([np.linalg.norm(a - C, axis=1), np.linalg.norm(b - C, axis=1), np.linalg.norm(c - C, axis=1)]), 0)
    tree = cKDTree(C)
    ext = float(rad.max()) + thick
    th = np.broadcast_to(np.asarray(thick, float), (len(F),))

    def ev(p, kq):
        d, i = _q(tree, p, kq)
        return (_tri_dist(p, a[i], b[i], c[i]) - th[i]).min(1), d[:, -1] - ext

    def fn(p):
        if len(p) == 0:
            return np.zeros(0)
        return safe_min(ev, p, k, len(F), ext, tree)
    return fn


def heightfield(Hgrid, x0, x1, z0, z1, base=0.0, mask=None):
    """the top surface y = base + H(x, z) over a rectangle, solid below down to base - .05 (a puddle surface,
    a ripple, a dune patch). Lipschitz-safe: the vertical difference is scaled by 1/sqrt(1 + max slope^2)."""
    H = np.asarray(Hgrid, float)
    nz, nx = H.shape
    gy, gx = np.gradient(H, (z1 - z0) / (nz - 1), (x1 - x0) / (nx - 1))
    lip = float(np.sqrt(1 + (gx ** 2 + gy ** 2).max()))

    def fn(p):
        u = np.clip((p[:, 0] - x0) / (x1 - x0) * (nx - 1), 0, nx - 1.001)
        v = np.clip((p[:, 2] - z0) / (z1 - z0) * (nz - 1), 0, nz - 1.001)
        iu, iv = u.astype(int), v.astype(int)
        fu, fv = u - iu, v - iv
        h = (H[iv, iu] * (1 - fu) * (1 - fv) + H[iv, iu + 1] * fu * (1 - fv) + H[iv + 1, iu] * (1 - fu) * fv + H[iv + 1, iu + 1] * fu * fv)
        top = (p[:, 1] - base - h) / lip
        bot = (base - .05) - p[:, 1]
        sx = np.maximum(x0 - p[:, 0], p[:, 0] - x1)
        sz = np.maximum(z0 - p[:, 2], p[:, 2] - z1)
        d = np.maximum(np.maximum(top, bot), np.maximum(sx, sz))
        if mask is not None:
            d = np.maximum(d, mask(p))
        return d
    return fn


def transformed(fn, R, t, s=1.0):
    """a part fn moved by rotation R (3x3, local->world), translation t, uniform scale s"""
    R = np.asarray(R, float)
    t = np.asarray(t, float)

    def g(p):
        q = ((p - t) @ R) / s   # world -> local: R^T (p - t)
        return fn(q) * s
    return g


def rot(ax, ang):
    """rotation matrix about the x, y or z axis"""
    c, s = np.cos(ang), np.sin(ang)
    if ax == "x":
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    if ax == "y":
        return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def union_fn(parts):
    fns = [pt.fn for pt in parts]

    def u(p):
        d = fns[0](p)
        for f in fns[1:]:
            d = np.minimum(d, f(p))
        return d
    return u


def grad(fn, p, eps=1e-3):
    """numerical SDF gradient (collision normals for the simulators)"""
    if hasattr(fn, "grad"):
        return fn.grad(p)
    e = np.eye(3) * eps
    g = np.stack([fn(p + e[j]) - fn(p - e[j]) for j in range(3)], -1)
    return g / (np.linalg.norm(g, axis=1, keepdims=True) + 1e-12)


def instances(fns, Rs, ts, ss, k=4):
    """union of many placed copies (fn_i moved by R_i, t_i, s_i) as ONE field: a k-d tree over the copies' centres
    picks the k nearest copies per point, only those are evaluated exactly.
    rule (speed): a pile of 13 oranges as 26 separate parts cost 26 box tests per sample; as two instance fields it
    costs a tree query and ~k evaluations."""
    n = len(fns)
    ts = np.asarray(ts, float)
    Rs = [np.asarray(R, float) for R in Rs]
    ss = np.broadcast_to(np.asarray(ss, float), (n,))
    # bounding radius per copy: sample its fn on a coarse grid around the centre
    rad = np.zeros(n)
    cen = np.zeros((n, 3))
    done = {}
    for i in range(n):
        if id(fns[i]) not in done:
            ax = np.linspace(-1.6, 1.6, 17)
            g = np.stack(np.meshgrid(ax, ax, ax, indexing="ij"), -1).reshape(-1, 3)
            d = fns[i](g)
            m = d < .2
            c = g[m].mean(0) if m.any() else np.zeros(3)
            r = np.linalg.norm(g[m] - c, axis=1).max() + .25 if m.any() else 2.3
            done[id(fns[i])] = (c, r)
        c, r = done[id(fns[i])]
        # rule: the tree is built over each copy's VISUAL centre (not its model origin at the base), else a point
        # on one copy can miss it among its k nearest and the union shows Voronoi cuts
        cen[i] = ts[i] + Rs[i] @ c * ss[i]
        rad[i] = r * ss[i]
    tree = cKDTree(cen)
    rmax = float(rad.max())
    kk = min(k, n)

    same = all(f is fns[0] for f in fns)
    RT = np.stack(Rs)

    def evalk(p, kq):
        d, idx = _q(tree, p, kq)
        out = np.full(len(p), np.inf)
        if same:
            # rule (speed): copies of one shape -> one batched call over all candidates
            q = np.einsum("mkj,mkji->mki", p[:, None, :] - ts[idx], RT[idx]) / ss[idx][..., None]
            v = fns[0](q.reshape(-1, 3)).reshape(q.shape[:2]) * ss[idx]
            out = v.min(1)
        else:
            for j in range(idx.shape[1]):
                col = idx[:, j]
                for i in np.unique(col):
                    m = col == i
                    q = ((p[m] - ts[i]) @ Rs[i]) / ss[i]
                    out[m] = np.minimum(out[m], fns[i](q) * ss[i])
        return out, d[:, -1] - rmax

    def fn(p):
        if len(p) == 0:
            return np.zeros(0)
        # rule: crowded copies (a pile, 900 ivy leaves): retry ambiguous points with 4k candidates, never all
        return safe_min(evalk, p, kk, n, rmax, tree)

    def which(p):
        return _q(tree, p, 1)[1][:, 0]
    fn.which = which
    return fn


class Baked:
    """an SDF sampled once on a voxel grid; trilinear lookups + a precomputed gradient field.
    rule (speed): simulators query the same static obstacle tens of thousands of times; a 64^3 bake costs one
    batched evaluation and makes every later query a few array lookups."""

    def __init__(self, fn, lo, hi, n=72, smooth=0.0):
        self.lo, self.hi = np.asarray(lo, float), np.asarray(hi, float)
        self.n = n
        ax = [np.linspace(self.lo[j], self.hi[j], n) for j in range(3)]
        g = np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3)
        self.D = fn(g).reshape(n, n, n)
        if smooth:
            from scipy import ndimage
            self.D = ndimage.gaussian_filter(self.D, smooth)
        self.h = (self.hi - self.lo) / (n - 1)
        self.G = np.stack(np.gradient(self.D, *self.h), -1)
        self.fn = fn

    def _idx(self, p):
        u = (p - self.lo) / self.h
        out = ((u < 0) | (u > self.n - 1)).any(1)
        u = np.clip(u, 0, self.n - 1.0001)
        i = u.astype(int)
        return i, u - i, out

    def _lerp(self, A, i, f):
        x, y, z = i[:, 0], i[:, 1], i[:, 2]
        fx, fy, fz = f[:, 0], f[:, 1], f[:, 2]
        if A.ndim == 4:
            fx, fy, fz = fx[:, None], fy[:, None], fz[:, None]
        c00 = A[x, y, z] * (1 - fx) + A[x + 1, y, z] * fx
        c10 = A[x, y + 1, z] * (1 - fx) + A[x + 1, y + 1, z] * fx
        c01 = A[x, y, z + 1] * (1 - fx) + A[x + 1, y, z + 1] * fx
        c11 = A[x, y + 1, z + 1] * (1 - fx) + A[x + 1, y + 1, z + 1] * fx
        return (c00 * (1 - fy) + c10 * fy) * (1 - fz) + (c01 * (1 - fy) + c11 * fy) * fz

    def __call__(self, p):
        i, f, out = self._idx(p)
        d = self._lerp(self.D, i, f)
        if out.any():
            # outside the bake box: distance to the box is a safe lower bound
            q = np.maximum(np.maximum(self.lo - p[out], p[out] - self.hi), 0)
            d[out] = np.maximum(d[out], np.linalg.norm(q, axis=1))
        return d

    def grad(self, p):
        i, f, _ = self._idx(p)
        g = self._lerp(self.G, i, f)
        return g / (np.linalg.norm(g, axis=1, keepdims=True) + 1e-12)


def sheet_mls(V, F, thick, k=4):
    """a thin shell around a dense triangle mesh as a moving-least-squares implicit surface: the signed distances
    to the k nearest vertices' tangent planes, blended by inverse distance; beyond the mesh border the lateral
    distance takes over. rule (speed): one tree query + a few array ops, ~5x cheaper than exact triangle distance,
    and smooth (no facets) because the blend weights vary continuously."""
    from .cloth import _vertex_normals
    V = np.asarray(V, float)
    Nv = _vertex_normals(V, np.asarray(F, int))
    e = np.linalg.norm(V[F[:, 0]] - V[F[:, 1]], axis=1)
    h = float(np.median(e))
    tree = cKDTree(V)

    def fn(p):
        if len(p) == 0:
            return np.zeros(0)
        d, i = _q(tree, p, k)
        w = 1.0 / (d + .3 * h) ** 2
        w /= w.sum(1, keepdims=True)
        s = np.einsum("mkj,mkj->mk", p[:, None, :] - V[i], Nv[i])
        sd = np.abs((w * s).sum(1))
        lat = np.sqrt(np.maximum(d[:, 0] ** 2 - s[:, 0] ** 2, 0))
        out = np.maximum(sd, lat - .75 * h) - thick
        # far away: plain distance to the nearest vertex is a safe bound
        return np.where(d[:, 0] > 2 * h, d[:, 0] - h - thick, out * .8)
    return fn
