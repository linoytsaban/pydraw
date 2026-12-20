"""Masonry arches, railway carriages, steam and running gear."""

import numpy as np
from .landscape import Pen
from .drawing import blur, mix, rgb, sstep, tint


def crossing(st, background, colors, h, snow):
    top, mid, low, sun, mist, far, shade, near = colors
    train = st.items("train")
    bridge = st.items("bridge")
    deck = h - 0.092 if bridge else 0.712
    rng = st.rng(426)
    slope = -0.029
    pen = Pen(background)

    def point(x, y):
        return x, deck + slope * (x - 0.5) + y

    def slab(x0, y0, x1, y1, c):
        pen.poly([point(x0, y0), point(x1, y0), point(x1, y1), point(x0, y1)], c)

    if bridge:
        ink = mix(shade, near, 0.27)
        # Elliptical arches with voussoirs and a second, offset inner edge.
        for offset, color in ((0.016, near), (0, ink)):
            w = 0.231
            for i in range(-1, 6):
                x = i * w - 0.03 + offset
                angles = np.linspace(np.pi, 0, 48)
                path = [point(x + 0.5 * w + 0.092 * np.cos(v), 0.205 - 0.136 * np.sin(v)) for v in angles]
                pen.poly(
                    [point(x, 0.0), point(x, 0.522), point(x + 0.023, 0.522)]
                    + path
                    + [point(x + w - 0.023, 0.522), point(x + w, 0.522), point(x + w, 0)],
                    color,
                )
                if offset:
                    continue
                for j in range(19):
                    a = j * np.pi / 19
                    b = a + np.pi / 19.8
                    bricks = [
                        point(x + 0.5 * w + (0.092 + q) * np.cos(v), 0.205 - (0.136 + q) * np.sin(v))
                        for q, v in ((0, a), (0.014, a), (0.014, b), (0, b))
                    ]
                    pen.poly(bricks, mix(ink, far, rng.uniform(0.16, 0.72)))
                slab(x - 0.026, 0.208, x + 0.026, 0.221, near)
                slab(x - 0.029, 0.206, x + 0.029, 0.211, far)
        slab(0, 0.024, 1, 0.031, near)
        for j in range(18):
            slab(j / 18, 0.034, j / 18 + 0.049, 0.046, mix(ink, far, rng.uniform(0.052, 0.23)))
    else:
        slab(0, 0, 1, 0.51, shade)
        for j in range(3):
            slab(0, 0.014 + j * 0.049, 1, 0.023 + j * 0.049, near)
    slab(0, -0.005, 1, 0.01, near)
    slab(0, 0.004, 1, 0.007, sun if snow else mist)
    if not train:
        return pen.array()
    hue = tint(train[0].get("color") if train[0].get("color_explicit") else None, "a32225")
    gold = rgb("fac05e")
    front = 0.78

    def wheel(x, r):
        xx, yy = point(x, -r - 0.003)
        pen.oval(xx, yy, r, r, near)
        for a in np.arange(0, np.pi, 0.417):
            dx, dy = 0.837 * r * np.cos(a), 0.837 * r * np.sin(a)
            pen.line([(xx - dx, yy - dy), (xx + dx, yy + dy)], hue * 0.59, 0.0031)
        pen.oval(xx, yy, r * 0.235, r * 0.235, mist)

    for i in range(3):
        a = front - 0.662 - i * 0.269
        b = a + 0.252
        for dx in (0.041, 0.19):
            wheel(a + dx, 0.023)
        slab(a, -0.161, b, -0.03, hue * 0.65)
        slab(a - 0.01, -0.17, b + 0.01, -0.153, near)
        slab(a, -0.056, b, -0.05, gold)
        slab(a, -0.038, b + 0.049, -0.026, near)
        for k in range(7):
            x = a + 0.012 + k * 0.033
            slab(x, -0.141, x + 0.025, -0.088, near)
            slab(x + 0.004, -0.137, x + 0.022, -0.093, mix(low, gold, rng.uniform(0.021, 0.86)))
    # Cab and boiler.
    x = front - 0.383
    slab(x, -0.23, x + 0.129, -0.043, hue * 0.829)
    slab(x - 0.013, -0.235, x + 0.146, -0.214, near)
    slab(x + 0.019, -0.206, x + 0.095, -0.132, near)
    for i in range(2):
        slab(x + 0.023 + i * 0.037, -0.202, x + 0.053 + i * 0.037, -0.139, mix(low, sun, 0.56))
    slab(x + 0.114, -0.166, front, -0.06, hue * 0.76)
    slab(x + 0.114, -0.152, front, -0.137, hue)
    slab(x + 0.114, -0.088, front, -0.066, hue * 0.49)
    for j in range(4):
        u = x + 0.123 + j * 0.079
        slab(u, -0.169, u + 0.012, -0.062, near)
        slab(u, -0.169, u + 0.004, -0.062, gold)
    slab(x - 0.021, -0.074, front + 0.036, -0.044, near)
    slab(x - 0.021, -0.077, front + 0.036, -0.071, gold)
    pen.poly([point(front - 0.018, -0.053), point(front + 0.064, -0.007), point(front, -0.007)], near)
    for j in range(3):
        wheel(x + 0.053 + j * 0.094, 0.046)
    wheel(front - 0.049, 0.026)
    pen.line([point(x + 0.053, -0.048), point(x + 0.24, -0.048), point(front - 0.043, -0.09)], mist, 0.008)
    stack = front - 0.062
    pen.poly(
        [
            point(stack - 0.016, -0.165),
            point(stack - 0.028, -0.229),
            point(stack + 0.029, -0.229),
            point(stack + 0.017, -0.165),
        ],
        near,
    )
    slab(stack - 0.03, -0.235, stack + 0.03, -0.228, hue)
    slab(stack - 0.03, -0.227, stack + 0.03, -0.221, gold)
    pen.oval(*point(front, -0.143), 0.009, 0.011, sun)
    img = pen.array()
    # Smoke rises then trails behind the engine. The sunlight picks out the billows.
    puffs = Pen(np.zeros_like(img))
    for i in range(224):
        f = rng.uniform()
        r = rng.uniform(0.012, 0.027) * (0.67 + f)
        x = stack - 0.766 * f**1.78 + rng.normal() * r
        y = deck - 0.25 - 0.174 * f**0.59 + 0.024 * np.sin(f * 10) + rng.normal() * r * 0.66
        puffs.oval(x, y, r, r, np.ones(3) * (1.0 - 0.68 * f))
    density = blur(puffs.array()[..., 0], st.n * 0.008)
    smoke = 0.79 * density + 0.039 * st.noise(429, 34, 33, 4) * sstep(0, 0.2, density)
    img = mix(img, mix(mist, sun, 0.694), smoke)
    return img + np.exp(-np.hypot(st.x - front, st.y - deck + 0.15) * 64)[..., None] * rgb("ffa23c")
