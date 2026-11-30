"""Still water painted the way the watercolour guides teach it (wave 16 plan lane; illustration.md rule 9).

  - ONE wash: the whole lake is a single region with a single vertical gradient (americanwatercolor: "a large body of
    water carries one smooth gradient"; keep it simpler than its surroundings) - no per-pixel noise, no pooled cells
  - the reflection mirrors what stands above the waterline, slightly darker (x.9 value) and cooler (Rainey: lake water is
    the sky and landscape mixed "slightly darker and cooler"), with softer edges: blurred vertically
  - it is solid near its object and breaks up with distance (americanwatercolor): a horizontal cut-mask whose band density
    rises with the distance below the waterline replaces the reflection by the plain sky-coloured water
  - after the base, 3-8 thin darker horizontal ripple strokes, wet-on-dry; the light path under the sun / moon as "a few
    short, broken horizontal strokes" of paper white (glints); the horizon line kept clean
Knob (PYDRAW_EXP): wc_water (1 = on; 0 = the wave-15 watercolour of the drawn water).
"""
import numpy as np
from scipy import ndimage

from . import paper as PP


def water_mask(G):
    from ..gbuf import MAT
    m = (G["obj"] == 0) & (G["mat"] == MAT["water"])
    H = m.shape[0]
    hz = float(G.get("horizon") or H / 2)
    m &= np.arange(H)[:, None] >= hz - 2
    m = ndimage.binary_opening(m, iterations=1)
    if m.sum() < .02 * m.size:
        return None
    lab, n = ndimage.label(m)
    sizes = ndimage.sum(np.ones_like(lab), lab, np.arange(1, n + 1))
    keep = np.zeros(n + 1, bool)
    keep[1:] = sizes > .01 * m.size
    # objects standing in the water (a boat's hull, a dock post) keep their own drawing; the lake washes round them
    return keep[lab]


def design(G, rng, sc=1.0):
    """-> (rgb with the designed lake, water mask, ripple / glint marks dict) or None"""
    M = water_mask(G)
    if M is None:
        return None
    rgb = np.asarray(G["rgb"], np.float32)
    H, W = M.shape
    yy, xx = np.mgrid[0:H, 0:W]
    # the waterline per column: the first water row (the shore / horizon the reflection hangs from)
    first = np.where(M.any(0), M.argmax(0), H).astype(np.float32)
    wl = ndimage.median_filter(first, size=max(3, int(9 * sc)) | 1)
    top = float(np.median(wl[M.any(0)]))
    # mirror: src row = 2*wl - y (what stands above, upside down)
    src = np.clip(2 * wl[None, :] - yy - 1, 0, H - 1).astype(int)
    R = rgb[src, xx]
    above = (2 * wl[None, :] - yy - 1) >= 0
    # the sky's colour near the zenith is what deep water shows far below the reflection
    sky = (G["obj"] == 0) & (G["layer"] == 1)
    skyc = np.median(rgb[sky], 0) if sky.sum() > 50 else np.median(rgb[M], 0)
    horc = np.median(rgb[sky & (yy > top - 30 * sc) & (yy < top)], 0) if (sky & (yy > top - 30 * sc) & (yy < top)).sum() > 20 else skyc
    dist = np.clip((yy - wl[None, :]) / max(H - top, 1), 0, 1).astype(np.float32)
    plain = horc[None, None] * (1 - dist[..., None]) + skyc[None, None] * dist[..., None]   # one vertical gradient
    # soft edges: blurred vertically more than across, more with distance
    Rb = np.stack([ndimage.gaussian_filter(R[..., c], (4 * sc, 1.2 * sc)) for c in range(3)], -1)
    Rb = np.where(above[..., None], Rb, plain)
    # darker and cooler than what it reflects
    cool = np.array([.86, .92, 1.04], np.float32)
    Rb = Rb * .88 * cool
    # horizontal breakup growing with distance from the waterline (a calm lake holds shapes near its object)
    n1 = PP.fbm(H, W, 6 * sc, rng, 2)
    bands = ndimage.zoom(rng.random((max(2, H // max(1, int(2 * sc))), max(2, W // max(1, int(40 * sc))))).astype(np.float32),
                         (H / max(2, H // max(1, int(2 * sc))), W / max(2, W // max(1, int(40 * sc)))), order=1)[:H, :W]
    if bands.shape != (H, W):
        bands = np.pad(bands, ((0, H - bands.shape[0]), (0, W - bands.shape[1])), mode="edge")
    bands = ndimage.gaussian_filter(bands, (.8 * sc, 10 * sc)) + (n1 - .5) * .15
    cut = bands < (.18 + .55 * dist)            # True = the reflection gives way to plain water here
    cut = ndimage.binary_opening(cut, structure=np.ones((1, 3), bool))
    k = ndimage.gaussian_filter(cut.astype(np.float32), (.7 * sc, 2.5 * sc))
    water = Rb * (1 - k[..., None]) + plain * .97 * k[..., None]
    # one wash: the lake keeps a single gradient - a very light overall vertical blur unifies it
    water = np.stack([ndimage.gaussian_filter(water[..., c], (1.2 * sc, .6 * sc)) for c in range(3)], -1)
    out = np.where(M[..., None], water, rgb)
    # ripples: a few thin darker horizontal strokes, longer toward the viewer
    ripple = np.zeros((H, W), np.float32)
    ys, xs = np.nonzero(M & (dist > .08))
    nr = int(rng.integers(3, 9))
    for _ in range(nr if len(ys) else 0):
        i = rng.integers(len(ys))
        y, x = ys[i], xs[i]
        L = int((20 + 70 * dist[y, x]) * sc * rng.uniform(.6, 1.3))
        x0, x1 = max(0, x - L // 2), min(W, x + L // 2)
        t = np.linspace(0, 1, x1 - x0)
        w = np.sin(np.pi * t) ** .6                    # tapered dry stroke
        ripple[y, x0:x1] = np.maximum(ripple[y, x0:x1], w * (rng.random(x1 - x0) > .2))
    ripple = np.clip(ndimage.gaussian_filter(ripple, (.7 * sc, 1.5 * sc)) * 1.6, 0, 1) * M
    # glints: broken white strokes on the light path under the sun / moon (paper left white)
    glint = np.zeros((H, W), np.float32)
    sun = (G.get("light") or {}).get("sun")
    if sun is not None and 0 <= sun[0] < W:
        sx = float(sun[0])
        for _ in range(int(rng.integers(6, 14))):
            d = rng.uniform(.02, .7)
            y = int(top + d * (H - top))
            if y >= H:
                continue
            spread = (8 + 40 * d) * sc
            x = int(sx + rng.normal(0, spread * .5))
            L = int(rng.uniform(4, 16) * sc * (1 + d))
            x0, x1 = max(0, x - L // 2), min(W, x + L // 2)
            if x1 > x0:
                glint[y, x0:x1] = 1
        glint = ndimage.gaussian_filter(glint, (.35 * sc, .5 * sc)) * M
        glint = np.clip(glint * 2, 0, 1)
    return out.astype(np.float32), M, {"ripple": ripple, "glint": glint, "top": top}
