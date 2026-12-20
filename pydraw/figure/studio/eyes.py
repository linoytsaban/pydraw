"""Eye socket pigments and the optical surfaces inside a lid opening.

All anatomical coordinates use the rotating head frame. Reflections use
world-space directions. The limbus belongs to the iris, not the eyelids.
"""

import numpy as np

from .field import F, sstep, vnoise, normalize


def fold(head, u, side=0.0):
    """Height of the moving eyelid crease above the lash line."""
    pos = np.clip(u, -1, 1)
    return (
        0.0194
        - 0.0045 * head.p["age"]
        + 0.0038 * pos
        - 0.0051 * pos**2
        - 0.0026 * head.p["lid_arc"] * pos
        + 0.004 * head.action.eye_closure(side)
        - 0.0098 * head.p["hood"]
    )


def brow_path(head, x):
    """The muscle sets the centre, thickness and taper of the brow."""
    a = head.action
    ax = np.abs(x)
    start = 0.047 + head.p["brow_spread"] - a.squeeze
    span = 0.175 - 0.5 * head.p["brow_spread"] + 0.6 * a.squeeze
    t = (ax - start) / span
    u = np.clip(t, 0, 1)
    height = (
        0.106
        + head.p["brow_height"]
        - 0.009 * head.p["brow"]
        + 0.022 * a.arch * head.p["brow_arch"] * np.sin(np.pi * u ** head.p["brow_peak"])
        + (head.p["brow_tail"] - 0.006) * u
    )
    height += (1 - u) * a.inner + u * a.outer + np.sign(x) * a.brow_tilt
    if a.raised_brow:
        raised = np.maximum(0, np.sign(x) * a.raised_brow)
        height += (0.012 + 0.018 * np.sin(np.pi * u)) * raised
    if a.wink:
        # One brow lowers with the contracting orbicularis. The opposite
        # brow rises slightly, keeping the open eye bright.
        height -= 0.014 * a.wink * np.sign(x) * np.sin(np.pi * u)
    radius = (0.013 + 0.0034 * head.p["brow"]) * head.p["brow_thickness"] * (0.99 - 0.56 * u**2)
    return height, radius, t


def brows(head, x, y, z):
    """Broad contact shadows beneath the individual projected brow hairs."""
    height, radius, t = brow_path(head, x)
    density = sstep(-0.04, 0.19, t) * sstep(1.03, 0.77, t) * (z > 0.19)
    roots = vnoise(np.abs(x) * 105, y * 56, np.sign(x) * 24 + head.seed % 67)
    v = (y - height) / radius
    return 0.84 * density * np.exp(-((v + 0.134 * (roots - 0.5)) ** 2)) * (0.77 + 0.40 * roots)


def line_lids(head, skin, x, y, z, upper, lower):
    """Skin pigment around lids and brows, returning a thin reflective wet line."""
    brow = brows(head, x, y, z)
    brow_color = np.minimum(head.hair_col, head.skin * 0.19)
    skin += brow[:, None] * (brow_color - skin)
    u = (np.abs(x) - head.E[1][0]) / head.er
    above = y - head.E[1][1] - upper
    below = lower - (y - head.E[1][1])
    lid = sstep(1.16, 0.86, np.abs(u)) * (z > 0.235)
    distance = fold(head, u, np.sign(x))
    crease = np.exp(-(((above - distance) / 0.0046) ** 2))
    pad = np.exp(-(((below - 0.023 + 0.082 * head.er * u) / 0.0054) ** 2)) * (
        0.092 + 0.126 * head.p["age"] + 0.081 * max(head.p["smile"], 0)
    )
    orbit = np.exp(-((u / 1.34) ** 4) - ((y - 0.055) / 0.056) ** 2) * (z > 0.22)
    crease *= (
        (1 - 0.89 * head.action.eye_closure(np.sign(x)) ** 2)
        * head.p["crease"]
        * (0.78 + 0.22 * sstep(-1.0, 0.23, u))
    )
    shadow = orbit * 0.155 + lid * (0.316 * crease + 0.639 * pad)
    shadow += (
        (1 - head.action.eye_closure(np.sign(x)))
        * lid
        * 0.14
        * np.exp(-(((above - distance - 0.004) / 0.011) ** 2))
    )
    skin *= 1 - shadow[:, None] * np.array([0.83, 1.0, 1.08], F)
    under = np.exp(-(((below - 0.006) / 0.006) ** 2)) * lid
    skin *= 1 - under[:, None] * np.array([0.024, 0.169, 0.142], F)
    taper = sstep(-1.0, -0.48, u) * sstep(1.09, 0.92, u)
    liner = np.exp(-(((above - 0.002) / (0.0052 + 0.0017 * np.clip(u, -1, 1))) ** 2))
    # The corners of a closed eye still have a lash line.
    lash = (
        ((0.698 if head.sex == "m" else 0.799) * liner + 0.278 * np.exp(-(((below - 0.005) / 0.0036) ** 2)))
        * taper
        * (z > 0.235)
    )
    skin += np.minimum(lash, 0.98)[:, None] * (0.23 * brow_color - skin)
    wet = np.exp(-(((below - 0.0013) / 0.0014) ** 2)) * lid * sstep(0.001, 0.009, upper - lower)
    wet *= 0.035 + 0.273 * np.exp(-(((u + 0.12) / 0.42) ** 2)) + 0.58 * np.exp(-(((u + 0.722) / 0.112) ** 2))
    line = np.maximum(0.93 * brow, np.minimum(1, lash) + 0.22 * crease * lid)
    return wet, line


def color(head, x, y, z, upper, lower, *, camera_x=0.0):
    """Shade only visible eye samples. Local iris axes follow the gaze."""
    side = np.sign(x)
    ex = x - side * head.E[1][0]
    ey = y - head.E[1][1]
    ez = z - head.E[1][2]
    # Converge the two optical axes at a common viewing distance.
    gx, gy, gz = normalize(head.gaze[0] + (0.661 * camera_x - side * head.E[1][0]) / 4.3, head.gaze[1], 1.0)
    ux, uz = normalize(gz, 0.0, -gx)[::2]
    vx, vy, vz = gy * uz, gz * ux - gx * uz, -gy * ux
    ir = 0.0256 * (0.6 + 0.4 * head.p["eye_size"])
    ix = (ux * ex + uz * ez) / ir
    iy = (vx * ex + vy * ey + vz * ez) / ir
    r = np.hypot(ix, iy)
    angle = np.arctan2(iy, ix)
    # Fine radial striations plus an irregular golden collarette.
    spokes = vnoise(22 * angle + 0.28 * np.sin(10 * r + angle), r * 4, head.seed % 73 + side)
    rays = vnoise(8 * angle, 3 * r, 1.5)
    collar = np.exp(-(((r - 0.56 - 0.1 * (rays - 0.5)) / 0.092) ** 2))
    pigment = 0.37 + 0.81 * spokes + 0.43 * (rays - 0.5)
    pigment += 0.109 * (np.cos(83 * angle + 5 * r + 5 * spokes) + np.sin(97 * angle - 4 * r + 5 * rays))
    pigment += 0.37 * (vnoise(35 * angle, 12 * r, side * 4 + head.seed % 51) - 0.5)
    # Dark stromal layer under the coloured fibres.
    # Desaturate daylight irises with a warm inner ring.
    # Light also travels through the stroma on the way out. Compress
    # high pigment values so even amber eyes keep a dark limbal ring.
    tone = head.iris.mean()
    pigment_color = (0.251 * head.iris + 0.29 * tone) / (1.0 + 2.36 * tone)
    iris = pigment_color[None, :] * pigment[:, None]
    iris += collar[:, None] * np.array([0.030, 0.019, 0.007], F)
    iris *= (0.551 + 0.513 * sstep(0.46, -0.78, iy))[:, None]
    iris *= (1 - 0.611 * sstep(0.784, 0.973, r + 0.06 * (spokes - 0.5)))[:, None]
    iris += (0.008 * spokes)[:, None]
    aperture = 0.467 if head.light == "daylight" else 0.49
    pupil = sstep(aperture - 0.032, aperture + 0.031, r)
    iris = 0.0014 + pupil[:, None] * iris
    # A pale, slightly warm sclera darkens towards each corner.
    u = ex * side / head.er
    sclera = np.array([0.303, 0.282, 0.275], F)[None, :] * (1 - 0.695 * u[:, None] ** 2)
    redness = sstep(0.46, 0.94, np.abs(u))
    # Fine branching blood vessels at the outer and inner corners.
    v = ey / head.er
    capillaries = vnoise(5.6 * u, 23 * v + 2 * vnoise(5 * u, 10 * v, side), side * 41 + head.seed % 123)
    redness += sstep(0.66, 0.842, capillaries) * redness * 0.80
    sclera *= 1 - redness[:, None] * np.array([0.05, 0.21, 0.195], F)
    # The small, raised lacrimal caruncle occupies the inner corner.
    # Its surface sits closer to the lens than the shaded white beside
    # it. Keep the specular pool attached to the lower lid in a glance.
    lake = v + 0.118
    peak = np.exp(-(((u + 0.826) / 0.125) ** 2) - (lake / 0.084) ** 2)
    tear = sstep(-0.663, -0.817, u - 0.043 * np.sin(ey * 410) - 0.056 * peak)
    sclera += tear[:, None] * (np.array([0.319, 0.099, 0.092], F) - sclera)
    iris_mask = (1 - sstep(0.901, 1.12, r)) * (1 - tear)
    albedo = sclera + iris_mask[:, None] * (iris - sclera)
    # Shadows sit against the lids, independent of where the pupil is aimed.
    lid_shadow = 0.232 + 0.768 * sstep(-0.001, 0.025, upper - ey)
    strands = vnoise(33 * u + 0.59 * np.sin(21 * u) + 5 * v, 2 * v, side + head.seed % 103)
    lid_shadow *= 1 - 0.25 * strands * sstep(0.016, 0.0, upper - ey)
    lid_shadow *= 0.486 + 0.514 * sstep(0, 0.007, ey - lower)
    lid_shadow += (0.54 + 0.29 * peak - lid_shadow) * tear
    # Moist meniscus below the iris and a tear pool just inside the canthus.
    reflection = np.exp(-(((ey - lower - 0.0013) / 0.00125) ** 2))
    reflection *= 0.27 + 0.61 * np.exp(-(((u + 0.29) / 0.29) ** 2))
    tearpoint = np.exp(-(((u + 0.78) / 0.056) ** 2) - (((lake + 0.004) / 0.035) ** 2))
    albedo += (reflection * 0.166 + tearpoint * 0.291)[:, None]
    # In the part of the eye surrounded by the orbital rim, much of
    # the secondary illumination is reflected light from the lids.
    surround = 0.406 + 0.702 * np.sqrt(head.skin.mean())
    albedo *= (lid_shadow * (surround + (0.868 - surround) * iris_mask))[:, None]
    # A smaller corneal dome covers the iris. Its optical axis follows the
    # pupil, even though the scleral surface tapers back into the face.
    k = 0.666
    forward = np.sqrt(np.maximum(0.04, 1.0 - k * k * r * r))
    cornea = np.stack(
        (
            gx * forward + k * (ux * ix + vx * iy),
            gy * forward + k * vy * iy,
            gz * forward + k * (uz * ix + vz * iy),
        )
    )
    return albedo, iris_mask, iy, head.R @ cornea


def glass(head, iris, cornea, vx, vy, vz):
    """Reflect the softbox and high skylight in the dome over each iris."""
    nx, ny, nz = cornea
    nv = np.maximum(0.0, nx * vx + ny * vy + nz * vz)
    rx, ry = 2 * nv * nx - vx, 2 * nv * ny - vy
    window = np.exp(-(((rx - head.light_side * 0.38) / 0.095) ** 4) - ((ry - 0.306) / 0.132) ** 4)
    sky = np.exp(-(((ry - 0.53) / 0.31) ** 2) - ((rx + 0.1) / 0.85) ** 2)
    fill = np.exp(-(((rx + head.light_side * 0.57) / 0.11) ** 2) - ((ry - 0.17) / 0.078) ** 2)
    # A bright pane with an interrupted edge and a secondary low strip.
    window *= 1 - 0.73 * np.exp(-(((rx - head.light_side * 0.33) / 0.013) ** 4))
    strip = np.exp(-(((ry + 0.36 - 0.105 * rx) / 0.028) ** 2) - ((rx + 0.22) / 0.37) ** 4)
    if head.pattern:
        from .photography import portrait_key

        dx, dy, dz = portrait_key(head)
        rz = 2 * nv * nz - vz
        gap = np.maximum(0.0, 1 - (rx * dx + ry * dy + rz * dz))
        window = np.exp(-((gap / 0.014) ** 2))
        if head.pattern == "clamshell":
            fill = 1.78 * np.exp(-((rx / 0.49) ** 4) - (((ry + 0.47) / 0.062) ** 2)) * sstep(0.22, 0.64, rz)
    elif head.light == "daylight":
        pane = np.exp(
            -(((rx - head.light_side * 0.419 + 0.087 * ry) / 0.138) ** 6) - ((ry - 0.243) / 0.173) ** 4
        )
        bars = np.exp(-(((rx - head.light_side * 0.435) / 0.027) ** 2)) + np.exp(
            -(((ry - 0.252) / 0.031) ** 2)
        )
        window = pane * np.clip(1 - 0.60 * bars, 0, 1) * 0.772
    return (window * 1.105 + 0.030 * sky + fill * 0.066 + 0.023 * strip) * iris
