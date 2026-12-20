"""Night street and garden, drawn in linear light from one Studio camera pass.

An amber key illuminates the near plane. A blue shop window and a red sign
add grazing light. Every distant lamp is a synthetic defocused aperture.
"""

import numpy as np
from scipy.ndimage import gaussian_filter

from .field import F, sstep
from .model import grade

SIGN = np.array([1.00, 0.045, 0.126], F)
SHOP = np.array([0.023, 0.65, 1.0], F)
LAMP = np.array([1.0, 0.46, 0.118], F)


def screen(shape):
    y, x = np.indices(shape, dtype=F)
    return (x + 0.5) / shape[1] - 0.5, 0.5 - (y + 0.5) / shape[0]


def bokeh(image, rng, px, py, radius, light):
    """Slightly cat-eyed pupil towards the frame edges, soft lens ring."""
    h, w = image.shape[:2]
    x, y = w * (px + 0.5), h * (0.5 - py)
    r = radius * w
    left, right = max(0, int(x - 1.3 * r)), min(w, int(x + 1.3 * r) + 1)
    top, bottom = max(0, int(y - 1.3 * r)), min(h, int(y + 1.3 * r) + 1)
    if right <= left or bottom <= top:
        return
    u = (np.arange(left, right, dtype=F) + 0.5 - x) / r
    v = (np.arange(top, bottom, dtype=F)[:, None] + 0.5 - y) / r
    d = np.sqrt(u * u + v * v + 0.92 * (px * u - py * v) ** 2)
    iris = sstep(1.08, 0.84, d)
    ring = np.exp(-(((d - 0.86) / 0.084) ** 2))
    image[top:bottom, left:right] += (iris + rng.uniform(0.19, 0.52) * ring)[..., None] * light


def street(shape, side, rng):
    """Layers of obscured windows, vertical signs, traffic and lens blur."""
    x, y = screen(shape)
    x *= side

    def glow(cx, cy, a, b):
        return np.exp(-(((x - cx) / a) ** 2) - ((y - cy) / b) ** 2)[..., None]

    city = np.full((*shape, 3), [0.0024, 0.004, 0.012], F)
    city += glow(-0.38, 0.17, 0.20, 0.43) * SHOP * 0.137
    city += glow(0.40, -0.04, 0.21, 0.38) * SIGN * 0.119
    city += glow(0.22, 0.41, 0.13, 0.21) * LAMP * 0.037
    # Vertical structural breaks in the glow. Shops sit under the windows.
    for _ in range(19):
        cx = rng.uniform(-0.56, 0.56)
        width = rng.uniform(0.015, 0.055)
        height = rng.uniform(0.1, 0.59)
        city *= 1 - rng.uniform(0.18, 0.66) * glow(cx, height - 0.04, width, 0.43)
    for direction, tint in ((1.0, SIGN), (-1.0, SHOP)):
        cx = direction * rng.uniform(0.31, 0.47)
        city += glow(cx, 0.25, 0.048, 0.31) * tint * 0.36
        for i in range(2):
            strip = cx + i * direction * 0.031
            city += glow(strip, 0.38, 0.012, 0.31) * tint * 0.62
        # The repeated lamps recede towards a common horizon.
        line_y = rng.uniform(-0.43, -0.09)
        line_v = rng.uniform(-0.042, 0.044)
        for j in range(rng.integers(3, 7)):
            px = direction * (0.50 - j * rng.uniform(0.04, 0.060))
            py = line_y + line_v * j
            bokeh(city, rng, side * px, py, 0.034 - j * 0.004, tint * rng.uniform(0.16, 1.0))
    for layer in range(3):
        for _ in range((38, 28, 14)[layer]):
            u = rng.uniform(-0.54, 0.54)
            v = rng.uniform(-0.52, 0.4)
            light = rng.choice(
                [SIGN if u > 0 else SHOP, LAMP, [0.25, 0.56, 1.0], [1.0, 0.84, 0.59]],
                p=[0.56, 0.26, 0.10, 0.08],
            )
            radius = (0.011, 0.028, 0.048)[layer] * rng.uniform(0.59, 1.35)
            energy = (0.34, 0.63, 0.47)[layer] * rng.uniform(0.07, 1.58)
            bokeh(city, rng, side * u, v, radius, light * energy)
    return gaussian_filter(city, (0.0036 * shape[1], 0.0036 * shape[1], 0)) * 0.52


def rain(shape, rng, count):
    """Defocused rain in a slanted sheet between the sitter and the shop."""
    h, w = shape
    layer = np.zeros(shape, F)
    x = rng.uniform(-0.03, 1.07, count)
    y = rng.uniform(-0.18, 1.0, count)
    reach = rng.uniform(0.009, 0.138, count)
    drift = rng.normal(0.32, 0.018, count)
    weight = rng.uniform(0.08, 0.83, count) * np.minimum(1, w / 320)
    n = max(18, round(w * 0.147))
    t = np.linspace(0, 1, n, dtype=F)[:, None]
    row = ((y + t * reach) * h).astype(int)
    col = ((x - t * reach * drift) * w).astype(int)
    ok = (col >= 0) & (col < w) & (row >= 0) & (row < h)
    shine = weight * np.sin(np.pi * t) * (reach * h / n)
    np.add.at(layer, (row[ok], col[ok]), shine[ok])
    return gaussian_filter(layer, max(0.46, w / 620))


def visibility(depth, direction, vertical, slope):
    """Approximate lateral occlusion by stepping along the projected light ray."""
    h, w = depth.shape
    y, x = np.indices((h, w))
    attenuation = np.ones_like(depth)
    prev = 0
    for step in (0.005, 0.012, 0.021, 0.037, 0.064, 0.118, 0.216, 0.340):
        off = max(1, round(step * w))
        if off == prev:
            continue
        prev = off
        u = np.clip(x + direction * off, 0, w - 1)
        v = np.clip(y - round(off * vertical), 0, h - 1)
        gap = depth[v, u] - depth - slope * step
        visibility = sstep(-0.006 - 0.30 * step, -0.002 + 0.10 * step, gap)
        attenuation = np.minimum(attenuation, visibility)
    return gaussian_filter(attenuation, w * 0.003)


def neon(g, side, seed, raining=False):
    """Relight the face, including separate transmission through loose hair."""
    side = int(side)
    rng = np.random.default_rng(seed + 493)
    depth, mat = g["depth"], g["mat"]
    x, y = screen(mat.shape)
    nx, ny, nz = g["normal"].transpose(2, 0, 1)
    nx = nx * side
    hair = mat == 2
    skin = mat == 0
    eye = mat == 1
    base = g["color"]
    alb = g["albedo"]
    key = np.clip(g["light"], 0, 1)
    # Retain the shape of the key on the face and its contact shadows.
    soft_key = gaussian_filter(key, mat.shape[1] * 0.007)
    c = base * (
        np.array([0.137, 0.091, 0.159], F) + (0.235 + 0.61 * soft_key)[..., None] * [1.0, 0.627, 0.451]
    )
    c += base * (0.18 * g["shadow"])[..., None] * [0.64, 0.098, 0.09]
    # Blue shop light wraps the unlit cheek. Higher frequencies in the
    # oily skin specular keep it distinct from the diffuse component.
    blue = np.clip(-0.956 * nx + 0.125 * ny + 0.206 * nz, 0, 1)
    visible = visibility(depth, -side, 0.128, -0.32)
    fill = blue**1.45 * (0.25 + 0.75 * visible) * g["ao"]
    fill = gaussian_filter(fill, mat.shape[1] * 0.006)
    c += (alb + 0.008) * SHOP * (fill * 1.18)[..., None]
    gloss = np.clip(-0.611 * nx + 0.113 * ny + 0.777 * nz, 0, 1)
    spec = (gloss**61 * 0.084 + gloss**12 * 0.018) * visible * skin
    c += spec[..., None] * SHOP
    # Light grazes the silhouette. Roots and ends have a hair-coloured
    # sheen even when individual fibres are almost black.
    strand = g.get("fibres", np.zeros_like(mat))
    for direction, tint, power in ((-1, SHOP, 0.88), (1, SIGN, 1.06)):
        edge = np.clip(0.932 * direction * nx + 0.21 * ny - 0.245 * nz, 0, 1)
        vis = visibility(depth, side * direction, 0.21, 0.34)
        rim = edge**1.73 * (0.051 + 0.949 * vis)
        locks = gaussian_filter(rim, 0.009 * mat.shape[1])
        contour = gaussian_filter(rim * (0.11 + 0.67 * (1.0 - nz) ** 2), 0.003 * mat.shape[1])
        rim = np.where(hair, locks * (0.27 + 0.072 * strand), contour)
        rim[eye | (mat == 4)] = 0.0
        c += tint * (rim * power)[..., None]
    c[eye] = base[eye] * np.array([0.86, 0.76, 0.70], F)
    c[eye] += g["spec"][eye, None] * np.array([0.31, 0.42, 0.64], F)
    c[eye] += (fill[eye] * 0.39)[:, None] * alb[eye] * SHOP
    city = street(mat.shape, side, rng)
    if raining:
        drops = rain(mat.shape, rng, 590)
        city += drops[..., None] * (city * 0.36 + np.array([0.036, 0.096, 0.118], F))
    c = np.where(g["hit"][..., None], c, city)
    if raining:
        near = rain(mat.shape, rng, 66)
        c += near[..., None] * (0.063 + 0.39 * sstep(0.24, 0.46, np.abs(x)))[..., None] * [0.19, 0.44, 0.63]
    return grade(np.maximum(c, 0).astype(F), depth, focus=4.245, aperture=0.027, expo=1.0, seed=seed)


def golden(g, side, seed, cam_y, fov):
    """Low sun filtered through a branch in front of a defocused garden."""
    from .field import vnoise

    # Project the leaves onto a plane perpendicular to the optical axis.
    # A shadow bends over the nose and travels further across the backdrop.
    rng = np.random.default_rng(seed + 2705)
    mat = g["mat"]
    depth = g["depth"]
    x, y = screen(mat.shape)
    side = int(side)
    z = depth / np.sqrt(1 + (2 * fov) ** 2 * (x * x + y * y))
    sx = 2 * fov * x * z + (z - 4.25) * side * 0.93
    sy = cam_y + 2 * fov * y * z + (z - 4.25) * 0.68
    phase = seed % 193
    a, b = (sx - 0.47 * sy) * 6.9, (sy + 0.21 * sx) * 8.4
    clusters = vnoise(a * 0.48, b * 0.53, phase + 11)
    twigs = vnoise(a, b, phase + 12)
    foliage = 0.38 * clusters + 0.42 * twigs + 0.20 * vnoise(2.3 * a, 1.74 * b, phase)
    shade = sstep(0.424, 0.559, foliage)
    # A clearing near eye height, partial dapple across cheek and shoulder.
    shade *= 1 - 0.81 * np.exp(-(((sy - 0.073 - 0.160 * side * sx) / 0.111) ** 2) - (sx / 0.52) ** 4)
    transmittance = 1 - gaussian_filter(shade, 0.006 * mat.shape[1])
    transmittance = np.clip(transmittance, 0, 1)[..., None]
    nx, ny, nz = g["normal"].transpose(2, 0, 1)
    base = g["color"]
    sun = np.array([1.41, 0.935, 0.514], F) * base
    sky = np.array([0.225, 0.31, 0.427], F) * base
    fill = (0.24 + 0.13 * ny - 0.08 * nx * side) * g["ao"]
    sky += g["albedo"] * fill[..., None] * [0.32, 0.48, 0.68]
    c = sky + transmittance * (sun - sky * 0.50)
    edge = np.clip(-0.815 * nx * side + 0.38 * ny - 0.42 * nz, 0, 1)
    # Sunlight scatters forward in fine loose hair.
    vis = visibility(depth, -side, 0.317, 0.48)
    halo = edge * (0.06 + 0.94 * vis)
    halo = gaussian_filter(halo, 0.008 * mat.shape[1])
    fibres = g.get("fibres", np.zeros_like(nx))
    halo *= np.where(mat == 2, 0.76 + 0.21 * fibres, 0.39) * (1 - nz * 0.53)
    c += halo[..., None] * np.array([1.0, 0.51, 0.157], F)
    # Small rich highlights survive the shadow of the leaves.
    eyes = mat == 1
    c[eyes] += base[eyes] * [0.101, 0.137, 0.176]
    # A distant canopy is a hierarchy of green and ochre leaf masses
    # mixed with uneven, circular holes through to the evening sky.
    tone = 0.55 * vnoise(4 * x, 4 * y, phase) + 0.45 * vnoise(11 * x, 9 * y, phase + 1)
    bg = np.array([0.011, 0.027, 0.025], F) + tone[..., None] ** 2 * [0.071, 0.103, 0.031]
    glow = np.exp(-(((x * side + 0.42) / 0.33) ** 2) - ((y - 0.305) / 0.43) ** 2)
    bg += glow[..., None] * [0.46, 0.23, 0.062]
    for i in range(116):
        radius = rng.uniform(0.009, 0.065)
        u, v = rng.uniform(-0.56, 0.56), rng.uniform(-0.46, 0.59)
        intensity = rng.uniform(0.028, 0.35) * (0.2 + 0.9 * (v + 0.5) ** 2)
        if i % 6 == 0:
            intensity *= 3.3
        tint = rng.choice([[0.82, 0.41, 0.114], [0.61, 0.79, 0.289], [1.0, 0.71, 0.37]])
        bokeh(bg, rng, u, v, radius, intensity * tint)
    bg = gaussian_filter(bg, (0.006 * mat.shape[1], 0.006 * mat.shape[1], 0))
    light = np.where(g["hit"][..., None], c, bg)
    flare = np.exp(-(((x * side + 0.52) / 0.219) ** 2) - ((y - 0.395) / 0.328) ** 2)
    light += flare[..., None] * np.array([0.159, 0.067, 0.014], F)
    return grade(light.astype(F), depth, focus=4.255, aperture=0.049, expo=0.81, seed=seed)
