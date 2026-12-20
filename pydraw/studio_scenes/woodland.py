"""Daylight filtered through woodland, and suspended particles in front of the lens."""

import numpy as np
from .drawing import F, blur, mix, rgb, sstep, tint
from ..figure.studio import cinema, photography


def setting(st):
    if st.has(r"snow\w*|winter|arctic|frost\w*"):
        return "snow"
    if st.has("neon|city lights|street"):
        return "neon"
    if st.has("night|evening|dusk|moon|moonlight|moonlit|twilight|fireflies"):
        return "night"
    if st.has("window"):
        return "window"
    if st.has("autumn|fall|maple|golden hour"):
        return "autumn"
    return "green"


PALETTES = {
    "autumn": ("250f1d", "a63812", "ffb135", "ffe7bb"),
    "green": ("06242e", "235c37", "98ba43", "fffbb2"),
    "snow": ("172946", "5480ac", "c0d6ea", "ffefd3"),
    "night": ("040c23", "0b2340", "278789", "cefff7"),
}


def backdrop(st):
    x, y = st.x, st.y
    season = setting(st)
    st.notes["setting"] = season
    if season == "neon":
        return np.minimum(1, cinema.street(st.shape, st.side, st.rng(611)) ** 0.5)
    if season == "window":
        return np.maximum(0, photography.room(st.shape, st.side, st.seed % 2**32)) ** 0.49
    if bg := photography.paper(st.words):
        return photography.sweep(st.shape, st.side, st.seed % 2**32, bg[1]) ** 0.45
    ground, leaf, warm, light = map(rgb, PALETTES[season])
    irregular = st.noise(610, 7, 8, 4, 0.59)
    value = 0.28 + 0.12 * irregular + 0.53 * (1 - y)
    layer = mix(ground, leaf, value)
    rng = st.rng(611)
    eye = 0.5 + 0.294 * st.side
    rays = np.exp(-(((x - eye) / 0.39) ** 2 + ((y - 0.1) / 0.61) ** 2))
    layer = mix(layer, warm, sstep(-0.17, 1.07, rays + 0.17 * irregular) * 0.73)
    for k in range(3):
        for _ in range(7 - k):
            width = rng.uniform(0.006, 0.032) * (1 + k * 0.87)
            center = rng.uniform(-0.06, 1.06)
            dist = np.abs(x - center - rng.uniform(-0.12, 0.12) * y)
            trunk = sstep(width * 1.4, width * 0.45, dist)
            layer = mix(layer, ground, trunk * (0.12 + 0.136 * k))
        for _ in range(70):
            cx, cy = rng.uniform(-0.05, 1.05), rng.uniform(-0.05, 0.85)
            r = rng.uniform(0.008, 0.058)
            power = rng.uniform(0.03, 0.32) * np.exp(-1.6 * cy)
            cinema.bokeh(layer, rng, cx - 0.5, 0.5 - cy, r, light * power)
        layer = blur(layer, st.n * (0.0036 + k * 0.002))
    layer += (0.55 * rays)[..., None] * light
    if st.has("fireflies|firefly|sparkles"):
        for _ in range(41):
            u, v = rng.uniform(0.0, 1.0), rng.uniform(0.065, 0.941)
            r = rng.uniform(0.0021, 0.009)
            c = rgb("ffda49") * rng.uniform(0.41, 1.08)
            for rad, alpha in ((1, 1.2), (3.5, 0.15), (6, 0.043)):
                cinema.bokeh(layer, rng, u - 0.5, 0.5 - v, r * rad, c * alpha)
    return np.clip(layer, 0, 1.12)


def particles(st, layer):
    if st.has(r"rain|raining|rainy"):
        layer += cinema.rain(st.shape, st.rng(612), 850)[..., None] * 0.196
    if st.has(r"snow\w*|winter|flurries|flakes"):
        rng = st.rng(613)
        for radius, count in [(0.0027, 370), (0.006, 85), (0.016, 15)]:
            alpha = np.zeros_like(layer)
            for _ in range(count):
                cx, cy = rng.uniform(-0.51, 0.51, 2)
                strength = rng.uniform(0.17, 0.88) * (0.36 if abs(cx) < 0.27 else 1)
                cinema.bokeh(alpha, rng, cx, cy, radius * rng.uniform(0.43, 1.36), np.full(3, strength, F))
            layer = mix(layer, rgb("e8f8ff"), np.clip(blur(alpha[..., 0], radius * st.n * 0.46), 0, 1))
    return layer


def meadow(st, current, near=False):
    """Moss, pinheads and blades in and out of the focal plane."""
    from .landscape import Pen, profile

    rng = st.rng(677 if near else 675)
    night = setting(st) == "night"
    autumn = setting(st) == "autumn"
    dark, light = ("122e2a", "d2da39") if not autumn else ("452120", "ffa52b")
    if night:
        dark, light = "011828", "0c907a"
    ground = rgb(dark)
    moss = rgb(light)
    pen = Pen(current)
    if not near:
        edge = 0.692 + 0.028 * profile(st, 671, 7, 6)
        gleam = st.noise(673, 35, 29, 4)
        base = mix(ground, moss, sstep(-0.6, 3, gleam) * 0.51)
        below = mix(current, base, sstep(-0.06, 0.061, st.y - edge))
        pen = Pen(below)
    for _ in range(17500 if near else 9200):
        x = rng.uniform(0, 1)
        y = rng.uniform(0.77, 1.11) if near else rng.uniform(0.68, 0.865)
        y += 0.025 * np.sin(x * 9.4) - 0.22 * (x - 0.5) ** 2
        r = rng.uniform(0.0013, 0.0065)
        value = rng.uniform() ** 2 * 0.91 + 0.04
        value *= 1 - 0.79 * sstep(0.847, 1.011, y)
        if near and abs(x - 0.5) < 0.239:
            value *= 0.74
        hue = ground + (moss - ground) * value
        pen.oval(x, y, r, r * 0.78, hue)
        if rng.uniform() < 0.36:
            h = rng.uniform(0.009, 0.096) * min(1, 0.33 + 1.68 * abs(x - 0.5))
            wind = rng.uniform(-0.42, 0.34)
            tip = x + wind * h
            pen.line([(x, y), (x + 0.33 * h * wind, y - h * 0.53), (tip, y - h)], hue, 0.002)
            pen.oval(tip, y - h, r * 0.36, r * 0.62, hue * 1.36)
    layer = pen.array()
    if near:
        focused = mix(layer, blur(layer, st.n * 0.0031), sstep(0.707, 0.943, st.y))
        return mix(focused, blur(layer, st.n * 0.019), sstep(0.786, 0.985, st.y))
    return blur(layer, st.n * 0.0036)


def fern(st, layer, x0, y0, size, tilt, rng):
    from .landscape import Pen

    pen = Pen(layer)
    path = []
    for i, t in enumerate(np.linspace(0, 1, 27)):
        x = x0 + size * (tilt * t + 0.09 * t * t)
        y = y0 - size * (1.39 * t - 0.36 * t * t)
        path.append((x, y))
        for side in (-1, 1):
            f = t + rng.uniform(-0.011, 0.01)
            d = size * (0.035 + 0.194 * np.sin(f * np.pi) ** 2) * rng.uniform(0.66, 1.041)
            nx, ny = side * (1.3 - 0.68 * f), side * (tilt + 0.18 * f)
            x1, y1 = x + d * (0.83 * nx + 0.48 * tilt), y + d * (0.82 * ny - 0.51)
            tip = (x1 + d * 0.05, y1 - 0.064 * d)
            mid = ((x + x1) * 0.5, (y + y1) * 0.5)
            width = 0.079 * d
            strength = (0.26 + 0.54 * t) * rng.uniform(0.58, 0.99)
            color = mix(rgb("062f23"), rgb("8fc933"), strength)
            pen.poly(
                [
                    (x, y),
                    (mid[0] - width * ny, mid[1] + width * nx),
                    tip,
                    (mid[0] + width * ny, mid[1] - width * nx),
                ],
                color,
            )
            pen.line([(x, y), mid, tip], color * 0.61)
    pen.line(path, rgb("578826"), 0.0021)
    return pen.array()


def mushroom(st, layer, entity, cx, foot, height, key):
    """A gently domed cap with a rolled edge over radial gills and a fibrous stem."""
    from .landscape import Pen

    rng = st.rng(key)
    light = st.side
    color = tint(entity.get("color") if entity.get("color_explicit") else None, "e24116")
    base = 0.419 + rng.uniform(-0.031, 0.061)
    w = 0.531 + rng.uniform(-0.048, 0.038)
    tilt = rng.uniform(-0.173, 0.173)
    x = (st.x - cx) / height
    y = (st.y - foot) / height + 1
    u = (x + tilt * (y - 0.7)) / w
    v = y - base - tilt * x
    grain = st.noise(key + 1, 196, 150, 3)
    low = st.noise(key + 2, 22, 23, 4)
    z = st.noise(key + 3, 64, 7, 3)
    # The stem widens near the mycelium and under the gills.
    axis = x + (y - 1.0) * (0.037 + tilt * 0.56) + 0.019 * np.sin(y * 8)
    radius = 0.087 + 0.056 * sstep(0.62, 0.97, y) + 0.031 * sstep(0.59, 0.4, y)
    ratio = axis / radius + 0.014 * low
    stem_shape = sstep(1.01, 0.964, np.abs(ratio)) * sstep(0.34, 0.405, y) * sstep(1.017, 0.952, y)
    lighting = 0.5 + 0.48 * np.cos(1.44 * ratio - light * 0.98)
    stem = mix(rgb("885333"), rgb("fffbe1"), lighting + 0.047 * z + 0.028 * grain)
    stem *= (0.68 + 0.38 * sstep(0.42, 0.68, y) - 0.47 * sstep(0.83, 1.03, y))[..., None]
    behind = np.exp(-((axis / 0.25) ** 2) - ((y - 0.97) / 0.098) ** 2)
    layer *= 1 - 0.48 * behind[..., None]
    gill_r = np.hypot(u, v / 0.105)
    theta = np.arctan2(v / 0.12 - 0.024, u)
    lines = (0.53 + 0.47 * np.cos(94 * theta + 0.12 * low)) ** 3
    gill = mix(rgb("794128"), rgb("ffdba3"), 0.145 + 0.49 * gill_r + 0.23 * lines + 0.031 * grain)
    glow = st.has("glowing|luminous|magic|bioluminescent|enchanted")
    if glow:
        gill += color * 0.473
        stem += (np.exp(-(((y - 0.568) / 0.113) ** 2)) * 0.63)[..., None] * color
    layer = mix(layer, gill, sstep(1.006, 0.97, gill_r))
    layer = mix(layer, stem, stem_shape)
    # Short, pleated veil.
    skirt = 0.634 + 0.021 * low - 0.076 * np.abs(axis / 0.26)
    apron = sstep(skirt + 0.009, skirt, y) * sstep(0.51, 0.542, y)
    apron *= sstep(0.12 + 0.44 * (y - 0.53), 0.107 + 0.43 * (y - 0.53), np.abs(axis))
    layer = mix(layer, stem * (0.887 + 0.038 * z)[..., None], apron)
    # Lift the cap and warp the perimeter, then shade it as a continuous surface.
    wobble = 0.009 * low + 0.0034 * grain
    dome = np.hypot(u, np.minimum(0, v) / base) + wobble * 0.56
    rim = 0.032 * np.sqrt(np.maximum(0, 1 - u * u)) + 0.009 * np.cos(u * 6.1) + wobble
    mask = sstep(1.008, 0.993, dome) * sstep(rim + 0.005, rim - 0.004, v)
    nz = np.sqrt(np.maximum(0, 1 - dome * dome))
    keylight = 0.41 + 0.46 * light * u - 0.66 * v / base + 0.39 * nz
    shade = 0.54 + 0.36 * keylight + 0.066 * low + 0.031 * grain
    surface = color * shade[..., None]
    surface += sstep(-0.15, 0.04, v)[..., None] * rgb("f6420d") * 0.31
    surface += (
        np.exp(-(((u - 0.43 * light) * 4.1) ** 2) - ((v + 0.273) * 13) ** 2)[..., None] * rgb("ffecce") * 0.33
    )
    # The white patches are separate flecks mapped onto the curved surface.
    if not st.has("plain|unspotted|without spots"):
        pen = Pen(np.zeros_like(layer))
        spots = []
        for _ in range(103):
            a, b = rng.uniform(-0.97, 0.97), rng.uniform(-0.436, 0.028)
            r = rng.uniform(0.009, 0.042)
            if a * a + (b / base) ** 2 > 0.992 or any(
                (a - u0) ** 2 + (b - v0) ** 2 < (r + r0) ** 2 for u0, v0, r0 in spots
            ):
                continue
            spots.append((a, b, r))
            xx = cx + height * (w * a - tilt * (base + b - 0.7))
            yy = foot + height * (base + b + tilt * (xx - cx) / height - 1)
            pen.oval(
                xx, yy, height * r * (0.812 - a * a * 0.48), height * r * (0.83 + b * 1.09), np.ones(3, F)
            )
        flecks = sstep(0.37, 0.69, blur(pen.array()[:, :, 0], st.n * 0.00166) + 0.13 * grain)
        surface *= 1.0 - 0.28 * np.roll(flecks, max(1, int(st.n * 0.0033)), 0)[..., None]
        surface = mix(surface, rgb("fff7d5") * (shade + 0.03 * grain)[..., None], flecks)
    surface += np.exp(-(((v - rim + 0.008) / 0.011) ** 2))[..., None] * rgb("ffaf50") * 0.34
    if st.has("dew|dewy|raindrops|rain|droplets"):
        # Local refraction and a tiny reflected sky highlight on each droplet.
        for a, b, r in zip(
            rng.uniform(-0.79, 0.79, 41), rng.uniform(-0.31, -0.004, 41), rng.uniform(0.005, 0.032, 41)
        ):
            if a * a + (b / base) ** 2 > 0.85:
                continue
            xx = cx + height * (w * a - tilt * (base + b - 0.7))
            yy = foot + height * (base + b + tilt * (xx - cx) / height - 1)
            i, j = round(st.n * yy), round(st.n * xx)
            span = round(st.n * height * r * 1.8) + 1
            patch = np.s_[max(0, i - span) : i + span, max(0, j - span) : j + span]
            dx, dy = (st.x[patch] - xx) / (r * height), (st.y[patch] - yy) / (r * height)
            rr = np.hypot(dx, dy)
            drop = surface[patch]
            drop *= 1 - 0.57 * np.exp(-(((rr - 0.87) / 0.27) ** 2))[..., None]
            drop += np.exp(-((dx - light * 0.4) ** 2 + (dy + 0.44) ** 2) / 0.09)[..., None]
            drop += np.exp(-((dx + light * 0.21) ** 2 + (dy - 0.47) ** 2) / 0.22)[..., None] * 0.44
    layer = mix(layer, np.clip(surface, 0, 1.11), mask)
    if glow:
        layer += np.exp(-(((v - 0.076) / 0.16) ** 2) - (u / 0.806) ** 2)[..., None] * color * 0.271
    return layer


def render(st):
    layer = meadow(st, backdrop(st))
    subjects = [item for item in st.items("mushroom") for _ in range(item["count"])]
    count = len(subjects)
    st.notes["mushrooms"] = count
    rng = st.rng(698)
    if st.has("ferns?|fern fronds"):
        for side in (1, -1):
            for i in range(3):
                layer = fern(
                    st,
                    layer,
                    0.5 + side * (0.354 + 0.07 * i),
                    0.847,
                    rng.uniform(0.29, 0.56),
                    rng.uniform(-0.31, 0.56) * side,
                    rng,
                )
    if count == 1:
        layout = [(0.506, 0.835, 0.63 if not st.has("tiny|small") else 0.463)]
    elif count == 2:
        layout = [(0.61, 0.816, 0.56), (0.286, 0.88, 0.317)]
    else:
        layout = [
            (0.49, 0.793, 0.59),
            (0.20, 0.851, 0.291),
            (0.786, 0.867, 0.37),
            (0.363, 0.838, 0.183),
            (0.626, 0.86, 0.178),
            (0.903, 0.843, 0.116),
        ]
    for i, (item, (x, y, h)) in enumerate(zip(subjects, layout)):
        layer = mushroom(st, layer, item, x, y, h, 710 + i * 5)
    layer = meadow(st, layer, True)
    rng = st.rng(766)
    glints = np.zeros_like(layer)
    for _ in range(335):
        x0, y0 = rng.uniform(-0.5, 0.5), rng.uniform(-0.38, 0.47)
        radius = rng.uniform(0.0009, 0.0054)
        if y0 < -0.23:
            radius *= rng.uniform(1.2, 2.8)
        color = rgb("ffc44d") if st.has("fireflies") else rgb("e5ffba")
        cinema.bokeh(
            glints, rng, x0, y0, radius, color * rng.uniform() ** 2 * (0.97 if y0 < -0.237 else 0.41)
        )
    layer += blur(glints, st.n * 0.001) + 0.47 * blur(glints, st.n * 0.007)
    layer *= (1 - 0.91 * ((st.x - 0.5) ** 2 + (st.y - 0.42) ** 2))[..., None]
    return particles(st, layer)
