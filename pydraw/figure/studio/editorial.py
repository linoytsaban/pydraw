"""Press lighting, and a tiny python in a droplet."""

import numpy as np
from scipy.ndimage import gaussian_filter
from . import droplet
from .cinema import screen, visibility
from .field import F, sstep

# Off-centre composition. Keep the bulb a little smaller than the palm.
BULB_X, BULB_Y, RADIUS = 0.226, 0.377, 0.129


def press(g):
    """A deep blue paper sweep and a striplight against the dark sweater."""
    x, y = screen(g["mat"].shape)
    back = np.full((*x.shape, 3), [0.0021, 0.003, 0.0068], F)
    back += np.exp(-(((x - 0.204) / 0.348) ** 2) - ((y - 0.028) / 0.466) ** 2)[..., None] * [
        0.018,
        0.044,
        0.094,
    ]
    back += np.exp(-(((x + 0.329) / 0.226) ** 2) - ((y + 0.193) / 0.364) ** 2)[..., None] * [
        0.082,
        0.058,
        0.047,
    ]
    if "paper" in g:
        from .photography import sweep

        back = sweep(x.shape, g["light_side"], g["seed"], g["paper"])
    nx, ny, nz = g["normal"].transpose(2, 0, 1)
    c = g["color"] * np.array([0.855, 0.836, 0.851], F)
    shade = np.clip(nx + 0.26 * ny - 0.31 * nz, 0, 1) ** 1.55
    shade *= visibility(g["depth"], 1, 0.22, 0.18)
    hair = g["mat"] == 2
    over = np.clip(ny - 0.23 * nx - 0.42 * nz, 0, 1) ** 1.65
    if g.get("curls", False):
        # In tightly curved hair a broad striplight stretches along a
        # lock. A highlight on every local peak would obscure the fibres.
        from .optics import blur

        attitude = np.clip((x + 0.32) * 0.81 + 0.34, 0, 1)
        fibres = g.get("fibres", np.zeros_like(ny))
        gloss = np.clip(0.58 + 0.42 * fibres + 0.079 * fibres**2, 0.14, 2.1)
        coat = 0.32 * blur(over * hair, x.shape[0] * 0.026) * (0.83 + 0.17 * over)
        coat *= gloss * (0.57 + attitude * 0.46)
        edge = gaussian_filter(shade, x.shape[0] * 0.0068)
        edge[hair] *= (0.24 + 0.28 * attitude[hair]) * gloss[hair]
    else:
        edge = gaussian_filter(shade, x.shape[0] * 0.0068)
        coat = gaussian_filter(over * hair, x.shape[0] * 0.007)
    c += edge[..., None] * [0.087, 0.112, 0.159]
    c += coat[..., None] * [0.307, 0.251, 0.157]
    c[g["mat"] == 1] = g["color"][g["mat"] == 1]
    return np.where(g["hit"][..., None], c, back)


def one_drop(c, g):
    """Light the palm from the ruby, catch a glint in the lens of each eye."""
    x, y = screen(g["mat"].shape)
    x = x + 0.5 - BULB_X
    y = 0.5 - y - BULB_Y
    d = np.hypot(x, y)
    hand = g["hand"]
    nx, ny, nz = g["normal"].transpose(2, 0, 1)
    pool = np.clip((ny * y - nx * x + 0.011 * nz) / (d + 0.021), 0, 1)
    glow = np.exp(-((d / 0.29) ** 2))
    shine = np.where(hand, 1.74 * g["ao"], 0.274) * (0.042 + pool) * glow
    # Project the emitter into the polished cornea. Preserve the dark pupil.
    eyes = g["mat"] == 1
    shine[eyes] = 0
    u, v, z = g["local"][eyes].T
    glint = np.exp(-(((np.abs(u) - 0.121 + np.sign(u) * 0.019) / 0.0052) ** 2) - ((v - 0.044) / 0.0041) ** 2)
    c[eyes] += glint[:, None] * [0.635, 0.019, 0.009]
    c *= np.where(hand, 0.871, 1.0)[..., None]
    cuff = hand & (g["mat"] == 3)
    up = sstep(0.945, 0.813, y + BULB_Y)
    c[cuff] += np.exp(-(((x[cuff] - 0.146) / 0.056) ** 2))[:, None] * up[cuff, None] * [0.008, 0.011, 0.016]
    light = np.where(
        g["hit"], shine, 0.058 * glow + 0.21 * np.exp(-((x / 0.134) ** 2) - ((y + 0.091) / 0.172) ** 2)
    )
    c += light[..., None] * [1.0, 0.034, 0.008]
    # Only shade the small image tile occupied by the droplet.
    n = x.shape[0]
    tile = np.s_[
        int(n * (BULB_Y - 2.21 * RADIUS)) : int(n * (BULB_Y + 1.11 * RADIUS)),
        int(n * (BULB_X - 1.13 * RADIUS)) : int(n * (BULB_X + 1.13 * RADIUS)),
    ]
    u, v = x[tile] / RADIUS, -y[tile] / RADIUS
    red, mask = droplet.draw(u, v)
    # Match all media to the same curved red surface. The snake remains
    # legible in ink through the material's local luminance edges.
    _, nx, ny, nz = droplet.ruby(u, v)
    brightness = red @ np.array([0.26, 0.67, 0.07], F)
    gy, gx = np.gradient(brightness)
    g["hit"][tile][mask] = True
    g["mat"][tile][mask] = 6
    g["normal"][tile][mask] = np.stack([nx[mask], ny[mask], nz[mask]], axis=1)
    g["albedo"][tile][mask] = red[mask]
    g["light"][tile][mask] = np.clip(1.36 * brightness[mask] - 0.32, -1, 1)
    g["features"][tile][mask] = np.clip(np.hypot(gx, gy)[mask] * n * 0.012, 0, 1)
    c[tile][mask] = red[mask]
    g["depth"][tile][mask] = 4.11 - 0.060 * nz[mask]
    return c
