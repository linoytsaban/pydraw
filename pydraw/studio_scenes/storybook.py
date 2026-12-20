"""Drawable subjects that share the landscape's horizon, palette and water."""

import numpy as np
from .drawing import map_image, mix, rgb, sstep, tint
from .landscape import Pen, pine, profile


def dragon(pen, colors, cx, cy, w, obj):
    """A long tail, articulated wings, outstretched neck and two horn tips."""
    shade = colors[-1]
    pigment = tint(obj.get("color") if obj.get("color_explicit") else None, "6c3259")
    ink = mix(shade, pigment, 0.325)

    def pt(u, v):
        return cx + u * w, cy + v * w

    def poly(points, color):
        pen.poly([pt(x, y) for x, y in points], color)

    # A sine tapers into the tail, widening into the body.
    t = np.linspace(0, 1, 63)
    x = -0.67 + 0.76 * t
    y = 0.122 * (1 - t) * np.sin(8.3 * t + 0.29) - 0.061 * t
    r = 0.004 + 0.029 * t * t + 0.036 * np.exp(-(((t - 0.846) / 0.157) ** 2))
    poly(list(zip(x, y - r)) + list(zip(x, y + r))[::-1], ink)
    for i in range(31, 57, 4):
        poly([(x[i], y[i] - r[i]), (x[i] - 0.028, y[i] - r[i] - 0.043), (x[i] + 0.04, y[i])], ink)
    poly(
        [
            (-0.052, -0.073),
            (0.169, -0.213),
            (0.256, -0.191),
            (0.326, -0.147),
            (0.299, -0.103),
            (0.224, -0.133),
            (0.168, -0.139),
            (0.093, -0.03),
            (0.028, -0.006),
        ],
        ink,
    )
    for u in (0.166, 0.215):
        poly([(u, -0.181), (u - 0.086, -0.276), (u + 0.038, -0.191)], ink)
    for offset, stretch in ((0.028, 0.73), (-0.039, 1.04)):
        wing = [
            (0.047, -0.043),
            (0.147, -0.318),
            (0.085, -0.42),
            (-0.06, -0.571),
            (-0.412, -0.634),
            (-0.304, -0.528),
            (-0.244, -0.413),
            (-0.289, -0.331),
            (-0.374, -0.299),
            (-0.224, -0.281),
            (-0.138, -0.224),
            (-0.204, -0.14),
            (-0.092, -0.147),
            (-0.068, -0.061),
        ]
        poly([(u * stretch + offset, v * stretch) for u, v in wing], ink)
        for k in (4, 8, 11):
            pen.line(
                [
                    pt(0.123 * stretch + offset, -0.314 * stretch),
                    pt((wing[k][0] + 0.03) * stretch + offset, wing[k][1] * stretch),
                ],
                mix(ink, pigment, 0.51),
                0.006,
            )
    for a in (-0.109, 0.049):
        poly(
            [
                (a, -0.032),
                (a + 0.035, 0.04),
                (a + 0.003, 0.079),
                (a + 0.019, 0.105),
                (a - 0.04, 0.087),
                (a - 0.031, 0.05),
                (a - 0.061, -0.007),
            ],
            ink,
        )
    pen.oval(*pt(0.238, -0.176), 0.0025, 0.0025, rgb("ffb342"))
    pen.line([pt(0.252, -0.142), pt(0.319, -0.136)], rgb("bf5f34"), 0.0032)


def citadel(st, img, colors, h, night):
    top, mid, low, sun, mist, far, shade, near = colors
    rng = st.rng(444)
    crest = h - 0.121
    center = 0.617
    margin = (st.x[0] - center) / 0.243
    edge = h + 0.014 - 0.164 * np.exp(-margin * margin) + 0.011 * profile(st, 448, 8, 6)
    slope = st.noise(445, 27, 13, 5)
    earth = mix(near, mix(shade, far, 0.41), sstep(-0.91, 1.72, slope) * 0.84)
    img = mix(img, earth, sstep(-0.002, 0.002, st.y - edge))
    pen = Pen(img)
    for k in range(186):
        i = rng.integers(st.n)
        pine(pen, rng, i / st.n, edge[i] + 0.007, rng.uniform(0.019, 0.078), mix(near, shade, rng.uniform()))
    if castles := st.items("castle"):
        hue = castles[0].get("color") if castles[0].get("color_explicit") else None
        stone = tint(hue, "877099") if hue else mix(shade, far, 0.28)
        roof = mix(near, shade, 0.31)
        lamp = rgb("ffbe55") if night else low

        def slab(x, y, w, h, c):
            pen.poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], c)

        def spire(cx, y, w, base, color, cap=True):
            left = cx - w / 2
            slab(left, y, w, base - y, color)
            slab(left, y, w * 0.29, base - y, mix(color, mist, 0.386))
            slab(cx + w * 0.24, y, w * 0.26, base - y, mix(color, near, 0.35))
            slab(left - w * 0.083, y, w * 1.166, 0.009, near)
            slab(left - w * 0.07, y - 0.013, w * 1.14, 0.014, color)
            for r in range(max(1, int((base - y - 0.014) / 0.048))):
                for i in range(2 if w < 0.079 else 4):
                    x = left + w * 0.18 + i * w * (0.57 if w < 0.079 else 0.212)
                    a = y + 0.028 + 0.048 * r
                    c = lamp if rng.uniform() < 0.58 else near
                    pen.oval(x, a, 0.0039, 0.0061, c)
                    slab(x - 0.0037, a, 0.0074, 0.014, c)
            if cap:
                up = y - 1.42 * w - 0.02
                pen.poly([(left - 0.015, y - 0.011), (cx, up), (left + w + 0.015, y - 0.011)], roof)
                pen.poly([(left - 0.013, y - 0.011), (cx, up), (cx - 0.01, y - 0.013)], mix(roof, mid, 0.338))
                pen.line([(cx, up), (cx, up - 0.048)], near, 0.0026)
                pen.poly([(cx, up - 0.048), (cx - 0.062, up - 0.034), (cx, up - 0.022)], rgb("c63639"))
            else:
                for i in range(4):
                    slab(left + i * w * 0.272, y - 0.029, w * 0.18, 0.017, color)

        spire(0.611, 0.299, 0.141, crest, stone, False)
        spire(0.601, 0.216, 0.084, 0.429, mix(stone, mist, 0.12))
        spire(0.678, 0.302, 0.066, 0.456, stone)
        spire(0.532, 0.326, 0.072, 0.446, mix(stone, far, 0.5))
        slab(0.442, 0.417, 0.357, 0.097, stone)
        for i in range(15):
            slab(0.437 + 0.025 * i, 0.398, 0.013, 0.019, stone)
        for u in (0.46, 0.76):
            spire(u, 0.369, 0.069, crest + 0.018, stone)
        for w, c in ((0.112, shade), (0.078, mix(shade, mist, 0.51)), (0.062, near), (0.043, lamp)):
            pen.oval(0.603, 0.46, w / 2, w * 0.54, c)
            slab(0.603 - w / 2, 0.464, w, 0.049, c)
        for i in range(84):
            x = rng.uniform(0.362, 0.904)
            if abs(x - 0.604) < 0.039:
                continue
            pine(pen, rng, x, 0.556 + 0.135 * abs(x - 0.60), rng.uniform(0.039, 0.113), near)
        path = []
        for t in np.linspace(0, 1, 28):
            path.append((0.604 + 0.164 * t * t + 0.05 * np.sin(t * 8.4) * t, 0.513 + t * 0.111))
        pen.line(path, mix(shade, low, 0.39), 0.008)
        for x0 in (0.542, 0.675):
            for f in np.arange(0, 1, 0.195):
                pine(pen, rng, x0 + f * 0.046, 0.528 + f * 0.068, 0.017 + 0.027 * f, near)
    if dragons := st.items("dragon"):
        dragon(pen, colors, 0.289, 0.351, 0.365, dragons[0])
    return pen.array()


def pond(st, background, colors, entries, other):
    """Individually sized ducks with rippled wakes. Reflect each at its own depth."""
    ducks = [e for entry in entries for e in [entry] * entry["count"]]
    st.rng(451)
    count = len(ducks)
    st.notes["ducks"] = count
    x, y = st.x, st.y
    ripple = st.noise(453, 23, 230, 3)
    positions = [(0.517, 0.838, 0.392)]
    if count == 2:
        positions = [(0.344, 0.755, 0.254), (0.703, 0.879, 0.341)]
    if count == 3:
        positions = [(0.495, 0.697, 0.216), (0.228, 0.841, 0.293), (0.731, 0.892, 0.333)]
    if count > 3:
        positions = [
            (0.183 + 0.295 * i + 0.062 * j, 0.738 + 0.154 * j, 0.204 + 0.047 * j)
            for j in range(2)
            for i in range(3)
        ]
    for index, (entry, (cx, cy, w)) in enumerate(zip(ducks, positions)):
        side = 1 if cx < 0.46 else -1
        if st.has("facing left|swimming left"):
            side = -1
        if st.has("facing right|swimming right"):
            side = 1
        if other:
            cy, w = 0.865 + 0.051 * (index % 2), w * 0.54
        base = tint(entry["color"] if entry.get("color_explicit") else None, "f6da52")
        shadow = mix(base, rgb("8c401c"), 0.59)
        gold = rgb("ed722f")
        image = background.copy()
        u, v = (x - cx) * side / w, (y - cy) / w
        wing = np.hypot((u + 0.046) / 0.398, (v + 0.112) / 0.204)
        head = np.hypot((u - 0.258) / 0.167, (v + 0.362) / 0.184)
        neck = np.hypot((u - 0.207) / 0.132, (v + 0.224) / 0.192)
        r = np.minimum.reduce((wing, head, neck))
        r -= 0.018 * st.noise(457 + index, 139, 139)
        shade = sstep(-0.024, -0.214, v + 0.2 * u * u)
        paint = mix(shadow, base, shade)
        lit = np.maximum(0, 0.86 - r) * 0.42 + sstep(-0.4, -0.569, v) * 0.53
        paint += lit[..., None] * rgb("ffdb9d")
        duck = sstep(1.034, 0.954, r) * sstep(0.012, -0.006, v)
        image = mix(image, paint, duck)
        pen = Pen(image)

        def xy(a, b):
            return cx + side * a * w, cy + b * w

        def poly(points, col):
            pen.poly([xy(*q) for q in points], col)

        poly([(-0.278, -0.22), (-0.517, -0.284), (-0.389, -0.097), (-0.199, -0.045)], base)
        for i in range(5):
            a, b = xy(-0.192 + i * 0.037, -0.091 - i * 0.022)
            pen.oval(a, b, w * 0.168, w * 0.061, mix(shadow, base, 0.246 + 0.151 * i))
        a, b = xy(0.31, -0.398)
        pen.oval(a, b, w * 0.029, w * 0.034, rgb("211126"))
        pen.oval(a - w * 0.008, b - w * 0.008, w * 0.009, w * 0.01, rgb("ffffff"))
        poly([(0.39, -0.364), (0.556, -0.316), (0.513, -0.282), (0.365, -0.286)], gold)
        pen.line([xy(0.407, -0.31), xy(0.543, -0.306)], shadow, 0.0027)
        duck_img = pen.array()
        refl = map_image(
            duck_img - background, (2 * cy - y + ripple * 0.009) * st.n, (x + 0.009 * ripple) * st.n
        )
        background = (
            duck_img + refl * (sstep(cy - 0.002, cy + 0.004, y) * sstep(cy + 0.133, cy, y) * 0.752)[..., None]
        )
        wake = np.hypot(u, v / 0.15) + ripple * 0.021
        background += np.exp(-(((wake - 0.51) * 45) ** 2))[..., None] * colors[3] * 0.54
    return background
