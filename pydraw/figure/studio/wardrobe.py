"""Support the head on a turned neck, shoulders, and a draped garment."""

import re
import numpy as np
from .field import F, ell, rcone, smin, smax, sstep, vnoise


# A continuous blend from jaw to neck. Use the same support when culling
# the torso field, so the bound cannot leave a seam on the cheek.
NECK_BLEND = 0.062


def style(text):
    if re.search(r"\b(?:turtle[ -]?neck|polo neck|roll[ -]?neck|mock neck)\b", text, re.I):
        return "roll"
    if re.search(r"\b(?:blazer|jacket|coat|suit)\b", text, re.I):
        return "jacket"
    if re.search(r"\b(?:sweater|wool|knit|jumper|cardigan)\b", text, re.I):
        return "knit"
    return "crew"


def to_torso(head, x, y, z):
    # A sitter turns the shoulders by a fraction of the head angle.
    c, s = head.torso
    return c * x - s * z, y, s * x + c * z


def body(head, x, y, z):
    ax = np.abs(x)
    male = head.sex == "m"
    width = 0.15 + 0.035 * male + 0.027 * head.p["weight"]
    # Neck starts beneath the skull and widens at its root.
    neck = rcone(x, y, z * 0.92, (0, -0.215, -0.051), (0, -0.755, -0.013), width - 0.006, width + 0.036)
    # Each sternocleidomastoid begins at a rotating mastoid and ends
    # at the stationary sternum. A shear would push the left muscle
    # outside the neck at high yaw.
    for side, anchor in zip((-1, 1), head.mastoids):
        tendon = rcone(x, y, z, anchor, (side * 0.041, -0.699, 0.141 + 0.033 * male), 0.042, 0.034)
        neck = smin(neck, tendon, 0.074)
    if male:
        larynx = ell(x, y, z, (0.015 * head.turn, -0.512, 0.149), (0.046, 0.062, 0.024))
        neck = smin(neck, larynx, 0.039)
    # Chest and shoulder caps fuse below the slope of the trapezius.
    shoulder = 0.554 + 0.041 * male
    trap = rcone(ax, y, z, (0.094, -0.641, -0.072), (shoulder, -0.867, -0.064), 0.123, 0.154)
    arm = ell(ax, y, z, (shoulder, -1.044, -0.039), (0.198, 0.310, 0.222))
    torso = ell(x, y, z, (0, -1.164, -0.063), (0.654, 0.487, 0.293))
    body = smin(smin(trap, arm, 0.182), torso, 0.143)
    body = smin(body, neck, 0.120)
    clavicle = rcone(ax, y, z, (0.044, -0.697, 0.121), (0.309, -0.722, 0.064), 0.013, 0.020)
    return smin(body, clavicle, 0.056)


def collar(head, x, y, z):
    """Signed distance to the cut and to the inside edge of a jacket lapel."""
    if head.garment == "roll":
        return y + 0.425 + 0.183 * z + 0.009 * np.sin(19 * x + 8 * z), None
    edge = y + 0.505 + 0.43 * (z + 0.054)
    if head.garment != "jacket":
        return edge, None
    lapel = np.abs(x) - (0.166 + 0.244 * (y + 0.613))
    return edge, lapel


def shell(head, x, y, z, body):
    """Thin cloth shell with raised edging and shallow tension folds."""
    edge, lapel = collar(head, x, y, z)
    ax = np.abs(x)
    loose = sstep(-0.543, -0.86, y)
    turn = y + 0.677 + 0.28 * ax
    # Fold lines radiate down from the shoulder seam.
    # Two broad drape folds and the armhole seam. Let the weight of
    # the cloth open the folds gradually below the clavicle.
    bias = 0.017 * np.sin(9 * y + 5 * x)
    ridge = ax + 0.30 * turn + bias
    folds = np.exp(-(((ridge - 0.336) / 0.047) ** 2)) - 0.69 * np.exp(-(((ridge - 0.281) / 0.035) ** 2))
    seam = ax - 0.524 + 0.087 * turn
    folds += 0.78 * np.exp(-(((seam + 0.045) / 0.038) ** 2)) - 0.61 * np.exp(-((seam / 0.018) ** 2))
    drape = 0.021 + 0.016 * loose + 0.012 * folds * loose
    hem = 0.012 * np.exp(-(((edge + 0.027) / 0.016) ** 2))
    if head.garment == "roll":
        ridge = np.sin(65 * edge + 1.39 * np.sin(11 * x))
        drape += (0.020 + 0.006 * ridge) * sstep(-0.718, -0.545, y)
        hem += 0.014 * np.exp(-(((edge + 0.086) / 0.027) ** 2))
    elif head.garment == "knit":
        drape += 0.016
    shirt = smax(body - drape - hem, edge, 0.013)
    if lapel is None:
        return shirt
    # Two overlapping layers: the raised lapel and the jacket front.
    opening = y + 0.471 + 0.205 * z
    seam = smax(opening, -lapel, 0.012)
    fold = np.exp(-(((lapel - 0.052) / 0.057) ** 2))
    notch = np.exp(-(((y + 0.735 + 0.39 * (ax - 0.251)) / 0.016) ** 2) - ((ax - 0.245) / 0.063) ** 2)
    coat = smax(body - drape - 0.036 - 0.037 * fold + 0.019 * notch, seam, 0.010)
    return np.minimum(shirt, coat)


def fabric(head, x, y, z):
    edge, lapel = collar(head, x, y, z)
    grain = vnoise(x * 274, y * 274, z * 274)
    drape = 0.895 + 0.21 * grain
    # Rib knit around the collar, plain cotton on the torso.
    az = np.arctan2(x, z + 0.041)
    rib = np.sin(106 * az + 3 * np.sin(20 * edge))
    band = sstep(-0.071, -0.044, edge)
    if head.garment in ("roll", "knit"):
        rib = np.sin(158 * x + 90 * az + 2 * np.sin(28 * y))
        band = 0.57 + 0.43 * band
    drape *= 1 + band * (0.087 * rib - 0.055)
    drape *= 1 - 0.138 * np.exp(-(((edge + 0.056) / 0.005) ** 2))
    color = drape[:, None] * head.cloth
    if lapel is not None:
        front = sstep(0.016, 0.113, z)
        fold = sstep(0.137, 0.112, lapel) * sstep(-1.05, -0.893, y)
        color *= (1 + 0.28 * front * fold)[:, None]
        color += (0.021 * front * fold)[:, None]
        inside = sstep(0.003, -0.014, lapel) * front
        white = np.array([0.57, 0.53, 0.47], F)
        color += inside[:, None] * (drape[:, None] * white - color)
    return color


def distances(head, x, y, z, face):
    """A broad neck and shoulder bound avoids dressing empty air."""
    radial = np.sqrt(x * x + z * z)
    bound = np.minimum(y + 0.345, np.maximum(radial - 0.272, y - 0.053))
    # Only skip a field when it cannot take part in the final union.
    # Returning a loose lower bound as the nearest visible surface
    # introduces rings into the soft-shadow distance ratio.
    near = bound < face + NECK_BLEND + 0.008
    if not near.any():
        return bound, bound
    u, v, w = to_torso(head, x[near], y[near], z[near])
    d = body(head, u, v, w)
    skin, cloth = bound.copy(), bound.copy()
    skin[near] = d
    cloth[near] = shell(head, u, v, w, d)
    return skin, cloth
