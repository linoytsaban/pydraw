"""Portrait sprites with material-specific ramps on a single pixel grid."""

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, maximum_filter, minimum_filter
from .field import F

INK = np.array([28, 18, 46], F)
PAPER = np.array([255, 244, 204], F)
CROSS = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], bool)


def ramps(base, skintone=False):
    """Shared purple shadows, warm midtones and small honey-coloured accents."""
    dark = np.array([100, 34, 60], F) if skintone else np.array([46, 40, 86], F)
    mid = np.clip(255 * base ** (1 / 2.2), 0, 255)
    if skintone:
        mid = mid * [1.02, 0.926, 0.870] + [15, 1, 3]
    else:
        mid = mid * 1.03 + [6, 7, 15]
    shadow = mid * [0.69, 0.54, 0.63] + dark * 0.37
    deep = mid * [0.34, 0.23, 0.29] + INK * 0.755 + dark * 0.14
    stroke = mid * 0.88 + dark * 0.17
    lit = mid * 0.84 + PAPER * 0.205
    glint = mid * 0.56 + PAPER * 0.483
    if not skintone:
        # Deep black material still needs increasing values. Borrow cool
        # highlights from the evening sky before adding the warmest accents.
        hue = np.clip((86 - mid.mean()) / 55.0, 0.0, 1.0)
        night = np.array(
            [[31, 22, 51], [43, 30, 64], [53, 41, 79], [73, 53, 94], [100, 82, 128], [162, 141, 175]], F
        )
        colors = np.array([deep, shadow, stroke, mid, lit, glint])
        return np.clip(colors + hue * (night - colors), 0, 255)
    return np.clip([deep, shadow, stroke, mid, lit, glint], 0, 255)


def sky(n, seed):
    """A setting sun behind the sitter, with a few scattered evening stars."""
    y, x = np.indices((n, n))
    center = 0.453 + 0.082 * (seed % 3)
    sky = np.full((n, n, 3), [42, 33, 89], F)
    sky[y > 0.191 * n] = [62, 46, 118]
    sky[y > 0.326 * n] = [102, 68, 148]
    sky[y > 0.502 * n] = [182, 86, 145]
    sky[y > 0.641 * n] = [241, 131, 125]
    sky[y > 0.787 * n] = [255, 184, 119]
    # A break in the disk below the hairline at the horizon.
    disk = np.hypot(x - center * n, y - 0.518 * n) < 0.410 * n
    sky[disk] = [255, 203, 109]
    sky[disk & (y < 0.434 * n)] = [255, 227, 144]
    sky[disk & (y > 0.624 * n)] = [255, 153, 109]
    rng = np.random.default_rng(seed + 296)
    for i in range(20):
        ix, iy = rng.integers(n, size=2)
        if disk[iy, ix] or iy > 0.58 * n:
            continue
        sky[iy, ix] = PAPER
        if i % 3 == 0 and min(ix, iy) > 0 and max(ix, iy) < n - 1:
            sky[iy - 1 : iy + 2, ix] = sky[iy, ix - 1 : ix + 2] = PAPER
    for i in range(12):
        ix, iy = rng.integers(n), rng.integers(int(0.55 * n), n)
        sky[iy, ix : ix + int(n * 0.14)] = [247, 133, 131]
    return sky


def paint(g, size):
    """Quantize light within each material before outlining landmark pixels."""
    zoom = max(1, round(size / 92))
    n = max(1, round(size / zoom))
    width = g["mat"].shape[1]
    idx = np.minimum(width - 1, ((np.arange(n) + 0.5) * width / n).astype(int))
    indices = np.ix_(idx, idx)
    grid_y, grid_x = np.indices((n, n))

    def sample(key):
        return g[key][indices]

    def mean(key):
        sigma = max(0.31, width / n * 0.38)
        return gaussian_filter(g[key].astype(F), sigma)[indices]

    def peak(key):
        footprint = max(1, round(width / n))
        return maximum_filter(g[key], size=footprint)[indices]

    mat = sample("mat")
    depth = sample("depth")
    skin = mat == 0
    hair = mat == 2
    result = sky(n, g["seed"])
    albedo = np.maximum(0, sample("albedo"))
    normal = sample("normal")
    light = mean("light")
    ao = mean("ao")
    spec = peak("spec")
    # Pairs of neighbouring pixels trade the threshold near a band edge.
    checker = ((grid_x + grid_y) % 2 - 0.5) * 0.285
    value = (
        0.55 + 3.07 * np.maximum(0, light) + 0.58 * normal[..., 2] + 0.30 * normal[..., 1] + 1.85 * (ao - 1)
    )
    value += np.minimum(0.80, 10 * spec)
    beard = sample("beard") if "beard" in g else np.zeros_like(hair)
    for mask in (skin, hair & ~beard, beard, mat == 3, mat == 5):
        if not mask.any():
            continue
        ramp = ramps(np.median(albedo[mask], axis=0), mask is skin)
        level = value.copy()
        if mask is skin:
            level += 0.137
        elif np.any(mask & hair):
            # Group subpixel hairs into broad highlight ribbons.
            if "fibres" in g:
                level += 0.54 * mean("fibres")
            level += np.minimum(0.65, 15 * spec) - 0.44
        levels = np.clip(np.floor(level + checker + 0.5), 0, 5).astype(int)
        result[mask] = ramp[levels[mask]]
    # A dark lip and the lighter lower pad follow the actual mouth.
    lips = skin & (mean("lip") > 0.33)
    result[lips & (light < 0.14)] = [116, 40, 65]
    result[lips & (light >= 0.14)] = [184, 60, 72]
    result[lips & (light > 0.56)] = [233, 111, 100]
    feature = peak("features")
    result[skin & (feature > 0.344)] = [104, 40, 57]
    result[skin & (feature > 0.55)] = INK
    oral = mat == 4
    result[oral] = [64, 20, 45]
    result[oral & (albedo[..., 0] > 0.116)] = [160, 57, 83]
    result[oral & (albedo[..., 1] > 0.114)] = PAPER
    # Sclera, iris and glint get their own pixels even on a dark face.
    eye = mat == 1
    result[eye] = [242, 217, 191]
    iris = eye & (mean("iris") > 0.36)
    result[iris] = [65, 44, 72]
    result[iris & (albedo[..., 1] > 0.051)] = [75, 129, 136]
    result[iris & (albedo[..., 0] < 0.024)] = INK
    result[eye & (spec > 0.185)] = PAPER
    above = np.roll(eye, -1, axis=0) & skin
    result[above] = INK
    # Hand, cap, frames and sleeve at their real occlusion boundaries.
    edge = (maximum_filter(depth, footprint=CROSS) - depth > 0.133) & (mat >= 0)
    edge |= (hair | (mat == 3)) & (minimum_filter(mat, footprint=CROSS) != mat)
    result[edge & ~eye] = INK
    result[(mat == 5) & (spec > 0.05)] = PAPER
    jewel = mat == 6
    if jewel.any():
        light = np.maximum(0, sample("color")[jewel]) ** 0.48
        # A last small ramp for the translucent ruby and its inhabitant.
        gem = np.array(
            [
                [79, 23, 52],
                [143, 28, 66],
                [196, 39, 56],
                [234, 48, 68],
                [255, 98, 111],
                [255, 169, 162],
                [255, 244, 204],
                [145, 65, 32],
                [222, 119, 38],
                [253, 196, 43],
                [255, 227, 144],
                [28, 18, 46],
            ],
            F,
        )
        scores = np.sum((255 * np.minimum(1.0, light[:, None]) - gem) ** 2, axis=-1)
        result[jewel] = gem[np.argmin(scores, axis=1)]
        result[jewel & edge] = gem[1]
    return Image.fromarray(np.uint8(np.clip(result + 0.5, 0, 255))).resize(
        (size, size), Image.Resampling.NEAREST
    )
