"""Continuous lip relief and an optional recessed dental arch in head units."""

import re
import numpy as np
from .field import sstep, smax, vnoise, F


# sRGB pigments. Apply them in the surface shader so gloss and contact
# shadows follow the mouth as it opens and closes.
COLORS = {
    "red": (0.717, 0.074, 0.151),
    "scarlet": (0.823, 0.112, 0.104),
    "crimson": (0.596, 0.044, 0.116),
    "maroon": (0.415, 0.092, 0.161),
    "pink": (0.896, 0.424, 0.562),
    "rose": (0.732, 0.259, 0.350),
    "purple": (0.428, 0.111, 0.344),
    "black": (0.110, 0.065, 0.080),
}


def lipstick(text):
    names = "|".join(COLORS)
    match = re.search(rf"\b({names}) (?:lipstick|lips)\b", text, flags=re.I)
    if not match or re.search(r"\b(?:no|without)(?: any)? (?:\w+ )?lipstick\b", text, re.I):
        return None
    return COLORS[match[1].lower()]


def bell(u):
    return np.exp(-u * u)


def seam(a, x, y):
    """Height above the lip seam, positive in the direction of the nose."""
    u = np.abs(x) / a.half_width
    edge = np.minimum(u, 1)
    corner = (0.0006 + 0.932 * a.corner) * edge**1.77 + a.mouth_tilt * np.sign(x) * edge
    cupid = 0.0025 * bell((u - 0.245) / 0.185) - 0.0035 * bell(u / 0.158) - 0.0036 * bell((u - 0.633) / 0.251)
    # Upper lip rises in a snarl. A pressed mouth loses the Cupid's bow.
    curve = corner + cupid * a.cupid * (1 - a.press) * (0.41 if a.opening else 1.0)
    curve += 0.06 * a.snarl * bell(u / 0.53)
    if not a.opening:
        curve -= (0.0015 + 0.006 * a.corner) * bell((u - 0.998) / 0.069)
        curve += 0.0027 * bell((u - 0.827) / 0.137) - 0.0015 * bell((u - 0.513) / 0.23)
        # A narrow upward roll at the commissures and a subtle slack
        # on one side produce an unpressed, uneven line at rest.
        curve += 0.39 * a.mouth_tilt * np.sign(x) * bell((u - 0.489) / 0.249)
    return u, y + 0.251 - a.mouth_y - curve, a.lip_scale


def borders(a, u, h):
    """Signed heights above the upper and lower margins of the opening."""
    if not a.opening:
        return h, h
    inside = np.maximum(0, 1 - (u / 0.94) ** 2)
    if a.shape == "wedge":
        gap = a.opening * inside**0.64
        lift = a.upper_lift * inside**0.75
    elif a.shape == "oval":
        gap = a.opening * inside**0.52
        lift = a.upper_lift + 0.43 * (gap - a.opening)
    else:
        gap = a.opening * inside**0.65
        lift = a.upper_lift * inside**0.65
    return h - lift, h - lift + gap


def relief(a, x, y):
    """A central tubercle and two lateral lobes sit above the lower pad."""
    u, h, full = seam(a, x, y)
    top, base = borders(a, u, h)
    taper = np.maximum(0.0, 1 - u * u)
    cupid = bell((u - 0.26) / 0.175)
    thickness = a.upper_lip
    # Roll each lip into the seam. The inward side drops quickly while
    # the exposed vermilion slopes gently back towards surrounding skin.
    upper_peak = (0.0084 + 0.0027 * a.cupid * cupid) * thickness
    lower_peak = (0.0143 + 0.0018 * bell((u - 0.242) / 0.187)) * a.lower_lip
    upper_radius = thickness * (0.0118 + 0.0088 * sstep(0.0, 0.013, top))
    lower_radius = a.lower_lip * (0.0139 + 0.0077 * sstep(-0.004, -0.019, base))
    upper = 0.0239 * bell((top - upper_peak) / upper_radius)
    upper *= 1 + 0.142 * bell(u / 0.19) + 0.093 * bell((u - 0.5) / 0.253)
    lower = 0.0223 * bell((base + lower_peak) / lower_radius)
    lower *= 1 + 0.158 * bell((u - 0.266) / 0.241)
    slit = 0.0083 * bell(h / 0.0056) if not a.opening else 0.0
    dimple = (0.0056 + 0.051 * max(a.corner, 0)) * bell((u - 0.97) / 0.127) * bell(h / 0.013)
    dimple += 0.0035 * bell((u - 1.03) / 0.098) * bell((h + 0.013) / 0.019)
    # Feather one lobe into the cheek, allowing the lips to
    # meet at a small hollow independent of the width of the smile.
    relief = taper**0.84 * (upper + lower - slit) - dimple
    relief += 0.0021 * bell((u - 0.82) / 0.163) * bell((top - 0.011) / 0.015)
    # The upper edge has a narrow white roll just under the philtrum.
    # The lower pad tucks in before meeting the chin.
    ridge = (0.023 + 0.0063 * a.cupid * cupid + 0.0045 * bell((u - 0.56) / 0.19)) * thickness
    relief += 0.0036 * bell((top - ridge * taper**0.76) / 0.0064) * taper**1.4
    relief -= 0.0035 * bell((base + 0.043 * a.lower_lip) / 0.015) * bell(u / 0.45)
    if a.shape == "oval":
        relief += 0.009 * bell((h + 0.24 * a.opening) / (0.052 + a.opening * 0.41)) * bell(u / 1.24)
    return relief, top, base


def dimple(action, x, y):
    """The small depression just beyond a moving corner of the mouth."""
    lift = action.corner + action.mouth_tilt * np.sign(x)
    dy = y + 0.232 - action.mouth_y - 0.84 * lift
    dx = np.abs(x) - action.half_width - 0.040 + 0.28 * dy
    return bell(dx / 0.014) * bell(dy / 0.023)


def dental_axis(a, x):
    """Continuous tooth number, with zero between the central incisors."""
    lateral = x - a.dental_midline
    ax = np.abs(lateral)
    # The jaw curves away, so projected tooth width decreases towards
    # the molars. The two rows share the same seeded alignment.
    row = (ax / 0.041 + (ax / 0.101) ** 2) / a.tooth_width
    phase = a.dental_phase + a.dental_bias * np.tanh(148 * lateral)
    row *= 1.0 + 0.072 * np.sin(2.25 * row + phase) / (1 + 0.41 * row)
    gap = sstep(0.0061, 0.0026, ax) if a.tooth_gap else 0.0
    return row, phase, gap


def dentition(a, x):
    """Two dental arches and scalloped incisal edges, all in head coordinates."""
    index, phase, gap = dental_axis(a, x)
    groove = (0.5 + 0.5 * np.cos(2 * np.pi * index)) ** 6
    enamel = 0.353 - 0.0037 * groove - 3.33 * x * x - 0.026 * gap
    # Recess the sides and vary length gently over each crown. The
    # lateral incisor is shorter than the central pair and the canine.
    enamel += 0.0011 * np.sin(2.4 * index + phase)
    height = 0.0048 * bell((index - 1.52) / 0.59) + 0.004 * sstep(2.2, 3.6, index)
    incisal = a.mouth_y - 0.253 + 0.0063 * (x / 0.10) ** 2 + height + 0.00275 * groove
    incisal += 0.00165 * np.sin(2.73 * index + phase) + 0.0010 * np.sin(4.89 * index - phase)
    incisal += 0.010 * gap
    lower = a.mouth_y - 0.257 - a.drop + 0.008 * (x / 0.10) ** 2 - 0.0023 * groove
    return enamel, incisal, lower, groove


def carve(a, x, y, z, skin, top, base):
    """Cut around the curved surfaces of the teeth, lips and tongue."""
    u = np.abs(x) / a.half_width
    inside = np.minimum(np.minimum(-top, base), (0.94 - u) * a.half_width)
    arch, upper_end, lower_end, _ = dentition(a, x)
    # Both cheeks bend into the gap behind the lips. This stops the cut
    # at a shallow dimple as the two vermilion borders come together.
    back = arch - 0.044 + 0.036 * sstep(0.42, 0.98, u)
    back += 0.015 * sstep(0.72, 0.96, u)
    tongue = 0.327 - 3.2 * x * x - 0.029 * ((base - 0.010) / 0.021) ** 2
    back = np.maximum(back, tongue)
    if a.teeth in ("upper", "both"):
        back = np.maximum(back, arch + np.minimum(0, 1.7 * (y - upper_end)))
    if a.teeth in ("lower", "both"):
        back = np.maximum(back, arch - 0.009 + np.minimum(0, 1.7 * (lower_end - y)))
    cavity = np.minimum(inside, z - back)
    return smax(skin, cavity, 0.0064)


def pigment(head, color, x, y, z):
    """Vermilion, lip creases and saliva-darkened contact line."""
    a = head.action
    u, h, full = seam(a, x, y)
    top, base = borders(a, u, h)
    bow = bell((u - 0.245) / 0.16)
    upper = (0.024 + 0.0063 * a.cupid * bow + 0.0044 * bell((u - 0.56) / 0.19)) * a.upper_lip
    lower = 0.038 * a.lower_lip
    scale = np.maximum(0.0, 1.0 - u * u) ** 0.756
    # The lower vermilion fades into the cheek sooner than the upper
    # border. An uneven edge also catches light along the white roll.
    edge = 0.0029 * (vnoise(89 * x, 110 * h, head.seed % 43) - 0.5)
    lip = sstep(0.006, -0.007, top + edge - upper * scale)
    lip *= sstep(0.012, -0.017, -base + edge - lower * scale * (1 - 0.16 * u * u))
    lip *= sstep(1.06, 0.90, u) * (z > 0.20)
    # Short furrows fan out below the lower lip and turn in toward
    # the middle of the Cupid's bow above. Each stretches with the smile.
    fold_x = x * (1 + 0.82 * h) + 0.0022 * vnoise(42 * x, 45 * h, head.seed % 73)
    grain = vnoise(229 * fold_x, 61 * h, head.seed % 39)
    lines = vnoise(352 * fold_x, 23 * h, head.seed % 103)
    fine = sstep(0.49, 0.13, lines) * sstep(0.37, 0.74, grain)
    value = (0.891 + 0.21 * grain - 0.4 * fine) * (0.636 + 0.364 * sstep(0.001, -0.012, base))
    value *= 1 + 0.067 * bell((base + 0.012) / 0.008) * bell(u / 0.57)
    # Blood shows through more strongly here than in the skin beside
    # the mouth. Pigment varies from a darker upper lip to a ruddy,
    # moist lower pad. Only the outer margins pick up the skin tone.
    pigment = [0.767, 0.492, 0.565] if head.sex == "m" else [0.832, 0.441, 0.542]
    vermilion = head.skin * np.array(pigment, F) + np.array([0.014, 0.004, 0.006], F)
    vermilion *= 1 + head.p["lip_tint"] * np.array([-0.045, 0.185, 0.135], F)
    value *= 0.96 + 0.08 * sstep(0.004, -0.015, base)
    if head.lipstick is None:
        rim = bell((top - upper * scale - 0.004) / 0.0034) * bell(u / 0.61) * (z > 0.22)
        color *= (1 + 0.162 * rim)[:, None]
    if head.lipstick is not None:
        lip = sstep(0.13, 0.87, lip)
        vermilion = head.lipstick
    color += lip[:, None] * (vermilion * value[:, None] - color)
    cleft = bell(np.minimum(np.abs(top), np.abs(base)) / 0.0030)
    color *= (1 - (0.434 if a.opening else 0.727) * lip * cleft)[:, None]
    corners = bell((u - 0.976) / 0.128) * bell(h / 0.010) * (z > 0.21)
    color *= (1 - 0.633 * corners)[:, None]
    inside = (top < 0) & (base > 0) & (u < 0.94) & (z > 0.19)
    if a.opening:
        # A nearly tangential ray can finish just outside either margin.
        # Give recessed samples a small tolerance, never the exposed lip.
        throat = z < 0.372 - 2.87 * x * x
        inside |= (top < 0.0016) & (base > -0.0016) & (u < 0.94) & throat & (z > 0.19)
    return lip, inside, np.maximum(lip * cleft, 0.77 * corners)


def enamel(a, x, y, z):
    """Shade the recess on the same curved arch used to carve the mouth."""
    u, h, _ = seam(a, x, y)
    top, base = borders(a, u, h)
    arch, upper_end, lower_end, groove = dentition(a, x)
    teeth = np.zeros_like(x)
    if a.teeth in ("upper", "both"):
        teeth += sstep(-0.003, 0.002, y - upper_end) * sstep(0.014, 0.004, np.abs(z - arch))
    if a.teeth in ("lower", "both"):
        teeth += 0.61 * sstep(0.002, -0.003, y - lower_end) * sstep(0.013, 0.005, np.abs(z - arch + 0.009))
    # The upper lip shades the enamel near its root. Teeth turn gently
    # into the dark space between the molars and the inside of each cheek.
    central = sstep(0.92, 0.43, u)
    teeth *= sstep(0.904, 0.55, u)
    shade = sstep(-0.005, 0.018, -top) * sstep(-0.01, 0.009, base) * (0.113 + 0.887 * central)
    incisor = np.minimum(np.abs(y - upper_end), np.abs(y - lower_end))
    # A rounded labial surface reflects a thin warm vertical strip per tooth.
    index, phase, gap = dental_axis(a, x)
    crown = np.floor(index)
    warmth = 0.042 * np.sin(crown * 2.77 + phase)
    axis = index - crown - 0.44 + warmth - 1.53 * (y - upper_end)
    stripe = bell(axis / 0.127) * bell((incisor - 0.012) / 0.013)
    pearl = np.array([0.727, 0.668, 0.587], F) + stripe[:, None] * [0.114, 0.106, 0.096]
    pearl += (bell(incisor / 0.0046) * 0.14)[:, None] * [-0.35, 0.13, 0.74]
    pearl *= ((a.enamel_value + warmth) * (0.18 + 0.82 * shade) * (1 - 0.20 * groove))[:, None]
    teeth *= 1 - gap
    # A dimmer reflected light separates the tongue from the back of the
    # mouth. The soft central groove follows the lower jaw as it descends.
    tongue = bell((base - 0.012) / 0.019) * bell(u / 0.558)
    ridge = 0.54 + 0.46 * bell((u - 0.224) / 0.189)
    glint = bell((base - 0.015) / 0.004) * bell((u - 0.27) / 0.126)
    wall = np.array([0.014, 0.0018, 0.003], F) + (ridge * tongue)[:, None] * [0.216, 0.046, 0.053]
    wall += glint[:, None] * [0.067, 0.016, 0.021]
    wall *= (0.44 + 0.56 * shade)[:, None]
    # The transition from enamel to the outer lip is the moist inner lip.
    # A ray hitting its front edge should not see a black line across teeth.
    lining = sstep(0.003, 0.025, z - arch)
    inside = wall + (pearl - wall) * np.minimum(1.0, teeth[:, None])
    wet = np.array([0.153, 0.030, 0.026], F)
    return inside + (wet - inside) * (lining * (0.21 + 0.79 * central))[:, None]
