"""Dry brush and broken colour over a toned ground.

Rasterize a stroke number rather than a flat colour. This lets us evaluate
the bristle grooves and the thickness of wet paint once per visible pixel.
All dimensions refer to an imaginary canvas 512 units wide.
"""

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, maximum_filter
from .field import F, sstep
from .optics import blur


def value(rgb):
    return rgb @ np.array([0.277, 0.604, 0.119], F)


BACKS = [
    # Deep base, reflected sky light, warm counterpoint.
    ([0.061, 0.119, 0.136], [0.151, 0.328, 0.269], [0.289, 0.172, 0.088]),
    ([0.069, 0.061, 0.089], [0.225, 0.177, 0.166], [0.079, 0.156, 0.233]),
    ([0.113, 0.079, 0.057], [0.396, 0.244, 0.103], [0.105, 0.148, 0.084]),
    ([0.081, 0.117, 0.162], [0.126, 0.251, 0.287], [0.279, 0.149, 0.074]),
    ([0.16, 0.111, 0.12], [0.402, 0.336, 0.24], [0.095, 0.208, 0.17]),
    ([0.062, 0.123, 0.120], [0.205, 0.244, 0.168], [0.13, 0.08, 0.06]),
]


def ground(g):
    """A large cool shadow mass and warm opaque lights."""
    mat = g["mat"]
    y, x = np.indices(mat.shape, dtype=F) / mat.shape[1]
    # Dark viridian, ochre, umber. The sweep rises into the key light.
    side = g["light_side"]
    # Select two pigments, one behind the lit cheek and another behind the shadow.
    ground, light, shade = BACKS[(g["seed"] * 7) % len(BACKS)]
    pools = np.exp(-(((x - 0.5 - 0.37 * side) / 0.45) ** 2) - ((y - 0.45) / 0.66) ** 2)
    warm = np.exp(-(((x - 0.5 + 0.43 * side) / 0.54) ** 2) - ((y - 0.08) / 0.53) ** 2)
    back = np.full((*mat.shape, 3), ground, F)
    back += pools[..., None] * light + warm[..., None] * shade
    c = np.maximum(0, g["color"]) * 0.90
    # Film curve with room for light paint over the warm grey of flesh.
    c = (c * (1.85 * c + 0.048) / (c * (2.42 * c + 0.575) + 0.146)) ** 0.495
    v = value(c)
    # Blues enter the half-tone while the skin is still quite light.
    c += np.clip(0.67 - v, 0, 0.6)[..., None] ** 1.31 * [0.082, 0.052, 0.124]
    c += (v**1.40)[..., None] * [0.10, 0.058, 0.002]
    skin = mat == 0
    direct = np.clip(g["light"] + 0.12, 0, 1)
    c[skin] += (direct[skin, None] - 0.45) * [0.181, 0.065, -0.037]
    c[skin] += (np.sin(np.pi * v[skin, None])) * [0.039, -0.023, -0.015]
    c[mat == 2] *= [0.98, 0.956, 0.94]
    # Group half-tones into broad opaque patches but leave highlights open.
    v = value(c)
    bands = np.array([0.082, 0.183, 0.30, 0.43, 0.552, 0.69, 0.816, 0.937], F)
    target = bands[np.searchsorted((bands[1:] + bands[:-1]) * 0.5, v)]
    c += 0.58 * (target - v)[..., None]
    return np.where(g["hit"][..., None], np.clip(c, 0, 1), back)


def sweep(g, base, sc):
    """Paint across planes and along the dominant edge of a brush-sized area."""
    mat = g["mat"]
    # The doubled angle is unchanged if a tangent reverses direction.
    nx, ny, _ = g["normal"].transpose(2, 0, 1)
    dx, dy = ny, nx
    fx, fy = dx * dx - dy * dy, 2 * dx * dy
    iy, ix = np.gradient(gaussian_filter(value(base), max(0.54, sc * 1.67)))
    weight = 1 / max(sc, 0.2)
    fx += 31**2 / weight**2 * (iy**2 - ix**2)
    fy -= 31**2 / weight**2 * 2 * ix * iy
    form = 0.5 * np.arctan2(gaussian_filter(fy, sc * 2.55), gaussian_filter(fx, sc * 2.55))
    if "comb" in g:
        hair = mat == 2
        # Broad strokes follow the skull where the hair turns out of view.
        gy, gx = np.gradient(blur(hair.astype(F), 3.7 * sc))
        rim = np.hypot(gx, gy) * sc > 0.047
        form[hair & ~rim] = g["comb"][hair & ~rim]
        form[hair & rim] = np.arctan2(-gx, gy)[hair & rim]
    y, x = np.indices(mat.shape, dtype=F) / mat.shape[1]
    backdrop = -0.328 + 0.654 * np.sin(x * 6.4 + y * 3.2) + 0.266 * np.sin(x * 11.3 - y * 7.3)
    return np.where(g["hit"], form, backdrop)


# Tufts splay out in the middle and lift sideways at the end.
TUFT = np.array(
    [
        (-0.96, -0.54),
        (-0.82, -0.82),
        (-0.28, -0.96),
        (0.54, -0.85),
        (0.93, -0.69),
        (0.84, -0.48),
        (1.02, -0.36),
        (0.95, -0.05),
        (1.06, 0.21),
        (0.94, 0.42),
        (0.99, 0.72),
        (0.44, 0.87),
        (-0.22, 0.99),
        (-0.86, 0.91),
        (-1, 0.68),
        (-0.90, 0.49),
        (-1.03, 0.13),
    ],
    F,
)


def coat(rng, canvas, paint, base, angles, mat, sc, mask, rim, *, length, width, density, scatter, opacity):
    """One brush size, with a fresh load of two related colours per stroke."""
    h, w = mat.shape
    # Jitter a regular distribution. This keeps tiny eyes as densely worked
    # as the hair while avoiding clumps of strokes in the middle of a cheek.
    count = round(density * 512 * 512 / (length * width))
    grid = int(np.ceil(np.sqrt(count)))
    idx = np.arange(grid**2)
    rng.shuffle(idx)
    cy = ((idx // grid + rng.random(idx.size)) * h / grid).astype(int)
    cx = ((idx % grid + rng.random(idx.size)) * w / grid).astype(int)
    keep = rng.random(idx.size) < mask[cy, cx]
    cy, cx = cy[keep], cx[keep]
    count = len(cx)
    if count == 0:
        return
    angle = angles[cy, cx] + rng.normal(0, 0.212, count)
    co, si = np.cos(angle).astype(F), np.sin(angle).astype(F)
    hair = mat[cy, cx] == 2
    at_edge = rim[cy, cx]
    length = np.maximum(
        1.0, length * sc * 0.5 * rng.uniform(0.64, 1.37, count) * (1 + hair * 0.30) * (1 - 0.41 * at_edge)
    ).astype(F)
    width = np.maximum(0.575, width * sc * 0.5 * rng.uniform(0.67, 1.36, count) * (1 - hair * 0.27)).astype(F)
    bend = rng.uniform(-0.34, 0.34, count).astype(F)
    u = TUFT[None, :, 0] + rng.normal(0, 0.057, (count, len(TUFT)))
    v = TUFT[None, :, 1] + rng.normal(0, 0.084, (count, len(TUFT)))
    v += bend[:, None] * (1 - u * u)
    px = (cx + 0.5)[:, None] + (co * length)[:, None] * u - (si * width)[:, None] * v
    py = (cy + 0.5)[:, None] + (si * length)[:, None] * u + (co * width)[:, None] * v
    stamps = Image.new("I", (w, h), 0)
    draw = ImageDraw.Draw(stamps)
    for k, polygon in enumerate(np.stack((px, py), axis=2).reshape(count, -1).tolist(), 1):
        draw.polygon(polygon, fill=k)
    stamps = np.asarray(stamps)
    y, x = np.nonzero(stamps)
    i = stamps[y, x] - 1
    # Brush-local bristles. A second hue occasionally peeks out at the dry end.
    sx, sy = (x - cx[i]).astype(F), (y - cy[i]).astype(F)
    along = (co[i] * sx + si[i] * sy) / length[i]
    across = (co[i] * sy - si[i] * sx) / width[i] - bend[i] * (1 - along**2)
    random = rng.uniform(0, 6.28, count).astype(F)
    groove = across * width[i] * 2.2 + random[i] + along * 0.92
    streak = 0.48 * np.sin(groove) + 0.29 * np.sin(groove * 0.63 + 2.17) + 0.23 * np.sin(groove * 1.32 - 0.71)
    tuft = 1.0 - np.minimum(1.0, abs(across))
    charge = 0.76 + 0.25 * tuft - 0.12 * along + 0.225 * streak
    alpha = np.clip(charge * opacity, 0.14, 0.98)
    # The centre is picked up at the actual surface. Tints are mixed along
    # a warm/cool axis and a much smaller rose/green axis.
    mix = rng.normal(0, scatter, (count, 3)).astype(F)
    col = base[cy, cx] + mix @ np.array([[1, 1, 1], [0.75, 0.084, -0.82], [0.28, -0.56, 0.26]], F)
    # Drag colour across nearby edges, but run out of paint before lifting
    # a new, disconnected ear, nose, or lock into the background.
    spill = mat[cy[i], cx[i]] != mat[y, x]
    distance = np.hypot(sx, sy)
    alpha[spill] *= sstep(sc * 8.3, sc * 1.3, distance[spill])
    ink = col[i] + (streak * 0.019 + along * 0.015)[:, None]
    canvas[y, x] += alpha[:, None] * (ink - canvas[y, x])
    paint[y, x] = paint[y, x] * (1 - alpha * 0.73) + alpha * (
        0.68 + 0.23 * tuft + 0.22 * streak - 0.12 * along
    )


def paint(g, seed):
    rng = np.random.default_rng(seed + 927)
    mat = g["mat"]
    h, w = mat.shape
    sc = w / 512
    base = ground(g)
    canvas = blur(base, 4.9 * sc)
    paint = np.zeros_like(mat, dtype=F)
    angles = sweep(g, base, sc)
    all_over = np.ones_like(mat, dtype=F)
    subject = g["hit"].astype(F)
    rim = np.abs(subject - blur(subject, 8 * sc)) * 2.0
    rim = np.maximum(rim, np.abs((mat == 2).astype(F) - blur((mat == 2).astype(F), 8 * sc)) * 2.0)
    rim = sstep(0.045, 0.87, rim)
    # Reserve the smallest brushes for the planes that describe the likeness.
    eye = mat == 1
    details = np.maximum.reduce([eye, mat == 4, mat == 5, g["features"], g["lip"], mat == 6])
    accents = maximum_filter(details, max(1, int(9 * sc)))
    detail = sstep(0.06, 0.56, blur(accents, 2.0 * sc))
    middle = np.where(mat == 0, 0.95, np.where(mat == 2, 0.68, 0.36))
    for length, width, density, scatter, opacity, mask in [
        (77, 31, 4.2, 0.032, 0.93, all_over),
        (42, 15, 3.3, 0.039, 0.97, 0.18 + 0.82 * subject),
        (23, 8, 3.5, 0.030, 0.96, subject * middle + 0.79 * rim),
        (12, 4, 3.2, 0.024, 0.93, subject * (0.38 * middle + 0.69 * detail + 0.32 * rim)),
        (5.8, 2.1, 3.4, 0.019, 1.0, detail),
    ]:
        coat(
            rng,
            canvas,
            paint,
            base,
            angles,
            mat,
            sc,
            mask,
            rim,
            length=length,
            width=width,
            density=density,
            scatter=scatter,
            opacity=opacity,
        )
    # Wet accents stay crisp at a corner of the eye or under the nostril.
    accent = np.maximum(0.53 * detail, 0.89 * details)
    canvas += accent[..., None] * (base - canvas)
    # Small ridges of paint catch the light from above left.
    gy, gx = np.gradient(gaussian_filter(paint, 0.58))
    tooth = 0.66 * rng.normal(0, 0.015, (h, w)) + 0.006 * np.sin(np.arange(w) * 2.09)
    canvas += ((0.185 * gx + 0.285 * gy) * (0.64 + 0.36 * subject) + tooth)[..., None] * (0.6 + 0.44 * canvas)
    return np.clip(canvas, 0, 1)
