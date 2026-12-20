"""Fine hair at subpixel width. Coarse volume and occlusion come from the SDF."""

import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates, binary_erosion
from PIL import Image, ImageDraw
from .hair import direction as growth
from .field import sstep


def root_tone(g, head, scalp):
    """Deepen pigment near the part and reduce the helmet-like hairline."""
    from .hair import hairline
    from .field import sstep, vnoise

    if not scalp.any():
        return
    x, y, z = g["local"][scalp].T
    edge = y - hairline(head, x, y, z)
    front = sstep(-0.042, 0.213, z)
    behind = sstep(0.034, -0.105, z)
    noise = vnoise(47 * x, 37 * y, 36 * z + head.seed % 61)
    group = vnoise(19 * x, 9 * y, 13 * z + head.seed % 109)
    gap = edge + 0.029 * (noise - 0.5)
    root = np.exp(-((gap / (0.059 + 0.048 * group)) ** 2))
    part = x - head.part - 0.050 * (z - 0.085)
    division = np.exp(-((part / 0.045) ** 2)) * front * sstep(0.263, 0.356, y) * sstep(0.504, 0.325, y)
    if head.curls or head.fringe == "full":
        division *= 0
        root *= 0.29
    gain = 0.845 + 0.274 * group + 0.125 * (noise - 0.50)
    # The growth edge stops at the short hairs. Longer locks in front of
    # the ears must not acquire the dark outline of a second hairline.
    if head.hair in ("long", "bob"):
        root *= sstep(0.106, 0.257, y)
    else:
        root *= 0.94 + 0.20 * behind
    shade = (0.311 + 0.17 * front) * root + 0.25 * division
    if head.hair == "buzz":
        shade *= 0.065
    shade *= 0.86 + 0.46 * (noise - 0.5)
    gain *= 1 - np.clip(shade, 0, 0.77)
    lum = float(head.hair_col.mean())
    if lum > 0.153:
        gain *= 0.834
    g["color"][scalp] *= gain[:, None]
    g["albedo"][scalp] *= 1 - 0.64 * shade[:, None]
    # A very narrow glimpse of scalp where the hair separates.
    if head.hair in ("long", "bob", "ponytail", "bun", "short") and not head.curls and head.fringe != "full":
        split = part + 0.0032 * np.sin(46 * z + (head.seed % 37)) + 0.006 * (noise - 0.5)
        scalp_width = 0.0029 if head.hair == "short" else 0.0043
        strip = np.exp(-((split / scalp_width) ** 2)) * division * sstep(0.000, 0.084, edge)
        skin_color = head.skin * np.clip(0.18 + 0.42 * g["light"][scalp, None], 0.114, 0.58)
        reveal = strip[:, None] * (0.102 + 0.081 * noise[:, None])
        g["color"][scalp] += reveal * (skin_color - g["color"][scalp])
        g["albedo"][scalp] += reveal * (head.skin - g["albedo"][scalp])
    # At the nape of a short cut and the temples, short hairs reveal
    # some scalp. Use the skin illumination directly beside the roots.
    curtain = head.fringe == "full"
    if curtain or head.hair in ("short", "bun", "ponytail", "buzz"):
        skin = g["mat"] == 0
        sigma = max(0.83, (0.021 if head.hair == "buzz" else 0.009) * skin.shape[1])
        area = gaussian_filter(skin.astype(np.float32), sigma)[scalp]
        contact = sstep(0.01, 0.64, area) * sstep(0.061, -0.024, gap)
        near = gaussian_filter(g["color"] * skin[..., None], (sigma, sigma, 0))[scalp]
        mix = near / np.maximum(area[:, None], 0.006)
        if head.hair == "buzz":
            # Tiny bristles let most of the scalp show at the hairline.
            # Avoid a shadow seam where the cap ends over the temple.
            # Resolve the closely cut shafts as points of varied length.
            tips = vnoise(x * 395, y * 241, z * 357 + head.seed % 131)
            fade = sstep(0.009, 0.21, area) * sstep(0.052, -0.006, gap)
            fade *= 0.54 + 0.37 * noise + 0.68 * tips
            g["color"][scalp] *= (0.616 + 0.79 * tips)[:, None]
        elif curtain:
            # Taper the solid volume into the projected strands. Warm
            # light from skin shows through between groups of fine tips.
            taper = sstep(0.021, 0.35, area) * sstep(0.024, -0.006, edge)
            fade = taper * sstep(0.08, 0.241, z) * (0.248 + 0.287 * noise)
        else:
            fade = contact * (0.67 + 0.80 * behind) * (0.37 + 0.79 * noise)
        g["color"][scalp] += np.minimum(fade[:, None], 0.883 if head.hair == "buzz" else 0.68) * (
            mix - g["color"][scalp]
        )


def silver(g, head, hair, x, y, z, signal, beard):
    """Follow the comb direction with alternating pigmented and pale fibres."""
    age = head.p["age"]
    mixed, chin = head.p["silver_hair"], head.p["silver_beard"]
    if age <= 0.19 and not (mixed or chin):
        return
    temple = sstep(0.149, 0.279, np.abs(x)) * sstep(0.435, 0.211, y)
    inherited = sstep(0.19, 0.88, age) * (0.31 + 0.57 * temple) * sstep(0.34, 1.86, signal)
    if not (mixed or chin):
        g["color"][hair] += (inherited * 0.068)[:, None]
        return
    from .field import vnoise

    # Follicles in a small area grey together. Keep the position of the
    # lock on the head as the camera moves, with finer streaks within it.
    group = vnoise(22 * x, 8 * y, 20 * z + head.seed % 183) - 0.5
    pale = sstep(-0.651, 1.42, signal + 1.54 * group)
    area = 0.0
    if mixed == "temples":
        area = sstep(0.12, 0.87, temple + 0.22 * group)
    elif mixed:
        area = 0.70 + 0.286 * temple
    chosen = np.where(beard, float(chin), area)
    change = np.where(beard, chin, bool(mixed))
    fraction = (chosen * (0.019 + 0.605 * pale))[:, None]
    tint = np.array([0.339, 0.340, 0.347], dtype=np.float32)
    light = (0.115 + 0.72 * np.maximum(0, g["light"][hair])) * (0.32 + 0.68 * g["ao"][hair])
    g["color"][hair] += fraction * (tint * light[:, None] - g["color"][hair])
    g["color"][hair] += (inherited * ~change * 0.068)[:, None]
    g["albedo"][hair] += fraction * (tint - g["albedo"][hair])


def groom(g, head):
    from .strands import hairline
    from .beard import bristles, direction as beard_flow

    if head.beard == "stubble":
        bristles(g, head, np.random.default_rng(head.seed + 438))
    hair = g["mat"] == 2
    scalp = hair & ~g["beard"]
    if not hair.any():
        return
    roots = (
        hairline(g, head)
        if head.fringe != "full" and head.hair != "buzz" and scalp.any()
        else np.zeros_like(hair, dtype=np.float32)
    )
    root_alpha = roots[..., None] * (1 - 0.57 * hair[..., None])
    g["color"] += root_alpha * (0.21 * head.hair_col - g["color"])
    g["albedo"] += root_alpha * (head.hair_col - g["albedo"])
    if head.hair == "buzz":
        root_tone(g, head, scalp)
        if head.p["silver_hair"] and scalp.any():
            from .field import vnoise

            x, y, z = g["local"][scalp].T
            signal = (vnoise(385 * x, 194 * y, 385 * z) - 0.5) * 4.0
            silver(g, head, scalp, x, y, z, signal, np.zeros_like(signal, dtype=bool))
        hair = g["beard"]
        if not hair.any():
            return
    rng = np.random.default_rng(head.seed + 301)
    height, width = hair.shape
    scale = width / 320
    x, y, z = g["local"][hair].T
    # Sweep away from the part and turn down at the temples. Project into
    # camera space so the comb direction follows the head as it turns.
    tangent = growth(head, x, y, z)
    beard = g["beard"][hair]
    if beard.any():
        tangent[:, beard] = beard_flow(x[beard], y[beard], z[beard])
    # Comb over the curvature of the scalp rather than straight across
    # the image. Smooth the normals across little bumps in the volume
    # so the fibres can flow from one clump to its neighbour.
    normal = gaussian_filter(g["normal"] * hair[..., None], (scale * 5.6, scale * 5.6, 0))[hair].T
    normal /= np.maximum(0.01, np.linalg.norm(normal, axis=0))
    world = head.R @ tangent
    world -= 0.64 * normal * np.sum(world * normal, axis=0)
    dx, dy, dz = world
    row, col = np.nonzero(hair)
    dx += dz * (col - 0.5 * width) / g["camera"].focal
    dy -= dz * (row - 0.5 * height) / g["camera"].focal
    field = np.zeros((2, height, width), np.float32)
    field[:, hair] = [-dy, dx]
    field = gaussian_filter(field, (0, 2 * scale, 2 * scale))
    field /= np.maximum(0.001, np.linalg.norm(field, axis=0))
    g["comb"] = np.arctan2(field[0], field[1])
    # Line integral convolution. Sample noise in both directions on curved
    # streamlines, with shorter fibres near the ends of a cropped cut.
    starts = np.array(np.nonzero(hair), dtype=np.float32)
    noise = rng.standard_normal(hair.shape).astype(np.float32)
    signal = noise[hair].copy()
    steps = max(3, round((8 if head.hair == "short" else 14) * scale))
    for direction in (-1, 1):
        points = starts.copy()
        for i in range(steps):
            velocity = np.stack([map_coordinates(f, points, order=1, mode="nearest") for f in field])
            points += direction * velocity
            signal += (1 - i / steps) * map_coordinates(noise, points, order=1, mode="nearest")
    signal = np.clip(signal / max(0.01, signal.std()), -2.5, 2.5)
    fibres = np.zeros_like(noise)
    fibres[hair] = signal
    g["fibres"] = fibres
    # Smooth the ridges between guide locks without bleeding skin or sky.
    sigma = max(0.8, scale * 3.5)
    weight = gaussian_filter(hair.astype(float), sigma)[hair, None]
    light = gaussian_filter(g["color"] * hair[..., None], (sigma, sigma, 0))[hair] / weight
    # Fine, medium and broad bundles share streamlines but carry
    # different amounts of pigment. Short, broken glints are strongest
    # on the outer fibres of each lock.
    middle = gaussian_filter(fibres, max(0.72, 1.10 * scale))[hair]
    broad = gaussian_filter(fibres, max(1.22, 3.17 * scale))[hair]
    tuft = 0.116 * middle + 0.061 * broad
    streaks = np.clip(0.172 * signal + tuft, -0.51, 0.91)
    tint = np.maximum(0.18, 0.877 + streaks)
    sheen = np.maximum(0, 0.44 * signal + tuft) ** 2
    shine = sheen * np.clip(0.34 + g["light"][hair], 0.06, 1.0)
    if head.hair == "braids":
        # Keep the shadow of the overpassing lock at a crossing.
        blend = sstep(-0.028, -0.179, y)[:, None]
        light += 0.71 * blend * (g["color"][hair] - light)
    base = (0.093 * g["color"][hair] + 0.907 * light) * tint[:, None]
    g["color"][hair] = base + shine[:, None] * (0.0033 + head.hair_col * 0.014)
    g["albedo"][hair] *= 0.94 + 0.66 * streaks[:, None]
    if head.hair != "buzz":
        root_tone(g, head, scalp)
    silver(g, head, hair, x, y, z, signal, beard)
    if beard.any():
        from .beard import soften_roots

        soften_roots(g, head)
        ends = bristles(g, head, np.random.default_rng(head.seed + 438))
    g["fringe"] = fringe(scalp, g["depth"], rng, scale) if scalp.any() else np.zeros_like(noise)
    if beard.any():
        whiskers = fringe(g["beard"], g["depth"], rng, scale * 0.43)
        if ends is not None:
            whiskers = np.maximum(whiskers, 0.83 * ends * ~g["hit"])
        g["fringe"] = np.maximum(g["fringe"], whiskers)
    if scalp.any() and not head.curls:
        from .strands import sweep, tips

        if head.fringe != "full" and head.hair in ("bun", "ponytail", "bob", "long", "short"):
            g["fringe"] = np.maximum(g["fringe"], sweep(g, head))
        if head.hair in ("long", "bob"):
            g["fringe"] = np.maximum(g["fringe"], tips(g, head))
    if head.hair == "braids" and scalp.any():
        from . import plaits

        g["fringe"] = np.maximum(g["fringe"], plaits.fibres(g, head))
    if head.fringe == "full" and scalp.any() and not head.curls:
        from .strands import bangs

        g["fringe"] = np.maximum(g["fringe"], bangs(g, head))
    if head.curls and scalp.any():
        from .strands import ringlets

        coils = ringlets(g, head, scalp, rng)
        g["fringe"] = np.maximum(g["fringe"] * 0.32, coils)


def fringe(hair, depth, rng, scale):
    """Trace loose, tapered arcs from the silhouette, respecting nearer surfaces."""
    h, w = hair.shape
    sample = 4
    canvas = Image.new("L", (w * sample, h * sample))
    draw = ImageDraw.Draw(canvas)
    edge = np.array(np.nonzero(hair & ~binary_erosion(hair))).T
    gy, gx = np.gradient(gaussian_filter(hair.astype(float), max(0.9, scale * 3)))
    t = np.linspace(0, 1, 20)
    for y, x in edge[rng.choice(len(edge), min(len(edge), 360), replace=False)]:
        normal = -np.array([gx[y, x], gy[y, x]])
        normal /= max(1e-6, np.linalg.norm(normal))
        tangent = normal[::-1] * [-1, 1]
        if tangent[1] < 0:
            tangent *= -1
        length = rng.uniform(7, 27) * scale
        lift = length * rng.uniform(0.05, 0.26)
        arc = lift * np.sin(t * np.pi * 0.88) - scale
        path = np.array([x, y]) + 0.5 + np.outer(length * t, tangent) + np.outer(arc, normal)
        ix, iy = np.clip(path.astype(int), 0, [w - 1, h - 1]).T
        hidden = np.flatnonzero(depth[iy, ix] < depth[y, x] - 0.06)
        if hidden.size:
            path = path[: hidden[0]]
        if len(path) < 2:
            continue
        alpha = rng.integers(50, 160)
        for j, part in enumerate((path[:12], path[11:])):
            if len(part) > 1:
                draw.line(
                    list(map(tuple, part * sample)),
                    int(alpha * (1 - 0.45 * j)),
                    max(1, round(scale * (2 - j))),
                )
    return np.asarray(canvas.resize((w, h), Image.Resampling.LANCZOS)) / 255.0


def finish(pixels, g):
    """Blend the fine silhouette with nearby hair in the selected medium."""
    if "fringe" not in g:
        return pixels
    rgb = np.asarray(pixels, dtype=np.float32)
    hair = g["mat"] == 2
    from scipy.ndimage import distance_transform_edt

    ys, xs = np.nonzero((g["fringe"] > 0) & ~hair)
    if not ys.size:
        return pixels
    nearest = g.get("nearest_hair")
    if nearest is None:
        nearest = distance_transform_edt(~hair, return_indices=True, return_distances=False)
    row, col = nearest[:, ys, xs]
    if "nearest_hair" in g:
        # Loose strands take the neighbouring lock's colour, averaging
        # stray glints in the medium selected by the artist.
        sigma = max(0.57, hair.shape[1] * 0.0033)
        grouped = gaussian_filter(rgb * hair[..., None], (sigma, sigma, 0))
        weight = gaussian_filter(hair.astype(np.float32), sigma)
        color = grouped[row, col] / np.maximum(0.001, weight[row, col, None])
    else:
        color = rgb[row, col]
    alpha = g["fringe"][ys, xs, None]
    rgb[ys, xs] += alpha * (color - rgb[ys, xs])
    return np.uint8(np.clip(rgb + 0.5, 0, 255))
