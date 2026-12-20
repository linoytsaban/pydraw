"""Outer ear in a tilted local frame. Dimensions are fractions of head height."""

import numpy as np
from .field import ell, rcone, smin, smax, sstep


def height(y, p):
    """Vary ear length around the attachment at the auditory canal."""
    return (y + 0.044) / p["ear_size"] - 0.044


def axes(ax, y, z, age):
    # The ear runs from brow to nose base. Age stretches the lower lobe.
    height = (y + 0.028 + 0.008 * age) / (1 + 0.098 * age)
    forward = z + 0.042 + 0.226 * height
    outward = ax - 0.326 - 0.063 * height
    # Flaring the rim at the rear makes the concha face partly forward.
    normal = 0.83 * outward + 0.558 * forward
    across = 0.83 * forward - 0.558 * outward
    return normal, height, across


def pinna(d, ax, y, z, age):
    n, v, w = axes(ax, y, z, age)
    # Shell attached to the head by the tragus and lobule. The external
    # helix is a rolled ridge around the top and back of the hollow.
    ear = ell(n, v, w, (0.0, 0.013, 0.0), (0.029, 0.119, 0.073))
    ear = smin(ear, ell(n, v, w, (0.001, -0.085, -0.006), (0.029, 0.047, 0.042)), 0.024)
    bowl = ell(n, v, w, (0.031, 0.013, 0.002), (0.026, 0.087, 0.052))
    ear = smax(ear, -bowl, 0.014)
    radius = np.hypot((v - 0.012) / 0.099, (w + 0.001) / 0.057)
    helix = np.hypot((radius - 1.0) * 0.067, n - 0.014) - 0.010
    helix = np.maximum(helix, -v - 0.064 + 0.37 * w)
    ear = smin(ear, helix, 0.011)
    # The antihelix rises from the antitragus and forks into two crura.
    ridge = rcone(n, v, w, (0.022, -0.057, -0.005), (0.021, 0.003, -0.030), 0.012, 0.009)
    ridge = smin(ridge, rcone(n, v, w, (0.021, 0.003, -0.030), (0.014, 0.068, -0.022), 0.009, 0.006), 0.014)
    ridge = smin(ridge, rcone(n, v, w, (0.020, 0.010, -0.025), (0.018, 0.040, 0.014), 0.011, 0.006), 0.011)
    ear = smin(ear, ridge, 0.012)
    # Anchor first, then carve the canal so the cranium cannot fill it in.
    ear = smin(d, ear, 0.026)
    canal = ell(n, v, w, (0.02, -0.016, 0.009), (0.035, 0.031, 0.026))
    ear = smax(ear, -canal, 0.009)
    tragus = ell(n, v, w, (0.017, -0.018, 0.034), (0.015, 0.019, 0.012))
    return smin(ear, tragus, 0.007)


def folds(ax, y, z, age):
    """Pigment collects in the scapha and concha, leaving the helix lit."""
    out = np.zeros_like(ax)
    near = (ax > 0.267) & (np.abs(y + 0.028) < 0.173) & (np.abs(z + 0.04) < 0.132)
    if near.any():
        n, v, w = axes(ax[near], y[near], z[near], age)
        radius = np.hypot((v - 0.012) / 0.099, (w + 0.001) / 0.057)
        shell = np.exp(-(((radius - 0.751) / 0.093) ** 2))
        shell *= sstep(-0.069, -0.030, v - 0.40 * w) * sstep(-0.006, 0.007, n)
        well = np.exp(-(((w - 0.008) / 0.019) ** 2) - ((v + 0.012) / 0.025) ** 2)
        well *= sstep(0.026, -0.001, n) * sstep(-0.035, -0.010, n)
        dip = np.exp(-(((radius - 0.60) / 0.31) ** 2)) * sstep(0.019, 0.008, n) * sstep(-0.006, 0.007, n)
        out[near] = np.clip(0.62 * shell + 0.89 * well + 0.19 * dip, 0, 1)
    return out
