"""Line and shape media (wave 15 ink lane). Each renderer paints a finished picture from the G-buffer.

  ink       pen and ink: weighted contour lines + form-following hatching / cross-hatching on paper
  lineart   line drawing: contours only, a few spotted solid blacks in the darkest shapes
"""
import numpy as np
from scipy import ndimage
from .common import paper, noise, smoothstep
from .lines import ink_lines, field_lines
from .hatch import hatch, darkness, ground_marks, _mat_mask

INK = np.array([28, 24, 30], np.float32)


def _lay(base, cov, col, opacity=1.0):
    a = np.clip(cov, 0, 1)[..., None] * opacity
    return base * (1 - a) + np.asarray(col, np.float32) * a


def spot_blacks(gb, Dt, thr=.9, min_frac=.0004):
    """spotted blacks (comic and pen inkers): a whole region whose local colour is near black is filled solid - a shape
    decision per region, never per pixel (clean edges, no speckle)"""
    K = gb["part"]
    S = K.shape[0]
    labs, inv = np.unique(K, return_inverse=True)
    inv = inv.reshape(K.shape)
    m = np.asarray(ndimage.mean(Dt, inv, np.arange(len(labs))), np.float32)
    n = np.bincount(inv.ravel(), minlength=len(labs))
    isobj = np.asarray(ndimage.maximum((gb["obj"] > 0).astype(np.int8), inv, np.arange(len(labs)))) > 0
    night = (gb.get("scene") or {}).get("time") == "night"
    sel = (m > thr) & (n > min_frac * S * S) & (isobj | night)   # backdrop shapes only at night (a dark sky / skyline)
    out = sel[inv]
    # specks inside a black shape (texture flecks the backdrop split off as their own tiny regions) are filled: a
    # spotted black is one solid shape; real small lights (stars, lit windows) are bright and stay open
    filled = ndimage.binary_closing(out, iterations=max(1, int(2 * S / 512)))
    star = gb["sky0"] if "sky0" in gb else gb["sky"]
    holes = filled & ~out & ~(star & (gb["tone"] > .75) & night)
    out = (out | holes).astype(np.float32)
    return ndimage.gaussian_filter(out, .5 * S / 512)


def texture_marks(gb, k=None, amount=1.0):
    """material texture an illustrator draws (wood grain, brick / stone courses, bark, foliage clumps), from the pixel
    finish's own material marks (gbuf G.marks): a mark darker than its surround becomes a thin ink stroke"""
    m = gb.get("marks")
    if m is None or not m.any() or (k or {}).get("ink_marks", "1") == "0":
        return np.zeros(gb["obj"].shape, np.float32)
    S = m.shape[0]
    c = smoothstep(.015, .05, -ndimage.gaussian_filter(m, .5 * S / 512)) * amount
    return (c * ~gb["sky"]).astype(np.float32)


def veil_darkness(gb, D, spot=False):
    """wave 16 plan lane, illustration.md rules 2 + 3 (Gurney's veil): each step of distance halves a dark - far scenery
    is never a solid black slab; the subject plane and everything nearer keep their darks"""
    G = gb.get("G")
    if G is None:
        return D
    dep = np.asarray(G["depth"], np.float32)
    from ..plan import _subject_depth
    d0 = _subject_depth(G)
    # the sky is not a distant dark object: at night it IS the dominant dark tone (rule 1) - never veiled
    dd = np.clip((dep - d0) / max(1 - d0, .2), 0, 1) * (gb["obj"] == 0) * ~gb["sky"]   # refined sky only: mountains drawn in the sky layer are still veiled
    # a pure landscape (nothing in front: the peaks ARE the subject) is veiled only lightly
    # (solid spotted blacks always get the full veil: a hard black on distant mountains is the named error, rule 4)
    k = 1.1   # (r3 tried .45 for pure landscapes: critic8 18:23 saw the black wedge mountains come back)
    return (D * np.exp(-k * dd)).astype(np.float32)


def render_ink(gb, seed=0, knobs=None):
    k = knobs or {}
    S = gb["obj"].shape[0]
    pap, tooth = paper(S, S, seed)
    D = darkness(gb, seed=seed)
    Dt = darkness(gb, seed=seed, form_k=0)   # local colour only: what is black in the scene, not what is in shadow
    from ..gbuf import on16
    if on16("ink_veil"):
        D, Dt = veil_darkness(gb, D), veil_darkness(gb, Dt, spot=True)
    lines, _ = field_lines(gb, seed, weight=float(k.get("ink_w", 1.0)), hier=_md("md_pen"))
    hat = hatch(gb, D, seed, spacing=float(k.get("ink_sp", 4.2)))
    spot = spot_blacks(gb, Dt) * float(k.get("ink_spot", 1.0))
    if k.get("ink_ground", "1") != "0":
        hat = np.maximum(hat * np.where(_mat_mask(gb, ("grass", "sand", "soil", "road")), .35, 1.0), ground_marks(gb, D, seed))
    cov = np.maximum(np.maximum(lines, hat * .92), spot)
    cov = np.maximum(cov, texture_marks(gb, k, .85))
    # the pen skips a little on the paper's tooth
    cov = cov * (1 - .18 * (tooth > .8) * (cov < .6))
    return _lay(pap, cov, INK)


def render_lineart(gb, seed=0, knobs=None):
    k = knobs or {}
    S = gb["obj"].shape[0]
    pap, tooth = paper(S, S, seed, tone=(249, 247, 242))
    D = darkness(gb, seed=seed)
    lines, _ = field_lines(gb, seed, weight=float(k.get("ink_w", 1.15)))
    # a line drawing spots only the shapes that ARE black (local colour), as clean solid regions - never shadows
    spot = spot_blacks(gb, darkness(gb, seed=seed, form_k=0, vignette=1.0), thr=.93) * float(k.get("ink_spot", 1.0))
    cov = np.maximum(lines, spot)
    return _lay(pap, cov, INK)


# ------------------------------------------------------------------------------------------------ shared shape helpers
def regions(gb, min_frac=.00015):
    """region index map (inv), number of regions, and per-region: local colour (median of its lit half), is-object,
    pixel count. Tiny regions (specks) are given to their biggest neighbour so shapes stay designed, not noisy"""
    K = gb["part"]
    S = K.shape[0]
    labs, inv = np.unique(K, return_inverse=True)
    inv = inv.reshape(K.shape).astype(np.int32)
    n = len(labs)
    cnt = np.bincount(inv.ravel(), minlength=n)
    small = cnt < min_frac * S * S
    if small.any():
        # absorb specks: nearest big-region pixel
        big = ~small[inv]
        _, (iy, ix) = ndimage.distance_transform_edt(~big, return_indices=True)
        inv = inv[iy, ix]
    rgb, tone = gb["rgb"], gb["tone"]
    col = np.zeros((n, 3), np.float32)
    flat_inv = inv.ravel()
    order = np.argsort(flat_inv, kind="stable")
    bounds = np.searchsorted(flat_inv[order], np.arange(n + 1))
    R = rgb.reshape(-1, 3)[order]
    T = tone.ravel()[order]
    for i in range(n):
        a, b = bounds[i], bounds[i + 1]
        if b <= a:
            continue
        t = T[a:b]
        sel = t >= np.percentile(t, 45)       # the lit half carries the local colour
        col[i] = np.median(R[a:b][sel], 0)
    isobj = np.asarray(ndimage.maximum((gb["obj"] > 0).astype(np.int8), inv, np.arange(n))) > 0
    cnt = np.bincount(inv.ravel(), minlength=n)
    return inv, n, col, isobj, cnt


def soft_regions(inv, S, sigma, seed, wobble=0.0):
    """smooth the region map's boundaries (shape design: no stair steps, gentle curves): blurred one-hot argmax,
    optionally with a hand-cut wobble"""
    out = inv.copy()
    best = np.full(inv.shape, -1.0, np.float32)
    nz = noise(S, S, seed + 51, 22 * S / 512, 2) * wobble if wobble else 0
    for v in np.unique(inv):
        m = ndimage.gaussian_filter((inv == v).astype(np.float32), sigma) + nz
        w = m > best
        out[w] = v
        best[w] = m[w]
    return out


def _skin(gb):
    from ..gbuf import MAT
    mat = gb.get("mat")
    return (mat == MAT.get("skin", -1)) if mat is not None else np.zeros(gb["obj"].shape, bool)


def _rank(gb):
    from .hatch import _rank_by_object
    return _rank_by_object(np.clip(gb["light"], 0, 1), gb["obj"])


# ------------------------------------------------------------------------------------------------ ink + wash
def render_inkwash(gb, seed=0, knobs=None):
    """pen line + transparent washes (the illustrator's line-and-wash): a light local-colour wash per shape laid
    loosely (it drifts off the line and pools at its edge), a second cooler shadow wash on each form's shadow side,
    the sky as one graded wash fading to paper, highlights left as paper; the line drawn over it with sparse hatching
    only in the darkest shadows."""
    from .common import oklab, from_oklab
    k = knobs or {}
    S = gb["obj"].shape[0]
    sc = S / 512
    pap, tooth = paper(S, S, seed, tone=(247, 243, 233), tooth=1.4)
    inv, n, col, isobj, cnt = regions(gb)
    inv = soft_regions(inv, S, 1.6 * sc, seed, wobble=.18)   # the wash is laid by hand: not exactly on the line
    lab = oklab(col)
    # transparent wash: the region's value (flattened: one wash per shape), the hue of the local colour under it
    # (smoothed, so stripes and painted marks survive), lighter and a little less saturated (paper shows through)
    pl = oklab(ndimage.gaussian_filter(gb["rgb"], (2.5 * sc, 2.5 * sc, 0)))
    w1 = np.empty_like(pl)
    w1[..., 0] = np.clip(lab[inv][..., 0] * .5 + pl[..., 0] * .1 + .4 * .97, 0, 1)
    w1[..., 1:] = (pl[..., 1:] * .6 + lab[inv][..., 1:] * .4) * .82
    wash = from_oklab(w1)
    # pigment flow: uneven density, granulation in the darker washes, a pooled darker rim inside each shape
    flow = 1 + noise(S, S, seed + 61, 60 * sc, 3) * .22
    gran = 1 + (noise(S, S, seed + 62, 2.2 * sc, 1)) * .18
    edge = np.zeros((S, S), bool)
    for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        edge |= np.roll(inv, (dy, dx), (0, 1)) != inv
    ed = ndimage.distance_transform_edt(~edge)
    pool = np.exp(-ed / (1.6 * sc)) * .45
    dens = np.clip(flow * gran * (1 + pool), 0, 2)
    rank = _rank(gb)
    sky = gb["sky"]
    # sky: one graded wash, strongest at the top, gone before the horizon (ragged)
    hz = gb.get("horizon", S * .5)
    yy = np.arange(S, dtype=np.float32)[:, None] * np.ones((1, S), np.float32)
    grad = np.clip(1 - yy / max(hz * .95, 1) + noise(S, S, seed + 63, 90 * sc, 2) * .35, 0, 1)
    dens = np.where(sky, grad * (1 + noise(S, S, seed + 65, 120 * sc, 2) * .15), dens)   # one even sky wash
    # highlights: the brightest part of each form stays paper
    hi = (rank > .9) & (gb["obj"] > 0) & (gb["tone"] > .55)
    dens = np.where(hi, dens * .15, dens)
    a = np.clip(dens, 0, 1.6)[..., None] * float(k.get("wash", 1.0))
    out = pap * (1 - a * (1 - wash / 255.0))           # multiply: transparent pigment over paper
    # shadow wash: a second glaze on each object's shadow side (cool, darker) + cast shadows on the ground
    lab2 = lab.copy()
    lab2[:, 0] = lab[:, 0] * .72
    lab2[:, 2] -= .03   # cooler
    sh_col = from_oklab(lab2)[inv]
    shm = ((rank < .38) & (gb["obj"] > 0)).astype(np.float32)
    Dt = darkness(gb, seed=seed, form_k=0, vignette=.8)
    shm = np.maximum(shm, (gb["obj"] == 0) * smoothstep(.55, .8, Dt) * (~sky))
    shm = ndimage.gaussian_filter(shm, 1.8 * sc) + noise(S, S, seed + 64, 18 * sc, 2) * .25
    shm = smoothstep(.35, .6, shm) * flow
    out = out * (1 - (shm[..., None] * .6) * (1 - sh_col / 255.0))
    # the line: a little lighter than pure pen work, broken more in the light; hatching only in the darkest darks
    lines, _ = field_lines(gb, seed, weight=float(k.get("ink_w", .85)), lost=1.2)
    # clouds are washes, not drawn: their outlines go faint and broken (critic7: lumpy outlined blobs)
    sky0 = gb.get("sky0", gb["sky"])
    cloudish = sky0 & ~gb["sky"] & (gb["obj"] == 0)
    near_cl = ndimage.binary_dilation(cloudish, iterations=max(1, int(3 * sc)))
    lines = np.where(near_cl, lines * .35 * (noise(S, S, seed + 66, 6 * sc, 1) > 0), lines)
    D = darkness(gb, seed=seed)
    hat = hatch(gb, D, seed, layers=(.62, .8, .92), max_layers=2)
    cov = np.maximum(lines, hat * .7)
    return _lay(out, cov, (40, 34, 38))


# ------------------------------------------------------------------------------------------------ comic / manga
def render_comic(gb, seed=0, knobs=None):
    """colour comic: bold weighted ink line, flat local colours, one hard cel-shadow shape per form (colourist's
    'cut'), spotted blacks where the inker would fill (dark local colour in shadow), feathered hatching on the
    terminator, sky as two flat bands."""
    from .common import oklab, from_oklab
    k = knobs or {}
    S = gb["obj"].shape[0]
    sc = S / 512
    inv, n, col, isobj, cnt = regions(gb)
    inv = soft_regions(inv, S, 1.2 * sc, seed)
    lab = oklab(col)
    lab[:, 1:] *= 1.15                                   # comics print saturated
    lab[:, 0] = np.clip(lab[:, 0] * .9 + .08, 0, 1)
    base = from_oklab(lab)[inv]
    rank = _rank(gb)
    sky = gb["sky"]
    hz = gb.get("horizon", S * .5)
    yy = np.arange(S, dtype=np.float32)[:, None] * np.ones((1, S), np.float32)
    # the cel shadow: a hard designed shape on each object's shadow side (smoothed so it reads as one cut)
    # faces and hands take only a thin shadow cut (a half-dark face reads as a mask)
    shm = ((rank < np.where(_skin(gb), .14, .4)) & (gb["obj"] > 0)).astype(np.float32)
    shm = ndimage.gaussian_filter(shm, 2.0 * sc) > .5
    lab2 = lab.copy()
    lab2[:, 0] *= .7
    lab2[:, 1] *= 1.05
    lab2[:, 2] = lab2[:, 2] - .04
    shade = from_oklab(lab2)[inv]
    out = np.where(shm[..., None], shade, base)
    # sky: two flat bands
    if sky.any():
        top = np.median(gb["rgb"][sky & (yy < hz * .4)], 0) if (sky & (yy < hz * .4)).any() else np.median(gb["rgb"][sky], 0)
        bot = np.median(gb["rgb"][sky & (yy > hz * .6)], 0) if (sky & (yy > hz * .6)).any() else top
        band = (yy < hz * .5)[..., None]
        out = np.where(sky[..., None], np.where(band, top, bot), out)
    Dt = darkness(gb, seed=seed, form_k=0)
    spot = spot_blacks(gb, Dt, thr=.86)
    # inker's spotting: the darkest local colours go solid black in their shadow
    spot = np.maximum(spot, ((Dt > .72) & shm).astype(np.float32))
    if _md("md_comic"):
        spot = comic_spots(gb, Dt, shm, spot, k)
    lines, _ = field_lines(gb, seed, weight=float(k.get("ink_w", 1.45)), lost=.5, wobble=.4, pressure=.2)
    D = darkness(gb, seed=seed)
    feather = hatch(gb, D, seed, layers=(.7, .88, .95), max_layers=1, width=.7) * (gb["obj"] > 0)
    cov = np.maximum(np.maximum(lines, spot), feather * .85)
    out = _lay(out, cov, (18, 16, 22))
    return out + (noise(S, S, seed + 71, 1.5 * sc, 1) * 6)[..., None]


def render_manga(gb, seed=0, knobs=None):
    """black and white manga: clean bold line, screentone (a 45-degree dot screen whose dot size gives the tone) on
    mid values and shadows, spotted blacks for dark hair / clothes / night, white paper for light; sky as a screentone
    gradient at the top."""
    k = knobs or {}
    S = gb["obj"].shape[0]
    sc = S / 512
    pap = np.ones((S, S, 3), np.float32) * np.array([250, 249, 246], np.float32)
    Dt = darkness(gb, seed=seed, form_k=0)
    D = darkness(gb, seed=seed, vignette=.7)
    from ..gbuf import on16
    if on16("ink_veil"):   # wave 16 (rules 2-3): far scenery lighter screentone, never a spotted black slab
        D, Dt = veil_darkness(gb, D), veil_darkness(gb, Dt, spot=True)
    inv, n, col, isobj, cnt = regions(gb)
    # tone per region, quantised to the screentone sheets a mangaka owns (10%, 30%, 50%)
    m = np.nan_to_num(np.asarray(ndimage.mean(D, inv, np.arange(n)), np.float32))
    lev = np.select([m < .2, m < .45, m < .7], [0, .18, .36], .55)
    T = lev[inv]
    rank = _rank(gb)
    T = np.where((rank < .35) & (gb["obj"] > 0), np.minimum(.6, T + .2), T)   # shadow side: one sheet darker
    sky = gb["sky"]
    hz = gb.get("horizon", S * .5)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    T = np.where(sky, np.clip(.35 * (1 - yy / max(hz * .8, 1)), 0, .35), T)
    # dot screen at 45 degrees
    p = 5.0 * sc
    u = (xx + yy) / (p * 1.4142)
    v = (xx - yy) / (p * 1.4142)
    du = (u - np.round(u)) * p
    dv = (v - np.round(v)) * p
    dist = np.sqrt(du * du + dv * dv)
    r = np.sqrt(np.clip(T, 0, 1) / np.pi) * p * 1.05
    tone = np.clip(r - dist + .5, 0, 1) * (T > .02)
    spot = np.maximum(spot_blacks(gb, Dt, thr=.8), ((Dt > .78) & (gb["obj"] > 0)).astype(np.float32))
    lines, _ = field_lines(gb, seed, weight=float(k.get("ink_w", 1.3)), lost=.6, wobble=.3, pressure=.15)
    cov = np.maximum(np.maximum(lines, spot), tone)
    return _lay(pap, cov, (14, 12, 16))


# ------------------------------------------------------------------------------------------------ flat / vector
def _kmeans(X, k, iters=12, seed=0):
    rng = np.random.default_rng(seed)
    C = X[rng.choice(len(X), size=min(k, len(X)), replace=False)]
    for _ in range(iters):
        d = ((X[:, None, :] - C[None]) ** 2).sum(-1)
        a = d.argmin(1)
        for j in range(len(C)):
            if (a == j).any():
                C[j] = X[a == j].mean(0)
    return C, a


def harmonize(lab, w, seed=0, n_hues=3, pull=.45):
    """a limited, harmonious palette: the colours are pulled toward a few anchor hues (the dominant hue, an analogous
    neighbour and its complement), chroma evened out, lightness kept (values carry the read)"""
    a, b = lab[:, 1], lab[:, 2]
    C = np.hypot(a, b)
    h = np.arctan2(b, a)
    sat = C > .03
    if sat.any():
        hw = np.bincount(((h[sat] + np.pi) / (2 * np.pi) * 24).astype(int) % 24, weights=w[sat] * C[sat], minlength=24)
        h0 = (hw.argmax() + .5) / 24 * 2 * np.pi - np.pi
    else:
        h0 = 0.0
    anchors = np.array([h0, h0 + .55, h0 + np.pi, h0 - .55])[:n_hues + 1]
    d = np.angle(np.exp(1j * (h[:, None] - anchors[None])))
    j = np.abs(d).argmin(1)
    h2 = anchors[j] + d[np.arange(len(h)), j] * (1 - pull)   # part of the way to the anchor (a red barn stays red)
    C2 = np.where(sat, np.clip(C * .8 + .02, .035, .17), C * .5)
    out = lab.copy()
    out[:, 1], out[:, 2] = C2 * np.cos(h2), C2 * np.sin(h2)
    return out


def render_flat(gb, seed=0, knobs=None):
    """modern flat / vector editorial illustration: shapes, not strokes. Every region becomes one flat colour from a
    small harmonised palette (k-means in OKLab, hues pulled toward 3 anchors), each object gets ONE designed shadow
    shape and a small light shape, the sky a flat colour with a lighter band, no black outline (optional coloured
    outline: knob flat_line=1), a subtle print grain."""
    from .common import oklab, from_oklab
    k = knobs or {}
    S = gb["obj"].shape[0]
    sc = S / 512
    inv, n, col, isobj, cnt = regions(gb, min_frac=float(k.get("flat_min", .00006)))
    inv = soft_regions(inv, S, 1.3 * sc, seed)             # rounder, cleaner shape edges (small marks survive)
    lab = oklab(col)
    # a limited palette by harmony, not by merging: hues pulled toward 3 anchors, chroma evened, lightness kept,
    # so a fox stays orange and a barn red but the whole picture shares one colour scheme
    lab2 = harmonize(lab, cnt.astype(np.float32), seed, pull=float(k.get("flat_pull", .3)))
    lab2[:, 0] = np.round(lab[:, 0] * 14) / 14            # value steps, not gradients
    obj = gb["obj"]
    # a value step between each object and what is right behind it (critic7: subjects melted into the ground)
    if k.get("flat_step", "1") != "0":
        reg_obj = np.asarray(ndimage.maximum(obj, inv, np.arange(n))).astype(np.int64)
        for oid in np.unique(obj):
            if oid == 0:
                continue
            m = obj == oid
            if m.sum() < 30:
                continue
            ring = ndimage.binary_dilation(m, iterations=max(2, int(6 * sc))) & ~m & (obj == 0)
            if ring.sum() < 10:
                continue
            Lo = float(np.median(lab2[inv[m], 0]))
            Lb = float(np.median(lab2[inv[ring], 0]))
            if abs(Lo - Lb) < .1:
                sel = (reg_obj == oid) & isobj
                lab2[sel, 0] = np.clip(lab2[sel, 0] + (.1 - abs(Lo - Lb)) * (1 if Lo >= Lb and Lb < .85 else -1), .05, .97)
    base = from_oklab(lab2)
    out = base[inv]
    rank = _rank(gb)
    sh = ndimage.gaussian_filter(((rank < np.where(_skin(gb), .14, .38)) & (obj > 0)).astype(np.float32), 3.0 * sc) > .5
    lt = ndimage.gaussian_filter(((rank > .86) & (obj > 0)).astype(np.float32), 2.5 * sc) > .55
    lab_s = lab2.copy()
    lab_s[:, 0] -= .11
    hs = np.arctan2(lab_s[:, 2], lab_s[:, 1]) - .25     # shadows lean toward violet-blue
    Cs = np.hypot(lab_s[:, 1], lab_s[:, 2]) * 1.05
    lab_s[:, 1], lab_s[:, 2] = Cs * np.cos(hs), Cs * np.sin(hs)
    lab_l = lab2.copy()
    lab_l[:, 0] = np.clip(lab_l[:, 0] + .08, 0, .98)
    out = np.where(sh[..., None] & ~gb["sky"][..., None], from_oklab(lab_s)[inv], out)
    out = np.where(lt[..., None], from_oklab(lab_l)[inv], out)
    # sky: flat with one lighter band near the horizon
    sky = gb["sky"]
    if sky.any():
        hz = gb.get("horizon", S * .5)
        yy = np.arange(S, dtype=np.float32)[:, None] * np.ones((1, S), np.float32)
        sc_ = harmonize(oklab(np.median(gb["rgb"][sky], 0)[None]), np.ones(1))[0]
        top = from_oklab(sc_[None])[0]
        sc_[0] = min(.97, sc_[0] + .07)
        low = from_oklab(sc_[None])[0]
        band = yy > hz * .62
        sk = sky & ~gb.get("cloudish", np.zeros_like(sky))
        out = np.where((sk & band)[..., None], low, np.where(sk[..., None], top, out))
    # contact shadow: one flat darker shape of the ground's own colour where things stand (no floating)
    shd = gb.get("shadow")
    if shd is not None:
        cs = ndimage.gaussian_filter((shd > .12).astype(np.float32) * (obj == 0), 1.5 * sc) > .5
        lab_c = lab2.copy()
        lab_c[:, 0] -= .12
        out = np.where(cs[..., None] & ~sky[..., None], from_oklab(lab_c)[inv], out)
    # drawn marks on the objects (eyes, windows, doors, planks) as small dark shapes of their own fill colour,
    # strongest on the focal object (critic7: a fox lost its face, a cabin its door)
    marks, _ = field_lines(gb, seed, weight=.62, lost=0, wobble=0, pressure=0, classes=(0, 1, 0), light_side=False)
    marks = marks * (obj > 0) * np.clip(.45 + .8 * gb["focal"], 0, 1)
    dark_m = from_oklab(np.c_[lab2[:, 0] * .5, lab2[:, 1:] * 1.1])[inv]
    out = out * (1 - marks[..., None]) + dark_m * marks[..., None]
    if k.get("flat_line", "0") == "1":
        lines, _ = field_lines(gb, seed, weight=.8, lost=1.0, wobble=0, pressure=0)
        dark = from_oklab(np.c_[lab2[:, 0] * .45, lab2[:, 1:]])[inv]
        out = out * (1 - lines[..., None]) + dark * lines[..., None]
    # print grain + a whisper of texture inside big shapes
    g = noise(S, S, seed + 81, 1.2 * sc, 1) * 7 + noise(S, S, seed + 82, 40 * sc, 2) * 5
    return out + g[..., None]


# ------------------------------------------------------------------------------------------------ linocut
def render_linocut(gb, seed=0, knobs=None):
    """linocut / woodcut relief print: black ink and the paper, plus an optional second colour block. The block is
    carved: darks stay solid black, mid tones are black with white gouge lines that follow the form (wider toward the
    light), lights are paper with a few black lines left standing; the sky is cut in long level gouges; edges are
    rough, the ink sits unevenly on the paper."""
    from .common import oklab, from_oklab
    k = knobs or {}
    S = gb["obj"].shape[0]
    sc = S / 512
    pap, tooth = paper(S, S, seed, tone=(240, 232, 214), tooth=1.6)
    D = darkness(gb, seed=seed, vignette=.5, white=85)
    obj, height = gb["obj"], gb["height"]
    # open ground is cut lighter than the things on it (a carver leaves the field mostly white, a few long gouges)
    from .hatch import _open_mask
    D_raw = D
    D = np.where(_open_mask(gb) & ~gb["sky"], D * float(k.get("lino_ground", .45)), D)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    rng = np.random.default_rng(seed + 91)
    ids = np.unique(obj)
    ang = np.zeros(int(ids.max()) + 1, np.float32)
    rad = np.zeros(int(ids.max()) + 1, np.float32)
    dist = ndimage.distance_transform_edt(np.pad(obj > 0, 1))[1:-1, 1:-1]
    mx = ndimage.maximum(dist, obj, ids)
    for i, v in enumerate(ids):
        ang[v] = np.deg2rad(rng.uniform(15, 55) * rng.choice([-1, 1]))
        rad[v] = mx[i]
    a = ang[obj]
    sp = 7.0 * sc * float(k.get("lino_sp", 1.0))
    bend = rad[obj] * (1 - (1 - height * height) ** 2) * .9
    phi = (-xx * np.sin(a) + yy * np.cos(a) + bend) / sp
    # backdrop: level gouges, wavy in the sky, closer toward the horizon on the ground
    hz = gb.get("horizon", S * .5)
    bg = obj == 0
    wav = noise(S, S, seed + 92, 60 * sc, 2) * 18 * sc
    gy = np.clip(yy - hz, 1, None)
    phi = np.where(bg & (yy < hz), (yy + wav) / (sp * 1.1), phi)
    phi = np.where(bg & (yy >= hz), np.log(gy) * (S * .07 / sp) + wav / sp * .12, phi)
    # ground by material: water keeps the wavy level gouges, other ground is cut in straight, broken level strokes
    from .hatch import _mat_mask
    water = _mat_mask(gb, ("water", "ice"))
    flatg = bg & (yy >= hz) & ~water
    phi = np.where(flatg, np.log(gy) * (S * .07 / sp), phi)
    rank = _rank(gb)
    if _md("md_lino"):
        D = lino_notan(gb, D_raw, D, rank, k)
    # the focal object: carve more white into its lit side so a face / a door survives the black mass
    D = np.where(obj > 0, D * (1 - .5 * gb["focal"] * smoothstep(.35, .85, rank)), D)
    tri = np.abs((phi % 1.0) - .5) * 2                    # 0 on a gouge centre .. 1 between gouges
    rough = noise(S, S, seed + 93, 3 * sc, 2) * .25
    ink = (tri + rough * .6) > (1 - np.clip(D * 1.15, 0, 1)) * .95   # line screen: darker = wider black ridges
    ink = ink.astype(np.float32)
    # dark masses stay solid; the brightest stays paper
    # broken strokes on plain ground: each gouge stops and restarts (a hand-cut block, not a stamped stripe)
    brk = noise(S, S, seed + 95, 14 * sc, 2)
    ink = np.where(flatg & (brk > .12) & (D < .8), np.maximum(ink, (tri > .35).astype(np.float32)), ink)
    grassm = _mat_mask(gb, ("grass",))
    if grassm.any():
        from .hatch import ground_marks
        tufts = ground_marks(gb, np.clip(D, .2, 1), seed, amount=.6) * grassm
        ink = np.where(tufts > .5, 0.0, ink)     # grass tufts carved out of the black
    ink = np.where(D > .86, 1.0, ink)
    ink = np.where(D < .06, 0.0, ink)
    from ..gbuf import on16
    if on16("lino_lens"):
        # wave 16 plan lane (illustration.md rule 12): the open backdrop carved as tapered lens gouges on a flow field
        from .gouge import lenses
        lk, M = lenses(gb, np.clip(D, 0, 1), seed, sp=7.0 * float(k.get("lino_sp", 1.0)), D_raw=np.clip(D_raw, 0, 1))
        if _md("md_lino"):
            M = M & (D < .9)   # (md_lino) a black mass stays solid: no lens speckle inside it
        ink = np.where(M, lk, ink)
        if grassm.any():
            ink = np.where(M & (tufts > .5), 0.0, ink)
    # the carver clears a white margin round the figures where the ground behind them is dark (they must read)
    things = obj > 0
    if things.any():
        dd = ndimage.distance_transform_edt(~things)
        halo = (dd > 1.5 * sc) & (dd < 5.5 * sc) & ~things
        ink = np.where(halo & (D < (.99 if _md("md_lino") else .95)), 0.0, ink)
    # the outline: cut as a heavy black line
    lines, _ = field_lines(gb, seed, weight=float(k.get("ink_w", 1.6)), lost=.4, wobble=1.6, pressure=.45)
    ink = np.maximum(ink, (lines > .5).astype(np.float32))
    # carved edges are not anti-aliased pen lines: roughen the boundary, uneven ink on the paper
    if _md("md_lino"):
        # (md_lino, media.md L3) texture is a gouge mark, never pixel noise: the per-pixel roughness only works on the
        # cut edges; inside a black mass the ink is a low-frequency mottle (8-20 px blobs, 10-15% density loss)
        hard = ink > .5
        edge = ~(ndimage.binary_erosion(hard, iterations=2) | ndimage.binary_erosion(~hard, iterations=2))
        nz = np.where(edge, noise(S, S, seed + 94, 1.5 * sc, 1) * .35, 0)
        ink = smoothstep(.42, .58, ndimage.gaussian_filter(ink, .7 * sc) + nz)
        mott = smoothstep(.55, .9, noise(S, S, seed + 96, 14 * sc, 2))
        ink *= 1 - .13 * mott * ndimage.gaussian_filter(tooth, 1.5 * sc)
    else:
        ink = ndimage.gaussian_filter(ink, .7 * sc) + noise(S, S, seed + 94, 1.5 * sc, 1) * .35
        ink = smoothstep(.42, .58, ink)
        ink *= 1 - .22 * (tooth > .78)
    out = pap
    if k.get("lino_color", "1") != "0":
        # second block: one flat colour (the scene's strongest hue) under the black, where objects carry it
        inv, n, col, isobj, cnt = regions(gb, min_frac=.0006)
        lab = oklab(col)
        C = np.hypot(lab[:, 1], lab[:, 2])
        w = C * cnt * isobj
        if w.max() > 0 and C[w.argmax()] > .06:
            j = w.argmax()
            h = np.arctan2(lab[j, 2], lab[j, 1])
            c2 = from_oklab(np.array([[.6, .14 * np.cos(h), .14 * np.sin(h)]], np.float32))[0]
            hue = np.arctan2(lab[:, 2], lab[:, 1])
            near = (np.abs(np.angle(np.exp(1j * (hue - h)))) < .6) & (C > .05)
            blk = near[inv] & (obj > 0)
            blk = ndimage.binary_closing(blk, iterations=2)
            off = (int(round(1.5 * sc)), int(round(-1 * sc)))      # slight misregistration of the second block
            blk = np.roll(blk, off, (0, 1))
            out = np.where(blk[..., None], pap * (c2 / 255.0) * 1.02, pap)
    return _lay(out, ink, (22, 20, 24))


def _md(name):
    import os
    E = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
    return E.get(name, "0") != "0"


def comic_spots(gb, Dt, shm, spot, k=None):
    """(wave 19 media, knob md_comic; R18 comic, media.md K1, research17 rule 22) spot the blacks by the picture's own
    value RANK, not by a fixed near-black: a bright sunrise lake measured 2.6% black, a comic page reads at 15-35%.
      things   the darkest part of each thing's shadow side goes solid: shadow-side pixels with Dt above the thing's own
               md_cq quantile (.5) - the inker fills the half of the shadow that is farthest from the light
      ground   cast shadows on the ground go solid (the shadow map's core, gb shadow > .5)
      top-up   if the picture is still under md_cmin (.15) black, the darkest shadow-side / backdrop regions by rank join
               until it is (regions whole: a spotted black is a shape decision, never per pixel)"""
    k = k or {}
    S = gb["obj"].shape[0]
    obj = gb["obj"]
    out = spot.copy()
    q = float(k.get("md_cq", .5))
    for oid in np.unique(obj):
        if oid == 0:
            continue
        m = (obj == oid) & shm
        if m.sum() < 30:
            continue
        thr = np.quantile(Dt[m], q)
        out = np.maximum(out, (m & (Dt >= thr)).astype(np.float32))
    sh = gb.get("shadow")
    if sh is not None:
        cast = ndimage.gaussian_filter((np.asarray(sh) > .5).astype(np.float32), 1.0 * S / 512) > .5
        out = np.maximum(out, (cast & (obj == 0) & ~gb["sky"]).astype(np.float32))
    cmin = float(k.get("md_cmin", .15))
    if (out > .5).mean() < cmin:
        inv, n, col, isobj, cnt = regions(gb, min_frac=.0006)
        dm = np.bincount(inv.ravel(), weights=Dt.ravel(), minlength=n) / np.maximum(cnt, 1)
        skyr = np.bincount(inv.ravel(), weights=gb["sky"].ravel().astype(np.float64), minlength=n) / np.maximum(cnt, 1)
        acc = float((out > .5).sum())
        for j in np.argsort(-dm):
            if acc >= cmin * S * S or dm[j] < .35:
                break
            if skyr[j] > .3 or cnt[j] > .06 * S * S:
                continue   # the sky stays colour; a field (> 6% of the frame) black is not a spot
            m = inv == j
            acc += float((m & (out <= .5)).sum())
            out = np.maximum(out, m.astype(np.float32))
    return ndimage.gaussian_filter(out, .5 * S / 512)


def lino_notan(gb, D_raw, D, rank, k=None):
    """(wave 19 media, knob md_lino; R18 linocut, media.md L1-L4, copy_graphic P1-P3) a relief print is DESIGNED in
    black masses first and carved into: every shape is decided black or white before any gouge (the notan). Shapes
    (regions) are taken darkest-first until the black share reaches md_linob (.45; relief prints read about half black,
    media.md L1 target .35-.60 with one connected mass >= 15%). A black shape stays solid on its shadow side and gets
    white gouges only on its lit side (L2: cut white into black, follow the form); a white shape is paper with a few
    black lines left standing. Night skies go black (star nicks are cut by the bright-sky rule below)."""
    k = k or {}
    S = gb["obj"].shape[0]
    inv, n, col, isobj, cnt = regions(gb, min_frac=.0006)
    # a region is a thing when MOST of it is a thing (regions() flags any touch: rain streaks made the storm sky "a thing")
    isobj = np.bincount(inv.ravel(), weights=(gb["obj"] > 0).ravel().astype(np.float64), minlength=n) / np.maximum(cnt, 1) > .5
    dsum = np.bincount(inv.ravel(), weights=np.clip(D_raw, 0, 1).ravel(), minlength=n)
    dm = dsum / np.maximum(cnt, 1)
    night = (gb.get("scene") or {}).get("time") in ("night", "dusk")
    sky = gb["sky0"] | gb["sky"]
    skyr = np.bincount(inv.ravel(), weights=sky.ravel().astype(np.float64), minlength=n) / np.maximum(cnt, 1) > .5
    if night:
        dm = np.where(skyr, dm + 1.0, dm)   # a night sky is the first black
    # counterchange first (copy_graphic P2, R4): the ground right round a LIGHT thing is the first black, so a white
    # sheep stands on a black hill rather than a white hill under a black sky
    obj = gb["obj"]
    tone = gb["tone"]
    lightobj = np.zeros(obj.shape, bool)
    for oid in np.unique(obj):
        if oid and (obj == oid).sum() > .004 * S * S and float(tone[obj == oid].mean()) > .55:
            lightobj |= obj == oid
    if lightobj.any():
        ring = ndimage.binary_dilation(lightobj, iterations=max(2, int(8 * S / 512))) & (obj == 0)
        touch = np.bincount(inv[ring].ravel(), minlength=n) / np.maximum(cnt, 1)
        dm = np.where((touch > 0) & ~isobj & (np.bincount(inv[ring].ravel(), minlength=n) > .1 * ring.sum()), dm + .5, dm)
    target = float(k.get("md_linob", .45)) * S * S
    order = np.argsort(-dm)
    black = np.zeros(n, bool)
    acc = 0.0
    for j in order:   # the backdrop's shapes first: they make the big mass
        if isobj[j]:
            continue
        if acc >= target:
            break
        if acc + cnt[j] > .62 * S * S and acc > .3 * S * S:
            continue   # never more than ~60% black
        black[j] = True
        acc += cnt[j]
    # the things: counterchange (copy_graphic P2) - a thing is black only when it is dark AND the ground around it is
    # white; on a black ground it stays white and is carved with black lines (a white sheep on a black hill)
    Bg = black[inv]
    r = max(2, int(6 * S / 512))
    for j in np.nonzero(isobj)[0]:
        m = inv == j
        if not m.any():
            continue
        ring = ndimage.binary_dilation(m, iterations=r) & ~m & (gb["obj"] == 0)
        gbk = float(Bg[ring].mean()) if ring.any() else 0.0
        black[j] = dm[j] > .55 and gbk < .5
    B = black[inv]
    # a black shape: solid in shadow, white gouges on the lit side (rank = light along the form, per object)
    # backdrop: "lit" is relative to the shape's own mean tone (a pale sea chosen black must stay a black mass, cut
    # only where it is lighter than itself - the glints, the sky's glow)
    tmean = (np.bincount(inv.ravel(), weights=gb["tone"].ravel(), minlength=n) / np.maximum(cnt, 1))[inv]
    lit = np.where(gb["obj"] > 0, rank > .62, gb["tone"] > tmean + .08)
    Db = np.where(lit, .72, .97)
    # (L2/L3) a big black backdrop mass is carved, not dead: broken level gouges in low-frequency patches (water
    # gets more: the reflections), never per-pixel speckle
    big = (cnt > .08 * S * S) & ~isobj
    patch = noise(S, S, int(k.get("seed", 0)) + 97, 40 * S / 512, 2)
    from .hatch import _mat_mask
    wat = _mat_mask(gb, ("water", "ice"))
    cut = big[inv] & (gb["obj"] == 0) & (patch > np.where(wat, -.05, .1))
    Db = np.where(cut & ~lit, np.where(wat, .45, .55), Db)
    Dw = np.clip(D * .45, 0, .5)
    return np.where(B, Db, Dw).astype(np.float32)


# ------------------------------------------------------------------------------------------------ sumi-e
def render_sumie(gb, seed=0, knobs=None):
    """East Asian ink painting (sumi-e / shan shui): one black ink diluted into a few densities ('five inks'),
    laid as wet washes that feather into the paper fibres, forms modelled boneless (the wash itself is the shape,
    darker on the shadow side), a few confident brush contours whose width swells and breaks into dry-brush,
    far scenery dissolving downward into mist, and a lot of empty paper. A small red seal in a corner."""
    k = knobs or {}
    S = gb["obj"].shape[0]
    sc = S / 512
    pap, tooth = paper(S, S, seed, tone=(242, 236, 222), tooth=1.2)
    fib = ndimage.gaussian_filter(np.random.default_rng(seed + 101).random((S, S)).astype(np.float32), (.6 * sc, 3 * sc))
    pap += ((fib - fib.mean()) * 40)[..., None]
    obj = gb["obj"]
    D = darkness(gb, seed=seed, vignette=1.0, white=70)
    inv, n, col, isobj, cnt = regions(gb, min_frac=.0003)
    m = np.nan_to_num(np.asarray(ndimage.mean(D, inv, np.arange(n)), np.float32))
    lev = np.select([m < .12, m < .35, m < .6, m < .82], [.0, .3, .52, .74], .92)   # the inks
    dens = lev[inv]
    rank = _rank(gb)
    dens = np.where(obj > 0, dens * (.65 + .6 * (1 - rank)), dens)   # boneless modelling: darker toward the shadow
    # mist: backdrop shapes fade toward their own base (mountains rising out of cloud), far is paler
    bg = obj == 0
    yy = np.arange(S, dtype=np.float32)[:, None] * np.ones((1, S), np.float32)
    ymin = np.asarray(ndimage.minimum(yy, inv, np.arange(n)), np.float32)
    ymax = np.asarray(ndimage.maximum(yy, inv, np.arange(n)), np.float32)
    t = (yy - ymin[inv]) / np.maximum(ymax[inv] - ymin[inv], 1)
    mist = np.clip(1.15 - t * 1.25 + noise(S, S, seed + 102, 25 * sc, 2) * .6, 0, 1)
    dens = np.where(bg, dens * mist * (.55 + .45 * (1 - gb["depth"])), dens)
    dens = np.where(gb["sky"], 0, dens)
    from ..gbuf import on16
    if on16("sumi2"):
        dens = _sumi_plan(gb, D, dens, rank, inv, n, seed, sc)
    # wet wash: soft, feathered edges with capillary bleeding into the fibres
    soft = ndimage.gaussian_filter(dens, 1.6 * sc)
    bleed = ndimage.gaussian_filter(dens, 4 * sc)
    nz = noise(S, S, seed + 103, 6 * sc, 2)
    dens = np.maximum(soft, bleed * np.clip(.55 + nz * 1.5, 0, 1))
    dens = dens * (1 + noise(S, S, seed + 104, 40 * sc, 3) * .35) * (1 + (fib - fib.mean()) * 2)
    out = pap * (1 - np.clip(dens, 0, 1)[..., None] * (1 - np.array([30, 28, 34], np.float32) / pap.mean((0, 1))))
    # brush contours: swelling width, many lost edges, dry-brush where the stroke is broad
    lines, _ = field_lines(gb, seed, weight=float(k.get("ink_w", 1.7)), lost=2.2, wobble=1.4, pressure=.9,
                           classes=(1, .3, 0))
    lines = lines * (gb["obj"] > 0) + lines * (gb["obj"] == 0) * .55   # scenery is washed, hardly drawn
    dry = noise(S, S, seed + 105, 1.2 * sc, 1) + (fib - fib.mean()) * 3
    lines = np.where(lines > .2, lines * np.clip(1.2 - (dry > .3) * 1.0 * smoothstep(.3, .9, lines), 0, 1), lines)
    out = _lay(out, lines, (22, 20, 26))
    if k.get("seal", "1") != "0":
        # the artist's seal: a small vermilion square, its carved white strokes from the seed
        r = np.random.default_rng(seed + 106)
        s0 = int(22 * sc)
        x0, y0 = S - int(36 * sc), S - int(40 * sc)
        seal = np.zeros((S, S), np.float32)
        seal[y0:y0 + s0, x0:x0 + s0] = 1
        for _ in range(5):
            if r.random() < .5:
                yy0 = y0 + int(r.uniform(.2, .8) * s0)
                seal[yy0:yy0 + max(1, int(1.6 * sc)), x0 + int(.2 * s0):x0 + int(.8 * s0)] = 0
            else:
                xx0 = x0 + int(r.uniform(.2, .8) * s0)
                seal[y0 + int(.2 * s0):y0 + int(.8 * s0), xx0:xx0 + max(1, int(1.6 * sc))] = 0
        seal = seal * (noise(S, S, seed + 107, 1.5 * sc, 1) > -.25)
        out = _lay(out, ndimage.gaussian_filter(seal, .5 * sc), (196, 52, 40), .9)
    return out


def _sumi_plan(gb, D, dens, rank, inv, n, seed, sc):
    """wave 16 plan lane (illustration.md rules 1 + 2 applied to sumi-e): a Loomis plan with the PAPER as the dominant tone.
    Backdrop shapes keep ink only when they are real masses (dark enough), at most two inks; each object is ONE boneless
    shape: a light body wash and one darker ink on its shadow side (no patchwork of per-region levels); at night the sky
    is a graded grey wash with the moon / lights reserved as paper."""
    obj = gb["obj"]
    S = obj.shape[0]
    bg = obj == 0
    # backdrop: empty paper unless it is a mass; masses in two inks
    from ..gbuf import _EXP
    m = np.nan_to_num(np.asarray(ndimage.mean(D, inv, np.arange(n)), np.float32))
    keep = m[inv] > .18
    if _EXP.get("sumi2_bg", "0") != "0":   # (r1: thinning the backdrop lost rivers / fields - off)
        dens = np.where(bg, np.where(keep, np.where(m[inv] > .55, .55, .28), 0) * np.clip(dens / .5, .5, 1.2), dens)
    # objects: one body wash + one shadow ink
    for oid in np.unique(obj):
        if oid == 0:
            continue
        mo = obj == oid
        body = float(np.clip(np.median(D[mo]) * .7 + .12, .15, .55))
        dk = np.clip(body + .35, 0, .92)
        sh = ndimage.gaussian_filter((rank < .38).astype(np.float32) * mo, 1.5 * sc)
        dens = np.where(mo, body * (1 - sh) + dk * sh, dens)
    # night: the sky washed grey, darker at the top; lights reserved
    G = gb.get("G")
    t = ((G.get("light") or {}).get("time") if G is not None else None) or (gb.get("scene") or {}).get("time")
    if t in ("night", "midnight", "evening"):
        yy = np.arange(S, dtype=np.float32)[:, None] * np.ones((1, S), np.float32)
        hz = float(gb.get("horizon", S * .5))
        g = np.clip(.42 - .25 * yy / max(hz, 1), .12, .42)
        sky = gb["sky"] | (bg & (yy < hz) & (dens < .05))
        dens = np.where(sky, np.maximum(dens, g), dens)
        if G is not None and "mat" in G:
            from ..gbuf import MAT
            lit = np.isin(np.asarray(G["mat"]), [MAT["light"], MAT["flame"]])
            lit = ndimage.binary_dilation(lit, iterations=max(1, int(3 * sc)))
            dens = np.where(lit, 0, dens)
    return dens
