"""Skin colour variation and diffusion of the *incident* light in linear space."""

import numpy as np
from .optics import blur

from .field import F, fbm, vnoise, sstep


def bell(q):
    return np.exp(-q * q)


def flecks(x, y, seed, freq):
    """Soft, scattered spots with random radius and density.

    Each grid cell holds at most one dot. Keep the support inside its cell
    so adjacent samples need no neighbour search, even in a close-up.
    """
    u, v = x * freq, y * freq
    i, j = np.floor(u), np.floor(v)
    a, b, c = (vnoise(i, j, seed + k) for k in range(3))
    dx = u - i - 0.24 - 0.52 * a
    dy = v - j - 0.24 - 0.52 * b
    extent = 0.052 + 0.086 * c
    return bell(dx / extent) * bell(dy / (extent * 0.84)) * sstep(0.45, 0.89, c)


def pores(head, x, y, z):
    """Submillimetre pits and their slopes on a curved skin patch.

    A pore has a smooth valley with a slightly raised lip. Place one
    inside a jittered cell of about one millimetre, keeping the taper
    inside the cell. Tilt the grid to avoid horizontal rows on the cheeks.
    """
    seed = head.seed % 313
    u = 202 * (x + 0.48 * y - 0.68 * x * z)
    v = 202 * (y - 0.32 * x + 0.13 * z)
    i, j = np.floor(u), np.floor(v)
    r = vnoise(i, j, seed + 5)
    s = vnoise(i, j, seed + 2)
    size = 0.112 + 0.052 * vnoise(i, j, seed + 7)
    a = (u - i - 0.210 - 0.58 * r) / size
    b = (v - j - 0.210 - 0.58 * s) / size
    d = a * a + b * b
    well = np.exp(-d)
    tzone = bell(x / 0.106) * bell((y + 0.12) / 0.09)
    amount = 0.64 + 0.49 * tzone + head.p["age"] * 0.26
    # Opposing slopes scatter the specular highlight either side of the pit.
    slope = -0.172 * well * amount
    return (a - 0.32 * b) * slope, (b + 0.48 * a) * slope, well * amount


def pigment(head, x, y, z, footprint=0.0):
    """Hemoglobin, melanin and freckles in head-local coordinates."""
    ax = np.abs(x)
    front = sstep(0.065, 0.26, z)

    def patch(cx, cy, w, h):
        return bell((ax - cx) / w) * bell((y - cy) / h)

    cheek = patch(0.175, -0.083 + 0.32 * (ax - 0.166), 0.128, 0.095)
    nose = patch(0.0, -0.117, 0.062, 0.065)
    ears = patch(0.324, -0.025, 0.039, 0.092)
    chin = patch(0.0, -0.36, 0.14, 0.065)
    seed = head.seed % 359
    age = head.p["age"]
    mottle = fbm(x * 29, y * 29 + seed, z * 29, 3) - 0.44
    patches = fbm(x * 8 + seed, y * 8, z * 8, 3) - 0.44
    pin = vnoise(x * 290, y * 290, z * 290 + seed) - 0.5
    # Irregular groups of freckles concentrate across the bridge and
    # upper cheeks. A second, coarser population emerges with age.
    # Wrap the pigment over the nose and temple. Two skew grids,
    # displaced in different directions, break up rows of equal dots.
    u = x + 0.012 * patches - 0.118 * x * (z - 0.3)
    v = y - 0.039 * z + 0.007 * mottle
    spot = flecks(u + 0.26 * v, v - 0.25 * u, seed, 39)
    spot += 0.72 * flecks(u - 0.51 * v, v + 0.41 * u, seed + 13, 63)
    grouping = 0.47 + 1.07 * vnoise(18 * u, 23 * v, seed + 91)
    freckles = head.p["freckles"] * patch(0.116, -0.059, 0.155, 0.091) * spot * grouping
    freckle_tone = 0.59 * (1 - np.exp(-freckles))
    age_spots = 0.49 * age * flecks(x, y, seed + 7, 24) * patch(0.182, -0.025, 0.14, 0.29)
    melanin = (
        (0.315 + 0.225 * age) * mottle + 0.257 * patches + 0.163 * pin - (freckle_tone + age_spots) * front
    )
    blush = (
        0.559 + 0.181 * head.p["smile"] + 0.32 * head.action.marks.get("flush", 0) + 0.938 * head.p["blush"]
    )
    blood = front * (cheek * blush + 0.72 * nose + 0.28 * chin) + 1.1 * ears + 0.96 * mottle + 0.33 * patches
    # Small, diffuse capillary patches in the warm areas. They move
    # with the face and have a different scale from the pigment flecks.
    cluster = vnoise(47 * u, 64 * v, 53 * z + seed)
    capillary = (0.61 * mottle + 1.54 * (cluster - 0.5)) * front
    blood += capillary * (0.42 * nose + 0.68 * cheek + 0.27 * chin)
    base = head.skin * (1 + melanin[:, None])
    base *= 1 + np.minimum(blood, 3.5)[:, None] * np.array([0.048, -0.192, -0.132], F)
    # Slightly cooler around the orbit and jaw. The upper face changes
    # gradually in hue between the temples and brow.
    cool = front * (
        patch(0.12, 0.035, 0.10, 0.064) + (0.42 + 0.39 * (head.sex == "m")) * patch(0.12, -0.29, 0.16, 0.12)
    )
    base *= 1 + cool[:, None] * np.array([-0.16, -0.082, 0.018], F)
    base *= 1 + (patch(0.15, 0.227, 0.175, 0.102) * front)[:, None] * np.array([0.014, 0.006, -0.065], F)
    # Thinner tissue beneath the eyes carries a faint plum tint.
    ex = ax - head.E[1][0]
    trough_y = -0.004 + 0.016 * ((ex - 0.012) / 0.067) ** 2
    trough = (
        patch(head.E[1][0], trough_y, 0.067, 0.027)
        * front
        * (0.122 + 0.409 * age + 0.926 * head.p["under_eye"] ** 1.29)
    )
    base *= 1 - trough[:, None] * np.array([0.24, 0.33, 0.29], F)
    base *= 1 + age * patch(0.16, -0.127, 0.163, 0.314)[:, None] * np.array([-0.033, -0.023, -0.072], F)
    # Vary haemoglobin around the sides of the nose and under the eyes.
    rim = front * patch(0.066, -0.133, 0.023, 0.037)
    sub = front * patch(0.124, 0.014, 0.077, 0.037)
    cheek_tint = front * patch(0.201, -0.094, 0.17, 0.085)
    flush = 0.46 * rim + 0.268 * sub + cheek_tint * (0.24 + 0.95 * mottle)
    base *= 1 + flush[:, None] * np.array([0.048, -0.121, -0.093], F)
    # Slightly darker at the exposed hairline, warmer at the edge of the ear.
    base *= 1 - (0.17 * front * sstep(0.155, 0.36, y))[:, None]
    if head.p["beauty_mark"] is not None:
        side, region = head.p["beauty_mark"]
        ex, ey = head.E[1][:2]
        # Follow the eye, lip or malar pad in the head's local frame.
        if region == "eye":
            cx, cy = ex + 0.034, ey - 0.064
        elif region in ("mouth", "lip"):
            cx, cy = head.action.half_width - 0.024, head.action.mouth_y - 0.201 + head.action.corner
        else:
            cx, cy = 0.168, -0.109 + head.p["cheek_y"] + 0.5 * head.action.corner
        r = np.hypot((x - side * cx) / 0.0062, (y - cy) / 0.0058)
        # A small mark can fall entirely between two sample centres in
        # a thumbnail. Widen its transition to cover one pixel and keep
        # the integrated pigment roughly constant.
        softness = max(0.393, 0.64 * footprint / 0.006)
        coverage = 1.05 / (1.0 + 0.28 * softness**2)
        mole = sstep(0.96 + softness, 0.96 - softness, r + pin * 0.28) * front * coverage
        base *= 1 - mole[:, None] * np.array([0.83, 0.89, 0.87], F)
    return np.maximum(base, 0.0)


def folds(head, x, y, z):
    """Return local slopes and pigment occlusion for fine dynamic creases."""
    age = head.p["age"]
    a = head.action
    front = sstep(0.18, 0.26, z)
    ax = np.abs(x)
    seed = head.seed % 125

    def wrinkle(d, width, envelope):
        # Darken the valley. Opposite slopes on its lips catch the light.
        t = d / width
        valley = envelope * bell(t)
        return valley * t, valley

    ridge = np.zeros_like(x)
    occlusion = np.zeros_like(x)
    lateral = np.zeros_like(x)
    # Frontalis bunching above the raised half of each brow.
    raise_brow = max(0, a.inner + 0.5 * a.outer)
    strength = 0.89 * age + 4 * raise_brow
    if strength > 0.02:
        wiggle = vnoise(19 * x, 7 * y, seed) - 0.5
        interrupted = 0.19 + 1.43 * vnoise(42 * x, 65 * y, seed)
        forehead = bell((x / 0.195) ** 2) * interrupted * strength
        for height, curve, amount in (
            (0.176, 0.027, 0.65),
            (0.206, 0.021, 1.0),
            (0.241, 0.032, 0.85),
            (0.269, 0.016, 0.45),
        ):
            path = height - curve * (x / 0.21) ** 2 + 0.012 * wiggle + 0.009 * bell((ax - 0.11) / 0.073)
            slope, tone = wrinkle(y - path, 0.00285, forehead * amount)
            ridge += slope
            occlusion += tone * 0.294
    # Short fans at the outer eye corners, elongated by a smile.
    smile = max(0, head.p["smile"])
    if age + smile > 0.04:
        across = ax - head.E[1][0] - head.er
        fan = sstep(-0.002, 0.016, across) * bell((across - 0.015) / 0.040)
        # Crows' feet branch, break and turn down with the cheek.
        wiggle = vnoise(36 * x, 64 * y, seed + 16) - 0.5
        variation = 0.11 + 1.28 * vnoise(96 * x, 97 * y, seed + 11)
        for angle, bend, offset in (
            (-0.51, -0.70, -0.011),
            (-0.217, -1.9, -0.006),
            (0.021, 0.73, 0.001),
            (0.31, 0.34, 0.004),
        ):
            path = 0.046 + across * (angle + bend * across) + offset + 0.0048 * wiggle
            slope, tone = wrinkle(y - path, 0.00221, fan * variation * (age + 0.33 * smile))
            ridge += slope
            occlusion += 0.31 * tone
    # Vertical corrugator at the nasal root, strongest in a frown.
    tension = 0.50 * age + 22 * a.squeeze
    if tension > 0.02:
        path = 0.014 + 1.95 * (y - 0.091) ** 2
        slope, tone = wrinkle(ax - path, 0.0042, bell((y - 0.132) / 0.044) * tension)
        lateral += np.sign(x) * slope
        occlusion += tone * 0.31
    # Fine folds follow the vermilion border and mouth corners in age.
    if age > 0.1:
        u = ax / a.half_width
        furrow = vnoise(133 * x, 11 * y, seed + 13) - 0.5
        mask = bell((y + 0.245 - a.mouth_y) / 0.063) * sstep(1.14, 0.44, u) * age
        lateral += 0.72 * mask * furrow
        occlusion += 0.16 * mask * np.maximum(0, furrow)
        path = a.half_width + 0.24 * (-y - 0.24) + 0.003 * np.sign(x)
        slope, tone = wrinkle(ax - path, 0.0053, bell((y + 0.271) / 0.045) * age)
        lateral += slope * np.sign(x)
        occlusion += 0.35 * tone
        # Crescent folds under the orbit follow the same arc as the relief.
        offset = ax - head.E[1][0]
        hoop = y + 0.020 - 0.020 * (offset / 0.061) ** 2
        fade = age * bell(offset / 0.064) * sstep(0.031, -0.006, y)
        for shift, amount in ((0.0, 0.34), (0.009, 0.16), (-0.017, 0.19)):
            slope, tone = wrinkle(hoop + shift, 0.0038, fade)
            ridge += 0.62 * slope
            occlusion += amount * tone
        # Secondary creases run around the outside of the cheek fold.
        path = 0.106 - 0.71 * (y + 0.169) - 1.29 * (y + 0.169) ** 2
        slope, tone = wrinkle(ax - path, 0.0044, bell((y + 0.189) / 0.073) * age)
        lateral += 0.57 * slope * np.sign(x)
        occlusion += 0.22 * tone
    return -0.35 * lateral * front, -0.32 * ridge * front, np.clip(occlusion * front, 0, 0.60)


def scatter(irradiance, depth, pixels, shape, pixels_per_unit):
    """Screen-space diffusion. Only visible skin contributes to the blur.

    Each column of the four tint weights sums to one. Preserve constant
    illumination, travel further in red, and keep pigment and gloss sharp.
    """
    if not pixels.size:
        return np.empty((0, 3), F)
    h, w = shape
    buffer = np.zeros((h * w, 3), F)
    buffer[pixels, 0] = 1
    buffer[pixels, 1] = irradiance
    buffer[pixels, 2] = depth
    result = irradiance[:, None] * np.array([0.081, 0.156, 0.21], F)
    for radius, tint in (
        (0.0030, (0.193, 0.31, 0.39)),
        (0.0095, (0.367, 0.36, 0.313)),
        (0.023, (0.359, 0.174, 0.087)),
    ):
        sigma = radius * pixels_per_unit
        blurred = blur(buffer.reshape(h, w, 3), sigma)
        count, light, distance = blurred.reshape(-1, 3)[pixels].T
        count = np.maximum(count, 1.0e-7)
        # Reject samples that straddle a large jump, e.g. jaw over neck.
        nearby = np.exp(-(((distance / count - depth) / (0.006 + 2.4 * radius)) ** 2))
        sample = irradiance + (light / count - irradiance) * nearby
        result += sample[:, None] * np.array(tint, F)
    return result


def curvature(normal, material, pixels_per_unit):
    """Estimate access to ambient light from nearby surface orientations.

    Follow the divergence of the projected unit normal at the scale of
    a lip roll, a lid and a cheek. A fold sees less of the room and more
    warm reflected light. Normalize by coverage to keep a bright outline
    from forming where hair, clothes or sky replace skin. A sloping plane
    with a constant normal has zero curvature, even at the silhouette.
    """
    if min(material.shape) < 2:
        return np.zeros_like(material, dtype=F)
    tissue = (material == 0) | (material == 1) | (material == 4)
    nx, ny = normal[..., 0], normal[..., 1]
    planes = np.stack((nx * tissue, ny * tissue, tissue), axis=-1)
    bend = np.zeros_like(material, dtype=F)
    for radius, weight in ((0.0039, 0.41), (0.013, 0.57), (0.034, 0.54)):
        sigma = max(0.86, radius * pixels_per_unit)
        u, v, coverage = blur(planes, sigma).transpose(2, 0, 1)
        inverse = 1 / np.maximum(0.0001, coverage)
        # The eye-space y axis is opposite the row index.
        difference = np.gradient(u * inverse, axis=1) - np.gradient(v * inverse, axis=0)
        bend += weight * sigma * difference * coverage
    return np.tanh(2.64 * bend) * tissue


def reflection(half_cos, view_cos, shine, roughness, pores):
    """Two peak-normalized GGX lobes for epidermis and surface film.

    The broad lobe follows the diffuse colour roll-off. The narrow,
    disrupted lobe varies with local oiliness. The light has a finite
    width even at the smoothest point on the face.
    """
    sin2 = 1.0 - half_cos * half_cos

    def lobe(alpha):
        a2 = alpha * alpha
        return (a2 / (a2 + (1 - a2) * sin2)) ** 2

    broad = lobe(0.412 + 0.072 * roughness)
    film = lobe(0.155 + 0.051 * roughness)
    fresnel = 0.030 + 0.97 * (1 - view_cos) ** 5
    # Grazing microfacets shadow one another near the silhouette.
    visible = sstep(0.0, 0.31, view_cos)
    specular = (0.039 * broad + 0.084 * pores * film) * shine
    return specular * (0.84 + 1.18 * fresnel) * visible


def creases(head, x, y, z):
    """Fold valleys in local coordinates. Fine grooves retain contact shade
    even when lit from the front. Boldest at the nose wing and eye corner.
    """
    age, act = head.p["age"], head.action
    smile = max(0.0, head.p["smile"])
    ax = np.abs(x)
    front = sstep(0.18, 0.30, z)
    # Nasolabial folds curve around the arch, not into the lip corners.
    d = np.clip(-y - 0.144, 0, 0.21)
    path = 0.070 + 0.83 * d - 1.64 * d * d + 0.013 * smile
    folded = 0.083 + 0.217 * age + 0.089 * smile
    fold = folded * bell((ax - path) / 0.010) * bell((y + 0.194) / 0.068)
    # Outer edges of the alae turn towards the nostrils under the tip.
    from .nose import base_height, dimensions

    tip = base_height(head.p)
    nx = ax / head.p["nose_w"]
    r = np.hypot((nx - 0.047) / 0.024, (y - tip + 0.014) / 0.024)
    wing = 0.304 * bell((r - 1.0) / 0.307) * sstep(0.039, 0.065, nx - 0.51 * (y - tip))
    # Trace the alar crease round the *back* of the wing as well.
    # This side is visible as the head turns into profile.
    rear = z - dimensions(head.p)[3] + 0.010 + 0.19 * (y - tip)
    arc = np.hypot(rear / 0.027, (y - tip + 0.014) / 0.029)
    turn = sstep(0.043, 0.069, nx) * sstep(0.019, -0.014, rear)
    wing += 0.284 * bell((arc - 1.0) / 0.33) * turn * sstep(0.101, 0.073, nx)
    alar_shadow = 0.303 * bell((y - tip + 0.035) / 0.013) * bell((nx - 0.039) / 0.033)
    alar_shadow += 0.096 * bell((y - tip + 0.041) / 0.014) * bell(nx / 0.068)
    # This crease follows the lower pad as the jaw swings down.
    under_lip = y + 0.251 + act.chin_fold - act.mouth_y
    chin = 0.244 * bell(under_lip / 0.016) * bell(ax / 0.058)
    if head.p["dimples"]:
        from .lips import dimple

        fold += (0.094 + 0.154 * smile) * dimple(act, x, y)
    return front * (fold + wing + alar_shadow + chin)
