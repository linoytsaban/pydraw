"""Shared helpers for the paint media (wave 15): regions, region-wise smoothing, value plan, focal blend."""
import numpy as np
from scipy import ndimage

LUMW = np.array([.3, .59, .11], np.float32)


def lum(a):
    return a @ LUMW


def bg_regions(rgb, obj, horizon, k=8, iters=8, seed=0):
    """wash regions: objects keep their ids; the background (id 0) is split by colour (k-means on a blurred copy) and by
    the horizon (sky / ground), each region gets a new id >= 1_000_000"""
    H, W = obj.shape
    bgm = obj == 0
    reg = obj.astype(np.int64).copy()
    if not bgm.any():
        return reg
    sm = np.stack([ndimage.gaussian_filter(rgb[..., c], 3) for c in range(3)], -1)
    X = sm[bgm][:: max(1, int(bgm.sum() // 6000))]
    rng = np.random.default_rng(seed)
    C = X[rng.choice(len(X), min(k, len(X)), replace=False)].copy()
    for _ in range(iters):
        d = ((X[:, None, :] - C[None]) ** 2).sum(-1)
        a = d.argmin(1)
        for j in range(len(C)):
            if (a == j).any():
                C[j] = X[a == j].mean(0)
    full = sm[bgm]
    lab = np.empty(len(full), np.int64)
    for s in range(0, len(full), 65536):
        lab[s:s + 65536] = ((full[s:s + 65536, None, :] - C[None]) ** 2).sum(-1).argmin(1)
    sky = (np.arange(H)[:, None] < horizon).repeat(W, 1)[bgm]
    # majority filter on the label image so the regions are washes, not speckle
    L = np.full((H, W), -1, np.int64)
    L[bgm] = lab + 100 * sky
    Lf = ndimage.median_filter(np.where(bgm, L, -1), size=5)
    reg[bgm] = 1_000_000 + np.maximum(Lf[bgm], 0)
    return reg


def region_blur(A, reg, sigma):
    """normalized-convolution blur that does not mix across region labels (approximation: blur each big region)"""
    if sigma <= .3:
        return A.copy()
    out = np.empty_like(A)
    labs, cnt = np.unique(reg, return_counts=True)
    A3 = A if A.ndim == 3 else A[..., None]
    o3 = out if out.ndim == 3 else out[..., None]
    for l, c in zip(labs, cnt):
        m = reg == l
        ys, xs = np.nonzero(m)
        pad = int(3 * sigma) + 1
        y0, y1 = max(0, ys.min() - pad), min(reg.shape[0], ys.max() + pad + 1)
        x0, x1 = max(0, xs.min() - pad), min(reg.shape[1], xs.max() + pad + 1)
        mm = m[y0:y1, x0:x1].astype(np.float32)
        den = ndimage.gaussian_filter(mm, sigma) + 1e-6
        for ch in range(A3.shape[-1]):
            num = ndimage.gaussian_filter(A3[y0:y1, x0:x1, ch] * mm, sigma)
            sub = o3[y0:y1, x0:x1, ch]
            sub[mm > 0] = (num / den)[mm > 0]
    return out


def focal_blur(A, reg, focal, s_lo, s_hi):
    """region blur whose radius follows focus: s_hi where the eye goes (fine), s_lo elsewhere (broad)"""
    a = region_blur(A, reg, s_hi)
    b = region_blur(A, reg, s_lo)
    f = focal if A.ndim == 2 else focal[..., None]
    return a * f + b * (1 - f)


def boundaries(reg, width=1):
    """1 on pixels whose 4-neighbour has a different region label"""
    b = np.zeros(reg.shape, bool)
    b[:, 1:] |= reg[:, 1:] != reg[:, :-1]
    b[:, :-1] |= reg[:, 1:] != reg[:, :-1]
    b[1:] |= reg[1:] != reg[:-1]
    b[:-1] |= reg[1:] != reg[:-1]
    if width > 1:
        b = ndimage.binary_dilation(b, iterations=width - 1)
    return b


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / np.maximum(e1 - e0, 1e-6), 0, 1)
    return t * t * (3 - 2 * t)


def weather(out, G, mono=None, alpha=.85):
    """rain / snow / mist particles the scene drew (G.layer == 7) survive the medium: laid over the painting as quick
    lifted or dry-brushed marks in their own colour (mono: graphite colour for drawings - a mark the value of the particle)"""
    if "layer" not in G:
        return out
    m = (G["layer"] == 7) & (G["obj"] == 0)
    # rain streaks / snow flakes drawn into the sky layer itself: thin marks that stand off the sky by contrast
    v = lum(np.asarray(G["rgb"], np.float32)) / 255.0
    hp = np.abs(v - ndimage.gaussian_filter(v, 2.5))
    thin = (hp > .045) & (G["obj"] == 0) & (G["layer"] == 1)
    thin &= ~ndimage.binary_opening(thin, structure=np.ones((3, 3), bool))
    if thin.sum() > 40:
        m = m | thin
    if m.sum() < 20:
        return out
    a = np.clip(ndimage.gaussian_filter(m.astype(np.float32), .6) * 1.6, 0, 1) * alpha
    src = np.asarray(G["rgb"], np.float32)
    # never on the bare paper margin (a watercolour's deckle, a sketch's vignette)
    o = np.asarray(out, np.float32)
    bare = (lum(o) > 232) & ((o.max(-1) - o.min(-1)) < 22)
    a = a * (1 - ndimage.gaussian_filter(bare.astype(np.float32), 1.0))
    if mono is not None:
        # a drawing: the particle as a pencil mark (darker than paper by its contrast with the surroundings)
        v = lum(src) / 255.0
        d = np.abs(v - ndimage.gaussian_filter(v, 4)) * 2.5
        src = out * (1 - np.clip(d, .2, .6)[..., None]) + np.asarray(mono, np.float32) * np.clip(d, .2, .6)[..., None]
    return out * (1 - a[..., None]) + src * a[..., None]
