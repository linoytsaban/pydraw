"""Grounds and noise for the paint media (wave 15): cold-press watercolour paper, canvas weave, toned gouache board.

Everything is generated from the seed (value noise zoomed with cubic splines, no image files). Heights are 0..1,
float32, HxW; the renderers use them three ways: pigment settles in the valleys (granulation), a raking light over the
height gives the visible tooth, and dry brush skips the valleys.
"""
import numpy as np
from scipy import ndimage


def vnoise(H, W, cell, rng, order=3):
    """smooth value noise with feature size `cell` px, 0..1 (cubic-spline zoom of a random grid)"""
    gh, gw = int(np.ceil(H / cell)) + 3, int(np.ceil(W / cell)) + 3
    g = rng.random((gh, gw)).astype(np.float32)
    z = ndimage.zoom(g, cell, order=order, mode="reflect", prefilter=False)
    oy, ox = cell, cell
    return np.clip(z[oy:oy + H, ox:ox + W], 0, 1)


def fbm(H, W, cell, rng, octaves=4, gain=.5):
    acc = np.zeros((H, W), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        c = max(1.0, cell / (2 ** o))
        acc += amp * (vnoise(H, W, int(round(c)), rng) if c >= 2 else rng.random((H, W)).astype(np.float32))
        tot += amp
        amp *= gain
    return acc / tot


def cold_press(H, W, rng, scale=1.0):
    """cold-press watercolour paper: rounded bumps a few px across (worley-like via blurred dots) + fine fibre noise"""
    s = scale
    dots = (rng.random((H, W)) < .02 / (s * s)).astype(np.float32)
    bumps = ndimage.gaussian_filter(dots, 2.2 * s)
    bumps /= bumps.max() + 1e-6
    fine = ndimage.gaussian_filter(rng.random((H, W)).astype(np.float32), .7)
    fib = fbm(H, W, 24 * s, rng, 3)
    h = .55 * bumps + .25 * (fine - fine.min()) / (np.ptp(fine) + 1e-6) + .2 * fib
    h = (h - h.min()) / (np.ptp(h) + 1e-6)
    return h.astype(np.float32)


def canvas_weave(H, W, rng, period=4.0):
    """linen canvas: a plain weave of threads ~period px, with slubs (thicker threads) and irregular spacing"""
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    jx = fbm(H, W, 40, rng, 2) * 2.5
    jy = fbm(H, W, 40, rng, 2) * 2.5
    u = (x + jx) * 2 * np.pi / period
    v = (y + jy) * 2 * np.pi / period
    # over-under: warp threads rise where weft dips
    cell = (np.floor((x + jx) / period) + np.floor((y + jy) / period)) % 2
    warp = (.5 + .5 * np.cos(u)) * np.where(cell > 0, 1.0, .65)
    weft = (.5 + .5 * np.cos(v)) * np.where(cell > 0, .65, 1.0)
    h = np.maximum(warp, weft)
    slub = fbm(H, W, 18, rng, 2)
    h = h * (.8 + .4 * slub)
    return ((h - h.min()) / (np.ptp(h) + 1e-6)).astype(np.float32)


def relief(h, light=(-.6, -.8), strength=1.0):
    """raking-light shading of a height field: 1 + strength * (n . l - mean), ~0.85..1.15"""
    gy, gx = np.gradient(h)
    s = -(gx * light[0] + gy * light[1])
    return (1 + strength * s).astype(np.float32)


def deckle(H, W, rng, margin=.05, rough=.03):
    """a hand-painted vignette mask (1 inside the painted area, 0 on the bare paper border), ragged edge"""
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.minimum(np.minimum(x, W - 1 - x), np.minimum(y, H - 1 - y)) / max(H, W)
    n = fbm(H, W, H / 8, rng, 4)
    return np.clip((d - margin + (n - .5) * rough * 2) / .012, 0, 1).astype(np.float32)
