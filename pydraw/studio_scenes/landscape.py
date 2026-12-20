"""Sky, terrain, shoreline and their distorted reflections in a single coordinate frame."""

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter1d

from .drawing import F, blur, map_image, mix, pixels, ramp, rgb, sstep
from ..figure.studio.cinema import rain


# Zenith, lower sky, horizon, source, haze, distant fir, local shadow, nearest silhouette.
LIGHT = {
    "sunrise": ("365498", "e58e97", "ffdb91", "ffffe6", "b47086", "594569", "342d58", "101737"),
    "sunset": ("282555", "e15350", "ffba49", "fff29c", "cb6654", "693553", "371e40", "120d26"),
    "moonlight": ("060921", "0f4782", "53c1cf", "fff5cc", "4279a1", "193655", "0d1e3b", "030b1c"),
    "blue hour": ("182451", "6763ad", "ffa09a", "fff6d2", "b3789b", "413f78", "22224b", "0d0e2b"),
    "storm": ("111b32", "425773", "b7cece", "fff2bb", "647c89", "263e50", "112332", "071321"),
    "day": ("145da1", "58b8d3", "ffefcf", "fffde0", "8db4c0", "336579", "153742", "072331"),
}


def palette(st):
    if st.has("storm|stormy|thunder|lightning"):
        return "storm"
    if st.has("blue hour|twilight"):
        return "blue hour"
    if st.has("night|nighttime|midnight|moon|moonlight|moonlit|stars|starry|aurora|northern lights"):
        return "moonlight"
    if st.has("sunrise|dawn|early morning"):
        return "sunrise"
    if st.has("sunset|dusk|golden hour|evening"):
        return "sunset"
    return "day"


class Pen:
    """An in-memory drawing layer using the same fractional coordinates as the light fields."""

    def __init__(self, array):
        self.n = len(array)
        self.image = Image.fromarray(pixels(array))
        self.draw = ImageDraw.Draw(self.image)

    def array(self):
        return np.asarray(self.image, dtype=F) / 255

    def xy(self, points):
        return [(round(x * self.n), round(y * self.n)) for x, y in points]

    def line(self, points, color, width=0.0014):
        self.draw.line(
            self.xy(points), tuple(pixels(color)), width=max(1, round(width * self.n)), joint="curve"
        )

    def poly(self, points, color):
        self.draw.polygon(self.xy(points), tuple(pixels(color)))

    def oval(self, x, y, rx, ry, color):
        self.draw.ellipse(self.xy([(x - rx, y - ry), (x + rx, y + ry)]), tuple(pixels(color)))


def profile(st, key, knots=6, levels=6, gain=0.54):
    """A one dimensional fractional Brownian ridge line."""
    rng = st.rng(key)
    x = st.x[0]
    result = np.zeros_like(x)
    for i in range(levels):
        size = knots * 2**i
        result += np.interp(x, np.linspace(0, 1, size), rng.normal(size=size)) * gain**i
    return result


def sky(st, colors, light, cx, cy, horizon, aurora):
    x, y = st.x, st.y
    top, mid, low, sun, mist, _, _, _ = colors
    night = light in ("moonlight", "blue hour")
    storm = light == "storm"
    sky = ramp(y, [(0, top), (horizon * 0.62, mid), (horizon, low)])
    radial = np.hypot(x - cx, y - cy)
    if night:
        sky += st.noise(10, 6, 6, 5)[..., None] * np.array([0.009, 0.015, 0.023], F)
        rng = st.rng(11)
        layer = np.zeros_like(y)
        for _ in range(1550):
            i, j = int(rng.uniform(0, horizon) * st.n), rng.integers(st.n)
            magnitude = rng.uniform() ** 6 * (1 - i / st.n) * (1.1 if light == "moonlight" else 0.49)
            layer[i, j] += magnitude
        sky += blur(layer, max(0.42, st.n / 1000))[..., None] * min(4, st.n / 360)
        for _ in range(13):
            u, v = rng.uniform(), rng.uniform(0, 0.38)
            r = rng.uniform(0.002, 0.0058)
            d = np.abs(x - u) + np.abs(y - v)
            sky += np.exp(-((d / r) ** 1.5) * 3)[..., None] * np.array([0.92, 0.93, 1.1], F)
    if aurora:
        for k, (height, col) in enumerate([(0.227, "17f9ac"), (0.046, "70f7e1"), (0.319, "57abed")]):
            p = x + 0.175 * y - 0.018 * np.sin(7 * y + 2 * k)
            base = (
                height
                + 0.158 * (0.5 - p)
                + 0.075 * np.sin(6.8 * p + 1.7 * k + 1.4)
                + 0.024 * np.sin(14 * p + 2 * k)
            )
            base += 0.005 * np.sin(58 * p + 2 * k) + 0.008 * st.noise(82 + k, 7, 2, 2)
            row = profile(st, 14 + k, 25, 5, 0.7)
            rays = 0.68 + 0.32 * np.tanh(np.interp(p, x[0], row)).astype(F)
            edge = base - y
            emission = sstep(-0.029, 0.026, edge) * np.exp(-np.maximum(0, edge) * (9 + k * 3))
            emission *= 0.67 + 0.28 * np.sin(p * 10 + k * 1.4) + 0.08 * st.noise(87 + k, 90, 2)
            sky += (
                rays[..., None]
                * emission[..., None]
                * mix(0.72 * rgb(col), rgb("935adf") * 0.46, sstep(0.03, 0.13, edge))
            )
    if not storm:
        radius = (0.053 if night else 0.069) * (1.37 if st.has("huge|giant|large moon") else 1)
        glow = np.exp(-radial * 6.6)
        sky += glow[..., None] * (rgb("668bc8") * 0.58 if night else rgb("ff9940") * 0.48)
        if (light != "day" and not aurora) or st.has("moon|moonlight|sun|sunny"):
            disk = sstep(radius + 1 / st.n, radius - 1 / st.n, radial)
            if st.has("crescent"):
                disk *= sstep(radius - 1 / st.n, radius + 1 / st.n, np.hypot(x - cx - 0.018, y - cy + 0.017))
            source = sun
            if night:
                source = sun - sstep(0.3, 1.7, st.noise(18, 35, 39, 4))[..., None] * rgb("282337")
            sky = mix(sky, source, disk)
    # Long high stratus and torn lower cumulus. Light only the thin trailing edges.
    amount = 2.3 if storm else 0.24 if aurora else 0.52 if night else 1.0
    if not st.has("clear|cloudless"):
        clouds = st.noise(22, 6, 23, 6, 0.53) + 0.36 * st.noise(23, 12, 90, 4)
        clouds += 0.32 * np.sin(35 * y - 4 * x)
        base = sstep(1.45 - amount * 0.47, 1.82 - amount * 0.42, clouds)
        soft = sstep(0.36, 1.56, clouds) * 0.39
        cover = np.clip((base + soft) * amount, 0, 1) * sstep(horizon, horizon - 0.087, y)
        rel = blur(base, st.n * 0.006)
        rim = np.maximum(0, np.roll(rel, -max(1, round(st.n * 0.008)), axis=0) - rel)
        dark = mix(top, mist, sstep(0, horizon, y) * 0.83)
        if light == "day":
            dark = mix(mist, sun, sstep(0, 2.0, clouds))
        elif not night and not storm:
            dark += (0.69 * rim + 0.21 * np.exp(-radial * 5))[..., None] * sun
        sky = mix(sky, dark, cover * (0.86 if storm else 0.65))
    return sky


def peak(st, current, key, colors, center, height, width, base, light_x, night, snow):
    """Project short ridges downhill from a broken summit, then light the two faces."""
    x, y = st.x, st.y
    top, mid, low, sun, mist, far, shade, _ = colors
    ridges = profile(st, key, 9, 6, 0.55)
    edge = base - height * np.maximum(0.0, 1 - np.abs(x[0] - center) / width) + 0.034 * ridges
    edge = np.maximum(edge, base - height * 1.11)
    under = y - edge
    # Fan the rocks out from the summit. Each sun-facing facet catches a different value.
    rough = st.noise(key + 1, 32, 17, 4)
    u = (
        center
        + (x - center) / (1 + 1.41 * np.maximum(y - base + height, 0))
        + 0.009 * rough
        + 0.012 * st.noise(key + 3, 75, 79, 2)
    )
    ridge = np.interp(u, x[0], edge).astype(F)
    slope = np.gradient(gaussian_filter1d(ridge, max(0.62, st.n / 360), axis=1), axis=1) * st.n
    side = np.sign(light_x - center)
    value = (
        0.48
        + 0.21 * np.tanh(slope * side)
        + 0.29 * np.tanh((x - center) * 24 * side)
        + np.clip(rough * 0.056, -0.13, 0.13)
    )
    light = sstep(0.38, 0.72, value)
    paint = mix(mix(far, shade, 0.26), mist, 0.18 + 0.46 * light)
    if snow:
        streak = st.noise(key + 2, 92, 36, 3)
        shape = (ridge - y) * 1.2 + (base - y) * 0.62 + 0.021 * rough + 0.017 * streak - np.abs(slope) * 0.005
        ice = sstep(0.046, 0.064, shape - 0.014 * streak + np.maximum(0, rough) * 0.042 + 0.067 * streak)
        lit = mix(low, sun, 0.52) if not night else mix(low, rgb("daf8ff"), 0.67)
        ice_color = mix(mix(mist, rgb("9baae3"), 0.37), lit, light)
        paint = mix(paint, ice_color * (1 + streak[..., None] * 0.05), ice)
    paint = mix(paint, mist, 0.07 + 0.67 * sstep(base - height * 0.83, base - 0.031, y))
    return mix(current, paint, sstep(-1 / st.n, 1 / st.n, under))


def pine(pen, rng, x, y, h, color, snow=False, tint=None):
    """Branch whorls descend from a thin leader. Gaps keep the silhouette open."""
    w = h * rng.uniform(0.12, 0.245)
    top = y - h
    pen.poly([(x - w * 0.066, y), (x, top), (x + w * 0.066, y)], color)
    count = max(5, min(32, round(190 * h)))
    for side in (-1, 1):
        for j in range(count):
            f = (j + rng.uniform(0, 0.8)) / count
            v = top + h * (0.02 + f * 0.85)
            b = side * w * (0.13 + f * 0.93) * rng.uniform(0.56, 1.14)
            up = h * rng.uniform(0.048, 0.119)
            dx = x + b
            if count < 9:
                pen.poly([(x, v - up), (dx, v + h * 0.023), (x, v)], color)
                continue
            pts = [
                (x, v - up),
                (x + b * 0.48, v - up * 0.32),
                (x + b * 0.66, v - up * 0.46),
                (dx, v),
                (dx + 0.14 * b, v - 0.018 * h),
                (x + b * 0.88, v + up * 0.18),
                (x + b * 0.58, v + up * 0.24),
                (x + b * 0.38, v + up * 0.53),
                (x, v + up * 0.64),
            ]
            pen.poly(pts, color)
            if snow and tint is not None and rng.uniform() < 0.77:
                pen.poly(
                    [
                        (x + 0.19 * b, v - 0.61 * up),
                        pts[1],
                        pts[2],
                        pts[3],
                        (x + b * 0.68, v - up * 0.12),
                        (x + b * 0.28, v - up * 0.29),
                    ],
                    tint,
                )
                pen.oval(x + 0.61 * b, v - up * 0.24, abs(b) * 0.18, 0.006 * h, tint)


def forest(st, current, colors, horizon, snow):
    x, y = st.x, st.y
    mist, far, shade, near = colors[4:]
    for k, depth in enumerate((0.13, 0.078, 0.035)):
        edge = horizon - depth * (0.25 + 0.9 * np.abs(x[0] - 0.47) * 2) + 0.018 * profile(st, 42 + k, 6, 5)
        edge = np.minimum(edge, horizon - 0.004)
        base = mix(mist, shade, 0.48 + 0.205 * k)
        pen = Pen(current)
        rng = st.rng(46 + k)
        for _ in range(600 - 100 * k):
            i = rng.integers(st.n)
            pine(pen, rng, i / st.n, edge[i] + 0.003, rng.uniform(0.003, 0.015) * (k + 1), base)
        current = pen.array()
        current = mix(current, base, sstep(-0.002, 0.002, y - edge))
        fog = 0.40 * np.exp(
            -(((y - (horizon - depth * 0.46) + st.noise(49 + k, 7, 29) * 0.011) / 0.046) ** 2)
        )
        current = mix(current, mist, fog)
    return current


def water(st, above, colors, h, sun_x, night, storm):
    """Project the actual shoreline, sky and sources through a perturbed water surface."""
    x, y = st.x, st.y
    top, mid, low, sun, mist, far, shade, near = colors
    rel = np.maximum(0, (y - h) / (1 - h))
    chop = st.noise(54, 17, 240, 3)
    wave = st.noise(55, 6, 98, 3)
    amp = (0.0025 + 0.018 * rel**1.35) * (2.1 if storm else 1)
    y0 = 2 * h - y + (chop + wave * 0.84) * amp
    x0 = x + st.noise(56, 19, 167, 2) * amp * 0.67
    lake = map_image(above, np.minimum(y0, h - 1 / st.n) * st.n - 0.5, x0 * st.n - 0.5)
    lake = mix(lake, mix(far, shade, rel), 0.14 + 0.33 * rel)
    lake *= (0.91 + 0.07 * np.tanh(chop))[..., None]
    sky = np.maximum(0, 0.44 + 0.29 * wave)
    lake += (0.035 * sky)[..., None] * low
    if not storm:
        glitter = sstep(0.8, 1.6, chop - 0.48 * wave)
        pillar = np.exp(-(((x - sun_x) / (0.026 + 0.11 * rel)) ** 2))
        glint = (0.035 + 0.91 * glitter) * pillar * (0.42 if night else 0.87)
        lake += glint[..., None] * sun
    else:
        foam = sstep(1.18, 2.48, chop + 0.68 * wave)
        lake += (foam * rel)[..., None] * low * 0.67
    return mix(above, lake, sstep(h - 1 / st.n, h + 1 / st.n, y))


def render(st):
    light = palette(st)
    colors = tuple(map(rgb, LIGHT[light]))
    top, mid, low, sun, mist, far, shade, near = colors
    night = light in ("moonlight", "blue hour")
    snow = st.has(r"snow\w*|winter|icy|frozen|alpine|alps")
    aurora = st.has("aurora|northern lights")
    tower, house, boats = st.items("lighthouse"), st.items("house"), st.items("boat")
    sea = bool(tower) or st.has("ocean|sea|coast|seascape|beach")
    mountains = st.has("mountains?|peaks?|alps|alpine|summit|mountainous") or not sea
    castle = st.items("castle", "dragon")
    train = st.items("train", "bridge")
    ducks = st.items("duck")
    h = 0.635
    on_left = not st.has(r"(?:lighthouse|house|cabin) (?:on |to )?(?:the )?right")
    if not tower and not house:
        on_left = st.side > 0
    if st.has(r"(?:boat|sailboat) (?:on |to )?(?:the )?left") and not (house or tower):
        on_left = True
    rng = st.rng(3)
    cx = (0.697 if on_left else 0.305) + rng.uniform(-0.034, 0.034)
    cy = (0.22 if night else 0.41 if sea else 0.288) + rng.uniform(-0.038, 0.018)
    st.notes.update(light=light, water="sea" if sea else "lake", mountains=mountains)
    if castle:
        cx, cy = 0.236, 0.189 if night else 0.303
    current = sky(st, colors, light, cx, cy, h, aurora)
    if mountains:
        for k, (x, height, width) in enumerate(
            ((0.47, 0.245, 0.56), (1 - cx, 0.42, 0.44), (cx * 1.28 - 0.14, 0.228, 0.41))
        ):
            current = peak(
                st,
                current,
                26 + 4 * k,
                colors,
                x + rng.uniform(-0.04, 0.04),
                height * (0.68 if castle or train else 1),
                width,
                h,
                cx,
                night,
                snow or k == 1,
            )
    if mountains or house:
        current = forest(st, current, colors, h, snow)
    elif sea:
        edge = h - 0.062 * np.abs(st.x[0] - cx) + profile(st, 52, 8, 5) * 0.01
        current = mix(current, mix(mist, far, 0.42), sstep(-0.001, 0.001, st.y - edge))
    fog = st.has("fog|foggy|mist|misty|hazy")
    if fog:
        current = mix(
            current,
            mix(low, mist, 0.34),
            0.64 * np.exp(-(((st.y - h + 0.123 + st.noise(57, 6, 24, 3) * 0.035) / 0.164) ** 2)),
        )
    if castle:
        from .storybook import citadel

        current = citadel(st, current, colors, h, night)
    if tower or house:
        from .shore import headland

        current = headland(st, current, colors, h, on_left, tower or house, snow, night)
    if st.has("birds?|gulls?|seagulls?|swallows?|flock"):
        pen = Pen(current)
        rng = st.rng(59)
        count = 11 if st.has("flock") else sum(o["count"] for o in st.items("bird")) or 5
        for i in range(min(count, 30)):
            x, y = cx + rng.uniform(-0.17, 0.11), cy - rng.uniform(0.072, 0.157)
            r = rng.uniform(0.006, 0.026)
            pen.line(
                [
                    (x - r, y - 0.26 * r),
                    (x - 0.42 * r, y - 0.33 * r),
                    (x, y),
                    (x + 0.47 * r, y - 0.48 * r),
                    (x + r, y - 0.67 * r),
                ],
                shade,
                0.0016,
            )
        current = pen.array()
    current = water(st, current, colors, h, cx, night, light == "storm")
    if train:
        from .rail import crossing

        current = crossing(st, current, colors, h, snow)
    if ducks:
        from .storybook import pond

        current = pond(st, current, colors, ducks, bool(boats))
    from .shore import foreground, sail

    count = sum(o["count"] for o in boats)
    if count:
        center = (cx if house or tower else 0.5 + 0.44 * (0.5 - cx)) if count == 1 else 0.5
        for i, boat in enumerate(obj for entry in boats for obj in [entry] * entry["count"]):
            d = i - 0.5 * (count - 1)
            scale = (0.276 if count == 1 else 0.182 - 0.04 * abs(d)) * (0.55 if house or tower else 1)
            current = sail(
                st,
                current,
                colors,
                boat,
                center + (0.17 if count > 2 else 0.215) * d,
                0.766 - 0.033 * abs(d),
                scale,
                rng,
            )
    if (mountains or tower or house) and not ducks:
        current = foreground(st, current, colors, snow, sea, on_left)
    if st.has("rain|raining|rainy|storm|stormy|downpour"):
        current += rain(st.shape, st.rng(72), 2050)[..., None] * 0.66
    if st.has("snowfall|snowing|falling snow|snowflakes"):
        rng = st.rng(73)
        pen = Pen(current)
        for _ in range(680):
            r = rng.uniform(0.0004, 0.0035)
            pen.oval(rng.uniform(), rng.uniform(), r, r, mix(mist, rgb("ffffff"), rng.uniform()))
        current = mix(current, blur(pen.array(), 0.64), 0.68)
    return current
