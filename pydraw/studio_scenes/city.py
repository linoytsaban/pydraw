"""A street in one-point perspective. Every window can appear twice in the rain."""

import numpy as np
from .drawing import blur, map_image, mix, ramp, rgb, sstep, tint
from .landscape import Pen
from ..figure.studio.cinema import rain


def skyline(st, colors, h):
    x, y = st.x, st.y
    near, far, sky, bright, warm, cool = colors
    rng = st.rng(371)
    atmosphere = ramp(y, [(0, sky), (h * 0.862, bright), (h, far)])
    atmosphere += (0.027 * st.noise(372, 8, 15, 5))[..., None]
    if st.has("moon|moonlight|moonlit|crescent"):
        d = np.hypot(x - 0.546, y - 0.174)
        moon = sstep(0.068, 0.065, d)
        if st.has("crescent"):
            moon *= sstep(0.067, 0.069, np.hypot(x - 0.568, y - 0.162))
        atmosphere += (moon + np.exp(-d * 12) * 0.61)[..., None] * rgb("ffefbc")
    for k in range(3):
        pen = Pen(atmosphere)
        for _ in range(26):
            u = rng.uniform(-0.04, 1)
            w = rng.uniform(0.021, 0.109)
            y0 = rng.uniform(0.124 + 0.068 * k, 0.449) + max(0, 0.184 - abs(u - 0.5))
            ink = mix(far, near, k / 2.62 + rng.uniform(-0.13, 0.13))
            pen.poly([(u, y0), (u + w, y0), (u + w, h + 0.047), (u, h + 0.047)], ink)
            if rng.uniform() < 0.26:
                pen.line([(u + w * 0.43, y0), (u + w * 0.43, y0 - 0.036)], ink, 0.0021)
                pen.oval(u + w * 0.43, y0 - 0.036, 0.0016, 0.0016, warm)
            for j in range(1, round(w * 86)):
                for v in np.arange(y0 + 0.009, h, 0.016):
                    if rng.uniform() > 0.58:
                        pen.line(
                            [(u + j * 0.011, v), (u + j * 0.011 + 0.0044, v)],
                            mix(ink, bright, rng.uniform(0.3, 0.9)),
                            0.0036,
                        )
        atmosphere = blur(pen.array(), st.n * (0.0028 - 0.00074 * k))
    haze = np.exp(-(((x - 0.5) / 0.23) ** 2 + ((y - h) / 0.18) ** 2))
    return mix(atmosphere, bright, haze * 0.86)


def avenue(st, layer, colors, h):
    near, far, sky, bright, warm, cool = colors
    sign_colors = (warm, cool, rgb("ffbd69"), rgb("e851ff"), rgb("edfbff"))
    rng = st.rng(377)
    pen = Pen(layer)
    glow = Pen(np.zeros_like(layer))
    for sign in (-1, 1):
        for depth in np.geomspace(0.078, 1.5, 13):
            # A facade has a narrow front and a receding side. Parallel floor
            # beams, canopies and curbs all converge at (0.5, h).
            extent = rng.uniform(0.43, 0.599)
            top = -rng.uniform(0.59, 1.31)
            d = depth
            ink = mix(near, far, np.clip(0.83 - 0.86 * d, 0.0, 1))
            edge = mix(ink, cool if sign == 1 else warm, rng.uniform(0.06, 0.196))

            def project(a, b):
                z = d * (1 - a * 0.286)
                return 0.5 + sign * z * extent, h + z * b

            def panel(a, b, w, height, col, gain=0):
                pts = [project(a, b), project(a + w, b), project(a + w, b + height), project(a, b + height)]
                pen.poly(pts, col)
                if gain:
                    glow.poly(pts, col * gain)

            def beam(a, b, w, color, width, emit=False):
                ends = [project(a, b), project(a + w, b)]
                pen.line(ends, color, width * d)
                if emit:
                    glow.line(ends, color, width * d)

            panel(0, top, 1.02, 0.154 - top, ink)
            p0, p1 = project(0, top), project(0, 0.149)
            pen.poly([p0, (p0[0] + sign * d, p0[1]), (p1[0] + sign * d, p1[1]), p1], ink * 0.64)
            for row, b in enumerate(np.arange(-0.22, top, -0.118)):
                c = rng.choice(sign_colors)
                beam(0, b + 0.066, 1, edge, 0.008)
                for k in range(4):
                    light = rng.uniform()
                    col = mix(edge, c, (0.01 if light < 0.65 else light * 0.58))
                    panel(0.058 + k * 0.231, b, 0.178, 0.071, col, light * 0.46 if light >= 0.73 else 0)
                    beam(0.051 + k * 0.231, b + 0.031, 0.18, ink, 0.0035)
                if row == 0 and rng.uniform() < 0.73:
                    beam(0, b + 0.073, 1, c, 0.009, True)
            hue = sign_colors[rng.integers(4)]
            panel(0, -0.118, 1.01, 0.261, edge)
            for k in range(4):
                panel(k * 0.251 + 0.02, -0.042, 0.207, 0.167, mix(hue, ink, rng.uniform(0.19, 0.79)), 0.62)
                beam(k * 0.251, -0.013, 0.235, ink, 0.009)
            panel(0, -0.133, 1.0, 0.071, ink)
            beam(0, -0.121, 1, hue, 0.011, True)
            beam(0, -0.056, 1, hue * 0.77, 0.006, True)
            beam(0, 0.128, 1, near, 0.041)
            beam(0, 0.146, 1, edge, 0.012)
            # Narrow hanging signs face the viewer. Geometric neon tubes have
            # their own bright mask for bloom and wet asphalt.
            if rng.uniform() < 0.94:
                u, v = project(0.844, -rng.uniform(0.31, 0.61))
                width = d * rng.uniform(0.042, 0.101)
                high = d * rng.uniform(0.15, 0.346)
                c = sign_colors[rng.integers(4)]
                u -= sign * (width * 0.49 + 0.01 * d)
                for yy in (v + 0.019 * d, v + high - 0.019 * d):
                    pen.line([(u, yy), (u + sign * 0.142 * d, yy)], near, 0.008 * d)
                sign_box = [
                    (u - width / 2, v),
                    (u + width / 2, v),
                    (u + width / 2, v + high),
                    (u - width / 2, v + high),
                ]
                pen.poly(sign_box, mix(ink, c, 0.172))
                for p in (pen, glow):
                    p.line(sign_box + [sign_box[0]], c, 0.007 * d)
                count = max(1, round(high / (width * 1.22)))
                for j in range(count):
                    cy = v + (j + 0.5) * high / count
                    r = min(width * 0.32, high / count * 0.39)
                    count2 = rng.integers(3, 7)
                    a = np.linspace(0, 2 * np.pi, count2 + 1) + (j % 2) * 0.6
                    pts = list(zip(u + r * np.cos(a), cy + r * np.sin(a)))
                    for p in (pen, glow):
                        p.line(pts, mix(c, rgb("ffffff"), 0.47), 0.007 * d)
                        if j % 2:
                            p.line([(u - r, cy), (u + r, cy)], c, 0.0036 * d)
    for side in (-1, 1):
        for d in (0.231, 0.454, 0.799):
            u = 0.5 + 0.293 * d * side
            v = h + 0.137 * d
            p = (u - side * d * 0.065, v - d * 0.392)
            pen.line([(u, v), (u, v - 0.36 * d), (u - 0.016 * side * d, p[1]), p], near, 0.008 * d)
            for g in (pen, glow):
                g.line([p, (p[0] - 0.039 * d * side, p[1])], rgb("fff9cd"), 0.012 * d)
    a = np.linspace(0, 1, 70)
    for i in range(6):
        start = rng.uniform(-0.075, 0.266)
        end = rng.uniform(-0.159, 0.212)
        y = start * (1 - a) + end * a + 0.53 * a * (1 - a)
        pen.line(list(zip(a, y)), near, 0.0019 if i < 2 else 0.001)
    img = pen.array()
    emission = glow.array()
    img += blur(emission, 0.008 * st.n) * 0.64 + blur(emission, 0.035 * st.n) * 1.12
    haze = np.exp(-(((st.x - 0.5) / 0.104) ** 2 + ((st.y - h) / 0.153) ** 2))
    return mix(img, bright, haze * 0.549)


def asphalt(st, city, colors, h):
    near, far, sky, bright, warm, cool = colors
    x, y = st.x, st.y
    width = np.abs(x - 0.5)
    edge = h + 0.307 * width
    d = np.maximum(0, y - h)
    grit = st.noise(380, 297, 342, 3)
    puddle = st.noise(381, 29, 159, 3)
    rough = st.noise(382, 9, 71, 5)
    wet = st.has("wet|rain|raining|rainy|puddle|puddles|neon")
    # Mirror each vertical strip about its sidewalk. Water ripples interrupt
    # the image in horizontal strokes, strongest at the near end of the street.
    shift = np.sqrt(d) * (grit * 0.019 + puddle * 0.017 + rough * 0.026)
    rx = x + shift * 0.56
    ry = np.minimum(2 * edge - y + shift, edge - 0.003)
    reflections = map_image(city, ry * st.n, rx * st.n)
    floor = mix(near, far, sstep(0.927, 0.508, y) * 0.91)
    floor = mix(floor, reflections, (0.61 if wet else 0.19) + 0.134 * rough + 0.063 * puddle)
    floor += (grit * 0.036)[..., None]
    line = sstep(0.018, 0.003, np.abs(width - 0.26 * d)) * sstep(0.04, 0.19, d)
    stripe = sstep(0.37, 0.18, np.abs(np.mod(2.4 * (x - 0.5) / np.maximum(0.04, d), 1) - 0.5))
    stripe *= sstep(0.265, 0.277, d) * sstep(0.358, 0.35, d)
    floor = mix(floor, rgb("c7d1e4"), stripe * sstep(-2, 2, puddle) * 0.64 + line * 0.36)
    return mix(city, floor, sstep(-0.004, 0.002, y - edge))


def render(st):
    colors = tuple(map(rgb, ("070922", "482461", "0c1551", "f995ef", "ff1664", "12c4ff")))
    if st.has("sunset|dusk|golden hour"):
        colors = tuple(map(rgb, ("100a1f", "643050", "461b61", "ffb244", "ec3b37", "62bffc")))
    h = 0.571
    img = avenue(st, skyline(st, colors, h), colors, h)
    img = asphalt(st, img, colors, h)
    if car := st.items("car"):
        img = automobile(st, img, colors, car[0])
    if st.has("rain|rainy|raining|downpour"):
        img += rain(st.shape, st.rng(383), 1249)[..., None] * rgb("cebaf3") * 0.265
    st.notes.update(road="wet" if st.has("neon|rain|rainy|raining|wet") else "dry", car=bool(car))
    return img * (1 - 0.80 * ((st.x - 0.5) ** 2 + (st.y - 0.42) ** 2))[..., None]


def automobile(st, img, colors, car):
    """A low rear view with wet highlights, a glass hatch and reflected tail lamps."""
    near, far, sky, bright, warm, cool = colors
    paint = tint(car.get("color") if car.get("color_explicit") else None, "e33250")
    cx = 0.391 if st.has("car on the left") else 0.601 if st.has("car on the right") else 0.481
    cy = 0.772
    width = 0.238
    u = (st.x - cx) / width
    x = np.abs(u)
    y = (cy - st.y) / width
    shadow = np.exp(-((x * 0.925) ** 6) - (y / 0.224) ** 2)
    img = img * (1 - 0.91 * shadow[..., None])
    reflection = np.exp(-(((x - 0.689) / (0.178 + 0.096 * np.maximum(0, -y))) ** 2))
    reflection *= sstep(0.19, 0.0, y) * np.exp(-np.maximum(0, -y) * 1.37)
    img += reflection[..., None] * (0.436 + 0.20 * st.noise(390, 31, 163, 3))[..., None] * rgb("ff1831")
    # Half profile mirrored across the center. The roof pinches in at the pillars.
    distance = x - 0.98 + 0.057 * sstep(0.23, 0.07, y) + 0.062 * sstep(0.49, 0.599, y)
    distance += 0.241 * sstep(0.531, 0.91, y) + 0.088 * sstep(0.838, 0.929, y)
    roof = 0.918 - 0.054 * x * x
    shape = np.maximum.reduce((distance, y - roof, 0.118 + 0.041 * x * x - y))
    tires = sstep(0.0, 0.027, 0.182 - abs(x - 0.748)) * sstep(-0.03, 0.03, y) * sstep(0.34, 0.22, y)
    img = mix(img, rgb("080814"), tires)
    body = paint * (0.36 + 0.18 * (1 - x) + 0.34 * sstep(0.29, 0.58, y))[..., None]
    strip = 0.066 * np.sin(36 * y + 2.2 * u) + 0.13 * np.sin(3.8 * x)
    body += np.maximum(0, strip)[..., None] * rgb("6c207b")
    trim = mix(warm, cool, sstep(-0.4, 0.53, u))
    light = sstep(0.16, 0.0, -distance)
    light += sstep(0.08, 0.0, roof - y) * 0.92
    light += np.exp(-(((y - 0.592 + 0.043 * x * x) / 0.031) ** 2)) * 0.73
    body += light[..., None] * trim * 0.68
    glass = np.maximum.reduce((y - 0.856 + 0.044 * x * x, 0.604 - y, x - 0.763 + (y - 0.61) * 0.67))
    reflected = mix(rgb("080620"), far, sstep(0.593, 0.94, y))
    reflected += ((0.213 + st.noise(392, 27, 3) * 0.119) * sstep(0.21, 0.697, x))[..., None] * trim
    reflected += np.exp(-(((u + 0.376 - 0.219 * y) / 0.041) ** 2))[..., None] * rgb("681560")
    body = mix(body, reflected, sstep(0.019, -0.003, glass))
    # Recessed grille, bumper and two sets of concentric lamps.
    body = mix(body, near * 0.584, sstep(0.321, 0.291, y) * sstep(0.91, 0.738, x))
    body = mix(body, near * 0.627, sstep(0.041, 0.005, np.maximum(abs(y - 0.439) - 0.079, x - 0.88)))
    tail = np.hypot(np.minimum(np.abs(x - 0.74), np.abs(x - 0.54)), y - 0.439)
    body += np.exp(-(((tail - 0.059) / 0.016) ** 2))[..., None] * rgb("ffb7a1") * 1.29
    body += np.exp(-((tail / 0.12) ** 2))[..., None] * rgb("ff0028")
    body += (
        np.exp(-(((y - 0.56) / 0.009) ** 2))[..., None] * rgb("df4665") * sstep(0.391, 0.341, x)[..., None]
    )
    plate = np.maximum(x - 0.173, abs(y - 0.263) - 0.056)
    body = mix(body, rgb("6e6a90"), sstep(0.011, 0.0, plate))
    vent = np.hypot(x - 0.644, y - 0.197)
    body += np.exp(-(((vent - 0.051) / 0.013) ** 2))[..., None] * rgb("705367")
    body = mix(body, rgb("05030d"), sstep(0.043, 0.031, vent))
    img = mix(img, body, sstep(0.01, -0.009, shape))
    img += np.exp(-((tail / 0.27) ** 2))[..., None] * rgb("ff0326") * 0.28
    return img
