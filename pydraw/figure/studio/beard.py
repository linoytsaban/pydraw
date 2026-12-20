"""Facial hair follows the jaw, philtrum and moving edges of the lips."""

import re
import numpy as np

from . import lips, nose
from .field import F, smin, smax, sstep, vnoise


def cut(person, text):
    if re.search(
        r"\b(?:clean.shaven|(?:no|without)(?: \w+){0,2} (?:beard|moustache|mustache|goatee|stubble))\b",
        text,
        re.I,
    ):
        return None
    if not person.beard:
        if person.sex > 0.5 and re.search(r"\bfive o['’]clock shadow\b", text, re.I):
            return "stubble"
        return None
    if re.search(r"\b(?:stubble|stubbled|five o.clock shadow)\b", text, re.I):
        return "stubble"
    if re.search(r"\bgoatee\b", text, re.I):
        return "goatee"
    return person.beard


def contours(head, x, y, z):
    """Return distances to the upper-lip strip and lower-cheek region."""
    a = head.action
    ax = np.abs(x)
    u, h, _ = lips.seam(a, x, y)
    upper, lower = lips.borders(a, u, h)
    across = np.minimum(1, u)
    # Centre split below the septum, sweeping towards each commissure.
    # Anchor to both ends of the philtrum. A nose-relative contour
    # alone can collapse to a line when the lip rises during a smile.
    bottom = (0.018 * a.lip_scale + 0.002) * (1 - across**2) ** 0.60 - 0.026 * across**4
    lower_edge = y - upper + bottom
    arch = nose.base_height(head.p) - 0.040 - 0.046 * across**1.9 + 0.50 * a.corner * across
    height = np.clip(arch - lower_edge, 0.028, 0.045)
    height += 0.006 * np.exp(-(((across - 0.32) / 0.22) ** 2))
    top = y - lower_edge - height + 0.007 * np.exp(-((x / 0.012) ** 2))
    ends = ax - 1.182 * a.half_width
    whisker = smax(top, bottom - upper, 0.010)
    whisker = smax(whisker, ends, 0.013)
    whisker = np.maximum(whisker, 0.241 - z)
    # Leave a narrow window around the mouth. The gap follows the lower
    # lip during a laugh and the cheek line rides up with a smile.
    # The sideburn tapers steeply in front of the ear, while the
    # diagonal cheek line approaches the corner of the mouth.
    edge = -0.223 + 0.165 * sstep(0.084, 0.299, ax) + 0.165 * sstep(0.253, 0.348, ax)
    edge += 0.089 * sstep(0.211, 0.05, z) * sstep(0.18, 0.32, ax) + 0.28 * a.corner
    clear = lower + 0.047 * a.lip_scale - 0.032 * across**2
    hole = smin(clear, 1.041 * a.half_width - ax, 0.050)
    # A little tuft under the lower lip falls into the chin growth.
    edge += 0.012 * np.sin(48 * x + 18 * z) * sstep(0.144, 0.24, ax)
    hole -= 0.014 * np.exp(-((x / 0.044) ** 2))
    jaw = smax(y - edge, hole, 0.025)
    jaw = smax(jaw, 0.055 - z - 0.046 * sstep(-0.073, -0.29, y), 0.039)
    if head.beard == "goatee":
        jaw = smax(jaw, ax - 0.108 - 0.14 * (y + 0.29), 0.054)
        jaw = smax(jaw, 0.184 - z, 0.067)
    if head.beard != "mustache":
        # Slightly extend the whisker into the side growth.
        whisker -= 0.005 * sstep(0.73, 1.0, across)
    return whisker, jaw


def distance(head, x, y, z, face):
    """Soft union of sideburns, chin and a pair of upper-lip lobes."""
    region = (y < 0.142) & (y > -0.70) & (z > -0.14) & (np.abs(x) < 0.52)
    result = np.full_like(x, 9.0)
    if not region.any():
        return result
    u, v, w = x[region], y[region], z[region]
    skin = face[region]
    moustache, jaw = contours(head, u, v, w)
    long = head.beard in ("full", "goatee")
    grain = vnoise(u * 71, v * 43, w * 67) - 0.5
    noise = vnoise(u * 28, v * 16, w * 17) - 0.5
    clump = (0.018 * noise + 0.008 * grain) if long else 0.003 * grain
    depth = 0.022 if long or head.beard == "mustache" else 0.011
    stache = smax(skin - depth - clump, moustache - 0.33 * clump, 0.018)
    if head.beard != "mustache":
        chin = sstep(-0.205, -0.44, v) * np.exp(-((u / 0.188) ** 2))
        thickness = 0.027 + 0.066 * chin if long else 0.007 + 0.008 * chin
        # Taper the coat against the cheek before its silhouette ends.
        # A shorter blend at the roots keeps individual stray hairs visible.
        taper = sstep(0.019, -0.090 if long else -0.061, jaw - 1.45 * clump)
        chin_hair = smax(skin - (thickness + clump) * taper, jaw - clump, 0.023 if long else 0.014)
        stache = smin(stache, chin_hair, 0.015)
    result[region] = stache
    return result


def growth(head, x, y, z):
    """Density rolls off across sideburns, under the jaw and at the lips."""
    up, jaw = contours(head, x, y, z)
    noise = vnoise(x * 57, y * 58, z * 57) - 0.5
    moustache = sstep(0.003, -0.015, up - 0.012 * noise)
    if head.beard == "mustache":
        return moustache
    fade = 0.099 if head.beard == "short" else 0.092
    jaw_density = sstep(0.032, -fade, jaw - 0.055 * noise)
    jaw_density *= 0.78 + 0.22 * sstep(-0.15, -0.34, y)
    return np.maximum(moustache, jaw_density)


def pigment(head, skin, x, y, z):
    """Darken the transition from bare skin to visible bristles."""
    density = growth(head, x, y, z)
    # A skin sample can belong to the neck below the exposed jaw.
    jaw = y + 0.451 + head.action.drop - 0.54 * np.maximum(0.28 - z, 0)
    density *= sstep(-0.003, 0.038, jaw)
    root = (0.15 + 0.53 * vnoise(344 * x, 312 * y, 331 * z)) * density
    if head.beard == "stubble":
        root *= 0.73
    skin += root[:, None] * (head.beard_col * 0.25 - skin)


def surface(head, base, x, y, z):
    """Transition from exposed cheek to a thick mat of hair."""
    density = growth(head, x, y, z)
    if head.beard == "short":
        density *= 0.88
    # Neighbouring follicles age in groups. Let some darker locks show
    # through a white beard, especially near the roots and at the cheeks.
    across = np.arctan2(x, 0.065 + z)
    lane = across + 0.014 * np.sin(43 * y + 15 * across) - 0.44 * y * np.sign(x)
    clump = vnoise(lane * 21, 4.3 * y, 4 * z + head.seed % 177)
    fine = vnoise(lane * 87, 11 * y, 9 * z)
    silver = sstep(0.070, 0.45, head.beard_col.mean())
    tone = 0.81 + 0.45 * clump + 0.42 * (fine - 0.5)
    dark = 0.66 * sstep(0.33, 0.67, 0.65 * clump + 0.35 * fine)
    tone *= 1 - silver * (0.79 - dark + 0.081 * sstep(-0.29, -0.15, y))
    # Hair grows from a darker root before exposing the shaft to the light.
    tone *= 0.32 + 0.68 * density
    strand = head.beard_col * tone[:, None]
    return base + density[:, None] * (strand - base)


def direction(x, y, z):
    side = np.tanh(121 * x)
    whisker = sstep(-0.294, -0.22, y) * sstep(0.154, 0.087, np.abs(x)) * sstep(0.19, 0.31, z)
    lock = 0.22 * np.sin(51 * z + 27 * y + 35 * x) + 0.11 * np.sin(75 * y - 65 * x)
    dx = -0.17 * side + 1.19 * side * whisker + lock
    return np.stack([dx, -1.0 + 0.68 * whisker, 0.18 + 0 * x])


def bristles(g, head, rng):
    """Fine tapered ends including a few that break the jaw silhouette."""
    from .strands import coverage

    stubble = head.beard == "stubble"
    sites = g["mat"] == 0 if stubble else g["beard"].copy()
    if not stubble:
        # A scatter of individual follicles softens the trimmed edge.
        from scipy.ndimage import binary_dilation

        area = binary_dilation(sites, iterations=max(2, round(0.017 * sites.shape[1])))
        sites |= area & (g["mat"] == 0)
    iy, ix = np.nonzero(sites)
    if not iy.size:
        return None
    pts = g["local"][iy, ix]
    x, y, z = pts.T
    limit = y + 0.448 + head.action.drop - 0.56 * np.maximum(0.28 - z, 0)
    density = growth(head, x, y, z)
    if not stubble:
        # Include short strays on the skin above the hard volume.
        up, jaw = contours(head, x, y, z)
        border = up if head.beard == "mustache" else np.minimum(up, jaw)
        density = np.maximum(density, 0.53 * sstep(0.042, -0.011, border))
    keep = (density > rng.random(len(pts))) & (limit > 0.007)
    keep |= g["beard"][iy, ix]
    pts, iy, ix = pts[keep], iy[keep], ix[keep]
    if not len(pts):
        return None
    count = min(2280 if stubble else 5790, len(pts))
    select = rng.choice(len(pts), count, replace=False)
    base = pts[select, None, :]
    tangent = direction(*base[:, 0, :].T).T[:, None, :]
    tangent += rng.normal(0, 0.18 if stubble else 0.13, tangent.shape)
    normal = (g["normal"][iy[select], ix[select]] @ head.R)[:, None, :]
    t = np.linspace(0, 1, 6, dtype=F)[None, :, None]
    length = rng.uniform(0.004, 0.011, (count, 1, 1))
    if not stubble:
        length *= 5.26
        on_coat = g["beard"][iy[select], ix[select]]
        length[~on_coat] *= 0.56
        # Keep the hairs beside a rising lip out of the mouth.
        xx, yy, zz = base[:, 0, :].T
        moustache, _ = contours(head, xx, yy, zz)
        upper = (moustache < 0.017) & (np.abs(xx) < head.action.half_width)
        length[upper] *= 0.56
    curl = rng.normal(0, 0.15, (count, 1, 1)) * np.array([1.0, 0.1, 0.4], F)
    path = base + length * t * (tangent + normal * (1.0 - 0.79 * t) + curl * t)
    width = rng.uniform(0.0008, 0.0024, count)
    alpha = rng.uniform(0.15, 0.55 if stubble else 0.825, count)
    if stubble:
        marks = coverage(g, head, path, width, alpha)
        tint = head.beard_col * 0.48
        if head.p["silver_beard"]:
            x, y, z = g["local"].transpose(2, 0, 1)
            cluster = vnoise(196 * x, 243 * y, 195 * z + head.seed % 53)
            reflection = (0.086 + 0.224 * np.maximum(0, g["light"])) * sstep(0.43, 0.75, cluster)
            tint = tint + reflection[..., None]
        g["color"] += marks[..., None] * (tint - g["color"])
    else:
        fleck = rng.random(count) < 0.42
        alpha[~on_coat] *= 0.722
        marks = np.zeros_like(g["depth"])
        shading = np.clip(0.45 + 0.788 * g["light"], 0.063, 1.24) * (0.69 + 0.31 * g["ao"])
        for selected, tint in ((~fleck, 0.034), (fleck, 0.39)):
            strand = coverage(g, head, path[selected], width[selected], alpha[selected])
            g["color"] += strand[..., None] * (head.beard_col * tint * shading[..., None] - g["color"])
            np.maximum(marks, strand, out=marks)
    g["albedo"] += marks[..., None] * (head.beard_col - g["albedo"])
    g["features"] = np.maximum(g["features"], marks * 0.8)
    return marks


def soften_roots(g, head):
    """Let the lit skin show through the first row of follicles."""
    from scipy.ndimage import gaussian_filter

    beard = g["beard"]
    skin = (g["mat"] == 0) & (g["lip"] < 0.1)
    radius = max(0.97, beard.shape[1] * 0.009)
    support = gaussian_filter(skin.astype(F), radius)
    edge = beard & (support > 0.024)
    if not edge.any():
        return
    x, y, z = g["local"][edge].T
    clump = vnoise(56 * x, 51 * y, 31 * z + head.seed % 97)
    opacity = sstep(0.026, 0.57, support[edge]) * (0.56 + 0.67 * clump)
    opacity *= 1 - 0.47 * sstep(-0.103, -0.213, y)
    opacity = np.minimum(0.82, opacity[:, None])
    reflected = gaussian_filter(g["color"] * skin[..., None], (radius, radius, 0))
    near = reflected[edge] / support[edge, None]
    g["color"][edge] += opacity * (near - g["color"][edge])
    g["albedo"][edge] += opacity * (head.skin - g["albedo"][edge])
