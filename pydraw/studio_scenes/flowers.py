"""A curved stem, phyllotactic florets and two rings of petals. In the garden or in a vase."""

import numpy as np

from .drawing import F, blur, mix, rgb, sstep, tint
from .landscape import Pen
from . import tabletop, woodland


def blade(pen, root, tip, width, color, bend=0.0):
    """A lanceolate petal with a curled tip, central vein and translucent edges."""
    x, y = root
    dx, dy = tip[0] - x, tip[1] - y
    length = np.hypot(dx, dy)
    a, b = dy / length, -dx / length
    t = np.linspace(0, 1, 21)
    line_x = x + dx * t + a * bend * np.sin(t * np.pi)
    line_y = y + dy * t + b * bend * np.sin(t * np.pi)
    w = width * np.maximum(0, np.sin(t * np.pi)) ** 0.83 * (0.57 + 0.82 * t)
    axis = list(zip(line_x, line_y))
    for side in (1, -1):
        for f, c in ((1, 1.13), (0.76, 0.94), (0.52, 0.85)):
            k = side * f
            pen.poly(
                axis + list(zip(line_x + a * w * k, line_y + b * w * k))[::-1], color * (c + 0.126 * side)
            )
    pen.line(axis, color * 1.07, width * 0.056)


def bloom(img, item, center, radius, rng):
    pen = Pen(img)
    x, y = center
    name = item.get("word", "")
    sunflower = "sunflower" in name
    daisy = "dais" in name
    base = "ffbb13" if sunflower else "fffce5" if daisy else "ff5341"
    color = tint(item["color"] if item.get("color_explicit") else None, base)
    if "tulip" in name:
        for i in (0, 2, 1):
            offset = (i - 1) * 0.61 * radius
            tip = x + offset, y - radius * 0.89 + abs(offset) * 0.36
            blade(
                pen,
                (x, y + radius * 0.82),
                tip,
                radius * 0.42,
                color * (0.77 if i != 1 else 1.14),
                offset * 0.43,
            )
        return pen.array()
    n = 29 if sunflower else 18 if daisy else 11
    size = 0.435 if sunflower else 0.243
    squash = rng.uniform(0.8, 1.0)
    tilt = rng.uniform(-0.172, 0.172)
    for j in range(n * 2):
        # Staggered, irregular whorls of ray florets.
        angle = 2 * np.pi * j / n + 0.124 * (j >= n) + rng.normal(0, 0.046)
        unit = np.cos(angle), np.sin(angle)
        length = (1 if j < n else 0.886) * rng.uniform(0.911, 1.12)
        tip_x = x + radius * unit[0] * length
        tip_y = y + radius * (unit[1] * squash + tilt * unit[0]) * length
        light = 0.85 + 0.139 * (j >= n) + rng.uniform(-0.063, 0.062) - 0.126 * unit[1]
        blade(
            pen, center, (tip_x, tip_y), radius * 3.97 / n, color * light, radius * rng.uniform(-0.188, 0.044)
        )
    img = pen.array()
    v, u = (np.indices(img.shape[:2], dtype=F) + 0.5) / pen.n
    r = np.hypot(u - x, (v - y - tilt * (u - x)) / squash) / radius
    img *= 1 - 0.32 * sstep(size + 0.342, size - 0.054, r)[..., None]
    core = rgb("341614") if sunflower else rgb("c95015")
    img = mix(img, core, sstep(size + 0.017, size - 0.017, r))
    pen = Pen(img)
    # Seeds emerge in paired spirals at the golden angle.
    count = 1364 if sunflower else 265
    for j in range(count):
        a = j * 2.3999632297
        d = np.sqrt((j + 0.31) / count)
        cx = x + radius * size * d * np.cos(a)
        cy = y + radius * size * d * (squash * np.sin(a) + tilt * np.cos(a))
        seed_radius = radius * size * 0.94 / np.sqrt(count)
        amount = 0.14 + 0.49 * d**3 + rng.uniform(-0.124, 0.194)
        fill = mix(core, rgb("ef9230") if sunflower else rgb("ffd942"), amount)
        pen.oval(cx, cy, seed_radius, seed_radius, fill)
        pen.oval(
            cx - seed_radius * 0.3,
            cy - seed_radius * 0.49,
            seed_radius * 0.36,
            seed_radius * 0.32,
            fill * 1.16,
        )
    return pen.array()


def render(st):
    stems = [e for e in st.items("flower") for _ in range(e["count"])]
    count = len(stems)
    vase = st.items("vase")
    st.notes.update(flowers=count, vase=bool(vase))
    rng = st.rng(860)
    if vase:
        item = tabletop.Item(
            0, "vase", tint(vase[0].get("color") if vase[0].get("color_explicit") else None, "1758ac")
        )
        item.x, item.scale = 0.5, 0.091
        floor = 0.854
        img, _ = tabletop.room(st, [item], floor)
        img = (
            np.array(
                tabletop.grade(np.maximum(img, 0), np.zeros(st.shape, F), aperture=0, seed=st.seed % 2**32), F
            )
            / 255
        )
        layer = Pen(img)
        coordinates = (0.5, 0.551)
    else:
        layer = Pen(woodland.backdrop(st))
        coordinates = (0.485, 1.104)
    heads = []
    for k, flower in enumerate(stems):
        t = (k - (count - 1) * 0.5) / (max(count - 1, 1))
        x = 0.5 + (0.62 if count > 3 else 0.461) * t + rng.uniform(-0.032, 0.032)
        y = (
            0.261
            if count == 1
            else 0.174 + 0.163 * abs(t) + 0.097 * ((k + 1) % 2) + rng.uniform(-0.025, 0.025)
        )
        if count == 2:
            y -= 0.011
        if not vase:
            y += 0.171
        w = min(0.217, 0.239 / count**0.48) * (1 if vase else 1.27)
        if count > 3:
            w *= 0.94
            y += 0.037 * (-1) ** k * np.sin(k * 4.28)
        heads.append(((x, y), w, flower))
        length = coordinates[1] - y
        u = np.linspace(0, 1, 36)
        bend = rng.uniform(-0.064, 0.064)

        def stem(t):
            return coordinates[0] + (x - coordinates[0]) * t + bend * np.sin(t * np.pi), coordinates[
                1
            ] - length * t

        sx, sy = stem(u)
        layer.line(list(zip(sx, sy)), rgb("203f26"), w * 0.103)
        layer.line(list(zip(sx - w * 0.024, sy)), rgb("819032"), w * 0.046)
        for i in range(2):
            sign = (-1) ** (k + i) * (-1 if x > 0.5 else 1)
            if count > 1:
                sign = np.sign(x - 0.5)
            root = stem(0.13 + 0.22 * i)
            tip = (root[0] + sign * w * rng.uniform(0.68, 1.21), root[1] + rng.uniform(-0.027, 0.064))
            blade(layer, root, tip, w * 0.227, rgb("4a6e28"), sign * w * 0.249)
    img = layer.array()
    if vase:
        idx, z, normals, xyz, parts = tabletop.cast(st, item, floor)
        surface = tabletop.shade(st, item, xyz, parts, normals, z, [item], st.x[idx])
        layer = np.zeros_like(img)
        layer[idx] = surface
        lit = (
            np.asarray(
                tabletop.grade(np.maximum(layer, 0), np.zeros(st.shape, F), aperture=0, seed=st.seed % 2**32),
                F,
            )
            / 255
        )
        select = ~((xyz[1] > 3.18) & (xyz[2] < 0))
        i, j = (a[select] for a in idx)
        img[i, j] = lit[i, j]
    for center, w, flower in sorted(heads, key=lambda h: h[0][1]):
        img = bloom(img, flower, center, w, rng)
    return blur(img, 0.327)
