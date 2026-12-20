"""Ink, cel, brush and print treatments derived from the same visible surfaces."""

import numpy as np
from .oils import paint as paint
from scipy.ndimage import gaussian_filter, maximum_filter, minimum_filter
from .model import grade
from .field import F, sstep


def lum(c):
    return c[..., 0] * 0.3 + c[..., 1] * 0.59 + c[..., 2] * 0.11


def lines(g):
    """Separate outer edges, overlaps and the actual strokes of a face."""
    depth, mat, hit = g["depth"], g["mat"], g["hit"]
    w = depth.shape[1]
    # Draw the nearer side of an occluder. Never outline a gently curved
    # surface just because its normal changes under a specular highlight.
    delta = maximum_filter(depth, 3) - depth
    outline = sstep(0.048, 0.145, delta) * hit
    boundary = (maximum_filter(mat, 3) != mat) & hit
    edge = np.maximum(outline, 0.61 * boundary)
    edge = gaussian_filter(edge.astype(F), max(0.38, w * 0.00104))
    feature = g["features"]
    feature = np.maximum(feature, 0.78 * maximum_filter(feature, 2))
    feature = np.maximum(feature, 0.61 * g.get("lashes", 0.0))
    eye = mat == 1
    ring = eye & (minimum_filter(mat, 3) != 1)
    # The lower water line is thinner than the upper lash fan.
    accents = np.maximum(feature, 0.31 * ring)
    return np.clip(0.86 * edge + 0.89 * accents, 0, 1)


def ink(g):
    """Broken contours, crosshatching on the form and a warm paper ground."""
    mat, depth = g["mat"], g["depth"]
    h, w = mat.shape
    y, x = np.indices(mat.shape, dtype=F)
    hair, eyes, cloth = mat == 2, mat == 1, mat == 3
    # Project ruling onto the visible surface. Linear depth makes the
    # strokes bend into the cheek, round the jaw and fold over the neck.
    scale = w / 512.0
    step = max(3.3, 5.7 * scale)
    relief = gaussian_filter(np.clip(depth - 4.35, -0.3, 0.34), max(0.74, 0.0038 * w)) * w
    jitter = 0.076 * np.sin(0.12 * x + 0.042 * y) + 0.041 * np.cos(0.33 * y - 0.13 * x)

    def hatch(angle, period, curve, density):
        phase = (x * np.cos(angle) + y * np.sin(angle) + relief * curve) / (period * step)
        d = np.abs((phase + jitter + 0.5) % 1 - 0.5)
        half = 0.062 + 0.089 * density
        # Integrate a subpixel-width stroke across the sample.
        blur = 0.53 / (period * step)
        return density * sstep(half + blur, half - blur, d)

    light = g["light"]
    shadow = 1 - g["shadow"]
    darkness = np.clip(0.56 - 0.65 * light + 0.22 * shadow + 0.7 * (1 - g["ao"]), 0, 1)
    darkness += cloth * (0.21 - 0.30 * lum(g["albedo"]))
    darkness = np.where(g["hit"], darkness, 0)
    darkness = gaussian_filter(darkness, w * 0.0021)
    # The mouth and the bridge of the nose carry the likeness. Reserve
    # more paper there, especially on the shadow side of a smile.
    lx, ly, lz = g["local"].transpose(2, 0, 1)
    mouth = np.exp(-((lx / 0.146) ** 4) - ((ly + 0.242) / 0.053) ** 2)
    bridge = np.exp(-((lx / 0.056) ** 2) - ((ly + 0.024) / 0.113) ** 2)
    skin = (mat == 0) & (lz > 0.152)
    darkness[skin] *= 0.91 - 0.51 * mouth[skin] - 0.225 * bridge[skin]
    shading = hatch(0.97, 1.09, 0.23, sstep(0.197, 0.72, darkness))
    shading += hatch(-0.57, 0.98, -0.22, sstep(0.60, 0.91, darkness)) * 0.70
    shading += hatch(0.21, 0.88, 0.14, sstep(0.83, 1.05, darkness)) * 0.48
    ink = 0.73 * np.minimum(1.0, shading)
    ink += 0.072 * sstep(0.18, 0.94, darkness)
    # Comb along the actual growth field. A dark mass with narrow strips
    # of paper reads differently from blonde or silver hair.
    strand = g.get("fibres", np.zeros_like(mat))
    dark_hair = sstep(0.39, 0.008, lum(g["albedo"]))
    cutoff = -1.02 + 1.16 * dark_hair + 0.75 * darkness
    ink[hair] = sstep(0.54, -0.46, strand - cutoff)[hair] * 0.91
    ink[hair] += 0.095 * dark_hair[hair]
    # Keep the small glint in a pupil even on a dark iris.
    face = lines(g)
    # Reserve some paper around the eyes and across the teeth.
    x, y, z = lx, ly, lz
    orbit = np.exp(-(((np.abs(x) - 0.122) / 0.081) ** 4) - ((y - 0.048) / 0.041) ** 2)
    ink *= 1 - 0.87 * orbit * (z > 0.194) * (mat == 0)
    ink[eyes] = 0.0
    lower = g["lip"] * skin
    ink += 0.38 * lower * sstep(0.007, -0.125, g["light"])
    ink = np.maximum(ink, face**0.67)
    ink[eyes] = np.maximum(ink[eyes], sstep(0.133, 0.020, lum(g["albedo"])[eyes]))
    ink[eyes] *= 1 - sstep(0.09, 0.78, g["spec"][eyes])
    oral = mat == 4
    ink[oral] = sstep(0.35, 0.028, lum(g["albedo"])[oral])
    # Paper and granulation use a reproducible grain at print scale.
    grain = np.random.default_rng(7).standard_normal((h, w)).astype(F)
    paper = np.array([0.969, 0.949, 0.894], F) + grain[..., None] * 0.009
    pigment = np.array([0.072, 0.085, 0.11], F)
    weight = np.clip(ink * (1 + 0.078 * grain), 0, 1)[..., None]
    return np.clip(paper + (pigment - paper) * weight, 0, 1)


def cel(g):
    """Three flat lighting planes, cool shadows and clean local colours."""
    mat = g["mat"]
    h, w = mat.shape
    y, x = np.indices(mat.shape, dtype=F) / w
    albedo = np.sqrt(np.clip(g["albedo"], 0, 1))
    # Place shadow breaks on large planes instead of individual pores.
    light = g["light"] - 0.14 * (1 - g["shadow"])
    light = gaussian_filter(light, w * 0.0035)
    high = sstep(0.49, 0.55, light)
    mid = sstep(0.054, 0.111, light)
    tint = np.array([0.73, 0.647, 0.731], F)
    tint = tint + mid[..., None] * [0.237, 0.245, 0.165] + high[..., None] * [0.129, 0.149, 0.088]
    c = albedo**0.88 * tint
    # Highlights break on the hair ribbons. Keep eye whites and enamel
    # close to the paper, while the brow and iris carry the expression.
    hair = mat == 2
    c[hair] += sstep(0.015, 0.033, g["spec"][hair, None]) * [0.107, 0.088, 0.084]
    eyes = mat == 1
    c[eyes] = np.clip(c[eyes] * 1.42 + 0.048, 0, 1)
    c[eyes] += sstep(0.16, 0.73, g["spec"][eyes, None]) * 0.69
    contour = lines(g)
    ink = np.array([0.126, 0.076, 0.124], F)
    c += (0.84 * contour)[..., None] * (ink - c)
    bg = np.array([0.755, 0.853, 0.852], F) + y[..., None] * [0.198, 0.073, 0.018]
    circle = sstep(0.413, 0.408, np.hypot(x - 0.52, y - 0.431))
    bg += circle[..., None] * [0.153, 0.057, 0.002]
    return np.clip(np.where(g["hit"][..., None], c, bg), 0, 1)


def window(g, cam_y, fov, seed):
    """Last Light. Project slats in world space, with a cool grazing light."""
    d = g["depth"]
    y, x = np.indices(d.shape, dtype=np.float32)
    x = (x + 0.5) / d.shape[1] - 0.5
    y = 0.5 - (y + 0.5) / d.shape[0]
    nx, ny, nz = g["normal"].transpose(2, 0, 1)
    height = cam_y + 2 * fov * d * (y + 0.19 * x) + 0.35 * (d - 4.25)
    slit = np.exp(-(((height - 0.03) / 0.091) ** 6))
    bands = np.exp(-(((height + 0.265) / 0.046) ** 4)) + 0.55 * np.exp(-(((height - 0.36) / 0.055) ** 4))
    sun = (slit + 0.62 * bands) * np.clip(0.5 + 0.52 * nx + 0.35 * nz, 0, 1)
    c = g["color"] * ([0.092, 0.151, 0.225] + sun[..., None] * [1.45, 0.77, 0.37])
    edge = np.maximum(0, -0.92 * nx + 0.29 * ny - 0.29 * nz) ** 3
    edge[g["mat"] == 2] *= 0.14
    c += edge[..., None] * [0.05, 0.48, 0.55]
    glow = np.exp(-((x + 0.35) ** 2 + (y - 0.13) ** 2) * 5)
    bg = [0.004, 0.008, 0.016] + glow[..., None] * [0.014, 0.19, 0.21]
    return grade(np.where(g["hit"][..., None], c, bg), d, focus=4.25, aperture=0.055, seed=seed)
