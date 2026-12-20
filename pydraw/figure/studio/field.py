"""Signed distance primitives, smooth blends and deterministic value noise."""

import numpy as np

F = np.float32


# ---------------------------------------------------------------- primitives
def ell(x, y, z, c, r):
    px, py, pz = (x - c[0]) / r[0], (y - c[1]) / r[1], (z - c[2]) / r[2]
    k0 = np.sqrt(px * px + py * py + pz * pz)
    qx, qy, qz = px / r[0], py / r[1], pz / r[2]
    # At the centre the gradient vanishes and the nearest point is one
    # short radius away. Regularize the ratio toward that distance so
    # a subtractive ellipsoid cannot leave a false surface in the hole.
    k1 = np.sqrt(qx * qx + qy * qy + qz * qz)
    eps = F(1.0e-6)
    return (k0 * (k0 - 1.0) - F(min(r)) * eps) / (k1 + eps)


def sph(x, y, z, c, r):
    return np.sqrt((x - c[0]) ** 2 + (y - c[1]) ** 2 + (z - c[2]) ** 2) - r


def rcone(x, y, z, a, b, ra, rb):
    """capsule from a to b with radius lerped ra->rb"""
    ax, ay, az = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    px, py, pz = x - a[0], y - a[1], z - a[2]
    L2 = ax * ax + ay * ay + az * az
    h = np.clip((px * ax + py * ay + pz * az) / L2, 0, 1)
    dx, dy, dz = px - ax * h, py - ay * h, pz - az * h
    return np.sqrt(dx * dx + dy * dy + dz * dz) - (ra + (rb - ra) * h)


def smin(a, b, k):
    # Outside the blend band this reduces to min() exactly.
    h = np.maximum(k - np.abs(a - b), 0)
    return np.minimum(a, b) - (0.25 / k) * h * h


def smax(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0)
    return np.maximum(a, b) + (0.25 / k) * h * h


# ---------------------------------------------------------------- value noise
_rng = np.random.default_rng(7)
_PERM = _rng.random(1 << 20).astype(F)


def vnoise(x, y, z):
    """Trilinear value noise. Only the low 20 bits enter the table."""

    def axis(v, prime):
        v = np.asarray(v, dtype=F)
        lo = np.floor(v)
        frac = v - lo
        cell = lo.astype(np.int32)
        return (
            np.multiply(cell, prime, dtype=np.int32),
            np.multiply(cell + 1, prime, dtype=np.int32),
            frac * frac * (3 - 2 * frac),
        )

    x0, x1, tx = axis(x, 73856093)
    y0, y1, ty = axis(y, 19349663)
    z0, z1, tz = axis(z, 83492791)

    def row(yz):
        a = _PERM[(x0 ^ yz) & (_PERM.size - 1)]
        b = _PERM[(x1 ^ yz) & (_PERM.size - 1)]
        return a + (b - a) * tx

    def plane(z):
        a = row(y0 ^ z)
        return a + (row(y1 ^ z) - a) * ty

    a = plane(z0)
    return a + (plane(z1) - a) * tz


def fbm(x, y, z, oct=4):
    s, a, f = 0, 0.5, 1.0
    for _ in range(oct):
        s = s + a * vnoise(x * f, y * f, z * f)
        f *= 2.03
        a *= 0.5
    return s


def sstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def normalize(x, y, z):
    length = np.sqrt(x * x + y * y + z * z) + 1e-9
    return x / length, y / length, z / length
