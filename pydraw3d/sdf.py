"""Signed-distance primitives and helpers on numpy arrays of points (N, 3). Pure math, no learned anything."""
import numpy as np


def length(v):
    # rule (speed): einsum avoids the generic reduce; ~3x faster than (v*v).sum(-1) on (N,3)
    return np.sqrt(np.einsum("ij,ij->i", v, v)) if v.ndim == 2 else np.sqrt((v * v).sum(-1))


def sphere(p, c, r):
    return length(p - c) - r


def ellipsoid(p, c, rad):
    q = (p - c) / rad
    k0 = length(q)
    k1 = length(q / rad)
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-6)


def capsule(p, a, b, r):
    a, b = np.asarray(a, float), np.asarray(b, float)
    pa, ba = p - a, b - a
    h = np.clip((pa @ ba) / (ba @ ba), 0, 1)
    return length(pa - h[:, None] * ba) - r


def rbox(p, c, half, r=0.0):
    q = np.abs(p - c) - (np.asarray(half, float) - r)
    return length(np.maximum(q, 0)) + np.minimum(q.max(-1), 0) - r


def cylinder(p, c, r, h, rr=0.0):
    """vertical capped cylinder centred at c, radius r, half-height h, edge rounding rr"""
    q = p - c
    d = np.stack([np.sqrt(q[:, 0] ** 2 + q[:, 2] ** 2) - r + rr, np.abs(q[:, 1]) - h + rr], -1)
    return np.minimum(np.maximum(d[:, 0], d[:, 1]), 0) + length(np.maximum(d, 0)) - rr


def cone(p, base, r, h):
    """vertical cone standing on `base` with radius r and height h"""
    q = p - base
    rad = np.sqrt(q[:, 0] ** 2 + q[:, 2] ** 2)
    y = q[:, 1]
    # 2D distance to the triangle (0,0)-(r,0)-(0,h) in (rad, y)
    k = np.array([-h, r]) / np.hypot(r, h)   # outward normal of the slanted side
    side = (rad - r) * k[0] * -1 + y * k[1]
    side = (rad * h + y * r - r * h) / np.hypot(r, h)
    bottom = -y
    d = np.maximum(side, bottom)
    # outside corner/tip corrections are ignored (good enough for marching with a safety factor)
    return d


def torus(p, c, R, r):
    q = p - c
    x = np.sqrt(q[:, 0] ** 2 + q[:, 2] ** 2) - R
    return np.sqrt(x * x + q[:, 1] ** 2) - r


def smin(a, b, k):
    if k <= 0:
        return np.minimum(a, b)
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def rot_y(p, ang):
    c, s = np.cos(ang), np.sin(ang)
    out = p.copy()
    out[:, 0] = c * p[:, 0] + s * p[:, 2]
    out[:, 2] = -s * p[:, 0] + c * p[:, 2]
    return out


# ---- value noise (hash-based, deterministic) ----
def _hash(ix, iy, iz, seed=0):
    n = (ix * 374761393 + iy * 668265263 + iz * 2147483647 + seed * 144665) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def noise3(p, seed=0):
    f = np.floor(p)
    t = p - f
    t = t * t * (3 - 2 * t)
    i = f.astype(np.int64)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (t[:, 0] if dx else 1 - t[:, 0]) * (t[:, 1] if dy else 1 - t[:, 1]) * (t[:, 2] if dz else 1 - t[:, 2])
                out = out + w * _hash(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz, seed)
    return out


def fbm(p, octaves=4, seed=0):
    a, s, tot = 0.5, 1.0, 0
    for o in range(octaves):
        tot = tot + a * noise3(p * s, seed + o)
        a *= .5
        s *= 2.03
    return tot


def worley(p, seed=0):
    """Cellular noise: (F1, F2 distances to the nearest two feature points, id of the nearest cell in 0..1)."""
    f = np.floor(p)
    i = f.astype(np.int64)
    best1 = np.full(len(p), 9.0)
    best2 = np.full(len(p), 9.0)
    cid = np.zeros(len(p))
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                ix, iy, iz = i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz
                fp = np.stack([ix + _hash(ix, iy, iz, seed), iy + _hash(ix, iy, iz, seed + 7), iz + _hash(ix, iy, iz, seed + 13)], -1)
                d = length(p - fp)
                closer = d < best1
                best2 = np.where(closer, best1, np.minimum(best2, d))
                cid = np.where(closer, _hash(ix, iy, iz, seed + 29), cid)
                best1 = np.minimum(best1, d)
    return best1, best2, cid


def polygon2d(px, py, verts):
    """Signed distance from 2D points (px, py) to a closed polygon verts [(x, y), ...] (Inigo Quilez's formula)."""
    v = np.asarray(verts, float)
    d = (px - v[0, 0]) ** 2 + (py - v[0, 1]) ** 2
    s = np.ones_like(px)
    n = len(v)
    j = n - 1
    for i in range(n):
        ex, ey = v[j, 0] - v[i, 0], v[j, 1] - v[i, 1]
        wx, wy = px - v[i, 0], py - v[i, 1]
        h = np.clip((wx * ex + wy * ey) / max(ex * ex + ey * ey, 1e-12), 0, 1)
        bx, by = wx - ex * h, wy - ey * h
        d = np.minimum(d, bx * bx + by * by)
        c1 = py >= v[i, 1]
        c2 = py < v[j, 1]
        c3 = ex * wy > ey * wx
        flip = (c1 & c2 & c3) | (~c1 & ~c2 & ~c3)
        s = np.where(flip, -s, s)
        j = i
    return s * np.sqrt(d)


def lathe(p, profile, c=(0.0, 0.0, 0.0)):
    """Solid of revolution around the vertical axis through c. profile: [(r, y), ...] from the bottom to the top
    (r >= 0); the axis closes it. Exact SDF."""
    q = p - np.asarray(c, float)
    r = np.sqrt(q[:, 0] ** 2 + q[:, 2] ** 2)
    prof = list(profile)
    # rule: mirror the profile across the axis so the axis is inside the shape, not a boundary
    verts = [(float(a), float(b)) for a, b in prof] + [(-float(a), float(b)) for a, b in reversed(prof)]
    return polygon2d(r, q[:, 1], verts)


def extrude2d(p, verts, half_depth, c=(0.0, 0.0, 0.0)):
    """A flat 2D polygon (in x, y) extruded along z by +-half_depth (signs, cut-outs, gears, leaves)."""
    q = p - np.asarray(c, float)
    d2 = polygon2d(q[:, 0], q[:, 1], verts)
    w = np.stack([d2, np.abs(q[:, 2]) - half_depth], -1)
    return np.minimum(np.maximum(w[:, 0], w[:, 1]), 0) + length(np.maximum(w, 0))
