"""pydraw.anatomy.render (wave 17, depict lane): every way of showing one sculpt, all from its G-buffer
(pydraw.anatomy.core.trace). Rules only, numpy only.

  shade(G, skin=None)          the 3D look: five-term skin light (key with a warm shadow edge, sky fill, ground bounce,
                               rim, fake subsurface), sclera never white, colour zones painted in face space
  lineart(G)                   silhouette + depth and normal creases + the part's named drawn lines (lid, lip, nostril,
                               ear rim, knuckles), weight by kind, hidden where the surface covers them
  cel(G)                       anime: flat base, ONE hue-shifted shadow tone, the face shadow as a threshold in face
                               space (not N.L blotches), a cast band under the fringe, coloured outline
  pixel(G, size)               pixel art: reduce the hero G-buffer by majority material, 3 tones per material, redraw
                               eyes / brows / nose shadow / mouth at the target size from projected landmarks and lines,
                               clean orphan clusters, selective outline

Knobs (PYDRAW_EXP name=0 turns a rule off): askin (five-term skin light; off = plain lambert), azone (face colour
zones), apore (skin detail normals), asclera (sclera tint), aface (face-space cel threshold; off = N.L), ahatch (line-art shadow hatching), avalley (line-art valley creases), asmooth (pixel tones from smoothed luminance), apxvalley (pixel seams between touching forms), afringe (fringe cast band), aredraw
(pixel landmark redraw), aclean (pixel orphan cleanup), aoutline (pixel selective outline).
"""
import os
import numpy as np
from .core import (F32, MAT, SKIN, LIP, SCLERA, IRIS, PUPIL, LID, NAIL, HAIR, BROW, TEETH, MOUTH, CLOTH, CLOTH2,
                   SHOE, LASH, CORNEA, norm, lm_get)


def _knob(name, default="1"):
    ev = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
    return ev.get(name, default) != "0"


SKIN_TONES = {   # sRGB 0..1 base skin (mid value); our own picks, light to deep
    "light": (.93, .76, .64), "medium": (.80, .58, .44), "tan": (.70, .48, .34), "deep": (.45, .29, .2),
}
MAT_RGB = {
    0: (.9, .9, .9), SKIN: SKIN_TONES["light"], LIP: (.78, .45, .43), SCLERA: (.88, .83, .79), IRIS: (.36, .25, .14),
    PUPIL: (.05, .04, .04), LID: SKIN_TONES["light"], NAIL: (.93, .78, .74), HAIR: (.28, .18, .11),
    BROW: (.24, .16, .1), TEETH: (.9, .87, .8), MOUTH: (.42, .16, .15), CLOTH: (.32, .42, .6),
    CLOTH2: (.3, .3, .34), SHOE: (.25, .18, .13), LASH: (.12, .08, .07), CORNEA: (.9, .9, .9),
}
SKINLIKE = (SKIN, LID, LIP, NAIL)
BG = np.array((.93, .92, .9), F32)


def _lin(c):
    return np.power(np.clip(c, 0, 1), 2.2)


def _srgb(c):
    return np.power(np.clip(c, 0, 1), 1 / 2.2)


def albedo(G, skin=None, zones=True):
    """per-pixel sRGB albedo: material table, then the part's own paint, then face-space zones"""
    S = G["size"]
    hit, mat = G["hit"], G["mat"]
    A = np.zeros((S, S, 3), F32)
    tbl = dict(MAT_RGB)
    if skin is not None:
        sk = SKIN_TONES.get(skin, skin)
        tbl[SKIN] = tbl[LID] = tuple(sk)
        tbl[LIP] = tuple(np.clip(np.array(sk) * (.86, .62, .66), 0, 1))
        tbl[NAIL] = tuple(np.clip(np.array(sk) * 1.02 + (.02, .02, .03), 0, 1))
    for m, c in (G.get("colors") or {}).items():
        tbl[m] = tuple(c)                   # per-figure colours (the prompt's shirt / trousers / shoes / hair / skin)
    for m, c in tbl.items():
        A[mat == m] = c
    idx = np.nonzero(hit)
    P, N, M = G["P"][idx].astype(float), G["N"][idx].astype(float), mat[idx]
    pa = G["part"].albedo(P, N, M)
    if pa is not None:
        ok = np.isfinite(pa).all(1)
        A[idx[0][ok], idx[1][ok]] = pa[ok]
    if zones and _knob("azone"):
        _face_zones(G, A, tbl[SKIN])
    if _knob("asclera"):
        # rule: sclera never white - a warm grey that darkens toward the corners and under the lid (the lid's
        # shadow and the ball's curvature), never brighter than the lit skin
        s = (mat == SCLERA) & hit
        if s.any():
            nz = np.clip(G["Nv"][..., 2], 0, 1)
            k = (.72 + .2 * nz[s])[:, None]
            A[s] = np.minimum(A[s], np.array(tbl[SKIN], F32) * 1.02 + .06) * k
    return A


def _face_zones(G, A, skin):
    """Gurney colour zones painted in face space: forehead golden, brow-to-nose-base red, nose-to-chin cool; warm
    blobs on the cheeks, the nose ball and the ears"""
    f = G["part"].face_frame()
    if f is None:
        return
    lm = G["part"].landmarks()
    s = G["hit"] & np.isin(G["mat"], (SKIN, LID))
    if not s.any():
        return
    P = G["P"][s].astype(float)
    o, H = np.asarray(f["origin"], float), float(f.get("scale", .23))
    fy = (P - o) @ np.asarray(f["y"], float) / H
    b_, n_ = lm_get(lm, "brow_l"), lm_get(lm, "nose_base")
    brow = (b_ - o) @ np.asarray(f["y"], float) / H if b_ is not None else .07
    nose = (n_ - o) @ np.asarray(f["y"], float) / H if n_ is not None else brow - .29
    c = A[s]
    # rule (zones, not bands): wide smoothstep ramps (~.15 H) centred on the brow and nose-base lines, small amounts
    def sstep(x):
        x = np.clip(x, 0, 1)
        return x * x * (3 - 2 * x)
    top = sstep((fy - brow) / .3 + .5)
    low = sstep((nose - fy) / .3 + .5)
    mid = np.clip(1 - top - low, 0, 1)
    c = c + top[:, None] * np.array((.015, .01, -.015)) + mid[:, None] * np.array((.02, -.01, -.01)) \
        + low[:, None] * np.array((-.015, -.003, .006))
    # warm cheeks / nose / ears: broad Gaussian falloff (no disc edge, no ring)
    for keys, r, amt in ((("cheekbone_l",), .12, .035), (("cheekbone_r",), .12, .035), (("nose_tip",), .07, .035),
                         (("ear_l", "ear_canal_l"), .09, .04), (("ear_r", "ear_canal_r"), .09, .04)):
        q = lm_get(lm, *keys)
        if q is None:
            continue
        d2 = (np.linalg.norm(P - q, axis=1) / (r * H)) ** 2
        w = np.exp(-1.5 * d2)
        c = c + w[:, None] * np.array((.4, -.25, -.2)) * amt * 2
    A[s] = np.clip(c, 0, 1)


def _pores(G, idx, Nv, sel):
    """detail normals only (never the silhouette): a fine value-noise bump on skin, ~1.5 mm cells at an adult scale,
    so lit skin is not plastic. Scale follows the face frame (H) when the part has one."""
    from pydraw3d.sdf import noise3
    f = G["part"].face_frame()
    H = float(f.get("scale", .23)) if f else .23
    P = G["P"][idx][sel].astype(float) / (H * .008)
    e = .35
    n0 = noise3(P)
    g = np.stack([noise3(P + d) - n0 for d in np.eye(3) * e], -1) / e
    g -= (g * Nv[sel]).sum(-1, keepdims=True) * Nv[sel]
    out = Nv.copy()
    nn = Nv[sel] - .035 * g
    out[sel] = nn / np.linalg.norm(nn, axis=1, keepdims=True)
    return out


def shade(G, skin=None, bg=BG):
    """the hero 3D look (sRGB float HxWx3 0..1)"""
    S = G["size"]
    hit, mat = G["hit"], G["mat"]
    A = albedo(G, skin)
    out = np.empty((S, S, 3), F32)
    out[:] = bg
    if not hit.any():
        return out
    idx = np.nonzero(hit)
    Nv = G["Nv"][idx].astype(float)
    L = np.asarray(G["light"], float)
    sh = G["shadow"][idx].astype(float)
    ao = G["ao"][idx].astype(float)
    alb = _lin(A[idx])
    M = mat[idx]
    skinlike = np.isin(M, SKINLIKE)
    if _knob("apore") and skinlike.any():
        Nv = _pores(G, idx, Nv, skinlike)
    ndl = Nv @ L
    fres = np.clip(1 - Nv[:, 2], 0, 1)
    if _knob("askin"):
        # 1 key: wrapped diffuse whose wrap is widest in red (light scattered under the skin leaks past the
        #   terminator), and a shadow whose penumbra goes warm (s, s^1.5, s^2)
        wrap = np.where(skinlike[:, None], np.array((.5, .22, .14)), np.array((.08, .08, .08)))
        key = np.clip((ndl[:, None] + wrap) / (1 + wrap), 0, 1) ** 1.6
        shc = np.stack([sh ** .8, sh ** 1.6, sh ** 2.2], -1)
        shc = np.where(skinlike[:, None], shc, sh[:, None])
        c_key = np.array((1.0, .9, .8)) * 1.95 * key * shc
        # 2 sky fill from above, by n.y, occluded
        sky = np.sqrt(np.clip(.5 + .5 * Nv[:, 1], 0, 1))[:, None] * np.array((.2, .25, .34)) * ao[:, None]
        # 3 ground / body bounce from below, warm
        bdir = norm((-L[0] * .5, -.75, .3))
        bnc = np.clip(Nv @ bdir, 0, 1)[:, None] * np.array((.26, .18, .12)) * ao[:, None]
        # 4 rim from behind on the shadow side
        rdir = norm((-L[0] * 1.3 + .2, .25, -.55))
        rim = (np.clip(Nv @ rdir, 0, 1) * fres ** 2)[:, None] * np.array((.5, .5, .55))
        # 5 fake subsurface: a red fresnel glow, stronger where the key reaches
        sss = (fres ** 2 * (.25 + .75 * np.clip(ndl, 0, 1) * sh))[:, None] * np.array((.45, .1, .06))
        sss = sss * skinlike[:, None]
        lit = alb * (c_key + sky + bnc) + alb * rim + alb ** .5 * sss * .6
    else:
        lit = alb * (np.clip(ndl, 0, 1) * sh * 1.6 + .35)[:, None]
    # wet / glossy highlights: eyes (the catchlight toward the light) and a soft sheen on the lower lip
    hv = norm(L + np.array((0, 0, 1)))
    spec = np.clip(Nv @ hv, 0, 1)
    eye = np.isin(M, (SCLERA, IRIS, PUPIL, CORNEA))
    lit += (eye * spec ** 120 * 2.5 * sh)[:, None]
    lit += ((M == LIP) * spec ** 24 * .18 * sh)[:, None]
    # skin: a faint broad sheen (forehead, nose bridge, cheekbone catch the key), never a plastic hot spot
    lit += ((np.isin(M, (SKIN, LID))) * spec ** 18 * .06 * sh)[:, None] * np.array((1, .95, .9))
    lit += ((M == NAIL) * spec ** 40 * .3 * sh)[:, None]
    lit += ((M == HAIR) * spec ** 14 * .1 * sh)[:, None] * np.array((1, .9, .75))
    # tone map: gentle shoulder
    # tone map on luminance, hue kept (a per-channel shoulder clips red first and drifts highlights to cream-yellow)
    lum = lit @ np.array((.2126, .7152, .0722))
    lm2 = lum / (1 + .25 * lum)
    lit = lit * (lm2 / np.maximum(lum, 1e-6))[:, None] * 1.12
    # bright light desaturates a little (film shoulder), so the lit top is a lighter skin, neither cream nor orange
    l2 = lit @ np.array((.2126, .7152, .0722))
    k = np.clip((l2 - .45) * .5, 0, .2)[:, None]
    lit = lit + (l2[:, None] - lit) * k
    mx = lit.max(1, keepdims=True)
    lit = np.where(mx > 1, lit / np.maximum(mx, 1e-6), lit)          # never clip a channel: scale the colour
    out[idx] = _srgb(lit)
    return out


# ------------------------------------------------------------------------------------------------ strokes
def _prof(t, taper):
    if taper == "ends":          # the lip slit: darkest and widest at the corners (D7)
        return .55 + .65 * np.abs(2 * t - 1)
    if taper:
        return np.sin(np.pi * t) * .7 + .3
    return 1.0


def stroke(img, pts, width, color, vis=None, taper=True, alpha=1.0):
    """anti-aliased polyline into img (HxWx3 float) - width in px; tapered ends read hand-drawn; segments whose
    ends are both hidden are skipped"""
    pts = np.asarray(pts, float)
    if len(pts) < 2:
        return
    n = len(pts)
    color = np.asarray(color, F32)
    H, W = img.shape[:2]
    for i in range(n - 1):
        if vis is not None and not (vis[i] or vis[i + 1]):
            continue
        a, b = pts[i], pts[i + 1]
        t0, t1 = i / (n - 1), (i + 1) / (n - 1)
        w0 = width * _prof(t0, taper)
        w1 = width * _prof(t1, taper)
        r = max(w0, w1) / 2 + 1.5
        x0, x1 = int(max(0, np.floor(min(a[0], b[0]) - r))), int(min(W, np.ceil(max(a[0], b[0]) + r)))
        y0, y1 = int(max(0, np.floor(min(a[1], b[1]) - r))), int(min(H, np.ceil(max(a[1], b[1]) + r)))
        if x1 <= x0 or y1 <= y0:
            continue
        yy, xx = np.mgrid[y0:y1, x0:x1] + .5
        ba = b - a
        L2 = max(ba @ ba, 1e-9)
        h = np.clip(((xx - a[0]) * ba[0] + (yy - a[1]) * ba[1]) / L2, 0, 1)
        d = np.hypot(xx - a[0] - h * ba[0], yy - a[1] - h * ba[1])
        w = (w0 + (w1 - w0) * h) / 2
        cov = np.clip(w + .5 - d, 0, 1) * alpha
        reg = img[y0:y1, x0:x1]
        reg[:] = reg * (1 - cov[..., None]) + color * cov[..., None]


LINE_W = dict(lid=1.0, lip=1.0, brow=.0, nostril=.8, ear=.7, crease=.6, knuckle=.6, nail=.3, contour=.9)


def edge_maps(G):
    """silhouette, depth-jump and normal-crease edge masks (float 0..1) from the G-buffer"""
    hit, depth, Nv, mat = G["hit"], G["depth"], G["Nv"], G["mat"]
    sc = G["view"].scale
    sil = np.zeros(hit.shape, F32)
    for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        sil = np.maximum(sil, (hit & ~np.roll(np.roll(hit, dy, 0), dx, 1)).astype(F32))
    dz = np.where(hit, depth, -1e3).astype(float)
    dep = np.zeros(hit.shape, F32)
    cre = np.zeros(hit.shape, F32)
    for dy, dx in ((0, 1), (1, 0)):
        z2 = np.roll(np.roll(dz, dy, 0), dx, 1)
        h2 = np.roll(np.roll(hit, dy, 0), dx, 1)
        both = hit & h2
        jump = np.abs(dz - z2) * sc           # px of depth per px step
        # rule: a nail plate's rim is not an overlap edge (thin raised plate -> a black blob at toe / finger size)
        m2 = np.roll(np.roll(mat, dy, 0), dx, 1)
        nailrim = (mat == NAIL) | (m2 == NAIL)
        # rule: a grazing surface changes depth fast without any overlap - the jump must beat what the normals on
        # both sides predict (slope = tan of the surface tilt, px of depth per px)
        sl = np.sqrt(Nv[..., 0] ** 2 + Nv[..., 1] ** 2) / np.maximum(np.abs(Nv[..., 2]), .12)
        sl2 = np.roll(np.roll(sl, dy, 0), dx, 1)
        pred = np.minimum(np.minimum(sl, sl2), 8.0) * 1.5
        dep = np.maximum(dep, (both & (jump > 2.5 + pred) & ~nailrim).astype(F32))
        n2 = np.roll(np.roll(Nv, dy, 0), dx, 1)
        cosang = (Nv * n2).sum(-1)
        cre = np.maximum(cre, np.clip((.82 - cosang) / .12, 0, 1) * both)
    return sil, dep, cre


# material pairs whose boundary an artist draws (hairline, lid on the eye, nail plate, cloth edge); skin-lip is left to
# the lip line, iris/pupil are fills
_DRAWN_PAIRS = {frozenset(p) for p in ((SKIN, HAIR), (LID, HAIR), (SKIN, SCLERA), (LID, SCLERA), (LID, IRIS), (SKIN, IRIS),
                                        (SKIN, CLOTH), (SKIN, CLOTH2), (CLOTH, CLOTH2), (SKIN, SHOE),
                                        (CLOTH, SHOE), (CLOTH2, SHOE), (SKIN, BROW), (HAIR, CLOTH), (SCLERA, IRIS))}


def valley_lines(G):
    """the creases where two forms press together (fingers side by side, the thumb web, toes, a lip corner): the
    surface's depth is CONCAVE across them - the centre lies behind both sides. Our rule: second difference of the
    view depth over 2-4 px in four directions, kept where it exceeds ~1.5 px of depth and is the local maximum
    (thin line)."""
    from scipy.ndimage import maximum_filter
    hit = G["hit"]
    z = np.where(hit, G["depth"] * G["view"].scale, np.nan).astype(np.float64)
    S = G["size"]
    out = np.zeros(z.shape)
    for k in (2, 3, 4):
        k = max(1, int(round(k * S / 384)))
        for dy, dx in ((0, k), (k, 0), (k, k), (k, -k)):
            a = np.roll(np.roll(z, dy, 0), dx, 1)
            b = np.roll(np.roll(z, -dy, 0), -dx, 1)
            out = np.fmax(out, (a + b - 2 * z) / (k / 2))
    out = np.nan_to_num(out) * hit
    thin = out >= maximum_filter(out, size=3) * .75
    v = np.clip((out - .8) / 1.0, 0, 1) * thin
    f = G["part"].face_frame()
    if f is not None:
        # rule (D6): no valley lines on the front of the face - the nose and lips get their named lines only
        Hs = float(f.get("scale", .23))
        w_ = ((G["P"].astype(float) - np.asarray(f["origin"], float)) @ np.asarray(f["z"], float)) / Hs
        v = v * ~(np.isin(G["mat"], (SKIN, LID, LIP, MOUTH, TEETH)) & (w_ > .15))
    return v


def mat_edges(G):
    hit, mat = G["hit"], G["mat"]
    e = np.zeros(hit.shape, F32)
    for dy, dx in ((0, 1), (1, 0)):
        m2 = np.roll(np.roll(mat, dy, 0), dx, 1)
        h2 = np.roll(np.roll(hit, dy, 0), dx, 1)
        diff = hit & h2 & (mat != m2)
        if not diff.any():
            continue
        ys, xs = np.nonzero(diff)
        ok = np.array([frozenset((int(a), int(b))) in _DRAWN_PAIRS for a, b in zip(mat[ys, xs], m2[ys, xs])], bool)
        e[ys[ok], xs[ok]] = 1
    return e


def lineart(G, ink=(.1, .08, .08), paper=(.98, .97, .94), base=None):
    """line drawing: silhouette heavier, depth jumps medium, creases light, plus the named lines"""
    S = G["size"]
    img = np.empty((S, S, 3), F32)
    img[:] = paper if base is None else base
    sil, dep, cre = edge_maps(G)
    w = 1.0 * S / 512
    # rule: line weight by role - outer contour heaviest, overlaps (depth jumps) medium, form creases light
    from scipy.ndimage import grey_dilation, gaussian_filter
    sil2 = grey_dilation(sil, size=(max(2, int(round(2.4 * w))),) * 2)
    mb = mat_edges(G)
    val = valley_lines(G) if _knob("avalley") else np.zeros_like(sil)
    m = np.maximum.reduce([sil2 * 1.0, dep * .9, cre * .55, mb * .8, val])
    m = np.clip(gaussian_filter(m, .5), 0, 1)
    if _knob("ahatch") and G["hit"].any():
        # rule: the shadow side gets one set of parallel hatch lines (45 deg, from the light), denser in the core
        # shadow and cast shadows; never on the lit side, never past the contour
        L = np.asarray(G["light"], float)
        ndl = (G["Nv"] * L).sum(-1)
        dark = np.clip((-.05 - ndl) / .3, 0, 1) * G["hit"]                 # core shadow only, no half-tones
        dark = np.maximum(dark, np.clip((.4 - G["shadow"]) * 2.5, 0, 1) * G["hit"])
        f = G["part"].face_frame()
        if f is not None:
            # rule: no hatching on the front of the face (it reads as an engraving filter); sides and neck keep it
            Hs = float(f.get("scale", .23))
            w_ = ((G["P"].astype(float) - np.asarray(f["origin"], float)) @ np.asarray(f["z"], float)) / Hs
            dark = dark * ~(np.isin(G["mat"], (SKIN, LID, LIP)) & (w_ > .2))
        dark = gaussian_filter(dark.astype(F32), 1.5 * w)
        yy, xx = np.mgrid[0:S, 0:S].astype(F32)
        per = 7 * w
        ph = np.abs(((xx + yy) / per) % 1 - .5) * per          # px from the nearest hatch line
        width = .35 + .9 * dark
        hatch = np.clip(width - ph + .5, 0, 1) * (dark > .12) * .55
        img = img * (1 - hatch[..., None]) + np.asarray(ink, F32) * hatch[..., None]
    img = img * (1 - m[..., None]) + np.asarray(ink, F32) * m[..., None]
    for name, L, xy, vis in G["lines2d"]:
        wt = LINE_W.get(L.kind, .7) * L.weight * 1.6 * w
        if wt <= 0:
            continue
        stroke(img, xy, wt, ink, vis, taper="ends" if L.kind == "lip" else True)
    for name, L, xy, vis in G["lines2d"]:
        if L.kind == "brow":       # brows as a few tapered hatch strokes along the curve, not one outline
            stroke(img, xy, 3.2 * w * L.weight, ink, vis, alpha=.85)
    return img.astype(F32)


# ------------------------------------------------------------------------------------------------ anime cel
def _hue_shadow(c):
    """one shadow tone per colour: darker, warmer-purple, a little more saturated (never grey)"""
    c = np.asarray(c, F32)
    return np.clip(c * np.array((.78, .64, .72), F32) + np.array((.02, 0, .03), F32), 0, 1)


def cel(G, skin=None, bg=BG):
    S = G["size"]
    hit, mat = G["hit"], G["mat"]
    A = albedo(G, skin, zones=False)      # cel: flat base colours, no painted zones
    out = np.empty((S, S, 3), F32)
    out[:] = bg
    if not hit.any():
        return out
    L = np.asarray(G["light"], float)
    Nv = G["Nv"].astype(float)
    ndl = (Nv * L).sum(-1)
    # rule: one shadow tone on the side planes (a cel artist shades the turning planes, not only the back)
    shadow = (ndl < .22) | (G["shadow"] < .45)
    f = G["part"].face_frame()
    if f is not None and _knob("aface"):
        # rule: the face shadow is a threshold in face space (no N.L blotches): light angle around the face's up axis
        # decides how far the shadow comes in from the far edge; sockets, the underside of the nose and lower lip
        # and under the chin are always shadow
        R = G["view"].R
        fx, fy, fz = (np.asarray(f[k], float) @ R.T for k in ("x", "y", "z"))   # face axes in view space
        lh = L - fy * (L @ fy)
        th = np.arctan2(lh @ fx, lh @ fz)                                   # + = light from the face's +x side
        H = float(f.get("scale", .23))
        o = np.asarray(f["origin"], float)
        face = hit & np.isin(mat, (SKIN, LID, LIP))
        P = G["P"].astype(float)
        u = ((P - o) @ np.asarray(f["x"], float)) / H                       # -0.3..0.3 across the face
        v = ((P - o) @ np.asarray(f["y"], float)) / H                       # -0.5 chin .. 0.5 crown
        w = ((P - o) @ np.asarray(f["z"], float)) / H
        away = -np.sign(th) * u                                             # + on the side away from the light
        reach = .32 - .3 * np.clip(abs(th) / (np.pi / 2), 0, 1) ** .8        # shadow comes in from the far edge
        # rule: on the nose band the shadow hugs the nose side plane (the boundary bends toward the midline)
        lm = G["part"].landmarks()
        b_, n_ = lm_get(lm, "brow_l"), lm_get(lm, "nose_base")
        vb = ((b_ - o) @ np.asarray(f["y"], float)) / H if b_ is not None else .07
        vn = ((n_ - o) @ np.asarray(f["y"], float)) / H if n_ is not None else -.21
        band = np.clip(1 - np.abs(v - (vb + vn) / 2) / ((vb - vn) / 2 + 1e-6), 0, 1)
        thr = reach - .1 * band * (abs(th) > .25)
        fs = face & (away > thr) & (w > -.2)
        # rule: the nose casts its own shape onto the far cheek - inside the nose band, close to the midline, on the
        # side away from the light, the turning planes of the nose go to shadow
        nr = lm_get(lm, "nose_root") if lm_get(lm, "nose_root") is not None else b_
        if n_ is not None and nr is not None and abs(th) > .15:
            vr = ((nr - o) @ np.asarray(f["y"], float)) / H
            nb_ = (v < vr + .02) & (v > vn - .01) & (away > -.01) & (away < .1) & (w > .25)
            fs |= face & nb_ & (ndl < .35)
        side = face & (w <= -.2) & (ndl < .05)
        # under the nose and under the lower lip / chin: a fixed under-plane threshold (light is from above)
        under = face & (Nv[..., 1] < -.75)
        shadow = np.where(face, fs | side | under | (G["shadow"] < .3), shadow)
    if _knob("afringe"):
        hair = hit & (mat == HAIR)
        if hair.any():
            # rule: the fringe casts a band on the forehead below it (shift the hair mask down a few px)
            k = max(2, S // 80)
            cast = np.zeros_like(hair)
            for i in range(1, k + 1):
                cast[i:] |= hair[:-i]
            shadow |= cast & hit & np.isin(mat, (SKIN, LID))
    # rule: cel shadow shapes are designed, not noisy - drop specks and fill pinholes (a median over ~1% of the frame)
    from scipy.ndimage import median_filter
    k = max(3, (S // 100) | 1)
    shadow = median_filter(shadow.astype(np.uint8), size=k).astype(bool) & hit
    # ... and no islands: shadow (or light) pieces smaller than ~0.15% of the figure merge into their surroundings
    from scipy.ndimage import label
    amin = max(12, int(hit.sum() * .005))
    for val in (True, False):
        lab, nl = label((shadow == val) & hit)
        if nl:
            sizes = np.bincount(lab.ravel())
            small = (sizes < amin)
            small[0] = False
            shadow[small[lab]] = not val
    base = A
    sh = _hue_shadow(base)
    col = np.where(shadow[..., None], sh, base)
    # hair: one highlight band (the anime "angel ring") where the hair faces up-and-toward the light, never in shadow
    hairm = hit & (mat == HAIR) & ~shadow
    if hairm.any():
        band = hairm & (np.abs(Nv[..., 1] - .5) < .1) & (ndl > .35)
        col = np.where(band[..., None], np.clip(base * 1.25 + .06, 0, 1), col)
    # eyes: dark pupil + iris keep, plus one highlight dot toward the light
    out[hit] = col[hit]
    hv = norm(L + np.array((0, 0, 1)))
    spec = (Nv * hv).sum(-1)
    eye = hit & np.isin(mat, (IRIS, PUPIL, SCLERA, CORNEA)) & (spec > .985)
    out[eye] = (1, 1, 1)
    # coloured outline: silhouette and depth jumps in a dark version of the local colour, plus the named lines
    sil, dep, cre = edge_maps(G)
    from scipy.ndimage import grey_dilation
    line = np.maximum(grey_dilation(sil, size=(2, 2)), dep)
    dark = np.clip(_hue_shadow(_hue_shadow(base)) * .7, 0, 1)
    lc = np.where(hit[..., None], dark, np.array((.15, .1, .1), F32))
    # silhouette pixels on the background take the adjacent fill's dark colour
    lcf = grey_dilation(lc, size=(3, 3, 1))
    lc = np.where(hit[..., None], lc, lcf)
    out = out * (1 - line[..., None]) + lc * line[..., None]
    w = S / 512
    for name, Lr, xy, vis in G["lines2d"]:
        if Lr.kind in ("lid", "lip", "brow", "nostril"):
            wt = {"lid": 2.4, "lip": 1.3, "brow": 2.6, "nostril": 1.1}[Lr.kind] * w
            stroke(out, xy, wt, (.18, .1, .1) if Lr.kind != "brow" else (.3, .2, .15), vis,
                   taper="ends" if Lr.kind == "lip" else True)
    return out.astype(F32)


# ------------------------------------------------------------------------------------------------ pixel art
def _hsv(c):
    import colorsys
    return np.array(colorsys.rgb_to_hsv(*np.clip(c, 0, 1)))


def _rgb(h):
    import colorsys
    return np.array(colorsys.hsv_to_rgb(h[0] % 1, np.clip(h[1], 0, 1), np.clip(h[2], 0, 1)))


def _ramp(cols, n=3, mat=None):
    """n tones of one material, SYNTHESISED like a pixel artist builds a ramp (not sampled from the render, whose
    shadows mix in the blue sky fill and go grey): levels evenly spaced in luminance between the material's dark and
    light ends; each level = the lit colour moved in HSV - value to the level, darker tones shift hue (skin toward
    red, other materials toward blue-violet) and gain saturation, the top tone shifts a little toward yellow but
    keeps its saturation (never cream)."""
    W = np.array((.3, .59, .11))
    lum = cols @ W
    lo, hi = np.quantile(lum, .06), np.quantile(lum, .94)
    top = cols[lum >= np.quantile(lum, .7)].mean(0)
    h, sat, v = _hsv(top)
    skinlike = mat in SKINLIKE
    target = 0.0 if skinlike else 250 / 360
    out = []
    for i, l in enumerate(np.linspace(lo, hi, n)):
        t = 1 - i / max(n - 1, 1)                      # 1 = darkest, 0 = lightest
        d = ((target - h + .5) % 1) - .5              # signed hue distance to the shadow target
        hh = h + np.clip(d, -1, 1) * (.06 if skinlike else .05) * t / max(abs(d), 1e-6) * min(abs(d), .1) / .1
        if t == 0:
            hh = h + (((60 / 360 - h + .5) % 1) - .5) * .06
        ss = sat * (1 + (.35 if skinlike else .2) * t)
        c = _rgb((hh, ss, v))
        c = c * (l / max(c @ W, 1e-6))                  # set the tone's luminance
        out.append(np.clip(c, 0, 1))
    return np.array(out)


def pixel(G, size, shaded=None, skin=None, bg=BG, tones=None):
    """pixel art at `size` x `size` from the hero G-buffer (uint8 HxWx3). Steps: majority material per cell,
    per-material tone ramp, landmark redraw of the face features, orphan cleanup, selective outline."""
    S = G["size"]
    f = S // size
    if tones is None:
        tones = 4 if size >= 48 else 3      # rule: light / mid / shadow + a core-shadow tone from 48 px, 3 below
    assert f * size == S, "size must divide the G-buffer size"
    img = shade(G, skin, bg) if shaded is None else shaded
    mat = np.where(G["hit"], G["mat"].astype(np.int32), -1)
    # 1 reduce: majority material per cell (background counts), mean colour of that material in the cell
    mc = mat.reshape(size, f, size, f).transpose(0, 2, 1, 3).reshape(size, size, f * f)
    ic = img.reshape(size, f, size, f, 3).transpose(0, 2, 1, 3, 4).reshape(size, size, f * f, 3)
    ids = np.unique(mat)
    cnt = np.stack([(mc == m).sum(-1) for m in ids], -1)
    win = ids[cnt.argmax(-1)]
    # rule: a part covering at least 40% of a cell wins over the background (thin fingers / limbs keep their pixels)
    fg_cnt = (mc >= 0).sum(-1)
    if (ids >= 0).any():
        fg_ids = ids[ids >= 0]
        fcnt = np.stack([(mc == m).sum(-1) for m in fg_ids], -1)
        fwin = fg_ids[fcnt.argmax(-1)]
        # ... unless the cell is a GAP: a full background column (or row) with figure on both sides of it (between the
        # legs, between an arm and the body) - gaps keep the silhouette readable
        fgc = (mc >= 0).reshape(size, size, f, f)
        colbg = ~fgc.any(2)                                    # (size, size, f): column j all background
        rowbg = ~fgc.any(3)
        idx = np.arange(f)

        def gap(bgline, fgany):
            left = (fgany & (idx < f // 2)).any(-1)
            right = (fgany & (idx >= f // 2)).any(-1)
            mid = bgline[..., f // 4: f - f // 4].any(-1)
            return mid & left & right
        isgap = gap(colbg, fgc.any(2)) | gap(rowbg, fgc.any(3))
        win = np.where((win < 0) & (fg_cnt >= .4 * f * f) & ~isgap, fwin, win)
        # ambiguous cells (25-75% figure) follow their neighbours, so a thin limb or a gap is a clean run of pixels,
        # never a checkerboard
        from scipy.ndimage import uniform_filter
        amb = (fg_cnt >= .25 * f * f) & (fg_cnt <= .75 * f * f)
        fgm = (win >= 0).astype(float)
        nb = uniform_filter(fgm, 3, mode="constant") * 9 - fgm          # figure neighbours out of 8
        win = np.where(amb & (win < 0) & (nb >= 5), fwin, win)
        win = np.where(amb & (win >= 0) & (nb <= 2), -1, win)
    sel = mc == win[..., None]
    col = (ic * sel[..., None]).sum(2) / np.maximum(sel.sum(-1), 1)[..., None]
    out = np.empty((size, size, 3), F32)
    out[:] = bg
    fg = win >= 0
    # 2 tones: each material snaps to its own small ramp (luminance nearest)
    for m in np.unique(win[fg]):
        s = win == m
        cs = col[s]
        n = tones if s.sum() >= 6 else 1
        rp = _ramp(cs, n, int(m)) if n > 1 else cs.mean(0, keepdims=True)
        lum = cs @ np.array((.3, .59, .11))
        if _knob("asmooth") and n > 1:
            # rule: tone bands follow the big form, not every bump - pick the tone from the luminance smoothed inside
            # the material (normalised Gaussian, ~0.7 px at the target size)
            from scipy.ndimage import gaussian_filter
            full = np.zeros((size, size))
            full[s] = lum
            wgt = gaussian_filter(s.astype(float), .7)
            lum = (gaussian_filter(full, .7) / np.maximum(wgt, 1e-6))[s]
        rl = rp @ np.array((.3, .59, .11))
        out[s] = rp[np.abs(lum[:, None] - rl[None]).argmin(1)]
    out[~fg] = bg
    keep = np.zeros((size, size), bool)
    # rule: below ~24 px of head the sclera / iris pixels are noise - fill them with the surrounding skin (a touch
    # darker: the socket) and let the redraw place the eye by rule
    hp = _head_px(G, f)
    if _knob("aredraw") and hp is not None and hp < 26:
        eyec = np.isin(win, (SCLERA, IRIS, PUPIL, CORNEA, LASH))
        if eyec.any():
            sk = np.isin(win, (SKIN, LID))
            base = out[sk].mean(0) if sk.any() else np.array(MAT_RGB[SKIN], F32)
            out[eyec] = base * .9
            win = np.where(eyec, SKIN, win)
    if _knob("aredraw") and hp is not None and 26 <= hp < 64:
        # rule: the iris is redrawn by rule under 64 px of head - its downsampled cells (grey-green bleed) go to sclera
        ic = np.isin(win, (IRIS, PUPIL, CORNEA))
        if ic.any():
            scl = win == SCLERA
            out[ic] = out[scl].mean(0) if scl.any() else out[ic].mean(0) * 1.4
            win = np.where(ic, SCLERA, win)
    if _knob("aredraw") and hp is not None and hp < 48:
        # rule: below ~48 px of head the lip masses are noise that reads as an open mouth - they become the local
        # skin and the mouth is redrawn as a slit from the lip line
        mm = np.isin(win, (LIP, MOUTH, TEETH))
        if mm.any():
            from scipy.ndimage import uniform_filter
            sk = np.isin(win, (SKIN, LID)).astype(float)
            num = np.stack([uniform_filter(out[..., i] * sk, 5, mode="constant") for i in range(3)], -1)
            den = uniform_filter(sk, 5, mode="constant")[..., None]
            loc = np.where(den > 1e-6, num / np.maximum(den, 1e-6), out)
            out[mm] = loc[mm]
            win = np.where(mm, SKIN, win)
        _flat_muzzle(G, out, win, f)
    # 3 cluster cleanup: orphan pixels take the majority of their 8 neighbours (inside the same material only)
    if _knob("aclean"):
        out = _orphans(out, win, keep)
    # 4 redraw features at the target size from projected landmarks / lines
    if _knob("aredraw"):
        _redraw(G, out, keep, win, size, f, skin)
    # 4b valley creases (where two forms press together: the legs, an arm against the body) as a 1 px darker seam,
    # so touching legs stay two legs at sprite size (critic9 11:39 D-gap)
    if _knob("apxvalley") and size <= 128:
        vl = valley_lines(G).reshape(size, f, size, f).max((1, 3))
        seam = (vl > .5) & (win >= 0) & ~keep & ~np.isin(win, (SCLERA, IRIS, PUPIL, LID, LIP, MOUTH, BROW))
        seam &= np.isin(win, (CLOTH, CLOTH2, SHOE))         # never on skin (the face would blotch)
        if seam.any():
            out[seam] = _hue_shadow(out[seam]) * .8
    # 5 selective outline: the outer ring of the figure in a darker hue of its own fill, lighter on the lit side
    if _knob("aoutline"):
        _sel_outline(G, out, win, keep, size, bg)
    return (np.clip(out, 0, 1) * 255 + .5).astype(np.uint8)


def _head_px(G, f):
    lm = G["lm2d"]
    cr = lm.get("crown") or lm.get("crown_L")
    ch = lm.get("chin")
    return None if cr is None or ch is None else abs(cr[1] - ch[1]) / f


def _flat_muzzle(G, out, win, f):
    """rule (small heads): the muzzle between the nose base and the chin is one or two flat skin tones - the sculpt's
    small shadow pockets there read as a hole at this size; the slit and the nose shadow are redrawn on top"""
    lm = G["lm2d"]
    get = lambda *ns: next((lm[n] for n in ns if n in lm), None)
    ml, mr, nb, ch = get("mouth_L", "mouth_l"), get("mouth_R", "mouth_r"), get("nose_base"), get("chin_front", "chin")
    if ml is None or mr is None or nb is None or ch is None:
        return
    x0 = int(np.floor(min(ml[0], mr[0]) / f)) - 1
    x1 = int(np.floor(max(ml[0], mr[0]) / f)) + 1
    y0 = int(np.floor(nb[1] / f)) + 1
    y1 = int(np.floor((ml[1] + ch[1]) / 2 / f))
    H, W = win.shape
    x0, x1, y0, y1 = max(0, x0), min(W - 1, x1), max(0, y0), min(H - 1, y1)
    if x1 < x0 or y1 < y0:
        return
    box = (slice(y0, y1 + 1), slice(x0, x1 + 1))
    sk = np.isin(win[box], (SKIN, LID))
    if sk.sum() < 3:
        return
    reg = out[box]
    cols = reg[sk]
    lum = cols @ np.array((.3, .59, .11))
    lit = cols[lum >= np.median(lum)].mean(0)
    shd = cols[lum < np.median(lum)].mean(0) if (lum < np.median(lum)).any() else lit
    # two tones: lit and shadow side split by the median, so a turned head keeps its shadow side
    reg[sk] = np.where((lum >= np.median(lum) - 1e-6)[:, None], lit, shd)
    out[box] = reg


def _orphans(out, win, keep):
    H, W = win.shape
    o = out.copy()
    key = (np.round(out * 255).astype(np.int64) * np.array((65536, 256, 1))).sum(-1)
    for y in range(H):
        for x in range(W):
            if win[y, x] < 0 or keep[y, x]:
                continue
            c = key[y, x]
            nb4 = [key[yy, xx] for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)) if 0 <= yy < H and 0 <= xx < W]
            if c in nb4:
                continue
            blk, pos = [], []
            for yy in range(max(0, y - 1), min(H, y + 2)):
                for xx in range(max(0, x - 1), min(W, x + 2)):
                    if (yy, xx) != (y, x) and win[yy, xx] == win[y, x]:
                        blk.append(key[yy, xx])
                        pos.append((yy, xx))
            if len(blk) < 4:
                continue
            v, cnt = np.unique(blk, return_counts=True)
            if cnt.max() >= 3:
                yy, xx = pos[blk.index(v[cnt.argmax()])]
                o[y, x] = out[yy, xx]
    return o


def _put(out, keep, x, y, c, rel=None):
    H, W = keep.shape
    xi, yi = int(np.floor(x)), int(np.floor(y))
    if 0 <= xi < W and 0 <= yi < H:
        if rel is not None and keep[yi, xi]:
            return
        # rel: the mark is at least this much darker than what it is drawn on (a slit stays a slit in shadow too)
        out[yi, xi] = c if rel is None else np.minimum(c, _hue_shadow(out[yi, xi]) * rel)
        keep[yi, xi] = True


def _line_px(out, keep, xy, c, vis=None, win=None, rel=None):
    """1 px line through projected points (DDA), only on the figure and where visible"""
    for i in range(len(xy) - 1):
        if vis is not None and not (vis[i] and vis[i + 1]):
            continue
        a, b = xy[i], xy[i + 1]
        n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1]), 1) * 2) + 1
        for t in np.linspace(0, 1, n):
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            xi, yi = int(np.floor(x)), int(np.floor(y))
            if win is not None and not (0 <= yi < win.shape[0] and 0 <= xi < win.shape[1] and win[yi, xi] >= 0):
                continue
            _put(out, keep, x, y, c, rel)


def _redraw(G, out, keep, win, size, f, skin):
    """rule: features are placed by rule at the target size, never left to survive downsampling by luck"""
    lm = G["lm2d"]
    sc = 1.0 / f
    skin_c = np.array(MAT_RGB[SKIN] if skin is None else SKIN_TONES.get(skin, skin), F32)
    if (G.get("colors") or {}).get(SKIN) is not None:
        skin_c = np.array(G["colors"][SKIN], F32)
    head_px = None
    def g2(*names):
        for n in names:
            for k in (n, n[:-2] + n[-2:].upper()):
                if k in lm:
                    return lm[k]
        return None
    cr, ch = g2("crown"), g2("chin")
    if cr is not None and ch is not None:
        head_px = abs(cr[1] - ch[1]) * sc
    dark = np.clip(skin_c * np.array((.5, .38, .38)), 0, 1)
    eye_c = np.array((.16, .1, .09), F32)
    lid_rows = {}
    bx = [xy[:, 0].mean() * sc for name, L, xy, vis in G["lines2d"] if L.kind == "brow" and L.redraw]
    brow_mid = float(np.mean(bx)) if len(bx) >= 2 else None
    ey_ = [e for e in (g2("pupil_l", "eye_l"), g2("pupil_r", "eye_r")) if e is not None]
    eye_row = float(np.mean([e[1] for e in ey_])) * sc if ey_ else None
    for name, L, xy, vis in G["lines2d"]:
        if not L.redraw:
            continue
        p = xy * sc
        if L.kind == "brow":
            if head_px is not None and head_px < 14:
                continue
            q, qv = p, vis
            if head_px is not None and head_px < 48 and brow_mid is not None:
                # rule (no unibrow): at small sizes a brow is its outer part only, and keeps >= 1 px clear of the
                # midline between the brows (the glabella stays skin)
                inner_first = abs(p[0][0] - brow_mid) < abs(p[-1][0] - brow_mid)
                k = int(round(len(p) * .3))
                q = p[k:] if inner_first else p[:len(p) - k]
                qv = None if vis is None else (vis[k:] if inner_first else vis[:len(vis) - k])
                ok = np.abs(np.floor(q[:, 0]) + .5 - brow_mid) >= 1.5
                q, qv = q[ok], (None if qv is None else qv[ok])
                if len(q) < 2:
                    continue
            bc = np.array(MAT_RGB[BROW], F32) * .8
            if head_px is not None and head_px < 28:
                # rule: a small brow is one row tall and a dark SKIN tone (the eyes stay the darkest marks)
                q = q.copy()
                q[:, 1] = np.floor(np.median(q[:, 1])) + .5
                bc = np.clip(skin_c * np.array((.58, .45, .42)), 0, 1)
            if head_px is not None and head_px < 48 and eye_row is not None:
                # rule: one skin row between brow and eye at small sizes (else brow + eye fuse into a dark block)
                q = q.copy()
                top = np.floor(eye_row) - (1 if head_px >= 24 else 0)          # the eye's top row
                q[:, 1] += min(0.0, (top - 2) - np.floor(q[:, 1].max()))
            _line_px(out, keep, q, bc, qv, win)
        elif L.kind == "lip":
            if head_px is not None and head_px < 8:
                continue
            mc = np.clip(np.array(MAT_RGB[LIP], F32) * .55, 0, 1)
            # rule: the mouth at small size is a short line, narrower than the eyes' span
            q = p if head_px is None or head_px >= 20 else p[len(p) // 5: len(p) - len(p) // 5]
            if head_px is not None and head_px < 48:
                # a closed neutral mouth = ONE dark slit row (corners may drop a row at >= 24 px), then at most one
                # lighter lip row under its middle; never dark around red
                q = q.copy()
                row = np.floor(np.median(q[:, 1]))
                q[:, 1] = row + .5
                mc = np.clip(skin_c * np.array((.55, .38, .38)), 0, 1)
                # ONE colour for the whole slit: darker than the darkest pixel it crosses (no dark + red pairs)
                ys_ = np.clip(np.floor(q[:, 1]).astype(int), 0, out.shape[0] - 1)
                xs_ = np.clip(np.floor(q[:, 0]).astype(int), 0, out.shape[1] - 1)
                under = out[ys_, xs_]
                dk = under[np.argmin(under @ np.array((.3, .59, .11)))]
                mc = np.minimum(mc, _hue_shadow(dk) * .72)
                _line_px(out, keep, q, mc, vis, win)
                if head_px >= 24 and len(q) >= 4:
                    m4 = q[len(q) // 4: len(q) - len(q) // 4].copy()
                    m4[:, 1] += 1
                    lc = np.clip(np.array(MAT_RGB[LIP], F32) * .5 + skin_c * .45, 0, 1)
                    _line_px(out, keep, m4, lc, None, win)
                continue
            _line_px(out, keep, q, mc, vis, win)
        elif L.kind == "nostril":
            if head_px is not None and head_px < 14:
                continue
            # nose shadow: one pixel under the nose on the shadow side
            if vis is not None and vis.any():
                j = len(p) // 2
                _put(out, keep, p[j][0], p[j][1], dark)
        elif L.kind == "lid":
            # rule: a lid line needs ~3 px of eye; below that the eye is one dark pixel and a lid line only adds a bar
            if head_px is not None and head_px < 40:
                continue
            _line_px(out, keep, p, eye_c, vis, win)
            if vis is None or vis.any():
                for (xx, yy) in p[vis] if vis is not None else p:
                    c_ = int(np.floor(xx))
                    lid_rows[c_] = min(lid_rows.get(c_, 1e9), int(np.floor(yy)))
    # eyes: from the eye landmarks (pupil centre), symmetric columns when the view is frontal
    # the pupil landmark (front of the eye) if the part gives one, else the eye landmark
    eyes = [(k, e) for k, e in (("l", g2("pupil_l", "eye_l")), ("r", g2("pupil_r", "eye_r"))) if e is not None and e[2]]
    if len(eyes) == 2 and abs(G["view"].yaw) < 5:
        (_, a), (_, b) = eyes
        cx = (a[0] + b[0]) / 2 * sc
        dx = abs(a[0] - b[0]) / 2 * sc
        dxi = max(1, int(round(dx)))
        cxi = int(np.floor(cx))
        ey = (a[1] + b[1]) / 2 * sc
        pos = [(cxi + dxi + .5 if (2 * dxi) % 2 == 0 else cx + dx, ey), (cxi - dxi + .5, ey)]
        pos = [(cx + dx, ey), (cx - dx, ey)]
        # rule (pixel eyes): mirror columns exactly about the face centre column
        xr = int(np.floor(cx + dx))
        xl = int(np.floor(2 * cx - (cx + dx)))
        pos = [(xr + .5, ey), (xl + .5, ey)]
    else:
        pos = [(e[0] * sc, e[1] * sc) for _, e in eyes]
    if head_px is not None and head_px < 6:
        pos = []                                  # rule: a head under 6 px shows no eyes (hair mass + face tone only)
    elif head_px is not None and head_px < 14:
        # rule (tiny heads): eyes are one pixel, a shade of the skin not black, and two eyes that would touch become
        # the near eye only (in a turned head the far eye hides behind the nose at this size)
        eye_c = np.clip(skin_c * np.array((.45, .36, .36)), 0, 1)
        if len(pos) == 2 and abs(int(np.floor(pos[0][0])) - int(np.floor(pos[1][0]))) < 2:
            yaw = G["view"].yaw
            pos = [max(pos, key=lambda q: q[0]) if yaw >= 0 else min(pos, key=lambda q: q[0])]
    for x, y in pos:
        lr = [lid_rows[c] for c in (int(np.floor(x)) - 1, int(np.floor(x)), int(np.floor(x)) + 1) if c in lid_rows]
        if lr and head_px is not None and head_px < 64:
            # rule: under ~64 px of head the iris hangs from the lid line (one pixel below it), never crossed by it
            _put(out, keep, x, min(lr) + 1.5, eye_c)
            continue
        if head_px is not None and head_px >= 24:
            # 2 px tall iris with a light catch pixel on the light side
            _put(out, keep, x, y, eye_c)
            _put(out, keep, x, y - 1, eye_c)
            _put(out, keep, x - 1 if G["light"][0] < 0 else x + 1, y - 1, np.array((.92, .9, .88), F32))
        else:
            _put(out, keep, x, y, eye_c)


def _sel_outline(G, out, win, keep, size, bg=BG):
    fg = win >= 0
    edge = np.zeros_like(fg)
    for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        sh = np.zeros_like(fg)
        ys = slice(max(dy, 0), size + min(dy, 0))
        yd = slice(max(-dy, 0), size + min(-dy, 0))
        xs = slice(max(dx, 0), size + min(dx, 0))
        xd = slice(max(-dx, 0), size + min(-dx, 0))
        sh[yd, xd] = fg[ys, xs]
        edge |= fg & ~sh
    if edge.sum() == 0:
        return
    L = np.asarray(G["light"], float)
    yy, xx = np.nonzero(edge)
    # the outward direction of each edge pixel = toward its background neighbours; lit when it faces the key
    ox = np.zeros(len(yy))
    oy = np.zeros(len(yy))
    for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        y2, x2 = np.clip(yy + dy, 0, size - 1), np.clip(xx + dx, 0, size - 1)
        out_ = ~fg[y2, x2] | (yy + dy < 0) | (yy + dy >= size) | (xx + dx < 0) | (xx + dx >= size)
        ox += dx * out_
        oy += dy * out_
    lit = (ox * L[0] - oy * L[1]) > .3
    for y, x, l in zip(yy, xx, lit):
        if keep[y, x]:
            continue
        if l:
            # rule (D10): no outline on the lit side - unless the fill and the background are too close to read
            # (light skin on a light ground), then a soft mid tone only
            c0 = out[y, x]
            if abs(float(c0 @ np.array((.3, .59, .11))) - float(np.asarray(bg) @ np.array((.3, .59, .11)))) < .1:
                out[y, x] = _hue_shadow(c0) * .95 + .02
            continue
        out[y, x] = _hue_shadow(out[y, x]) * .6
