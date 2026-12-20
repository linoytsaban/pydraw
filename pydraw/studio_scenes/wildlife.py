"""Front and three-quarter animal studies with a procedural coat and glassy eyes."""

import re
import numpy as np
from scipy.ndimage import map_coordinates
from .drawing import F, blur, mix, rgb, sstep, tint
from .woodland import backdrop, particles, setting


def ellipse(x, y, w, h):
    return np.hypot(x / w, y / h)


def form(r):
    return np.sqrt(np.maximum(0, 1 - r * r))


def iris(st, x, y, species, side, yaw):
    """A convex cornea over a radially striated iris. The lid casts a soft shadow."""
    cat = species == "cat"
    rabbit = species == "rabbit"
    w, h = (0.189, 0.159) if cat else (0.117, 0.143) if rabbit else (0.143, 0.092)
    w *= 1 - side * yaw * 0.45
    u = x / w
    v = (y + (0.105 if cat else 0.064 if rabbit else 0.203) * x) / h
    asleep = st.has("sleeping|closed eyes|asleep|napping")
    # The nasal corner is sharper and lower than the temple.
    lid = np.hypot(u, (v - 0.092 * u * u) / (0.941 + 0.096 * np.clip(u, -1, 1))) - 1
    border = sstep(0.37, 0.129, lid)
    inner = sstep(0.045, -0.064, lid)
    lower = sstep(0.07, 0.21, lid) * sstep(0.47, 0.23, lid) * sstep(-0.08, 0.34, v)
    frame = rgb("0e0b12") + lower[..., None] * rgb("684337")
    if asleep:
        arc = 0.21 * (1 - u * u)
        opening = np.abs(v - arc) / np.maximum(0.11, 1.24 - u * u)
        return rgb("211519"), sstep(0.164, 0.037, opening) * sstep(1.16, 0.8, abs(u))
    xx = (x + 0.009 - yaw * 0.047 * side) / h
    yy = y / h
    r = np.hypot(xx, yy)
    angle = np.arctan2(yy, xx)
    spoke = (
        0.53 * np.sin(71 * angle + 3 * r) + 0.27 * np.sin(113 * angle - 6 * r) + 0.20 * np.cos(37 * angle + r)
    )
    pupil = ellipse(xx, yy, 0.865 if rabbit else 0.44 if cat else 0.38, 0.82)
    default = "636227" if cat else "6d351a" if rabbit else "d87e22"
    match = re.search(r"\b(\w+)[ -]eye(?:d|s)\b", st.words)
    hue = tint(match[1] if match else None, default)
    value = sstep(1.22, 0.83, r) * sstep(-0.96, 0.51, v)
    pigment = mix(rgb("261715"), hue, value * (1 + 0.23 * spoke))
    pigment += (sstep(0.71, 1.13, pupil) * sstep(1.71, 1.29, pupil) * value)[..., None] * rgb("805121")
    eye = mix(rgb("06050a"), pigment, sstep(0.883, 1.106, pupil))
    reflection = 0.247 * sstep(0.13, -0.23, yy - 0.13 * r**2 + 0.041 * spoke) * sstep(-0.93, -0.24, yy)
    eye += reflection[..., None] * rgb("79aecd")
    sx = xx - 0.39 * st.side * side
    sy = yy + 0.39
    glare = np.exp(-((sx * 6.7) ** 2 + (sy * 8.3) ** 2))
    glare += 0.63 * np.exp(-(((sx - 0.31) * 19) ** 2 + ((sy - 0.064) * 18) ** 2))
    eye += glare[..., None] * 1.76
    eye += np.exp(-(((v - 0.83) / 0.056) ** 2))[..., None] * rgb("5b451e")
    return mix(frame, eye, inner), border


def fibers(st, color, alpha, u, v, length):
    """Advect root pigment and independent guard hairs along a growth field.

    Slight differences in the length and direction of neighbouring clumps
    give a broken silhouette. Use a separate narrow field for fine hairs.
    """
    n = st.n
    rng = st.rng(626)
    x = st.x * n - 0.5
    y = st.y * n - 0.5
    radius = np.hypot(u, v) + 1e-6
    ux, uy = u / radius, v / radius
    irregular = st.noise(624, 32, 42, 3, 0.66)
    root = st.noise(625, 147, 136, 3)
    strand = rng.standard_normal(st.shape, dtype=F)
    thick = np.zeros_like(alpha)
    tuft = np.zeros_like(alpha)
    edge = np.zeros_like(alpha)

    def sample(a, d):
        return map_coordinates(a, [y - d * uy, x - d * ux], order=1, mode="nearest")

    for t in np.linspace(0.0, 1, 12, dtype=F):
        d = t * length * n
        thick += sample(root, 0.83 * d)
        tuft += sample(strand, 0.66 * d)
        edge += sample(alpha, d)
    hair = 0.023 * thick + 0.051 * tuft + 0.049 * irregular
    displacement = (0.35 + np.clip(0.036 * thick + 0.026 * tuft, -0.25, 0.56)) * length * n
    coat = np.stack([sample(ch, displacement) for ch in color.transpose(2, 0, 1)], axis=2)
    cover = sample(alpha, displacement)
    sharp = sample(alpha, np.maximum(0, 0.91 + hair * 0.41) * length * n)
    opacity = np.clip(0.61 * cover + 0.27 * edge / 12 + 0.12 * sharp, 0, 1)
    grain = 0.022 * strand + hair * 0.51
    coat = coat * (1 + grain[..., None] * 0.67) + grain[..., None] * 0.088
    return coat, blur(opacity, 0.41)


def coat_color(st, obj):
    kind = obj["concept"]
    raw = {"fox": "cf510d", "cat": "94745c", "rabbit": "c1a997"}[kind]
    name = obj["color"] if obj.get("color_explicit") else None
    if kind == "fox" and (name == "red" or st.has("red fox")):
        name = None
    if kind == "cat" and st.has("tabby|ginger") and st.has("ginger|orange"):
        raw = "d38132"
    if st.has("arctic fox|snow fox"):
        name = "white"
    return tint(name, raw)


def ears(st, x, y, kind, base, tip):
    if kind == "cat":
        y = y * 1.266
    if kind == "fox":
        y = y * 1.04
    x = x - 0.033 * y
    rabbit = kind == "rabbit"
    spread = 0.438 if rabbit else 0.834 if kind == "cat" else 0.714
    height = 2.062 if rabbit else 1.254
    signed = np.where(x < 0, -1, 1).astype(F)
    if rabbit:
        a = (np.abs(x) - 0.331) + 0.092 * (y + 0.736) - 0.068 * signed
        d = ellipse(a, y + 1.228, 0.236, 0.914)
        muscle = ellipse(a + 0.008, y + 1.285, 0.16, 0.72)
    else:
        t = np.clip((-y - 0.272) / (height - 0.27), 0, 1)
        center = 0.491 + (spread - 0.491) * t
        a = np.abs(x) - center
        width = (1 - t) ** 0.817 * 0.458 + 0.028
        d = np.hypot((a - 0.044 * np.sin((t - 0.32) * 4.2)) / width, np.maximum(0, -y - height) / 0.066)
        d = np.hypot(d, np.maximum(0, y + 0.428) * 4.6)
        muscle = d + 0.139 + 0.143 * t + 0.74 * a
    pupil = sstep(0.99, 0.55, muscle)
    interior = (
        mix(rgb("392022"), rgb("d16e62"), sstep(0.83, 0.1, muscle))
        if rabbit
        else mix(rgb("462323"), rgb("a45543"), sstep(0.84, 0.0, muscle))
    )
    shade = 0.67 + 0.26 * st.side * signed + 0.15 * np.sin(6 * y)
    outside = base * shade[..., None]
    if kind == "fox":
        outside = mix(outside, rgb("1e1521"), sstep(0.56, 1.067, -y))
        interior = mix(interior, rgb("21191c"), sstep(0.94, 1.26, -y))
    ear = mix(outside, interior, pupil)
    tuft = sstep(0.02, -0.14, a) * sstep(-0.86, -0.48, y)
    tuft += sstep(0.23, 0.91, d) * sstep(-0.954, -0.72, y) * sstep(0.05, 0.14, a)
    ear = mix(ear, tip, tuft * 0.69)
    ear += (sstep(0.7, 1, d) * sstep(0.15, 0.62, st.side * signed * a * 6.3) * 0.43)[..., None] * rgb(
        "ffbe77"
    )
    return ear, sstep(1.03, 0.948, d)


def fur(st, kind, x, y, base, yaw):
    fox = kind == "fox"
    rabbit = kind == "rabbit"
    cat = kind == "cat"
    pale = rgb("f5e6d3") if not (cat and st.has("black cat")) else rgb("403c43")
    tip = mix(pale, base, 0.17)
    a = np.abs(x - yaw * 0.26)
    # A skull, two cheeks, two pads around the mouth, and a lower jaw.
    brow = ellipse(
        x - yaw * 0.27, y + 0.104, 0.738 if fox else 0.78 if rabbit else 0.892, 0.711 if fox else 0.749
    )
    if fox:
        # A long, tapering wedge. Highest point of the cheek is lateral to the eye.
        cheek = ellipse(a - 0.392 + 0.52 * (y - 0.079), y - 0.09, 0.421, 0.403)
        cheek = np.minimum(cheek, ellipse(a - 0.23 + 0.60 * (y - 0.339), y - 0.33, 0.389, 0.422))
    elif cat:
        cheek = ellipse(a - 0.301 + 0.34 * (y - 0.24), y - 0.20, 0.561, 0.518)
    else:
        cheek = ellipse(a - 0.337, y - 0.176, 0.537, 0.524)
    chin = ellipse(x - yaw * 1.17, y - (0.521 if fox else 0.421), 0.358 if fox else 0.461, 0.321)
    breadth = np.minimum.reduce([brow, cheek, chin])
    snout_y = 0.504 if fox else 0.287 if cat else 0.342
    nose_x = yaw * (1.32 if fox else 0.9)
    eye_x = 0.344 if fox else 0.394 if cat else 0.539
    eye_y = -0.108 if not rabbit else -0.021
    eye_center = yaw * 0.63
    eye_u = np.abs(x - eye_center) - eye_x
    eye_v = y - eye_y
    eye_d = ellipse(eye_u, eye_v + 0.31 * eye_u, 0.233, 0.145 if fox else 0.181)
    alpha = sstep(1.033, 0.93, breadth)
    muzzle_t = np.clip((y + 0.18) / (snout_y + 0.18), 0, 1)
    snout = x - (eye_center + (nose_x - eye_center) * muzzle_t)
    nose = x - nose_x
    pads = ellipse(np.abs(nose) - 0.155, y - snout_y - 0.081, 0.254 if cat else 0.194, 0.178)
    alpha = np.maximum(alpha, sstep(1.055, 0.94, pads))
    muzzle = np.maximum(form(pads), form(ellipse(snout, y - 0.244, 0.234, 0.439)) * 1.1)
    # Light falls across fur as a broad diffuse lobe, a warm edge and cool bounce.
    xx = np.clip((x - yaw * 0.36) * 1.23, -1, 1)
    edge = sstep(0.741, 1.15, breadth)
    key = 0.68 + 0.368 * st.side * xx - 0.123 * y
    direct = 0.164 * form(brow) + 0.11 * form(cheek) + 0.121 * muzzle
    shell = 0.965 - 0.29 * edge - 0.21 * sstep(0.2, 0.91, y)
    shade = (key * shell + direct)[..., None] * rgb("ffe6ce")
    shade += (0.161 * (1 - 0.63 * st.side * xx))[..., None] * rgb("6988b4")
    # Divide the coloured mask and the lighter cheek fur along the natural growth direction.
    if fox:
        border = (
            0.045
            + 0.431 * np.exp(-((np.abs(snout) / 0.251) ** 1.74))
            - 0.036 * a
            + 0.077 * np.sin(a * 6 - 0.83)
        )
        white = sstep(border - 0.055, border + 0.089, y)
        white = np.maximum(white, sstep(1.19, 0.64, pads) * sstep(snout_y - 0.06, snout_y + 0.084, y))
    else:
        white = sstep(1.33, 0.66, pads)
        if rabbit:
            white = np.maximum(white, sstep(0.56, 0.87, y))
    local = st.noise(628, 24, 28, 4)
    white = np.clip(white + local * 0.035, 0, 1)
    pigment = mix(base, pale, white)
    if fox:
        # Tear streaks, pale brows and a slightly cooler guard coat.
        tear = np.abs(np.abs(snout) - 0.285 + 0.20 * y)
        black = (1 - sstep(0.01, 0.097, tear)) * sstep(-0.09, 0.028, y) * sstep(0.395, 0.115, y)
        pig = mix(pigment, rgb("45272b"), black * 0.84)
        brow_white = ellipse(eye_u + 0.04, eye_v + 0.151 + 0.32 * eye_u, 0.12, 0.062)
        pigment = mix(pig, tip, sstep(1.34, 0.15, brow_white) * 0.72)
        pigment = mix(pigment, rgb("614131"), sstep(0.536, 0.84, a) * 0.42)
    if cat and (st.has("tabby|tiger|striped|ginger") or not st.has("black|white|grey|gray")):
        bands = np.cos(30 * (a + 0.184 * y * y) + 0.51 * local)
        bands = sstep(0.06, 0.85, bands) * sstep(-0.172, -0.37, y)
        cheekline = np.cos(27 * (y + 0.36 * a + 0.153 * a * a) + 0.53 * local)
        bands += sstep(0.23, 0.76, cheekline) * sstep(0.36, 0.75, a)
        pigment *= 1 - np.clip(bands * 0.52, 0, 0.62)[..., None]
    shadow = 0.35 * sstep(1.46, 0.54, eye_d)
    shadow += 0.19 * np.exp(-(((np.abs(snout) - 0.22) / 0.085) ** 2)) * sstep(0.32, 0.06, y)
    shadow += 0.29 * sstep(snout_y + 0.079, snout_y + 0.38, y)
    face = pigment * shade * (1 - shadow[..., None])
    # Keep the chin and the two muzzle pads distinct in a white ruff.
    lip = sstep(0.052, 0.091, y - snout_y) * sstep(0.328, 0.21, abs(nose))
    face = mix(face, pale * shade, lip * 0.84)
    face += (form(pads) * 0.115)[..., None] * rgb("ffdcb4")
    face *= (1 - sstep(0.31, 0.672, y) * sstep(0.48, 0.06, abs(nose)) * 0.19)[..., None]
    face += (0.64 * edge * np.maximum(0, xx * st.side - 0.29))[..., None] * rgb("ffcd7d")
    # Thick ruff below the cheeks, shaded where it tucks under the jaw.
    body_x = x + yaw * 0.212 - 0.092 * (y - 0.41)
    outline = 0.601 + 0.42 * (y - 0.442) + 0.108 * np.sin(2.21 * y + 0.37)
    contour = np.abs(body_x) / np.maximum(0.17, outline)
    chest = sstep(0.207, 0.46, y) * sstep(1.025, 0.921, contour)
    bib = sstep(0.72, 0.43, contour) * sstep(0.39, 0.61, y) if not cat or st.has("tuxedo") else 0
    neck = mix(base * 0.92, pale, bib)
    neck = mix(neck, pale, 0.25 * sstep(0.57, 0.88, contour))
    jaw = sstep(0.55, 1.22, y) * 0.58 + 0.394 - 0.07 * form(chin) + 0.144 * st.side * body_x
    ruff = st.noise(630, 13, 6, 4)
    neck = neck * (jaw * (0.914 + 0.37 * st.side * body_x) + 0.027 * local + 0.066 * ruff)[..., None]
    neck *= 1 - 0.236 * sstep(0.66, 1.36, y)[..., None]
    neck += ((0.35 + 0.21 * st.side * body_x) * sstep(0.76, 1.04, contour))[..., None] * rgb("a58171")
    ear, ear_mask = ears(st, x, y, kind, base, tip)
    background = mix(ear, neck, chest)
    color = mix(background, face, alpha)
    silhouette = np.maximum(np.maximum(chest, ear_mask), alpha)
    # Growth reverses over the muzzle. Above the eyes it fans out into the forehead.
    u = (x - yaw * 0.52) * 1.54
    v = y * 1.41 + 0.04
    u += sstep(0.14, 0.53, a) * np.sign(snout) * 0.37
    v += 0.165 * sstep(0.08, 0.52, a)
    v -= 1.18 * sstep(0.16, -0.07, y) * sstep(0.59, 0.15, a)
    flow = sstep(1.27, 0.887, breadth)
    u = u * flow + (body_x * 0.619 * chest + 0.20 * np.sign(x) * (1 - chest)) * (1 - flow)
    v = v * flow + (1.26 * chest - 1.2 * (1 - chest)) * (1 - flow)
    u += 0.062 * local + 0.091 * np.sin(17 * y + 3 * x)
    v += 0.087 * st.noise(629, 16, 23, 3) + 0.125 * np.cos(16 * x - 2 * y)
    length = (0.014 + 0.014 * edge) * flow + (0.017 + 0.018 * chest) * (1 - flow)
    length += sstep(0.35, 0.88, a) * sstep(-0.31, 0.18, y) * 0.019 * flow
    color, coverage = fibers(st, color, silhouette, u, v, length)
    return color, coverage, u, v, (eye_center, eye_x, eye_y), (nose_x, snout_y)


def muzzle(st, color, x, y, kind):
    fox = kind == "fox"
    rabbit = kind == "rabbit"
    w, h = (0.154, 0.108) if fox else (0.078, 0.054) if rabbit else (0.116, 0.081)
    u = x / w
    v = y / h
    # A pair of curves meet at the philtrum. Keep most of the lower lip in shadow.
    line = 0.164 + 0.026 * np.sin(abs(x) * 12.7) - 0.32 * x * x
    mouth = np.exp(-(((y - line) / 0.015) ** 2)) * sstep(0.277, 0.121, abs(x))
    mouth += np.exp(-((x / 0.015) ** 2)) * sstep(0.171, 0.142, y) * sstep(0.03, 0.08, y)
    color = mix(color, rgb("2c1823"), np.minimum(1, mouth))
    form = ellipse(u * (1.0 + v * 0.36), v, 0.95, 0.944)
    inside = sstep(1.06, 0.946, form)
    color *= (1 - 0.38 * np.exp(-((u * 0.85) ** 2 + (v * 0.76) ** 2)))[..., None]
    skin = rgb("19111a") if fox or st.has("black cat") else rgb("ad6564")
    light = np.exp(-(((u + 0.136) / 0.805) ** 2) - ((v + 0.508) / 0.256) ** 2)
    pigment = skin * (0.82 - 0.43 * v[..., None]) + light[..., None] * rgb("675968")
    nostril = ellipse((abs(u) - 0.611), v + 0.037 - 0.42 * (abs(u) - 0.61), 0.258, 0.283)
    pigment += np.exp(-(((nostril - 1.08) / 0.18) ** 2))[..., None] * rgb("4e3640") * 0.37
    pigment = mix(pigment, rgb("0c090d"), sstep(1.11, 0.47, nostril))
    pigment += st.noise(649, 364, 370)[..., None] * 0.025
    return mix(color, pigment, inside)


def guard_hairs(st, color, coverage, u, v):
    """Subpixel guard hairs along the edge of a dense, softer undercoat."""
    from PIL import Image, ImageDraw
    from .drawing import pixels

    rng = st.rng(617)
    scale = 2 if st.n < 960 else 1
    h = st.n * scale
    fine = Image.new("RGBA", (h, h))
    pen = ImageDraw.Draw(fine)
    # Fringe samples include loose hairs catching the light at grazing angles.
    row, col = np.nonzero((coverage > 0.19) & (coverage < 0.87))
    if not len(row):
        return color
    q = rng.integers(0, len(row), min(5100, round(5.6 * st.n)))
    y, x = row[q], col[q]
    theta = np.arctan2(v[y, x], u[y, x]) + rng.normal(0, 0.32, len(q))
    dl = np.clip(rng.lognormal(-4.74, 0.52, len(q)), 0.002, 0.032) * h
    px = x * scale
    py = y * scale
    dx = dl * np.cos(theta)
    dy = dl * np.sin(theta)
    warp = rng.uniform(-0.21, 0.21, len(q))
    warmth = np.maximum(0, (st.x[y, x] - 0.5) * st.side * 3.05)
    col = color[y, x] * (1.0 + 0.139 * rng.standard_normal(len(q))[:, None]) + warmth[:, None] * rgb("753815")
    colors = np.column_stack((pixels(col), rng.integers(52, 181, len(q)))).tolist()
    curves = np.stack(
        (
            px - dx * 0.61,
            py - dy * 0.61,
            px + 0.39 * dx + warp * dy,
            py + 0.39 * dy - warp * dx,
            px + dx,
            py + dy,
        ),
        1,
    )
    for pts, ink in zip(curves.tolist(), colors):
        pen.line(pts, fill=tuple(ink))
    if scale != 1:
        fine = fine.resize(st.shape, Image.Resampling.LANCZOS)
    a = np.asarray(fine, dtype=F) / 255
    return mix(color, a[:, :, :3], a[:, :, 3])


def whiskers(st, color, cx, cy, scale, rotation, nose, yaw, kind):
    """Bézier curves sprouting from rows of follicle dots in each whisker pad."""
    from PIL import Image, ImageDraw

    m = 3 if st.n <= 896 else 2
    h = m * st.n
    lines = Image.new("L", (h, h))
    pen = ImageDraw.Draw(lines)
    rng = st.rng(652)

    def project(x, y):
        u = nose[0] + x
        v = nose[1] + y
        return h * (cx + scale * (u * np.cos(rotation) + v * np.sin(rotation))), h * (
            cy + scale * (v * np.cos(rotation) - u * np.sin(rotation))
        )

    t = np.linspace(0, 1, 23)
    for side in (-1, 1):
        for i in range(15):
            v = i // 5
            j = i % 5
            x0 = side * (0.114 + 0.034 * j + 0.008 * v)
            y0 = 0.065 + 0.026 * v - j * 0.014
            x, y = project(x0, y0)
            r = max(1, 0.0019 * h)
            pen.ellipse((x - r, y - r, x + r, y + r), fill=51)
        for sign in [-1, 1]:
            for i in range(9):
                x0 = side * rng.uniform(0.124, 0.228)
                y0 = 0.056 + rng.uniform(-0.043, 0.058)
                length = (
                    (0.702 if kind == "fox" else 0.839) * rng.uniform(0.66, 1.14) * (1 - 0.31 * side * yaw)
                )
                curve = 0.072 + 0.287 * i / 8 + rng.uniform(-0.044, 0.044)
                y1 = -0.092 + 0.41 * i / 8 + rng.uniform(-0.064, 0.064)
                px = x0 + side * t * length
                py = y0 + t * y1 - curve * 3.4 * t * (1 - t)
                px, py = project(px, py)
                if sign == 1:
                    pen.line(
                        list(zip(px, py)), fill=int(rng.uniform(90, 192)), width=max(1, round(0.00115 * h))
                    )
                else:
                    pen.line(list(zip(px, py)), fill=43)
    a = np.asarray(lines.resize(st.shape, Image.Resampling.LANCZOS), F) / 255
    return mix(color, rgb("f5e3cd"), a)


def render(st):
    kinds = {"fox", "cat", "rabbit"}
    animals = [(i, item) for i, item in enumerate(st.entities)
               if item["concept"] in kinds for _ in range(item["count"])]
    scene = backdrop(st)
    if st.astra and st.has("window"):
        # Backlit wooden mullions frame the sitter, with the sill in front.
        rails = np.minimum(abs(abs(st.x - 0.5) - 0.398), abs(st.y - 0.29))
        scene = mix(scene, rgb("76564c"), sstep(0.029, 0.018, rails))
        scene = mix(scene, rgb("ffd995"), sstep(0.01, 0.002, abs(rails - 0.017)) * 0.6)
    if st.astra and st.has("moon|moonlit|moonlight"):
        # A disc above the eye line, with the bloom behind the silhouettes.
        d = np.hypot(st.x - (0.5 if len(animals) > 1 else 0.83), st.y - 0.15)
        scene += np.exp(-9 * d)[..., None] * rgb("719fc7")
        disk = sstep(0.098, 0.092, d)
        if st.has("crescent"):
            disk *= sstep(0.09, 0.096, np.hypot(st.x - (0.53 if len(animals) > 1 else 0.86), st.y - 0.12))
        scene = mix(scene, rgb("fff2c7"), disk)
    if len(animals) == 2:
        from copy import copy
        from .drawing import left_to_right
        order = left_to_right([index for index, _ in animals], st.relations)
        animals.sort(key=lambda pair: order.index(pair[0]))
        st.notes["animals"] = [obj["concept"] for _, obj in animals]
        # Individual streams keep paired subjects from looking mirrored.
        clauses = re.split(r"\b(?:and|beside|next to|(?:to )?(?:the )?(?:left|right) of)\b", st.words)
        separate = animals[0][0] != animals[1][0] and len(clauses) == 2
        for k, (index, obj) in enumerate(animals):
            actor = copy(st)
            if separate:
                actor.words = clauses[int(index > min(i for i, _ in animals))]
            actor.seed = st.seed + k * 1009
            rabbit = obj["concept"] == "rabbit"
            scale = 0.207 if rabbit else 0.248
            cx = 0.265 + 0.47 * k
            cy = (0.641 if rabbit else 0.536) + 0.041 * k
            scene = animal(actor, scene, obj, cx, cy, scale, 0.135 * (1 - 2 * k), setting(st))
    else:
        scene = single(st, scene, animals[0][1])
    if st.astra and st.has("window"):
        grain = st.noise(687, 7, 97, 3)
        sill = mix(rgb("6f4535"), rgb("ffce8c"), 0.09 * grain + sstep(0.96, 0.953, st.y))
        scene = mix(scene, sill, sstep(0.916, 0.92, st.y))
        st.notes["window"] = True
    vignette = 1 - 0.61 * ((st.x - 0.5) ** 2 + (st.y - 0.43) ** 2)
    return particles(st, scene * vignette[..., None])


def single(st, scene, obj):
    kind = obj["concept"]
    yaw = (
        -0.233
        if st.has("left|leftward") and not st.has("light from the left")
        else 0.233
        if st.has("right|rightward") and not st.has("light from the right")
        else 0.024
    )
    scale = 0.266 if kind == "rabbit" else 0.337
    cx, cy = 0.5 - yaw * 0.158, 0.627 if kind == "rabbit" else 0.521
    st.notes.update(animal=kind, turn=yaw)
    return animal(st, scene, obj, cx, cy, scale, yaw, setting(st))


def animal(st, scene, obj, cx, cy, scale, yaw, atmosphere):
    kind = obj["concept"]
    x, y = (st.x - cx) / scale, (st.y - cy) / scale
    a = np.deg2rad(-3.29 + st.rng(613).uniform(-2.1, 2.1))
    x, y = x * np.cos(a) - y * np.sin(a), x * np.sin(a) + y * np.cos(a)
    x, y = x.astype(F), y.astype(F)
    base = coat_color(st, obj)
    color, coverage, u, v, eyes, nose = fur(st, kind, x, y, base, yaw)
    color = blur(color, 0.47)
    if atmosphere in ("night", "neon", "snow"):
        light = (
            rgb("7196e3")
            if atmosphere == "night"
            else rgb("dfeaff")
            if atmosphere == "snow"
            else rgb("a5a2ce")
        )
        color *= light
        if atmosphere == "neon":
            color += (np.maximum(0, x * st.side - 0.26) ** 2)[..., None] * rgb("fb1257")
            color += (np.maximum(0, -x * st.side - 0.17) ** 2)[..., None] * rgb("05cfff")
        else:
            color += (np.maximum(0, x * st.side - 0.53) ** 2)[..., None] * rgb("7bf9ff")
    color = mix(scene, color, coverage)
    color = guard_hairs(st, color, coverage, u, v)
    for side in (-1, 1):
        c, mask = iris(st, (x - eyes[0]) * side - eyes[1], y - eyes[2], kind, side, yaw)
        color = mix(color, c, mask)
    color = muzzle(st, color, x - nose[0], y - nose[1], kind)
    color = whiskers(st, color, cx, cy, scale, a, nose, yaw, kind)
    return color
