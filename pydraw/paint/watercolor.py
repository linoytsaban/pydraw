"""Watercolour storybook from the G-buffer (wave 15, paint lane).

How a watercolourist builds the picture, and the rule that encodes each step (Curtis et al. 1997 for the physics;
the order of work from the classic light-to-dark method):

  1. pencil underdrawing   faint graphite on the subject's contours, broken, only where the eye goes; it stays visible
                           under the transparent paint (it is drawn first and every glaze goes over it)
  2. reserve the whites    the brightest lights are never painted: the white of the paper is the highlight
  3. first wash            one light wash per shape (object / background wash region), its lightest tone, flat with a
                           little drift; the sky is painted wet-in-wet (soft edges everywhere, a bloom or two)
  4. glazes light to dark  the rest of the value is laid as 2-3 glazes, each a flat shape with a hard edge (dry
                           paper) where the eye goes and a soft, lost edge away from it; shadow glazes lean cool
                           (ultramarine / violet), lights stay warm
  5. per glaze physics     edge darkening (pigment carried to the wet edge as it dries), uneven flow, granulation
                           (pigment settles in the paper's valleys, more for the darker glazes and blue pigments),
                           Kubelka-Munk layering so a glaze over a glaze darkens and deepens like paint
  6. paper                 cold-press tooth under raking light, warm white; an uneven painted vignette
Knobs (PYDRAW_EXP): wc_layers (3), wc_step (.36), wc_vignette (1), wc_pencil (1), wc_bloom (1), wc_gran (1).
"""
import os
import numpy as np
from scipy import ndimage
from . import pigment as P
from . import paper as PP
from .common import bg_regions, focal_blur, region_blur, boundaries, smoothstep, lum

_EXP = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)


def knob(k, d):
    return float(_EXP.get(k, d))


PAPER = np.array([250, 247, 238], np.float32)
COOL = np.array([.95, .85, .55], np.float32)   # density direction of a violet-ultramarine shadow (R absorbed most... normalised below)


def render(G, seed=0, trace=None, opts=None):
    trace = [] if trace is None else trace
    rng = np.random.default_rng(seed + 9173)
    rgb, obj, focal = G["rgb"], G["obj"], G["focal"].astype(np.float32)
    focal = np.clip(focal * 1.6 - .15, 0, 1)          # edges decide hard / lost: most of the subject is 'in focus'
    H, W = obj.shape
    sc = W / 512.0
    hor = float(G.get("horizon", None) or H * .5)
    lake = None
    from ..gbuf import on16
    if on16("wc_water"):   # wave 16 plan lane, illustration.md rule 9: the lake as one mirrored wash
        from . import water as _w
        lake = _w.design(G, np.random.default_rng(seed + 77), sc)
        if lake is not None:
            rgb = lake[0]
    reg = bg_regions(rgb, obj, hor, seed=seed)
    if lake is not None:
        reg = np.where(lake[1], 3_000_000, reg)      # one wash region: no k-means cells, no pooled seams inside
    yy = np.arange(H)[:, None].repeat(W, 1)
    sky = (obj == 0) & (yy < hor)
    if "layer" in G:
        sky = (obj == 0) & ((G["layer"] == 1) | ((G["layer"] == 2) & (yy < hor) & (G["depth"] > .97)))
    if "mat" in G:   # clouds are lifted out of the wet sky wash, not cut out: they belong to the sky
        from ..gbuf import MAT
        sky |= np.isin(G["mat"], [MAT["sky"], MAT["cloud"]]) & (yy < hor)
    skyf = ndimage.gaussian_filter(sky.astype(np.float32), 2 * sc)
    # -- simplify: broad shapes away from the eye, more drawing where it goes
    T = P.to_r(rgb)
    Ts = focal_blur(T, reg, focal, 5.0 * sc, 1.3 * sc)
    # one wet sky wash (no bands); clouds are their own softer lifted shapes, far hills keep theirs
    if "mat" in G:
        from ..gbuf import MAT as _M
        cl = np.isin(G["mat"], [_M["cloud"]]) & sky
        pure = sky & ~cl & (G["layer"] == 1) if "layer" in G else sky & ~cl
        # the wide blur only melts the drawn sky's small banding steps; drawn cloud masses (big value steps) keep
        # their shape as soft wet-in-wet edges
        rp = np.where(pure, -7, reg)
        wide, soft = region_blur(Ts, rp, 12 * sc), region_blur(Ts, rp, 3 * sc)
        dv = np.abs(lum(soft) - lum(wide))
        keep = smoothstep(.02, .06, ndimage.gaussian_filter(dv, 2 * sc))[..., None]
        Ts = np.where(pure[..., None], wide * (1 - keep) + soft * keep, Ts)
        Ts = np.where(cl[..., None], region_blur(Ts, np.where(cl, -8, reg), 3 * sc), Ts)
    else:
        Ts = np.where(skyf[..., None] > .5, region_blur(Ts, reg, 7 * sc), Ts)
    D = -np.log(np.clip(Ts, .004, 1))
    m = D.mean(-1)
    hue = D / np.maximum(m[..., None], 1e-3)          # density direction (which light the pigment absorbs), mean 1
    hue = region_blur(hue, reg, 2.5 * sc)
    hue = np.maximum(1 + (hue - 1) * knob("wc_chroma", 1.25), .05)   # transparent pigment glows: a touch more chroma
    hue = hue / hue.mean(-1, keepdims=True)
    m = m * knob("wc_lift", .92)                      # storybook washes stay a little lighter than the drawn colours
    if "depth" in G and knob("wc_aerial", 1) > 0:
        # aerial perspective the watercolourist's way: far washes thinner and cooler, the subject keeps full strength
        far = np.clip((G["depth"] - .45) / .5, 0, 1) * (obj == 0) * (1 - focal) * (1 - skyf)
        m = m * (1 - .3 * far)
        hue = hue * (1 - .25 * far[..., None]) + (COOL / COOL.mean()) * .25 * far[..., None]
    lightv = G["lightmap"] if "lightmap" in G else np.nan_to_num(G.get("light", np.full((H, W), np.nan)), nan=.6)
    # -- 2. reserved whites: very light pixels, the lit tops of things in focus
    white = (m < .07) | ((lightv > .88) & (m < .22) & (focal > .5) & (obj > 0))
    if _EXP.get("md_wc", "0") != "0":
        # (wave 19 media, md_wc; R18 watercolour, media.md W1, X4) the paper is the lightest value and is decided
        # first: the lightest md_wcres (.15) of the picture by the value plan stays paper (Homer's Market Scene measures
        # .17; target 10-25%), with hard dry edges. Small flecks merge away (a reserve is a shape, not speckle).
        # A reserve is a whole shape: a wash region (or object part) is kept white when most of it is that light; the
        # reserve only stops the FIRST wash - the shadow glazes still cross it (folds on a white cloth, snow shadows).
        q = float(np.quantile(m, float(_EXP.get("md_wcres", .15))))
        px = (m <= q) & (m < .45)
        key = reg.astype(np.int64) * 4096 + obj.astype(np.int64)
        u, inv = np.unique(key, return_inverse=True)
        inv = inv.reshape(key.shape)
        frac = np.bincount(inv.ravel(), weights=px.ravel().astype(np.float64)) / np.maximum(np.bincount(inv.ravel()), 1)
        res = (frac > .6)[inv]
        if "mat" in G:
            # a backdrop is reserved only where its material IS the light (sky, cloud, snow, water, a flame / light);
            # a light patch of a studio wall is a wash (a reserved crescent behind a head reads as a hole)
            from ..gbuf import MAT as _M2
            okm = np.isin(G["mat"], [_M2[n] for n in ("sky", "cloud", "snow", "water", "ice", "light", "flame")])
            res &= (obj > 0) | okm
        res = ndimage.binary_opening(res, iterations=int(2 * sc) + 1)
    else:
        res = np.zeros(m.shape, bool)
    white = ndimage.binary_opening(white, iterations=1)
    keepw = 1 - ndimage.gaussian_filter(white.astype(np.float32), .8 * sc)
    keep0 = keepw * (1 - ndimage.gaussian_filter(res.astype(np.float32), .8 * sc))
    if res.any():
        trace.append("paint: watercolour reserves %.0f%% paper by value (md_wc)" % (100 * (res | white).mean()))
    # -- 3. first wash = the local colour. A painter lays each shape's body colour flat (its middle tone), lighter
    # where the light hits; the shadow shapes come later as glazes. Objects: two flat values; background: one
    # graded wash (skies and fields are graded, not banded).
    q50 = np.zeros_like(m)
    q15 = np.zeros_like(m)
    stp = np.zeros_like(m)
    for l in np.unique(reg):
        mm = reg == l
        v = m[mm]
        a50, a15, a92 = np.percentile(v, (45, 12, 92))
        q50[mm], q15[mm] = a50, a15
        stp[mm] = np.clip((a92 - a50) / 2.2, .12, .45)
    isobj = obj > 0
    nzw = (PP.fbm(H, W, 18 * sc, rng, 3) - .5) * .1
    lit = (m + nzw) < (q50 - .35 * (q50 - q15))
    w_obj = np.where(lit, q15 + .3 * (q50 - q15), q50)
    w_obj = np.minimum(w_obj, m + .05)
    w_bg = region_blur(np.minimum(m, q50 + .5 * stp), reg, 4 * sc)
    w0 = np.where(isobj, w_obj, w_bg)
    if lake is not None:   # the lake is laid in one go: the designed reflection IS the wash (no glazes cut it into cells)
        w0 = np.where(lake[1], region_blur(m, reg, 1.0 * sc), w0)
    # lost edges: away from the eye neighbouring washes run into each other (painted wet against wet)
    lost = np.clip(1 - focal * 2.2, 0, 1) * (1 - skyf)
    w0 = w0 * (1 - lost) + ndimage.gaussian_filter(w0, 3.5 * sc) * lost
    hue = hue * (1 - lost[..., None]) + np.stack([ndimage.gaussian_filter(hue[..., c], 3.5 * sc) for c in range(3)], -1) * lost[..., None]
    r = np.maximum(m - w0, 0)
    if lake is not None:
        r = np.where(lake[1], 0, r)
    rn = np.where(isobj, r / stp, r / .2) * (1 - skyf)      # residual in glaze steps (objects: their own range)
    stp = np.where(isobj, stp, .2)
    paper_h = PP.cold_press(H, W, rng, scale=sc)
    # uneven flow: the wash pools and thins (broad), the brush leaves drier and wetter patches (mid), and a few hard
    # drying marks where a wetter patch crept into a drier one
    f_mid = PP.fbm(H, W, 22 * sc, rng, 3)
    flow = (.8 + .4 * PP.fbm(H, W, 80 * sc, rng, 3)) * (.78 + .44 * f_mid)
    flow *= 1 + .18 * smoothstep(.6, .63, PP.fbm(H, W, 40 * sc, rng, 4))
    if lake is not None:   # one smooth wash on the lake: the brush's flow evens out (no drying marks, no patches)
        lk = ndimage.gaussian_filter(lake[1].astype(np.float32), 2 * sc)
        flow = flow * (1 - lk) + (.95 + .1 * PP.fbm(H, W, 120 * sc, rng, 2)) * lk
    # every wash region pools pigment along its own boundary (dry paper): a dark rim just inside each shape
    rb = boundaries(reg, 1)
    edist = ndimage.distance_transform_edt(~rb)
    # ... weighted by the value / colour step across it: a k-means seam inside a flat field is not a painted edge
    gm = np.hypot(*np.gradient(ndimage.gaussian_filter(m, 1.5 * sc))) * sc
    gm = ndimage.maximum_filter(gm, size=int(3 * sc) + 1)
    con = np.where(obj > 0, 1.0, smoothstep(.006, .03, gm))
    # tiny wet areas (reflection ripples, specks) do not pool: a painter lays them inside one wash
    big = np.zeros((H, W), bool)
    amin = .004 * H * W
    for l in np.unique(reg):
        if l > 0 and l < 1_000_000:
            big |= reg == l          # objects always keep their pooled edge
            continue
        lab, n = ndimage.label(reg == l)
        if n:
            sizes = ndimage.sum(np.ones_like(lab), lab, index=np.arange(1, n + 1))
            ok = np.zeros(n + 1, bool)
            ok[1:] = sizes >= amin
            big |= ok[lab]
    big = ndimage.binary_erosion(big, iterations=1) | (obj > 0)
    con = con * ndimage.gaussian_filter(big.astype(np.float32), 1.5 * sc)
    Ereg = np.exp(-edist / (1.6 * sc)) * (1 - skyf) * (.35 + .65 * focal) * con
    R = np.broadcast_to(P.to_r(PAPER), (H, W, 3)).copy()
    # -- 1. pencil underdrawing
    if knob("wc_pencil", 1) > 0:
        ob = boundaries(obj, 1) & (obj > 0) & (skyf < .5)      # no pencil round clouds / the sun: they are lifted, not drawn
        brk = PP.fbm(H, W, 9 * sc, rng, 2) > .42
        line = ob & brk
        line = ndimage.gaussian_filter(line.astype(np.float32), .45 * sc)
        a = .3 * np.clip(focal * 1.4, 0, 1)
        R = R * (1 - a * line)[..., None] * np.array([1, 1, 1.01])
    # -- vignette: the painted area is a hand-made shape, the subject always inside it
    vig = np.ones((H, W), np.float32)
    if knob("wc_vignette", 1) > 0:
        dk = PP.deckle(H, W, rng, margin=.035, rough=.035)
        vig = np.maximum(dk, np.clip(focal * 2 - .6, 0, 1) * (obj > 0))
        vig = ndimage.gaussian_filter(vig, 1.2 * sc)
    # -- separate wet areas: a hairline between neighbouring shapes in focus (each object painted on its own)
    sep = boundaries(obj, 1) & (focal > .45) & (skyf < .5)
    sepf = 1 - .55 * ndimage.gaussian_filter(sep.astype(np.float32), .5 * sc)

    def wetedge(Mb, soft_lo, soft_hi):
        s = ndimage.gaussian_filter(Mb, soft_hi) * focal + ndimage.gaussian_filter(Mb, soft_lo) * (1 - focal)
        s = s * (1 - skyf) + ndimage.gaussian_filter(Mb, 6 * sc) * skyf     # wet-in-wet sky: every edge soft
        E = np.clip(s - ndimage.gaussian_filter(s, 1.8 * sc), 0, 1) * (1 - skyf)
        return s, E

    def gran(k, h):
        blue = np.clip((h[..., 0] - h[..., 2]) * .8, 0, 1)    # absorbs red = a blue / violet pigment granulates
        g = knob("wc_gran", 1) * (.18 + .12 * k + .3 * blue)
        return 1 + g * (.5 - paper_h) * 2

    # wash layer
    Mb = (w0 > .004).astype(np.float32)
    s0, E0 = wetedge(Mb, 2.5 * sc, .7 * sc)
    x0 = w0 * s0 * keep0 * sepf * flow * (1 + 1.2 * E0 + .9 * Ereg) * gran(0, hue) * vig
    if knob("wc_dry", 1) > 0:
        # dry brush on the ground: a wash dragged quickly over rough paper skips the tooth's peaks (sparkle of white)
        grd = (obj == 0) & ~sky & (yy > hor)
        if lake is not None:
            grd &= ~lake[1]
        drag = smoothstep(.55, .75, PP.fbm(H, W, 45 * sc, rng, 3)) * (1 - focal) * grd
        x0 = x0 * (1 - drag * smoothstep(.62, .8, paper_h))
    if knob("wc_bloom", 1) > 0 and sky.mean() > .08:
        x0 = _blooms(x0, sky, rng, H, W, sc)
    warm = hue * .92 + np.array([.7, 1.0, 1.4], np.float32) * .08          # the light wash leans warm
    if knob("wc_charge", 1) > 0:
        # charging: a second pigment dropped into the wet wash mingles in soft drifts - warm here, cool there
        ch = (PP.fbm(H, W, 90 * sc, rng, 2) - .5) * 2 * knob("wc_charge", 1) * .45
        warm = warm + ch[..., None] * np.array([-.35, .05, .3], np.float32) * (1 - .6 * focal)[..., None]
        warm = np.maximum(warm, .05)
    R = _glaze(R, warm, x0)
    if lake is not None:
        # ripples: a few darker wet-on-dry strokes (Rainey), in the lake's own cooled colour
        rip = lake[2]["ripple"]
        R = _glaze(R, hue * .9 + cool_h() * .1, rip * np.clip(m, .15, .6) * .7 * vig)
    # glazes
    nl = int(knob("wc_layers", 3))
    step = knob("wc_step", .24)
    cool = COOL / COOL.mean()
    for k in range(1, nl + 1):
        amp = .12 + .3 * (1 - focal)
        nz = (PP.fbm(H, W, 34 * sc, rng, 3) - .5) * 2 * amp
        Mb = ((rn + nz) > (k - .5)).astype(np.float32)
        Mb = ndimage.binary_opening(Mb > 0, iterations=1).astype(np.float32)
        if Mb.sum() < 30:
            break
        s, E = wetedge(Mb, (2.0 + k) * sc, .6 * sc)
        dens = stp if k < nl else region_blur(np.clip(rn - (k - 1), .5, 10) * stp, reg, 2.5 * sc)
        x = dens * s * (1 + (1.6 + .3 * k) * E) * flow * gran(k, hue) * vig * keepw
        hk = hue * (1 - .07 * k) + cool * .07 * k                          # shadow glazes lean cool
        R = _glaze(R, hk, x)
        if _EXP.get("wc_debug"):
            DBG.append((r.copy(), Mb.copy(), s.copy(), x.copy()))
    if lake is not None:
        # glints: paper left white on the light path (Rainey: "leave paper white for glints")
        g = (lake[2]["glint"] * vig)[..., None]
        R = R * (1 - g) + P.to_r(PAPER) * g
    if _EXP.get("md_wc", "0") != "0":
        # (md_wc, media.md W4 / Holmes) the honey pass: the darkest 2.5% of the value plan, near the eye, gets a last
        # thick wet-on-dry glaze with a hard edge - the contact shadows and the darkest accents, painted last
        dq = float(np.quantile(m[vig > .5], .975)) if (vig > .5).any() else 9.0
        hon = ((m >= dq) & (focal > .25)).astype(np.float32)
        hon = ndimage.binary_opening(hon > 0, iterations=1).astype(np.float32)
        if hon.sum() > 10:
            sH, EH = wetedge(hon, .6 * sc, .5 * sc)
            R = _glaze(R, hue * .85 + cool * .15, .55 * sH * (1 + 1.5 * EH) * vig)
    # -- paper tooth under raking light, pigment-dark valleys already from granulation
    R = R * PP.relief(paper_h, strength=1.3 * sc)[..., None]
    out = P.to_rgb(R)
    trace.append("paint: watercolour (%d glazes over a first wash, reserved whites, wet-in-wet sky, edge darkening, granulation)" % nl)
    return out


DBG = []


def cool_h():
    return COOL / COOL.mean()


def _glaze(R, hue, x):
    """lay a glaze whose density direction is `hue` (mean 1) and density x (HxW) over R, Kubelka-Munk transparent"""
    # a unit-thickness pigment with density .5 along hue; thickness scales it
    c = np.exp(-hue)
    K, S = P.pigment_from(c, opacity=.1)
    Rl, Tl = P.layer(K, S, x[..., None])
    return P.over(Rl, Tl, R)


def _blooms(x0, sky, rng, H, W, sc):
    """wet-in-wet blooms (backruns): water creeping back into a drying wash pushes pigment to a cauliflower rim"""
    ys, xs = np.nonzero(sky)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nz = PP.fbm(H, W, 7 * sc, rng, 4)
    for _ in range(rng.integers(1, 3)):
        i = rng.integers(len(ys))
        cy, cx = ys[i], xs[i]
        rad = rng.uniform(22, 48) * sc
        d = np.hypot(yy - cy, (xx - cx) * .7) / rad + (nz - .5) * 1.4
        B = (d < 1).astype(np.float32) * sky
        if B.sum() < 50:
            continue
        rim = np.clip(ndimage.gaussian_filter(B, .8 * sc) - ndimage.gaussian_filter(B, 3 * sc), 0, 1)
        inner = ndimage.gaussian_filter(B, 2 * sc)
        x0 = x0 * (1 - .35 * inner) * (1 + 1.6 * rim)
    return x0
