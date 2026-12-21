"""Glass studies. Trace parallel rays through both interfaces of a solid ball."""

import re
import numpy as np
from scipy.ndimage import gaussian_filter
from .canvas import Image
from .fields import ramp, sat, fb, mix
from .ornament import parse, sample, lookup

BALL = r"(?:glass|crystal) (?:marbles?|spheres?|balls?|orbs?|paperweights?)"


def plan(text):
    words = text.lower().strip(" .")
    if not re.search(r"\b" + BALL + r"\b", words):
        return []
    words = re.sub(
        r"\s+on (?:a |the )?(?:wooden |dark |black |polished )?(?:table|wood|slate|desk)$",
        "",
        words,
    )
    words = re.sub(
        r"(" + BALL + r") with (?:an? )?(.+?) inside\b", r"\1 containing \2", words
    )
    pieces = re.split(
        r"\b(?:next to|beside|and|to the left of|to the right of)\b(?=[^,]*?\b"
        + BALL
        + r"\b)",
        words,
    )
    balls = []
    for phrase in pieces:
        p = parse(phrase, inside=True)
        if not re.fullmatch(
            r"(?:a |an |one |two |three |[123] )?(?:(?:amber|blue|green|clear|pink|smoky) )?"
            + BALL,
            p.host,
        ):
            return []
        quantity = {"two": 2, "three": 3, "2": 2, "3": 3}.get(p.host.split()[0], 1)
        if (
            re.search(r"\b(beside|next to|to the left of|to the right of)\b", p.design)
            and "miniature" not in p.design
        ):
            return []
        balls.extend([p] * quantity)
    if len(pieces) > 1 and "to the right of" in words:
        balls.reverse()
    return balls if len(balls) <= 3 else []


def environment(x, y, rng, wood):
    # Out-of-focus light discs above a shallow plane. Keep the set fixed on prompt edits.
    f = fb(rng, x * 2, y * 2, 4)
    c = np.array([0.025, 0.035, 0.056], "f") + sat(
        0.37 + 0.19 * f - 0.18 * x + 0.18 * y
    )[..., None] * [0.09, 0.32, 0.35]
    for i in range(48):
        u, v = rng.uniform(-1.24, 1.2), rng.uniform(-1.15, 0.27)
        rad = rng.uniform(0.017, 0.153)
        if abs(u) < 0.4 and v > -0.62:
            continue
        d = np.hypot(x - u, y - v) / rad
        glow = 0.12 * np.exp(-d * d * 0.35) + ramp((1.35 - d) * 1.65) * (
            0.32 + 0.31 * d
        )
        c += (
            glow[..., None]
            * rng.uniform(0.12, 1.06)
            * ([1, 0.54, 0.19] if i % 3 else [0.22, 0.7, 1])
        )
    grain = fb(rng, x * 6, y * 73 if wood else y * 10, 4)
    grain += 0.28 * rng.normal(size=x.shape).astype("f")
    ground = np.array([0.41, 0.22, 0.1] if wood else [0.12, 0.185, 0.21], "f")
    plane = ground * (1.13 + 0.15 * grain + 0.43 * f)[..., None] + 0.032
    plane += np.exp(-((x + 0.72) ** 2 * 4 + ((y - 0.38) * 8) ** 2))[..., None] * [
        0.46,
        0.35,
        0.18,
    ]
    return mix(c, plane, ramp((y - 0.18) * 8))


def rays(u, v, index):
    """Return front normal, ray at the equator, exit normal and outgoing direction."""
    z = np.sqrt(sat(1 - u * u - v * v))
    # Snell's law at the air/glass boundary. d_in=(0,0,-1).
    ratio = 1 / index
    cos_t = np.sqrt(sat(1 - ratio * ratio * (1 - z * z)))
    bend = ratio * z - cos_t
    tx, ty, tz = u * bend, v * bend, z * bend - ratio
    qx, qy = u - z * tx / tz, v - z * ty / tz
    # Distance to the second root of |n+t*d|^2=1.
    bx, by, bz = u + 2 * cos_t * tx, v + 2 * cos_t * ty, z + 2 * cos_t * tz
    bend = index * cos_t - z
    dx, dy, dz = index * tx - bend * bx, index * ty - bend * by, index * tz - bend * bz
    return z, (qx, qy), (bx, by, bz), (dx, dy, dz)


def ball(u, v, p, seed, background, cx, cy, radius):
    from scipy.ndimage import map_coordinates

    r = np.hypot(u, v)
    idx = 1.61 if "crystal" in p.host else 1.51
    z, (qx, qy), (bx, by, bz), (dx, dy, dz) = rays(u, v, idx)
    # Project outgoing rays onto a distant angular backdrop.
    angle = np.arctan2(np.hypot(dx, dy), -dz) / np.maximum(r, 0.00001)
    U = cx + radius * bx - angle * u * 1.15
    V = cy + radius * by - angle * v * 1.15
    coords = [(t + 1) * 0.5 * (len(background) - 1) for t in (V, U)]
    through = np.stack(
        [
            map_coordinates(ch, coords, order=1, mode="reflect")
            for ch in np.moveaxis(background, -1, 0)
        ],
        -1,
    )
    through *= 0.54 + 0.34 * z[..., None]
    through += np.exp(-(((r - 0.895) / 0.036) ** 2))[..., None] * [0.17, 0.23, 0.24]
    if p.design:
        chart = sample(
            p.design, seed, max(128, min(1120, round(radius * len(background))))
        )
        scenic = chart[2][0] in ("planet", "miniature")
        scale = (
            0.647 if scenic else 0.485 if chart[2][0] in ("iris", "section") else 0.54
        )
        ink, a = lookup(chart, qx / scale, qy / scale)
        if scenic:
            feather = ramp((0.893 - r) * 5.8)
            a *= feather
            ink *= feather[..., None]
        through = through * (1 - a[..., None]) + ink * (0.90 + 0.19 * z[..., None])
        # Colored internal reflection at the far rim.
        ghost, _ = lookup(chart, -u * 0.78, -v * 0.78)
        through += ghost * (0.38 * np.exp(-(((r - 0.876) / 0.043) ** 2)))[..., None]
    tint = np.array([0.96, 0.99, 1.0], "f")
    for name, coeff in {
        "amber": [1, 0.7, 0.32],
        "blue": [0.37, 0.73, 1],
        "green": [0.41, 0.98, 0.72],
        "pink": [1, 0.48, 0.67],
        "smoky": [0.62, 0.65, 0.74],
    }.items():
        if name in p.host:
            tint = np.array(coeff, "f")
    # Schlick reflection and highlights from a softbox, window and strip light.
    rx, ry, rz = 2 * u * z, 2 * v * z, 2 * z * z - 1
    f0 = ((idx - 1) / (idx + 1)) ** 2
    fresnel = f0 + (1 - f0) * (1 - z) ** 5
    reflected = np.array([0.16, 0.21, 0.27]) + ramp(-ry * 2)[..., None] * [
        0.45,
        0.58,
        0.64,
    ]
    reflected += np.exp(-(((ry - 0.37) / 0.16) ** 2))[..., None] * [0.89, 0.56, 0.25]
    pane = (
        ramp((0.228 - abs(rx + 0.60)) * 60)
        * ramp((0.164 - abs(ry + 0.59)) * 75)
        * ramp(rz * 6)
    )
    pane *= ramp((abs(rx + 0.60) - 0.012) * 130) * ramp((abs(ry + 0.59) - 0.009) * 150)
    lamp = np.exp(-(((rx - 0.77) / 0.061) ** 2) - ((ry + 0.39) / 0.32) ** 4) * ramp(
        rz * 6
    )
    reflected += (pane * 7.3 + lamp * 9)[..., None] * [0.91, 0.97, 1.0]
    c = mix(through * tint, reflected, fresnel)
    c += np.exp(-((u + 0.345) ** 2 + (v + 0.34) ** 2) * 19)[..., None] * [
        0.057,
        0.071,
        0.092,
    ]
    c += (
        np.exp(-(((r - 0.966) / 0.013) ** 2))[..., None]
        * (0.32 + 0.26 * v)[..., None]
        * tint
    )
    c += np.exp(-((u - 0.28) ** 2 + (v - 0.838) ** 2) * 76)[..., None] * [
        0.58,
        0.39,
        0.17,
    ]
    # Sparse tiny inclusions in the periphery, fixed for a given seed.
    rng = np.random.default_rng([seed % 2**32, 402])
    for _ in range(20):
        a = rng.uniform(0, 2 * np.pi)
        rho = rng.uniform(0.65, 0.931)
        sz = rng.uniform(0.002, 0.014)
        near = (abs(u - rho * np.cos(a)) < sz * 1.8) & (
            abs(v - rho * np.sin(a)) < sz * 1.8
        )
        du = (u[near] - rho * np.cos(a)) / sz
        dv = (v[near] - rho * np.sin(a)) / sz
        ring = np.exp(-9 * (np.hypot(du, dv) - 0.86) ** 2)
        c[near] += (
            (dv * 0.35 + 0.05) * ring
            + 0.7 * np.exp(-12 * ((du + 0.31) ** 2 + (dv + 0.39) ** 2))
        )[:, None]
    return c


def caustic(size, index):
    """Trace a parallel beam through the sphere onto the tabletop.
    Rays in a circular bundle are rotated to a high side light, then binned.
    """
    side = max(140, min(420, size))
    axis = np.linspace(-0.995, 0.995, side, dtype="f")
    u, v = np.meshgrid(axis, axis)
    valid = u * u + v * v < 0.995
    _, _, exit_point, ray = rays(u[valid], v[valid], index)
    # The ray tracer faces +Z. Rotate -Z into the incident light direction.
    light = np.array([0.56, 0.75, 0.35], "f")
    light /= np.linalg.norm(light)
    ex = np.array([light[1], -light[0], 0], "f")
    ex /= np.linalg.norm(ex)
    ey = np.cross(-light, ex)
    mat = np.stack([ex, ey, -light], axis=1)
    x, y, z = mat @ np.stack(exit_point)
    dx, dy, dz = mat @ np.stack(ray)
    t = (1 - y) / np.maximum(dy, 1e-5)
    # Slightly elevated orthographic view of the table.
    a = x + dx * t
    b = (z + dz * t) * 0.205 - 0.022
    bins = np.histogram2d(b, a, bins=(128, 384), range=[[-0.5, 0.5], [-1, 2]])[0]
    energy = gaussian_filter(bins, 1.7) * (240 / side) ** 2
    return 1 - np.exp(-energy * 0.082)


def render(text, seed, size, variation, balls):
    axis = np.linspace(-1, 1, size, dtype="f")
    x, y = np.meshgrid(axis, axis)
    rng = np.random.default_rng(seed % 2**64)
    bg = environment(x, y, rng, "wood" in text.lower())
    c = bg.copy()
    layout = {
        1: [(0, -0.045, 0.732)],
        2: [(-0.48, 0.113, 0.466), (0.48, 0.113, 0.466)],
        3: [(0, -0.304, 0.398), (-0.44, 0.304, 0.42), (0.44, 0.304, 0.42)],
    }[len(balls)]
    from scipy.ndimage import map_coordinates

    for p, (cx, cy, rad) in zip(balls, layout):
        u, v = (x - cx) / rad, (y - cy) / rad - 1
        shadow = np.exp(-((u - 0.24) ** 2 * 1.2 + v * v * 38))
        c *= 1 - 0.85 * shadow[..., None]
        flux = caustic(int(size * rad), 1.61 if "crystal" in p.host else 1.51)
        light = map_coordinates(flux, [(v + 0.5) * 128, (u + 1) * 128], order=1)
        c += light[..., None] * [1.06, 0.74, 0.38]
        c *= 1 - 0.86 * np.exp(-17 * u * u - 580 * v * v)[..., None]
    for i, (p, (cx, cy, rad)) in enumerate(zip(balls, layout)):
        u, v = (x - cx) / rad, (y - cy) / rad
        d = np.hypot(u, v)
        ix = d < 1.01
        col = ball(u[ix], v[ix], p, seed + i, bg, cx, cy, rad)
        c[ix] = mix(c[ix], col, ramp((1 - d[ix]) * size * rad * 0.48 + 0.5))
    # The polished tabletop reflects the lower part of each sphere.
    for cx, cy, rad in layout:
        lines = np.flatnonzero((y[:, 0] > cy + rad) & (y[:, 0] < cy + 1.46 * rad))
        if not len(lines):
            continue
        u, v = (x[lines] - cx) / rad, (y[lines] - cy) / rad - 1
        sample_y = (cy + rad * (1 - v * 1.5) + 1) * (size - 1) / 2
        sample_x = (x[lines] + 1) * (size - 1) / 2
        reflected = np.stack(
            [
                map_coordinates(ch, [sample_y, sample_x], order=1)
                for ch in np.moveaxis(c, -1, 0)
            ],
            axis=-1,
        )
        weight = 0.43 * np.exp(-5 * v) * ramp((1 - u * u - (1 - v * 1.5) ** 2) * 18)
        c[lines] = mix(c[lines], gaussian_filter(reflected, (1.4, 1.4, 0)), weight)
    c += 0.108 * gaussian_filter(
        np.maximum(c - 0.65, 0), (size * 0.011, size * 0.011, 0)
    )
    c *= sat(1.13 - 0.28 * (x * x + y * y))[..., None]
    c += rng.normal(0, 0.006, x.shape)[..., None]
    recipe = dict(text=text, seed=seed, size=size, variation=variation, style="surface")
    layers = [("glass", p.design, False) for p in balls]
    trace = ["optics: two refracting interfaces per sphere"] + [
        "glass: " + (p.design or "clear") for p in balls
    ]
    return Image(
        (sat(c) * 255 + 0.5).astype("uint8"),
        {"surface": dict(recipe=recipe, layers=layers, layout=layout)},
        trace,
        packed=True,
    )
