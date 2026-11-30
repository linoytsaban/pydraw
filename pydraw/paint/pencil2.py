"""Graphite pencil drawn the way the shading guides teach it (wave 16 plan lane; illustration.md rules 6, 7, 8).

The wave-15 pencil was a line screen (three fixed-angle dashed hatch layers) and dashed contours everywhere: it read as
"grey slabs" and "dotted landscapes" (critic7). The guides say:
  rule 8 (gathered.how)  work LIGHT TO DARK in passes (H grades first, soft grades for the darks); leave the brightest areas
                         blank; vary stroke length (uniform lengths "look blocky"); overlap strokes irregularly; even light
                         pressure; sharpen contrast "where light and dark meet"
  rule 7 (udel, wiki)    strokes follow the planes of the form and curve with it; tone from quantity, thickness and
                         spacing; a crossing layer only in the shadows, at a LARGE angle (60-90 deg: small angles moire);
                         neighbouring shapes hatched in different directions so they separate
  rule 8 (Sibley, snip.) graphite catches the paper's tooth: early light passes skip the valleys, late dark passes fill them
  rule 6 (clip-studio)   contour heavier on the shadow side and the silhouette, lighter on the lit side, interior lines lighter
So: 4 passes (H, HB, 2B, 4B); each pass seeds strokes where the planned value is darker than its threshold, traces each one
along the form field (isophotes of the light on objects, level on the ground) for a length drawn from a wide distribution,
and splats it with a tapered pressure profile; the tooth gates each pass less than the one before. Contours are single
continuous lines whose weight follows light side / shadow side and focus; backdrop edges only where the value step is big.
Knob (PYDRAW_EXP): pencil2 (on via plan16=1), p2_passes (4), p2_density (1).
"""
import numpy as np
from scipy import ndimage

from . import paper as PP
from .common import lum, smoothstep, region_blur, boundaries

PASSES = (  # threshold on darkness T, graphite darkness, spacing (px @512), length range (px @512), tooth gate, angle off
    dict(t=.16, dark=.22, sp=4.2, L=(10, 46), gate=.75, rot=0),        # H: a light even layer over everything not white
    dict(t=.36, dark=.32, sp=3.4, L=(8, 36), gate=.55, rot=0),         # HB: the half-tones, same direction, denser
    dict(t=.56, dark=.45, sp=3.0, L=(6, 28), gate=.3, rot=72),         # 2B: the shadow, crossed at a large angle
    dict(t=.74, dark=.6, sp=2.6, L=(5, 20), gate=.1, rot=-38),         # 4B: the core shadow / accents, fills the tooth
)


def _knob(k, d):
    from ..gbuf import _EXP
    return float(_EXP.get(k, d))


def _field(G, V, sc, rng):
    """stroke direction (angle, radians) per pixel: objects along the form (the isophotes of the key light, i.e. across
    the turn of the form, mixed with the in-plane contour direction), each object a little rotated so neighbours contrast;
    the ground level (perspective contours); the sky a slight diagonal; G.fdir where a rig painted fur / hair"""
    H, W = V.shape
    obj = G["obj"]
    lm = ndimage.gaussian_filter(G["lightmap"].astype(np.float32), 2.5 * sc)
    gy, gx = np.gradient(lm)
    s = 3 * sc
    Jxx, Jxy, Jyy = (ndimage.gaussian_filter(a, s) for a in (gx * gx, gx * gy, gy * gy))
    nrm = G["normal"]
    nx, ny = nrm[..., 0], nrm[..., 1]
    nl = np.hypot(nx, ny) + 1e-6
    e = np.percentile(Jxx + Jyy, 75) + 1e-9
    # contour direction as a pseudo-gradient (normal) -> isophote = perpendicular of it
    k = np.clip(nl, 0, 1) * e * .8
    Jxx, Jxy, Jyy = Jxx + k * nx * nx / nl ** 2, Jxy + k * nx * ny / nl ** 2, Jyy + k * ny * ny / nl ** 2
    th = .5 * np.arctan2(2 * Jxy, Jxx - Jyy) + np.pi / 2          # along the isophote
    coh = np.hypot(Jxx - Jyy, 2 * Jxy) / (Jxx + Jyy + 1e-9)
    base = np.deg2rad(rng.uniform(48, 60))                           # the hand's natural diagonal
    ang = np.full((H, W), base, np.float32)
    for oid in np.unique(obj):
        if oid:
            m = obj == oid
            off = np.deg2rad(((oid * 37) % 41) - 20)
            # weak form signal (flat boxes, walls): the object's own diagonal
            ang[m] = np.where(coh[m] > .5, th[m], base + off)
    hz = float(G.get("horizon") or H / 2)
    yy = np.arange(H)[:, None].repeat(W, 1)
    bg = obj == 0
    ang = np.where(bg & (yy >= hz), np.deg2rad(rng.uniform(-4, 4)) + (PP.fbm(H, W, 80 * sc, rng, 2) - .5) * .25, ang)
    ang = np.where(bg & (yy < hz), np.deg2rad(rng.uniform(-14, -6)) + (PP.fbm(H, W, 90 * sc, rng, 2) - .5) * .3, ang)   # skies: long level strokes
    fd = G.get("fdir")
    if isinstance(fd, np.ndarray) and fd.ndim == 3:
        fl = np.hypot(fd[..., 0], fd[..., 1])
        ang = np.where(fl > .3, np.arctan2(fd[..., 1], fd[..., 0]), ang)
    return ang.astype(np.float32)


def _splat(acc, x, y, w):
    """bilinear splat of weights w at subpixel (x, y) into acc (HxW)"""
    H, W = acc.shape
    x0 = np.floor(x).astype(np.int64)
    y0 = np.floor(y).astype(np.int64)
    fx, fy = x - x0, y - y0
    for dx, dy, ww in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
        X, Y = x0 + dx, y0 + dy
        ok = (X >= 0) & (X < W) & (Y >= 0) & (Y < H)
        np.add.at(acc.ravel(), (Y * W + X)[ok], (w * ww)[ok])


def _strokes(T, ang, obj, p, sc, rng, density=1.0):
    """one pass: seeds where the target darkness T passes this pass's threshold, traced along the field"""
    H, W = T.shape
    sp = p["sp"] * sc / max(density, .2)
    act = smoothstep(p["t"], p["t"] + .12, T)
    # seeds: jittered grid at spacing sp x (mean length / 2), kept with probability = how far past the threshold
    Lm = .5 * (p["L"][0] + p["L"][1]) * sc
    step_y, step_x = sp, Lm * .55
    gy, gx = np.mgrid[0:H:step_y, 0:W:step_x]
    sy = (gy + rng.uniform(0, step_y, gy.shape)).ravel()
    sx = (gx + rng.uniform(0, step_x, gx.shape)).ravel()
    sy, sx = np.clip(sy, 0, H - 1), np.clip(sx, 0, W - 1)
    keep = rng.random(len(sy)) < act[sy.astype(int), sx.astype(int)]
    sy, sx = sy[keep], sx[keep]
    n = len(sy)
    if n == 0:
        return np.zeros((H, W), np.float32)
    # lengths from a wide distribution (log-uniform): short ticks and long sweeps mixed (rule 8: no uniform lengths)
    L = np.exp(rng.uniform(np.log(p["L"][0]), np.log(p["L"][1]), n)) * sc
    rot = np.deg2rad(p["rot"])
    jit = rng.normal(0, .07, n)
    oid = obj[sy.astype(int), sx.astype(int)]
    press = rng.uniform(.65, 1.0, n)
    acc = np.zeros((H, W), np.float32)
    # trace from the middle both ways (a stroke centred on its seed), unit steps of ~.6 px
    ds = .6
    nst = int(np.ceil(L.max() / 2 / ds))
    for sgn in (1, -1):
        x, y = sx.astype(np.float32).copy(), sy.astype(np.float32).copy()
        alive = np.ones(n, bool)
        pdx = pdy = None
        for i in range(nst):
            t = i * ds / (L / 2)                        # 0 at the middle .. 1 at the end
            alive &= t < 1
            if not alive.any():
                break
            xi = np.clip(x.astype(int), 0, W - 1)
            yi = np.clip(y.astype(int), 0, H - 1)
            alive &= obj[yi, xi] == oid                 # a stroke stays on its own shape (crisp separation)
            # the cross layers cross on the FORMS; the open backdrop is shaded in level strokes, only denser
            a = ang[yi, xi] + np.where(oid > 0, rot, rot * .12) + jit
            dx, dy = np.cos(a) * sgn, np.sin(a) * sgn
            if pdx is not None:                         # no flipping back along the axis
                flip = dx * pdx + dy * pdy < 0
                dx, dy = np.where(flip, -dx, dx), np.where(flip, -dy, dy)
            pdx, pdy = dx, dy
            prof = np.sqrt(np.clip(1 - t, 0, 1)) * press          # taper toward the end, full in the middle
            if sgn < 0 and i == 0:
                prof = prof * 0
            sel = alive
            _splat(acc, x[sel], y[sel], prof[sel].astype(np.float32))
            x, y = x + dx * ds, y + dy * ds
    # a graphite line is ~1 px wide: the bilinear splat at .6 px steps sums ~1.6 per px of line
    return np.clip(acc / 1.6, 0, 1)


def _long(m, minlen):
    """keep only the long connected runs of a 1-px line mask (a drawn edge), not short texture cells"""
    try:
        from skimage.morphology import skeletonize
        m = skeletonize(m)
    except Exception:
        pass
    lab, n = ndimage.label(m, structure=np.ones((3, 3)))
    if not n:
        return m
    sz = ndimage.sum(np.ones_like(lab), lab, np.arange(1, n + 1))
    ok = np.zeros(n + 1, bool)
    ok[1:] = sz > minlen
    return ok[lab]


def render(G, seed=0, trace=None, preset="pencil"):
    trace = [] if trace is None else trace
    rng = np.random.default_rng(seed * 17 + 3)
    rgb = np.asarray(G["rgb"], np.float32)
    H, W = rgb.shape[:2]
    sc = W / 512.0
    obj = G["obj"]
    focal = np.clip(G["focal"] * 1.4, 0, 1).astype(np.float32)
    hz = float(G.get("horizon") or H / 2)
    yy = np.arange(H)[:, None].repeat(W, 1)
    # -- the value plan for a drawing: values stretched to the sheet, simplified per shape, the form's light on objects
    V = lum(rgb) / 255.0
    lo, hi = np.percentile(V, (2, 99.5))
    V = np.clip((V - lo) / max(hi - lo, .1), 0, 1)
    rmap = np.where(obj > 0, obj, -1 - (yy >= hz))
    V = region_blur(V, rmap, 1.4 * sc)
    lm = np.clip(G["lightmap"].astype(np.float32), 0, 1)
    Vf = np.clip(.35 + .65 * V, 0, 1) * (.35 + .75 * np.clip((lm - .35) / .55, 0, 1))
    V = np.where(obj > 0, .6 * V + .4 * Vf, V)
    sky = (obj == 0) & (yy < hz)
    if "mat" in G:
        from ..gbuf import MAT
        sky = (obj == 0) & ((G["layer"] == 1) | np.isin(G["mat"], [MAT["sky"], MAT["cloud"]]))
    # the eye goes to the subject: the backdrop is stated lighter and fades toward the sheet's edges (a vignetted study)
    xx = np.arange(W)[None, :].repeat(H, 0)
    edge_fade = np.clip(np.minimum(np.minimum(xx, W - xx), np.minimum(yy, H - yy)) / (W * .14), 0, 1)
    T = 1 - V
    T = np.where(obj > 0, T, T * (.75 + .25 * focal) * (.6 + .4 * edge_fade))   # landscapes keep their darks (critic8 17:34)
    tday = (G.get("light") or {}).get("time", "day")
    wx = ((G.get("scene") or {}).get("weather") or "")
    # only a night / storm sky is the dominant dark (critic8 18:16: sunny skies went dark in charcoal)
    night = tday in ("night", "midnight") or "storm" in str(wx) or "storm" in (G.get("text") or "")
    # the sky stays mostly paper by day; at night it is the picture's dominant dark (Loomis plan, rule 1)
    T = np.where(sky, np.clip((1 - V) * .95, 0, .85) if night else np.clip(T - .12, 0, 1) * .55, T)
    # leave the brightest areas blank (rule 8): highlights are paper, zero strokes
    T = np.where(T < .1, 0, T)
    ang = _field(G, V, sc, rng)
    grain = PP.cold_press(H, W, rng, scale=.5 * sc)
    tooth = smoothstep(.25, .75, grain)
    D = np.zeros((H, W), np.float32)
    npass = int(_knob("p2_passes", 4))
    dens = _knob("p2_density", 1.0)
    char = preset == "charcoal"
    if char:   # charcoal: the stick's side - broader, longer strokes, the darks go deeper, the grain shows more
        T = np.clip(T * 1.0, 0, 1)
    for p in PASSES[:npass]:
        if char:
            p = dict(p, sp=p["sp"] * 1.5, L=(p["L"][0] * 1.4, p["L"][1] * 1.3), dark=p["dark"] * 1.15, gate=min(.9, p["gate"] + .15))
        C = _strokes(T, ang, obj, p, sc, rng, dens)
        if char:   # a charcoal line is broad and soft (powder): widen the 1-px stroke
            C = np.clip(ndimage.gaussian_filter(C, .9 * sc) * 2.2, 0, 1)
        # early light passes catch only the tooth's peaks; late soft passes fill the valleys (rule 8, Sibley)
        g = 1 - p["gate"] * (1 - tooth)
        D = 1 - (1 - D) * (1 - np.clip(C * g * p["dark"] * 2.0, 0, 1))
    # a soft tonal layer under the strokes (the side of the lead, even light pressure) so values read at a distance
    ul = ndimage.gaussian_filter(np.clip(T - .25, 0, 1), 1.5 * sc) * np.where(obj > 0, .35, .18)
    D = 1 - (1 - D) * (1 - ul * (.7 + .3 * tooth))
    if char:   # powder rubbed into a soft tone with the side of the hand, then lights lifted with the eraser
        D = .45 * D + .55 * ndimage.gaussian_filter(D, 3.0 * sc)   # charcoal: big soft smudged darks
        D = 1 - (1 - D) * (1 - .5 * ndimage.gaussian_filter(np.clip(T - .45, 0, 1) * 1.4, 5 * sc))
        lift = smoothstep(.72, .92, lm) * (obj > 0) * np.clip(focal * 1.3, 0, 1)
        D = D * (1 - .75 * lift)
    # sharpen contrast where light and dark meet (rule 8): a darker accent on the dark side of a strong value step
    Vs = ndimage.gaussian_filter(V, 1.0 * sc)
    loc = Vs - ndimage.gaussian_filter(Vs, 4 * sc)
    acc_ = np.clip(-loc * 3, 0, 1) * (obj > 0) * (.4 + .6 * focal)
    D = 1 - (1 - D) * (1 - .35 * acc_)
    # -- contours (rule 6): one continuous line per silhouette, heavier on the shadow side and in focus, lighter (or
    # lost) on the lit side; part edges lighter; backdrop lines only on big value steps (ridges, shore, horizon)
    sil = boundaries(obj, 1) & ~((obj == 0) & sky)
    shadow_side = 1 - smoothstep(.35, .8, ndimage.minimum_filter(lm, 3))
    wsil = (.45 + .4 * shadow_side + .25 * focal) * np.where(ndimage.maximum_filter(obj, 3) > 0, 1, 0)
    if "hard" in G:   # the plan's edge hardness: lost edges are not drawn
        wsil = wsil * np.clip(G["hard"] * 1.4 + .25, 0, 1)
    sil_f = ndimage.gaussian_filter(sil.astype(np.float32), .5 * sc)
    line = np.clip(sil_f * 2.2, 0, 1) * np.clip(wsil, 0, 1)
    part = G.get("part")
    if part is not None:
        pe = boundaries(np.asarray(part, np.int64) + obj.astype(np.int64) * 1000, 1) & (obj > 0) & ~boundaries(obj, 1)
        pe = _long(pe, 28 * sc)
        pf = ndimage.gaussian_filter(pe.astype(np.float32), .45 * sc)
        line = np.maximum(line, np.clip(pf * 1.8, 0, 1) * (.3 + .35 * focal))
    if "seg" in G:   # drawn shapes inside an object (windows, doors, markings, a collar): the flat-colour shape edges
        sg = np.asarray(G["seg"], np.int64)
        se = boundaries(sg, 1) & (obj > 0) & ~boundaries(obj, 1)
        try:
            from skimage.morphology import skeletonize as _sk
            se = _sk(se)
        except Exception:
            pass
        ls, ns = ndimage.label(se, structure=np.ones((3, 3)))
        if ns:   # long shape edges only (a window, a collar); a mottled fruit skin is many short ones
            szs = ndimage.sum(np.ones_like(ls), ls, np.arange(1, ns + 1))
            ok_ = np.zeros(ns + 1, bool)
            ok_[1:] = szs > 28 * sc
            se = ok_[ls]
        sf = ndimage.gaussian_filter(se.astype(np.float32), .45 * sc)
        line = np.maximum(line, np.clip(sf * 1.6, 0, 1) * (.35 + .35 * focal))
    L0 = ndimage.gaussian_filter(lum(rgb) / 255.0, 1.5 * sc)
    gm = np.hypot(*np.gradient(L0)) / sc
    try:   # thin the value steps to 1-px centre lines (a skeleton keeps them continuous; a 3x3 max test broke them)
        from skimage.morphology import skeletonize
        thin = lambda m: skeletonize(m)
    except Exception:
        thin = lambda m: m & (gm >= ndimage.maximum_filter(gm, size=3) * .999)
    # value-step edges: ridges / shore on the ground, clouds / the sun in the sky (lightly), windows / doors / markings
    # inside objects (a drawn shape inside a shape) - continuous lines, never dashes
    be = thin(((gm > .03) & (obj == 0) & ~sky) | ((gm > .012) & (obj > 0)) | ((gm > .035) & sky))
    # texture is not drawing: where value edges crowd (fruit mottling, grass, fur cells) none of them is a drawn shape
    dens_e = ndimage.uniform_filter(be.astype(np.float32), size=int(15 * sc) | 1)
    be &= dens_e < 2.2 / (int(15 * sc) | 1)      # ~2 lines through a 15 px window is drawing; more is texture
    lab, nb = ndimage.label(be, structure=np.ones((3, 3)))
    if nb:
        sz = ndimage.sum(np.ones_like(lab), lab, np.arange(1, nb + 1))
        okl = np.zeros(nb + 1, bool)
        okl[1:] = sz > 12 * sc
        # inside objects only long edges are drawn shapes (windows, doors); short ones are texture (fruit mottling)
        ino = np.asarray(ndimage.maximum(obj > 0, lab, np.arange(1, nb + 1)), bool)
        okl[1:] &= ~ino | (sz > 28 * sc)
        be = okl[lab]
    bw = np.where(obj > 0, .55 + .3 * focal, np.where(sky, .3, .45)) * np.where(obj > 0, 1, edge_fade)
    line = np.maximum(line, ndimage.gaussian_filter(be.astype(np.float32), .45 * sc) * 1.4 * bw)
    # small dark features inside objects (eyes, mouths, panes): firm dark touches
    Lr = lum(rgb) / 255.0
    dark = ((ndimage.gaussian_filter(Lr, 2.5 * sc) - Lr) > .09) & (obj > 0) & (focal > .25)
    line = np.maximum(line, ndimage.gaussian_filter(dark.astype(np.float32), .5 * sc) * .8)
    if char:   # the stick draws a broader, softer contour
        line = np.clip(ndimage.gaussian_filter(line, .8 * sc) * 1.8, 0, 1)
    D = 1 - (1 - D) * (1 - np.clip(line, 0, 1) * (.75 + .25 * tooth))
    paper = np.array((226, 218, 200) if char else (246, 243, 236), np.float32) / 255
    lead = np.array((26, 24, 25) if char else (48, 50, 57), np.float32) / 255
    sheet = paper[None, None] * (1 + (grain[..., None] - .5) * .05)
    out = sheet * (1 - D[..., None]) + lead[None, None] * D[..., None]
    trace.append("paint: " + preset + " drawn light to dark (4 graded passes of form-following strokes, tooth-gated; "
                 "contours weighted by light side; illustration.md rules 6-8)")
    return np.clip(out * 255, 0, 255)
