"""Project thin three-dimensional strokes against a pinhole camera depth buffer.

The hair volume and lid folds are distance fields. Individual lashes and
loose strands below pixel width use a supersampled, depth-tested coverage
pass. The same camera and head transforms apply to both.
"""

import numpy as np
from PIL import Image, ImageDraw
from .field import F, sstep


class Camera:
    def __init__(self, origin, fov, width, height):
        self.origin = np.array(origin, F)
        self.focal = width / (2 * fov)
        self.width, self.height = width, height

    def project(self, head, points):
        """Points are in unwarped head units. Depth is radial ray distance."""
        p = head.to_world(*np.moveaxis(points, -1, 0)) - self.origin
        x, y, z = np.moveaxis(p, -1, 0)
        return np.stack(
            (
                self.width * 0.5 - self.focal * x / z,
                self.height * 0.5 + self.focal * y / z,
                np.linalg.norm(p, axis=-1),
            ),
            axis=-1,
        )


def coverage(g, head, curves, widths, alphas, tolerance=0.006):
    """Rasterize tapering hairs in a local tile and reject covered sections."""
    height, width = g["depth"].shape
    samples = max(2, min(8, round(2200 / width)))
    camera = g["camera"]
    lines = camera.project(head, curves)
    x, y, depth = np.moveaxis(lines, -1, 0)
    ix, iy = np.clip(x, 0, width - 1).astype(int), np.clip(y, 0, height - 1).astype(int)
    visible = (depth < g["depth"][iy, ix] + tolerance) & (x >= 0) & (x < width) & (y >= 0) & (y < height)
    pixels = np.zeros((height, width), F)
    if not visible.any():
        return pixels
    left, right = max(0, ix[visible].min() - 3), min(width, ix[visible].max() + 4)
    top, bottom = max(0, iy[visible].min() - 3), min(height, iy[visible].max() + 4)
    tile = Image.new("L", ((right - left) * samples, (bottom - top) * samples))
    pen = ImageDraw.Draw(tile)
    paths = ((lines[:, :, :2] - [left, top]) * samples).round().astype(int)
    diameter = widths * camera.focal * samples / depth[:, 0]
    # Draw the wispiest strokes first so overlapping roots stay dark.
    for i in np.argsort(alphas):
        valid = visible[i]
        if valid.sum() < 2:
            continue
        cuts = np.flatnonzero(np.diff(np.r_[False, valid, False])).reshape(-1, 2)
        for start, stop in cuts:
            if stop - start < 2:
                continue
            taper = max(1, min(stop - start - 1, round(0.57 * len(valid)) - start))
            for offset, segment in enumerate(
                (paths[i, start : start + taper + 1], paths[i, start + taper : stop])
            ):
                if len(segment) < 2:
                    continue
                w = diameter[i] * (1 - 0.50 * offset)
                a = alphas[i] * (1 - 0.31 * offset) * min(1, w)
                pen.line(segment.ravel().tolist(), round(255 * a), max(1, round(w)))
    tile = tile.resize((right - left, bottom - top), Image.Resampling.LANCZOS)
    pixels[top:bottom, left:right] = np.asarray(tile, dtype=F) / 255
    return pixels


def forehead(head, x, y):
    """Solve for the skin, including the smooth blend into the cranium.

    The unblended relief can sit inside the forehead by several hair
    widths. The SDF has a local z slope near 0.62 over the orbital ridge.
    """
    z = head.relief(x, y)
    for _ in range(4):
        z -= 1.5 * head.skin_head(x, y, z)
    return z


def eyebrow_hairs(g, head):
    """Overlapping, tapered hairs over a posed superciliary arch."""
    from .eyes import brow_path

    rng = np.random.default_rng(head.seed + 1432)
    t = np.linspace(0, 1, 10, dtype=F)[None, :]
    curves, widths, alpha = [], [], []
    count = 298
    for side in (-1, 1):
        # Inner tufts grow nearly upright. The two rows meet along the
        # ridge, with the outer hairs swept towards the temple.
        spread = head.p["brow_spread"]
        f = rng.uniform(0.043 + spread, 0.219 + 0.5 * spread, (count, 1)) - head.action.squeeze
        x = side * f
        base, radius, u = brow_path(head, x)
        start = np.clip(rng.normal(-0.17, 0.692, (count, 1)), -1.46, 1.31)
        vertical = sstep(0.42, 0.03, u)
        start -= vertical * 0.38
        sweep = 0.014 + 0.021 * sstep(0.0, 0.73, u)
        length = rng.uniform(0.72, 1.24, (count, 1))
        length *= sstep(1.06, 0.77, u) * 0.46 + 0.54
        along = length * (sweep - 0.009 * vertical + rng.normal(0, 0.0034, (count, 1)))
        xx = x + side * along * t
        centre, extent, _ = brow_path(head, xx)
        # The forward rows bend over and the top row grows downward.
        end = 0.18 + 0.71 * vertical + start * 0.27 + rng.normal(0, 0.39, (count, 1))
        arch = rng.uniform(0.12, 0.45, (count, 1)) * (1.04 - start * 0.4)
        yy = centre + extent * ((1 - t) * start + t * end + arch * 4 * t * (1 - t))
        zz = forehead(head, xx, yy) + 0.00055 + 0.0024 * t * (1 - t)
        curves.append(np.stack([xx, yy, zz], -1))
        widths.append(rng.uniform(0.00052, 0.00132, count))
        strength = sstep(-0.04, 0.145, u) * sstep(1.07, 0.70, u)
        alpha.append(rng.uniform(0.38, 0.81, count) * strength[:, 0])
    ink = coverage(g, head, np.concatenate(curves), np.concatenate(widths), np.concatenate(alpha))
    from scipy.ndimage import gaussian_filter

    # Each strand shades its neighbours very slightly.
    ink = ink * 0.77 + 0.28 * gaussian_filter(ink, max(0.52, 0.00072 * g["camera"].focal))
    shade = ink[..., None] * (g["mat"] == 0)[..., None]
    # Light brow hair still casts a soft shadow at its root.
    brow = np.minimum(head.hair_col, head.skin * 0.18)
    tint = np.clip(brow / (head.skin + 0.0001), 0, 0.26)
    g["color"] *= 1 - 0.82 * shade * (1 - tint)
    g["albedo"] *= 1 - 0.84 * shade * (1 - tint)


def eyelashes(g, head):
    """Fan lashes out and curl their ends above and below each eyelid."""
    eyebrow_hairs(g, head)
    if not (g["mat"] == 1).any() and head.action.closure < 0.5 and not head.action.wink:
        return
    rng = np.random.default_rng(head.seed + 126)
    t = np.linspace(0, 1, 10, dtype=F)[None, :]
    paths, widths, opacity = [], [], []
    for side in (-1, 1):
        for upper, n in ((True, 98), (False, 52)):
            u = np.sort(rng.uniform(-0.79, 1.0, n))[:, None]
            # A little clustering where adjacent lashes share a follicle.
            phase = rng.uniform(-np.pi, np.pi)
            u += 0.012 * np.sin(59 * u + phase) + 0.005 * np.sin(73 * u - phase)
            x = (head.E[1][0] + u * head.er) * side
            y = head.lids(u * head.er, side)[0 if upper else 1] + head.E[1][1]
            y += rng.uniform(0.0001, 0.0021, (n, 1)) * (1 if upper else -1)
            z = forehead(head, x, y) + 0.0007
            length = (0.021 if upper else 0.012) * rng.uniform(0.67, 1.27, (n, 1)) * sstep(-0.88, -0.24, u)
            length *= head.p["lash"] * (0.57 if head.sex == "m" else 1.0)
            tilt = rng.normal(0, 0.14, (n, 1)) + 0.124 * np.sin(23 * u - phase)
            fan = side * (0.21 + 0.62 * u + tilt)
            px = x + length * fan * t
            py = y + length * ((0.81 if upper else -0.79) * t**2 + tilt * t)
            if upper and head.downcast:
                py -= length * head.downcast * (1.35 * t + 0.11 * t * t)
            if upper:
                closed = head.action.eye_closure(side)
                # The lashes follow the upper lid down as it rotates.
                py -= (1 - head.downcast) * length * t * (1.51 - 0.18 * t) * closed
            # The meniscus is recessed. The hairs leave the outer rim,
            # and curl forward before clearing the fold above the eye.
            pz = z + length * (1.32 * t - 0.57 * t * t)
            pz = np.maximum(pz, forehead(head, px, py) + 0.0007 + 0.0015 * t)
            paths.append(np.stack([px, py, pz], axis=-1))
            widths.append(rng.uniform(0.00054, 0.00127, n))
            opacity.append(rng.uniform(0.41, 0.89, n) * (1 if upper else 0.56))
    ink = coverage(g, head, np.concatenate(paths), np.concatenate(widths), np.concatenate(opacity))
    shade = (0.623 if head.sex == "m" else 0.78) * ink[..., None]
    g["color"] *= 1 - shade
    g["albedo"] *= 1 - shade
    g["lashes"] = ink


def hairline(g, head):
    """Short hairs leave the skin and arch out to meet the thicker cap."""
    from .hair import CENTRE, RADII, hairline

    rng = np.random.default_rng(head.seed + 251)
    count = 2080
    # Clustering follicles makes a few visible wisps at the temples.
    centres = rng.uniform(-1.43, 1.43, count // 10)
    # A softer fringe above and behind the ears of a cropped cut.
    if head.hair in ("short", "bun", "ponytail"):
        centres[:45] = rng.choice([-1, 1], 45) * rng.uniform(1.56, 2.77, 45)
    az = np.repeat(centres, 10) + rng.normal(0, 0.024, count)
    sx, cz = np.sin(az), np.cos(az)
    height = hairline(head, 0.317 * sx, 0.0, CENTRE[2] + 0.317 * cz)
    spread = rng.normal(-0.009, 0.014, count)
    spread += 0.008 * np.sin(21 * az + head.seed % 15)
    spread[::8] -= rng.uniform(0.004, 0.029, len(spread[::8]))
    y = height + spread
    # Find the true root on the head. An ellipsoid approximation alone
    # floats above the temple and passes through the forehead.
    low, high = np.full(count, 0.12, F), np.full(count, 0.47, F)
    for _ in range(10):
        r = (low + high) * 0.5
        d = head.skin_head(r * sx, y, CENTRE[2] + r * cz)
        low, high = np.where(d < 0, r, low), np.where(d >= 0, r, high)
    points = np.stack((high * sx, y, CENTRE[2] + high * cz), axis=-1)
    n = (points - CENTRE) / (np.square(RADII))
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    sweep = np.tanh((points[:, 0] - head.part) / 0.039)
    tangent = np.stack((sweep + 0.16 * np.sin(az * 13), 0.81 - 0.54 * np.abs(az), -0.94 * cz), axis=-1)
    tangent -= n * (n * tangent).sum(axis=-1, keepdims=True)
    tangent /= np.linalg.norm(tangent, axis=1, keepdims=True)
    tangent += rng.normal(0, 0.106, tangent.shape)
    # Coarse guide hairs sweep up from the hairline while the small
    # flyaways occasionally double back.
    flick = np.cross(n, tangent)[:, None, :]
    t = np.linspace(0, 1, 12)[None, :, None]
    length = rng.uniform(0.032, 0.087, (count, 1, 1))
    lift = length * (0.45 * t + 0.15 * np.sin(t * np.pi))
    curves = points[:, None, :] + t * length * tangent[:, None, :] + lift * n[:, None, :]
    curves += flick * np.sin(t * np.pi) * rng.normal(0, 0.0048, (count, 1, 1))
    weight = rng.uniform(0.00056, 0.00143, count)
    alpha = rng.uniform(0.26, 0.728, count) * sstep(-0.048, 0.002, spread)
    # The pinna is skin, but never a hair root.
    ear = sstep(0.864, 1.156, np.abs(az)) * sstep(1.92, 1.63, np.abs(az))
    alpha *= 1 - ear * sstep(0.148, 0.067, y)
    return coverage(g, head, curves, weight, alpha)


def bangs(g, head):
    """Taper groups of fringe hairs over the brow from the actual hair cap."""
    from .hair import cap, hairline
    from scipy.ndimage import gaussian_filter1d

    rng = np.random.default_rng(head.seed + 1715)
    groups, strands = 106, 20
    t = np.linspace(0, 1, 24, dtype=F)[None, :]
    u = rng.uniform(-0.242, 0.242, (groups, 1))
    side = np.sign(u)
    # The central locks hang nearly vertically, the outer ones bend
    # toward the temples. The tips approach the forehead again.
    bend = rng.uniform(-0.015, 0.018, (groups, 1)) + 0.023 * side
    x = u + (0.019 * (head.part - u) - bend) * (1 - t) + 0.008 * np.sin(8 * t + 24 * u)
    ends = hairline(head, u, 0, 0.345) - rng.uniform(0.016, 0.055, (groups, 1))
    y = 0.332 + t * (ends - 0.332)
    lo = np.full_like(x, 0.176)
    hi = np.full_like(x, 0.553)
    for _ in range(10):
        z = 0.5 * (lo + hi)
        d = cap(head, x, y, z, head.skin_head(x, y, z))
        lo, hi = np.where(d < 0, z, lo), np.where(d < 0, hi, z)
    z = gaussian_filter1d(hi, 2.04, axis=1)
    # Let fine tips leave the solid cap without falling through the brow.
    # Continue the front of the lock past the solid hairline. Taper
    # back towards skin only once the tips are over the forehead.
    body = 0.041 * sstep(0.21, 0.78, t)
    z = np.maximum(z, forehead(head, x, y) + 0.009 + body)
    z += 0.013 * np.sin(np.pi * t) - 0.007 * t**7
    scale = np.array([0.0043, 0.0062, 0.0066], F)
    guides = np.stack((x, y, z), axis=-1)
    n = groups * strands
    locks = np.repeat(guides, strands, axis=0)
    locks += rng.normal(size=(n, 1, 3)) * scale
    locks += t[..., None] ** 2 * rng.normal(size=(n, 1, 3)) * scale
    return tint(g, head, locks, rng, density=2.57)


def ringlets(g, head, mask, rng):
    """Drop small helices along clumps. A curl's lifted arc catches a glint."""
    from .hair import direction

    yy, xx = np.nonzero(mask)
    count = min(1830, len(xx))
    index = rng.choice(len(xx), count, replace=False)
    iy, ix = yy[index], xx[index]
    base = g["local"][iy, ix]
    normal = g["normal"][iy, ix] @ head.R
    flow = direction(head, *base.T).T

    def unit(v):
        return v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 0.001)

    across = unit(np.cross(normal, flow))
    down = unit(np.cross(across, normal))
    # Overlapping families of small coils with occasional long curls.
    rad = rng.uniform(0.007, 0.021, (count, 1, 1))
    pitch = rng.uniform(0.027, 0.087, (count, 1, 1))
    t = np.linspace(0.0, 1.0, 23, dtype=F)[None, :, None]
    angle = t * rng.uniform(6.6, 10.0, (count, 1, 1)) + rng.uniform(0, 6.28, (count, 1, 1))
    path = base[:, None, :] + down[:, None, :] * (t * pitch + 0.31 * rad * np.sin(angle))
    path += across[:, None, :] * rad * np.cos(angle)
    path += normal[:, None, :] * rad * (0.73 + np.sin(angle))
    widths = rng.uniform(0.0012, 0.0039, count)
    dark = coverage(g, head, path, widths, rng.uniform(0.21, 0.74, count))
    sheen = coverage(
        g, head, path + 0.16 * rad * across[:, None, :], widths * 0.44, rng.uniform(0.15, 0.56, count)
    )
    # Pull a fine bright line out of each curl on the key side.
    light = np.clip(g["light"] * 0.7 + 0.40, 0.11, 1.0)[..., None]
    g["color"] *= 1 - 0.68 * (dark * mask)[..., None]
    g["color"] += (sheen * mask)[..., None] * light * (head.hair_col * 0.26 + 0.054)
    g["albedo"] *= 1 - 0.65 * (dark * mask)[..., None]
    return np.maximum(dark, sheen)


def brushed(g, head):
    """Integrate guides over the skull, then lift them onto the hair surface.

    Work in the frame of an ellipsoid. Motion on the unit sphere can be
    projected back to the actual cap in one batched root search. The same
    flow then determines highlights, bundles and the loose outer fibres.
    """
    from .hair import CENTRE, RADII, direction, hairline, cap
    from scipy.ndimage import gaussian_filter1d

    rng = np.random.default_rng(head.seed + 4701)
    number, strands, steps = 144, 11, 34
    cropped = head.hair == "short"
    hanging = head.hair in ("long", "bob")
    extent = 0.851 if cropped else 1.161
    angle = rng.uniform(-extent, extent, number)
    if hanging:
        near = number // 2
        angle[:near] = head.part / 0.37 + rng.normal(0, 0.114, near)
    y = hairline(head, 0.34 * np.sin(angle), 0, 0.34 * np.cos(angle) + CENTRE[2])
    root = rng.uniform(-0.009 if cropped else -0.013, 0.057, number)
    y += root
    radii, centre = np.array(RADII, F), np.array(CENTRE, F)
    v = np.clip((y - centre[1]) / radii[1], -0.99, 0.99)
    r = np.sqrt(1 - v * v)
    point = np.stack([r * np.sin(angle), v, r * np.cos(angle)], axis=1)
    length = rng.uniform(0.24, 0.57, (number, 1))
    if cropped:
        length *= 0.51
    apart = rng.normal(0, 0.071, (number, 3))
    guides = []
    for _ in range(steps):
        guides.append(point)
        tangent = (direction(head, *(point * radii + centre).T).T + apart) / radii
        if cropped:
            tangent[:, 1] += 0.88
        elif hanging:
            # At the part the locks have to clear the brow before they
            # can fall. Guide the roots out toward the temporal line.
            xx, yy, zz = (point * radii + centre).T
            across = sstep(0.282, 0.153, np.abs(xx)) * sstep(0.133, 0.282, zz)
            tangent[:, 1] += 1.65 * across
            tangent[:, 0] += 2.06 * across * np.tanh((xx - head.part) / 0.043)
        tangent -= point * (tangent * point).sum(axis=1, keepdims=True)
        tangent /= np.maximum(1e-5, np.linalg.norm(tangent * radii, axis=1, keepdims=True))
        point = point + tangent * (length / (steps - 1))
        point /= np.linalg.norm(point, axis=1, keepdims=True)
    path = np.stack(guides, axis=1) * radii
    lo, hi = np.full((number, steps), 0.72), np.full((number, steps), 1.541)
    for _ in range(10):
        f = 0.5 * (lo + hi)
        x, y, z = np.moveaxis(centre + path * f[..., None], -1, 0)
        d = head.skin_head(x, y, z)
        hit = np.minimum(d, cap(head, x, y, z, d)) < 0
        lo, hi = np.where(hit, f, lo), np.where(hit, hi, f)
    t = np.linspace(0, 1, steps)[None, :]
    lift = rng.uniform(0.003, 0.031, (number, 1)) * np.sin(np.pi * t)
    free = np.arange(number) % 11 == 0
    lift[free] += rng.uniform(0.006, 0.027, (free.sum(), 1)) * t**2
    offset = gaussian_filter1d(hi, 1.75, axis=1) - 0.008 + lift
    if cropped or hanging:
        # Outside the hair cap the root search can hit the forehead,
        # an eyelid or the ear. Stop the guide when it leaves the part.
        px, py, pz = np.moveaxis(centre + path * offset[..., None], -1, 0)
        past = hairline(head, px, py, pz) - py
        if hanging:
            past -= 0.122 * sstep(0.173, 0.283, np.abs(px)) + 0.022
        retreat = np.maximum.accumulate(np.maximum(0, past - 0.009), axis=1)
        offset -= np.minimum(0.4, 1.64 * retreat)
    curve = centre + path * offset[..., None]
    # Correlated drift along a lock. The tips spread and lift a little.
    n = number * strands
    t = t[..., None]
    phase = rng.uniform(0, 2 * np.pi, (n, 1, 3))
    jitter = rng.normal(0, 0.0033, (n, 1, 3)) + (0.0016 + 0.0024 * t) * np.sin(5 * t + phase)
    curves = np.repeat(curve, strands, axis=0) + jitter
    return tint(g, head, curves, rng)


def sweep(g, head):
    """Loose gathered hair. Bunches leave a side part and drift past the ears."""
    if head.fringe != "side":
        return brushed(g, head)
    from .hair import CENTRE, cap

    rng = np.random.default_rng(head.seed + 851)
    # Each guide runs from the part across the forehead, then turns behind
    # the temple. A few bunches escape the tie, curling down past the ear.
    guides, lock = 63, 16
    n = guides * lock
    side = 1 if head.part < 0 else -1
    sign = np.where(np.arange(guides) % 3 == 0, -side, side)[:, None]
    t = np.linspace(0, 1, 42, dtype=F)[None]
    part = head.part / 0.415
    loose = (np.arange(guides) % 4 == 0)[:, None]
    hang = (np.arange(guides) % 7 == 0)[:, None]
    along = t * (1 - hang * 0.36 * t**3)
    angle = part + (sign * 1.81 - part) * along
    angle += rng.normal(0, 0.043, (guides, 1))
    arc = np.sin(np.pi * t)
    slope = rng.uniform(0.063, 0.126, (guides, 1)) - loose * 0.071
    y = 0.324 + head.p["hairline"] + slope * arc - 0.272 * t**1.5
    y += rng.normal(0.005, 0.020, (guides, 1)) + 0.023 * np.sin(angle * 8 + sign * 1.73)
    y -= hang * t**2 * rng.uniform(0.121, 0.301, (guides, 1))
    y -= 0.024 * (side == sign) * np.sin(1.45 * np.pi * t)
    # Find the furthest skin/cap crossing on each azimuth. A swept lock
    # is tangent to that surface except for a lifted arc and its free end.
    sn, cs = np.sin(angle), np.cos(angle)
    low, high = np.full_like(angle, 0.19), np.full_like(angle, 0.63)
    for _ in range(10):
        r = (low + high) * 0.5
        x, z = r * sn, r * cs + CENTRE[2]
        d = head.skin_head(x, y, z)
        hit = np.minimum(d, cap(head, x, y, z, d)) < 0
        low, high = np.where(hit, r, low), np.where(hit, high, r)
    from scipy.ndimage import gaussian_filter1d

    r = gaussian_filter1d(high, 2.8, axis=1)
    r += -0.007 + rng.uniform(0.008, 0.038, (guides, 1)) * arc
    r += 0.014 * np.sin(12 * t) * loose
    r += (0.085 + 0.032 * np.sin(23 * t)) * hang * t**2

    # Wisp-scale deviations keep roots in groups. The tips can separate.
    def scatter(v, amount):
        phase = rng.uniform(0, 2 * np.pi, (n, 1))
        v = np.repeat(v, lock, axis=0)
        return v + amount * (rng.normal(0, 1, (n, 1)) + (0.3 + t) * np.sin(7 * t + phase))

    angle = scatter(angle, 0.018)
    r, y = scatter(r, 0.004), scatter(y, 0.005)
    curves = np.stack((r * np.sin(angle), y, r * np.cos(angle) + CENTRE[2]), axis=-1)
    return tint(g, head, curves, rng)


def tips(g, head):
    """Let small bunches separate from the last segment of each guide."""
    from .hair import wave_phase

    rng = np.random.default_rng(head.seed + 633)
    count = 115
    guides = np.stack([p[-2:] for p, r in head.locks])
    source, target = np.moveaxis(np.repeat(guides, count, axis=0), 1, 0)
    n = len(source)
    theta = rng.uniform(-np.pi, np.pi, (n, 1))
    radial = np.hstack((np.cos(theta), np.zeros_like(theta), np.sin(theta)))
    sections = np.linspace(0, 1, 18, dtype=F)[None, :, None]
    spread = rng.uniform(0.68, 1.13, (n, 1))
    # The outside fibres travel further round the head. Let some ends
    # curl in toward the chin and let others spread past the silhouette.
    first = source + radial * 0.042 * spread
    last = target + radial * 0.032 * spread
    last[:, 0] -= np.sign(last[:, 0]) * rng.uniform(0.003, 0.032, n)
    last[:, 1] -= rng.uniform(0.003, 0.073, n)
    last[:, 2] += rng.uniform(0.007, 0.044, n)
    control = (first + last) * 0.5 + radial * rng.uniform(0.011, 0.047, (n, 1))
    paths = (
        (1 - sections) ** 2 * first[:, None, :]
        + 2 * sections * (1 - sections) * control[:, None, :]
        + sections**2 * last[:, None, :]
    )
    if head.wavy:
        x, y, z = np.moveaxis(paths, -1, 0)
        phase = wave_phase(head, x, y, z)
        fall = sstep(0.29, -0.102, y)
        paths[..., 0] += 0.035 * fall * np.sin(phase)
        paths[..., 2] += 0.023 * fall * np.cos(phase)
    return tint(g, head, paths, rng)


def tint(g, head, curves, rng, density=1.0):
    """Colour projected fibres over the scalp, face and background."""
    n = len(curves)
    widths = rng.uniform(0.00069, 0.00174, n) * np.sqrt(density)
    alpha = rng.uniform(0.29, 0.79, n)
    dark = coverage(g, head, curves[::2], widths[::2], alpha[::2])
    light = coverage(g, head, curves[1::2], widths[1::2], alpha[1::2])
    hair = g["mat"] == 2
    # Use the light at neighbouring roots to colour strands against skin.
    from scipy.ndimage import distance_transform_edt

    if "nearest_hair" not in g:
        g["nearest_hair"] = distance_transform_edt(~hair, return_distances=False, return_indices=True)
    iy, ix = g["nearest_hair"]
    ink = dark + light - dark * light
    if density != 1.0:
        ink = 1 - np.maximum(0, 1 - ink) ** density
    # Average multiple roots, otherwise a single bright follicle streaks
    # straight down the forehead wherever its ray is the nearest sample.
    from scipy.ndimage import gaussian_filter

    sigma = max(0.75, hair.shape[1] * 0.006)
    shade = gaussian_filter(hair.astype(F), sigma)
    mean = gaussian_filter(g["color"] * hair[..., None], (sigma, sigma, 0))
    pigment = (mean[iy, ix] / np.maximum(0.01, shade[iy, ix, None])) * (1 - 0.55 * dark + 0.85 * light)[
        ..., None
    ]
    g["color"] += (ink * g["hit"])[..., None] * (pigment - g["color"])
    g["albedo"] += (ink * g["hit"])[..., None] * (head.hair_col - g["albedo"])
    return 0.89 * ink * ~g["hit"]
