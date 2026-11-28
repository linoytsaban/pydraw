"""Shared helpers for the medium renderers (wave 15): colour spaces, noise, paper, value maps. numpy only, float32.

Everything here is pure code: no image files, no learned models. Noise is seeded value noise (gaussian-filtered random
fields summed over octaves), paper is noise shaped like a sheet's tooth and fibres.
"""
import numpy as np
from scipy import ndimage


# ------------------------------------------------------------------------------------------------ colour
def srgb_to_lin(c):
    c = np.asarray(c, np.float32) / 255.0
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4).astype(np.float32)


def lin_to_srgb(c):
    c = np.clip(c, 0, 1)
    return (np.where(c <= .0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - .055) * 255).astype(np.float32)


def oklab(rgb):
    """sRGB 0..255 (..., 3) -> OKLab (..., 3)"""
    l = srgb_to_lin(rgb)
    M1 = np.array([[.4122214708, .5363325363, .0514459929], [.2119034982, .6806995451, .1073969566],
                   [.0883024619, .2817188376, .6299787005]], np.float32)
    M2 = np.array([[.2104542553, .7936177850, -.0040720468], [1.9779984951, -2.4285922050, .4505937099],
                   [.0259040371, .7827717662, -.8086757660]], np.float32)
    lms = np.cbrt(l @ M1.T)
    return (lms @ M2.T).astype(np.float32)


def from_oklab(lab):
    M2i = np.array([[1, .3963377774, .2158037573], [1, -.1055613458, -.0638541728], [1, -.0894841775, -1.2914855480]],
                   np.float32)
    M1i = np.array([[4.0767416621, -3.3077115913, .2309699292], [-1.2684380046, 2.6097574011, -.3413193965],
                    [-.0041960863, -.7034186147, 1.7076147010]], np.float32)
    lms = (np.asarray(lab, np.float32) @ M2i.T) ** 3
    return lin_to_srgb(lms @ M1i.T)


def lum(rgb):
    """perceptual lightness 0..1 (OKLab L)"""
    return np.clip(oklab(rgb)[..., 0], 0, 1)


# ------------------------------------------------------------------------------------------------ noise
def noise(H, W, seed, scale, octaves=3):
    """smooth value noise in -.5..5-ish, feature size `scale` px, sum of octaves"""
    rng = np.random.default_rng(seed)
    out = np.zeros((H, W), np.float32)
    amp, tot = 1.0, 0.0
    s = float(scale)
    for _ in range(octaves):
        h, w = max(2, int(H / s) + 3), max(2, int(W / s) + 3)
        g = rng.random((h, w), dtype=np.float32) - .5
        z = ndimage.zoom(g, (H / (h - 2), W / (w - 2)), order=3, mode="reflect")[:H, :W]
        if z.shape != (H, W):
            z = np.pad(z, ((0, H - z.shape[0]), (0, W - z.shape[1])), mode="edge")
        out += amp * z
        tot += amp
        amp *= .5
        s /= 2.0
        if s < 1:
            break
    return out / tot


def paper(H, W, seed, tone=(246, 241, 230), tooth=1.0):
    """a sheet of paper: warm off-white, low-frequency mottling, fine tooth, a few fibres. Returns HxWx3 float32 and the
    tooth field (0..1, high = a raised grain bump that a dry pen / crayon catches)"""
    base = np.ones((H, W, 3), np.float32) * np.asarray(tone, np.float32)
    mot = noise(H, W, seed + 1, max(H, W) / 5, 3)
    rng = np.random.default_rng(seed + 2)
    fine = ndimage.gaussian_filter(rng.random((H, W), dtype=np.float32), .7) - .5
    t = np.clip(.5 + fine * 3.0, 0, 1)
    base += (mot[..., None] * 10 + fine[..., None] * 9 * tooth)
    return base, t


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a + 1e-9), 0, 1)
    return t * t * (3 - 2 * t)
