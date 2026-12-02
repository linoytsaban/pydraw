"""figure.attire: costume and attribute words that survive the portrait path (wave 20, faces lane; knob fx_attr under
fx_face): hats and helmets, scarves, freckles. Pure code.

Built on the kit layout's 3D head frame (L.proj: canon head frame -> px), so every style gets the same object in the
same place, then drawn in that style's marks as the LAST layer at the work size (WAVE20 method 6-7):
  hats  human-393: the band encloses the cranium (front 0.30-0.38 H below the crown, tilting 10-20 deg down to the
        back), the crown rises 0.1-0.3 H over the skull (caps, fedoras; more for top hats and pointed hats), brim
        widths by kind (visor 0.4-0.5 H forward, fedora 0.2-0.3 H, sun hat 0.5-1 H); the brim casts a shadow band
        over the eyes; hair above the band and outside the hat is cleared (the common failure: a hat perched on top
        with the skull outline above the band).
  helmet  a knight's open-faced helmet: the dome over the cranium, cheek and neck guards to the jaw, a face opening
        from the brows down and a nasal bar (Norman / bascinet family), steel with a designed highlight.
  scarf  a wrapped band round the neck base with folds and one hanging tail.
  freckles  small warm dots over the nose bridge and upper cheeks (never a texture over the whole face).
"""
import math
import re
import numpy as np
from . import face as F
from . import kit as K

HAT_WORDS = [
    (r"\b(?:knight|armou?r(?:ed)?|helmet(?:ed)?|crusader|templar|paladin|centurion|viking)\b", "helmet"),
    (r"\b(?:top hat)\b", "tophat"), (r"\b(?:witch)\b", "witch"), (r"\b(?:wizard|sorcerer|mage)\b", "wizard"),
    (r"\b(?:cowboy|cowgirl|stetson)\b", "cowboy"), (r"\b(?:straw hat|sun ?hat|sombrero|wide[- ]brimmed hat)\b", "sunhat"),
    (r"\b(?:beanie|woolly hat|wool hat|knit(?:ted)? (?:hat|cap)|toque|bobble hat)\b", "beanie"),
    (r"\b(?:sailor hat|sailor cap|sailor)\b", "sailor"), (r"\b(?:captain|pilot|conductor|police(?:man|woman)?|officer)\b", "peaked"),
    (r"\b(?:baseball cap|cap)\b", "cap"), (r"\b(?:fedora|trilby|detective)\b", "fedora"),
    (r"\b(?:crown|king|queen|princess|prince|tiara)\b", "crown"), (r"\b(?:hat)\b", "fedora"),
]
HAT_COL = {"helmet": (0.62, 0.64, 0.68), "tophat": (0.12, 0.12, 0.14), "witch": (0.16, 0.13, 0.20),
           "wizard": (0.22, 0.24, 0.52), "cowboy": (0.55, 0.38, 0.22), "sunhat": (0.86, 0.74, 0.46),
           "beanie": (0.70, 0.22, 0.20), "sailor": (0.95, 0.95, 0.94), "peaked": (0.14, 0.17, 0.30),
           "cap": (0.20, 0.32, 0.62), "fedora": (0.30, 0.26, 0.22), "crown": (0.90, 0.72, 0.22)}
COLW = {"red": (.72, .16, .14), "blue": (.20, .32, .66), "navy": (.12, .16, .34), "green": (.20, .45, .25),
        "black": (.10, .10, .12), "white": (.94, .94, .92), "grey": (.50, .50, .52), "gray": (.50, .50, .52),
        "brown": (.42, .28, .18), "yellow": (.92, .78, .22), "purple": (.40, .22, .52), "pink": (.90, .52, .62),
        "orange": (.90, .48, .16), "gold": (.88, .70, .22), "golden": (.88, .70, .22), "silver": (.75, .76, .78),
        "beige": (.82, .74, .60), "tan": (.70, .56, .38), "plaid": (.66, .20, .18), "striped": (.20, .28, .58)}


def parse(text):
    t = " " + " ".join(re.findall(r"[a-z0-9'\-]+", (text or "").lower())) + " "
    out = {}
    if not re.search(r"\b(?:no hat|without a hat|hatless|bareheaded|bare-headed)\b", t):
        for pat, kind in HAT_WORDS:
            if re.search(pat, t):
                out["hat"] = kind
                break
    if out.get("hat"):
        m = re.search(r"\b(%s)\s+(?:[\w-]+\s+)?(?:hat|cap|beanie|helmet|fedora|crown|top hat|bonnet)\b" % "|".join(COLW), t)
        out["hat_col"] = COLW[m.group(1)] if m else HAT_COL[out["hat"]]
    if re.search(r"\b(?:scarf|scarves|muffler|bandana|neckerchief|kerchief)\b", t):
        out["scarf"] = True
        m = re.search(r"\b(%s)\s+(?:[\w-]+\s+)?(?:scarf|muffler|bandana|neckerchief)\b" % "|".join(COLW), t)
        out["scarf_col"] = COLW[m.group(1)] if m else None
        if out.get("hat") == "sailor" and out["scarf_col"] is None:
            out["scarf_col"] = COLW["navy"]
    if re.search(r"\b(?:freckles|freckled|freckle)\b", t):
        out["freckles"] = True
    return out


# ------------------------------------------------------------------------------------------------- geometry (px)
def _ring(L, y_front, drop, rx, rz, n=48, y_off=0.0):
    """a band ring round the head (head frame), front height y_front, dropping `drop` toward the back"""
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    c = L.cranium_c
    x = c[0] + rx * np.sin(th)
    z = c[2] + rz * np.cos(th)
    y = y_front - drop * (1 - np.cos(th)) / 2 + y_off
    return np.stack([x, y, z], 1).astype(np.float32), th


def _hull_px(P):
    from .layout import _hull
    h = _hull(np.asarray(P, float) * np.array([1, -1])) * np.array([1, -1])
    return h


def hat_shapes(L, kind, lift):
    """the hat as px polygons in draw order: list of (name, poly, role) with role 'back' (behind the crown), 'crown',
    'front' (in front of the crown), plus the band polyline (front arc) for the brim shadow / hair clearing"""
    r = L.cranium_r
    c = L.cranium_c
    top_y = c[1] + r[1]                      # skull top (head frame, the crown is ~0.5)
    rxs, rzs = r[0] * 1.04 + lift * 0.55, r[2] * 1.02 + lift * 0.55
    band_front = 0.5 - {"beanie": 0.40, "helmet": 0.36, "crown": 0.22, "sailor": 0.24, "tophat": 0.31,
                        "witch": 0.32, "wizard": 0.30}.get(kind, 0.31)
    drop = math.radians(15) * (2 * r[2])     # 10-20 deg tilt toward the back (human-393)
    if kind == "crown":
        drop *= 0.4
    ring, th = _ring(L, band_front, drop, rxs, rzs)
    out = []
    crown_h = {"cap": 0.10, "peaked": 0.16, "sailor": 0.05, "fedora": 0.24, "cowboy": 0.26, "sunhat": 0.12,
               "beanie": 0.06, "tophat": 0.55, "witch": 0.85, "wizard": 0.95, "crown": 0.0, "helmet": 0.06}[kind]
    brim = {"cap": 0.0, "peaked": 0.0, "sailor": 0.0, "fedora": 0.26, "cowboy": 0.42, "sunhat": 0.62, "beanie": 0.0,
            "tophat": 0.20, "witch": 0.42, "wizard": 0.12, "crown": 0.0, "helmet": 0.0}[kind]
    P = L.proj
    zf = lambda Q: L.projz(Q)
    # the crown: the skull-hugging dome lifted + the crown height (cone for pointed hats, cylinder for top hats)
    up = []
    for ph in np.linspace(0.05, np.pi / 2, 7):
        for t in th[::2]:
            x = c[0] + rxs * math.cos(ph) * math.sin(t)
            z = c[2] + rzs * math.cos(ph) * math.cos(t)
            y0 = band_front - drop * (1 - math.cos(t)) / 2
            y = y0 + (top_y + lift * (0.8 if kind != "beanie" else 0.35) - y0) * math.sin(ph) ** (0.8 if kind != "beanie" else 0.6)
            up.append((x, y, z))
    up = np.array(up, np.float32)
    if kind in ("tophat",):
        cyl = ring.copy() * np.array([0.9, 1, 0.9], np.float32) + np.array([0, 0, 0], np.float32)
        cyl[:, 0] = c[0] + (ring[:, 0] - c[0]) * 0.9
        topr = cyl.copy()
        topr[:, 1] = top_y + crown_h
        topr[:, 0] = c[0] + (ring[:, 0] - c[0]) * 0.95
        crown3 = np.vstack([cyl, topr])
    elif kind in ("witch", "wizard"):
        tip = np.array([[c[0] + 0.06 * L.light_side * 0, top_y + crown_h, c[2] - 0.12]], np.float32)
        crown3 = np.vstack([ring, up[up[:, 1] < top_y - 0.1], tip])
    else:
        sq = up.copy()
        sq[:, 1] = np.where(sq[:, 1] > band_front, sq[:, 1] + crown_h * np.clip((sq[:, 1] - band_front) / max(1e-3, top_y - band_front), 0, 1), sq[:, 1])
        crown3 = np.vstack([ring, sq])
    crown = _hull_px(P(crown3))
    # brims: a flat ring in the band plane (back half drawn first, front half last)
    if brim > 0:
        outer, _ = _ring(L, band_front, drop * 0.7, rxs + brim, rzs + brim, n=64)
        if kind == "cowboy":                         # the sides turn up
            outer[:, 1] += 0.10 * np.abs(np.sin(np.linspace(0, 2 * np.pi, 64, endpoint=False))) ** 2
        if kind == "sunhat":
            outer[:, 1] -= 0.06 * (1 + np.cos(np.linspace(0, 2 * np.pi, 64, endpoint=False))) / 2   # front droops
        # the brim tips forward 12 deg (front down) so its top plane shows as an ellipse, not an edge-on line
        th64_ = np.linspace(0, 2 * np.pi, 64, endpoint=False)
        outer[:, 1] -= math.tan(math.radians(9)) * (rzs + brim) * np.cos(th64_) * 0.8
        ring_in, _ = _ring(L, band_front, drop * 0.7, rxs, rzs, n=64)
        ring_in[:, 1] -= math.tan(math.radians(9)) * rzs * np.cos(th64_) * 0.8
        po, pi = P(outer), P(ring_in)
        disk = np.vstack([po, po[:1]])
        zo = zf(outer)
        out.append(("brim_back", K.crv(po, closed=True, n=4), "back"))
        front = zo > np.median(zo)
        idx = np.where(front)[0]
        if len(idx) > 3:
            # the front half of the brim: the outer arc and the inner arc, a crescent in front of the crown
            th64 = np.linspace(0, 2 * np.pi, 64, endpoint=False)
            sel = np.cos(th64) > 0.0
            order = np.argsort(np.where(th64 > np.pi, th64 - 2 * np.pi, th64))
            order = [i for i in order if sel[i]]
            fr = np.vstack([po[order], pi[order][::-1]])
            out.append(("brim_front", fr, "front"))
    out.append(("crown", K.crv(crown, closed=True, n=4) if kind not in ("witch", "wizard") else crown, "crown"))
    # visors (caps): a flat sector forward of the band, tilted down 10 deg
    if kind in ("cap", "peaked"):
        vs = []
        for t in np.linspace(-0.85, 0.85, 15):
            x = c[0] + (rxs + 0.02) * math.sin(t)
            z = c[2] + (rzs + 0.02) * math.cos(t)
            vs.append((x, band_front - 0.01, z))
        for t in np.linspace(0.85, -0.85, 15):
            x = c[0] + (rxs + 0.02) * math.sin(t) * 0.95
            z = c[2] + (rzs + 0.02 + (0.42 if kind == "cap" else 0.24)) * math.cos(t) ** 0.6
            vs.append((x, band_front - 0.06 - 0.05 * math.cos(t), z))
        out.append(("visor", P(np.array(vs, np.float32)), "front"))
    if kind == "sailor":                            # the rolled, upturned brim: a band standing round the crown
        lo, _ = _ring(L, band_front - 0.02, drop, rxs + 0.03, rzs + 0.03)
        hi, _ = _ring(L, band_front + 0.09, drop, rxs + 0.06, rzs + 0.06)
        zl = zf(lo)
        th48 = np.linspace(0, 2 * np.pi, 48, endpoint=False)
        order = [i for i in np.argsort(np.where(th48 > np.pi, th48 - 2 * np.pi, th48)) if math.cos(th48[i]) > -0.15]
        out.append(("roll", np.vstack([P(lo)[order], P(hi)[order][::-1]]), "front"))
    if kind == "crown":                             # points rising from the band
        pts = []
        hi_y = band_front + 0.16
        for i, t in enumerate(np.linspace(-1.3, 1.3, 13)):
            x = c[0] + rxs * math.sin(t)
            z = c[2] + rzs * math.cos(t)
            y = band_front - drop * (1 - math.cos(t)) / 2
            pts.append((x, y + (0.16 if i % 2 == 0 else 0.07), z))
        base = [(c[0] + rxs * math.sin(t), band_front - drop * (1 - math.cos(t)) / 2 - 0.03, c[2] + rzs * math.cos(t))
                for t in np.linspace(1.3, -1.3, 13)]
        out = [("crownband", P(np.array(pts + base, np.float32)), "front")]
    th0 = np.linspace(-1.2, 1.2, 20)
    band = P(np.array([(c[0] + rxs * math.sin(t), band_front - drop * (1 - math.cos(t)) / 2, c[2] + rzs * math.cos(t))
                       for t in th0], np.float32))
    return out, band


def helmet_shapes(L, lift):
    """a knight's open-faced helmet (dome + cheek and neck guards + face opening + nasal bar) as px polygons"""
    r, c = L.cranium_r, L.cranium_c
    cn = L.canon
    yf = lambda f: 0.5 - f
    rx, rz = r[0] * 1.08 + lift * 0.5, r[2] * 1.05 + lift * 0.5
    pts = []
    for ph in np.linspace(-0.2, np.pi / 2, 9):
        for t in np.linspace(0, 2 * np.pi, 36, endpoint=False):
            pts.append((c[0] + rx * math.cos(ph) * math.sin(t), c[1] + (r[1] + lift * 0.7 + 0.04) * math.sin(ph),
                        c[2] + rz * math.cos(ph) * math.cos(t)))
    jaw_y = yf(cn["mouth_y"] + 0.06)
    for s in (-1, 1):                              # cheek guards and the back to the nape
        for y in np.linspace(yf(cn["brow_y"]), jaw_y, 6):
            for t in np.linspace(0.55, 2.6, 8):
                pts.append((c[0] + s * rx * 1.02 * math.sin(t), y, c[2] + rz * math.cos(t) * 0.98))
    shell = _hull_px(L.proj(np.array(pts, np.float32)))
    fz = 0.42
    hw = cn["face_w"] / 2
    opening = [(-hw * 0.62, yf(cn["brow_y"] - 0.07), fz), (-hw * 0.30, yf(cn["brow_y"] - 0.09), fz + 0.06),
               (hw * 0.30, yf(cn["brow_y"] - 0.09), fz + 0.06), (hw * 0.62, yf(cn["brow_y"] - 0.07), fz),
               (hw * 0.66, yf(cn["nose_y"]), fz - 0.06), (hw * 0.56, jaw_y - 0.06, fz - 0.10),
               (hw * 0.45, -0.62, fz - 0.15), (-hw * 0.45, -0.62, fz - 0.15),
               (-hw * 0.56, jaw_y - 0.06, fz - 0.10), (-hw * 0.66, yf(cn["nose_y"]), fz - 0.06)]
    # the face opening from the layout's own 2D landmarks (a 3D ring at one depth slides off a turned face)
    pt, Hh = L.pt, L.H
    up = np.array([0, -1.0])
    bR, bL = np.asarray(L.brows["R"], float), np.asarray(L.brows["L"], float)
    eo = {s: np.asarray(L.eyes[s]["outer"], float) for s in ("L", "R")}
    ck = {s: np.asarray(pt["cheekbone_" + s], float) for s in ("L", "R")}
    ja = {s: np.asarray(pt["jaw_angle_" + s], float) for s in ("L", "R")}
    side = {s: (eo[s] * 0.45 + ck[s] * 0.55) for s in ("L", "R")}
    chin = np.asarray(pt["chin"], float)
    mcL, mcR = np.asarray(pt["mouth_L"], float), np.asarray(pt["mouth_R"], float)
    op = np.array([bR[-1] + up * 0.07 * Hh, bR[0] + up * 0.09 * Hh, bL[0] + up * 0.09 * Hh, bL[-1] + up * 0.07 * Hh,
                   side["L"], (mcL * 0.5 + ja["L"] * 0.5), chin - up * 0.10 * Hh, (mcR * 0.5 + ja["R"] * 0.5),
                   side["R"]], np.float32)
    nasal = L.proj(np.array([(-0.03, yf(cn["brow_y"] - 0.08), fz + 0.07), (0.03, yf(cn["brow_y"] - 0.08), fz + 0.07),
                             (0.022, yf(cn["nose_y"] - 0.02), 0.52), (-0.022, yf(cn["nose_y"] - 0.02), 0.52)], np.float32))
    brow_band = L.proj(np.array([(c[0] + rx * 1.01 * math.sin(t), yf(cn["brow_y"] - 0.10), c[2] + rz * 1.01 * math.cos(t))
                                 for t in np.linspace(-1.5, 1.5, 24)], np.float32))
    return shell, op, nasal, brow_band


# --------------------------------------------------------------------------------------------------- drawing
def _bg_estimate(img):
    """per-row linear blend of the left and right border colours (flat or graded grounds)"""
    a = img.astype(np.float32)
    H, W = a.shape[:2]
    l = a[:, 1:3].mean(1)
    r = a[:, W - 3:W - 1].mean(1)
    t = np.linspace(0, 1, W)[None, :, None]
    return l[:, None, :] * (1 - t) + r[:, None, :] * t


def _shade(m, L, k=0.10):
    """designed shadow: the part of the mask NOT covered by itself shifted toward the light"""
    S = m.shape[0]
    dx = int(round(-L.light_side * k * L.H))
    dy = int(round(0.04 * L.H))
    sh = np.zeros_like(m)
    ys, xs = slice(max(0, dy), S), slice(max(0, dx), S + min(0, dx))
    yd, xd = slice(0, S - max(0, dy)), slice(max(0, -dx), S - max(0, dx))
    sh[ys, xs] = m[yd, xd]
    return np.clip(m - sh, 0, 1)


def _medium(style, variant):
    v = (variant or "").lower()
    if style == "ink":
        return "pencil" if v in ("pencil", "graphite", "sketch", "charcoal") else "pen"
    return style


def render(img, fig, style, variant=None):
    """draw the attributes over a finished portrait at the layout size (img HxWx3 uint8) -> uint8"""
    if not F.active("fx_attr"):
        return img
    A = parse(fig.text)
    if not A:
        return img
    L = fig.layout
    S = int(L.size)
    if img.shape[0] != S:
        return img
    a = img.astype(np.float32) / 255.0
    med = _medium(style, variant)
    rng = np.random.default_rng(int(fig.seed) * 977 + 5)
    ink = np.array([0.14, 0.12, 0.16]) if style != "pixel" else np.array([16, 16, 28]) / 255.0
    aa = style != "pixel"
    lw = max(1.0, 0.009 * L.H) if style == "anime" else max(0.8, 0.006 * L.H)
    if med == "pen" or med == "pencil":
        lw = max(0.8, 0.005 * L.H)
    lift = float(getattr(L, "hair_lift", 0.06) or 0.06)
    if fig.person.hair_style in ("bald", "buzz"):
        lift = 0.0
    paper = _bg_estimate(img) / 255.0

    def put(m, colr, alpha=1.0):
        mm = np.clip(m, 0, 1)[..., None] * alpha
        a[:] = a * (1 - mm) + np.asarray(colr, np.float32)[None, None, :] * mm

    def body(m, base, shine=True, hatchdir=1):
        """fill + designed shadow + highlight in the style's terms"""
        if style == "pixel":
            m = (m > 0.5).astype(np.float32)
        if med in ("pen", "pencil"):
            pm = np.clip(m, 0, 1)[..., None]
            a[:] = a * (1 - pm) + paper * pm
            sh = _shade(m, L)
            v = 0.55 if med == "pen" else 0.45
            Y, X = np.mgrid[0:S, 0:S]
            sp = max(2.5, 0.022 * L.H)
            hat = ((X * 0.7 + Y * hatchdir * 0.7) % sp) < max(0.9, sp * 0.28)
            put(sh * hat, ink, v)
            if np.mean(base) < 0.35:                        # a dark material: a second, crossed layer
                hat2 = ((X * 0.7 - Y * hatchdir * 0.7) % sp) < max(0.9, sp * 0.25)
                put(m * hat2, ink, v * 0.8)
            return
        sh = _shade(m, L)
        base = np.asarray(base, np.float32)
        dark = base * np.array([0.62, 0.64, 0.72]) if np.mean(base) > 0.2 else base * 0.6 + 0.02
        if style == "paint":
            m = K.blur(m, max(0.6, 0.006 * L.H))
            sh = K.blur(sh, max(1.0, 0.02 * L.H))
        put(m, base)
        put(sh * (m > 0.02), dark, 0.95 if style != "paint" else 0.8)
        if shine and style in ("anime", "paint", "pixel"):
            lit = np.clip(m - np.roll(m, int(round(L.light_side * 0.05 * L.H)), axis=1), 0, 1)
            lit = lit * np.clip(m, 0, 1) * (1 - sh)
            put(lit * (np.roll(m, int(round(0.08 * L.H)), axis=0) > 0.5), np.clip(base * 1.25 + 0.12, 0, 1),
                0.8 if style != "paint" else 0.5)

    def outline(m, wmul=1.0):
        if style == "paint":
            return
        if style == "pixel":
            b = m > 0.5
            ring = b & ~(np.roll(b, 1, 0) & np.roll(b, -1, 0) & np.roll(b, 1, 1) & np.roll(b, -1, 1))
            put(ring.astype(np.float32), ink)
            return
        from scipy import ndimage
        b = m > 0.5
        d_in = ndimage.distance_transform_edt(b)
        line = np.clip(lw * wmul + 0.5 - d_in, 0, 1) * (m > 0.02)
        put(line, ink, 0.95 if med != "pencil" else 0.7)

    def mask(P):
        return K.shape_mask(np.asarray(P, np.float32), S, S, aa)

    # ---- hats
    hk = A.get("hat")
    if hk == "helmet":
        shell, op, nasal, bb = helmet_shapes(L, lift)
        ms = mask(K.crv(shell, closed=True, n=4))
        mo = mask(K.crv(op, closed=True, n=4))
        mh = np.clip(ms - mo, 0, 1)
        # hair outside the shell above the brow line goes (the helmet hides it)
        _clear_above(a, img, L, ms, float(np.max(op[:, 1])) - 0.35 * L.H, paper)
        col = np.asarray(A.get("hat_col", HAT_COL["helmet"]), np.float32)
        body(mh, col)
        mn = mask(nasal)
        body(mn, col * 1.05)
        outline(mh)
        outline(mn, 0.8)
        if style != "pixel":
            bl = K.stroke_mask(bb, max(1.0, 0.012 * L.H), S, S)
            put(bl * mh, col * 0.55, 0.7 if med not in ("pen", "pencil") else 0.5)
            for t in np.linspace(0.1, 0.9, 6):                   # rivets along the brow band
                q = bb[int(t * (len(bb) - 1))]
                r_ = max(0.8, 0.012 * L.H)
                put(mask(K.ellipse(q, r_, r_, n=10)) * mh, col * 0.45 if med not in ("pen", "pencil") else ink, .9)
        # the face opening casts a shadow band under the helmet's rim onto the brow
        _brim_shadow(a, L, op[:4], style, 0.06)
    elif hk:
        shapes, band = hat_shapes(L, hk, lift)
        col = np.asarray(A["hat_col"], np.float32)
        hm = np.zeros((S, S), np.float32)
        for name, P, role in shapes:
            hm = np.maximum(hm, mask(P))
        _clear_above(a, img, L, hm, float(np.max(band[:, 1])), paper)
        for name, P, role in shapes:
            m = mask(P)
            c_ = col
            if name in ("roll",):
                c_ = np.clip(col * 0.96, 0, 1)
            if name == "brim_back":
                c_ = col * 0.8
            body(m, c_, shine=(name in ("crown", "crownband")), hatchdir=1 if role != "front" else -1)
            outline(m)
            if name == "crown" and hk == "beanie":          # the folded cuff and a few knit ribs
                cuff = K.stroke_mask(band - np.array([0, 0.035 * L.H], np.float32), max(1.5, 0.08 * L.H), S, S) * m
                if style == "pixel":
                    cuff = (cuff > 0.5).astype(np.float32)
                put(cuff, col * 0.8 if med not in ("pen", "pencil") else ink, 0.9 if med not in ("pen", "pencil") else 0.3)
                if style != "pixel":
                    for t in np.linspace(0.1, 0.9, 9):
                        q = band[int(t * (len(band) - 1))]
                        put(K.stroke_mask(np.array([q - [0, 0.07 * L.H], q], np.float32), max(0.8, 0.006 * L.H), S, S) * m,
                            col * 0.6 if med not in ("pen", "pencil") else ink, 0.6)
            if name == "crown" and hk in ("fedora", "tophat", "cowboy", "sunhat", "peaked"):
                bandc = (0.12, 0.10, 0.10) if np.mean(col) > 0.3 else (0.55, 0.12, 0.12)
                bl = K.stroke_mask(band, max(1.5, 0.05 * L.H), S, S) * m
                if style == "pixel":
                    bl = (bl > 0.5).astype(np.float32)
                put(bl, bandc if med not in ("pen", "pencil") else ink, 0.9 if med not in ("pen", "pencil") else 0.55)
        if hk in ("cap", "peaked", "fedora", "cowboy", "sunhat", "tophat", "witch"):
            _brim_shadow(a, L, band, style, 0.10 if hk != "sunhat" else 0.2)
    # ---- scarf
    if A.get("scarf"):
        col = A.get("scarf_col")
        if col is None:
            col = [COLW["red"], COLW["green"], COLW["blue"], COLW["yellow"], COLW["plaid"]][int(rng.integers(0, 5))]
        for name, P in scarf_shapes(L, rng):
            m = mask(P)
            body(m, np.asarray(col, np.float32), shine=False, hatchdir=-1)
            outline(m, 0.8)
    # ---- freckles (pixel draws its own from the words)
    if A.get("freckles") and style != "pixel":
        _freckles(a, L, rng, style, med, put, mask)
    return (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)


def _clear_above(a, img, L, hm, band_y, paper):
    """hair above the band and outside the hat goes back to the ground (the hat holds the hair)"""
    S = a.shape[0]
    Y, X = np.mgrid[0:S, 0:S]
    xs = np.nonzero(hm.max(0) > 0.5)[0]
    if not len(xs):
        return
    x0, x1 = xs.min() - 0.18 * L.H, xs.max() + 0.18 * L.H
    diff = np.abs(img.astype(np.float32) / 255.0 - paper).max(2) > 0.06
    reg = (Y < band_y) & (X > x0) & (X < x1) & (hm < 0.5) & diff
    a[reg] = paper[reg]


def _brim_shadow(a, L, band, style, depth):
    """the brim's cast shadow: a soft band just under the hat's front edge over the brow / eyes (human-393)"""
    S = a.shape[0]
    face = K.shape_mask(np.asarray(L.face, np.float32), S, S, True)
    band = np.asarray(band, np.float32)
    lo = band + np.array([0, depth * L.H], np.float32)
    poly = np.vstack([band, lo[::-1]])
    m = K.shape_mask(poly, S, S, True)
    if style != "pixel":
        m = K.blur(m, max(1.0, 0.02 * L.H))
    else:
        m = (m > 0.5).astype(np.float32)
    k = (m * face)[..., None] * (0.22 if style != "ink" else 0.12)
    a[:] = a * (1 - k) + a * 0.55 * k


def scarf_shapes(L, rng):
    """a wrapped band round the neck base (two bulging folds) and one hanging tail on the side away from the face"""
    pt = L.pt
    H = L.H
    nR, nL = np.asarray(pt["neck_base_R"], float), np.asarray(pt["neck_base_L"], float)
    pit = np.asarray(pt["pit"], float)
    w = np.linalg.norm(nL - nR)
    up = np.array([0, -1.0])
    c = (nR + nL) / 2
    top = np.array([nR + (nR - c) * 0.25 + up * 0.10 * H, c + up * 0.02 * H, nL + (nL - c) * 0.25 + up * 0.10 * H])
    bot = np.array([nL + (nL - c) * 0.35 - up * 0.10 * H, pit - up * 0.12 * H, nR + (nR - c) * 0.35 - up * 0.10 * H])
    wrap = K.crv(np.vstack([top, bot]), closed=True, n=8)
    fold = K.crv(np.array([nR + (nR - c) * 0.3 - up * 0.02 * H, c - up * 0.06 * H, nL + (nL - c) * 0.3 - up * 0.01 * H,
                           nL + (nL - c) * 0.32 - up * 0.08 * H, c - up * 0.13 * H, nR + (nR - c) * 0.32 - up * 0.08 * H]),
                   closed=True, n=6)
    side = 1.0 if L.yaw <= 0 else -1.0       # the tail hangs on the far side of the turn... on the near chest side
    root = c + np.array([side * w * 0.22, 0.05 * H])
    spine = np.array([root, root + np.array([side * 0.04 * H, 0.45 * H]), root + np.array([side * 0.02 * H, 0.95 * H])])
    tail = K.ribbon(spine, 0.30 * H, 0.26 * H, tip="flat")[0]
    return [("tail", tail), ("wrap", wrap), ("fold", fold)]


def _freckles(a, L, rng, style, med, put, mask):
    pt = L.pt
    H = L.H
    face = mask(L.face)
    n = int(rng.integers(16, 26))
    nr = np.asarray(pt["nose_root"], float)
    nb = np.asarray(pt["nose_base"], float)
    ys = []
    skin = a[int(np.clip(nb[1] - 0.05 * H, 0, a.shape[0] - 1)), int(np.clip(nb[0], 0, a.shape[1] - 1))].copy()
    col = skin * np.array([0.74, 0.62, 0.55]) if med not in ("pen", "pencil") else np.array([0.2, 0.18, 0.2])
    for i in range(n):
        side = -1 if i % 2 else 1
        e = np.asarray(pt["eye_L" if side > 0 else "eye_R"], float)
        u = rng.uniform(-0.15, 1.0)          # from the bridge (u<0.2) out over the cheek
        q = nr + (e - nr) * u * 1.1 + np.array([0, (0.10 + 0.10 * rng.random()) * H])
        if u < 0.2:
            q = nr + (nb - nr) * rng.uniform(0.2, 0.7) + np.array([rng.normal(0, 0.03 * H), 0])
        r = max(0.6, H * rng.uniform(0.0045, 0.008))
        put(mask(K.ellipse(q, r, r * 0.9, n=8)) * face, col, 0.55 if med not in ("pen", "pencil") else 0.5)
