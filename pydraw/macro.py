"""Wave 22. Growth coordinates generate shape, pigment and relief independently of finish."""

import re
import numpy as np

from .fields import sat, ramp, mix, fibres, fb, noise
from .coatings import color, finish, material, wet, dew
from .canvas import Image

TAU = 2 * np.pi


def bloom(x, y, rng, words):
    iris = "iris" in words
    sun = "sunflower" in words
    daisy = "daisy" in words
    poppy = "poppy" in words
    n = 3 if iris else 32 if sun else 17 if daisy else 5 if poppy else 13
    for i, key in enumerate(
        [
            "three",
            "four",
            "five",
            "six",
            "seven",
            "eight",
            "nine",
            "ten",
            "eleven",
            "twelve",
        ],
        3,
    ):
        if re.search(rf"\b({key}|{i})[ -]petal", words):
            n = i
            break
    pigment = color(
        words,
        [0.47, 0.19, 0.93]
        if iris
        else [1, 0.57, 0.012]
        if sun
        else [0.98, 0.92, 0.8]
        if daisy
        else [0.93, 0.056, 0.12],
    )
    core = 0.397 if sun else 0.205 if daisy else 0.16 if not iris else 0.105
    r = np.hypot(x, y)
    a = np.arctan2(y, x)
    drift = rng.uniform(-0.16, 0.16)
    field = fb(rng, x * 7, y * 7, 4)
    col = np.zeros(x.shape + (3,), "f")
    height = np.zeros_like(r)
    mask = np.zeros_like(r)
    layers = 1 if "petal" in words else 2 if sun or iris or poppy else 1 if daisy else 4
    for k in range(layers):
        # Evaluate only the nearest petal in each whorl. Local angle drives ribs.
        phase = (
            a + drift + 0.045 * np.sin(5 * r + k) + 0.013 * field
        ) * n / TAU + k * 0.45
        t = phase - np.floor(phase + 0.5)
        length = (
            (0.966 - 0.48 * k / layers)
            + 0.046 * np.sin(np.round(phase) * TAU * 3 / n + 1.6 * k)
            + field * 0.012
        )
        u = (r - core * 0.45) / (length - core * 0.45)
        width = (0.51 if sun else 0.485 if daisy else 0.59) * (
            0.46 + 0.58 * sat(np.sin(np.pi * sat(u))) ** 0.6
        )
        if iris or poppy:
            width = 0.49 - 0.28 * sat(u) ** 5 + 0.1 * u
        rel = t / np.maximum(width, 0.13)
        d = 1 - rel**2 - (u ** (4 if sun else 7))
        inside = ramp(d * 45) * ramp((1 - u) * 180)
        w, streak = fibres(rng, t * 0.95 + 0.28 * u * rel, u)
        ribs = np.sin(rel * 16 + 4 * u + w * 10)
        fold = 0.36 + 0.54 * sat(d) ** 0.4 + 0.08 * ribs + 0.039 * streak
        lum = fold * (0.36 + 0.8 * sat(u) ** 0.77) + 0.18 * ramp((u - 0.85) * 7)
        petal = (
            pigment * lum[..., None]
            + (0.19 * sat(u) ** 4 + 0.045 * streak + 0.07 * sat(ribs))[..., None]
        )
        if iris:
            gold = ramp((0.17 - abs(rel) + 0.02 * streak) * 42) * ramp((0.55 - u) * 15)
            petal = mix(petal, [1, 0.66, 0.095], gold)
        if poppy:
            petal *= (0.06 + 0.96 * ramp((r - 0.16 + 0.03 * streak) * 7))[..., None]
        col = mix(col * (1 - 0.7 * ramp((d + 0.49) * 2))[..., None], petal, inside)
        height = height * (1 - inside) + inside * (
            0.034 * k + 0.103 * sat(d) + 0.012 * ribs + 0.002 * streak + 0.035 * u
        )
        mask = np.maximum(mask, inside)
    # Vogel spirals of raised florets, sampled into a distance field.
    from scipy.ndimage import distance_transform_edt

    disk = ramp((core + 0.008 * field - r) * 145)
    pts = np.ones(x.shape, bool)
    j = np.arange(1250 if sun else 360)
    radius = core * np.sqrt(j / len(j))
    theta = j * 2.399963 + drift
    ix = np.rint((1 + radius * np.cos(theta)) * (len(x) - 1) / 2).astype(int)
    iy = np.rint((1 + radius * np.sin(theta)) * (len(x) - 1) / 2).astype(int)
    pts[iy.clip(0, x.shape[0] - 1), ix.clip(0, x.shape[1] - 1)] = False
    dd = distance_transform_edt(pts) / (core * len(x) * 0.5 / np.sqrt(len(j)))
    bead = sat(1 - dd**2) ** 0.6
    dots = mix(
        np.array([0.047, 0.014, 0.027]),
        [1, 0.58, 0.048],
        sat((0.33 + 0.65 * (r / core) ** 4) * bead + 0.16 * field),
    )
    if daisy:
        dots += np.array([0.36, 0.16, 0.01])
    if poppy:
        dots *= 0.28
    height = height * (1 - disk) + disk * (
        0.18 + 0.05 * sat(1 - r / core) + 0.009 * bead
    )
    return mix(col, dots, disk), height, np.maximum(mask, disk)


def section(x, y, rng, words):
    kiwi = "kiwi" in words
    r = np.hypot(x, y) / 0.906
    a = np.arctan2(y, x)
    f = fb(rng, x * 13, y * 13, 4)
    r += 0.007 * f + 0.011 * np.sin(7 * a)
    warp, raw = fibres(rng, a, r)
    lane = (a + warp * 0.28) * (0.5 / np.pi)
    if kiwi:
        seeds = (lane * 39 + 0.012 * raw) % 1 - 0.5
        loc = 0.468 + 0.047 * np.sin(17 * a) + 0.031 * np.cos(25 * a)
        dist = (seeds / 0.248) ** 2 + ((r - loc) / 0.074) ** 2
        pulp = color(words, [0.54, 0.79, 0.057])
        lum = 0.76 + 0.16 * raw + 0.105 * f + 0.2 * np.sin(7 * r)
        col = pulp * lum[..., None]
        col = mix(col, [1, 0.96, 0.65], ramp((0.32 - r + 0.014 * raw) * 34))
        col = mix(col, [0.047, 0.02, 0.009], ramp((1 - dist) * 6))
        col = mix(col, [0.49, 0.26, 0.09], ramp((r - 0.963) * 58))
        h = 0.003 * raw + 0.009 * sat(1 - dist)
    else:
        pigment = (
            [0.95, 0.066, 0.013]
            if "blood" in words
            else [1, 0.39, 0.019]
            if "orange" in words
            else [0.63, 0.88, 0.052]
            if "lime" in words
            else [1, 0.76, 0.04]
        )
        n = 10 if "lemon" in words else 11
        div = np.abs(((lane + 0.008 * np.sin(a * 4)) * n) % 1 - 0.5) * r
        membrane = np.maximum(
            ramp((0.018 - div) * 75), ramp((r - 0.85 + 0.005 * raw) * 65)
        )
        membrane = np.maximum(membrane, ramp((0.112 - r + 0.005 * raw) * 51))
        cells = noise(rng, lane * 256, r * 17)
        col = (
            np.array(pigment, "f")
            * (0.89 + 0.09 * raw + 0.15 * cells + 0.09 * f)[..., None]
        )
        col += sat(0.064 * raw + 0.12 * cells)[..., None]
        col = mix(col, [1, 0.91, 0.63], membrane * 0.93)
        col = mix(col, pigment, ramp((r - 0.944) * 95))
        h = 0.004 * raw + 0.006 * cells - 0.009 * membrane
    return col, 0.06 + 0.018 * f * 0.22 + h, ramp((1 - r) * 245)


def plume(x, y, rng, words):
    leaf = "leaf" in words
    u = 0.9 * x + 0.436 * y
    v = 0.9 * y - 0.436 * x
    u = u - 0.075 * np.sin(3 * v)
    width = (0.52 if leaf else 0.46) * sat(1 - (v / 1.03) ** 2) ** (
        0.85 if leaf else 0.49
    )
    rel = abs(u) / np.maximum(width, 0.001)
    lane = v + abs(u) * (0.77 + 0.38 * v) + 0.18 * rel**2
    w, streak = fibres(rng, lane * 2.32, abs(u) * 1.6)
    g = fb(rng, u * 9, v * 6, 4)
    if leaf:
        veins = abs((lane * 6.3 + 0.03 * g) % 1 - 0.5)
        vein = np.exp(-veins * 37)
        light = 0.7 + 0.23 * g + 0.055 * streak + 0.45 * vein + 0.24 * (u < 0)
        col = color(words, [0.24, 0.64, 0.07]) * light[..., None]
        h = 0.074 * (1 - rel) + 0.007 * vein + 0.0025 * streak + 0.015 * g
        mask = ramp((1 - rel + 0.015 * g) * 170)
    else:
        gaps = noise(rng, lane * 84, 0 * u)
        mask = ramp((1 - rel + 0.04 * streak - 0.35 * sat(gaps - 1)) * 18) * ramp(
            (1.04 - abs(v)) * 72
        )
        col = (
            color(words, [0.028, 0.58, 0.53])
            * (0.7 + 0.18 * streak + 0.19 * g)[..., None]
        )
        h = 0.064 * (1 - rel) + 0.002 * streak
        if "peacock" in words:
            q = np.hypot(u * 1.16, (v + 0.39) * 0.79) + 0.005 * streak
            for limit, tint in [
                (0.365, [0.61, 0.46, 0.069]),
                (0.31, [0.09, 0.69, 0.53]),
                (0.25, [0.02, 0.41, 0.84]),
                (0.174, [0.025, 0.026, 0.16]),
            ]:
                col = mix(
                    col,
                    np.array(tint) * (0.93 + 0.075 * streak)[..., None],
                    ramp((limit - q) * 113),
                )
            mask = np.maximum(mask, ramp((0.31 - q) * 128))
    stem = ramp(((v + 1.1) * 0.012 - abs(u)) * 310) * ramp(
        (v + (0.98 if leaf else 0.16)) * 12
    )
    return (
        mix(col, [0.9, 0.77, 0.42], stem),
        np.maximum(0, h) + 0.014 * stem,
        np.maximum(mask, stem),
    )


def wings(x, y, rng, words):
    """Mirror a pair of wing fans. Angular sectors bound tapered pigment windows."""
    u = abs(x)
    r = np.hypot(u, y)
    a = np.arctan2(y, u)
    warp, raw = fibres(rng, a, r)
    vein = fb(rng, u * 6, y * 6, 4)
    blue = "monarch" not in words
    tint = color(words, [0.02, 0.46, 0.99] if blue else [1, 0.35, 0.012])
    # Veins radiate from the thorax. The hindwing tucks under the leading wing.
    c = np.zeros(x.shape + (3,), "f")
    h = np.zeros_like(x)
    mask = h.copy()
    for back in [True, False]:
        if back:
            q = (a + 0.14) / 1.64
            length = 0.42 + 0.387 * sat(np.sin(np.pi * sat(q))) ** 0.54 - 0.06 * q
            count = 10
        else:
            q = (a + 1.105) / 1.36
            length = (
                0.23
                + 0.64 * sat(np.sin(np.pi * sat(q))) ** 0.55
                + 0.36 * np.exp(-(((q - 0.296) / 0.186) ** 2))
            )
            count = 12
        t = r / (length + 0.006 * vein)
        phase = q * count + 0.27 * np.sin(3 * t + 2 * q) + 0.022 * vein
        cell = phase % 1 - 0.5
        rim = t + 0.022 * np.cos(TAU * phase) + 0.008 * vein
        inside = ramp((1 - rim) * 190) * ramp(q * 120) * ramp((1 - q) * 144)
        # Pigment bands taper at the ends of each cell.
        w = 0.445 - 0.11 * np.exp(-(((t - 0.43) / 0.08) ** 2))
        end = 0.811 + 0.059 * np.sin(np.floor(phase) * 2.4)
        D = (cell / w) ** 4 + ((t - 0.458) / (end - 0.458)) ** 8
        window = ramp((1 - D) * 4)
        inner = ramp((0.385 - t + 0.035 * np.cos(q * 8)) * 80)
        windows = window * (1 - inner) + inner * ramp(
            (0.355 - t + 0.035 * np.cos(q * 8)) * 80
        )
        hue = tint * (0.66 + 0.13 * raw + 0.16 * vein + 0.29 * t)[..., None]
        if blue:
            hue += (
                np.array([0.16, 0.24, 0.013]) * sat(np.cos(13 * q + t * 3))[..., None]
            )
        base = mix(np.array([0.014, 0.012, 0.024]), hue, windows)
        spot = ramp((1 - (cell / 0.26) ** 2 - ((t - 0.888) / 0.04) ** 2) * 4)
        spot += ramp((1 - (cell / 0.17) ** 2 - ((t - 0.955) / 0.017) ** 2) * 4)
        base = mix(base, [1, 0.87, 0.66], spot * 0.93)
        if back and "owl" in words:
            ring = np.hypot(u - 0.42, y - 0.373)
            for rr, p in [
                (0.152, [0.04, 0.022, 0.017]),
                (0.13, [0.99, 0.57, 0.12]),
                (0.1, [0.043, 0.086, 0.15]),
                (0.07, [0.009, 0.011, 0.022]),
            ]:
                base = mix(base, p, ramp((rr - ring + 0.003 * vein) * 250))
        c = mix(c, base, inside)
        h = h * (1 - inside) + inside * (
            0.036
            + 0.014 * windows
            + 0.003 * raw
            + 0.006 * vein
            + 0.013 * np.cos(phase * TAU)
        )
        mask = np.maximum(mask, inside)
    # Ribbed taper, head, and a pair of clubbed antennae.
    torso = 1 - (u / 0.049) ** 2 - ((y - 0.049) / 0.36) ** 2
    head = 1 - (u / 0.057) ** 2 - ((y + 0.244) / 0.056) ** 2
    ant = 0.018 + 0.46 * (-y - 0.26) ** 2 + 0.18 * (-y - 0.26)
    feel = (
        ramp((0.005 - abs(u - ant)) * 420)
        * ramp((-y - 0.237) * 120)
        * ramp((y + 0.723) * 155)
    )
    feel = np.maximum(feel, ramp((0.014 - np.hypot(u - 0.197, y + 0.72)) * 260))
    body = ramp(np.maximum(head, torso) * 12)
    c = mix(c, [0.61, 0.4, 0.23], feel)
    c = mix(
        c,
        np.array([0.12, 0.085, 0.061])
        * (1 + 0.38 * raw + 0.34 * np.cos(113 * y))[..., None],
        body,
    )
    h = h * (1 - body) + body * (0.09 + 0.053 * sat(torso) + 0.005 * raw)
    return c, h, np.maximum(mask, np.maximum(feel, body))


def subject_for(words):
    def has(pattern):
        return re.search(r"\b(" + pattern + r")\b", words)

    if has("iris") and has("garden|botanical"):
        return bloom
    if has("butterfly|moth|monarch"):
        return wings
    if has("flower|petals?|bloom|daisy|poppy|sunflower|dahlia"):
        return bloom
    if has("feather|leaf|plume"):
        return plume
    if has("kiwi|lemon|lime|orange|citrus") and (
        has("slices?|cross section|fruit|kiwi|citrus|lemon")
        or words.split()[-1] in ("orange", "lime")
    ):
        return section
    return None


def texture_on(x, y, rng, words):
    """Re-evaluate a procedural pattern in host-local coordinates, never sample an asset."""
    from .night import iris, planet

    if re.search(r"\b(?:eye|eyes|iris|irises|pupil)\b", words):
        return iris(x, y, rng, words), "iris"
    if re.search(r"\b(?:planet|planets|saturn)\b", words):
        return planet(x, y, rng, words), "planet"
    motif = subject_for(words)
    if motif is bloom:
        # Floret distance requires a two-dimensional grid, even in a curved inlay.
        from scipy.ndimage import map_coordinates

        side = max(64, int(np.sqrt(x.size)))
        axis = np.linspace(-1, 1, side, dtype="f")
        rgb, _, mask = bloom(*np.meshgrid(axis, axis), rng, words)
        coords = [(t + 1) * (side - 1) / 2 for t in (y, x)]
        return np.stack(
            [
                map_coordinates(ch * mask, coords, order=1)
                for ch in np.moveaxis(rgb, -1, 0)
            ],
            -1,
        ), "bloom"
    if motif:
        rgb, h, mask = motif(x, y, rng, words)
        return rgb * mask[..., None], motif.__name__
    return None, None


def inlay(c, x, y, host, detail, seed):
    # Anchor transforms belong to the geometry. The pattern code has no host knowledge.
    if host == wings:
        u, v = (abs(x) - 0.414) / 0.191, (y - 0.358) / 0.191
    elif host == plume:
        u, v = (
            (0.9 * x + 0.436 * y + 0.02) / 0.251,
            (0.9 * y - 0.436 * x + 0.39) / 0.251,
        )
    else:
        u, v = x / 0.241, y / 0.241
    r = np.hypot(u, v)
    sel = r < 1.09
    if not np.any(sel):
        return None
    ink, label = texture_on(
        u[sel], v[sel], np.random.default_rng([seed % 2**32, 82]), detail
    )
    if ink is None:
        return None
    rim = r[sel]
    frame = mix(
        np.array([0.03, 0.012, 0.02]),
        [0.94, 0.51, 0.088],
        np.exp(-abs(rim - 1.012) * 54),
    )
    c[sel] = mix(
        c[sel], mix(frame, ink, ramp((0.978 - rim) * 32)), ramp((1.085 - rim) * 32)
    )
    return label


def specimen(x, y, seed, words):
    clauses = re.split(r"\b(?:with|bearing|featuring|containing)\b", words, maxsplit=1)
    host = subject_for(clauses[0])
    detail = ""
    if (
        host
        and len(clauses) > 1
        and (
            subject_for(clauses[1])
            or re.search(r"\b(eyes?|iris|irises|planets?|saturn)\b", clauses[1])
        )
    ):
        words, detail = clauses
    host = subject_for(words)
    if host is None:
        return None
    if host == wings:
        y = y - 0.061
    rng = np.random.default_rng(seed % 2**64)
    rgb, h, mask = host(x, y, rng, words)
    kind = finish(words)
    if "golden" in words and "gold" not in words.split():
        kind = "natural"
    obj = material(x, y, rgb, h, mask, kind, seed, words)
    trace = [host.__name__, "growth fibres", kind]
    if detail:
        name = inlay(obj, x, y, host, detail, seed)
        if name:
            trace.append("inlay " + name)
    trace.append("water drops" if wet(words) else "dry")
    return dew(obj, mask, seed, words), mask, trace


def arrangement(words):
    # Split only coordinated subjects, so colour lists and count adjectives stay intact.
    parts = re.split(
        r"\b(beside|next to|and|to the left of|to the right of|above|below)\b", words
    )
    if (
        len(parts) > 1
        and parts[1] != "and"
        and not (len(parts) == 3 and subject_for(parts[0]) and subject_for(parts[2]))
    ):
        return []
    if len(parts) == 3 and subject_for(parts[0]) and subject_for(parts[2]):
        left, right = parts[0], parts[2]
        if parts[1] in ("to the right of", "below"):
            left, right = right, left
        vertical = parts[1] in ("above", "below")
        dx, dy = (0.15, 0.466) if vertical else (0.46, 0.2)
        return [(left, -dx, -dy, 0.49), (right, dx, dy, 0.49)]
    m = re.search(
        r"\b(two|three|four|2|3|4)\s+(?!petal)(.*?)(butterflies|flowers|daisies|leaves|feathers|sunflowers|poppies|dahlias|slices)\b",
        words,
    )
    if m:
        word = {
            "butterflies": "butterfly",
            "leaves": "leaf",
            "daisies": "daisy",
            "poppies": "poppy",
        }.get(m[3], m[3][:-1])
        one = words[: m.start()] + m[2] + word + words[m.end() :]
        if not subject_for(one):
            return []
        points = {
            "two": [(-0.47, -0.21), (0.47, 0.21)],
            "three": [(0, -0.49), (-0.462, 0.37), (0.462, 0.37)],
            "four": [(i * 0.481, j * 0.481) for i in (-1, 1) for j in (-1, 1)],
        }
        pts = points.get(
            m[1], points.get({"2": "two", "3": "three", "4": "four"}.get(m[1]))
        )
        return [(one, px, py, 0.455) for px, py in pts]
    return [(words, 0, 0, 1)] if subject_for(words) else []


def render(text, seed, size, style="macro"):
    words = re.sub("[^a-z0-9]+", " ", text.lower()).strip()
    plan = arrangement(words)
    if not plan and re.search(
        r"\b(beside|above|below|next to|to the left of|to the right of)\b", words
    ):
        return None
    if not plan and re.search(r"\b(eye|iris|pupil)\b", words):
        from .night import draw

        im = draw(text, seed, size)
        if im:
            im.scene["night"]["recipe"]["style"] = style
        return im
    if not plan or size < 8:
        return None
    axis = np.linspace(-1, 1, size, dtype="f")
    x, y = np.meshgrid(axis, axis)
    rng = np.random.default_rng([seed % 2**32, 92])
    bg = fb(rng, x * 2, y * 2, 4)
    c = 0.018 + sat(0.55 + 0.24 * bg - 0.23 * x + 0.06 * y)[..., None] ** 2 * np.array(
        [0.032, 0.112, 0.106]
    )
    trace = []
    for i, (part, cx, cy, scale) in enumerate(plan):
        rows = np.flatnonzero(abs(axis - cy) <= scale)
        cols = np.flatnonzero(abs(axis - cx) <= scale)
        if min(len(rows), len(cols)) < 2:
            return None
        sl = np.s_[rows[0] : rows[-1] + 1, cols[0] : cols[-1] + 1]
        u, v = (x[sl] - cx) / scale, (y[sl] - cy) / scale
        obj, mask, log = specimen(u, v, seed + i, part)
        trace.extend(log)
        c[sl] = obj + c[sl] * (1 - mask[..., None])
    c *= sat(1.21 - 0.28 * (x * x + y * y))[..., None]
    c += rng.normal(0, 0.009, x.shape)[..., None]
    recipe = dict(text=text, seed=seed, size=size, style=style)
    return Image(
        (sat(c) * 255 + 0.5).astype("uint8"),
        {"macro": {"recipe": recipe, "rules": trace, "count": len(plan)}},
        trace,
        packed=True,
    )
