"""Realism from the statistics of natural images (pure numpy/scipy, no learned weights, no image files).

Real photographs share measurable regularities that clean CG renders lack. This module imposes them in code:

1. Scale invariance: natural images have a ~1/f^2 power spectrum. Surface detail is synthesised with a per-material
   spectral slope (power ~ f^-slope on the surface) instead of smooth 3-octave value noise. `spectrum()` measures the
   radially averaged spectrum of a render so the slope can be checked against the 1/f^2 reference.
2. Dead leaves (Lee, Mumford & Huang 2001): natural clutter is a stack of occluding objects with a power-law size
   distribution (p(r) ~ r^-3, which is what makes the result scale invariant). Used for grass blades on the ground,
   foliage in tree crowns, gravel / aggregate, and the distant tree line.
3. Texture synthesis to hand-written statistics (Portilla-Simoncelli style, simplified): per material we write down
   the spectral slope, orientation anisotropy, octave band limits, cross-scale magnitude coupling and the marginal
   histogram's skew / kurtosis, then alternate projections (impose subband energies, impose the marginal).
4. A physically modelled camera as the last stage: lens distortion + lateral chromatic aberration, lens MTF, natural
   vignetting, sensor spectral cross-talk, Bayer RGGB mosaic with photon (shot) noise + read noise + ADC quantisation
   at an ISO picked from the scene light, Malvar-He-Cutler demosaic, white-balance gains and the inverse colour matrix
   (which colours the noise like a real sensor), raw highlight clipping, partial grey-world auto white balance,
   and after the tone curve a JPEG-like 4:2:0 + 8x8 DCT quantisation.

Hooks in pydraw3d/__init__.py are guarded by `ON` (set per render: photographic prompts only, never painted styles).
All synthesised tiles are periodic, built lazily once per process and cached."""
import math, zlib
import numpy as np

ON = False          # set by plot3d for each render
FP = 0.004          # current object's footprint: local model units per pixel (set per object by plot3d)
RES = 512

_CACHE = {}


# ---------------------------------------------------------------------------------------------------------------
# measurement
# ---------------------------------------------------------------------------------------------------------------
def spectrum(img):
    """Radially averaged power spectrum of an image's luminance (H, W[, 3], uint8 or float 0..1), Hann-windowed.
    Returns (f in cycles/pixel, power, fitted slope of log P vs log f over 2/N .. 0.25 c/px)."""
    a = np.asarray(img, float)
    if a.max() > 1.5:
        a = a / 255.0
    if a.ndim == 3:
        a = a[..., :3] @ np.array([.299, .587, .114])
    n = min(a.shape)
    a = a[:n, :n]
    a = a - a.mean()
    w = np.hanning(n)
    a = a * w[:, None] * w[None, :]
    P = np.abs(np.fft.fftshift(np.fft.fft2(a))) ** 2
    yy, xx = np.indices(P.shape) - n // 2
    r = np.hypot(xx, yy).astype(int)
    tot = np.bincount(r.ravel(), P.ravel())
    cnt = np.bincount(r.ravel())
    k = np.arange(1, n // 2)
    p = tot[1:n // 2] / np.maximum(cnt[1:n // 2], 1)
    f = k / n
    sel = (f >= 2.0 / n) & (f <= .25)
    slope = np.polyfit(np.log(f[sel]), np.log(p[sel]), 1)[0]
    return f, p, slope


def band_slopes(img):
    """Slopes in three bands (low 2/N-.03, mid .03-.12, high .12-.35 c/px): a CG render is typically right at low
    frequencies (silhouettes) but falls off too fast at high frequencies (smooth surfaces)."""
    f, p, s = spectrum(img)
    out = []
    for lo, hi in ((2.0 / (2 * len(f)), .03), (.03, .12), (.12, .35)):
        sel = (f >= lo) & (f <= hi)
        out.append(float(np.polyfit(np.log(f[sel]), np.log(p[sel]), 1)[0]))
    return s, out


# ---------------------------------------------------------------------------------------------------------------
# synthesis to hand-specified statistics
# ---------------------------------------------------------------------------------------------------------------
def _freq(N, dim):
    k = np.fft.fftfreq(N) * N
    return np.meshgrid(*([k] * dim), indexing="ij")


def _cornish_fisher(z, skew, kurt):
    """map standard normal samples to a distribution with the given skew and excess kurtosis (Cornish-Fisher)"""
    return (z + skew / 6 * (z * z - 1) + kurt / 24 * (z ** 3 - 3 * z) - skew * skew / 36 * (2 * z ** 3 - 5 * z))


def _match_hist(x, skew, kurt, rng):
    """impose the marginal histogram exactly (rank matching to sorted target samples), mean 0, std 1"""
    t = np.sort(_cornish_fisher(rng.standard_normal(x.size), skew, kurt))
    t = (t - t.mean()) / (t.std() + 1e-9)
    out = np.empty(x.size)
    out[np.argsort(x.ravel(), kind="stable")] = t
    return out.reshape(x.shape)


def synth(N=64, dim=3, slope=2.0, aniso=(1, 1, 1), band=(1.0, 16.0), skew=0.0, kurt=0.0, couple=0.0, seed=0, iters=2):
    """Periodic random field (N^dim) with hand-written statistics, Portilla-Simoncelli style (simplified):
    - power spectrum ~ k^-(slope + dim - 2) so any 2D slice / the 2D tile itself has power ~ f^-slope
      (slope 2 = natural images), stretched by `aniso` (features `aniso[i]` times longer along axis i),
      band-limited to `band` cycles per tile (soft octave edges);
    - cross-scale magnitude coupling: fine octaves are modulated by the local magnitude of the coarser octaves
      (edges and clumps co-occur across scales, which Gaussian noise lacks);
    - marginal skew / excess kurtosis imposed by histogram matching;
    - alternating projections: re-impose octave x orientation subband energies, then the marginal again."""
    rng = np.random.default_rng(seed)
    K = _freq(N, dim)
    ka = np.sqrt(sum((k * a) ** 2 for k, a in zip(K, aniso[:dim])))
    kr = np.sqrt(sum(k * k for k in K))
    lo, hi = band
    win = np.clip(np.log2(np.maximum(ka, 1e-6) / (lo * .7)) / .5, 0, 1) * np.clip(np.log2(hi * 1.4 / np.maximum(ka, 1e-6)) / .5, 0, 1)
    A = np.where(ka > 0, np.maximum(ka, .5) ** (-(slope + dim - 2) / 2), 0) * win
    x = np.real(np.fft.ifftn(np.fft.fftn(rng.standard_normal((N,) * dim)) * A))
    x /= x.std() + 1e-9
    # octave x orientation subbands (orientation = which axis dominates the frequency vector)
    octv = np.floor(np.log2(np.maximum(kr, .5))).astype(int)
    orient = np.argmax(np.stack([np.abs(k) for k in K]), 0)
    lab = (octv + 2) * dim + orient
    lab[kr == 0] = 0

    def energies(X):
        return np.bincount(lab.ravel(), (np.abs(X) ** 2).ravel(), minlength=lab.max() + 1)

    Et = energies(np.fft.fftn(x))
    if couple > 0:
        # coarse = lower half of the band (in octaves), fine = upper half; |coarse| envelope drives fine magnitude
        mid = math.sqrt(lo * hi)
        X = np.fft.fftn(x)
        coarse = np.real(np.fft.ifftn(X * (ka < mid)))
        fine = np.real(np.fft.ifftn(X * (ka >= mid)))
        env = np.abs(coarse)
        env = np.real(np.fft.ifftn(np.fft.fftn(env) * np.exp(-(kr / (mid * .7)) ** 2)))
        env = np.clip(env / (env.mean() + 1e-9), 0, 3)
        x = coarse + fine * env ** couple
        x /= x.std() + 1e-9
    for it in range(iters):
        x = _match_hist(x, skew, kurt, rng)
        if it == iters - 1:
            break
        X = np.fft.fftn(x)
        E = energies(X)
        g = np.sqrt(Et / np.maximum(E, 1e-12))
        g[Et == 0] = 1.0
        x = np.real(np.fft.ifftn(X * g[lab]))
        x /= x.std() + 1e-9
    return x.astype(np.float32)


def dead_leaves(N=256, dim=2, rmin=1.5, rmax=40.0, shape="disk", aspect=1.0, cover=4.0, seed=0, maxn=60000):
    """Dead-leaves model on a periodic N^dim grid: leaves (disks / balls / upright blades) with radii drawn from
    p(r) ~ r^-3 on [rmin, rmax] fall one after another; each pixel shows the first leaf that covers it in
    front-to-back order. Returns (leaf index per pixel, relative position inside the leaf in [-1,1] along the
    last axis, normalised radial distance from the leaf centre, number of leaves)."""
    rng = np.random.default_rng(seed)
    # radii from the r^-3 law by inverse CDF: F(r) = (rmin^-2 - r^-2) / (rmin^-2 - rmax^-2)
    vol = N ** dim
    # enough leaves to cover the plane ~`cover` times
    u = rng.random(maxn)
    r = 1.0 / np.sqrt(rmin ** -2 - u * (rmin ** -2 - rmax ** -2))
    area = (math.pi if dim == 2 else 4 / 3 * math.pi) * r ** dim * (aspect if dim == 2 else 1.0)
    n = int(np.searchsorted(np.cumsum(area), cover * vol)) + 1
    n = min(n, maxn)
    r = r[:n]
    cen = rng.random((n, dim)) * N
    zbuf = np.full((N,) * dim, n, np.int32)
    # bin radii so leaves of one bin share a stencil (vectorised minimum.at per bin)
    rb = np.clip(np.round(r * 2) / 2, rmin, rmax)
    info = []
    for rv in np.unique(rb):
        idx = np.nonzero(rb == rv)[0]
        if dim == 2:
            ry, rx = rv * (aspect if shape == "blade" else 1.0), rv
            R = int(math.ceil(max(rx, ry)))
            oy, ox = np.mgrid[-R:R + 1, -R:R + 1]
            inside = (ox / rx) ** 2 + (oy / ry) ** 2 <= 1.0
            if shape == "blade":
                # upright blade: tapers to a point at the top (narrower with height)
                tpos = (oy + ry) / (2 * ry)      # 0 at the top (y down) ... 1 at the base
                inside = (np.abs(ox) <= rx * np.clip(tpos, 0, 1) ** .6) & (np.abs(oy) <= ry)
            offs = np.stack([oy[inside], ox[inside]], -1)
        else:
            R = int(math.ceil(rv))
            o = np.mgrid[-R:R + 1, -R:R + 1, -R:R + 1].reshape(3, -1).T
            offs = o[(o ** 2).sum(-1) <= rv * rv]
        if len(offs) == 0:
            offs = np.zeros((1, dim), int)
        ci = np.floor(cen[idx]).astype(np.int64)
        pos = (ci[:, None, :] + offs[None, :, :]) % N
        flat = np.ravel_multi_index(tuple(pos[..., d] for d in range(dim)), (N,) * dim)
        np.minimum.at(zbuf.reshape(-1), flat.ravel(), np.repeat(idx.astype(np.int32), len(offs)))
        info.append((idx, offs, flat))
    # second pass: position of each pixel inside its (visible) leaf
    rel = np.zeros(vol, np.float32)
    rad = np.zeros(vol, np.float32)
    zf = zbuf.reshape(-1)
    for idx, offs, flat in info:
        mine = zf[flat] == idx[:, None]
        rr = r[idx][:, None]
        ry = rr * (aspect if (shape == "blade" and dim == 2) else 1.0)
        oy = np.broadcast_to(offs[None, :, 0], flat.shape)
        rel[flat[mine]] = (oy / ry)[mine]
        rad[flat[mine]] = (np.sqrt((offs ** 2).sum(-1))[None, :] / rr)[mine]
    zbuf = np.where(zbuf >= n, 0, zbuf)
    return zbuf, rel.reshape(zbuf.shape), rad.reshape(zbuf.shape), n


# ---------------------------------------------------------------------------------------------------------------
# material table: the hand-written statistics
# ---------------------------------------------------------------------------------------------------------------
# solid (3D) textures for model surfaces. slope = power-spectrum slope on the surface (2 = natural image),
# aniso = feature elongation along local (x, y, z), amp = std of log-albedo, skew / kurt = marginal shape,
# couple = cross-scale magnitude coupling, period = tile period in model units (object height = 1),
# chroma = log-albedo shift per channel for the second (decorrelated) channel.
SOLID = {
    None:      dict(slope=2.0, aniso=(1, 1, 1), amp=.035, skew=0, kurt=0, couple=0, period=1.5, chroma=(.03, 0, -.03)),
    "fur":     dict(slope=1.4, aniso=(1, 5, 1), amp=.11, skew=-.6, kurt=.5, couple=.4, period=.9, chroma=(.04, .01, -.05)),
    "bark":    dict(slope=1.8, aniso=(1, 7, 1), amp=.32, skew=-1.0, kurt=1.0, couple=.8, period=.9, chroma=(.04, 0, -.05)),
    "stone":   dict(slope=2.1, aniso=(1, 1, 1), amp=.22, skew=-.4, kurt=1.5, couple=.6, period=1.2, chroma=(.04, .01, -.04)),
    "plaster": dict(slope=2.4, aniso=(1, 1, 1), amp=.07, skew=-.3, kurt=.5, couple=.3, period=2.0, chroma=(.02, 0, -.02)),
    "pores":   dict(slope=1.3, aniso=(1, 1, 1), amp=.07, skew=-.8, kurt=1.0, couple=.2, period=.8, chroma=(.03, 0, -.03)),
    "wood":    dict(slope=1.8, aniso=(10, 1, 1), amp=.14, skew=-.5, kurt=.3, couple=.5, period=1.0, chroma=(.04, 0, -.05)),
    "speckle": dict(slope=2.0, aniso=(1, 2, 1), amp=.08, skew=0, kurt=0, couple=.3, period=1.0, chroma=(.05, -.02, -.03)),
    "tiles":   dict(slope=2.0, aniso=(1, 1, 1), amp=.12, skew=-.5, kurt=.5, couple=.4, period=1.0, chroma=(.04, 0, -.04)),
    "lumpy":   dict(slope=1.9, aniso=(1, 1, 1), amp=.12, skew=-.4, kurt=.5, couple=.5, period=1.0, chroma=(.04, 0, -.04)),
    "grain":   dict(slope=1.4, aniso=(1, 1, 1), amp=.12, skew=.5, kurt=1.0, couple=.3, period=.8, chroma=(.04, 0, -.04)),
}
# kinds that REPLACE the legacy smooth noise (their legacy look is only fbm); others keep the legacy pattern
# (wood rings, roof-tile rows, speckles...) and get the natural statistics on top
REPLACE = {None, "fur", "bark", "stone", "plaster", "pores", "lumpy"}


def _solid(kind):
    key = ("solid", kind)
    if key not in _CACHE:
        m = SOLID.get(kind, SOLID[None])
        v = synth(64, 3, m["slope"], m["aniso"], (1.0, 24.0), m["skew"], m["kurt"], m["couple"], seed=zlib.crc32(str(kind).encode()) % 997)
        c = synth(32, 3, 2.4, (1, 1, 1), (1.0, 8.0), 0, 0, 0, seed=zlib.crc32(str(kind).encode()) % 997 + 1)
        _CACHE[key] = (v, c)
    return _CACHE[key]


def _foliage():
    """3D dead leaves (balls, r^-3 radii) for tree crowns: each leaf cluster its own brightness / hue, darker at its
    rim (self-shadowing inside the crown)"""
    if "foliage" not in _CACHE:
        N = 64
        z, rel, rad, n = dead_leaves(N, 3, rmin=1.2, rmax=6.0, cover=3.0, seed=5, maxn=120000)
        rng = np.random.default_rng(6)
        lv = rng.standard_normal(n + 1).astype(np.float32)
        hv = rng.standard_normal(n + 1).astype(np.float32)
        val = lv[z] * .9 - .3 * rad ** 2 - .25 * rel    # rel: -1 top .. 1 bottom of the ball -> lit from above
        _CACHE["foliage"] = (val - val.mean(), hv[z])
    return _CACHE["foliage"]


def _tri(V, u):
    """periodic trilinear lookup, u in voxel units (M, 3)"""
    N = V.shape[0]
    f = np.floor(u)
    t = (u - f).astype(np.float32)
    i = f.astype(np.int64) % N
    j = (i + 1) % N
    out = 0
    for dx in (0, 1):
        ix = j[:, 0] if dx else i[:, 0]
        wx = t[:, 0] if dx else 1 - t[:, 0]
        for dy in (0, 1):
            iy = j[:, 1] if dy else i[:, 1]
            wy = t[:, 1] if dy else 1 - t[:, 1]
            for dz in (0, 1):
                iz = j[:, 2] if dz else i[:, 2]
                wz = t[:, 2] if dz else 1 - t[:, 2]
                out = out + V[ix, iy, iz] * (wx * wy * wz)
    return out


_ROT = None


def _rot():
    global _ROT
    if _ROT is None:   # a fixed irrational rotation so the fine octave lookup doesn't align with the coarse one
        a, b = .61, 1.13
        Ry = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
        Rx = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
        _ROT = (Ry @ Rx).astype(np.float32)
    return _ROT


def solid_field(kind, q, seed=0):
    """zero-mean unit-ish field on model-local points q: two lookups of the 64^3 tile (band 1..24 cycles) 5.3x apart
    in scale and irrationally rotated give ~7 octaves (1/period .. 127/period cycles per unit) without a visible
    repeat lattice; the fine lookup fades out where it would alias (finer than the pixel footprint)"""
    m = SOLID.get(kind, SOLID[None])
    V, C = _solid(kind)
    off = (np.array([.37, .71, .13]) * (seed % 17 + 1) * 64).astype(np.float32)
    u = q.astype(np.float32) * (64.0 / m["period"]) + off
    a = _tri(V, u)
    # scale invariance: for slope 2 the 16x finer copy has the same amplitude; other slopes tilt it
    w2 = 5.3 ** (-(m["slope"] - 2) / 2) * .85
    # rule: fade the fine lookup when its top frequency passes the pixel Nyquist rate (anti-aliasing)
    fine_cyc = 127.0 / m["period"]          # cycles per model unit at the top of the fine lookup
    nyq = .5 / max(FP, 1e-6)
    w2 *= float(np.clip(nyq / fine_cyc * 2, 0, 1)) ** .5
    b = _tri(V, (u @ _rot()) * 5.3 + off * 3)
    x = (a + w2 * b) / math.sqrt(1 + w2 * w2)
    c = _tri(C, u * .5 + off * 2)
    return x, c


def surface(kind, q, base, seed, legacy):
    """texture() hook: albedo = base * exp(amp * field) with a correlated hue shift; lognormal reflectance
    variation (reflectances multiply, so their log is what is Gaussian-like / heavy-tailed in real materials)."""
    if kind == "leaves":
        val, hv = _foliage()
        off = (seed % 13) * 7.3
        u = q * (64 / .3) + off                  # ~4.7 mm voxels on a 1-unit model; trilinear = antialiased leaf edges
        v = _tri(val, u)
        h = _tri(hv, u)
        # leaves: strong per-cluster brightness spread, slight yellow/blue-green hue spread per cluster
        lg = .38 * v[:, None] + .06 * h[:, None] * np.array([.6, .2, -.9])
        x, _ = solid_field("leaves", q, seed)
        lg = lg + .08 * x[:, None]
        return base * np.exp(lg - .05) * np.array([1, 1.04, .9])
    m = SOLID.get(kind, SOLID[None])
    b = base if kind in REPLACE else legacy(kind, q, base, seed)
    x, c = solid_field(kind, q, seed)
    lg = m["amp"] * x[:, None] + c[:, None] * np.asarray(m["chroma"], np.float32)[None, :]
    return b * np.exp(lg - .5 * m["amp"] ** 2)


# ---------------------------------------------------------------------------------------------------------------
# ground plane: 2D tiles with mip levels
# ---------------------------------------------------------------------------------------------------------------
def _mips(T, levels=6):
    from scipy.ndimage import gaussian_filter
    out = [T.astype(np.float32)]
    for k in range(1, levels):
        s = 2.0 ** (k - 1)
        if T.ndim == 3:
            out.append(gaussian_filter(T, (s, s, 0), mode="wrap").astype(np.float32))
        else:
            out.append(gaussian_filter(T, s, mode="wrap").astype(np.float32))
    return out


def _bil(T, u):
    N = T.shape[0]
    f = np.floor(u)
    t = (u - f).astype(np.float32)
    i = f.astype(np.int64) % N
    j = (i + 1) % N
    if T.ndim == 3:
        t = t[:, :, None]
        return (T[i[:, 0], i[:, 1]] * (1 - t[:, 0]) * (1 - t[:, 1]) + T[j[:, 0], i[:, 1]] * t[:, 0] * (1 - t[:, 1]) +
                T[i[:, 0], j[:, 1]] * (1 - t[:, 0]) * t[:, 1] + T[j[:, 0], j[:, 1]] * t[:, 0] * t[:, 1])
    return (T[i[:, 0], i[:, 1]] * (1 - t[:, 0]) * (1 - t[:, 1]) + T[j[:, 0], i[:, 1]] * t[:, 0] * (1 - t[:, 1]) +
            T[i[:, 0], j[:, 1]] * (1 - t[:, 0]) * t[:, 1] + T[j[:, 0], j[:, 1]] * t[:, 0] * t[:, 1])


def _mip_lookup(M, u, foot):
    """u in tile pixels (rows, cols); foot = pixel footprint in tile pixels -> blend two blur levels"""
    lv = np.clip(np.log2(np.maximum(foot, 1e-3)) + 1, 0, len(M) - 1.001)
    l0 = np.floor(lv).astype(int)
    fr = (lv - l0).astype(np.float32)
    out = None
    for L in np.unique(l0):
        s = l0 == L
        a = _bil(M[L], u[s])
        b = _bil(M[L + 1], u[s])
        w = fr[s] if a.ndim == 1 else fr[s][:, None]
        v = a * (1 - w) + b * w
        if out is None:
            out = np.zeros((len(u),) + v.shape[1:], np.float32)
        out[s] = v
    return out


def _grass_tile(dry=False):
    """dead-leaves grass: upright tapered blades (r^-3 sizes), each its own brightness and hue, dark at the base
    (shadowed by the blades in front), bright at the tip; log-albedo + hue as two channels"""
    key = ("grass", dry)
    if key not in _CACHE:
        N = 256
        z, rel, rad, n = dead_leaves(N, 2, rmin=1.0, rmax=7.0, shape="blade", aspect=6.0, cover=5.0, seed=11 + dry, maxn=120000)
        rng = np.random.default_rng(12 + dry)
        lv = rng.standard_normal(n + 1).astype(np.float32)
        hv = rng.standard_normal(n + 1).astype(np.float32)
        lg = .30 * lv[z] + .35 * (-rel)           # rel = -1 at the tip, +1 at the base
        lg = lg - lg.mean()
        T = np.stack([lg, hv[z] * .5], -1)
        _CACHE[key] = _mips(T)
    return _CACHE[key]


def _ps_tile(name, **kw):
    key = ("ps2", name)
    if key not in _CACHE:
        _CACHE[key] = _mips(synth(256, 2, seed=zlib.crc32(name.encode()) % 991, **kw))
    return _CACHE[key]


def _gravel_tile():
    """aggregate: dead-leaves stones (r^-3, small), each pebble its own tone, shaded like a dome lit from above,
    dark gaps of binder between them"""
    if "gravel" not in _CACHE:
        N = 256
        z, rel, rad, n = dead_leaves(N, 2, rmin=1.0, rmax=6.0, cover=1.6, seed=21, maxn=80000)
        rng = np.random.default_rng(22)
        lv = rng.standard_normal(n + 1).astype(np.float32)
        lg = .35 * lv[z] - .3 * rad ** 3 - .15 * rel
        lg[z == 0] = -.6
        _CACHE["gravel"] = _mips(lg - lg.mean())
    return _CACHE["gravel"]


def ground(place, q, alb, D, t, f, upm, cam, wallm, ids, studio, seed):
    """ground-plane hook (shade()): per place, the ground albedo gets natural-statistics detail.
    q = world points, D = view rays, t = ray distance, f = focal length in pixels, upm = world units per metre."""
    upm = max(upm, 1e-3)
    foot_w = t / f / upm                       # metres per pixel on a surface facing the camera
    out = alb.copy()
    floor = ~wallm & (ids != -3)
    so = (seed % 7) * 37.0
    if place in ("field", "park", "farm", "mountains", "savanna", "forest") and floor.any():
        # rule: grass = dead leaves of upright blades in a log-depth ground coordinate: (x, cam*ln z) keeps blades
        # vertical with the right perspective size, and makes the pixel footprint isotropic (= depth / f)
        # No single ground coordinate keeps blades both vertical and at their perspective size, so depth is cut into
        # octave bands; in band k the across coordinate is X * Zk / Z (screen-vertical blades, size right within
        # +-41%) and neighbouring bands cross-fade (variance-preserving blend of two independent dead-leaves fields).
        qq = q[floor]
        Z = np.maximum(qq[:, 2], 1e-3)
        s = cam * np.log(Z)
        px = 1.0 / .004                        # tile pixels per metre (4 mm per tile pixel)
        fo = foot_w[floor] * px
        lz = np.log2(Z / upm) + 8.0
        k0 = np.floor(lz)
        w = (lz - k0).astype(np.float32)
        M = _grass_tile(place == "savanna")
        T = 0
        for kk, wk in ((k0, 1 - w), (k0 + 1, w)):
            Zk = upm * 2.0 ** (kk - 8.0)
            u = np.stack([-s / upm * px + so + kk * 71.3, qq[:, 0] * Zk / Z / upm * px + so + kk * 37.9], -1)
            T = T + _mip_lookup(M, u, fo) * wk[:, None]
        T = T / np.sqrt((1 - w) ** 2 + w ** 2)[:, None]
        lg = T[:, 0:1] * np.array([1.0, 1.0, 1.0]) + T[:, 1:2] * np.array([.10, .02, -.12])
        # far away the blades merge: the (blurred) mean stays, the contrast goes (no shimmering)
        out[floor] = alb[floor] * np.exp(lg * 1.2 - .08)
    elif place in ("beach", "desert") and floor.any():
        # rule: sand = wind ripples (strongly anisotropic, steep spectrum) + grain (white-ish, sparkly marginal)
        qq = q[floor]
        px = 1.0 / .01
        u = np.stack([qq[:, 2] / upm * px + so, qq[:, 0] / upm * px + so], -1)
        fo = foot_w[floor] * px * np.clip(t[floor] / np.maximum(cam, 1e-3), 1, 30) ** .5
        rip = _mip_lookup(_ps_tile("ripples", slope=2.6, aniso=(1, 6), band=(2, 40), skew=-.6, kurt=.0, couple=.5), u, fo)
        grn = _mip_lookup(_ps_tile("sandgrain", slope=1.2, aniso=(1, 1), band=(16, 128), skew=.9, kurt=2.0), u * 2, fo * 2)
        lg = .16 * rip + .10 * grn
        out[floor] = alb[floor] * np.exp(lg[:, None])
    elif place == "snow" and floor.any():
        qq = q[floor]
        px = 1.0 / .02
        u = np.stack([qq[:, 2] / upm * px + so, qq[:, 0] / upm * px + so], -1)
        fo = foot_w[floor] * px * 3
        a = _mip_lookup(_ps_tile("snow", slope=2.8, aniso=(1, 1.5), band=(1, 64), skew=-.3, kurt=.5, couple=.3), u, fo)
        out[floor] = alb[floor] * np.exp(.045 * a[:, None])
    elif place == "street" and floor.any():
        # rule: asphalt = dead-leaves aggregate (stones in binder) + 1/f stains; pavement slabs get 1/f mottling
        qq = q[floor]
        px = 1.0 / .006
        u = np.stack([qq[:, 2] / upm * px + so, qq[:, 0] / upm * px + so], -1)
        fo = foot_w[floor] * px * np.clip(t[floor] / np.maximum(cam, 1e-3), 1, 30) ** .5
        gv = _mip_lookup(_gravel_tile(), u, fo)
        st = _mip_lookup(_ps_tile("stains", slope=2.3, aniso=(1, 1), band=(1, 32), skew=-.8, kurt=1.0, couple=.6), u / 16, fo / 16)
        lum = alb[floor].mean(-1)
        dark = lum < .12                       # asphalt (pavement and kerbs are brighter)
        lg = np.where(dark, .30 * gv + .14 * st, .06 * gv + .10 * st)
        out[floor] = alb[floor] * np.exp(lg[:, None])
    elif studio and floor.any():
        # tabletop / floorboards: fine wood fibre along x + 1/f stains
        qq = q[floor]
        px = 1.0 / .003
        u = np.stack([qq[:, 2] / upm * px + so, qq[:, 0] / upm * px + so], -1)
        fo = foot_w[floor] * px * np.clip(t[floor] / np.maximum(cam, 1e-3), 1, 30) ** .5
        fib = _mip_lookup(_ps_tile("fibre", slope=1.7, aniso=(1, 14), band=(2, 96), skew=-.6, kurt=.5, couple=.6), u, fo)
        st = _mip_lookup(_ps_tile("stains", slope=2.3, aniso=(1, 1), band=(1, 32), skew=-.8, kurt=1.0, couple=.6), u / 20, fo / 20)
        out[floor] = alb[floor] * np.exp((.18 * fib + .08 * st)[:, None])
    if wallm.any():
        # walls: faint plaster at 1/f^2.4 (painted walls are almost flat, but never perfectly)
        qw = q[wallm]
        px = 1.0 / .01
        u = np.stack([qw[:, 1] / upm * px + so, qw[:, 0] / upm * px + so], -1)
        a = _mip_lookup(_ps_tile("plaster", slope=2.4, aniso=(1, 1), band=(1, 64), skew=-.3, kurt=.5, couple=.3), u, foot_w[wallm] * px)
        out[wallm] = alb[wallm] * np.exp(.08 * a[:, None])
    fac = ids == -3
    if fac.any():
        # facades: vertical grime streaks (dark-skewed) at 1/f^2
        qf = q[fac]
        px = 1.0 / .03
        u = np.stack([qf[:, 1] / upm * px + so, qf[:, 0] / upm * px + so], -1)
        a = _mip_lookup(_ps_tile("grime", slope=2.0, aniso=(5, 1), band=(1, 64), skew=-1.2, kurt=1.5, couple=.6), u, foot_w[fac] * px)
        out[fac] = alb[fac] * np.exp(.10 * a[:, None])
    return out


def _treeline_tile():
    """distant forest: dead leaves of round crowns (r^-3), each crown lit on top and dark below"""
    if "treeline" not in _CACHE:
        z, rel, rad, n = dead_leaves(256, 2, rmin=1.0, rmax=10.0, cover=3.0, seed=31, maxn=80000)
        rng = np.random.default_rng(32)
        lv = rng.standard_normal(n + 1).astype(np.float32)
        hv = rng.standard_normal(n + 1).astype(np.float32)
        lg = .35 * lv[z] - .30 * rel - .2 * rad ** 2   # rel = -1 at a crown's top (lit) .. +1 at its bottom
        T = np.stack([lg - lg.mean(), hv[z]], -1)
        _CACHE["treeline"] = _mips(T)
    return _CACHE["treeline"]


def band(kind, az, up, seed):
    """landscape-band hook: multiplicative colour factor (M, 3) for far bands (screen-ish coordinates)"""
    u = np.stack([-up * RES * 1.1 + (seed % 5) * 31, az * RES * 1.1], -1)
    fo = np.ones(len(az), np.float32)
    if kind == "trees":
        T = _mip_lookup(_treeline_tile(), u, fo)
        return np.exp(T[:, 0:1] * .9 + T[:, 1:2] * np.array([.06, .02, -.08]))
    if kind == "hills":
        T = _mip_lookup(_treeline_tile(), u * .5, fo * .5)
        a = _mip_lookup(_ps_tile("hills", slope=2.0, aniso=(1, 3), band=(1, 64), skew=-.5, kurt=.5, couple=.5), u * .5, fo)
        return np.exp(T[:, 0:1] * .35 + .10 * a[:, None])
    if kind == "rock":
        a = _mip_lookup(_ps_tile("gullies", slope=2.0, aniso=(4, 1), band=(1, 64), skew=-.8, kurt=1.0, couple=.6), u * .7, fo)
        return np.exp(.14 * a[:, None])
    if kind == "city":
        a = _mip_lookup(_ps_tile("grime", slope=2.0, aniso=(5, 1), band=(1, 64), skew=-1.2, kurt=1.5, couple=.6), u, fo)
        return np.exp(.08 * a[:, None])
    return 1.0


# ---------------------------------------------------------------------------------------------------------------
# camera
# ---------------------------------------------------------------------------------------------------------------
# sensor spectral cross-talk (rows: sensor R, G, B responses to scene linear sRGB); the camera's colour matrix is its
# inverse, which re-saturates colour but also amplifies (and colours) the noise, like a real raw pipeline
M_SENSOR = np.array([[.78, .19, .03], [.10, .78, .12], [.03, .22, .75]])
WB_RAW = np.array([.52, 1.0, .70])   # raw channel sensitivities under daylight (green has two photosites and most QE)

_MALVAR = None


def _malvar():
    global _MALVAR
    if _MALVAR is None:
        G_at_RB = np.array([[0, 0, -1, 0, 0], [0, 0, 2, 0, 0], [-1, 2, 4, 2, -1], [0, 0, 2, 0, 0], [0, 0, -1, 0, 0]]) / 8.0
        RB_at_G_row = np.array([[0, 0, .5, 0, 0], [0, -1, 0, -1, 0], [-1, 4, 5, 4, -1], [0, -1, 0, -1, 0], [0, 0, .5, 0, 0]]) / 8.0
        RB_at_G_col = RB_at_G_row.T
        RB_at_BR = np.array([[0, 0, -1.5, 0, 0], [0, 2, 0, 2, 0], [-1.5, 0, 6, 0, -1.5], [0, 2, 0, 2, 0], [0, 0, -1.5, 0, 0]]) / 8.0
        _MALVAR = (G_at_RB, RB_at_G_row, RB_at_G_col, RB_at_BR)
    return _MALVAR


def demosaic(m):
    """Malvar-He-Cutler (2004) gradient-corrected bilinear demosaic of an RGGB mosaic (H, W) -> (H, W, 3)"""
    from scipy.ndimage import convolve
    H, W = m.shape
    G_at_RB, RB_row, RB_col, RB_BR = _malvar()
    yy, xx = np.indices((H, W))
    r = (yy % 2 == 0) & (xx % 2 == 0)
    b = (yy % 2 == 1) & (xx % 2 == 1)
    g_rrow = (yy % 2 == 0) & (xx % 2 == 1)     # green in a red row
    g_brow = (yy % 2 == 1) & (xx % 2 == 0)     # green in a blue row
    c_g = convolve(m, G_at_RB, mode="mirror")
    c_row = convolve(m, RB_row, mode="mirror")
    c_col = convolve(m, RB_col, mode="mirror")
    c_br = convolve(m, RB_BR, mode="mirror")
    R = np.where(r, m, np.where(g_rrow, c_row, np.where(g_brow, c_col, c_br)))
    G = np.where(r | b, c_g, m)
    B = np.where(b, m, np.where(g_brow, c_row, np.where(g_rrow, c_col, c_br)))
    return np.stack([R, G, B], -1)


def camera_linear(col, idm, tm, cmp_, n, tod, place, seed, trace, kx=None):
    """Physical camera on the linear render (n*n, 3): lens geometry + MTF + vignetting, then the sensor (mosaic,
    shot + read noise, ADC), demosaic, colour matrix, auto white balance. Object-id / depth / colour-part maps are
    warped with the same lens so later stages (colour check, painting) stay aligned."""
    from scipy.ndimage import map_coordinates, gaussian_filter
    kx = kx or {}
    rng = np.random.default_rng(seed * 9973 + 17)
    img = col.reshape(n, n, 3).astype(np.float64)
    c = (n - 1) / 2.0
    yy, xx = np.indices((n, n)).astype(np.float64)
    dx, dy = (xx - c) / c, (yy - c) / c
    r2 = (dx * dx + dy * dy) / 2.0            # 1 at the corners
    # rule: slight barrel distortion (k1 = 2.5%, corners pinned) + lateral chromatic aberration (R/B scale +-0.07%)
    k1 = float(kx.get("dist", .025))
    sc = (1 + k1 * r2) / (1 + k1)
    out = np.empty_like(img)
    for ch, ca in ((0, 1.0007), (1, 1.0), (2, .9993)):
        sy, sx = c + (yy - c) * sc * ca, c + (xx - c) * sc * ca
        out[..., ch] = map_coordinates(img[..., ch], [sy, sx], order=1, mode="nearest")
    sy, sx = np.clip(np.round(c + (yy - c) * sc), 0, n - 1).astype(int), np.clip(np.round(c + (xx - c) * sc), 0, n - 1).astype(int)
    idm = idm.reshape(n, n)[sy, sx].reshape(-1)
    tm = tm.reshape(n, n)[sy, sx].reshape(-1)
    cmp_ = cmp_.reshape(n, n)[sy, sx].reshape(-1)
    # rule: lens MTF ~ a sharp core plus a faint wide skirt (aberrations / veiling glare): not a plain blur
    core = gaussian_filter(out, (.35, .35, 0))
    skirt = gaussian_filter(out, (3.0, 3.0, 0))
    out = core * .97 + skirt * .03
    # rule: natural vignetting, half of cos^4 of the field angle (pinhole f = n pixels), as a real lens partly corrects it
    cos2 = 1.0 / (1.0 + (dx * dx + dy * dy) * (c / n) ** 2)
    out *= (1 - .5 * (1 - cos2 ** 2))[..., None]
    # ---- sensor ----
    iso = {"night": 1600, "sunset": 400}.get(tod, 100)
    if place in ("studio", "table", "room", "kitchen", "bedroom", "bathroom", "office") and tod != "night":
        iso = 400   # indoor light: the camera raises the gain
    iso = float(kx.get("iso", iso))
    # one output pixel stands for a ~10x10 block of photosites of a real sensor (a 512 px image is a downsampled
    # photo), so its full well and read noise are those of the block: 300k e- and ~12 e- at ISO 100
    # The sensor is simulated at 2x the output resolution (4 photosites per output pixel, then binned 2x2), with
    # its optical low-pass filter (birefringent plate, ~1 photosite): at 1x the demosaic leaves zipper / false-colour
    # artefacts on every sharp CG edge, which a downsampled real photo never shows.
    from scipy.ndimage import zoom, convolve1d
    fullwell, read_e, headroom = 300000.0 / 4, 12.0 / 2, 4.0   # per photosite; electrons at raw value `headroom`
    epu = fullwell / headroom * 100.0 / iso            # electrons per linear unit
    out = zoom(out, (2, 2, 1), order=1, mode="nearest")
    k = np.array([.25, .5, .25])
    out = convolve1d(convolve1d(out, k, 0, mode="nearest"), k, 1, mode="nearest")
    raw = (out @ M_SENSOR.T) * WB_RAW
    yy2, xx2 = np.indices(raw.shape[:2])
    chan = np.where((yy2 % 2 == 0) & (xx2 % 2 == 0), 0, np.where((yy2 % 2 == 1) & (xx2 % 2 == 1), 2, 1))
    m = np.take_along_axis(raw, chan[..., None], -1)[..., 0]
    e = np.clip(m, 0, None) * epu
    e = e + np.sqrt(e) * rng.standard_normal(e.shape) + read_e * rng.standard_normal(e.shape)   # shot + read noise
    lsb = fullwell / 4096.0 * 100.0 / iso                                                       # 12-bit ADC
    m = np.clip(np.round(e / lsb) * lsb / epu, 0, headroom)                                   # raw clip
    rgb = demosaic(m) / WB_RAW
    rgb = rgb.reshape(n, 2, n, 2, 3).mean((1, 3))      # bin 2x2 photosites -> output pixel
    rgb = rgb @ np.linalg.inv(M_SENSOR).T
    # rule: highlights that clipped in any raw channel go to white, not to a hue shift (camera highlight recovery)
    clipped = (rgb.max(-1, keepdims=True) - headroom * .8) / (headroom * .2)
    w = np.clip(clipped, 0, 1)
    rgb = rgb * (1 - w) + rgb.max(-1, keepdims=True) * w
    # rule: partial grey-world auto white balance (cameras pull the average colour toward neutral); only by day,
    # golden hour and night keep their cast
    if tod == "day":
        mean = np.clip(rgb, 0, 2).reshape(-1, 3).mean(0)
        g = np.clip((mean.mean() / np.maximum(mean, 1e-6)) ** float(kx.get("awb", .15)), .97, 1.03)
        rgb = rgb * g
    trace.append("3d: natural camera ISO %d, barrel %.1f%%, Bayer + Malvar demosaic" % (iso, 100 * k1))
    return rgb.reshape(-1, 3).astype(np.float32), idm, tm, cmp_


def spectral_sharpen(out, n, gmax=1.5, kx=None):
    """In-camera sharpening sized by the measured spectral deficit: the luminance spectrum of the image is compared
    with the 1/f^2 line extrapolated from its own low frequencies (2/N .. .02 c/px); between .02 and .4 c/px each
    radial frequency gets amplitude gain sqrt(reference / actual), capped at `gmax`, tapered at both ends.
    Returns (image, mean log10 deficit before)."""
    kx = kx or {}
    gmax = float(kx.get("sharp", gmax))
    x = np.clip(out, 0, 1).reshape(n, n, 3)
    Y = x @ np.array([.299, .587, .114])
    f, p, _ = spectrum(Y)
    lo = (f >= 2.0 / n) & (f <= max(.02, 4.0 / n))
    if not lo.any() or not ((f > .03) & (f < .3)).any():
        # night wave fix: below ~100 px the low band was empty -> mean of nothing = NaN -> an all-black frame
        return np.clip(out, 0, 1).reshape(-1, 3), 0.0
    # anchor a slope -2 line at the low band (least squares in log-log with fixed slope)
    b = np.mean(np.log(p[lo]) + 2 * np.log(f[lo]))
    ref = np.exp(b - 2 * np.log(f))
    g = np.sqrt(np.maximum(ref / np.maximum(p, 1e-12), 1.0))
    from scipy.ndimage import uniform_filter1d
    g = np.exp(uniform_filter1d(np.log(g), 9, mode="nearest"))
    taper = np.clip((f - .015) / .02, 0, 1) * np.clip((.45 - f) / .1, 0, 1)
    g = 1 + (np.minimum(g, gmax) - 1) * taper
    deficit = float(np.mean(np.log10(np.maximum(ref / p, 1e-9))[(f > .03) & (f < .3)]))
    # apply the radial gain with reflect padding (no wrap-around seams)
    pad = n // 4
    Yp = np.pad(Y, pad, mode="reflect")
    M = Yp.shape[0]
    fy = np.fft.fftfreq(M)[:, None]
    fx = np.fft.fftfreq(M)[None, :]
    fr = np.sqrt(fx * fx + fy * fy)
    G = np.interp(fr, f, g, left=1.0, right=1.0)
    Y2 = np.real(np.fft.ifft2(np.fft.fft2(Yp) * G))[pad:pad + n, pad:pad + n]
    d = (Y2 - Y)[..., None]
    # rule: sharpening overshoot is soft-limited (camera JPEG engines clamp halos)
    d = .05 * np.tanh(d / .05)
    return np.clip(x + d, 0, 1).reshape(-1, 3), deficit


def jpeg(out, n, quality=88):
    """JPEG-like quantisation of the display image (n*n, 3, 0..1): YCbCr, 4:2:0 chroma, 8x8 DCT with the standard
    tables scaled to `quality`. Leaves the faint block/ringing signature real photos carry."""
    from scipy.fft import dctn, idctn
    QL = np.array([[16, 11, 10, 16, 24, 40, 51, 61], [12, 12, 14, 19, 26, 58, 60, 55], [14, 13, 16, 24, 40, 57, 69, 56],
                   [14, 17, 22, 29, 51, 87, 80, 62], [18, 22, 37, 56, 68, 109, 103, 77], [24, 35, 55, 64, 81, 104, 113, 92],
                   [49, 64, 78, 87, 103, 121, 120, 101], [72, 92, 95, 98, 112, 100, 103, 99]], float)
    QC = np.full((8, 8), 99.0)
    QC[:4, :4] = [[17, 18, 24, 47], [18, 21, 26, 66], [24, 26, 56, 99], [47, 66, 99, 99]]
    s = (5000 / quality if quality < 50 else 200 - 2 * quality) / 100.0
    QL, QC = np.clip(np.floor(QL * s + .5), 1, 255), np.clip(np.floor(QC * s + .5), 1, 255)
    x = np.clip(out, 0, 1).reshape(n, n, 3) * 255
    Y = x @ np.array([.299, .587, .114])
    Cb = 128 + x @ np.array([-.168736, -.331264, .5])
    Cr = 128 + x @ np.array([.5, -.418688, -.081312])

    def q(ch, Q):
        h, w = ch.shape
        H8, W8 = (h + 7) // 8 * 8, (w + 7) // 8 * 8
        p = np.pad(ch - 128, ((0, H8 - h), (0, W8 - w)), mode="edge")
        b = p.reshape(H8 // 8, 8, W8 // 8, 8).transpose(0, 2, 1, 3)
        d = dctn(b, axes=(2, 3), norm="ortho")
        d = np.round(d / Q) * Q
        r = idctn(d, axes=(2, 3), norm="ortho").transpose(0, 2, 1, 3).reshape(H8, W8)
        return r[:h, :w] + 128

    def sub(ch):   # 4:2:0
        h, w = ch.shape
        return ch[:h // 2 * 2, :w // 2 * 2].reshape(h // 2, 2, w // 2, 2).mean((1, 3))

    def up(ch, h, w):
        from scipy.ndimage import zoom
        return zoom(ch, (h / ch.shape[0], w / ch.shape[1]), order=1)[:h, :w]

    Y2 = q(Y, QL)
    Cb2 = up(q(sub(Cb), QC), n, n)
    Cr2 = up(q(sub(Cr), QC), n, n)
    R = Y2 + 1.402 * (Cr2 - 128)
    G = Y2 - .344136 * (Cb2 - 128) - .714136 * (Cr2 - 128)
    B = Y2 + 1.772 * (Cb2 - 128)
    return (np.clip(np.stack([R, G, B], -1), 0, 255) / 255.0).reshape(-1, 3)


PHOTO_STYLES = (None, "", "smooth", "photo", "realistic")


def wanted(scene, kx):
    """photographic prompts only: unstyled 3D renders (and 'realistic' / 'photo'); never painted or pixel styles"""
    return kx.get("nat", "1") == "1" and scene.get("style") in PHOTO_STYLES
