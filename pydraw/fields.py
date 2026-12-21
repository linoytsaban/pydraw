"""Deterministic continuous fields. Angular coordinates wrap at 2 pi."""

import numpy as np
from scipy.ndimage import map_coordinates


def sat(x):
    return np.clip(x, 0.0, 1.0)


def ramp(x):
    t = sat(x)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a + (np.asarray(b, dtype="f") - a) * t[..., None]


def noise(rng, x, y, n=256):
    a = rng.standard_normal((n, n), dtype="f")
    return map_coordinates(a, np.broadcast_arrays(y, x), order=1, mode="grid-wrap")


def fb(rng, x, y, steps=6):
    return sum(noise(rng, x * (2**i), y * (2**i)) * (0.55**i) for i in range(steps))


def fibres(rng, a, r):
    """Bend long fibres around a local growth axis with several scales of jitter."""

    def strand(n, m=1, warp=0):
        return noise(rng, (a + warp) * n / (2 * np.pi), r * m, n)

    w = 0.027 * strand(48, 7) + 0.008 * strand(122, 10) + 0.007 * strand(23, 17)
    raw = (
        1.8 * strand(82, 4, w)
        + strand(193, 5, w)
        + strand(490, 8, w)
        + 0.8 * strand(940, 6, w)
    )
    return w, raw
