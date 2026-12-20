"""Light through a moving sea surface, translucent bells, spiral arms and a reef."""

import numpy as np
from scipy.spatial import cKDTree

from .drawing import F, blur, mix, ramp, rgb, sstep, tint
from .landscape import Pen
from ..figure.studio.cinema import bokeh


def sea(st):
    x, y = st.x, st.y
    night = st.has(r"deep|night|abyss|midnight|dark")
    zenith, bottom = ("05406a", "010720") if night else ("0c989f", "06172e")
    col = ramp(y, [(0, zenith), (0.62, "031f43" if night else "053b56"), (1, bottom)])
    # A one-dimensional caustic pattern fans out from the surface.
    rng = st.rng(231)
    cx = 0.5 + st.side * 0.238
    a = np.arctan2((x - cx), y + 0.351)
    pattern = 0
    for f in (28, 59, 123, 231):
        pattern += np.interp(a, np.linspace(-1.7, 1.7, f), rng.random(f)).astype(F) * np.sqrt(18 / f)
    haze = np.exp(-((x - cx - 0.13 * y) ** 2 * 2.2 + y * 2.71))
    col += (sstep(0.32, 1.57, pattern) * haze)[..., None] * rgb("8bf9fa") * (0.4 if night else 0.83)
    ripples = st.noise(232, 19, 163, 4)
    col += (sstep(0.088, 0.0, y) * sstep(-0.2, 1.29, ripples))[..., None] * rgb("a9f7ff") * 0.27
    col += st.noise(233, 7, 5, 4)[..., None] * rgb("08201a") * 0.36
    for i in range(196):
        u, v = rng.uniform(-0.51, 0.51, 2)
        bokeh(col, rng, u, v, rng.uniform(0.004, 0.034), rgb("5ff5ff") * rng.uniform() ** 2 * 0.125)
    return blur(col, 0.0018 * st.n)


def reef(st, img, near=False):
    """Coral branches fork and thicken towards the base."""
    rng = st.rng(235 if near else 234)
    pen = Pen(img)

    def sprout(x, y, r, angle, depth, color):
        endx = x + r * np.sin(angle)
        endy = y - r * np.cos(angle)
        middle = (0.5 * (x + endx) + rng.normal() * 0.09 * r, 0.5 * (y + endy))
        w = r * 0.16
        pen.line([(x, y), middle, (endx, endy)], color, w)
        pen.oval(endx, endy, w * 0.58, w * 0.64, color)
        if depth:
            for side in (-1, 1):
                sprout(
                    endx,
                    endy,
                    r * rng.uniform(0.63, 0.916),
                    angle * 0.83 + side * rng.uniform(0.15, 0.803),
                    depth - 1,
                    color * 1.077,
                )

    for _ in range(18 if near else 25):
        x = rng.uniform()
        height = rng.uniform(0.029, 0.068) if near else rng.uniform(0.039, 0.099)
        if near and abs(x - 0.5) < 0.27:
            height *= 0.34
        c = rgb(rng.choice(["942435", "bf5629", "66366c", "06664c"])) if near else rgb("04334b")
        sprout(x, 1.026, height, rng.uniform(-0.64, 0.64), 6, c)
    if near:
        for side in (0, 1):
            for k in range(37):
                u = rng.uniform(0.0, 0.31)
                x = u if side == 0 else 1 - u
                y = rng.uniform(0.896, 1.05) + 0.18 * u
                radius = rng.uniform(0.007, 0.039)
                c = rgb(rng.choice(["a63342", "183076", "e86332", "5568a9"])) * rng.uniform(0.36, 0.93)
                edge = c + rgb("854749")
                pen.poly(
                    [(x - radius, y), (x - radius * 0.78, 1.1), (x + radius * 0.9, 1.1), (x + radius, y)], c
                )
                pen.oval(x, y, radius, 0.48 * radius, edge)
                pen.oval(x, y, radius * 0.677, 0.32 * radius, c * 0.34)
    layer = pen.array()
    if near:
        return mix(layer, blur(layer, 0.0034 * st.n), sstep(0.69, 1.0, st.y))
    return blur(layer, 0.004 * st.n)


def jelly(st, img, item, cx, cy, w, angle, rng):
    """Loosely connected oral folds and long, thin marginal tentacles."""
    color = tint(item.get("color") if item.get("color_explicit") else None, "56eeff")
    if st.has("violet|purple|magenta|pink") and not item.get("color_explicit"):
        color = rgb("ee58e3")
    white = mix(color, rgb("ffffff"), 0.74)
    ca, sa = np.cos(angle), np.sin(angle)

    def project(u, v):
        return cx + w * (u * ca + v * sa), cy + w * (v * ca - u * sa)

    x = ((st.x - cx) * ca - (st.y - cy) * sa) / w
    y = ((st.y - cy) * ca + (st.x - cx) * sa) / w
    h, w0 = st.shape
    emission = np.zeros(st.shape, F)
    # Hundreds of drifting filaments are splatted into an additive exposure.
    t = np.linspace(0, 1, max(100, round(h * w * 2.32)), dtype=F)[:, None]
    count = 123
    initial = rng.uniform(-0.452, 0.452, count)
    loose = rng.uniform(0.205, 1.15, count)
    long = initial * 0.81
    phase = rng.uniform(-3.1, 3.1, count)
    v = loose * t + 0.03
    u = initial - long * 0.38 * v + 0.038 * np.sin(11 * v + phase) * v + 0.069 * np.sin(8 * v) + 0.13 * v * v
    u += 0.011 * np.sin(47 * v + phase) * v
    px, py = project(u, v)
    i, j = np.rint(py * h).astype(int), np.rint(px * w0).astype(int)
    ok = (i >= 0) & (j >= 0) & (i < h) & (j < w0)
    weight = rng.uniform(0.018, 0.37, count) * (1 - t) ** 0.66
    np.add.at(emission, (i[ok], j[ok]), weight[ok])
    # Folded, ruffled curtains under the bell.
    for k in range(4):
        t = np.linspace(0, 1, round(st.n * 1.5))[:, None]
        b = np.linspace(-1, 1, max(10, round(st.n * w * 0.097)))
        v = t * rng.uniform(0.493, 0.831)
        u = (k - 1.5) * 0.079 + 0.064 * np.sin(v * 9 + k * 0.94) + 0.17 * v * v + (0.043 + 0.042 * t) * b
        wave = v * 102 + 4 * np.sin(v * 29 + k * 1.86) + k * 0.39
        v = v + 0.012 * b * np.cos(wave)
        u = u + (0.023 * np.sin(wave) + 0.021 * np.sin(1.58 * wave)) * b * b
        px, py = project(u, v)
        i, j = np.rint(py * h).astype(int), np.rint(px * w0).astype(int)
        ok = (i >= 0) & (j >= 0) & (i < h) & (j < w0)
        weight = (0.16 + 0.25 * b * b) * (1 - t**1.74)
        np.add.at(emission, (i[ok], j[ok]), weight[ok])
    emission = blur(emission, max(0.48, w * st.n * 0.0015))
    img += np.minimum(emission, 1.0)[..., None] * (color * 0.477 + white * 0.083)
    r = np.hypot(x / 0.5, (y + 0.018) / 0.419)
    brim = 0.071 * np.sqrt(np.maximum(0, 1 - (x / 0.51) ** 2)) + 0.016 * np.sin(91 * x)
    dome = sstep(1.014, 0.987, r) * sstep(brim + 0.01, brim - 0.005, y)
    theta = np.arcsin(
        np.clip(x / np.maximum(0.126, np.sqrt(np.maximum(0, 1 - (y / 0.42) ** 2)) * 0.506), -1, 1)
    )
    rib = (0.51 + 0.49 * np.cos(16 * theta + 2.8 * y)) ** 9
    skin = st.noise(242, 123, 121, 2)
    rim = np.exp(-(((r - 0.967) * 23) ** 2))
    hem = np.exp(-(((y - brim + 0.014) * 71) ** 2))
    lighting = 0.48 + 0.31 * st.side * x - 0.46 * y + 0.23 * rib + 0.046 * skin
    internal = np.exp(-(((y + 0.224) / 0.118) ** 2) - ((x - 0.069 * np.sin(12 * y)) / 0.261) ** 2)
    ring = np.hypot(x, y * 1.45 + 0.217)
    rose = np.exp(-(((ring - 0.139 - 0.044 * np.sin(4 * np.arctan2(x, y * 1.45 + 0.217))) / 0.034) ** 2))
    glass = img * 0.31 + color * (lighting * (0.48 + 0.36 * r))[..., None]
    glass += (0.53 * rim + 0.49 * hem + 0.23 * internal + 0.33 * rose)[..., None] * white
    glass += (sstep(1.04, 1.82, skin) * (0.48 + rim))[..., None] * white
    img = mix(img, glass, dome)
    glow = np.clip(0.54 * dome + emission, 0, 1)
    return img + blur(glow, st.n * w * 0.085)[..., None] * color * 0.334


def render(st):
    img = sea(st)
    coral = st.has("coral|reef|corals")
    if coral:
        img = reef(st, img)
    bells = [o for o in st.items("jellyfish") for _ in range(o["count"])]
    octo = st.items("octopus")
    rng = st.rng(241)
    st.notes.update(octopus=int(bool(octo)), jellyfish=len(bells), reef=coral)
    n = len(bells)
    layout = (
        [(0.446, 0.386, 0.537, -0.187)]
        if n == 1
        else [(0.732, 0.521, 0.364, 0.289), (0.349, 0.289, 0.441, -0.294)]
    )
    if n >= 3:
        layout = [
            (0.419, 0.362, 0.45, -0.27),
            (0.782, 0.237, 0.279, 0.215),
            (0.19, 0.674, 0.227, 0.252),
            (0.739, 0.665, 0.239, -0.117),
            (0.122, 0.178, 0.125, -0.4),
        ]
    if octo:
        layout = [(0.821, 0.134, 0.172, -0.234), (0.138, 0.143, 0.141, 0.26)]
    for entry, placement in reversed(list(zip(bells, layout))):
        img = jelly(st, img, entry, *placement, rng)
    if octo:
        img = octopus(st, img, octo[0])
    if coral:
        img = reef(st, img, True)
    dust = np.zeros(st.shape, F)
    i, j = rng.integers(st.n, size=(2, 1300))
    dust[i, j] = rng.uniform(0, 0.9, len(i)) ** 2
    img += blur(dust, max(0.42, st.n * 0.0011))[..., None]
    img += (blur(np.maximum(0, img - 0.7), st.n * 0.021)) * 0.67
    return img * (1 - 0.67 * ((st.x - 0.5) ** 2 + (st.y - 0.48) ** 2))[..., None]


def curl(rng, side, arm):
    """Join each arm to a tapering spiral with matching tangents."""
    radial, down, reach, angle, spin = [
        (0.354, 0.395, 0.094, np.pi, 1),
        (0.374, 0.637, 0.088, np.pi * 0.5, -1),
        (0.202, 0.794, 0.083, 0.15, 1),
        (0.094, 0.768, 0.054, np.pi, -1),
    ][arm]
    c = np.array([0.5 + side * (radial + rng.uniform(-0.013, 0.019)), down + rng.uniform(-0.063, 0.048)])
    a = angle + rng.uniform(-0.48, 0.48) * (0.27 if arm == 3 else 1)
    progress = np.linspace(0, 1, 130)
    v = a + spin * progress * rng.uniform(4.77, 7.11)
    radius = reach * (1 - 0.844 * progress)
    tail = c + np.column_stack((side * np.cos(v), np.sin(v))) * radius[:, None]
    p0 = np.array([0.5 + side * (0.087 - 0.028 * arm), 0.435 + 0.024 * arm])
    p1 = p0 + [side * (0.14 - 0.031 * arm), 0.131]
    p2 = tail[0] + [side * spin * np.sin(a) * 0.133, -spin * np.cos(a) * 0.133]
    if arm == 3:
        p0 = np.array([0.5 + 0.043 * side, 0.474])
        p1 = p0 + [0.002 * side, 0.125]
    t = np.linspace(0, 1, 132)[:, None]
    arch = (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t * t * p2 + t**3 * tail[0]
    return np.vstack((arch[:-1], tail)).astype(F)


def arm(st, img, points, base, side, index, skin):
    """Shade circular sections about the centerline. Suckers follow arc length."""
    coords = np.s_[
        max(0, int((points[:, 1].min() - 0.082) * st.n)) : int((points[:, 1].max() + 0.083) * st.n),
        max(0, int((points[:, 0].min() - 0.082) * st.n)) : int((points[:, 0].max() + 0.083) * st.n),
    ]
    x, y = st.x[coords], st.y[coords]
    dist, i = cKDTree(points).query(np.column_stack((x.ravel(), y.ravel())))
    d, k = dist.reshape(x.shape).astype(F), i.reshape(x.shape)
    tangent = np.gradient(points, axis=0)
    lengths = np.hypot(*tangent.T)
    total = np.cumsum(lengths)
    fraction = total / total[-1]
    r = 0.004 + 0.048 * (1 - fraction) ** 1.58 + 0.023 * np.exp(-fraction * 11)
    width = r[k]
    tx, ty = (tangent / lengths[:, None]).T
    along = fraction[k]
    direction = np.sign((y - points[k, 1]) * tx[k] - (x - points[k, 0]) * ty[k])
    across = np.clip(side * d * direction / width, -1, 1)
    front = np.sqrt(np.maximum(0, 1 - across**2))
    toward = side * (st.side * -ty[k] - tx[k]) * across
    light = 0.49 + 0.326 * toward + 0.388 * front
    under = sstep(-0.19, 0.42, across - 0.28 * np.sin(along * 11 + index))
    pigment = mix(base, rgb("ffb288"), under * 0.77)
    # Vary the pitch with radius and stagger the secondary row by half a turn.
    phase = np.cumsum(lengths / (r * 0.85))
    along_cup = phase[k] + ((x - points[k, 0]) * tx[k] + (y - points[k, 1]) * ty[k]) / (width * 0.85)
    cup = np.ones_like(x) * 10
    for offset, z in ((0.19, 0.0), (0.637, 0.5)):
        target = offset + 0.18 * np.sin(11 * along + index)
        delta = np.mod(along_cup + z, 1) - 0.5
        cup = np.minimum(cup, np.hypot(delta * 3.35, (across - target) * 4.47))
    detail = 0.4 + 0.6 * sstep(0.005, 0.017, width)
    pigment = mix(pigment, rgb("ffd8b0"), sstep(1.14, 0.87, cup) * detail)
    pigment *= 1 - (0.43 * sstep(0.771, 0.274, cup))[..., None]
    color = pigment * (light * (0.927 + 0.08 * skin[coords]))[..., None]
    color += (sstep(0.874, 1.21, toward) * 0.31 + 0.26 * front**18)[..., None] * rgb("ffac89")
    color *= 0.78 + 0.058 * index
    coverage = sstep(width + 0.0018, width - 0.0011, d)
    prev = img[coords]
    shadow = np.exp(-(((d / width - 0.96) / 0.39) ** 2)) * 0.35
    img[coords] = mix(prev * (1 - shadow[..., None]), color, coverage)


def octopus(st, img, entry):
    """Eight soft tapering arms, a mottled mantle and two horizontal pupils."""
    rng = st.rng(245)
    base = tint(entry.get("color") if entry.get("color_explicit") else None, "ed5141")
    skin = st.noise(246, 156, 185, 3)
    for i in (1, 0, 3, 2):
        for side in (-1, 1):
            path = curl(rng, side, i)
            arm(st, img, path, base, side, i, skin)
    u = st.x - 0.5
    v = st.y - 0.333
    bend = 0.03 * np.sin(v * 11 + 0.45)
    body = np.hypot((u + bend) / 0.163, (v + 0.041) / 0.192)
    head = np.hypot(u / 0.162, (v - 0.076) / 0.142)
    mantle = np.minimum(body, head) - 0.21 * np.maximum(0, 0.56 - np.abs(body - head)) ** 2
    eye = np.hypot((np.abs(u) - 0.123) / 0.064, (v - 0.057) / 0.067)
    mantle = np.minimum(mantle, eye) - 0.194 * np.maximum(0, 0.43 - np.abs(eye - mantle)) ** 2
    nx = (u + bend * sstep(0.11, -0.07, v)) / 0.17
    ny = (v + 0.036) / 0.226
    nz = np.sqrt(np.maximum(0, 1 - mantle**2))
    rough = st.noise(248, 41, 41, 3)
    spots = np.maximum(0, rough - 0.87) * 0.38
    blotch = st.noise(249, 13, 16, 5)
    light = 0.51 + 0.318 * (st.side * nx - ny) + 0.46 * nz + 0.041 * skin
    warm = mix(base, rgb("ffc476"), np.clip(0.109 * blotch + spots, 0, 0.83))
    face = warm * light[..., None]
    face += (0.49 * sstep(0.76, 0.97, mantle) * sstep(0.04, -0.216, v))[..., None] * rgb("cffff1")
    shine = np.exp(-(((nx - 0.46 * st.side) / 0.28) ** 2 + ((ny + 0.61) / 0.222) ** 2))
    face += (shine * (0.52 + 0.18 * skin))[..., None] * rgb("ffe7a8")
    face = mix(face, base * 0.849, sstep(0.084, 0.208, v) * 0.87)
    img = mix(img, face, sstep(1.011, 0.975, mantle) * sstep(0.244, 0.153, v))
    for side in (-1, 1):
        x = (u - 0.118 * side) / 0.043
        y = (v - 0.051) / 0.047
        r = np.hypot(x, y)
        iris = mix(rgb("4b1426"), rgb("ffce69"), sstep(0.941, 0.65, r))
        iris += (0.034 * np.sin(np.arctan2(y, x) * 47))[..., None]
        pupil = np.hypot(x / 0.744, y / 0.39)
        iris = mix(iris, rgb("061427"), sstep(1.014, 0.85, pupil))
        iris += np.exp(-(((y + 0.33) / 0.18) ** 2))[..., None] * rgb("265365")
        spot = np.exp(-((x - st.side * 0.41) ** 2 + (y + 0.412) ** 2) * 43)
        iris += spot[..., None] * 1.38
        img = mix(img, iris, sstep(1.021, 0.943, r))
    return img
