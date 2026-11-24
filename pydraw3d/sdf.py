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
