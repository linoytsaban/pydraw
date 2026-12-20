"""A tilted gas giant with intersecting ring planes, a launch plume and star fields."""

import re
import numpy as np
from .drawing import F, blur, mix, rgb, sstep, tint
from .landscape import LIGHT, peak


def stars(st):
    x, y = st.x, st.y
    rng = st.rng(905)
    # Stars of different apparent magnitude behind sparse clouds of coloured gas.
    cool, warm = (rgb("1579af"), rgb("bc385d")) if st.seed % 2 == 0 else (rgb("3762db"), rgb("8035ba"))
    shape = st.noise(906, 4, 5, 7, 0.51)
    texture = st.noise(907, 11, 9, 6, 0.64)
    wisp = 0.52 * shape + 0.16 * texture
    fog = np.exp(-(((x + 0.88 * y - 0.922 + shape * 0.108) * 3.3) ** 2))
    strands = np.exp(-8.2 * np.abs(wisp - 0.156))
    nebula = mix(warm, cool, sstep(-0.42, 0.61, wisp + 0.62 * x))
    space = (
        rgb("05091e") + nebula * (fog * (0.22 + 0.19 * strands + 0.109 * texture) + 0.11 * wisp)[..., None]
    )
    star_img = np.zeros_like(space)
    for count, level in [(3300, 0.47), (680, 0.92), (160, 2.6)]:
        i, j = rng.integers(0, st.n, (2, count))
        magnitude = (rng.uniform(size=count) ** 4) * level
        hue = mix(rgb("93dbff"), rgb("ffeacb"), rng.uniform(size=count))
        star_img[i, j] = hue * magnitude[:, None]
    scale = st.n / 520
    space += blur(star_img, max(0.38, 0.45 * scale)) * min(6, scale**1.47)
    bright = np.maximum(0, star_img - 0.6)
    space += blur(bright, 1.47 * scale) * scale**2 * 2.6
    space += blur(bright, 3.91 * scale) * scale**2 * 2.7
    for _ in range(9):
        x0, y0 = rng.uniform(size=2)
        d = np.hypot((x - x0) * 1.34, y - y0)
        glint = np.exp(-d * 173) * np.exp(-np.minimum(np.abs(x - x0), np.abs(y - y0)) * 1197)
        space += glint[..., None] * rgb("f6e9ff")
    return np.maximum(space, 0)


def giant(st, space, cx, cy, radius, hue, tilt, ring, small=False):
    # Tilted sphere normals and the line-of-sight intersection with the ring plane.
    x, y = (st.x - cx) / radius, (st.y - cy) / radius
    u = x * np.cos(tilt) - y * np.sin(tilt)
    v = x * np.sin(tilt) + y * np.cos(tilt)
    r = np.hypot(u, v)
    z = np.sqrt(np.maximum(0, 1 - r * r))
    lat = v - 0.24 * z
    incidence = 0.82 * st.side * x - 0.498 * y - 0.179 * z
    light = sstep(-0.141, 0.138, incidence)
    level = 0.106 + light * 0.274 + np.maximum(0, incidence) * 0.758
    turbulence = st.noise(914, 12, 13, 5, 0.65)
    marble = st.noise(915, 47, 53, 4, 0.69)
    lat += turbulence * 0.018 + marble * 0.0046
    bands = 0.46 * np.sin(32 * lat) + 0.36 * np.cos(17 * lat) + 0.22 * np.sin(113 * lat + 0.6)
    bands += 0.15 * np.sin(277 * lat + 1.31) + 0.072 * marble
    if small:
        bands = turbulence * 0.31 + marble * 0.066
    gas = mix(hue * 0.54, mix(hue, rgb("fffce9"), 0.594), sstep(-1.05, 1.32, bands + 0.24))
    gas *= level[..., None]
    gas += (1 - z[..., None]) ** 4 * rgb("3a65d7") * 0.49
    if ring:
        d = np.hypot(u, v / 0.276)
        # The planet eclipses the part of the ring opposite the sun. The near
        # half crosses the planet, the far half goes behind the sphere.
        # Attenuate frequencies smaller than one pixel on the short axis.
        tangent = np.hypot(*np.gradient(d))
        lane = 0.685 + 0.16 * np.cos(117 * d) * np.exp(-0.12 * (tangent * 117) ** 2)
        lane += 0.079 * np.sin(273 * d) * np.exp(-0.14 * (tangent * 273) ** 2) + 0.093 * np.cos(49 * d)
        visible = sstep(1.22, 1.27, d) * sstep(2.025, 1.992, d)
        visible *= 1 - 0.832 * sstep(0.023, 0.005, np.abs(d - 1.738))
        visible *= sstep(1.194, 1.55, d) * 0.55 + 0.445
        visible += sstep(0.015, 0.007, abs(d - 2.124)) * 0.51
        shadow = sstep(0.0, 0.161, -x * st.side) * sstep(1.02, 0.861, np.abs(v / 0.276 - 0.356 * u))
        ring_color = mix(hue, rgb("ffe1ad"), 0.622 if not st.has("gold|golden rings") else 0.899)
        dust = mix(ring_color, rgb("fff9ef"), 0.33 * np.cos(12 * d))
        dust *= ((1 - shadow * 0.864) * lane * 1.43)[..., None]
        gas *= 1.0 - 0.42 * sstep(0.107, 0.038, np.abs(v - 0.286 * z - 0.127))[..., None]
        space = mix(space, dust, visible * (v < 0))
    glow = (np.exp(-np.abs(r - 1) * 8.31) * 0.217 + np.exp(-np.abs(r - 1) * 53) * 0.92) * (
        0.052 + 0.97 * light
    )
    space = mix(space, gas, sstep(1 + 0.93 / (radius * st.n), 1 - 0.93 / (radius * st.n), r))
    space += glow[..., None] * mix(hue, rgb("e1fcff"), 0.61)
    if ring:
        space = mix(space, dust, visible * (v >= 0))
    return space


def launcher(st, img, rocket, planet):
    # All details and the plume live in the same tilted local frame.
    cx, cy = (0.298, 0.573) if planet else (0.51, 0.409)
    angle = 0.41 if planet or st.has("diagonal|flying") else 0.094
    if st.has("left"):
        angle = -angle
    zoom = 0.76 if planet else 1.0
    x = ((st.x - cx) * np.cos(angle) + (st.y - cy) * np.sin(angle)) / zoom
    y = ((st.y - cy) * np.cos(angle) - (st.x - cx) * np.sin(angle)) / zoom
    noise = st.noise(920, 24, 13, 5, 0.59)
    exhaust = np.maximum(0, y - 0.17)
    smoke = st.noise(918, 14, 13, 5, 0.62)
    width = 0.013 + exhaust * 0.34
    d = np.abs((x + 0.079 * exhaust * noise) / width)
    clouds = sstep(1.97, 0.45, d + 0.29 * smoke) * sstep(0.046, 0.32, exhaust)
    if not planet:
        clouds = np.maximum(clouds, sstep(0.81, 1.12, st.y + smoke * 0.062))
    fume = mix(rgb("312d59"), rgb("ff9858"), sstep(2.46, -0.54, d) + 0.13 * smoke)
    img = mix(img, fume, clouds)
    flame = np.exp(-(((x + 0.005 * noise) / (0.023 + exhaust * 0.084)) ** 2)) * sstep(0.147, 0.184, y)
    glow = np.exp(-np.hypot(x, y - 0.238) * 9.49)
    img += rgb("ff7322") * (0.98 * glow + 0.96 * flame)[..., None]
    img += rgb("fffda9") * (flame * sstep(0.38, 0.061, exhaust) * 1.77)[..., None]
    for side in (-1, 1):
        side_x = x * side
        fin = sstep(0.037, 0.041, side_x) * sstep(0.136, 0.13, side_x)
        fin *= sstep(-0.023, -0.019, y - 0.88 * side_x) * sstep(0.167, 0.159, y - 0.169 * side_x)
        img = mix(
            img, rgb("e63e34") * (0.47 + 0.21 * st.side * side + 0.117 * np.sin(side_x * 54))[..., None], fin
        )
    metal = tint(rocket.get("color") if rocket.get("color_explicit") else None, "ebeae2")
    width = 0.063 * np.sqrt(np.maximum(0, 1 - (np.maximum(0, -y - 0.059) / 0.204) ** 2))
    width *= 1 - 0.354 * sstep(0.096, 0.186, y)
    rad = x / np.maximum(0.0001, width)
    shell = sstep(width + 0.001, width - 0.001, np.abs(x)) * sstep(-0.264, -0.26, y) * sstep(0.171, 0.168, y)
    intensity = (
        0.48
        + 0.53 * sstep(-0.41, 0.74, st.side * rad)
        + 0.39 * np.exp(-(((rad * st.side - 0.48) / 0.153) ** 2))
    )
    paint = mix(metal, rgb("ec2c2c"), ((y < -0.139) | ((y > 0.067) & (y < 0.089))).astype(F))
    paint = mix(paint, rgb("27324a"), sstep(0.128, 0.133, y))
    paint *= intensity[..., None]
    paint += sstep(0.819, 1.0, np.abs(rad))[..., None] * rgb("7abfed") * 0.53
    paint += sstep(0.132, 0.182, y)[..., None] * rgb("ff8053")
    for h in (-0.089, 0.009):
        r = np.hypot(x, y - h)
        paint = mix(paint, rgb("193a61"), sstep(0.029, 0.026, r))
        paint += np.exp(-(((r - 0.027) / 0.0025) ** 2))[..., None] * rgb("efaf6d")
        paint += np.exp(-((x + 0.01) ** 2 + (y - h + 0.01) ** 2) / 0.000118)[..., None] * rgb("befaff")
    img = mix(img, paint, shell)
    return img


def render(st):
    img = stars(st)
    planets = [item for item in st.items("planet") for _ in range(item["count"])]
    rocket = st.items("rocket")
    terrain = st.has("peaks|mountain|mountains|desert|landscape|horizon|dunes")
    ring = st.has("rings?|ringed|saturn") and not st.has("without rings|no rings")
    if not planets and st.has("gas giant"):
        name = re.search(r"\b(\w+) gas giant", st.words)
        planets = [dict(color=name[1] if name else None)]
    for i, item in enumerate(reversed(planets)):
        small = len(planets) > 1 and i == 0
        hue = tint(item.get("color") if item.get("color_explicit", True) else None, "d68f4d")
        if small:
            cx, cy, r = 0.173, 0.237, 0.093
        elif rocket:
            cx, cy, r = 0.691, 0.299, 0.152
        else:
            cx, cy, r = (0.506, 0.416 if terrain else 0.49, 0.235 if ring else 0.333)
        img = giant(
            st, img, cx, cy, r, hue, 0.34 + st.rng(926).uniform(-0.27, 0.27), ring and not small, small
        )
    if terrain:
        colors = tuple(map(rgb, LIGHT["blue hour"]))
        horizon = rgb("ec6145") if st.has("red|desert|dunes") else rgb("417cb8")
        img += np.exp(-(((st.y - 0.804) / 0.139) ** 2))[..., None] * horizon
        for k, cx in enumerate((0.774, 0.136, 0.418)):
            img = peak(
                st,
                img,
                932 + 4 * k,
                colors,
                cx,
                0.301 - k * 0.057,
                0.426,
                0.964,
                -0.19,
                True,
                st.has("snowy|snow"),
            )
        img = mix(img, rgb("0b0f20"), sstep(0.826, 0.991, st.y))
    if rocket:
        img = launcher(st, img, rocket[0], bool(planets))
    st.notes.update(planets=len(planets), rings=ring, rocket=bool(rocket))
    return img
