"""The right hand, palm up and cupped, at the front of a studio portrait."""

import numpy as np
from . import gesture
from .field import F, ell, rcone, smin, sstep

# The index finger is furthest from the camera. Each successive knuckle
# climbs forward. Joint positions are in fractions of the camera width.
BONES = (
    ((0.183, 0.662, -0.078), (0.136, 0.619, -0.083), (0.146, 0.573, -0.087), (0.177, 0.545, -0.106)),
    ((0.164, 0.690, -0.022), (0.101, 0.648, -0.013), (0.084, 0.582, -0.004), (0.110, 0.524, -0.002)),
    ((0.172, 0.721, 0.029), (0.106, 0.694, 0.043), (0.071, 0.644, 0.066), (0.050, 0.584, 0.086)),
    ((0.210, 0.744, 0.071), (0.140, 0.752, 0.096), (0.091, 0.728, 0.122), (0.061, 0.678, 0.151)),
    ((0.286, 0.706, -0.035), (0.345, 0.667, -0.054), (0.365, 0.601, -0.041), (0.340, 0.552, -0.022)),
)
RADII = (
    (0.028, 0.023, 0.021, 0.017),
    (0.029, 0.024, 0.020, 0.018),
    (0.027, 0.023, 0.019, 0.017),
    (0.022, 0.019, 0.016, 0.014),
    (0.052, 0.035, 0.026, 0.022),
)
JOINTS = tuple(zip(BONES, RADII))
WRIST = (0.320, 0.782, -0.008)
ELBOW = (0.465, 1.085, -0.176)


def palm(x, y, z, joints):
    # Two oblique slabs model the carpal arch and the padded knuckles.
    # The thumb pad forms a separate mound above the heel of the hand.
    u, v, w = x - 0.249, y - 0.721, z + 0.002
    down = v - 0.263 * u
    width = 0.47 * down + 0.882 * w
    height = 0.882 * down - 0.47 * w
    body = ell(u, height, width, (0.0, 0.0, 0.0), (0.131, 0.043, 0.119))
    body = smin(body, ell(u, height, width, (-0.060, -0.003, 0.0), (0.069, 0.041, 0.121)), 0.028)
    body = smin(body, ell(u, height, width, (0.039, -0.002, -0.032), (0.080, 0.063, 0.076)), 0.024)
    body = smin(body, ell(u, height, width, (0.057, -0.019, -0.032), (0.060, 0.062, 0.061)), 0.034)
    body = smin(body, rcone(x, y, z, WRIST, ELBOW, 0.064, 0.088), 0.061)
    # Soft lateral pad under the little finger.
    body = smin(body, rcone(x, y, z, (0.303, 0.788, 0.023), (0.203, 0.749, 0.069), 0.043, 0.030), 0.042)
    # Several smaller pads articulate the transverse arch beneath the
    # fingers, with a hollow toward the heel of the hand.
    body += (
        0.0038
        * np.exp(-(((u + 0.021) / 0.053) ** 2) - ((width + 0.009) / 0.074) ** 2)
        * sstep(0.008, -0.027, height)
    )
    for points, r in joints[:-1]:
        a = points[0]
        pad = ell(x, y, z, (a[0] + 0.014, a[1] - 0.007, a[2]), (r[0] + 0.020, r[0] * 0.92, r[0] + 0.016))
        body = smin(body, pad, 0.025)
    # Rolled cuff with a narrow hem.
    edge = y - 0.867 + 0.382 * (x - 0.351) + 0.008 * np.sin(34 * x)
    # The inner sleeve and forearm share one taper so a fabric valley
    # can never descend far enough to expose skin.
    sleeve = rcone(x, y, z, WRIST, ELBOW, 0.076, 0.109)
    sleeve -= 0.0065 * np.exp(-(((edge - 0.014) / 0.012) ** 2))
    sleeve += 0.0045 * np.sin(128 * edge + 14 * x + 27 * z) * sstep(0, 0.078, edge)
    sleeve = -smin(-sleeve, edge, 0.010)
    return gesture.fingers(x, y, z, body, joints), sleeve


def folds(x, y, joints):
    """Flexion creases respect the relative orientation of each pair of bones."""
    crease, heat = np.zeros_like(x), np.zeros_like(x)
    for points, radii in joints:
        tip = points[-1]
        heat += np.exp(-(((x - tip[0]) / radii[-1]) ** 2) - ((y - tip[1]) / radii[-1]) ** 2)
        for i in (1, 2):
            a, b, c = points[i - 1 : i + 2]
            dx, dy = c[0] - a[0], c[1] - a[1]
            length = max(0.001, np.hypot(dx, dy))
            dx, dy = dx / length, dy / length
            u, v = x - b[0], y - b[1]
            across = (u * dy - v * dx) / radii[i]
            high = u * dx + v * dy + 0.003 * across**2
            crease += np.exp(-((across / 0.876) ** 4)) * (
                np.exp(-((high / 0.0014) ** 2)) + 0.46 * np.exp(-(((high + 0.004) / 0.0012) ** 2))
            )
    for p, q, r in ((0.697, 0.218, 0.173), (0.722, 0.28, 0.244), (0.796, -0.484, 0.313)):
        dist = y - p - q * (x - r) - 3.2 * (x - r) ** 2
        crease += 0.86 * np.exp(-((dist / 0.0017) ** 2) - ((x - r) / 0.063) ** 4)
    # Thumb web and the shallow transverse folds under the metacarpals.
    lifeline = y - 0.686 + 0.71 * (x - 0.278) - 10 * (x - 0.278) ** 2
    crease += 0.61 * np.exp(-((lifeline / 0.0028) ** 2) - ((x - 0.312) / 0.061) ** 4)
    crease += 0.39 * np.exp(-(((lifeline + 0.006) / 0.0015) ** 2) - ((x - 0.302) / 0.04) ** 2)
    down = y - 0.719 - 0.38 * (x - 0.179) - 1.72 * (x - 0.179) ** 2
    crease += 0.44 * np.exp(-((down / 0.0016) ** 2) - ((x - 0.187) / 0.053) ** 4)
    # Oblique secondary creases fade out before reaching the edge.
    line = y - 0.742 - 0.62 * (x - 0.201) + 2.2 * (x - 0.201) ** 2
    crease += 0.31 * np.exp(-(((line + 0.003 * np.sin(96 * x)) / 0.00123) ** 2) - ((x - 0.187) / 0.042) ** 4)
    crease += 0.34 * np.exp(-(((y - 0.8 + 0.36 * (x - 0.318)) / 0.0016) ** 2) - ((x - 0.318) / 0.054) ** 4)
    return np.clip(crease, 0, 1), np.clip(heat, 0, 1)


def up(g, head):
    """Present an object in the space above the palm."""
    h, w = g["depth"].shape
    g["hand"] = np.zeros_like(g["hit"])
    rows, cols = np.mgrid[int(h * 0.48) : h, : int(w * 0.57) + 1]
    rows, cols = rows.ravel(), cols.ravel()
    x, y = (cols.astype(F) + 0.5) / w, (rows.astype(F) + 0.5) / h
    gesture.paint(g, head, JOINTS, x, y, rows, cols, field=palm, detail=folds)
    # Slivers of nail appear only on the fingertips turned away from
    # the camera. Work in the distal bone frame rather than screen axes.
    index = np.nonzero(g["hand"])
    u, v = (index[1] + 0.5) / w, (index[0] + 0.5) / h
    z = 4.072 - g["depth"][index]
    nail = np.zeros_like(z)
    tip = np.zeros_like(z)
    polish = np.zeros_like(z)
    cuticle = np.zeros_like(z)
    for points, radii in JOINTS[1:4]:
        a, b = points[-2:]
        dx, dy = b[0] - a[0], b[1] - a[1]
        scale = np.hypot(dx, dy) * radii[-1]
        tx, ty = u - b[0], v - b[1]
        across = (tx * dy - ty * dx) / scale
        along = (tx * dx + ty * dy) / scale
        outline = ((across - 0.41) / 0.523) ** 2 + ((along + 0.365) / 0.998) ** 4
        nailmask = sstep(1.21, 0.83, outline) * sstep(b[2] - 0.002, b[2] + 0.007, z)
        nail += nailmask
        cuticle += nailmask * np.exp(-(((outline - 0.872) / 0.213) ** 2))
        polish += nailmask * np.exp(-(((across - 0.62) / 0.088) ** 2) - ((along + 0.34) / 0.578) ** 4)
        tip += nailmask * sstep(0.226, 0.389, along - 0.169 * (across - 0.47) ** 2)
    g["color"][index] = (
        g["color"][index] * (1 + nail[:, None] * [0.046, -0.158, -0.092] - 0.16 * cuticle[:, None])
        + 0.085 * tip[:, None]
        + 0.129 * polish[:, None]
    )
