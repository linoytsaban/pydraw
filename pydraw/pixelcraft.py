"""Pixel-art craft rules for the clean pixel finish (pixelart.finish, look=clean).

Each rule is something a pixel artist does by hand, written as code over the drawn canvas (pixels + object ids):
  ramp    hue-shifted ramps: an object's darker cel bands drift toward blue-violet and get richer, lighter bands
          drift toward warm yellow and soften (no muddy grey shadows)
  sil     silhouette cleanup: one-pixel nubs and notches on object edges are removed before outlining
  line    clean 1px lines: 'L' corners of the outline are cut so lines are single-pixel, 8-connected staircases
  selout  selective outlines: the outline takes the object's own hue, dark where the form turns away from the light
          and toward the ground, lighter (a deep shade of the local colour) on the lit side
  clus    cluster cleanup: tiny clusters (stray 1-4 px specks inside a band, blotches in the background) merge into
          the surrounding colour when they're close in value; high-contrast specks (eyes, stars, flowers) are kept
  aa      hand anti-aliasing: at the steps of gently curving silhouettes one in-between pixel softens the staircase
  bgpop   figure/ground: the background is a little desaturated and pulled toward its own mid value so subjects pop
Knobs (PYDRAW_EXP): craft=0 turns all of them off; each rule alone with <name>=0 (e.g. selout=0).
Pure numpy/scipy; no learned anything.
"""
import os
import colorsys
import numpy as np

_EXP = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)


OFF_BY_DEFAULT = {"bgpop"}   # tried: desaturating the backdrop let the shared palette merge it into the subject


def on(name):
    if _EXP.get("craft", "1") == "0":
        return False
    return _EXP.get(name, "0" if name in OFF_BY_DEFAULT else "1") != "0"


def knob(name, default):
    return float(_EXP.get(name + "_k", default))


LUM = np.array([.3, .59, .11])


# ---------------------------------------------------------------- ramp
def ramp(C, w=None):
    """C: (k,3) cluster colours of one object (from cel banding), w: pixel count per cluster. Returns the same bands
    re-tinted as a hue-shifted ramp relative to the object's own value range."""
    if not on("ramp") or len(C) < 2:
        return C
    s = knob("ramp", 1.0)
    l = C @ LUM
    lo, hi = l.min(), l.max()
    if hi - lo < 12:
        return C
    mid = np.median(l)
    out = C.copy()
    hsv = [colorsys.rgb_to_hsv(*(np.clip(c, 0, 255) / 255.0)) for c in C]
    # the object's local colour = the most common clearly-coloured band
    dom = None
    if w is not None and on("localcol"):
        cand = [(w[j], j) for j in range(len(C)) if hsv[j][1] > .15 and hsv[j][2] > .25]
        if cand:
            dom = hsv[max(cand)[1]]
    for j, c in enumerate(C):
        h, sa, v = hsv[j]
        r0 = (l[j] - mid) / max(1.0, (hi - lo) / 2)
        if dom is not None and r0 < -.15 and sa < dom[1] * .7 and v > .08:
            # rule (localcol): a shadow band keeps the object's local colour - a cream dog's shade is a deeper
            # tan, not grey-lavender from the sky fill
            h, sa = dom[0], max(sa, dom[1] * .9)
        if sa < .12 or v < .06:
            if (h, sa) != hsv[j][:2]:
                rr, gg, bb = colorsys.hsv_to_rgb(h, sa, v)
                out[j] = (rr * 255, gg * 255, bb * 255)
            continue   # neutrals (greys, black noses, white bellies) stay neutral
        r = (l[j] - mid) / max(1.0, (hi - lo) / 2)
        r = max(-1.0, min(1.0, r))
        hd = h * 360
        g = min(1.0, sa / .5) ** 2   # near-neutral colours (stone, fur greys) shift only a little
        if r < 0:
            tgt, amt = 250, 14 * -r * s * g
            if sa > .3:
                sa = min(1.0, sa * (1 + .25 * -r * s))   # rule: shadows of coloured things are richer, not greyer
        else:
            tgt, amt = 55, 9 * r * s * g
            sa = sa * (1 - .08 * r * s)
        d = ((tgt - hd + 180) % 360) - 180
        hd = (hd + max(-amt, min(amt, d))) % 360
        rr, gg, bb = colorsys.hsv_to_rgb(hd / 360, sa, v)
        out[j] = (rr * 255, gg * 255, bb * 255)
    return out


# ---------------------------------------------------------------- light
def pixel_light(L, trace):
    """rule (no pillow shading): pixel art is lit from one clear side - the key light comes in low from the sun's
    side (less from the viewer), so each form has a lit side and a shadow side instead of a bright centre with
    dark rings; the all-round rim glow, which brightens every edge, is cut back"""
    if not on("light"):
        return
    import math
    k = knob("light", .7)
    d = L.d
    sx = 1.0 if d[0] >= 0 else -1.0
    tgt = (sx * .72, -.6, .34)
    v = [d[i] + (tgt[i] - d[i]) * k for i in range(3)]
    n = math.sqrt(sum(c * c for c in v))
    L.d = tuple(c / n for c in v)
    L.rim *= 1 - .6 * k
    # the shadow side keeps the object's own hue (ambient bounce) instead of going grey-lavender under the sky fill
    L.sky_amount *= 1 - .5 * k
    L.ambient += .06 * k
    trace.append("pixelcraft: side key light (no pillow shading)")


# ---------------------------------------------------------------- form shadow
def form_shadow(A, I, light_dx, trace, only=None):
    """rule (form shadow): an object gets ONE shadow shape from a body-level light test - the silhouette is
    'inflated' (blurred mask = height, its slope = normal) and lit from the key side and above; the part turned
    away (far side, underside, legs under the belly) is pushed one band darker and cooler, across all its parts
    at once, instead of every capsule carrying its own little shading"""
    if not on("form"):
        return A
    from scipy import ndimage
    k = knob("form", 1.0)
    sx = 1.0 if light_dx >= 0 else -1.0
    Lv = np.array([sx * .62, -.62, .48])
    Lv /= np.linalg.norm(Lv)
    out = A.copy()
    n = 0
    ids, cnt = np.unique(I, return_counts=True)
    for oid, c in zip(ids, cnt):
        if oid == 0 or c < 300 or (only is not None and int(oid) not in only):
            continue   # boxy man-made things have planar faces; their drawn shading already is the form
        ys, xs = np.nonzero(I == oid)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        sg = max(2.0, c ** .5 * .14)
        pad = int(3 * sg) + 1
        M = np.zeros((y1 - y0 + 2 * pad, x1 - x0 + 2 * pad))
        sub = I[y0:y1, x0:x1] == oid
        M[pad:-pad, pad:-pad] = sub
        h = ndimage.gaussian_filter(M, sg)
        gy, gx = np.gradient(h)
        nz = np.maximum(h, 0) * .5 / sg + 1e-3
        nx, ny = -gx * 1.0, -gy * 1.0
        nn = np.sqrt(nx * nx + ny * ny + nz * nz)
        d = (nx * Lv[0] + ny * Lv[1] + nz * Lv[2]) / nn
        d = d[pad:-pad, pad:-pad]
        sh = sub & (d < .12)
        if sh.sum() < 8:
            continue
        reg = out[y0:y1, x0:x1]
        X = reg[sh]
        # one band darker, a little cooler
        X = X * np.array([.8, .8, .86]) * (1 - .0 * k) + np.array([0, 0, 6])
        reg[sh] = reg[sh] + (X - reg[sh]) * k
        n += int(sh.sum())
    trace.append("pixelcraft: body-level form shadow on %d px" % n)
    return out


def dark_rim(A, I, O, light_dx, night, trace):
    """rule (dark subjects): a dark object (black cat, crow, tyre) would lose its outline against itself, so its
    silhouette is drawn with a cool rim light - the pixel just inside the outline on the lit side and top"""
    if not on("darkrim"):
        return A
    out = A.copy()
    lum = A @ LUM
    sx = 1 if light_dx >= 0 else -1
    key = np.array([150, 170, 225.]) if not night else np.array([120, 140, 210.])
    n = 0
    ids, cnt = np.unique(I, return_counts=True)
    dark = set(int(k) for k, c in zip(ids, cnt) if k and c >= 60 and np.median(lum[(I == k) & ~O]) < 62) if len(ids) else set()
    if not dark:
        return A
    D = np.isin(I, list(dark)) & ~O
    hit = np.zeros(I.shape, bool)
    for dy, dx in ((0, sx), (-1, 0), (-1, sx)):
        # pixel inside whose neighbour toward the light is outline of the same object
        nb_o = _shift(O, dy, dx, False)
        nb_i = _shift(I, dy, dx, -1)
        hit |= D & nb_o & (nb_i == I)
    out[hit] = A[hit] + (key - A[hit]) * .33
    n = int(hit.sum())
    trace.append("pixelcraft: cool rim light on %d px of dark subjects" % n)
    return out


# ---------------------------------------------------------------- helpers
def _shift(a, dy, dx, fill):
    """a shifted so that out[y, x] = a[y + dy, x + dx] (fill outside)."""
    H, W = a.shape[:2]
    out = np.full_like(a, fill)
    ys0, ys1 = max(0, -dy), min(H, H - dy)
    xs0, xs1 = max(0, -dx), min(W, W - dx)
    out[ys0:ys1, xs0:xs1] = a[ys0 + dy:ys1 + dy, xs0 + dx:xs1 + dx]
    return out


N4 = ((0, 1), (0, -1), (1, 0), (-1, 0))


# ---------------------------------------------------------------- bgpop
def bgpop(A, I, trace):
    """rule: background pixels lose a little saturation and contrast (pulled toward the background's own mean),
    so the drawn subjects are the most saturated, highest-contrast thing in the frame"""
    if not on("bgpop"):
        return A
    k = knob("bgpop", 1.0)
    bg = I == 0
    if bg.sum() < 100 or bg.all():
        return A
    l = A @ LUM
    mean = l[bg].mean()
    B = A.copy()
    sat = 1 - .1 * k
    con = 1 - .06 * k
    lb = l[bg][:, None]
    X = A[bg]
    X = lb + (X - lb) * sat                       # desaturate
    X = X + ((mean + (lb - mean) * con) - lb)     # compress value range around the background's mean
    B[bg] = X
    trace.append("pixelcraft: background desaturated/softened (bgpop)")
    return B


# ---------------------------------------------------------------- band smoothing
def smooth_bands(A, I, trace, iters=2):
    """rule (clean cel bands): the border between two shading bands is a smooth curve, not a 1px zig-zag: each
    object pixel takes the colour most of its 3x3 neighbourhood (same object) has, when that colour is a
    neighbouring band (close in value) and holds a clear majority (>= 5 of 9)"""
    if not on("bands"):
        return A
    thr = knob("bands", 60.0)
    H, W = I.shape
    n = 0
    for _ in range(iters):
        Ai = np.clip(A, 0, 255).astype(np.int64)
        key = (Ai[..., 0] << 16) | (Ai[..., 1] << 8) | Ai[..., 2]
        offs = [(dy, dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1)]
        K = np.stack([_shift(key, dy, dx, -1) for dy, dx in offs], -1)
        S = np.stack([_shift(I, dy, dx, -1) for dy, dx in offs], -1)
        K = np.where(S == I[..., None], K, -2 - np.arange(9))   # other objects never vote
        cnt = (K[..., :, None] == K[..., None, :]).sum(-1)       # votes for each of the 9 candidates
        j = cnt.argmax(-1)
        best = np.take_along_axis(K, j[..., None], -1)[..., 0]
        bc = cnt.max(-1)
        # a pixel whose own colour continues on both opposite sides is part of a line (brick joint, stripe,
        # plank edge): drawn on purpose, never smoothed away
        line = np.zeros(I.shape, bool)
        # neighbour index: 0 1 2 / 3 4 5 / 6 7 8; opposite and near-opposite pairs (lines at any slope)
        for a, b in ((3, 5), (1, 7), (0, 8), (2, 6), (3, 8), (3, 2), (5, 0), (5, 6), (1, 6), (1, 8), (7, 0), (7, 2)):
            line |= (K[..., a] == key) & (K[..., b] == key)
        m = (I > 0) & (best != key) & (bc >= 5) & (best >= 0) & ~line
        if not m.any():
            break
        jy = np.array([o[0] for o in offs])[j]
        jx = np.array([o[1] for o in offs])[j]
        yy, xx = np.nonzero(m)
        src = A[np.clip(yy + jy[m], 0, H - 1), np.clip(xx + jx[m], 0, W - 1)]
        ok = np.abs(src @ LUM - A[yy, xx] @ LUM) < thr
        A = A.copy()
        A[yy[ok], xx[ok]] = src[ok]
        n += int(ok.sum())
    trace.append("pixelcraft: %d band-edge pixels smoothed" % n)
    return A


# ---------------------------------------------------------------- silhouette
def silhouette(A, I, trace):
    """rule: an object pixel sticking out alone (3 of its 4 neighbours are behind it, its one neighbour is solid
    body) goes to what's behind it; a background notch with 3 sides of the same object in front gets filled"""
    if not on("sil"):
        return A, I
    H, W = I.shape
    n = 0
    for _ in range(1):
        nb = [(_shift(I, dy, dx, -1), dy, dx) for dy, dx in N4]
        same = sum((s == I).astype(int) for s, _, _ in nb)
        # nub: exactly one same-id neighbour, and that neighbour is thick (>=3 same neighbours)
        nub = (I > 0) & (same == 1)
        # notch: a pixel whose >=3 neighbours belong to one object in front of it
        changed = False
        for s, dy, dx in nb:
            # neighbour in direction (dy,dx) is the base; it must be thick
            base_thick = _shift(same, dy, dx, 0) >= 3
            m = nub & (s == I) & base_thick
            if m.any():
                # recolour from the opposite neighbour (what's behind)
                oy, ox = -dy, -dx
                opp_I = _shift(I, oy, ox, -1)
                opp_A = _shift(A, oy, ox, 0)
                m &= (opp_I >= 0) & (opp_I < I)
                A[m] = opp_A[m]
                I = np.where(m, opp_I, I)
                n += int(m.sum())
                changed = changed or m.any()
        for s, dy, dx in nb:
            cnt = sum((t == s).astype(int) for t, _, _ in nb)
            m = (s > I) & (cnt >= 3)
            if m.any():
                sA = _shift(A, dy, dx, 0)
                A[m] = sA[m]
                I = np.where(m, s, I)
                n += int(m.sum())
                changed = True
                break
        if not changed:
            break
    trace.append("pixelcraft: silhouette cleanup moved %d nub/notch pixels" % n)
    return A, I


# ---------------------------------------------------------------- outline
def outline_mask(I, outline_ids, min_area=40):
    H, W = I.shape
    ids, cnt = np.unique(I, return_counts=True)
    ok = np.zeros(int(I.max()) + 1, bool)
    for k, c in zip(ids, cnt):
        if k and c >= min_area and int(k) in outline_ids:
            ok[k] = True
    O = ok[I]
    edge = np.zeros_like(O)
    for dy, dx in N4:
        s = _shift(I, dy, dx, 1 << 30)
        edge |= s < I
    return O & edge


def thin_lines(A, I, O, trace):
    """rule: a pixel artist's line is one pixel thick: an outline pixel at an 'L' corner (outline neighbours on
    two orthogonal sides, open background on the other two, solid body diagonally in) is cut - it goes to the
    background colour - so the two strokes meet diagonally"""
    if not on("line"):
        return A, I, O
    n = 0
    for dA in ((0, 1), (0, -1)):
        for dB in ((1, 0), (-1, 0)):
            oA = _shift(O, dA[0], dA[1], False)
            oB = _shift(O, dB[0], dB[1], False)
            iD = _shift(I, dA[0] + dB[0], dA[1] + dB[1], -1)
            oD = _shift(O, dA[0] + dB[0], dA[1] + dB[1], False)
            iA2 = _shift(I, -dA[0], -dA[1], 1 << 30)
            iB2 = _shift(I, -dB[0], -dB[1], 1 << 30)
            m = O & oA & oB & ~oD & (iD == I) & (iA2 < I) & (iB2 < I)
            if m.any():
                bgA = _shift(A, -dA[0], -dA[1], 0)
                A[m] = bgA[m]
                I = np.where(m, iA2, I)
                O = O & ~m
                n += int(m.sum())
    trace.append("pixelcraft: %d doubled outline corners cut to 1px lines" % n)
    return A, I, O


def selout_colors(A, I, O, light_dx, night):
    """rule (sel-out): the outline is the object's own colour pushed dark and cool; toward the light (the lit
    top / light side) it is only a deep shade of the local colour, away from the light and on the underside it
    is near-black violet"""
    P = A.copy()
    dark = np.stack([P[..., 0] * .2 + 14, P[..., 1] * .2 + 12, P[..., 2] * .22 + 24], -1)
    if not on("selout"):
        out = A.copy()
        out[O] = dark[O]
        return out
    # outward normal: sum of directions toward background (8-neighbourhood)
    ny = np.zeros(I.shape)
    nx = np.zeros(I.shape)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dy == 0 and dx == 0:
                continue
            s = _shift(I, dy, dx, 0)
            w = (s < I).astype(float) / (1.0 if dy == 0 or dx == 0 else 1.41)
            ny += dy * w
            nx += dx * w
    nn = np.hypot(nx, ny) + 1e-6
    lx = 1.0 if light_dx >= 0 else -1.0
    l = np.array([.55 * lx, -.83])   # light from the side the sun is on, and from above
    facing = (nx * l[0] + ny * l[1]) / nn
    t = np.clip(facing / .8, 0, 1) * knob("selout", 1.0)
    t = np.where(ny / nn > .45, 0, t)   # underside is always the darkest line (toward the ground)
    lum = P @ LUM
    t = np.where(lum < 45, 0, t)         # already-dark objects keep the darkest line
    lit = np.stack([P[..., 0] * .5 + 6, P[..., 1] * .46 + 6, P[..., 2] * .5 + 22], -1)
    if night:
        lit = np.stack([P[..., 0] * .55 + 8, P[..., 1] * .55 + 10, P[..., 2] * .6 + 30], -1)
    col = dark + (lit - dark) * t[..., None]
    out = A.copy()
    out[O] = col[O]
    return out


# ---------------------------------------------------------------- clusters
def clusters(A, I, trace, obj_n=4, bg_n=10, thr=44.0, keep=None):
    """rule: no stray pixels: a connected same-colour cluster of <= obj_n px inside an object (<= bg_n px in the
    background) is repainted with the colour that surrounds it - when the two are close in value; high-contrast
    specks are features (eyes, stars, flowers, buttons) and stay"""
    if not on("clus"):
        return A
    from scipy import ndimage
    H, W = I.shape
    Ai = np.clip(A, 0, 255).astype(np.int64)
    key = (Ai[..., 0] << 16) | (Ai[..., 1] << 8) | Ai[..., 2]
    lum = A @ LUM
    out = A.copy()
    n = 0
    st4 = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], bool)
    bgn = int(knob("clus_bg", bg_n))
    obn = int(knob("clus_obj", obj_n))
    comb = key * 4096 + I
    K = np.zeros(I.shape, bool)
    if keep:
        ky, kx = np.array(list(keep)).T
        K[ky, kx] = True
    for pas in range(2):
        vals, inv, cnt = np.unique(comb, return_inverse=True, return_counts=True)
        inv = inv.reshape(I.shape)
        changed = 0
        for vi in np.nonzero(cnt <= 0 + max(bgn, obn) * 50)[0]:
            m = inv == vi
            lab, nl = ndimage.label(m, st4)
            if nl == 0:
                continue
            sizes = np.bincount(lab.ravel())
            oid = int(vals[vi] % 4096)
            lim = bgn if oid == 0 else obn
            small = np.nonzero(sizes[1:] <= lim)[0] + 1
            if len(small) == 0:
                continue
            sl = ndimage.find_objects(lab)
            for c in small:
                s = sl[c - 1]
                ext = max(s[0].stop - s[0].start, s[1].stop - s[1].start)
                if ext >= 3 and sizes[c] <= ext + 1:
                    continue   # rule: a thin stroke (vein, rain streak, seam) is a drawn line, not a speck
                y0, y1 = max(0, s[0].start - 1), min(H, s[0].stop + 1)
                x0, x1 = max(0, s[1].start - 1), min(W, s[1].stop + 1)
                cm = lab[y0:y1, x0:x1] == c
                if K[y0:y1, x0:x1][cm].any():
                    continue   # a drawn texture mark (tuft, flower, ripple), not a speck
                ring = ndimage.binary_dilation(cm, st4) & ~cm & (I[y0:y1, x0:x1] == oid)
                if ring.sum() < 2:
                    continue
                rk = key[y0:y1, x0:x1][ring]
                u, uc = np.unique(rk, return_counts=True)
                best = u[uc.argmax()]
                if uc.max() < .6 * ring.sum() and sizes[c] > 1:
                    continue   # rule: only when one colour clearly surrounds it (not a junction of bands)
                by, bx = np.argwhere((key[y0:y1, x0:x1] == best) & ring)[0]
                newc = A[y0 + by, x0 + bx]
                dc = newc - A[y0:y1, x0:x1][cm][0]
                dist = (2 * dc[0] ** 2 + 4 * dc[1] ** 2 + 3 * dc[2] ** 2) ** .5 / 3   # value AND hue difference
                if dist > (thr * 1.8 if sizes[c] == 1 and oid else thr):
                    continue
                sub = out[y0:y1, x0:x1]
                sub[cm] = newc
                n += int(cm.sum())
                changed += 1
        if not changed:
            break
        A = out.copy()
        Ai = np.clip(A, 0, 255).astype(np.int64)
        key = (Ai[..., 0] << 16) | (Ai[..., 1] << 8) | Ai[..., 2]
        lum = A @ LUM
        comb = key * 4096 + I
    trace.append("pixelcraft: %d px of tiny clusters merged into their surroundings" % n)
    return out


# ---------------------------------------------------------------- hand AA
def hand_aa(A, I, O, trace):
    """rule: on gentle curves (runs of 2+ px) the inside corner of each outline step, just outside the object,
    gets one pixel halfway between the outline and the background colour; 45-degree lines and 1px details
    get none (they'd blur)"""
    if not on("aa"):
        return A, 0
    k = knob("aa", .5)
    out = A.copy()
    n = 0
    big = np.zeros(int(I.max()) + 1, bool)
    ids, cnt = np.unique(I, return_counts=True)
    big[ids[cnt >= 250]] = True
    big[0] = False
    for dA in ((0, 1), (0, -1)):
        for dB in ((1, 0), (-1, 0)):
            oA = _shift(O, dA[0], dA[1], False)
            oB = _shift(O, dB[0], dB[1], False)
            iA = _shift(I, dA[0], dA[1], -1)
            iB = _shift(I, dB[0], dB[1], -1)
            run = _shift(O, 2 * dA[0], 2 * dA[1], False) | _shift(O, 2 * dB[0], 2 * dB[1], False)
            oppA = _shift(I, -dA[0], -dA[1], -1)
            oppB = _shift(I, -dB[0], -dB[1], -1)
            m = (~O) & oA & oB & (iA == iB) & (iA > I) & big[np.clip(iA, 0, None)] & run & (oppA != iA) & (oppB != iA)
            if m.any():
                cA = _shift(A, dA[0], dA[1], 0)
                out[m] = A[m] + (cA[m] - A[m]) * k
                n += int(m.sum())
    trace.append("pixelcraft: %d hand anti-alias pixels on curve steps" % n)
    return out, n


def snap_to(A, mask, pal):
    """snap the masked pixels to the nearest colour already in the picture (keeps the palette closed)"""
    if not mask.any():
        return A
    X = A[mask]
    d = ((X[:, None, :] - pal[None]) ** 2 * np.array([2, 4, 3])).sum(-1)
    A = A.copy()
    A[mask] = pal[d.argmin(1)]
    return A


# ---------------------------------------------------------------- palette
def _merge(cols, cnt, thr, dark=False):
    order = np.argsort(-cnt)
    target = np.arange(len(cols))
    kept = []
    lum = cols @ LUM
    for j in order:
        for i in kept:
            d = cols[j] - cols[i]
            t = thr
            if dark:
                # rule (wave 13, form: night planes): two dark shades are told apart by a smaller step than two light
                # ones - a cabin's roof, walls and logs at night merged into one brown blob at the fixed threshold
                t = thr * min(1.0, max(.45, (lum[i] + lum[j]) / 2 / 110.0))
            if (2 * d[0] ** 2 + 4 * d[1] ** 2 + 3 * d[2] ** 2) ** .5 / 3 < t:
                target[j] = i
                break
        else:
            kept.append(j)
    return target


def split_palette(A, I, colors, thr, trace):
    """rule (coherent palette that keeps the subject's colours): the picture still gets one small palette, but the
    subjects and the backdrop are quantized as two groups (median cut each, near-duplicates merged inside a group),
    and a subject colour is only shared with the backdrop when the two are practically identical. A single global
    median cut let a big sky or lawn swallow a stone wall's greys (castles turned green, pink or blue depending on
    unrelated knobs)."""
    from PIL import Image as _I
    out = A.copy()
    groups = [(I == 0), (I > 0)]
    nb = max(8, int(colors * .55))
    ncs = (nb, max(8, colors - nb))
    pal_bg = None
    for gi, m in enumerate(groups):
        if m.sum() == 0:
            continue
        X = np.clip(A[m], 0, 255).astype(np.uint8)
        side = int(np.ceil(len(X) ** .5))
        pad = np.zeros((side * side, 3), np.uint8)
        pad[:len(X)] = X
        pad[len(X):] = X[0]
        im = _I.fromarray(pad.reshape(side, side, 3))
        q = np.asarray(im.quantize(colors=ncs[gi], method=_I.Quantize.MEDIANCUT, dither=_I.Dither.NONE).convert("RGB"),
                       float).reshape(-1, 3)[:len(X)]
        qi = q.astype(np.int64)
        keys, inv, cnt = np.unique((qi[:, 0] << 16) | (qi[:, 1] << 8) | qi[:, 2], return_inverse=True, return_counts=True)
        inv = inv.ravel()
        cols = np.stack([(keys >> 16) & 255, (keys >> 8) & 255, keys & 255], -1).astype(float)
        from . import formlight as _fl
        tgt = _merge(cols, cnt, thr, dark=(gi == 1 and _fl.on("fl_darkpal")))
        cols = cols[tgt]
        if gi == 1 and pal_bg is not None and len(pal_bg):
            # near-identical subject colours snap to the backdrop's (shared ramps), others stay the subject's own
            d = ((cols[:, None, :] - pal_bg[None]) ** 2 * np.array([2, 4, 3])).sum(-1) ** .5 / 3
            j = d.argmin(1)
            close = d[np.arange(len(cols)), j] < thr * .45
            cols[close] = pal_bg[j[close]]
        Y = cols[inv]
        out[m] = Y
        if gi == 0:
            pal_bg = np.unique(cols, axis=0)
    n = len(np.unique(cols, axis=0)) + (0 if pal_bg is None else len(pal_bg))
    trace.append("pixelcraft: split palette (backdrop / subjects), <=%d colours" % n)
    return out
