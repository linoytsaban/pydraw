"""Conference lights and an optional fingertip projector for any speaker."""

from functools import lru_cache

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

from . import fibres, model, gesture
from .cinema import bokeh, screen, visibility
from .field import F, sstep


def drop(x, y):
    """A luminous droplet on the screen at the back of the stage."""
    u = (x + 0.304) / 0.109
    v = (y - 0.018) / 0.107
    wide = np.sqrt(np.maximum(0.0, 1.0 - v * v))
    # Tangent from the round bulb up to a point.
    wide = np.where(v > 0.49, 0.871 - 0.565 * (v - 0.49), wide)
    d = np.maximum(np.abs(u) - wide, -1.0 - v)
    mask = sstep(0.033, -0.024, d)
    glow = np.exp(-((u + 0.38) ** 2 / 0.035 + (v + 0.066) ** 2 / 0.23))
    grad = np.clip(0.54 + 0.24 * v - 0.19 * u, 0, 1)
    drop = np.array([0.36, 0.006, 0.040], F) + grad[..., None] * [0.62, 0.024, 0.012]
    drop += np.exp(-(((v + 0.52) / 0.36) ** 2) - ((u - 0.24) / 0.55) ** 2)[..., None] * [0.42, 0.032, 0.018]
    drop += glow[..., None] * [0.60, 0.285, 0.192]
    return drop, mask


@lru_cache(maxsize=1)
def stage(shape, logo):
    """A dark conference stage with two overhead beams and a projection."""
    x, y = screen(shape)
    rng = np.random.default_rng(401)
    blue = np.array([0.048, 0.306, 0.96], F)
    berry = np.array([0.58, 0.041, 0.235], F)
    back = np.full((*shape, 3), [0.002, 0.003, 0.016], F)
    back += (0.079 * np.exp(-(((x + 0.21) / 0.45) ** 2) - ((y - 0.17) / 0.34) ** 2))[..., None] * blue
    back += (0.081 * np.exp(-(((x - 0.42) / 0.3) ** 2) - ((y + 0.03) / 0.36) ** 2))[..., None] * berry
    # A soft pool on the back wall, and the tops of two banks of seats.
    for s in (-1, 1):
        cone = x - s * (0.46 - 0.27 * (0.50 - y))
        light = np.exp(-((cone / (0.045 + 0.14 * (0.5 - y))) ** 2) - ((y - 0.52) / 0.42) ** 2)
        back += (0.38 * light[..., None]) * (blue if s < 0 else berry)
        for i in range(5):
            u = s * (0.441 - i * 0.102)
            bokeh(back, rng, u, 0.446, 0.021, [0.34, 0.41, 0.85] if s < 0 else [0.79, 0.30, 0.35])
    for i in range(54):
        u, v = rng.uniform(-0.6, 0.6), rng.uniform(-0.54, -0.25)
        bokeh(back, rng, u, v, rng.uniform(0.009, 0.026), rng.uniform(0.02, 0.3) * blue)
    if logo:
        emblem, mask = drop(x, y)
        back += gaussian_filter(mask, 0.048 * shape[1])[..., None] * [0.138, 0.004, 0.012]
        back = back + mask[..., None] * (emblem - back)
    return gaussian_filter(back, (0.009 * shape[1], 0.009 * shape[1], 0))


def beads(c, g, sweat):
    """Three beads of sweat in the temple's local frame, with softbox reflections."""
    x, y, z = g["local"].transpose(2, 0, 1)
    for cx, cy, r in ((0.186, 0.184, 0.009), (0.213, 0.130, 0.013), (0.171, 0.160, 0.0037)):
        # Each drop forms where the temple meets the frame, then slides.
        cy += (1 - sweat) * 1.7 * r
        r *= 0.4 + 0.6 * sweat
        u, v = (x - cx) / r, (y - cy) / r
        u = u - 0.15 * v
        d = np.hypot(u * (1.0 + 0.31 * np.clip(v, 0, 3)), v * 0.54)
        inside = (g["mat"] == 0) & (z > 0.16)
        bead = sweat * sstep(1.09, 0.88, d) * inside
        shadow = np.exp(-((u + 0.39) ** 2 + (v + 0.69) ** 2 * 0.3)) * inside
        c *= 1.0 - 0.21 * sweat * shadow[..., None]
        edge = 0.45 * np.clip(d, 0, 1) ** 4
        reflected = 0.81 * np.exp(-(((u - 0.25) / 0.29) ** 2) - ((v - 0.53) / 0.45) ** 2)
        sparkle = 0.19 * np.exp(-(((u + 0.07) / 0.56) ** 2) - ((v + 1.28) / 0.42) ** 2)
        c += bead[..., None] * (
            (reflected + sparkle)[..., None] * [1.0, 1.12, 1.36] - (edge + 0.082)[..., None] * c
        )
    return c


def light(g, sweat=0.0, logo=False):
    mat = g["mat"]
    c = g["color"] * np.array([0.84, 0.87, 0.97], F)
    nx, ny, nz = g["normal"].transpose(2, 0, 1)
    # Opaque teeth, eyes and the mouth opening do not see the stage rim.
    occluded = (mat == 4) | (mat == 1)
    rim = np.clip(-0.95 * nx + 0.25 * ny - 0.28 * nz, 0, 1) ** 1.68
    rim *= 0.05 + 0.95 * visibility(g["depth"], -1, 0.2, 0.26)
    edge = gaussian_filter(rim, mat.shape[1] * 0.008)
    c += edge[..., None] * [0.052, 0.198, 0.588]
    side = np.maximum(-nx + 0.11 * ny, 0) ** 1.26
    c += side[..., None] * [0.011, 0.027, 0.053] * g["ao"][..., None]
    rim = np.clip(0.82 * nx + 0.31 * ny - 0.42 * nz, 0, 1) ** 1.58
    rim *= visibility(g["depth"], 1, 0.4, 0.25)
    c += gaussian_filter(rim, mat.shape[1] * 0.007)[..., None] * [0.49, 0.042, 0.089]
    c[occluded] = g["color"][occluded]
    if sweat:
        c = beads(c, g, sweat)
    backdrop = stage(mat.shape, logo)
    return np.where(g["hit"][..., None], c, backdrop)


@lru_cache(maxsize=16)
def lettering(message, weight, spacing):
    from ...typography.field import TextBlock, FACES

    return TextBlock(message, dict(FACES["sans"], weight=weight, track=spacing), max_lines=1)


def stencil(x, y, word, width, height, resolution, *, weight=1.18, spacing=1.94):
    """Antialias the projected lettering at its final physical width."""
    block = lettering(word, weight, spacing)
    left, bottom, right, top = block.ink
    w, h = right - left, top - bottom
    mask = np.zeros_like(x)
    bound = (np.abs(x) < 0.54 * width) & (np.abs(y) < 0.57 * height)
    if not bound.any():
        return mask
    u = (left + right) * 0.5 + w * x[bound] / width
    v = (top + bottom) * 0.5 - h * y[bound] / height
    distance = block.field(u, v)[0]
    feather = 0.64 * max(w / width, h / height) / resolution
    mask[bound] = sstep(feather, -feather, distance)
    return mask


def count(color, g, lights):
    """Apply the counting machine to the 3D materials before lens grading."""
    if not lights or not lights[0] or "hand" not in g:
        return
    n = g["depth"].shape[0]
    hand = g["hand"]
    # The probe centres come from
    # joint space so that the counter and the sculpt share one skeleton.
    for i, ((points, radii), energy) in enumerate(zip(gesture.skeleton(len(lights)), lights)):
        if not energy:
            continue
        thumb = i == len(lights) - 1
        # Place the light on the soft pad, one radius below the extreme tip.
        x, y, _ = points[-1]
        dx, dy = points[-2][0] - x, points[-2][1] - y
        pad = radii[-1] * (0.58 if thumb else 1.26) / np.hypot(dx, dy)
        x += dx * pad
        y += dy * pad
        extent = 0.065
        area = np.s_[
            max(0, int(n * (y - extent))) : int(n * (y + extent)),
            max(0, int(n * (x - extent))) : int(n * (x + extent)),
        ]
        rows, cols = np.nonzero(hand[area])
        ix = (rows + area[0].start, cols + area[1].start)
        u = (ix[1] + 0.5) / n - x
        v = (ix[0] + 0.5) / n - y
        nx, ny, nz = g["normal"][ix].T
        width = 0.0225 if i else 0.015
        number = stencil(u, v, str(i + 1), width, 0.036, n, weight=1.39)
        # Blue-white through five. The two bonuses trip an amber alarm.
        hue = np.array([0.19, 0.71, 1.36] if i < 5 else [1.53, 0.16, 0.008])
        halo = np.exp(-((u / 0.029) ** 2 + (v / 0.035) ** 2))
        incident = np.clip(nz - 0.11 * nx + 0.08 * ny, 0, 1)
        glow = energy * incident**0.45 * halo
        color[ix] += glow[:, None] * hue * 0.93
        color[ix] *= (1 - 0.993 * energy * number)[:, None]


def grade(g, rgb):
    size = g["size"]
    proof = model.grade(rgb, g["depth"], focus=4.205, expo=0.93, aperture=0.017, seed=g["seed"])
    frame = Image.fromarray(fibres.finish(proof, g))
    return frame.resize((size, size), Image.Resampling.LANCZOS)


def photograph(g, *, logo=False, sweat=False, numbered=0):
    """All optional stage effects operate on the same g-buffer."""
    rgb = light(g, sweat=float(sweat), logo=logo)
    if numbered:
        count(rgb, g, (1.0,) * numbered)
    return grade(g, rgb)
