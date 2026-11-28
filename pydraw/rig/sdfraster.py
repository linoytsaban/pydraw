"""SDF raster backend for the rig core (wave 15, animals lane): the same prims as rig.core (ellipsoids, tubes) drawn
by numpy sphere tracing of their signed distance field, so masses can MELT into each other the way a sculptor
models clay over an armature: the neck into the chest, the haunch into the barrel, the forearm out of the shoulder.

  blend  {tag: k}            prims sharing a tag form one smooth mass (polynomial smooth-min, radius k, model units)
  attach {tag: (k, target)}  a tag's mass melts into the target tag's mass with radius k (a leg into the trunk);
                             tags never melt into each other otherwise (the near leg stays in front of the far leg)

raster_sdf(prims, cam, SS, blend, attach) returns rig.core's Raster (x0, y0, SS, Z, N, P, W, H) so resolve /
inner_edges / composite work unchanged; the Figure it builds (fig.eval) is kept on the Raster for ambient
occlusion / crease probes. Pure numpy, rules only."""
import math
import numpy as np

F32 = np.float32


def round_cone(p, a, b, r1, r2):
    """exact SDF of a tapered capsule (iq's round cone)"""
    ba = b - a
    l2 = float(ba @ ba)
    if l2 < 1e-12:
        return np.sqrt(((p - a) ** 2).sum(-1)) - max(r1, r2)
    rr = r1 - r2
    a2 = l2 - rr * rr
    il2 = 1.0 / l2
    pa = p - a
    y = pa @ ba
    z = y - l2
    w = pa * l2 - y[:, None] * ba
    x2 = (w * w).sum(-1)
    y2 = y * y * l2
    z2 = z * z * l2
    k = np.sign(rr) * rr * rr * x2
    return np.where(np.sign(z) * a2 * z2 > k, np.sqrt(x2 + z2) * il2 - r2,
                    np.where(np.sign(y) * a2 * y2 < k, np.sqrt(x2 + y2) * il2 - r1,
                             (np.sqrt(np.maximum(x2 * a2 * il2, 0)) + y * rr) * il2 - r1))


def smin(a, b, k):
    if k <= 0:
        return np.minimum(a, b)
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def prim_sdf(pr, p):
    if pr.kind == "ell":
        q = (p - pr.c) @ pr.axes.T
        r = pr.r
        k0 = np.sqrt(((q / r) ** 2).sum(-1))
        k1 = np.sqrt(((q / (r * r)) ** 2).sum(-1))
        d = k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)
    else:
        d = round_cone(p, pr.a, pr.b, pr.ra, pr.rb)
    if pr.clip is not None:
        n, d0 = np.asarray(pr.clip[0], float), pr.clip[1]
        d = np.maximum(d, -(p @ n - d0))
    return d


def prim_bound(pr):
    if pr.kind == "ell":
        return pr.c, float(np.max(pr.r))
    return (pr.a + pr.b) * .5, float(np.linalg.norm(pr.b - pr.a)) * .5 + max(pr.ra, pr.rb)


class Figure:
    """the smooth-union SDF of a prim list (see module doc)"""

    def __init__(self, prims, blend=None, attach=None):
        self.prims = prims
        self.blend = blend or {}
        self.attach = attach or {}
        self.groups = {}
        for i, p in enumerate(prims):
            self.groups.setdefault(p.tag, []).append(i)
        # evaluation order: targets before the tags that attach to them
        order, seen = [], set()

        def visit(t, depth=0):
            if t in seen or depth > 20:
                return
            a = self.attach.get(t)
            if a and a[1] in self.groups:
                visit(a[1], depth + 1)
            seen.add(t)
            order.append(t)
        for t in self.groups:
            visit(t)
        self.order = order
        self.bnd = [prim_bound(p) for p in prims]
        ks = [v for v in self.blend.values()] + [a[0] for a in self.attach.values()] + [0.0]
        self.margin = max(ks) * 2 + .03

    def eval(self, p, want_prim=False):
        n = len(p)
        raw, melted = {}, {}
        best = np.full(n, 1e9) if want_prim else None
        bi = np.zeros(n, np.int32) if want_prim else None
        for t in self.order:
            k = self.blend.get(t, 0.0)
            d = None
            for i in self.groups[t]:
                # rule (speed): far from a prim's bounding sphere the sphere distance is a safe lower bound; the exact
                # SDF is evaluated only near it (closer than the largest blend radius + a margin)
                c, r = self.bnd[i]
                e = np.sqrt(((p - c) ** 2).sum(-1)) - r
                near = e < self.margin
                if near.all():
                    e = prim_sdf(self.prims[i], p)
                elif near.any():
                    e[near] = prim_sdf(self.prims[i], p[near])
                if want_prim:
                    m = e < best
                    best = np.where(m, e, best)
                    bi = np.where(m, i, bi)
                d = e if d is None else smin(d, e, k)
            raw[t] = d
            a = self.attach.get(t)
            if a and a[1] in melted:
                d = smin(melted[a[1]], d, a[0])
            melted[t] = d
        D = None
        for t in self.order:
            D = melted[t] if D is None else np.minimum(D, melted[t])
        return (D, bi) if want_prim else D

    def bounds(self):
        lo, hi = np.full(3, 1e9), np.full(3, -1e9)
        for p in self.prims:
            c, r = prim_bound(p)
            lo = np.minimum(lo, c - r)
            hi = np.maximum(hi, c + r)
        return lo, hi


def raster_sdf(prims, cam, SS=2, blend=None, attach=None, pad=2, steps=80, clip_y=None, rect=None):
    """sphere-trace the prims under rig.core's orthographic Camera; returns rig.core.Raster (+ .fig, .Pm model points)"""
    from .core import Raster
    fig = Figure(prims, blend, attach)
    lo, hi = fig.bounds()
    corners = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    V = corners @ cam.R.T
    s = cam.scale
    ox, oy = cam.origin
    x0 = int(math.floor(ox + V[:, 0].min() * s)) - pad
    x1 = int(math.ceil(ox + V[:, 0].max() * s)) + pad
    y0 = int(math.floor(oy - V[:, 1].max() * s)) - pad
    y1 = int(math.ceil(oy - V[:, 1].min() * s)) + pad
    if clip_y is not None:
        y1 = min(y1, int(math.ceil(clip_y)))
    if rect is not None:      # only what lands on the canvas is traced (a close-up runs off its edges)
        x0, y0 = max(x0, int(rect[0])), max(y0, int(rect[1]))
        x1, y1 = min(x1, int(rect[2])), min(y1, int(rect[3]))
    W, H = (x1 - x0) * SS, (y1 - y0) * SS
    if W <= 0 or H <= 0 or W * H > 4e6:
        return None
    zf, zb = float(V[:, 2].max()) + .05, float(V[:, 2].min()) - .05
    X = ((np.arange(W) + .5) / SS + x0 - ox) / s
    Y = -((np.arange(H) + .5) / SS + y0 - oy) / s
    XX, YY = np.meshgrid(X, Y)
    vx, vy = XX.ravel(), YY.ravel()
    n = vx.size
    t = np.zeros(n)
    hit = np.zeros(n, bool)
    alive = np.arange(n)
    if clip_y is not None:
        sy = (np.repeat(np.arange(H), W) + .5) / SS + y0
        alive = alive[sy < clip_y]
    eps = .3 / s
    Rt = cam.R      # model = R^T view  -> row form: v @ R
    for _ in range(steps):
        if not len(alive):
            break
        v = np.stack([vx[alive], vy[alive], zf - t[alive]], -1)
        d = fig.eval(v @ Rt)
        h = d < eps
        hit[alive[h]] = True
        t[alive] += np.maximum(d * .92, eps * .4)
        alive = alive[~h & (zf - t[alive] > zb)]
    R = Raster()
    R.x0, R.y0, R.SS, R.W, R.H = x0, y0, SS, x1 - x0, y1 - y0
    Z = np.full(n, -np.inf, F32)
    N = np.zeros((n, 3), F32)
    P = np.full(n, -1, np.int32)
    Pm = np.zeros((n, 3), F32)
    if hit.any():
        idx = np.nonzero(hit)[0]
        vh = np.stack([vx[idx], vy[idx], zf - t[idx]], -1)
        pm = vh @ Rt
        _, bi = fig.eval(pm, want_prim=True)
        e = max(.5 / s, 1e-3)
        g = np.stack([fig.eval(pm + dd) - fig.eval(pm - dd) for dd in np.eye(3) * e], -1)
        g /= np.linalg.norm(g, axis=-1, keepdims=True) + 1e-9
        gv = g @ cam.R.T
        Z[idx] = (zf - t[idx]) * s
        N[idx] = np.stack([gv[:, 0], -gv[:, 1], gv[:, 2]], -1)
        P[idx] = bi
        Pm[idx] = pm
    R.Z, R.N, R.P = Z.reshape(H, W), N.reshape(H, W, 3), P.reshape(H, W)
    R.Pm = Pm.reshape(H, W, 3)
    R.fig = fig
    return R
