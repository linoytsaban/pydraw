"""Mathematical close-ups and distant worlds. No stored textures."""

import re
import numpy as np
from .canvas import Image

from .fields import sat, ramp, mix, noise, fb, fibres


def iris(x, y, rng, words):
    # The root of each fibre follows an angular field shared across radii.
    r = np.hypot(x, y)
    a = np.arctan2(y, x)

    def strand(n, m=1, warp=0):
        return noise(rng, (a + warp) * n / (2 * np.pi), r * m, n)

    w, raw = fibres(rng, a, r)
    f = raw * 0.24
    p = 0.23 if "small pupil" in words else 0.48 if "dilated" in words else 0.325
    border = p + 0.22 + 0.053 * strand(51, 2) + 0.026 * strand(103, 2, w)
    b = r - border
    warm = ramp(0.6 - 9 * b + f * 0.28)
    hue = [0.14, 0.63, 0.7]
    if "emerald" in words:
        hue = [0.065, 0.78, 0.47]
    if "gold" in words or "golden" in words:
        hue = [0.99, 0.72, 0.16]
    for key, v in [
        ("green", [0.27, 0.61, 0.32]),
        ("blue", [0.19, 0.44, 0.83]),
        ("violet", [0.57, 0.29, 0.8]),
        ("hazel", [0.57, 0.59, 0.23]),
        ("brown", [0.62, 0.3, 0.1]),
        ("amber", [0.97, 0.49, 0.08]),
        ("silver", [0.56, 0.64, 0.69]),
    ]:
        if key in words:
            hue = v
            break
    base = mix(np.array(hue, "f"), [0.98, 0.48, 0.12], warm * 0.82)
    fine = fb(rng, x * 26, y * 26, 4)
    value = 0.48 + 0.13 * raw + 0.12 * fine + 0.15 * strand(25, 4)
    # Collarette and contraction furrows
    value += 0.48 * np.exp(-abs(b) * 59) - 0.18 * np.exp(-abs(b + 0.035) * 45)
    furrow = np.cos(122 * r + strand(28, 5) * 2 + 0.32 * fine)
    value -= (
        0.23
        * ramp((r - 0.61) * 6)
        * ramp(2 * furrow - 0.7)
        * ramp(0.5 + strand(12, 10))
    )
    value += 0.15 * strand(781, 28, w) + 0.11 * strand(45, 18, w)
    value += 0.24 * np.exp(-abs(r - p - 0.037) * 90)
    pupil = r
    if any(
        w in words.split()
        for w in (
            "cat",
            "cat's",
            "feline",
            "dragon",
            "dragon's",
            "snake",
            "slit",
            "gecko",
        )
    ):
        width = 0.13 if "dilated" not in words else 0.36
        if "dragon" in words or "snake" in words:
            width *= 0.45
        pupil = p * (abs(x) / width + (y / (0.49 + p * 0.36)) ** 2)
    elif "goat" in words or "horizontal" in words:
        pupil = p * ((x / 0.51) ** 4 + (y / 0.13) ** 4) ** 0.25
    value *= ramp((pupil - p) * 31) * ramp((0.99 - r + 0.025 * f) * 6)
    value *= 0.95 + 0.35 * y - 0.2 * x
    c = base * value[..., None] + np.array([0.015, 0.023, 0.036], "f")
    c += sat((value - 1.0) * 0.8)[..., None] * 0.49
    c = mix(c, [0.009, 0.011, 0.019], ramp((p - pupil) * 200 + 0.5))
    # Curved corneal reflection of a divided studio window
    u = x + 0.29 - 0.16 * y * y + 0.23 * y
    v = y + 0.4 + 0.19 * x * x - 0.23 * x
    refl = (
        ramp((0.187 - abs(u)) * 120)
        * ramp((0.103 - abs(v)) * 120)
        * ramp((abs(u) - 0.009) * 220)
        * ramp((abs(v) - 0.007) * 330)
    )
    if "matte" not in words:
        c += np.exp(-((u / 0.37) ** 2 + (v / 0.22) ** 2))[..., None] * [
            0.095,
            0.133,
            0.17,
        ]
        c = mix(c, [0.93, 0.98, 1], refl * 0.91)
        c += np.exp(-((x - 0.32) ** 2 + (y + 0.56) ** 2) * 1100)[..., None] * 0.85
    return c


def planet(x, y, rng, words):
    sun = "sunset" in words or "dawn" in words
    sky = [0.95, 0.37, 0.18] if sun else [0.12, 0.46, 0.62]
    top = [0.054, 0.025, 0.12] if sun else [0.012, 0.019, 0.073]
    h = 0.43
    water = y > h
    d = np.maximum(y - h, 0)
    ripple = fb(rng, x * 11, y * 255, 4)
    Y = np.where(water, 2 * h - y + ripple * (0.009 + 0.078 * d), y)
    c = mix(np.array(top, "f"), sky, sat((Y + 1) / 1.47) ** 2)
    haze = fb(rng, x * 3, Y * 4)
    c += np.exp(-abs(Y - 0.5 * x + 0.41 + 0.12 * haze) * 6)[..., None] * [
        0.115,
        0.068,
        0.15,
    ]
    atmosphere = c.copy()
    if "aurora" in words or "northern lights" in words:
        arng = np.random.default_rng(13)
        curtain = (
            noise(arng, x * 39, x * 11) * 0.21 + noise(arng, x * 145, x * 52) * 0.12
        )
        height = (
            -0.34
            + 0.21 * np.sin(4 * x)
            + 0.05 * np.sin(12 * x)
            + 0.018 * np.sin(25 * x)
        )
        veil = height - Y
        c += ((0.6 + curtain) * ramp(veil * 34) * np.exp(-abs(veil) * 5))[..., None] * [
            0.05,
            0.97,
            0.52,
        ]
    stars = rng.random(x.shape)
    c += ((stars > 0.996) * (stars - 0.996) * 190 * sat(0.4 - Y))[..., None]
    count = 2 if "two moons" in words else 1 if re.search(r"\bmoon\b", words) else 0
    for mx, my, mr in [(0.65, -0.68, 0.104), (-0.68, -0.36, 0.053)][:count]:
        xx, yy = (x - mx) / mr, (Y - my) / mr
        rr = xx * xx + yy * yy
        phase = sat(0.34 * np.sqrt(sat(1 - rr)) - 0.88 * xx - 0.22 * yy)
        moon = (
            phase[..., None] ** 0.64 * np.array([1, 0.83, 0.72])
            + 0.08 * haze[..., None]
            + c * 0.27
        )
        c = mix(c, moon, ramp((1 - rr) * 22))
    cx = -0.26 if "left" in words else 0.26 if "right" in words else 0.0
    dx = x - cx
    dy = Y + 0.26
    radius = 0.29 if "small" in words else 0.46
    R = np.hypot(dx, dy) / radius
    z = np.sqrt(sat(1 - R * R))
    slope = 0.31 if "tilted" not in words else -0.44
    u = dx * np.cos(slope) - dy * np.sin(slope)
    v = dy * np.cos(slope) + dx * np.sin(slope)
    light = sat(0.28 * z - 0.77 * dx / radius - 0.59 * dy / radius)
    q = v / radius + 0.19 * z
    turbulence = fb(rng, u * 5, q * 10, 5)
    band = q + 0.027 * turbulence + 0.014 * np.sin(12 * u + q * 7)
    stripes = fb(rng, band * 19, band * 8, 5)
    tone = [0.95, 0.56, 0.29] if sun else [0.38, 0.68, 0.95]
    for name, color in [
        ("purple", [0.67, 0.41, 0.96]),
        ("pink", [1, 0.39, 0.58]),
        ("golden", [0.99, 0.65, 0.22]),
        ("red", [0.97, 0.27, 0.13]),
    ]:
        if name in words:
            tone = color
            break
    cloud = mix(
        np.array(tone, "f") * 0.37,
        [1, 0.93, 0.81],
        sat(0.4 + 0.22 * stripes + 0.14 * turbulence),
    )
    world = cloud * (0.04 + 0.95 * light**0.67)[..., None] + atmosphere * 0.47
    rim = np.exp(-np.abs(R - 1) * 38) * (0.18 + light)
    c = mix(c, world, ramp((1 - R) * 340))
    c += rim[..., None] * [0.38, 0.63, 0.89]
    # Tilted annulus, with the far half occluded and a cast shadow.
    rho = np.hypot(u, v / 0.208) / radius
    density = 0.63 + 0.17 * noise(rng, rho * 229, 0 * rho) + 0.15 * np.cos(rho * 61)
    alpha = sat(density) * ramp((rho - 1.28) * 13) * ramp((2.35 - rho) * 28)
    alpha *= ramp((abs(rho - 1.97) - 0.027) * 130) * ramp(
        (abs(rho - 2.22) - 0.01) * 160
    )
    alpha *= np.where(v > 0, 1.0, ramp((R - 1) * 330))
    ring = mix(
        np.array([0.98, 0.86, 0.72], "f"),
        [0.085, 0.08, 0.15],
        ramp((u - 0.13) * 7) * ramp((-v + 0.03) * 25),
    )
    if "without rings" not in words:
        c = mix(c, ring, alpha)
    glow = np.exp(-abs(Y - h) * 6)
    c += glow[..., None] * np.array([0.52, 0.33, 0.16] if sun else [0.34, 0.3, 0.25])
    for j in range(4):
        ridge = fb(rng, x * (3 + j), x * 1.5, 7)
        edge = 0.28 + 0.054 * j + 0.035 * ridge - (0.14 + 0.03 * j) * abs(x) ** 2
        rock = np.array([0.042, 0.054, 0.104], "f") * (1 - j * 0.22) + np.array(
            sky
        ) * 0.27 * (3 - j)
        c = mix(c, rock, ramp((Y - edge) * 380))
    c *= np.where(water, 0.57 + 0.14 * ripple, 1)[..., None]
    c += np.where(water, sat(ripple - 1) * np.exp(-abs(x + 0.25) * 3) * 0.48, 0)[
        ..., None
    ] * [1, 0.78, 0.58]
    return c


def draw(text, seed, size):
    words = text.lower()
    if re.search(r"\b(?:iris|pupil|eye)\b", words) and re.search(
        r"\b(?:flower|petals?|bloom)\b", words
    ):
        from .macro import render

        return render(text, seed, size, style="night")
    painter = (
        iris
        if re.search(r"\b(iris|pupil|eye)\b", words)
        else planet
        if re.search(r"\b(planet|saturn|gas giant)\b", words)
        else None
    )
    if not painter:
        return None
    rng = np.random.default_rng(int(seed) % (2**64))
    axis = np.linspace(-1, 1, size, dtype="f")
    x, y = np.meshgrid(axis, axis)
    c = painter(x, y, rng, words)
    c *= sat(1.13 - 0.24 * (x * x + y * y))[..., None]
    c += 0.012 * rng.standard_normal(x.shape, dtype="f")[..., None]
    recipe = dict(text=text, seed=seed, size=size, style="night")
    return Image(
        (sat(c) * 255 + 0.5).astype("uint8"),
        {"night": {"recipe": recipe, "kind": painter.__name__}},
        ["night: " + painter.__name__],
        packed=True,
    )
