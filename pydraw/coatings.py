"""Material operators on arbitrary coverage, pigment and relief fields.
No object names here. Coordinates are local to the subject, not the frame.
"""

import re
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates, distance_transform_edt
from .fields import fb, fibres, sat, mix, ramp

PALETTE = {
    "emerald": (0.05, 0.78, 0.43),
    "green": (0.33, 0.72, 0.14),
    "lime": (0.65, 0.9, 0.08),
    "golden": (1, 0.62, 0.05),
    "yellow": (1, 0.8, 0.06),
    "orange": (1, 0.36, 0.025),
    "red": (0.95, 0.035, 0.026),
    "blue": (0.08, 0.36, 0.98),
    "turquoise": (0.03, 0.91, 0.85),
    "violet": (0.47, 0.17, 0.9),
    "purple": (0.59, 0.12, 0.8),
    "pink": (1, 0.22, 0.48),
    "white": (0.97, 0.94, 0.88),
    "black": (0.08, 0.07, 0.11),
    "crimson": (0.81, 0.018, 0.12),
    "amber": (0.99, 0.42, 0.04),
    "magenta": (0.99, 0.025, 0.46),
    "teal": (0.03, 0.58, 0.55),
}


def color(words, default):
    return np.array(
        next((PALETTE[k] for k in words.split() if k in PALETTE), default), "f"
    )


def wet(words):
    return bool(
        re.search(r"\b(wet|dewy|dew|droplets?|raindrops?|rain-soaked)\b", words)
    ) and not re.search(r"\b(no|without) (dew|water|droplets|raindrops)", words)


FINISH = {
    "gold": "gold",
    "golden": "gold",
    "silver": "silver",
    "chrome": "silver",
    "copper": "copper",
    "scales": "scales",
    "scaled": "scales",
    "scaly": "scales",
    "iridescent": "opal",
    "opal": "opal",
    "pearlescent": "opal",
    "wood": "wood",
    "wooden": "wood",
    "velvet": "velvet",
    "fibrous": "fibres",
    "silk": "fibres",
    "silky": "fibres",
}


def finish(words):
    return next((FINISH[k] for k in words.split() if k in FINISH), "natural")


def material(x, y, rgb, height, mask, kind, seed, words, normal=None):
    rng = np.random.default_rng([seed % 2**32, 913])
    detail = fb(rng, x * 6, y * 6, 4)
    h = height.copy()
    if kind == "wood":
        grain = np.sin(65 * y + 9 * detail + 4 * np.sin(10 * x))
        grain2 = fb(rng, x * 5, y * 80, 4)
        rgb = mix(
            np.array([0.17, 0.048, 0.018], "f"),
            [0.93, 0.52, 0.23],
            sat(0.55 + 0.16 * grain + 0.15 * grain2 + 0.16 * detail),
        )
        h += 0.002 * (grain + grain2)
    if kind == "fibres":
        _, strands = fibres(rng, np.arctan2(y, x), np.hypot(x, y))
        rgb = rgb * (0.87 + strands * 0.1)[..., None]
        h += 0.0018 * strands
    if kind == "scales":
        # Overlapping rows of convex shields, warped along the relief.
        u = 11 * x + height * 1.8 + 0.15 * detail
        v = 15 * y + 0.9 * height + 0.14 * detail
        row = np.floor(v)
        d = np.zeros_like(u)
        for j in [0, 1]:
            dx = (u + (row - j) * 0.5 + 0.5) % 1 - 0.5
            dy = v - row + j - 0.24
            d = np.maximum(d, sat(1 - (dx / 0.51) ** 2 - (dy / 0.81) ** 2))
        h += 0.029 * d
        rgb = rgb * (0.22 + 0.85 * ramp(d * 3) + 0.16 * detail)[..., None]
    h = gaussian_filter(h, 0.56)
    dy, dx = np.gradient(h)
    strength = max(x.shape) * 0.48
    nx, ny = -dx * strength, -dy * strength
    if normal is not None:
        nx += normal[..., 0] * 0.85
        ny += normal[..., 1] * 0.85
    nz = 1 / np.sqrt(1 + nx * nx + ny * ny)
    nx *= nz
    ny *= nz
    sx = 1 if re.search(r"(?:light|lit) from (?:the )?right", words) else -1
    diffuse = sat(0.55 * sx * nx - 0.62 * ny + 0.55 * nz)
    highlight = sat(0.31 * sx * nx - 0.35 * ny + 0.883 * nz)
    edge = (1 - nz) ** 2
    if kind in ("gold", "silver", "copper"):
        tint = np.array(
            dict(
                gold=[1, 0.66, 0.21], silver=[0.85, 0.91, 0.99], copper=[1, 0.44, 0.22]
            )[kind],
            "f",
        )
        # Reflect a studio horizon and softboxes in the changing surface normal.
        rx = 2 * nx * nz * sx
        ry = 2 * ny * nz
        env = 0.15 + 0.58 * ramp((-ry + 0.1) * 5) + 0.32 * ramp((ry - 0.5) * 3)
        env += 1.08 * np.exp(-(((rx - 0.48) / 0.15) ** 4)) * ramp((0.3 - ry) * 3)
        env += 0.75 * np.exp(-(((ry + 0.61) / 0.12) ** 2)) + 0.42 * edge
        env *= 1 - 0.79 * np.exp(-(((rx + 0.65) / 0.22) ** 4))
        out = tint * env[..., None] + 0.58 * sat(env - 1)[..., None]
    else:
        if kind == "opal":
            waves = 8 * nz + detail * 0.8 + nx * 2
            rgb = 0.26 * rgb + 0.74 * (
                0.5 + 0.48 * np.cos(waves[..., None] + [0, 2.1, 4.2])
            )
        sheen = 0.12 if kind == "natural" else 0.41
        if kind == "velvet":
            sheen = 0.01
            rgb = rgb * (0.65 + edge * 1.8)[..., None]
        if wet(words):
            sheen += 0.45
        out = (
            rgb * (0.43 + 0.87 * diffuse)[..., None]
            + (sheen * highlight**42 + 0.19 * edge)[..., None]
        )
    return out * mask[..., None]


def dew(img, mask, seed, words):
    """Sample the underlying pigment through convex drops. Clip all effects to the host."""
    if not wet(words):
        return img
    rng = np.random.default_rng([seed % 2**32, 962])
    inside = distance_transform_edt(mask > 0.7)
    points = np.argwhere(inside > 1)
    if not len(points):
        return img
    span = np.sqrt(len(points))
    taken = np.zeros_like(inside, bool)
    dst = img.copy()
    light = 1 if "from the right" in words or "from right" in words else -1
    for j in range(290):
        r = span * (0.004 + 0.047 * (1 - j / 290) ** 7) * rng.uniform(0.48, 1.33)
        if r < 0.85:
            continue
        cy, cx = points[rng.integers(len(points))]
        if inside[cy, cx] < r * 1.14 or taken[cy, cx]:
            continue
        n = int(1.6 * r) + 2
        sl = np.s_[max(0, cy - n) : cy + n + 1, max(0, cx - n) : cx + n + 1]
        yy, xx = np.mgrid[max(0, cy - n) : cy + n + 1, max(0, cx - n) : cx + n + 1]
        yy, xx = (
            yy[: dst[sl].shape[0], : dst[sl].shape[1]],
            xx[: dst[sl].shape[0], : dst[sl].shape[1]],
        )
        y, x = (yy - cy) / r, (xx - cx) / r
        q = x * x + y * y
        taken[sl] |= q < 2.1
        z = np.sqrt(sat(1 - q))
        co = [cy + r * y * (0.59 + 0.24 * z), cx + r * x * (0.59 + 0.24 * z)]
        lens = np.stack(
            [
                map_coordinates(c, co, order=1, mode="nearest")
                for c in np.moveaxis(img, -1, 0)
            ],
            -1,
        )
        shadow = np.exp(-3 * ((x + light * 0.23) ** 2 + (y - 0.43) ** 2))
        base = dst[sl] * (1 - 0.68 * shadow[..., None])
        lens *= (0.42 + 0.5 * z + 0.39 * y)[..., None]
        catch = np.exp(-48 * ((x - light * 0.31) ** 2 + (y + 0.44) ** 2))
        shine = 0.78 * np.exp(-21 * ((x + light * 0.22) ** 2 + (y - 0.63) ** 2))
        lens += ((1 - z) ** 3 * 0.32 + catch * 1.5 + shine)[..., None]
        dst[sl] = mix(base, lens, ramp((1 - q) * r * 0.63 + 0.5))
    return mix(img, dst, mask)
