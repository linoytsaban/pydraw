"""image IO + colour helpers for figcritic (pure numpy / scipy / PIL; nothing learned).

All analysis runs on a float32 RGB array in 0..255. Transparent pixels are composited on white (references with alpha) -
the background is recorded separately by `figure_mask`."""
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

_M = np.array([[.4124, .3576, .1805], [.2126, .7152, .0722], [.0193, .1192, .9505]], np.float32)


def load_rgb(path, crop=None, bg=(255, 255, 255)):
    """crop = [x0, y0, x1, y1] in the source image's pixels (refs.json); returns float32 HxWx3"""
    im = Image.open(path)
    if im.mode in ("LA", "PA") or (im.mode in ("P", "L", "RGB") and "transparency" in im.info):
        im = im.convert("RGBA")
    if im.mode == "RGBA":
        base = Image.new("RGBA", im.size, tuple(bg) + (255,))
        im = Image.alpha_composite(base, im)
    im = im.convert("RGB")
    if crop:
        im = im.crop(tuple(int(v) for v in crop))
    return np.asarray(im, np.float32)


def alpha_of(path, crop=None):
    im = Image.open(path)
    if im.mode in ("LA", "PA") or (im.mode in ("P", "L", "RGB") and "transparency" in im.info):
        im = im.convert("RGBA")
    if im.mode != "RGBA":
        return None
    if crop:
        im = im.crop(tuple(int(v) for v in crop))
    a = np.asarray(im, np.uint8)[..., 3]
    return a if (a < 255).any() else None


def lab(rgb):
    c = np.asarray(rgb, np.float32) / 255.0
    c = np.where(c > .04045, ((c + .055) / 1.055) ** 2.4, c / 12.92)
    xyz = c @ _M.T / np.array([.9505, 1.0, 1.089], np.float32)
    f = np.where(xyz > .008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1).astype(np.float32)


def lum(rgb):
    """CIE L* 0..100"""
    return lab(rgb)[..., 0]


def resize(rgb, scale=None, size=None, nearest=False):
    h, w = rgb.shape[:2]
    if size is None:
        size = (max(1, int(round(w * scale))), max(1, int(round(h * scale))))
    im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))
    return np.asarray(im.resize(size, Image.NEAREST if nearest else Image.LANCZOS), np.float32)


def pixel_block(rgb, kmax=16, tol=0.995):
    """the native pixel size of an upscaled pixel-art image: the largest k (dividing at offset 0) such that >= tol of the
    k x k blocks are flat. 1 = not block-upscaled."""
    h, w = rgb.shape[:2]
    a = rgb.astype(np.int32)
    best = 1
    for k in range(2, kmax + 1):
        hh, ww = (h // k) * k, (w // k) * k
        if hh < 8 * k or ww < 8 * k:
            break
        b = a[:hh, :ww].reshape(hh // k, k, ww // k, k, 3)
        flat = (b == b[:, :1, :, :1]).all(axis=(1, 3, 4))
        if flat.mean() >= tol:
            best = k
    return best


def native(rgb):
    """downsample block-upscaled pixel art to its native grid (nearest); returns (native, k)"""
    k = pixel_block(rgb)
    if k == 1:
        return rgb, 1
    return rgb[::k, ::k].copy(), k


def border_bg(rgb, frac=0.04):
    """median colour of the frame border (a robust background estimate)"""
    h, w = rgb.shape[:2]
    b = max(1, int(min(h, w) * frac))
    px = np.concatenate([rgb[:b].reshape(-1, 3), rgb[-b:].reshape(-1, 3), rgb[:, :b].reshape(-1, 3), rgb[:, -b:].reshape(-1, 3)])
    return np.median(px, 0)


def figure_mask(rgb, alpha=None, tol=14.0):
    """figure = not (border-connected pixels within tol dE of a border colour cluster). With alpha: alpha > 0."""
    if alpha is not None:
        return alpha > 0
    L = lab(ndi.uniform_filter(rgb, size=(3, 3, 1)))
    h, w = rgb.shape[:2]
    b = max(1, int(min(h, w) * .03))
    border = np.concatenate([L[:b].reshape(-1, 3), L[:, :b].reshape(-1, 3), L[:, -b:].reshape(-1, 3)])  # top + sides
    # 3 border colour centres (gradient / vignette backgrounds)
    rng = np.random.default_rng(0)
    sub = border[rng.choice(len(border), min(len(border), 3000), replace=False)]
    C = sub[rng.choice(len(sub), 3, replace=False)]
    for _ in range(10):
        l = ((sub[:, None] - C[None]) ** 2).sum(-1).argmin(1)
        C = np.array([sub[l == j].mean(0) if (l == j).any() else C[j] for j in range(3)])
    d = np.sqrt(((L[:, :, None, :] - C[None, None]) ** 2).sum(-1)).min(-1)
    cand = d < tol
    lb, n = ndi.label(cand)
    edge = np.unique(np.concatenate([lb[0], lb[:, 0], lb[:, -1]]))
    bg = np.isin(lb, edge[edge > 0])
    fig = ~bg
    fig = ndi.binary_opening(fig, iterations=1)
    return fig
