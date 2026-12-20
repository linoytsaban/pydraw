"""Cut banks, silhouettes, warm windows and small craft on the water."""

import numpy as np

from .drawing import F, map_image, mix, rgb, sstep, tint
from .landscape import Pen, pine, profile


def lantern(st, img, x, y, size, tint):
    d = np.hypot(st.x - x, st.y - y) / size
    return img + (np.exp(-(d**2)) * 0.72 + np.exp(-d * 0.46) * 0.31)[..., None] * tint


def tower(st, base, colors, cx, floor, entity, night):
    top, mid, low, sun, mist, far, shade, near = colors
    height = 0.323 * (0.76 if st.has("small|tiny|distant") else 1)
    x = (st.x - cx) / height
    y = (floor - st.y) / height
    width = 0.129 - 0.064 * y
    side = 1 if cx < 0.5 else -1
    u = side * x / np.maximum(width, 0.06)
    value = 0.13 + 0.69 * sstep(-0.62, 0.86, u) + 0.17 * np.exp(-(((u - 0.62) * 4) ** 2))
    brick = st.noise(94, 135, 298, 2) * 0.032
    white = mix(mix(mist, shade, 0.50), mix(rgb("fffcdf"), low, 0.2), value + brick)
    red = tint(entity.get("color") if entity.get("color_explicit") else None, "e4342d")
    band = mix(mix(near, red, 0.24), red, value + brick)
    stripe = ((y > 0.15) & (y < 0.295)) | ((y > 0.49) & (y < 0.63))
    body = np.where(stripe[..., None], band, white)
    if night:
        body *= rgb("9198b7")
    base = mix(base, body, ((np.abs(x) < width) & (y >= 0) & (y <= 0.831)).astype(F))
    pen = Pen(base)

    def xy(pairs):
        return [(cx + height * u * side, floor - height * v) for u, v in pairs]

    def slab(x0, y0, x1, y1, c):
        pen.poly(xy([(x0, y0), (x0, y1), (x1, y1), (x1, y0)]), c)

    slab(-0.14, -0.02, 0.14, 0.042, near)
    slab(-0.048, 0.0, 0.032, 0.134, shade)
    slab(-0.038, 0.0, 0.031, 0.12, near)
    for j in (0.367, 0.548, 0.712):
        slab(-0.023, j, 0.014, j + 0.057, near)
        slab(-0.018, j + 0.01, 0.005, j + 0.05, mix(low, sun, 0.52) if night else far)
    pen.poly(xy([(-0.118, 0.849), (0.118, 0.849), (0.08, 0.789), (-0.08, 0.789)]), near)
    slab(-0.144, 0.842, 0.144, 0.858, near)
    slab(-0.086, 0.858, 0.086, 1.0, near)
    slab(-0.072, 0.886, 0.072, 0.989, rgb("ffae27"))
    slab(-0.045, 0.891, 0.052, 0.983, rgb("fffea0"))
    for u in (-0.048, 0.042):
        slab(u - 0.004, 0.88, u + 0.004, 0.994, shade)
    for u in np.linspace(-0.13, 0.13, 8):
        pen.line(xy([(u, 0.856), (u, 0.916)]), near)
    pen.line(xy([(-0.13, 0.916), (0.13, 0.916)]), near, 0.0026)
    slab(-0.113, 0.998, 0.113, 1.011, near)
    pen.poly(xy([(-0.106, 1.015), (-0.065, 1.083), (0, 1.108), (0.062, 1.085), (0.106, 1.015)]), shade)
    pen.poly(xy([(-0.016, 1.018), (0, 1.108), (0.069, 1.077), (0.102, 1.018)]), mix(red, near, 0.48))
    pen.line(xy([(0, 1.104), (0, 1.22)]), near, 0.003)
    pen.oval(cx, floor - height * 1.128, 0.0044, 0.0044, near)
    lamp = floor - height * 0.942
    glow = rgb("ff9834")
    result = pen.array()
    if night or st.has("beam|fog|storm|foggy"):
        dx = side * (st.x - cx)
        dy = (st.y - lamp) - 0.13 * dx
        beam = sstep(-0.012, 0.018, 0.013 + 0.14 * dx - np.abs(dy)) * sstep(0.024, 0.035, dx)
        result += (beam * sstep(0.86, 0.09, dx))[..., None] * rgb("ffda88") * 0.33
    return lantern(st, result, cx, lamp, 0.026, glow)


def cabin(st, base, colors, cx, floor, entity, snow, night):
    top, mid, low, sun, mist, far, shade, near = colors
    side = 1 if cx < 0.5 else -1
    scale = 0.232 if not st.has("distant|tiny") else 0.148
    wood = tint(entity.get("color") if entity.get("color_explicit") else None, "a4542e")
    dark = mix(near, wood, 0.37)
    pen = Pen(base)

    def at(x, y):
        return cx + x * side * scale, floor - y * scale

    def poly(points, color):
        pen.poly([at(*p) for p in points], color)

    def line(points, color, width=0.002):
        pen.line([at(*p) for p in points], color, width)

    def board(a, b, c, d, col):
        poly([(a, b), (c, b), (c, d), (a, d)], col)

    board(-0.38, 0, 0.52, 0.37, dark)
    for i in range(10):
        line([(-0.36, 0.033 * i), (0.52, 0.033 * i)], mix(near, wood, 0.195), 0.002)
    poly([(0, 0), (0, 0.37), (0.255, 0.64), (0.52, 0.37), (0.52, 0)], mix(near, wood, 0.61))
    for i in range(15):
        x = 0.02 + i * 0.034
        line([(x, 0.0), (x, 0.591 - abs(x - 0.25))], dark, 0.0017)
    board(-0.269, 0.49, -0.185, 0.768, shade)
    board(-0.28, 0.752, -0.174, 0.80, near)
    poly([(-0.47, 0.339), (-0.218, 0.666), (0.26, 0.666), (-0.047, 0.332)], near)
    line([(-0.06, 0.317), (0.26, 0.666), (0.58, 0.334)], near, 0.014)
    if snow:
        ice = mix(mist, rgb("e7f5ff"), 0.57)
        poly([(-0.48, 0.365), (-0.226, 0.68), (0.255, 0.68), (-0.056, 0.359)], ice)
        line([(-0.063, 0.36), (0.26, 0.68), (0.575, 0.355)], ice, 0.009)
        for i in range(38):
            pen.oval(*at(-0.475 + i * 0.011, 0.361), 0.0035, 0.0042, ice)
    win = rgb("ffbc43") if night or snow else rgb("ffdd8b")
    for a, b, w, h in (
        (-0.287, 0.113, 0.092, 0.151),
        (-0.14, 0.113, 0.092, 0.151),
        (0.086, 0.087, 0.119, 0.183),
        (0.31, 0.02, 0.114, 0.255),
        (0.216, 0.381, 0.088, 0.115),
    ):
        board(a - 0.016, b - 0.021, a + w + 0.016, b + h + 0.015, near)
        board(a, b, a + w, b + h, win)
        line([(a, b + h * 0.52), (a + w, b + h * 0.52)], dark)
        line([(a + w * 0.5, b), (a + w * 0.5, b + h)], near)
    for pos in (-0.373, 0.015, 0.51):
        board(pos - 0.018, -0.025, pos + 0.016, 0.362, near)
    board(-0.388, -0.028, 0.542, 0.015, near)
    result = pen.array()
    for x in (-0.151, 0.152, 0.357):
        result = lantern(st, result, *at(x, 0.168), 0.024, rgb("ff8024") * 0.39)
    u, v = at(-0.23, 0.8)
    distance = np.maximum(0, v - st.y)
    swirl = (st.x - u + side * distance * 0.6 + 0.009 * st.noise(91, 16, 48, 3)) / (0.004 + distance * 0.27)
    smoke = np.exp(-(swirl**2)) * sstep(v, v - 0.012, st.y) * np.exp(-distance * 12)
    return mix(result, sun, smoke * 0.48)


def headland(st, img, colors, h, on_left, entities, snow, night):
    top, mid, low, sun, mist, far, shade, near = colors
    rng = st.rng(84)
    cx = 0.278 if on_left else 0.722
    entity = entities[0]
    coast = entity["concept"] == "lighthouse"
    floor = 0.479 if coast else 0.564
    count = 4 if coast else 62
    pen = Pen(img)
    for i in range(count):
        u = rng.uniform(-0.02, 0.206) if coast else rng.uniform(-0.018, 0.471)
        x = u if on_left else 1 - u
        height = rng.uniform(0.06, 0.34 if not coast else 0.11) * (1.12 - u)
        if abs(x - cx) < 0.105:
            height *= 0.52
        pine(pen, rng, x, floor + 0.032, height, mix(near, far, 0.29), snow, mix(mist, low, 0.38))
    img = pen.array()
    u = st.x if on_left else 1 - st.x
    slope = sstep(0.319, 0.62, u[0]) if coast else sstep(0.39, 0.606, u[0])
    edge = floor + 0.21 * slope + 0.009 * profile(st, 86, 10, 6)
    edge = np.minimum(edge, floor - 0.004 + np.maximum(0, np.abs(u[0] - 0.278) - 0.098) * 1.65)
    face = st.noise(87, 32, 9, 5)
    shard = st.noise(88, 93, 43, 4)
    value = np.floor((face + shard * 0.34) * 1.8) / 8
    cliffs = mix(near, far, np.clip(0.26 + value, 0.02, 0.7))
    lit = sstep(0.035, 0.0, st.y - edge) * sstep(-0.48, 0.7, face + shard * 0.7)
    cliffs += lit[..., None] * mist * 0.43
    crown = st.y - edge - (0.014 + 0.005 * shard)
    cliffs = mix(
        cliffs, mix(mist, rgb("f6f6f9"), 0.58) if snow else mix(far, low, 0.27), sstep(0.002, -0.006, crown)
    )
    if snow and not coast:
        ash = mix(mist, rgb("cdf3ff"), 0.27) + 0.065 * shard[..., None]
        cliffs = mix(cliffs, ash, sstep(0.051, 0.018, st.y - edge + 0.001 * shard))
    img = mix(img, cliffs, sstep(-0.001, 0.001, st.y - edge))
    if coast:
        pen = Pen(img)
        for _ in range(71):
            r = rng.uniform(0.007, 0.035)
            a = rng.uniform(0.052, 0.485)
            x = a if on_left else 1 - a
            y = h - rng.uniform(-0.003, 0.028)
            pen.poly(
                [
                    (x - r, y + 0.01),
                    (x - r * 0.3, y - 0.66 * r),
                    (x + r * 0.46, y - r * 0.39),
                    (x + r, y + 0.007),
                ],
                mix(near, shade, rng.uniform()),
            )
            pen.line([(x - r, y + 0.009), (x + 0.63 * r, y + 0.01)], mix(far, low, rng.uniform(0.06, 0.37)))
        img = pen.array()
    if coast:
        return tower(st, img, colors, cx, floor, entity, night)
    return cabin(st, img, colors, cx, floor, entity, snow, night)


def sail(st, below, colors, boat, cx, cy, scale, rng):
    """Draw a sloop and reflect only its own silhouette across the waterline."""
    _, _, low, sun, mist, far, shade, near = colors
    cloth = tint(boat["color"] if boat.get("color_explicit") else None, "fff7cf")
    pen = Pen(below)

    def at(x, y):
        return cx + x * scale, cy - y * scale

    def line(points, color, w=0.0015):
        pen.line([at(*p) for p in points], color, w)

    def poly(points, color):
        pen.poly([at(*p) for p in points], color)

    for i in range(36):
        u, v = rng.uniform(-0.74, 0.57), rng.uniform(-0.049, 0.012)
        line(
            [(u, v), (u + rng.uniform(0.03, 0.26), v)],
            mix(far, low, rng.uniform()),
            rng.uniform(0.001, 0.003),
        )
    poly(
        [(-0.465, 0.111), (-0.371, 0.018), (-0.16, 0.002), (0.31, 0.004), (0.478, 0.132), (0.18, 0.099)], near
    )
    line([(-0.451, 0.101), (0.174, 0.088), (0.465, 0.121)], low, 0.003)
    poly([(-0.19, 0.107), (-0.15, 0.16), (0.10, 0.16), (0.183, 0.098)], shade)
    line([(-0.134, 0.144), (0.087, 0.142)], sun, 0.003)
    line([(0.02, 0.096), (0.02, 1.101)], near, 0.0032)
    line([(-0.422, 0.113), (0.02, 1.049), (0.455, 0.119)], shade, 0.001)
    for sign, height, width, color in ((-1, 1.024, 0.393, cloth), (1, 0.961, 0.362, mix(cloth, mist, 0.42))):
        for i in range(18):

            def pt(j, t):
                v = j / 18
                return 0.02 + sign * (0.022 + v * width * t + 0.028 * np.sin(np.pi * v) * (1 - t)), height - (
                    height - 0.212
                ) * v - 0.036 * t * v

            v = (i + 0.5) / 18
            poly(
                [pt(i, 0), pt(i, 1), pt(i + 1, 1), pt(i + 1, 0)],
                color * (0.95 - 0.12 * v + 0.034 * np.cos(v * 8)),
            )
            if i % 4 == 0:
                line([pt(i, 0), pt(i, 1)], mix(color, mist, 0.19), 0.001)
    poly([(0.015, 1.095), (-0.17, 1.058), (0.015, 1.038)], rgb("ef4725"))
    boat_img = pen.array()
    dist = np.maximum(st.y - cy, 0)
    waves = st.noise(82, 22, 198, 2)
    y0 = (2 * cy - st.y + 0.008 * waves) * st.n
    x0 = (st.x + 0.023 * waves * (dist + 0.34)) * st.n
    reflection = map_image(boat_img - below, y0, x0)
    return boat_img + reflection * (sstep(0.0, 0.004, dist) * 0.82 * sstep(0.21, 0.007, dist))[..., None]


def foreground(st, img, colors, snow, sea, on_left):
    _, _, low, sun, mist, far, shade, near = colors
    rng = st.rng(79)
    pen = Pen(img)
    for side in (0, 1):
        side_large = (side == 0) == on_left
        w = rng.uniform(0.27, 0.37) if side_large else rng.uniform(0.14, 0.25)
        if st.items("boat", "house", "train", "castle", "bridge"):
            w *= 0.61 if side_large else 0.87

        def place(u):
            return 1 - u if side else u

        if not sea:
            for i in range(16 if side_large else 7):
                u = rng.uniform(-0.036, w * 0.54)
                x = place(u)
                h = rng.uniform(0.13, 0.78 if side_large else 0.37) * (1.14 - u / w)
                y = 0.938 + 0.113 * u / w
                pine(pen, rng, x, y, h, mix(near, shade, rng.uniform(0, 0.28)), snow, mix(shade, mist, 0.59))
        pen.poly([(place(-0.1), 0.84), (place(w), 1.01), (place(-0.1), 1.04)], near)
        for i in range(33):
            u = rng.uniform(-0.035, w)
            x = place(u)
            y = 0.855 + 0.134 * u / w + rng.uniform(-0.026, 0.056)
            r = rng.uniform(0.034, 0.124)
            rock = [
                (x - r, y + 0.05),
                (x - r * 0.59, y - r * 0.35),
                (x + r * 0.46, y - r * 0.54),
                (x + r * 0.84, y),
                (x + r, 1.1),
                (x - r, 1.1),
            ]
            pen.poly(rock, near)
            pen.poly(
                rock[1:4] + [(x - 0.6 * r, y - 0.25 * r)],
                mix(shade, mist, 0.40) if snow else mix(near, shade, 0.39),
            )
        for i in range(94):
            u = rng.uniform(-0.014, w * 0.86)
            x, y = place(u), 0.911 + 0.144 * u / w
            r = rng.uniform(0.025, 0.101) * (1.12 - u / w)
            wind = rng.normal(0.42, 0.31)
            pen.line([(x, y), (x + r * wind * 0.36, y - r * 0.66), (x + r * wind, y - r)], near, 0.002)
            if rng.uniform() < 0.22:
                pen.oval(x + r * wind, y - r, 0.003, 0.007, near)
    return pen.array()
