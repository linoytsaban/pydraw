"""Material ramps (wave 14, craft2): the finishing palette chosen like a pixel artist chooses one.

A pixel artist does not pick the picture's colours by nearest RGB from a fixed chart. Each material (a horse's coat, a
dress, the meadow, the sand, the far hills) gets its own RAMP - a short ladder of shades of its own colour, darker
steps drifting cool, lighter steps drifting warm - and every pixel of that material is painted with a step of its own
ramp, chosen by VALUE. The picture's palette is the union of the ramps, with near-identical steps shared between ramps
so the whole picture stays one limited palette.

The old snap (pixelart.nearest onto a generated 15-hue chart, then one median cut per backdrop / subject group) chose
each pixel's colour with no idea which material it belonged to, so a lit chestnut coat landed on an olive chart entry,
darkened sand on a skin tan, and a value plan (a darker ground mass behind a light subject) came back as a foreign hue.

  groups    where a colour comes from: each object (each material part of a figure), the backdrop, and all small
            objects pooled. Inside a group, colours are split into hue FAMILIES (k-means in OKLab with value down-weighted,
            farthest-point seeds so a few red flowers in a meadow keep their own family).
  ramps     each family is quantized along VALUE only (1D k-means on OKLab L, step >= ~.05): a pixel keeps its family's hue
            and moves at most half a step in value - the band order and the value plan survive by construction. A family
            that already is a few flat cel bands keeps them exactly.
  budget    all ramp steps are pooled and the closest pair merges (into the heavier colour) until the picture fits the
            colour budget (ncol, default 48). A merge across families is only allowed between near-identical colours or
            within one hue family; two steps of one ramp never merge (that would erase a value step). Subject steps
            weigh more, so the backdrop gives up its shades first.

Knob (PYDRAW_EXP): mramp=0 restores the old chart snap + split median cut. mr_step (OKLab L step, .05), mr_hue (max hue
difference in degrees for a cross-family merge, 22).
Pure numpy; no learned anything.
"""
import math
import os
import numpy as np

_EXP = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)


OFF_BY_DEFAULT = {"gdither", "mr_coatall", "mr_still", "mr_stillsmooth", "md_pxramp", "md_pxvsep", "md_pxwall"}   # round 1: checker bands between neighbouring backdrop steps - too subtle to read at 192 px


def on(name="mramp"):
    if _EXP.get("craft", "1") == "0":
        return False
    if name == "mr_still" and _EXP.get("md_pxramp", "0") != "0":
        return True   # wave 19 media (md_pxramp): the still-life painter's pixel hook runs snap_plain's md_pxramp branch
    return _EXP.get(name, "0" if name in OFF_BY_DEFAULT else "1") != "0"


def LOOK_CLEAN():
    return _EXP.get("look", "clean") == "clean"


def knob(name, default):
    try:
        return float(_EXP.get(name, default))
    except ValueError:
        return default


# ------------------------------------------------------------------ OKLab
def _lin(c):
    c = c / 255.0
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def _gam(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055) * 255


def to_lab(X):
    r, g, b = _lin(np.asarray(X, float)).T
    l = .4122214708 * r + .5363325363 * g + .0514459929 * b
    m = .2119034982 * r + .6806995451 * g + .1073969566 * b
    s = .0883024619 * r + .2817188376 * g + .6299787005 * b
    l, m, s = np.cbrt(l), np.cbrt(m), np.cbrt(s)
    return np.stack([.2104542553 * l + .7936177850 * m - .0040720468 * s,
                     1.9779984951 * l - 2.4285922050 * m + .4505937099 * s,
                     .0259040371 * l + .7827717662 * m - .8086757660 * s], -1)


def to_rgb(Y):
    L, a, b = np.asarray(Y, float).T
    l = (L + .3963377774 * a + .2158037573 * b) ** 3
    m = (L - .1055613458 * a - .0638541728 * b) ** 3
    s = (L - .0894841775 * a - 1.2914855480 * b) ** 3
    r = 4.0767416621 * l - 3.3077085059 * m + .2309699292 * s
    g = -1.2684380046 * l + 2.6097574011 * m - .3413193965 * s
    bb = -.0041960863 * l - .7034186147 * m + 1.7076147010 * s
    return np.stack([_gam(r), _gam(g), _gam(bb)], -1)


def _hue(ab):
    return np.degrees(np.arctan2(ab[..., 1], ab[..., 0])) % 360


def _chroma(ab):
    return np.hypot(ab[..., 0], ab[..., 1])


# ------------------------------------------------------------------ families inside a group
def _families(Z, w, kmax):
    """hue families: k-means on (L * .35, a, b), farthest-point seeds (weighted), then families whose hue / chroma
    agree are joined. -> labels (N,)"""
    F = Z * np.array([.35, 1, 1])
    if on("mr_dark"):
        # (r3) dark colours: hue / chroma differences count relatively (a navy facade vs the night sky)
        F[:, 1:] = F[:, 1:] / np.clip(Z[:, :1] / .5, .45, 1)
    n = len(F)
    if n == 0:
        return np.zeros(0, int)
    k = int(max(1, min(kmax, n)))
    mu = (F * w[:, None]).sum(0) / w.sum()
    C = [F[np.argmin(((F - mu) ** 2).sum(1))]]
    d = ((F - C[0]) ** 2).sum(1)
    for _ in range(k - 1):
        far = d >= knob("mr_seed", .0003)
        if not far.any():
            break   # nothing left that is clearly another colour
        j = int(np.argmax(np.where(far, d * w ** .25, -1)))   # (r3) minority colours (a faint barn in fog) seed a family
        C.append(F[j])
        d = np.minimum(d, ((F - F[j]) ** 2).sum(1))
    C = np.array(C)
    for _ in range(10):
        lab = ((F[:, None, :] - C[None]) ** 2).sum(-1).argmin(1)
        for j in range(len(C)):
            m = lab == j
            if m.any():
                C[j] = (F[m] * w[m, None]).sum(0) / w[m].sum()
    lab = ((F[:, None, :] - C[None]) ** 2).sum(-1).argmin(1)
    # join families of one material: same hue (or both near-neutral) and similar chroma
    hue_lim = knob("mr_fam", 18.0)
    par = list(range(len(C)))

    def root(i):
        while par[i] != i:
            i = par[i]
        return i
    ab = C[:, 1:]   # (already darkness-scaled under mr_dark)
    ch, hu = _chroma(ab), _hue(ab)
    for i in range(len(C)):
        for j in range(i + 1, len(C)):
            neutral = ch[i] < knob("mr_neutral", .014) and ch[j] < knob("mr_neutral", .014)
            dh = abs(((hu[i] - hu[j] + 180) % 360) - 180)
            same = neutral or (ch[i] >= knob("mr_neutral", .014) and ch[j] >= knob("mr_neutral", .014) and dh < hue_lim and
                               max(ch[i], ch[j]) / max(1e-4, min(ch[i], ch[j])) < 2.2)
            if same:
                par[root(j)] = root(i)
    r = np.array([root(i) for i in range(len(C))])
    return r[lab]


def _ramp(Zf, w, step, bgn=5, tex=0.0):
    """value steps of one family: -> (centres (n,3) Lab, labels). The step count follows the family's value span (one
    step per ~`step` of OKLab L) but never drops a significant drawn colour (a wallpaper's second stripe, a plank's
    seam: >= 4% of the family) - those are features, not noise. Clustering is in (2L, a, b): value first, the
    family's own small hue / chroma differences second. Few distinct colours -> kept exactly."""
    L = Zf[:, 0]
    span = float(np.percentile(L, 97) - np.percentile(L, 3)) if len(L) > 8 else float(L.max() - L.min())
    textured = tex > knob("mr_tex", .00004)
    is_bg = step > .06
    if is_bg and bgn <= 3:
        textured = False   # a studio backdrop's stepped glow is not a pattern
    if textured and step > .06:
        step = knob("mr_texstep", .035)   # (r3) a patterned backdrop (wallpaper stripes, planks) keeps its pattern's shades
    n_val = int(np.ceil(span / step) + 1)
    if is_bg and not textured:
        n_val = min(n_val, int(bgn))   # a smooth backdrop mass: a few clear values (texture keeps its marks)
    # (r3, knob mr_chroma) a glow is a change of colour more than of value: the fire's warm light on a wall, the sun's
    # halo. The family's chroma span buys extra steps, so the tint is not averaged away inside one value step.
    if on("mr_chroma"):
        cc = np.hypot(Zf[:, 1], Zf[:, 2])
        cspan = float(np.percentile(cc, 97) - np.percentile(cc, 3)) if len(cc) > 8 else float(cc.max() - cc.min())
        n_val += int(cspan / knob("mr_cstep", .02))
    sig = w >= max(4.0, knob("mr_sig", .04) * w.sum())
    n = int(np.clip(max(n_val, int(sig.sum())), 1, 12 if (textured and w.sum() > 4000) else 8))   # (r3) a big patterned mass may need more shades
    if is_bg and bgn <= 3:
        n = min(n, int(bgn))   # the studio spotlight stays 3 values
    if len(Zf) <= n:
        return Zf.copy(), np.arange(len(Zf))
    GW = np.array([2.0, knob("mr_cw", 2.5), knob("mr_cw", 2.5)]) if on("mr_chroma") else np.array([2.0, 1, 1])
    G = Zf * GW
    if on("mr_dark"):
        G[:, 1:] = G[:, 1:] / np.clip(Zf[:, :1] / .5, .45, 1)
    # seeds: the significant colours by weight, then farthest points
    order = np.argsort(-w)
    sigi = [i for i in order if sig[i]][:n] or [order[0]]
    C = [G[i] for i in sigi]          # every significant drawn colour seeds its own step (a wallpaper's two stripes)
    d = np.min([((G - c) ** 2).sum(1) for c in C], 0)
    for _ in range(n - len(C)):
        j = int(np.argmax(d * np.sqrt(w)))
        if d[j] < 1e-6:
            break
        C.append(G[j])
        d = np.minimum(d, ((G - G[j]) ** 2).sum(1))
    C = np.array(C)
    for _ in range(12):
        lab = ((G[:, None, :] - C[None]) ** 2).sum(-1).argmin(1)
        for j in range(len(C)):
            m = lab == j
            if m.any():
                C[j] = (G[m] * w[m, None]).sum(0) / w[m].sum()
    lab = ((G[:, None, :] - C[None]) ** 2).sum(-1).argmin(1)
    used, lab = np.unique(lab, return_inverse=True)
    lab = lab.ravel()
    C = np.array([(Zf[lab == j] * w[lab == j, None]).sum(0) / w[lab == j].sum() for j in range(len(used))])
    if on("mr_gap") and not textured:
        # (knob mr_gap) neighbouring steps closer than ~.6 of a step in value and of the same colour are one step: a
        # smooth gradient split into thin rings of near-equal value is banding, not a ramp (a pixel artist gives a
        # backdrop 2-4 clear values). Steps that differ in colour (a wallpaper's second stripe) stay.
        Wc = np.bincount(lab, weights=w, minlength=len(C))
        while len(C) > 1:
            o = np.argsort(C[:, 0])
            dl = np.diff(C[o, 0])
            dab = np.hypot(*(np.diff(C[o, 1:], axis=0).T))
            ok = (dl < step * knob("mr_gapk", .4)) & (dab < .018)
            if not ok.any():
                break
            k = int(np.argmin(np.where(ok, dl, np.inf)))
            i, j = o[k], o[k + 1]
            C[i] = (C[i] * Wc[i] + C[j] * Wc[j]) / max(1e-9, Wc[i] + Wc[j])
            Wc[i] += Wc[j]
            lab = np.where(lab == j, i, lab)
            keep = np.arange(len(C)) != j
            remap = np.cumsum(keep) - 1
            C, Wc, lab = C[keep], Wc[keep], remap[lab]
    return C, lab


# light temperature by time / weather (OKLab hues): (warm target of the lit steps, cool target of the shadow steps,
# max hue turn in degrees, mid-tone chroma lift)
LIGHT = {"day": (95.0, 275.0, 6.0, .15), "sunset": (65.0, 305.0, 7.0, .12), "dawn": (75.0, 300.0, 8.0, .12),
         "night": (235.0, 270.0, 6.0, .06), "dull": (95.0, 260.0, 3.0, .06)}


def light_of(cv):
    """(knob mr_light) which light the picture is in, for the ramps' temperature: day / sunset / dawn / night / dull
    (fog, mist, rain, overcast, snowfall: soft light, small shifts). Explicit weather words beat the time of day."""
    if cv is None or not on("mr_light"):
        return "day"
    sc = getattr(cv, "scene", None) or {}
    words = " ".join(str(sc.get(k) or "") for k in ("weather", "text")).lower()
    t = getattr(cv, "time", "day") or "day"
    if t == "night" or "night" in words:
        return "night"
    if any(w in words for w in ("fog", "mist", "haze", "overcast", "rain", "storm", "drizzle", "snowing", "gloom")):
        return "dull"
    if "dawn" in words or "sunrise" in words:
        return "dawn"
    if t == "sunset" or any(w in words for w in ("sunset", "dusk", "golden hour")):
        return "sunset"
    return "day"


def _shape(c, light="day", skin=False):
    """(knob mr_shape = strength, default 1) a ramp built like a pixel artist builds one: saturation peaks in the mid
    tones (x1.15 at the middle step, none at the ends), the lighter steps lean a little toward the light's colour and the
    darker ones toward the shadow's (day: yellow / blue-violet; sunset: orange / violet, stronger; night: both cool;
    fog / rain: a whisper) - a few degrees, the material stays itself."""
    k = knob("mr_shape", 1.0)
    if k <= 0 or len(c) < 2:
        return c
    warm, cool, deg, lift = LIGHT.get(light, LIGHT["day"])
    if skin:
        lift, deg = 0.0, deg * .5   # (knob mr_skin) skin keeps its drawn warmth: a saturation lift turns faces orange
    c = c.copy()
    L = c[:, 0]
    lo, hi = L.min(), L.max()
    if hi - lo < .04:
        return c
    t = (L - lo) / (hi - lo)                      # 0 darkest .. 1 lightest
    ch = _chroma(c[:, 1:])
    hu = _hue(c[:, 1:])
    g = np.clip((ch - .02) / .04, 0, 1)            # near-neutrals stay neutral
    ch2 = ch * (1 + lift * k * g * (1 - np.abs(2 * t - 1)))
    tgt = np.where(t > .5, warm, cool)
    amt = np.abs(2 * t - 1) * deg * k * g
    if on("mr_blues"):
        # (r3, knob mr_blues) blues and violets are already the cool colours: their shadows are not pushed further
        # toward violet (a blue window sky went violet) and their lights are not pushed toward yellow (no green skies)
        blue = (hu > 200) & (hu < 330)
        amt = np.where(blue, 0.0, amt)
    if light == "night":
        amt = np.where(t > .5, 0.0, amt)   # (r3) night: lit steps keep their hue (lamp / fire / window light is warm)
    d = ((tgt - hu + 180) % 360) - 180
    hu2 = np.radians(hu + np.clip(d, -amt, amt))
    c[:, 1], c[:, 2] = ch2 * np.cos(hu2), ch2 * np.sin(hu2)
    return c


# ------------------------------------------------------------------ the snap
def snap(A, I, cv, trace, colors=48, subj=None, vsep=True):
    """A: (H,W,3) float pre-snap picture, I: object ids. -> A snapped to material ramps (one limited palette).
    subj: the subject ids when cv cannot say (the still-life painter's buffers); vsep=False skips the vkeep ring move."""
    H, W, _ = A.shape
    X = np.clip(A.reshape(-1, 3), 0, 255)
    sm = getattr(cv, "sky_mask", None)
    if sm is not None and on("mr_skysat"):
        # (r3, knob mr_skysat) the skies lane re-paints the plain sky later as bands 1.15x more saturated than its
        # gradient (atmos.sky_ramp); the sky's other pixels (the sun's halo, glows, rays) get the same lift here, or the
        # halo is left as a greyish ring on a richer sky (a "hollow" sun)
        smf = np.asarray(sm, bool).reshape(-1)
        g = X[smf].mean(-1, keepdims=True)
        X = X.copy()
        X[smf] = np.clip(g + (X[smf] - g) * 1.15, 0, 255)
    Ii = I.reshape(-1)
    P = getattr(cv, "part", None)
    Pi = np.asarray(P, np.int64).reshape(-1) if P is not None else np.zeros(len(Ii), np.int64)
    Pi = np.where(Pi >= 100, 100, Pi)   # drawn marks of a figure (eyes, buttons): one small group per object
    # unique colours with counts per (group) -> work on colour histograms (fast, deterministic)
    if subj is None:
        try:
            from .craft import _subject_ids
            subj, _ = _subject_ids(cv)
        except Exception:
            subj = set()
    gkey = Ii * 1000 + Pi
    gk, ginv, gcnt = np.unique(gkey, return_inverse=True, return_counts=True)
    ginv = ginv.ravel()
    small = gcnt < max(24, H * W * .0015)
    gid = np.where(small[ginv], -1, ginv)          # small objects pooled into one group (-1)
    Z = to_lab(X)
    from scipy import ndimage as _nd
    _Lg = Z[:, 0].reshape(H, W)
    _mu = _nd.uniform_filter(_Lg, 3)
    LV = np.maximum(_nd.uniform_filter(_Lg * _Lg, 3) - _mu * _mu, 0).reshape(-1)   # local value variance (texture)
    step = knob("mr_step", .05)
    light = light_of(cv)
    # (knob mr_studio) a studio backdrop is a graphic spotlight: 3 values (disc, falloff, dark corners), not a 5-step glow
    bgn = int(knob("mr_bgn", 8))   # r3: no general cap (it swallowed sun discs and glows); studio only
    if getattr(cv, "place", None) == "studio" and on("mr_studio"):
        bgn = min(bgn, 3)
    skyfill = None
    if light in ("night", "dull") and on("mr_skyfill"):
        # (r7, knob mr_skyfill) in low light the sky and what stands against it (a rain-night skyline) are drawn in nearly
        # the same navy: the sky is found as the smooth region flooding down from the top edge (it stops at a facade's
        # edge) and gets ramps of its own, so it can give way (see _night_ground)
        skyfill = _flood_top(Z.reshape(H, W, 3), Ii.reshape(H, W) == 0, knob("mr_filltol", .02)).reshape(-1)
        if skyfill.sum() > H * W * .05:
            gid = np.where(skyfill, -2, gid)
        else:
            skyfill = None
    sky_fams = set()
    steps = []          # [L, a, b, weight, family_uid]
    pix_step = np.full(len(X), -1, np.int64)
    fam_uid = 0
    for g in np.unique(gid):
        m = gid == g
        idx = np.nonzero(m)[0]
        Xi = np.round(X[idx]).astype(np.int64)
        key = (Xi[:, 0] << 16) | (Xi[:, 1] << 8) | Xi[:, 2]
        uk, uinv, ucnt = np.unique(key, return_inverse=True, return_counts=True)
        uinv = uinv.ravel()
        ZU = Z[idx[np.unique(uinv, return_index=True)[1]]]
        wU = ucnt.astype(float)
        LVU = np.bincount(uinv, weights=LV[idx], minlength=len(uk)) / np.maximum(ucnt, 1)
        oid = int(gk[g] // 1000) if g >= 0 else -1
        issubj = g >= 0 and oid in subj and oid != 0
        if issubj:
            wU = wU * 3.0
        kmax = int(knob("mr_kbg", 20)) if (g >= 0 and oid == 0) else (10 if g < 0 else 6)
        if g >= 0 and oid == 0 and bgn <= 3:
            kmax = 2   # (mr_studio) a studio backdrop is one or two materials: its glow is a value plan, not new colours
        fam = _families(ZU, wU, kmax)
        gbase = len(steps)
        ustep_all = np.full(len(ZU), -1, np.int64)
        for f in np.unique(fam):
            fm = fam == f
            tex = float((LVU[fm] * wU[fm]).sum() / max(1e-9, wU[fm].sum()))
            c, lab = _ramp(ZU[fm], wU[fm], knob("mr_bgstep", .065) if (g >= 0 and oid == 0) else step, bgn, tex)
            base = len(steps)
            ids_f = np.nonzero(fm)[0]
            c = _shape(c, light, skin=(g >= 0 and int(gk[g] % 1000) == 14 and on("mr_skin")))
            for j in range(len(c)):
                steps.append([c[j, 0], c[j, 1], c[j, 2], wU[fm][lab == j].sum(), fam_uid, float(issubj)])
            ustep_all[ids_f] = base + lab
            if g == -2:
                sky_fams.add(fam_uid)
            fam_uid += 1
        pix_step[idx] = ustep_all[uinv]
        if g >= 0 and oid > 0 and on("mr_coat") and (_creature(cv, oid) or on("mr_coatall")):
            _coat(steps, gbase, len(steps))
    S = np.array(steps, float)
    n0 = len(S)
    if light in ("night", "dull") and on("mr_nightsky"):
        S = _night_ground(S, pix_step, Ii, cv, H, W, trace, sky_fams)
    S0 = S.copy()
    if vsep and on("vkeep") and subj and not (light == "night" and on("vk_night")):   # (r3) the night keeps its own plan: lights vs dark
        S = _vsep(S, pix_step, Z[:, 0], Ii, subj, cv, H, W, trace)
    rep = _budget(S, colors)
    S2 = S[rep]
    if on("gdither"):
        pix_step = _gdither(pix_step, S0, Z[:, 0], Ii, cv, H, W, trace)
    out = to_rgb(S2[:, :3])[pix_step]
    if light in ("night", "dull") and on("mr_speck"):
        out = _mute_specks(out, S2[pix_step], Ii, H, W, trace)
    out = np.round(np.clip(out, 0, 255))
    trace.append("ramps: %d material ramps (%s light), %d steps -> %d palette colours" % (fam_uid, light, n0, len(np.unique(rep))))
    return out.reshape(H, W, 3)


def _gdither(pix_step, S, L, Ii, cv, H, W, trace):
    """(knob gdither; gd_w = half width of the dither zone as a fraction of the step, .16) dither only where it helps:
    on a SMOOTH backdrop gradient (a studio backdrop's falloff, a lawn darkening toward the front, still water) the
    border between two neighbouring steps of one ramp becomes a 1-px checker band instead of a hard contour line - the
    way a pixel artist blends two shades of a gradient. Flat forms, textured ground, objects and the sky (skies lane:
    sky_dither) are never dithered."""
    from scipy import ndimage
    Lg = L.reshape(H, W)
    bg = (Ii.reshape(H, W) == 0)
    sky = getattr(cv, "sky_mask", None)
    if sky is not None:
        bg &= ~np.asarray(sky, bool)
    # smooth = little local variation (no texture marks, no edges) over 5x5
    mu = ndimage.uniform_filter(Lg, 5)
    var = ndimage.uniform_filter(Lg * Lg, 5) - mu * mu
    smooth = bg & (var < knob("gd_var", .00012)) & ndimage.binary_erosion(bg, iterations=2)
    if smooth.sum() < 50:
        return pix_step
    fam = S[:, 4].astype(int)
    ps = pix_step.reshape(H, W).copy()
    w = knob("gd_w", .16)
    ys, xs = np.nonzero(smooth)
    st = ps[ys, xs]
    f = fam[st]
    lp = Lg[ys, xs]
    n = 0
    order = {}
    for ff in np.unique(f):
        idx = np.nonzero(fam == ff)[0]
        order[ff] = idx[np.argsort(S[idx, 0])]
    for k in range(len(ys)):
        o = order[f[k]]
        if len(o) < 2:
            continue
        Ls = S[o, 0]
        j = int(np.searchsorted(Ls, lp[k]))
        if j <= 0 or j >= len(o):
            continue
        lo, hi = o[j - 1], o[j]
        if Ls[j] - Ls[j - 1] > .11:
            continue   # not neighbouring shades of a gradient
        t = (lp[k] - Ls[j - 1]) / max(1e-6, Ls[j] - Ls[j - 1])
        if abs(t - .5) < w:
            want = hi if (ys[k] + xs[k]) % 2 else lo
            if ps[ys[k], xs[k]] != want:
                ps[ys[k], xs[k]] = want
                n += 1
    if n:
        trace.append("ramps: %d px of checker dither between neighbouring gradient steps" % n)
    return ps.reshape(-1)


def _flood_top(Zg, bg, tol):
    """the backdrop region reached from the top edge through neighbours whose OKLab colours differ by < tol (sum |d|)"""
    from collections import deque
    H, W = bg.shape
    m = np.zeros((H, W), bool)
    q = deque()
    for x in range(W):
        if bg[0, x]:
            m[0, x] = True
            q.append((0, x))
    D = np.abs(np.diff(Zg, axis=0)).sum(-1)   # (H-1, W): between y and y+1
    E = np.abs(np.diff(Zg, axis=1)).sum(-1)   # (H, W-1)
    while q:
        y, x = q.popleft()
        if y + 1 < H and not m[y + 1, x] and bg[y + 1, x] and D[y, x] < tol:
            m[y + 1, x] = True
            q.append((y + 1, x))
        if y > 0 and not m[y - 1, x] and bg[y - 1, x] and D[y - 1, x] < tol:
            m[y - 1, x] = True
            q.append((y - 1, x))
        if x + 1 < W and not m[y, x + 1] and bg[y, x + 1] and E[y, x] < tol:
            m[y, x + 1] = True
            q.append((y, x + 1))
        if x > 0 and not m[y, x - 1] and bg[y, x - 1] and E[y, x - 1] < tol:
            m[y, x - 1] = True
            q.append((y, x - 1))
    return m


def _mute_specks(out, Sp, Ii, H, W, trace):
    """(knob mr_speck) in low light, lone saturated mid-dark specks in the backdrop (orange dots in the rain) take the
    colour around them: at night colour belongs to the lights and the lit things. Bright specks (stars, lit windows,
    L >= .7) and anything on an object stay."""
    from scipy import ndimage
    O = out.reshape(H, W, 3)
    L = Sp[:, 0].reshape(H, W)
    C = np.hypot(Sp[:, 1], Sp[:, 2]).reshape(H, W)
    key = (np.round(O[..., 0]).astype(np.int64) << 16) | (np.round(O[..., 1]).astype(np.int64) << 8) | np.round(O[..., 2]).astype(np.int64)
    same = np.zeros((H, W), int)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dy or dx:
                same += np.roll(np.roll(key, dy, 0), dx, 1) == key
    # warm or saturated against a calmer surround
    med = np.stack([ndimage.median_filter(O[..., c], 3) for c in range(3)], -1)
    Cm = ndimage.median_filter(C, 3)
    cand = (Ii.reshape(H, W) == 0) & (L < knob("mr_speckL", .5)) & (C > .06) & (C > Cm + .03)
    lab, nl = ndimage.label(cand, structure=np.ones((3, 3)))
    sizes = np.bincount(lab.ravel(), minlength=nl + 1)
    sp = cand & (sizes[lab] <= 4)
    if sp.any():
        O = O.copy()
        O[sp] = med[sp]
        trace.append("ramps: %d lone saturated specks muted in low light" % int(sp.sum()))
    return O.reshape(-1, 3)


def _night_ground(S, pix_step, Ii, cv, H, W, trace, sky_fams=()):
    """(knob mr_nightsky) figure-ground in low light. (1) A night / rain sky that has the same hue, chroma and value as the
    things standing against it (navy facades on a navy rain sky) gives way: its ramp loses half its chroma and steps a
    little darker, so the buildings keep their colour and the sky reads as the dim backdrop it is (the old chart did this by
    accident). (2) Tiny saturated speckle families in the backdrop (a few orange dots in the rain) are muted to the
    backdrop's dimness - saturated accents belong to the lit things; bright specks (stars, lit windows) are kept."""
    fam = S[:, 4].astype(int)
    pf = fam[pix_step]
    bg = Ii == 0
    S = S.copy()
    n1 = n2 = 0
    if sky_fams:
        skypx = np.isin(pf, list(sky_fams))
        rest = ~skypx
        if rest.sum() > 50:
            Zo = S[pix_step[rest], :3]
            for f in sky_fams:
                idx = np.nonzero(fam == f)[0]
                if S[idx, 3].sum() < H * W * .01:
                    continue
                c = np.average(S[idx, :3], axis=0, weights=S[idx, 3])
                near = (np.sqrt((((Zo - c) * np.array([1.6, 1, 1])) ** 2).sum(1)) < .06).mean()
                if near > .1 and np.hypot(c[1], c[2]) > .025:
                    S[idx, 1:3] *= .5
                    S[idx, 0] -= .03
                    n1 += 1
    tot = H * W
    for f in np.unique(pf[bg]):
        m = pf == f
        idx = np.nonzero(fam == f)[0]
        ch = np.hypot(S[idx, 1], S[idx, 2])
        if m.sum() < tot * .003 and (m & bg).sum() == m.sum() and ch.max() > .06 and S[idx, 0].max() < .8:
            S[idx, 1:3] *= .35
            n2 += 1
    if n1 or n2:
        trace.append("ramps: low light - %d sky ramps gave way to the lit things, %d speckle ramps muted" % (n1, n2))
    return S


def _creature(cv, oid):
    it = (getattr(cv, "id_inst", None) or {}).get(oid)
    if it is None:
        return False
    from .craft import PLUSH
    return bool(it.info.get("animal")) or it.concept in PLUSH


def _coat(steps, a, b):
    """(knob mr_coat; mr_coatdeg = 12) a creature's coat is ONE material: its lighter steps stay in the coat's colour
    family - hue within `mr_coatdeg` of the coat's main colour (its heaviest coloured step near the middle value) and
    chroma at least 3/4 of it, so a chestnut's lit back is a lighter chestnut, not khaki / olive, and a lion stays
    tawny instead of going peach. Shadows keep their (cool) drawn hue; markings far from the coat's hue (a mallard's
    green head, a tiger's black stripes) are other materials and are left alone."""
    if b - a < 2:
        return
    St = np.array([s[:4] for s in steps[a:b]], float)
    L, ab, w = St[:, 0], St[:, 1:3], St[:, 3]
    ch, hu = _chroma(ab), _hue(ab)
    col = ch > .035
    if not col.any():
        return
    Lm = np.average(L, weights=w)
    score = w * col * np.exp(-((L - Lm) / .15) ** 2)
    m = int(np.argmax(score))
    lim = knob("mr_coatdeg", 12.0)
    for j in range(len(St)):
        if j == m or not col[j] or L[j] <= L[m]:
            continue
        d = ((hu[j] - hu[m] + 180) % 360) - 180
        if abs(d) > 45:
            continue   # another material (marking)
        h2 = hu[m] + np.clip(d, -lim, lim)
        c2 = max(ch[j], ch[m] * .75)
        r = np.radians(h2)
        steps[a + j][1], steps[a + j][2] = c2 * np.cos(r), c2 * np.sin(r)


class _Plain:
    """a stand-in canvas for buffers that are not a pydraw Canvas (the still-life painter): no parts, no instances."""
    part = None
    id_inst = {}
    sky_mask = None
    scene = {}
    time = "day"
    place = "table"


def snap_plain(A, I, trace, light_dx=0):
    """material ramps for a plain (H,W,3) picture + (H,W) ids (0 = backdrop): the still-life painter's pixel finish."""
    A = np.asarray(A, float).copy()
    I = np.asarray(I, np.int64)
    if on("md_pxramp"):
        return _still_px(A, I, trace)
    if on("mr_stillsmooth"):
        # the painter's backdrop carries soft low-frequency noise (a plaster wall); quantized as is, it breaks into
        # camouflage blotches. A pixel artist paints a backdrop as a few clean bands along its light falloff: the
        # backdrop is smoothed (inside the backdrop only) before it is put on its ramp
        from scipy import ndimage
        bg = (I == 0).astype(float)
        sg = knob("mr_stillsg", 3.0)
        wsum = ndimage.gaussian_filter(bg, sg)
        for c in range(3):
            A[..., c] = np.where(bg > 0, ndimage.gaussian_filter(A[..., c] * bg, sg) / np.maximum(wsum, 1e-6), A[..., c])
    out = snap(A, I, _Plain(), trace, int(_EXP.get("ncol", 48)))
    if on("mr_stillobj"):
        out[I == 0] = A[I == 0]   # (knob mr_stillobj) only the things get ramps; the painted backdrop stays as painted
    return out


def _bilateral_bg(A, bg, r=3, sd=2.5, sr=.035):
    """edge-keeping smoothing of the backdrop only: a plaster wall's soft noise goes (it would quantize into camouflage
    blotches), a table's plank lines and the wall / table edge stay (they are steps far above the noise). OKLab L range."""
    H, W, _ = A.shape
    L = to_lab(np.clip(A.reshape(-1, 3), 0, 255))[:, 0].reshape(H, W)
    P = np.pad(A, ((r, r), (r, r), (0, 0)), mode="edge")
    PL = np.pad(L, r, mode="edge")
    PB = np.pad(bg.astype(float), r, mode="constant")
    num = np.zeros_like(A)
    den = np.zeros((H, W))
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            w = math.exp(-(dx * dx + dy * dy) / (2 * sd * sd)) * PB[r + dy:r + dy + H, r + dx:r + dx + W] * \
                np.exp(-((PL[r + dy:r + dy + H, r + dx:r + dx + W] - L) / sr) ** 2)
            num += w[..., None] * P[r + dy:r + dy + H, r + dx:r + dx + W]
            den += w
    out = A.copy()
    m = bg & (den > 1e-6)
    out[m] = num[m] / den[m][:, None]
    return out


def _wall_smooth(A, bg, trace):
    """(knob md_pxwall) a pixel artist paints the back wall as a few clean bands along its light falloff, not as the
    painted plaster's blotches. The wall = the backdrop reached from the top edge through small steps (it stops at the
    table edge, a window frame, a beam's hard edge); inside it the colour is replaced by a broad mask-normalised blur
    (sigma md_pxwsg x width, .1: keeps a candle's glow, about .45 W, and the left-right falloff, removes 20-50 px
    blotches at 192 px native)."""
    from scipy import ndimage
    H, W, _ = A.shape
    Z = to_lab(np.clip(A.reshape(-1, 3), 0, 255)).reshape(H, W, 3)
    wall = _flood_top(Z, bg, knob("md_pxwtol", .03))
    if wall.sum() < H * W * .08:
        return A
    sg = knob("md_pxwsg", .1) * W
    wm = wall.astype(float)
    den = ndimage.gaussian_filter(wm, sg)
    out = A.copy()
    for c in range(3):
        sm = ndimage.gaussian_filter(A[..., c] * wm, sg) / np.maximum(den, 1e-6)
        out[..., c] = np.where(wall, sm, A[..., c])
    trace.append("media: back wall painted as its light falloff (%.0f%% of the picture)" % (100 * wall.mean()))
    return out


def _orphans(out, I, passes=2):
    """PX2 (clusters, not noise): a pixel whose 4 neighbours all differ from it and all belong to its own object takes the
    most common neighbour colour. Never across an id edge (silhouettes and outlines stay)."""
    H, W, _ = out.shape
    k = (out[..., 0].astype(np.int64) << 16) | (out[..., 1].astype(np.int64) << 8) | out[..., 2].astype(np.int64)
    for _ in range(passes):
        Pk = np.pad(k, 1, mode="edge")
        Pi = np.pad(I, 1, mode="edge")
        nb = np.stack([Pk[:-2, 1:-1], Pk[2:, 1:-1], Pk[1:-1, :-2], Pk[1:-1, 2:]])
        ni = np.stack([Pi[:-2, 1:-1], Pi[2:, 1:-1], Pi[1:-1, :-2], Pi[1:-1, 2:]])
        orph = np.all(nb != k, 0) & np.all(ni == I, 0)
        if not orph.any():
            break
        ys, xs = np.nonzero(orph)
        for y, x in zip(ys, xs):
            v, c = np.unique(nb[:, y, x], return_counts=True)
            k[y, x] = v[np.argmax(c)]
    return np.stack([(k >> 16) & 255, (k >> 8) & 255, k & 255], -1).astype(float)


def _still_px(A, I, trace):
    """(wave 19 media, knob md_pxramp; R18 / media PX1, PX2, PX6) the still-life painter's pixel picture on per-material
    ramps with ONE limited palette. Before: 319-1931 colours, 8-25% one-pixel clusters, 16-31% between-run (smooth
    gradients) on the 9 still / kitchen prompts. The old mr_still hook snapped only the objects (the backdrop kept its
    painted gradient and noise) and its whole-picture variant broke the wall's noise into camouflage blotches.
      backdrop  edge-keeping smoothing first (_bilateral_bg), then its own ramps (mr_kbg families) like any material
      objects   are the subject group: a subject step never merges into a backdrop step unless practically the same
                colour (keeps the peach highlight of an orange from turning wall-beige under budget pressure)
      budget    md_pxn colours (32; Derek Yu "32 colors is a popular choice ... 16 is also common", Lospec DB32 /
                Endesga 32 / PICO-8 16; media.md PX1 target n95 <= 32, total <= 48)
      orphans   1 px islands inside one object take their neighbours' colour (PX2: target <= 1.5% one-pixel clusters)
    Not global k-means: research19 sheet_px_fix.png shows k=16 global merges green apples into pears."""
    bg = I == 0
    if on("md_pxbil"):
        A = _bilateral_bg(A, bg, r=int(knob("md_pxbr", 3)), sd=knob("md_pxbsd", 2.5), sr=knob("md_pxbsr", .035))
    if on("md_pxwall"):
        A = _wall_smooth(A, bg, trace)
    subj = set(int(v) for v in np.unique(I) if v > 0)
    out = snap(A, I, _Plain(), trace, int(knob("md_pxn", 32)), subj=subj, vsep=on("md_pxvsep"))
    if on("md_pxorph"):
        out = _orphans(out, I)
    out = cap(out, int(knob("md_pxcap", 40)), trace)   # hard ceiling (media.md PX1: total <= 48 at 128-192 px native)
    trace.append("media: still-life pixel finish on material ramps (md_pxramp), %d colours" %
                 len(np.unique(out.reshape(-1, 3), axis=0)))
    return out


def _vsep(S, pix_step, L, Ii, subj, cv, H, W, trace):
    """(knob vkeep; mr_vgap = the wanted OKLab value gap, .12) the value plan, done where it survives: on the ramps.
    When the subject's middle value sits within `mr_vgap` of the ground right around it, the ground RAMPS that fill that
    ring (whole families - the mass moves everywhere, no halo) step away in value: darker behind a light subject,
    lighter behind a dark one, by at most .08. Hue and chroma of the ramp are kept, so sand stays sand."""
    from scipy import ndimage
    Sm = np.isin(Ii, list(subj)).reshape(H, W)
    if Sm.sum() < H * W * .006:
        return S
    sky = getattr(cv, "sky_mask", None)
    sky = np.zeros((H, W), bool) if sky is None else np.asarray(sky, bool).copy()
    y0 = getattr(cv, "y0", None)
    from .scenes import INDOOR
    if isinstance(y0, (int, float)) and y0 > 0 and getattr(cv, "place", None) not in INDOOR:
        sky[:min(H, int(y0))] = True   # above the horizon is the skies lane's plane (a rain sky must not be bleached)
    dist = ndimage.distance_transform_edt(~Sm)
    ring = (dist > 1) & (dist < H * .06) & (Ii.reshape(H, W) == 0) & ~sky
    if ring.sum() < 40:
        return S
    Lg = L.reshape(H, W)
    ls = float(np.median(Lg[Sm]))
    lr = float(np.median(Lg[ring]))
    gap = knob("mr_vgap", .12)
    if abs(ls - lr) >= gap and on("vk_head"):
        # (knob vk_head) where the eye lands: a person's head (top half of the figure in frame) must read against what is
        # right behind it, even when the figure as a whole (dark hair, a dark coat) already does - a peach face on a
        # peach backdrop. Read the value step across the head's contour (2-4 px inside vs 1-3 px outside, past the
        # outline); when over a third of it is weak (< .08), the backdrop ramps move as for the whole figure.
        inst = getattr(cv, "id_inst", None) or {}
        hm = np.zeros((H, W), bool)
        for oid in subj:
            it = inst.get(oid)
            if it is not None and getattr(it, "concept", "") == "person":
                M = Ii.reshape(H, W) == oid
                if M.sum() > 200:
                    ys = np.nonzero(M.any(1))[0]
                    hm |= M & (np.arange(H)[:, None] < ys.min() + (ys.max() - ys.min()) * .5)
        if hm.sum() > 120:
            din, idx = ndimage.distance_transform_edt(hm, return_indices=True)
            inner = hm & (din >= 2.5) & (din <= 4.5)
            dout = ndimage.distance_transform_edt(~hm)
            outer = ring & (dout >= 1) & (dout <= 3)
            if inner.sum() > 30 and outer.sum() > 30:
                # nearest inner pixel of each outer pixel
                _, ii = ndimage.distance_transform_edt(~inner, return_indices=True)
                oy, ox = np.nonzero(outer)
                Lin = Lg[ii[0][oy, ox], ii[1][oy, ox]]
                Lout = Lg[oy, ox]
                weak = np.abs(Lin - Lout) < .08
                if weak.mean() > knob("vk_weak", .25):
                    ls, lr = float(np.median(Lin[weak])), float(np.median(Lout[weak]))
                    ring = np.zeros((H, W), bool)
                    ring[oy[weak], ox[weak]] = True
    if abs(ls - lr) >= gap:
        return S
    sgn = -1.0 if ls >= lr else 1.0
    need = min(.08, gap - abs(ls - lr))
    fam = S[:, 4].astype(int)
    rf = fam[pix_step.reshape(H, W)[ring]]
    u, c = np.unique(rf, return_counts=True)
    moved = []
    S = S.copy()
    for f, n in zip(u, c):
        if n < ring.sum() * .15:
            continue
        pf = fam[pix_step] == f
        if (pf.reshape(H, W) & sky).sum() > pf.sum() * .3:
            continue   # a family that is mostly sky / far backdrop is not ground
        m = fam == f
        S[m, 0] = np.clip(S[m, 0] + sgn * need, .08, .97)
        moved.append(int(f))
    if moved:
        trace.append("ramps: value plan - subject %.2f vs ground %.2f -> %d ground ramps %s by %.2f" % (
            ls, lr, len(moved), "darker" if sgn < 0 else "lighter", need))
    return S


def cap(A, colors, trace):
    """(knob mr_cap) the picture's final colour count stays within the budget: passes after the snap (the sky's bands,
    hand anti-aliasing, glows) add a few colours; the closest pairs merge (the rarer into the commoner) with the same
    rules as the ramps' budget."""
    H, W, _ = A.shape
    X = np.round(A.reshape(-1, 3)).astype(np.int64)
    key = (X[:, 0] << 16) | (X[:, 1] << 8) | X[:, 2]
    u, inv, cnt = np.unique(key, return_inverse=True, return_counts=True)
    if len(u) <= colors:
        return A
    cols = np.stack([(u >> 16) & 255, (u >> 8) & 255, u & 255], -1).astype(float)
    Zc = to_lab(cols)
    S = np.concatenate([Zc, cnt[:, None].astype(float), np.arange(len(u))[:, None].astype(float)], 1)
    rep = _budget(S, colors)
    keep = np.unique(rep)
    if len(keep) > colors:
        # the hard cap: the rarest remaining colours go to their nearest kept colour (OKLab)
        cnt2 = np.bincount(rep, weights=cnt, minlength=len(u))[keep]
        kk = keep[np.argsort(-cnt2)[:colors]]
        dd = (((Zc[keep][:, None, :] - Zc[kk][None]) * np.array([1.6, 1, 1])) ** 2).sum(-1)
        to = dict(zip(keep.tolist(), kk[dd.argmin(1)].tolist()))
        rep = np.array([to[r] for r in rep])
    out = cols[rep][inv.ravel()].reshape(H, W, 3)
    trace.append("ramps: final cap %d -> %d colours" % (len(u), len(np.unique(rep))))
    return out


def _budget(S, colors):
    """merge the closest pair of ramp steps until <= colors remain. -> rep (n,) index of each step's representative"""
    n = len(S)
    rep = np.arange(n)
    alive = np.ones(n, bool)
    L, a, b, w, fam = S[:, 0], S[:, 1].copy(), S[:, 2].copy(), S[:, 3].copy(), S[:, 4].astype(int)
    Lc = L.copy()
    hue_lim = knob("mr_hue", 22.0)
    # cost matrix
    dL = Lc[:, None] - Lc[None]
    da = a[:, None] - a[None]
    db = b[:, None] - b[None]
    D = np.sqrt((dL * 1.6) ** 2 + da ** 2 + db ** 2)
    if on("mr_dark"):
        # (r3, knob mr_dark) at night every colour is dark and OKLab distances between dark colours are small: a lit
        # navy facade and the navy sky, a snow bank and a cottage wall merged. Differences between dark colours count
        # relatively (as the eye adapts), so dark steps give way last.
        D = D / np.clip((Lc[:, None] + Lc[None]) / 2 / .5, .45, 1)
    ch = np.hypot(a, b)
    hu = np.degrees(np.arctan2(b, a)) % 360
    dh = np.abs(((hu[:, None] - hu[None] + 180) % 360) - 180)
    cmin = knob("mr_cmin", .015)
    chrom = (ch[:, None] > cmin) & (ch[None] > cmin)
    # a cross-hue merge between coloured steps only when practically identical (also faint colours: a barn's red
    # through fog is still red, not the fog's grey)
    HARD = knob("mr_soft", 4.0)   # (r3) a forbidden merge is 4x as costly, not impossible: under budget pressure the least
    # bad merge wins (an "impossible" matrix left only absurd merges: a white cloud took a brown step)
    D = np.where(chrom & (dh > hue_lim) & (D > .025), D * HARD, D)
    # a clearly coloured step (a pale yellow sun, a pink blossom) never greys out into a neutral one (a white cloud)
    cn = ((ch[:, None] > .045) & (ch[None] < .025)) | ((ch[None] > .045) & (ch[:, None] < .025))
    D = np.where(cn & (D > .025), D * HARD, D)
    # two steps of one ramp never merge unless their values are nearly the same
    samef = fam[:, None] == fam[None]
    if on("mr_adj"):
        # (r3, knob mr_adj) under budget pressure a ramp gives up a shade before the picture gives up a hue: two
        # NEIGHBOURING steps of one ramp may merge (a pixel artist's 5-shade ramp becomes 4); steps further apart never
        # (the value order stays); cross-family merges cost 1.5x
        order_ok = np.zeros((n, n), bool)
        for f in np.unique(fam):
            ix = np.nonzero(fam == f)[0]
            ix = ix[np.argsort(Lc[ix])]
            order_ok[ix[:-1], ix[1:]] = True
            order_ok[ix[1:], ix[:-1]] = True
        D = np.where(samef, np.where(order_ok, D, np.inf), D * 1.5)
    else:
        D = np.where(samef & ((np.abs(dL) > .025) | (D > .02)), np.inf, D)   # (a rug's checker: same value, other colour)
    if S.shape[1] > 5 and on("mr_subj"):
        # (r3, knob mr_subj) the subject keeps its own colours: a subject step never merges into a backdrop / other
        # object's step unless they are practically the same colour (a gold castle on gold sand stays apart)
        sj = S[:, 5] > 0
        D = np.where((sj[:, None] != sj[None]) & (D > .02), D * HARD, D)
    np.fill_diagonal(D, np.inf)
    groups = {i: [i] for i in range(n)}
    famset = {i: {fam[i]} for i in range(n)}
    while alive.sum() > colors:
        Dw = D * np.minimum(w[:, None], w[None]) ** knob("mr_wexp", .5)   # light steps (a few pixels) give way first
        j = int(np.argmin(Dw))
        p, q = divmod(j, n)
        if not np.isfinite(D[p, q]) or D[p, q] > knob("mr_dmax", .6):
            break   # nothing sensible left to merge: the palette may run a few colours over (mr_cap trims the rest)
        if w[q] > w[p]:
            p, q = q, p
        # q merges into p (keeps the heavier colour exactly)
        for t in groups[q]:
            rep[t] = p
        groups[p] += groups.pop(q)
        famset[p] |= famset.pop(q)
        w[p] += w[q]
        alive[q] = False
        # complete linkage: the merged colour must stay close to EVERY step it stands for (no drift by chains)
        D[p, :] = np.maximum(D[p, :], D[q, :])
        D[:, p] = D[p, :]
        D[p, p] = np.inf
        D[q, :] = np.inf
        D[:, q] = np.inf
        # p now also carries q's families: forbid merges with any step of those families that differ in value
        for f in (() if on("mr_adj") else famset[p]):   # (mr_adj: complete linkage already keeps non-neighbours apart)
            sf = (fam == f) & alive
            bad = sf & (np.abs(Lc - Lc[p]) > .025)
            D[p, bad] = np.inf
            D[bad, p] = np.inf
    # representatives may themselves have been merged: resolve chains
    for i in range(n):
        r = rep[i]
        while rep[r] != r:
            r = rep[r]
        rep[i] = r
    return rep
