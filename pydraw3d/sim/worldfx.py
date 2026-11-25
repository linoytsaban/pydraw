"""Simulated ground for the procedural world (wave 12): Werner dunes as the desert's dune relief, drying-mud
cracks as the near-ground surface. Both maps are periodic, so they tile the terrain without seams."""
import numpy as np

from .build import cached
from . import growth as G


def _bilerp(M, u, v):
    n0, n1 = M.shape
    u = np.mod(u, 1.0) * n1
    v = np.mod(v, 1.0) * n0
    iu, iv = u.astype(int) % n1, v.astype(int) % n0
    fu, fv = u - np.floor(u), v - np.floor(v)
    ju, jv = (iu + 1) % n1, (iv + 1) % n0
    return (M[iv, iu] * (1 - fu) * (1 - fv) + M[iv, ju] * fu * (1 - fv) + M[jv, iu] * (1 - fu) * fv + M[jv, ju] * fu * fv)


def dunes(xm, zm, period=140.0):
    """dune height 0..1 at world metres (x, z); the wind blew along +x in the simulation, here across the view"""
    Hd = cached(("dunes", 0), lambda: G.werner_dunes(n=96, sweeps=160, hop=3))
    from scipy import ndimage
    Hs = cached(("dunes_s", 0), lambda: ndimage.gaussian_filter(Hd, 1.0, mode="wrap"))
    lo, hi = Hs.min(), Hs.max()
    # rule: wind along the viewer's x: slip faces run away from the camera, crests cross the view
    return (_bilerp(Hs, xm / period, zm / period) - lo) / (hi - lo + 1e-9)


def cracks(alb, N, xm, zm, k, tile=3.2):
    """darken crack lines, turn plate edges up (curling mud) and dry the plates; k = near-ground fade (n,1)"""
    M, _ = cached(("cracks", 0), lambda: G.drying_cracks())
    c = _bilerp(M, xm / tile, zm / tile)
    e = 1e-3 * tile * 3
    gx = (_bilerp(M, (xm + e) / tile, zm / tile) - _bilerp(M, (xm - e) / tile, zm / tile))
    gz = (_bilerp(M, xm / tile, (zm + e) / tile) - _bilerp(M, xm / tile, (zm - e) / tile))
    mud = np.array([.55, .38, .22])
    a = alb * .15 + mud * .85
    dark = np.clip((c - .15) * 2.0, 0, 1)[:, None] * np.clip(k * 1.5, 0, 1)
    a = a * (1 - .8 * dark)
    Nn = N.copy()
    # rule: the plates' edges curl up as the top dries faster than the bottom -> tilt normals at crack borders
    Nn[:, 0] -= gx * 1.2 * k[:, 0]
    Nn[:, 2] -= gz * 1.2 * k[:, 0]
    Nn /= np.linalg.norm(Nn, axis=-1, keepdims=True)
    return a, Nn
