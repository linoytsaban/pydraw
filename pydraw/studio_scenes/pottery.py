"""Solids for the table. All dimensions are in units of the local apple radius."""

from dataclasses import dataclass

import numpy as np
from ..figure.studio.field import F, ell, normalize, rcone, smax, smin


@dataclass
class Item:
    entity: int
    kind: str
    pigment: np.ndarray
    x: float = 0
    z: float = 0
    scale: float = 1
    yaw: float = 0
    leaves: bool = True

    @property
    def fruit(self):
        return self.kind in ("apple", "pear", "orange", "lemon")

    @property
    def height(self):
        return dict(vase=3.62, teapot=2.62, cup=1.92, lemon=1.51, orange=1.84, pear=2.71, apple=1.83)[
            self.kind
        ]

    @property
    def radius(self):
        return dict(vase=1.22, teapot=1.57, cup=1.0, lemon=1.13, orange=0.93, pear=0.89, apple=1.0)[self.kind]


def fruit(obj, x, y, z, parts):
    r = np.hypot(x, z)
    if obj.kind == "lemon":
        a = np.abs(x)
        d = np.hypot(a * 0.72, np.hypot(y - 0.737 - 0.09 * x, z)) - 0.75
        d -= 0.081 * np.exp(-(((a - 1.11) / 0.112) ** 2))
        return (d, np.zeros_like(d)) if parts else d
    if obj.kind == "orange":
        d = np.hypot(r, (y - 0.897) * 1.04) - 0.94
        d += 0.052 * np.exp(-r * r * 41)
        start = 1.746
    else:
        h = y - 0.9
        theta = np.arctan2(z, x)
        if obj.kind == "pear":
            body = np.hypot(r, h) - 0.905
            neck = np.hypot(np.hypot(x + 0.08 * h, z) * 1.61, (h - 1.06) * 0.86) - 0.627
            d = smin(body, neck * 0.68, 0.43)
            d += 0.017 * np.sin(theta * 5) * r
            start = 2.535
        else:
            d = np.hypot(r, h * 1.01) - (0.974 + 0.125 * h - 0.061 * h * h)
            d += (0.272 + h * 0.07) * np.exp(-r * r * 7.7)
            d += (0.009 + 0.023 * h * h) * np.sin(theta * 5 + 0.19 * h) * np.minimum(1.0, r * 4)
            start = 1.54
    if obj.kind == "orange" and not obj.leaves:
        return (d, np.zeros_like(d)) if parts else d
    offset = -0.135 if obj.kind == "pear" else 0
    up = 0.28 if obj.kind == "orange" else 0.49
    stem = rcone(x, y, z, (offset, start - 0.13, 0), (offset - 0.138, start + up, 0.07), 0.038, 0.031)
    stem += 0.018 * np.sin((y - start) * 9)
    other = stem
    if obj.leaves:
        u = x - offset - 0.332
        v = y - start - up * 0.87 - 0.102 + 1.02 * u * u + 0.22 * u
        w = z + 0.05 + 0.27 * u
        # Scale the implicit ellipsoid near its thin edge for safe stepping.
        leaf = ell(u, 0.78 * w + 0.63 * v, 0.78 * v - 0.63 * w, (0, 0, 0), (0.53, 0.239, 0.039))
        other = np.minimum(stem, leaf)
    if parts:
        return np.minimum(d, other), np.where(other < d, np.where(stem <= other, 1, 2), 0)
    return np.minimum(d, other)


def vessel(obj, x, y, z, parts):
    r = np.hypot(x, z)
    if obj.kind == "cup":
        # A rounded wall continues over the lip and back down inside the cup.
        rim = 0.958 + 0.033 * (y - 1)
        shell = np.hypot(r - rim, np.maximum(y - 1.84, 0)) - 0.05
        base = smax(r - rim - 0.046, 0.039 - y, 0.26)
        d = np.maximum(base, smin(y - 0.18, shell, 0.08))
        handle = np.hypot(np.hypot((x - 1.036) * 1.16, y - 1.027) - 0.584, z) - 0.127
        d = smin(d, np.maximum(handle, 0.90 - x), 0.085)
        liquid = np.maximum(r - 0.959, y - 1.674)
        liquid = np.maximum(liquid, 0.143 - y)
        if parts:
            return np.minimum(d, liquid), np.where(liquid < d, 3, 0)
        return np.minimum(d, liquid)
    if obj.kind == "vase":
        body = np.hypot(r, (y - 1.21) * 0.91) - 1.193
        neck = np.hypot(r - 0.443 - 0.042 * np.cos((y - 3.55) * 4.2), np.maximum(y - 3.531, 0)) - 0.056
        d = smin(body, np.maximum(neck, 1.5 - y), 0.38)
        d = np.maximum(d, np.minimum(0.372 - r, y - 1.0))
        d = smax(d, 0.012 - y, 0.073)
        d = smin(d, np.hypot(np.maximum(0, r - 0.627), y - 0.065) - 0.062, 0.044)
    else:
        # Lathed body and foot, arched handle and the rising, hollow spout.
        body = np.hypot(r * 0.762, y - 1.075) - 1.17
        body = np.maximum(body, 0.102 - y)
        body = smax(body, y - 2.065, 0.051)
        foot = np.hypot(np.maximum(0, r - 0.789), y - 0.087) - 0.079
        d = smin(body, foot, 0.064)
        handle = np.hypot(np.hypot((x + 1.445) * 1.079, y - 1.201) - 0.813, z) - 0.118
        d = smin(d, np.maximum(handle, x + 1.03), 0.17)
        q = np.clip((x - 1.22) * 0.82, 0, 1)
        axis = 1.04 + 1.018 * q * q * (3 - 2 * q)
        tube = np.hypot((y - axis) * 0.79, z)
        mouth = 0.352 - 0.215 * q + 0.134 * np.exp(-(((q - 1) * 5.2) ** 2))
        spout = np.maximum(tube - mouth, 1.16 - x)
        spout = smax(spout, x - 2.445 - 0.53 * (y - 2.05), 0.056)
        spout = smax(spout, np.minimum(mouth - 0.067 - tube, x - 1.762), 0.025)
        d = smin(d, spout, 0.11)
        lid = ell(x, y, z, (0, 2.078, 0), (0.846, 0.203, 0.846))
        cap = ell(x, y, z, (0, 2.488, 0), (0.251, 0.179, 0.251))
        post = np.hypot(np.maximum(0, r - 0.108), y - 2.323) - 0.103
        lid = smin(smin(lid, post, 0.057), cap, 0.037)
        d = np.minimum(d, lid)
    return (d, np.zeros_like(d)) if parts else d


# Tilt the camera down enough to see tea and the opening of the handle.
SINE = 0.289
COSINE = (1 - SINE**2) ** 0.5


def cast(st, obj, ground):
    """Bound each solid, march only live rays, then differentiate at the hits."""
    fn = fruit if obj.fruit else vessel
    sine, cosine = F(np.sin(obj.yaw)), F(np.cos(obj.yaw))
    x = (st.x - obj.x) / obj.scale
    y = (ground - st.y + obj.z * SINE) / obj.scale
    span = 2.88 if obj.kind == "teapot" else 1.86 if obj.kind == "cup" else 1.46
    # Match the lowest part of the shape, including the lobes below
    # the apple's dimple, to the support plane.
    lift = {"apple": 0.236, "orange": 0.027, "cup": 0.041, "teapot": 0.011}.get(obj.kind, 0)
    y = y + lift * COSINE
    i, j = np.nonzero((np.abs(x) < span) & (y > -0.65) & (y < obj.height + 0.83))
    x, y = x[i, j], y[i, j]
    distance = np.full(len(x), span, F)
    idx = np.arange(len(i))
    hits = np.zeros(len(i), bool)

    def local(idx):
        a, b, c = x[idx], y[idx], distance[idx]
        height = b * COSINE + c * SINE
        z = -b * SINE + c * COSINE
        return a * cosine - z * sine, height, a * sine + z * cosine

    for _ in range(95):
        if not len(idx):
            break
        step = fn(obj, *local(idx), False)
        hit = step < 0.00047
        hits[idx[hit]] = True
        distance[idx] -= step * 0.78
        idx = idx[(distance[idx] > -span) & ~hit]
    x0, y0, z0 = local(hits)
    eps = 0.00057
    xyz = [x0, y0, z0]

    def delta(k, sign):
        point = xyz.copy()
        point[k] = point[k] + sign * eps
        return fn(obj, *point, False)

    nx, ny, nz = normalize(*(delta(k, 1) - delta(k, -1) for k in range(3)))
    normals = np.stack((nx * cosine + nz * sine, ny, -nx * sine + nz * cosine), axis=1)
    _, parts = fn(obj, *xyz, True)
    raw_z = (distance[hits] * COSINE - y[hits] * SINE) * obj.scale + obj.z
    return (i[hits], j[hits]), raw_z, normals, xyz, parts
