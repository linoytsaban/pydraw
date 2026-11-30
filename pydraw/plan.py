"""Picture-level illustration rules applied to the G-buffer before any medium paints (wave 16, plan lane).

Artists decide the values first, then lay the medium (docs/research16/illustration.md). This module does the deciding:

  value plan   (rule 1, Loomis via Gurney)  every flat colour shape (G.seg) is grouped by its mean value into 3-4 tone
               masses; the masses are pushed apart to a minimum gap and each shape is pulled toward its mass, so the picture
               reads as a few designed tones with one dominant (the largest group). Shading inside a shape is compressed away
               from the focus and kept / boosted at it (rule 4: "hardest edges / most contrast at the focal point"). When the
               subject sits in the dominant tone it is pushed one step off it (it must read against the big mass).
  veil         (rules 2 + 3, Gurney's veil + aerial perspective) value, chroma and hue move toward a haze colour picked from
               the sky at the horizon, geometric in depth beyond the subject plane: lab = haze + (lab - haze) * exp(-k d).
  edges        (rule 4) G.hard 0..1 per pixel on shape boundaries = f(|dL|) * focal falloff * atmos(depth) * (.3 when both
               sides are in shadow); below a threshold the edge is LOST: the two shapes are blended across it in G.rgb.
  gamut        (rule 5, Gurney's gamut mask) per mood, three subjective primaries in OKLab a/b form a triangle; every colour's
               a/b is clamped into it (L kept), a small overshoot allowed at the focal point.

Knobs (PYDRAW_EXP): plan (master, 0 = none of this), plan_value, plan_veil, plan_edge, plan_gamut (each 0/1, or a strength),
plan_px (pixel path, default 0). Defaults per medium are in DEFAULTS; a knob set explicitly wins for every medium.
"""
import numpy as np
from scipy import ndimage

from .inkmedia.common import oklab, from_oklab

# per-medium default (critic8 decides what turns on; everything starts off)
DEFAULTS = {}
PASSES = ("plan_value", "plan_veil", "plan_edge", "plan_gamut")


def _exp():
    from .gbuf import _EXP
    return _EXP


def strength(name, medium):
    E = _exp()
    if E.get("plan", "1") == "0":
        return 0.0
    if name in E:
        return float(E[name])
    if E.get("plan") == "1":     # plan=1 turns every pass on at its default strength
        return 1.0
    return float(DEFAULTS.get(medium, {}).get(name, 0.0))


def apply(G, medium, trace):
    """run the planning passes the knobs ask for on G (in place: G.rgb, G.value, G.base, + G.hard, G.plan)"""
    s = {n: strength(n, medium) for n in PASSES}
    if not any(s.values()):
        return G
    rgb = np.asarray(G["rgb"], np.float32)
    lab = oklab(rgb)
    done = []
    if s["plan_veil"] > 0:
        lab = veil(G, lab, s["plan_veil"])
        done.append("veil")
    if s["plan_value"] > 0:
        lab, info = value_plan(G, lab, s["plan_value"])
        G["plan"] = info
        done.append("value plan %s" % info["tones"])
    if s["plan_gamut"] > 0:
        lab = gamut(G, lab, s["plan_gamut"])
        done.append("gamut")
    out = from_oklab(lab)
    if s["plan_edge"] > 0:
        out, hard = edges(G, out, s["plan_edge"])
        G["hard"] = hard
        done.append("edges")
    G["rgb"] = np.clip(out, 0, 255).astype(np.float32)
    G["value"] = (G["rgb"] @ np.array([.3, .59, .11], np.float32)) / 255.0
    trace.append("plan: %s (illustration.md rules 1-5)" % ", ".join(done))
    return G


# ------------------------------------------------------------------------------------------------ helpers
def _sky(G):
    from .gbuf import MAT
    obj = G["obj"]
    s = (obj == 0) & (G["layer"] == 1)
    s |= (obj == 0) & np.isin(G["mat"], [MAT["sky"], MAT["cloud"]])
    return s


def _subject_depth(G):
    obj, dep = G["obj"], G["depth"]
    ds = [o.get("depth") for o in G["objects"].values() if o.get("role") in ("subject", "figure")]
    m = (obj > 0) & (G["focal"] > .6)
    if m.any():
        return float(np.median(dep[m]))
    return float(min(ds)) if ds else .3


# ------------------------------------------------------------------------------------------------ rule 2 + 3: the veil
def haze_colour(G, lab):
    """what the far distance fades into: the sky just above the horizon (blue by day, pink / ochre at dusk)"""
    H, W = G["obj"].shape
    hz = int(np.clip(G.get("horizon") or H / 2, 4, H - 1))
    sky = _sky(G)
    band = np.zeros((H, W), bool)
    band[max(0, hz - max(4, H // 10)):hz] = True
    m = sky & band
    if m.sum() < 30:
        m = sky
    if m.sum() < 30:
        return np.array([.86, -.01, -.02], np.float32)
    h = np.median(lab[m], 0)
    h[0] = max(h[0], .78)                     # the veil is light (Gurney: toward white)
    h[1:] *= .6
    return h.astype(np.float32)


def veil(G, lab, k=1.0):
    if _sky(G).mean() < .03:      # a room / a table top: no air between us and the wall worth veiling
        G["veil"] = np.zeros(G["obj"].shape, np.float32)
        return lab
    dep = G["depth"].astype(np.float32)
    d0 = _subject_depth(G)
    dd = np.clip((dep - d0) / max(1 - d0, .2), 0, 1)
    # the focal subject keeps its range wherever it stands (critic8 17:34): subjects / figures are never veiled
    subj = np.zeros(G["obj"].shape, bool)
    for oid, o in G["objects"].items():
        if o.get("role") in ("subject", "figure"):
            subj |= G["obj"] == oid
    dd = dd * (1 - _sky(G)) * (1 - np.clip(G["focal"] * 1.5, 0, 1)) * ~subj
    t = np.exp(-.75 * k * dd)[..., None]       # far plane keeps ~47 % of its difference from the haze
    h = haze_colour(G, lab)
    out = h + (lab - h) * t
    G["veil"] = (1 - t[..., 0]).astype(np.float32)
    return out.astype(np.float32)


# ------------------------------------------------------------------------------------------------ rule 1: the tone plan
def _kmeans1(x, w, k, iters=20):
    c = np.quantile(x, np.linspace(.1, .9, k))
    for _ in range(iters):
        a = np.abs(x[:, None] - c[None]).argmin(1)
        for j in range(k):
            if (a == j).any():
                c[j] = np.average(x[a == j], weights=w[a == j])
    o = np.argsort(c)
    c = c[o]
    a = np.abs(x[:, None] - c[None]).argmin(1)
    return c, a


def _spread(c, gap, lo=.14, hi=.96):
    """push sorted centres apart to at least `gap`, keeping them near where they were and inside [lo, hi]"""
    t = c.astype(np.float64).copy()
    for _ in range(50):
        for i in range(1, len(t)):
            d = t[i] - t[i - 1]
            if d < gap:
                m = (gap - d) / 2
                t[i - 1] -= m
                t[i] += m
        t = np.clip(t, lo, hi)
        if len(t) > 1 and np.all(np.diff(t) >= gap - 1e-3):
            break
    return t


def value_plan(G, lab, k=1.0, ntone=None, gap=.17):
    """Loomis: 3-4 tone masses, one dominant; shapes pulled to their mass; focal contrast kept, elsewhere compressed"""
    L = lab[..., 0]
    seg = np.asarray(G["seg"], np.int64)
    _, inv = np.unique(seg, return_inverse=True)
    inv = inv.reshape(seg.shape)
    n = inv.max() + 1
    area = np.bincount(inv.ravel(), minlength=n).astype(np.float64)
    mL = np.bincount(inv.ravel(), L.ravel(), n) / np.maximum(area, 1)
    foc = np.bincount(inv.ravel(), G["focal"].ravel(), n) / np.maximum(area, 1)
    isobj = np.bincount(inv.ravel(), (G["obj"] > 0).ravel(), n) / np.maximum(area, 1) > .5
    spread = float(np.average(mL, weights=area) if area.sum() else .5)
    if ntone is None:   # Gurney: 4 may be "almost too many" - 3 unless the picture really holds 4 masses
        ntone = 4 if np.ptp(np.quantile(mL, [.05, .95])) > .45 else 3
    c, a = _kmeans1(mL, area, ntone)
    garea = np.bincount(a, area, ntone)
    dom = int(garea.argmax())
    t = _spread(c, gap)
    # the subject must not sink into the dominant mass (Loomis: the dominant tone carries, the subject reads on it)
    subj = isobj & (foc > .55)
    # shapes keep some of their own value inside the mass: background shapes little, the subject's shapes more (its
    # local colours are the picture's accents: a yellow raincoat must stay yellow)
    keep = np.where(isobj & (foc > .5), .7, .35)
    # the masses are pushed apart only where it separates THINGS; backdrop shapes are only grouped (compressed toward
    # their mass), never pulled apart - what the old render merged on purpose stays merged (critic8 17:34: a night
    # skyline appeared behind the owl)
    tt = np.where(isobj, t[a], c[a])
    tgt = tt + (mL - c[a]) * keep
    if subj.any():
        sa = np.bincount(a[subj], area[subj], ntone).argmax()
        if sa == dom:
            sgn = 1.0 if t[dom] < .55 else -1.0
            tgt = np.where(subj, tgt + sgn * gap * .7, tgt)
    tgt = np.clip(tgt, .06, .98)
    # small shapes (features: eyes, mouths, windows, buttons) are not masses: they move with the object / region that
    # holds them, so a face keeps its drawing (Loomis groups the big shapes; detail rides on its mass)
    shift = np.clip(tgt - mL, -.2, .2)
    small = area < .004 * seg.size
    oid = np.bincount(inv.ravel(), G["obj"].ravel().astype(np.float64), n) / np.maximum(area, 1)
    oid = np.round(oid).astype(np.int64)
    big = ~small
    osum = np.bincount(oid[big], shift[big] * area[big], oid.max() + 1)
    oar = np.bincount(oid[big], area[big], oid.max() + 1)
    oshift = osum / np.maximum(oar, 1)
    shift = np.where(small, oshift[oid], shift)
    # light sources keep their light (the sun, a lamp, a flame are the top of the value scale by definition)
    from .gbuf import MAT
    lit = np.bincount(inv.ravel(), np.isin(G["mat"], [MAT["light"], MAT["flame"]]).ravel(), n) / np.maximum(area, 1) > .5
    shift = np.where(lit, np.maximum(shift, 0), shift)
    tgt = mL + shift
    # inside a shape: light / shadow kept at the focus (a touch boosted), compressed away from it
    fpx = np.clip(G["focal"], 0, 1)
    inner = .45 + .65 * fpx
    Lp = tgt[inv] + (L - mL[inv]) * inner
    Ln = L + (Lp - L) * np.clip(k, 0, 1.5)
    out = lab.copy()
    out[..., 0] = np.clip(Ln, 0, 1)
    # chroma follows lightness down (a darker shape is not a neon one) but never up past the original
    r = np.clip(out[..., 0] / np.maximum(L, .05), .4, 1.0)
    out[..., 1:] *= r[..., None]
    info = {"tones": "%d tones %s, dominant %d" % (ntone, "/".join("%.2f" % v for v in t), dom),
            "centres": t, "dominant": dom, "mean": spread}
    return out.astype(np.float32), info


# ------------------------------------------------------------------------------------------------ rule 4: edges
def edges(G, rgb, k=1.0, thr=.22):
    """hardness per boundary pixel; lost edges blended across"""
    seg = np.asarray(G["seg"], np.int64)
    L = (rgb @ np.array([.3, .59, .11], np.float32)) / 255.0
    b = np.zeros(seg.shape, bool)
    b[:, 1:] |= seg[:, 1:] != seg[:, :-1]
    b[:, :-1] |= seg[:, 1:] != seg[:, :-1]
    b[1:] |= seg[1:] != seg[:-1]
    b[:-1] |= seg[1:] != seg[:-1]
    # value gap across the boundary: local max - min in a 3x3 window of a slightly smoothed value
    Ls = ndimage.gaussian_filter(L, .7)
    dL = ndimage.maximum_filter(Ls, 3) - ndimage.minimum_filter(Ls, 3)
    fv = np.clip(dL / .25, 0, 1) ** .8
    foc = .35 + .65 * np.clip(G["focal"] * 1.3, 0, 1)
    atm = 1 - .7 * G.get("veil", np.clip(G["depth"] - .5, 0, 1))
    lm = G["lightmap"]
    sh = ndimage.maximum_filter(lm, 3) < .5          # both sides of the edge in shadow
    h = fv * foc * atm * np.where(sh, .3, 1.0)
    # silhouettes of figures keep a floor (rule 13: the silhouette must read)
    sil = (G["obj"] > 0) & b & (G["focal"] > .5)
    h = np.where(sil, np.maximum(h, .5), h)
    hard = np.where(b, h, 1.0).astype(np.float32)
    lost = b & (h < thr * k)
    if lost.any():
        S = G["obj"].shape[0] / 512.0
        w = ndimage.gaussian_filter(lost.astype(np.float32), 1.6 * S)
        w = np.clip(w * 2.2, 0, 1) * (1 - np.clip(G["focal"] * 1.5 - .5, 0, 1))
        bl = np.stack([ndimage.gaussian_filter(rgb[..., c], 2.5 * S) for c in range(3)], -1)
        rgb = rgb * (1 - w[..., None]) + bl * w[..., None]
    return rgb, hard


# ------------------------------------------------------------------------------------------------ rule 5: gamut mask
# moods -> three subjective primaries as OKLab hue angles (deg) and a chroma cap (Gurney's triangles: a warm-dominant
# "sunset" triad, a cool "night" triad, a "spring" yellow-green triad, a neutral day triad wide enough to keep the sky)
MOODS = {
    "day": ((40, .17), (110, .14), (250, .14)),
    "sunset": ((30, .18), (75, .16), (300, .09)),
    "night": ((240, .14), (285, .11), (70, .07)),
    "autumn": ((45, .17), (85, .15), (220, .07)),
    "spring": ((120, .15), (95, .14), (230, .12)),
    "snow": ((250, .11), (210, .08), (60, .10)),
}


NAMED_HUES = {"red": 30, "crimson": 20, "scarlet": 32, "orange": 60, "ginger": 58, "golden": 80, "gold": 80, "yellow": 100,
              "green": 140, "emerald": 155, "olive": 115, "teal": 190, "turquoise": 195, "cyan": 200, "blue": 255,
              "navy": 262, "purple": 305, "violet": 300, "lavender": 295, "pink": 0, "magenta": 340, "brown": 55}


def mood_of(G):
    t = (G.get("light") or {}).get("time", "day") or "day"
    txt = (G.get("text") or "").lower()
    if t in ("night", "evening", "midnight") or "night" in txt or "moon" in txt:
        return "night"
    if t in ("sunset", "dusk", "sunrise", "dawn", "golden hour"):
        return "sunset"
    for w, m in (("autumn", "autumn"), ("fall", "autumn"), ("snow", "snow"), ("winter", "snow"), ("spring", "spring")):
        if w in txt.split() or w + "," in txt:
            return m
    return "day"


def _tri(mood):
    P = []
    for h, c in MOODS[mood]:
        a = np.deg2rad(h)
        P.append((c * np.cos(a), c * np.sin(a)))
    return np.array(P, np.float32)


def _clamp_tri(p, T):
    """nearest point inside triangle T (3x2) for points p (Nx2), all vectorised"""
    a, b, c = T
    def bary(p):
        v0, v1, v2 = b - a, c - a, p - a
        d00, d01, d11 = v0 @ v0, v0 @ v1, v1 @ v1
        d20, d21 = v2 @ v0, v2 @ v1
        den = d00 * d11 - d01 * d01
        v = (d11 * d20 - d01 * d21) / den
        w = (d00 * d21 - d01 * d20) / den
        return 1 - v - w, v, w
    u, v, w = bary(p)
    inside = (u >= 0) & (v >= 0) & (w >= 0)
    best = p.copy()
    bd = np.full(len(p), np.inf, np.float32)
    for s, e in ((a, b), (b, c), (c, a)):
        d = e - s
        t = np.clip(((p - s) @ d) / (d @ d), 0, 1)
        q = s + t[:, None] * d
        dist = ((p - q) ** 2).sum(1)
        sel = dist < bd
        bd = np.where(sel, dist, bd)
        best = np.where(sel[:, None], q, best)
    return np.where(inside[:, None], p, best)


def scene_primaries(G, lab, mood):
    """Gurney picks the mask to fit the picture: the three subjective primaries are the scene's own strongest hue families
    (area x chroma), the subject's hue always one of them; a mood supplies the third when the scene has only two"""
    a, b = lab[..., 1], lab[..., 2]
    C = np.hypot(a, b)
    h = (np.degrees(np.arctan2(b, a)) + 360) % 360
    w = C * (C > .03)
    w = w * (1 + 2 * np.clip(G["focal"], 0, 1))           # what the eye goes to weighs more
    hist = np.bincount((h // 10).astype(int).ravel() % 36, w.ravel(), 36)
    hist = np.convolve(np.r_[hist[-1:], hist, hist[:1]], [.25, .5, .25], "valid")
    picks = []
    # colours the prompt names are always inside the mask (critic8: a green dress, red roses must survive)
    import re
    for w in re.findall(r"[a-z]+", (G.get("text") or "").lower()):
        if w in NAMED_HUES and len(picks) < 2:
            j = int(NAMED_HUES[w] // 10) % 36
            if all(min(abs(j - p), 36 - abs(j - p)) >= 3 for p in picks):
                picks.append(j)
    subj = (G["obj"] > 0) & (G["focal"] > .6) & (C > .04)
    if subj.sum() > 30:
        hs = np.bincount((h[subj] // 10).astype(int) % 36, C[subj], 36)
        j = int(hs.argmax())
        if all(min(abs(j - p), 36 - abs(j - p)) >= 3 for p in picks):
            picks.append(j)
    for j in np.argsort(hist)[::-1]:
        if len(picks) == 3 or hist[j] < hist.max() * .08:
            break
        if all(min(abs(j - p), 36 - abs(j - p)) >= 6 for p in picks):
            picks.append(int(j))
    for hh, c in MOODS[mood]:
        if len(picks) == 3:
            break
        j = int(hh // 10)
        if all(min(abs(j - p), 36 - abs(j - p)) >= 6 for p in picks):
            picks.append(j)
    P = []
    for j in picks:
        ang = (j * 10 + 5)
        d = np.abs(((h - ang) + 180) % 360 - 180) < 25
        cap = float(np.percentile(C[d], 96)) if d.sum() > 20 else .1
        r = np.deg2rad(ang)
        P.append((cap * 1.08 * np.cos(r), cap * 1.08 * np.sin(r)))
    while len(P) < 3:
        P.append((0.0, 0.0))
    return np.array(P, np.float32), picks


def gamut(G, lab, k=1.0, mood=None):
    mood = mood or mood_of(G)
    T, picks = scene_primaries(G, lab, mood)
    G["gamut_hues"] = [p * 10 + 5 for p in picks]
    T = np.vstack([T, [[0, 0]]])
    # the triangle always contains neutral: use the hull of the 3 primaries and grey (a mask may sit off-centre)
    a = lab[..., 1:].reshape(-1, 2)
    best = None
    for tri in ((T[0], T[1], T[2]), (T[0], T[1], T[3]), (T[1], T[2], T[3]), (T[2], T[0], T[3])):
        q = _clamp_tri(a, np.array(tri, np.float32))
        d = ((q - a) ** 2).sum(1)
        if best is None:
            best, bd = q, d
        else:
            sel = d < bd
            best = np.where(sel[:, None], q, best)
            bd = np.where(sel, d, bd)
    q = best.reshape(lab.shape[:2] + (2,))
    over = np.clip(G["focal"] * 1.4 - .6, 0, 1)[..., None] * .35     # a small excursion allowed at the focus
    ab = lab[..., 1:] + (q - lab[..., 1:]) * np.clip(k, 0, 1) * (1 - over)
    out = lab.copy()
    out[..., 1:] = ab
    G["mood"] = mood
    return out.astype(np.float32)
