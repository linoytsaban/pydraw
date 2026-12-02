"""Masses, clothing, designed shadows, features and style marks for a posed full figure (wave 20, body lane).

Draws a body_pose.Body into a local RGBA layer in the artist's order (WAVE20 method 4-7):
  value plan (one light, shadow family) -> masses back to front (far arm, far leg, torso + garments, near leg,
  skirt / coat, neck, head, near arm) -> designed shadow shape per part (the part minus itself shifted toward the
  light: a band 0.2-0.4 of its width on the side away from the light, copy P7, human-029 value classes by size)
  -> features sized for the pixels (hands human-351/354, feet human-371, faces by head px) -> style marks last
  (ink / anime lines with a heavier silhouette, paint soft edges, pixel hard edges).
Pure numpy + PIL; no image files.
"""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

PART_IDS = dict(hair=1, top=2, bottom=3, shoes=4, metal=5, tabard=6, cape=7, coat=8, prop=9, hat=11, vest=12,
                skin=14, arm=15, face=100, mark=101)


# ------------------------------------------------------------------------------------------------ geometry
def chaikin(P, n=1, closed=False):
    P = np.asarray(P, float)
    for _ in range(n):
        if len(P) < 3:
            return P
        Q = []
        rng = range(len(P)) if closed else range(len(P) - 1)
        if not closed:
            Q.append(P[0])
        for i in rng:
            a, b = P[i], P[(i + 1) % len(P)]
            Q.append(a * .75 + b * .25)
            Q.append(a * .25 + b * .75)
        if not closed:
            Q.append(P[-1])
        P = np.array(Q)
    return P


def resample(P, n_per=6):
    P = np.asarray(P, float)
    out = []
    for i in range(len(P) - 1):
        for t in np.linspace(0, 1, n_per, endpoint=False):
            out.append(P[i] * (1 - t) + P[i + 1] * t)
    out.append(P[-1])
    return np.array(out)


def ribbon(pts, widths, cap=True, smooth=1, n_per=8):
    """a tapered limb / torso mass along a polyline: widths per input point (full width, px). Round caps."""
    P = np.asarray(pts, float)
    W = np.asarray(widths, float)
    t0 = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    S = resample(P, n_per)
    if smooth:
        S = chaikin(S, smooth)
    ts = np.r_[0, np.cumsum(np.hypot(*np.diff(S, axis=0).T))]
    ts = ts / max(ts[-1], 1e-6) * t0[-1]
    w = np.interp(ts, t0, W) / 2
    d = np.gradient(S, axis=0)
    d /= np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-6)[:, None]
    nrm = np.stack([-d[:, 1], d[:, 0]], 1)
    L = S + nrm * w[:, None]
    R = S - nrm * w[:, None]
    out = [L]
    if cap:
        u, c, r = d[-1], S[-1], w[-1]
        a0 = math.atan2(nrm[-1, 1], nrm[-1, 0])
        out.append(np.array([c + r * np.array([math.cos(a0 - t), math.sin(a0 - t)]) for t in np.linspace(0, math.pi, 7)[1:-1]]))
    out.append(R[::-1])
    if cap:
        c, r = S[0], w[0]
        a0 = math.atan2(-nrm[0, 1], -nrm[0, 0])
        out.append(np.array([c + r * np.array([math.cos(a0 - t), math.sin(a0 - t)]) for t in np.linspace(0, math.pi, 7)[1:-1]]))
    return np.vstack(out)


def ellipse(c, rx, ry, ang=0.0, n=36):
    t = np.linspace(0, 2 * math.pi, n, endpoint=False)
    ca, sa = math.cos(ang), math.sin(ang)
    x, y = rx * np.cos(t), ry * np.sin(t)
    return np.stack([c[0] + x * ca - y * sa, c[1] + x * sa + y * ca], 1)


def _v(a, b):
    return np.asarray(b, float) - np.asarray(a, float)


def _unit(v):
    v = np.asarray(v, float)
    return v / max(float(np.hypot(*v)), 1e-6)


# ------------------------------------------------------------------------------------------------ raster
class Layer:
    """local RGBA + part-id layer at 1x with masks rasterised at ss x"""

    def __init__(self, x0, y0, w, h, ss):
        self.x0, self.y0, self.w, self.h, self.ss = x0, y0, w, h, ss
        self.C = np.zeros((h, w, 3), np.float32)
        self.A = np.zeros((h, w), np.float32)
        self.P = np.zeros((h, w), np.int16)
        self.U = np.zeros((h * ss, w * ss), np.float32)    # hi-res union (for lines / silhouette)

    def mask_hi(self, poly):
        ss = self.ss
        im = Image.new("L", (self.w * ss, self.h * ss), 0)
        for P in (poly if isinstance(poly, list) else [poly]):
            pts = [((x - self.x0) * ss, (y - self.y0) * ss) for x, y in np.asarray(P, float)]
            if len(pts) >= 3:
                ImageDraw.Draw(im).polygon(pts, fill=255)
        return np.asarray(im, np.float32) / 255

    def down(self, m):
        ss = self.ss
        if ss == 1:
            return m
        h, w = self.h, self.w
        return m.reshape(h, ss, w, ss).mean(axis=(1, 3))


def _shift(m, dx, dy):
    dx, dy = int(round(dx)), int(round(dy))
    o = np.zeros_like(m)
    H, W = m.shape
    if abs(dx) >= W or abs(dy) >= H:
        return o
    ys, yd = (slice(0, H - dy), slice(dy, H)) if dy >= 0 else (slice(-dy, H), slice(0, H + dy))
    xs, xd = (slice(0, W - dx), slice(dx, W)) if dx >= 0 else (slice(-dx, W), slice(0, W + dx))
    o[yd, xd] = m[ys, xs]
    return o


def _erode(m, r):
    r = int(round(r))
    if r <= 0:
        return m
    im = Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(2 * r + 1))
    return np.asarray(im, np.float32) / 255


def _dilate(m, r):
    r = int(round(r))
    if r <= 0:
        return m
    im = Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(2 * r + 1))
    return np.asarray(im, np.float32) / 255


def _blur(m, r):
    if r <= 0:
        return m
    im = Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))
    return np.asarray(im, np.float32) / 255


def mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def scale(c, k):
    return tuple(min(255.0, max(0.0, v * k)) for v in c)


def luma(c):
    return .3 * c[0] + .59 * c[1] + .11 * c[2]


# ------------------------------------------------------------------------------------------------ value plan
class Shades:
    """the designed shadow family for one picture light (copy P7; human-029 values by size; human-027 one light)"""

    def __init__(self, light=(-.6, -.65), sky=(150, 190, 240), key=(255, 248, 235), night=False, px=200, style="paint"):
        lx, ly = light
        n = math.hypot(lx, ly) or 1.0
        self.lx, self.ly = lx / n, ly / n
        self.sky, self.key, self.night, self.px, self.style = sky, key, night, px, style
        self.levels = 2 if px < 100 else (3 if px < 250 else 4)

    def shadow(self, c, mat="cloth"):
        if mat == "metal":
            return mix(scale(c, .42), scale(self.sky, .4), .15)      # steel: a dark core, the sky in the shadow
        k = .64 if mat != "skin" else .74
        if self.style == "anime":
            k = .72 if mat != "skin" else .8
        if getattr(self, "soft", False):
            k = max(k, 1 - 30.0 / max(luma(c), 40.0))
        s = scale(c, k)
        return mix(s, scale(self.sky, .55), .10 if mat != "skin" else .06)   # shadows take the sky's hue, never grey

    def light(self, c, mat="cloth"):
        if mat == "metal":
            return mix(c, (250, 250, 248), .55)                         # steel: a bright lit band
        return mix(c, self.key, .14 if mat != "skin" else .10)

    def half(self, c, mat="cloth"):
        return mix(c, self.shadow(c, mat), .5)


# ------------------------------------------------------------------------------------------------ the figure
def build_parts(B, look, sh_style="paint"):
    """the figure's masses as (name, material key, polygon, part id, mat kind, z) back to front"""
    C, J, s, f = B.C, B.J, B.s, B.facing
    th = B.yaw * math.pi / 180
    st, ct = abs(math.sin(th)), abs(math.cos(th))
    proj = lambda W, D: math.sqrt((W * .5 * ct) ** 2 + (D * .5 * st) ** 2) * 2
    p = lambda k: np.asarray(J[k], float)
    parts = []
    skin, top, bottom = look["skin"], look["top"], look["bottom"]
    shoes, hair = look["shoes"], look["hair"]
    dress, skirt, coat = look.get("dress"), look.get("skirt"), look.get("coat")
    sleeves = look.get("sleeves", True)
    shorts = look.get("shorts")
    seated = B.pose.name in ("sit", "sit_ground", "cross_legged")
    aw, lw = [v * s for v in C["arm_w"]], [v * s for v in C["leg_w"]]

    def arm(side):
        sh, el, wr = p("sh_" + side), p("el_" + side), p("wr_" + side)
        sleeve_c = coat or (top if not dress or sleeves else skin)
        out = []
        # the deltoid cap sits on the torso contour (copy P9): the upper arm starts inside the shoulder mass
        ua = ribbon([sh, el], [aw[0], aw[2]], smooth=0)
        mid = sh + _v(sh, el) * .4
        ua2 = ribbon([sh, mid, el], [aw[0] * 1.02, aw[1], aw[2]], smooth=1)
        if sleeves or coat:
            fa = ribbon([el, wr], [aw[2] * 1.04, aw[3] * 1.25], smooth=0)
            out.append(("fore_" + side, "sleeve", fa, "top" if not coat else "coat", "cloth", sleeve_c))
            out.append(("upper_" + side, "sleeve", ua2, "top" if not coat else "coat", "cloth", sleeve_c))
            cuff = wr + _v(el, wr) * -.06
            out.append(("wrist_" + side, "skin", ribbon([cuff, wr + _v(el, wr) * .08], [aw[3] * .95, aw[3] * .9], smooth=0),
                        "skin", "skin", skin))
        else:
            fa = ribbon([el, wr], [aw[2] * .92, aw[3]], smooth=0)
            out.append(("fore_" + side, "skin", fa, "skin", "skin", skin))
            tee = sh + _v(sh, el) * .5
            out.append(("upper_" + side, "skin", ribbon([sh, el], [aw[0] * .95, aw[2] * .92], smooth=0), "skin", "skin", skin))
            out.append(("sleeve_" + side, "top", ribbon([sh - _unit(_v(sh, el)) * aw[0] * .45, sh, mid, tee], [aw[0] * .9, aw[0] * 1.04, aw[1] * 1.08, aw[1] * 1.06], cap=False, smooth=0),
                        "top" if not dress else "top", "cloth", top if not dress else dress))
        hp_, thumb = hand_poly(B, side, look)
        hc = look.get("mittens") or skin
        if thumb is not None:
            out.append(("thumb_" + side, "skin", thumb, "skin", "skin", hc))
        out.append(("hand_" + side, "skin", hp_, "skin", "skin", hc))
        return out

    def leg(side):
        hip, kn, an = p("hip_" + side), p("kn_" + side), p("an_" + side)
        heel, toe = p("heel_" + side), p("toe_" + side)
        out = []
        thigh_mid = hip + _v(hip, kn) * .35
        calf = kn + _v(kn, an) * .3
        widths = [lw[0], lw[1], lw[2], lw[3], lw[4]]
        pts = [hip, thigh_mid, kn, calf, an]
        legpoly = [ribbon([hip, thigh_mid, kn], widths[:3], smooth=0), ribbon([kn, calf, an], widths[2:], smooth=0)]
        legc = bottom
        if dress or skirt or shorts:
            legc = skin if not look.get("stockings") else look["stockings"]
        if look.get("boots"):
            boot_top = kn + _v(kn, an) * .25
            out.append(("leg_" + side, "bottom", legpoly, "bottom" if legc == bottom else "skin",
                        "cloth" if legc == bottom else "skin", legc))
            out.append(("boot_" + side, "shoes", ribbon([boot_top, an], [lw[3] * 1.1, lw[4] * 1.3], smooth=0), "shoes", "cloth", shoes))
        else:
            out.append(("leg_" + side, "bottom", legpoly, "bottom" if legc == bottom else "skin",
                        "cloth" if legc == bottom else "skin", legc))
            if shorts and not (dress or skirt):
                sp = [hip, thigh_mid, hip + _v(hip, kn) * .62]
                out.append(("shorts_" + side, "bottom", ribbon(sp, [lw[0] * 1.08, lw[1] * 1.12, lw[1] * 1.1], smooth=0),
                            "bottom", "cloth", bottom))
        out.append(("foot_" + side, "shoes", foot_poly(B, side), "shoes", "cloth", shoes))
        return out

    # ---- torso: swept along the spine with a width profile, projected for the turn
    pel, wai, che, nb = p("pelvis"), p("waist"), p("chest"), p("neck")
    up = _unit(_v(pel, nb))
    crotch = pel - up * C["hip_d"] * .28 * s
    shl = nb + _unit(_v(nb, che)) * C["sh_drop"] * s * .9
    tuck = not (dress or coat or look.get("tunic"))
    belt = pel + _v(pel, wai) * .5
    spine = [crotch if not tuck else belt - up * .14 * s, pel if not tuck else belt - up * .07 * s, wai, che, shl, nb]
    W = [proj(C["hip_w"] * (.82 if not tuck else .96), C["hip_d"] * (.85 if not tuck else .95)),
         proj(C["hip_w"] * (1.0 if not tuck else .93), C["hip_d"] * (1.0 if not tuck else .93)), proj(C["waist_w"], C["belly_d"]),
         proj(C["sh_w"] * .70, C["chest_d"]), proj(C["sh_w"] * .78, C["chest_d"] * .86), proj(C["neck_w"] * 1.5, C["neck_w"] * 1.3)]
    W = [w * s for w in W]
    # front / back bias (3/4 and profile): chest forward, rump back, belly by build (human-249)
    fwd = np.array([f, 0.0]) * st
    bias = [-.10, -.12, .02 + .55 * C.get("fat", 0), .10 + (.08 if C["sex"] == "f" and C["age"] >= 13 else 0), .04, .0]
    spine_b = [pt + fwd * b * s for pt, b in zip(spine, bias)]
    torso = chaikin(ribbon(spine_b, W, cap=False, smooth=1, n_per=6), 2, closed=True)
    # shoulders: a rounded yoke between the two shoulder joints (the deltoid caps)
    yoke = [ellipse(p("sh_" + k), aw[0] * .52, aw[0] * .5, 0) for k in ("n", "f")]
    torso_c = coat or (dress if dress else top)
    pel_poly = ribbon([crotch - up * C["hip_d"] * .05 * s, pel, pel + up * C["torso"] * .27 * s],
                      [W[0] * 1.02, W[1] * 1.03, (W[1] + W[2]) * .52], cap=False, smooth=0)
    # crotch / pelvis garment joins the thighs (no background between the legs above the crotch, copy P9)
    thighs = ribbon([p("hip_f"), crotch, p("hip_n")], [lw[0] * .9, lw[0] * .95, lw[0] * .9], cap=False, smooth=0)
    # the neck rises from the shoulder line into the skull, behind the chin (human-124: it meets the jaw half way
    # between chin and jaw angle in side view), never a tube up to the chin
    hcen = p("chin") * .55 + p("crown") * .45
    hax = _unit(_v(p("chin"), p("crown")))
    behind = np.array([-f, 0.0]) * st * C["neck_w"] * s * .35
    neck = ribbon([nb - up * .1 * s, p("neck_top") + behind, hcen - hax * .05 * s + behind],
                  [C["neck_w"] * s * 1.05, C["neck_w"] * s * .92, C["neck_w"] * s * .9], smooth=0)

    far_arm_front = B.Z.get("hand_f", -1) > B.Z.get("chest", 0) + .3 * s and B.pose.act not in (None, "pockets", "hip", "akimbo")
    order = []
    if not far_arm_front:
        order += arm("f")
    hair_back = hair_back_poly(B, look)
    if hair_back is not None:
        order.append(("hair_back", "hair", hair_back, "hair", "hair", hair))
    lf, ln = leg("f"), leg("n")
    if look.get("hide_far_leg"):
        lf = [q for q in lf if q[0].startswith("leg")][:0] or [("leg_f", "bottom", None, "bottom", "cloth", ln[0][5])]
    order += [q for q in lf if not q[0].startswith("foot") and q[2] is not None]
    legc = lf[0][5]
    order.append(("thighs", "bottom", thighs, "bottom" if legc == bottom else "skin", "cloth" if legc == bottom else "skin", legc))
    if not dress and not coat and not skirt:
        order.append(("pelvis", "bottom", pel_poly, "bottom", "cloth", bottom))
    order += [q for q in ln if not q[0].startswith("foot")]
    order += [q for q in lf if q[0].startswith("foot")] + [q for q in ln if q[0].startswith("foot")]
    if (dress or skirt) and not seated:
        pass
    if C.get("fat", 0) > .15 and C["sex"] == "m":
        # heavy builds: a round belly mass over the waist (human-249 male belly / flank zones), forward in 3/4
        fat = C["fat"]
        bc = wai + fwd * (C["belly_d"] * .1 + fat * .2) * s - up * .18 * s
        torso = [torso, ellipse(bc, (C["waist_w"] * .5 * ct + C["belly_d"] * .5 * st + fat * .25) * s,
                                (.62 + fat * .4) * s, math.atan2(up[1], up[0]) + math.pi / 2)]
    order.append(("torso", "top", torso, "top" if not coat else "coat", "cloth", torso_c))
    if dress or skirt:
        sk = skirt_poly(B, look, W)
        if sk is not None:
            order.append(("skirt", "bottom", sk, "bottom", "cloth", dress or skirt_color(look)))
    if coat:
        order += coat_parts(B, look, W, torso)
    if look.get("apron"):
        order.append(("apron", "top", apron_poly(B, W), "top", "cloth", look["apron"]))
    if look.get("tabard"):
        tb = apron_poly(B, W)
        tb[0] = tb[0] + (p("neck") - tb[0]) * .35
        tb[1] = tb[1] + (p("neck") - tb[1]) * .35
        order.append(("tabard", "tabard", tb, "tabard", "cloth", look["tabard"]))
    order.append(("neck", "skin", neck, "skin", "skin", skin))
    order.append(("head", "skin", head_poly(B, look), "face", "skin", skin))
    if far_arm_front:
        order += arm("f")
    order += arm("n")
    return order


def skirt_color(look):
    return look.get("bottom")


def skirt_poly(B, look, W):
    """A-line skirt / dress from the waist, touching at the hips, hem by length (human-388: A-line 8-15 deg)"""
    C, J, s = B.C, B.J, B.s
    p = lambda k: np.asarray(J[k], float)
    wai, pel = p("waist"), p("pelvis")
    up = _unit(_v(pel, p("neck")))
    side = np.array([up[1] * -1, up[0]])
    gown = bool(look.get("long_skirt"))
    seated = B.pose.name in ("sit", "sit_ground", "cross_legged", "kneel", "kneel2")
    kn_n, kn_f, an_n, an_f = p("kn_n"), p("kn_f"), p("an_n"), p("an_f")
    if seated:
        # the cloth lies over the thighs to the knees, then hangs from the knees (gown) or ends there
        hip_w = W[1] * .55
        a = pel + up * C["torso"] * .2 * s
        hem_t = .95 if not gown else 1.0
        pts = [a - side * hip_w * 1.0, a + side * hip_w * 1.0]
        kmax = max([kn_n, kn_f], key=lambda k: (k - pel) @ np.array([B.facing, 0]))
        tip = kmax + np.array([B.facing * C["leg_w"][2] * s * .55, 0])
        lowk = max(kn_n[1], kn_f[1])
        if gown:
            ank = max(an_n[1], an_f[1])
            poly = [pts[0], pts[1], tip + np.array([0, -C["leg_w"][2] * s * .5]), tip + np.array([B.facing * C["leg_w"][2] * s * .4, ank - tip[1]]),
                    np.array([min(an_n[0], an_f[0], pel[0]) - C["leg_w"][2] * s * .3 * B.facing, ank]),
                    pel - up * C["hip_d"] * .3 * s]
        else:
            poly = [pts[0], pts[1], tip + np.array([0, -C["leg_w"][2] * s * .55]), tip + np.array([0, C["leg_w"][2] * s * .6]),
                    pel - up * C["hip_d"] * .45 * s + side * 0]
        return chaikin(np.array(poly), 2, closed=True)
    top_c = wai + up * C["torso"] * .05 * s
    hw = W[2] * .5 * 1.02
    hip_c = pel
    hiw = W[1] * .5 * 1.06
    if gown:
        hem_y = max(an_n[1], an_f[1]) - C["ankle_h"] * s * .3
    elif look.get("tutu"):
        hem_y = pel[1] + (kn_n[1] - pel[1]) * .45
    else:
        hem_y = (kn_n[1] + kn_f[1]) / 2 + C["leg_w"][2] * s * .3
    flare = math.tan((12 if not gown else 16) * math.pi / 180) * (hem_y - hip_c[1])
    xs = [kn_n[0], kn_f[0]] if not gown else [an_n[0], an_f[0], kn_n[0], kn_f[0]]
    lo_x = min(min(xs) - C["leg_w"][2] * s * .6, hip_c[0] - hiw - flare)
    hi_x = max(max(xs) + C["leg_w"][2] * s * .6, hip_c[0] + hiw + flare)
    poly = [top_c - side * hw, top_c + side * hw, hip_c + side * hiw, np.array([hi_x if side[0] > 0 else lo_x, hem_y]),
            np.array([(lo_x + hi_x) / 2, hem_y + C["leg_w"][2] * s * .12]),
            np.array([lo_x if side[0] > 0 else hi_x, hem_y]), hip_c - side * hiw]
    return chaikin(np.array(poly), 1, closed=True)


def coat_parts(B, look, W, torso):
    C, J, s = B.C, B.J, B.s
    p = lambda k: np.asarray(J[k], float)
    pel = p("pelvis")
    up = _unit(_v(pel, p("neck")))
    side = np.array([-up[1], up[0]])
    hem = (p("kn_n") + p("kn_f")) / 2
    hem = pel + (hem - pel) * .55
    hw = W[1] * .55
    tails = [pel + up * C["torso"] * .3 * s - side * hw, pel + up * C["torso"] * .3 * s + side * hw,
             hem + side * hw * 1.15, hem - side * hw * 1.15]
    out = [("coat_tail", "coat", chaikin(np.array(tails), 1, closed=True), "coat", "cloth", look["coat"])]
    # open front: a strip of the shirt on the facing side of the chest (3/4 view)
    th = B.yaw * math.pi / 180
    fr = np.array([B.facing, 0.0]) * abs(math.sin(th)) * W[3] * .22
    nb = p("neck")
    strip = ribbon([pel + up * C["torso"] * .35 * s + fr * .6, p("chest") + fr, nb - up * .25 * s + fr * .8],
                   [W[2] * .12, W[3] * .16, W[4] * .12], cap=False, smooth=0)
    out.append(("coat_open", "top", strip, "top", "cloth", look["top"]))
    return out


def apron_poly(B, W):
    J, s, C = B.J, B.s, B.C
    p = lambda k: np.asarray(J[k], float)
    pel, che = p("pelvis"), p("chest")
    up = _unit(_v(pel, p("neck")))
    side = np.array([-up[1], up[0]])
    fr = np.array([B.facing, 0.0]) * abs(math.sin(B.yaw * math.pi / 180)) * W[2] * .18
    hem = pel + (p("kn_n") - pel) * .75
    poly = [che + fr - side * W[3] * .22, che + fr + side * W[3] * .22, pel + fr + side * W[1] * .4, hem + fr + side * W[1] * .42,
            hem + fr - side * W[1] * .42, pel + fr - side * W[1] * .4]
    return np.array(poly)


def head_frame(B):
    J = B.J
    cr, ch = np.asarray(J["crown"], float), np.asarray(J["chin"], float)
    ax = _unit(_v(ch, cr))                  # chin -> crown
    side = np.array([-ax[1], ax[0]])        # rotate: screen "right" of the head axis when upright is (1, 0)
    if side[0] < 0:
        side = -side
    return cr, ch, ax, side


def head_poly(B, look):
    """cranium + jaw: an egg on the head axis, wider and deeper in 3/4 and profile; the jaw follows the facing"""
    C, s, f = B.C, B.s, B.facing
    cr, ch, ax, side = head_frame(B)
    hl = float(np.hypot(*(cr - ch)))
    th = B.yaw * math.pi / 180
    st = abs(math.sin(th))
    hw = (C["head_w"] * (1 - st) + .92 * st) * hl * .5    # half width: front .75 H, profile ~.92 H (skull depth)
    c = ch + ax * hl * .52
    pts = []
    for t in np.linspace(0, 2 * math.pi, 40, endpoint=False):
        x, y = math.cos(t), math.sin(t)        # y > 0 = toward the chin (down the axis)
        r = 1.0
        if y > 0:
            r *= 1 - .22 * y * y * (1 - .4 * st)              # the jaw narrows toward the chin
        px = x * hw * r
        py = y * hl * .5
        if st > .2:
            # 3/4: the face plane advances toward the facing; the back of the skull bulges behind (profile egg)
            if x * f > 0 and y > -.3:
                px += f * hw * .08 * st
            if x * f < 0 and y < .35:
                px -= f * hw * .06 * st
            if x * f < 0 and y > .4:
                px *= 1 - .3 * st                              # the neck takes the back of the jaw
        pts.append(c + side * px - ax * py)
    return np.array(pts)


def hair_back_poly(B, look):
    st_ = look.get("style", "short")
    if st_ not in ("long", "pony"):
        return None
    cr, ch, ax, side = head_frame(B)
    hl = float(np.hypot(*(cr - ch)))
    f = B.facing
    st = abs(math.sin(B.yaw * math.pi / 180))
    back = -f * st
    c = ch + ax * hl * .55
    if st_ == "long":
        top = c + ax * hl * .35
        low = ch - ax * hl * (.9 if B.C["age"] >= 10 else .6)
        w = hl * .55
        poly = [top - side * w * .9, top + side * w * .9, c + side * w * 1.05 + np.array([back * w * .3, 0]),
                low + side * w * .9 + np.array([back * w * .5, 0]), low - side * w * .9 + np.array([back * w * .5, 0]),
                c - side * w * 1.05 + np.array([back * w * .3, 0])]
        return chaikin(np.array(poly), 2, closed=True)
    tail = c + np.array([back * hl * .55, 0]) - ax * hl * .55
    return ribbon([c + np.array([back * hl * .35, 0]), tail], [hl * .32, hl * .14])


def hair_cap_poly(B, look):
    """the hair mass on the skull: hairline above the brow, covering the back of the head in 3/4 (human-117)"""
    st_ = look.get("style", "short")
    if st_ == "bald":
        return None
    cr, ch, ax, side = head_frame(B)
    hl = float(np.hypot(*(cr - ch)))
    hp = head_poly(B, look)
    c = ch + ax * hl * .52
    f = B.facing
    stv = abs(math.sin(B.yaw * math.pi / 180))
    lift = hl * (.06 if st_ != "short" else .04)
    keep = []
    for q in hp:
        rel = q - c
        along = rel @ ax          # + toward the crown
        across = rel @ side
        # hairline: high on the face side, low at the back of the head (3/4), temples
        # hairline: across the forehead at 0.143 H below the crown (canon), down the temples, round the back of the
        # skull to the nape in 3/4 and profile (human-117)
        frac = across * f / max(hl * .5, 1e-6)            # +1 face edge, -1 back of the head
        if frac > .15:
            lim = hl * .3
        else:
            lim = hl * .3 - (.15 - frac) / 1.15 * hl * (.25 + .55 * stv)
        if st_ in ("long", "pony", "bun") and frac < .2:
            lim -= hl * .1
        if along > lim:
            keep.append(q + _unit(rel) * lift)
    if len(keep) < 3:
        return None
    keep = np.array(keep)
    # close along the hairline (a gentle curve, not a straight cut)
    return keep


def hand_poly(B, side, look):
    """hand glyph by on-screen hand length (human-351/354, copy P10): blob / mitten + thumb / palm + finger mass.
    Returns (main polygon, thumb polygon or None); finger separations are added by hand_marks at >= 30 px."""
    C, J, s = B.C, B.J, B.s
    wr, hd = np.asarray(J["wr_" + side], float), np.asarray(J["hand_" + side], float)
    el = np.asarray(J["el_" + side], float)
    u = _unit(_v(wr, hd)) if np.hypot(*_v(wr, hd)) > 1e-3 else _unit(_v(el, wr))
    n = np.array([-u[1], u[0]])
    hl = C["hand"] * s
    bw = C["arm_w"][3] * s
    act = B.pose.act
    if hl < 3.5:
        return ellipse(wr + u * hl * .4, max(.7, bw * .62), max(.7, bw * .62)), None
    fist = act in ("hold", "carry", "carry_side", "lead", "leash", "reins", "rod", "staff", "cane", "chop", "push", "pull",
                   "handlebar", "drink", "hold_up", "work_at", "paint")
    # the palm faces the body: fingers curl toward the figure's front (relaxed curl 20-35 deg, fist 70+)
    fr = n if (n[0] * B.facing) > 0 else -n
    W = hl * .44                                   # breadth .45 of the hand length (human-338)
    palm = wr + u * hl * .5
    if fist:
        k = palm + fr * W * .1
        pts = [wr - n * bw * .45, wr + n * bw * .45, palm + n * W * .55, k + u * hl * .1 + n * W * .45,
               k + u * hl * .18, k + u * hl * .1 - n * W * .45, palm - n * W * .55]
        return chaikin(np.array(pts), 2, closed=True), None
    curl = .35 if act not in ("wave", "cheer", "point", "reach_up", "feed", "surprised", "scared") else .05
    tipdir = _unit(u + fr * curl)
    tip = palm + tipdir * hl * .5
    pts = [wr - n * bw * .45, palm - n * W * .52, tip - n * W * .36, tip + tipdir * hl * .04, tip + n * W * .36,
           palm + n * W * .52, wr + n * bw * .45]
    poly = chaikin(np.array(pts), 2, closed=True)
    thumb = None
    if hl >= 8:
        tb = wr + u * hl * .2 + fr * W * .38
        thumb = ribbon([tb, tb + _unit(u * .7 + fr * .5) * hl * .36], [W * .36, W * .24])
    return poly, thumb


def _stroke(Ly, pts, w, col, alpha=.85, part=None):
    P = chaikin(np.asarray(pts, float), 2)
    n = len(P)
    ws = [w * (.4 + .6 * math.sin(math.pi * (i + .5) / n)) for i in range(n)]   # tapered both ends (pressure)
    clip = None if part is None else np.isin(Ly.P, [PART_IDS.get(q, -1) for q in part]).astype(np.float32)
    _paint(Ly, ribbon(P, ws, cap=True, smooth=0, n_per=2), col, False, None, alpha, clip)


def fold_marks(Ly, B, look, sh, style):
    """cloth folds from ANCHORS only (human-163, human-373): compression folds inside a bent elbow / knee (human-165),
    a few radiating from the crotch toward the forward knee, blouse folds over the belt (human-386), pipe folds down a
    skirt (human-169). Count and length grow with the figure (human-396: 1-3 folds at 15-29 px heads, 3-6 above)."""
    C, J, s, f = B.C, B.J, B.s, B.facing
    p = lambda k: np.asarray(J[k], float)
    stature = s * C["N"]
    w = max(1.0, stature / 230.0)
    many = stature >= 420
    top = look.get("coat") or look.get("dress") or look["top"]
    bot = look["bottom"]
    # elbows (sleeves only)
    if look.get("sleeves", True) or look.get("coat"):
        for sd in "nf":
            e = B.pose.P["e" + sd]
            if e < 25:
                continue
            sh_, el, wr = p("sh_" + sd), p("el_" + sd), p("wr_" + sd)
            inside = _unit(_unit(_v(el, sh_)) + _unit(_v(el, wr)))
            col = sh.shadow(scale(top, .86 if sd == "f" else 1.0), "cloth")
            for k in range(3 if many else 2):
                a = el + inside * C["arm_w"][2] * s * (.15 + .12 * k) + _unit(_v(el, sh_)) * s * .12 * (k - .5)
                b = a + _unit(_v(el, wr)) * s * .22 + inside * s * .04
                _stroke(Ly, [a, (a + b) / 2 + inside * s * .03, b], w, col, part=("top", "coat"))
    trousers = not (look.get("skirt") or look.get("dress") or look.get("shorts"))
    if trousers:
        colb = sh.shadow(bot, "cloth")
        for sd in "nf":
            k_ = B.pose.P["k" + sd]
            hip, kn, an = p("hip_" + sd), p("kn_" + sd), p("an_" + sd)
            if k_ >= 15:
                back = _unit(_unit(_v(kn, hip)) + _unit(_v(kn, an)))
                for i in range(2 if not many else 3):
                    a = kn + back * C["leg_w"][2] * s * (.1 + .1 * i) + _unit(_v(kn, hip)) * s * .1
                    b = kn + back * C["leg_w"][2] * s * (.05 + .1 * i) + _unit(_v(kn, an)) * s * .18
                    _stroke(Ly, [a, kn + back * C["leg_w"][2] * s * .3, b], w, scale(colb, .95 if sd == "n" else .85), part=("bottom",))
            # break folds over the shoe (human-387: 1-2)
            if many:
                a = an + _unit(_v(an, kn)) * s * .25 - np.array([f * C["leg_w"][4] * s * .4, 0])
                _stroke(Ly, [a, a + np.array([f * C["leg_w"][4] * s * .8, s * .05])], w, colb, part=("bottom",))
        # crotch: radiating toward the forward knee
        cr = p("pelvis") + _unit(_v(p("neck"), p("pelvis"))) * C["hip_d"] * .2 * s
        fwd = "n" if (p("kn_n")[0] - p("kn_f")[0]) * f > 0 else "f"
        for i in range(2 if not many else 3):
            tgt = cr + (p("kn_" + fwd) - cr) * (.35 + .12 * i)
            _stroke(Ly, [cr + np.array([0, s * .04 * i]), (cr + tgt) / 2 + np.array([f * s * .03, 0]), tgt], w * .9, colb, part=("bottom",))
    # shirt over the belt
    if not (look.get("dress") or look.get("coat")):
        pel, wai = p("pelvis"), p("waist")
        belt = pel + _v(pel, wai) * .5
        side = np.array([1.0, 0.0])
        colt = sh.shadow(top, "cloth")
        for i, o in enumerate((-.25, .05, .3)[:3 if many else 2]):
            a = belt + side * o * C["waist_w"] * s - np.array([0, s * .02])
            _stroke(Ly, [a, a + np.array([o * s * .1, -s * .22])], w * .9, colt, part=("top",))
    else:
        # skirt / dress: pipe folds from the hip line to the hem (3-5)
        if look.get("skirt") or look.get("dress"):
            pel = p("pelvis")
            hem_y = max(p("kn_n")[1], p("kn_f")[1]) if not look.get("long_skirt") else max(p("an_n")[1], p("an_f")[1]) - s * .2
            if hem_y > pel[1] + s * .5:
                colk = sh.shadow(look.get("dress") or bot, "cloth")
                n = 3 if not many else 5
                for i in range(n):
                    o = (i - (n - 1) / 2) / max(1, n - 1)
                    a = pel + np.array([o * C["hip_w"] * s * .5, s * .35])
                    b = np.array([pel[0] + o * C["hip_w"] * s * .85, hem_y - s * .05])
                    _stroke(Ly, [a, (a + b) / 2, b], w, colk, .7, part=("bottom",))


def hand_marks(Ly, B, side, col, pixel):
    """finger separations: 3 short dark strokes on the finger mass once the hand is >= 30 px (human-351 20-39 row)"""
    C, J, s = B.C, B.J, B.s
    hl = C["hand"] * s
    if hl < 30 or B.pose.act in ("hold", "carry", "carry_side", "lead", "leash", "reins", "rod", "staff", "cane", "chop",
                                 "push", "pull", "handlebar", "drink", "hold_up", "work_at", "paint"):
        return
    wr, hd = np.asarray(J["wr_" + side], float), np.asarray(J["hand_" + side], float)
    u = _unit(_v(wr, hd))
    n = np.array([-u[1], u[0]])
    fr = n if (n[0] * B.facing) > 0 else -n
    curl = .35 if B.pose.act not in ("wave", "cheer", "point", "reach_up", "feed", "surprised", "scared") else .05
    tipdir = _unit(u + fr * curl)
    palm = wr + u * hl * .5
    W = hl * .44
    for o in (-.22, 0.0, .22):
        a = palm + n * W * o + tipdir * hl * .08
        b = palm + n * W * o * .9 + tipdir * hl * .42
        _paint(Ly, ribbon([a, b], [max(.8, hl * .025), max(.6, hl * .015)], cap=False), col, pixel, None)


def foot_poly(B, side):
    """shoe = foot + upper (human-365); length 1.1 H (human-359); front views still show a short wedge (human-371)"""
    C, J, s, f = B.C, B.J, B.s, B.facing
    an, heel, toe = (np.asarray(J[k + side], float) for k in ("an_", "heel_", "toe_"))
    fl = C["foot"] * s
    d = toe - heel
    L = float(np.hypot(*d))
    if L < fl * .5:
        # foreshortened (front-ish view): the foot points out a little and down the screen (toward the viewer)
        d = np.array([f * .55, .35]) * fl * .6 + d * .5
        toe = heel + d
        L = float(np.hypot(*d))
    u = _unit(d)
    nrm = np.array([-u[1], u[0]])
    if nrm[1] < 0:
        nrm = -nrm                     # the sole side is down on screen
    hgt = max(1.0, C["leg_w"][4] * s * 1.05)
    sole_h = an + nrm * hgt * .55
    pts = [an - nrm * hgt * .45 - u * hgt * .2, an - u * hgt * .5 + nrm * hgt * .1, heel + nrm * hgt * .5,
           toe + nrm * hgt * .45, toe + u * hgt * .1 - nrm * hgt * .05, an + u * L * .45 - nrm * hgt * .35]
    return chaikin(np.array(pts), 1, closed=True)


# ------------------------------------------------------------------------------------------------ draw
GROUPS = (("legs", ("leg_f", "thighs", "pelvis", "leg_n")), ("arm_n", ("upper_n", "fore_n")), ("arm_f", ("upper_f", "fore_f")))


def _group_of(name, parts_by_name):
    """garments drawn as ONE mass when their members share a colour (trousers = both legs + the seat; a sleeve =
    upper arm + forearm): one fill and one designed shadow over the union, so the garment reads as cloth, not tubes"""
    for g, members in GROUPS:
        if name in members:
            cols = {tuple(parts_by_name[m][5]) for m in members if m in parts_by_name}
            if len(cols) == 1:
                return g, [m for m in members if m in parts_by_name]
    return None, None


def render(B, look, style="paint", light=(-.6, -.65), sky=(150, 190, 240), key=(255, 248, 235), night=False,
           pixel=False, line=None, post_lines=False, text="", seed=0):
    """draw the posed figure into a Layer (canvas px); returns the Layer (C rgb 0..255, A alpha, P part ids)"""
    head = None
    hl = B.s
    import os as _os
    if hl >= 56 and not pixel and "body2d_head=1" in _os.environ.get("PYDRAW_EXP", ""):   # R1: opt-in (skin match open)
        from .body_head import portrait_head
        head = portrait_head(B, look, style, text, seed, hl)
        if head is not None and head[4] is not None and style != "ink":
            look = dict(look, skin=tuple(float(v) for v in head[4]))
    xs = [v[0] for v in B.J.values()]
    ys = [v[1] for v in B.J.values()]
    pad = B.s * 1.3 + 3
    x0, y0 = int(math.floor(min(xs) - pad)), int(math.floor(min(ys) - pad))
    x1, y1 = int(math.ceil(max(xs) + pad)), int(math.ceil(max(ys) + pad))
    stature = B.s * B.C["N"]
    ss = 4 if stature < 120 else (3 if stature < 400 else 2)
    Ly = Layer(x0, y0, x1 - x0, y1 - y0, ss)
    sh = Shades(light, sky, key, night, stature, style)
    if style == "anime":
        sh.levels = 2                     # cel: one shadow tone per material (A2), no halftone / lit band
    sh.soft = post_lines                  # a comic pass inks colour edges: keep the cel step under its threshold
    parts = build_parts(B, look, style)
    if look.get("armour"):
        parts = [(q[0], q[1], q[2], q[3], "metal" if q[4] == "cloth" and q[3] in ("top", "bottom", "shoes", "coat") else q[4], q[5])
                 for q in parts]
    if head is not None and style != "ink":
        parts = [q for q in parts if q[0] not in ("hair_back", "head")]
    byname = {p_[0]: p_ for p_ in parts}
    line_col = line or (scale(look.get("hair", (40, 34, 30)), .35) if style == "anime" else (38, 32, 28))
    lw_hi = 0
    if style in ("ink", "anime") and not pixel and not post_lines:
        lw_hi = max(1.0, stature / 300.0) * ss * (1.0 if style == "anime" else 1.15)
    inner = stature >= 110            # inner lines only once the parts are big enough to hold them (line hierarchy)
    done = set()
    for name, _k, poly, pid, mat, col in parts:
        if name in done or poly is None or (not isinstance(poly, list) and len(poly) < 3):
            continue
        g, members = _group_of(name, {k: v for k, v in byname.items() if v[2] is not None})
        if g:
            masks = {}
            for mname in members:
                mm_ = Ly.mask_hi(byname[mname][2])
                masks[mname] = (mm_ > .5).astype(np.float32) if pixel else mm_
                done.add(mname)
            m = np.zeros_like(Ly.U)
            for mm_ in masks.values():
                m = np.maximum(m, mm_)
        else:
            masks = None
            m = Ly.mask_hi(poly)
            if pixel:
                m = (m > .5).astype(np.float32)
            done.add(name)
        if not m.any():
            continue
        ys_, xs_ = np.nonzero(m > .5)
        if len(xs_) == 0:
            continue
        # designed shadow shape: the part minus itself shifted toward the light (a band away from the light). Its
        # width is a share of the part's own width across the light (copy P7 0.2-0.4)
        if g in ("legs", "arm_n", "arm_f"):
            wpx = (B.C["leg_w"][1] if g == "legs" else B.C["arm_w"][1]) * B.s * ss
            ext = wpx * 1.1
        else:
            pr = xs_ * sh.lx + ys_ * sh.ly
            ext = float(pr.max() - pr.min())
        share = .32 if mat != "skin" else .28
        if name in ("torso", "pelvis", "skirt", "coat_tail", "thighs"):
            share = .34
        if name.startswith(("hand", "foot", "wrist", "thumb")):
            share = .4
        dsh = max(ss * 1.0, share * ext)
        # the shadow shape is designed on the part's simplified (rounded) silhouette: notches and concavities do not
        # spawn extra wedges of shadow (big shapes first)
        ms = m if (pixel or dsh < 3 * ss) else (_blur(m, dsh * .35) > .5).astype(np.float32)
        shadow_m = np.clip(ms - _shift(ms, sh.lx * dsh, sh.ly * dsh), 0, 1) * m
        far = (g == "arm_f") or (g is None and (name.endswith("_f") or name in ("hair_back",)))
        base = scale(col, .86) if far else col                          # far limbs one step darker (P6 / 3/4 depth)
        if night:
            base = mix(base, scale(sky, .5), .25)
        cols = [(m, base)]
        if masks is not None and "leg_f" in masks and "leg_n" in masks:
            # the far leg one step darker where the near leg does not cover it
            cols.append((masks["leg_f"] * (1 - masks["leg_n"]), scale(base, .88)))
        sc = sh.shadow(base, mat)
        if style == "paint" and not pixel:
            shadow_m = _blur(shadow_m, ss * max(.6, stature / 300.0)) * m
        cols.append((shadow_m, sc))
        if sh.levels >= 3 and not pixel:
            half = np.clip(ms - _shift(ms, sh.lx * dsh * 1.35, sh.ly * dsh * 1.35), 0, 1) * (1 - shadow_m) * m
            if style == "paint":
                half = _blur(half, ss) * m
            cols.insert(1, (half * .55, sh.half(base, mat)))
        if (sh.levels >= 3 and not pixel) or (pixel and stature >= 100):
            lit = np.clip(ms - _shift(ms, -sh.lx * dsh * .3, -sh.ly * dsh * .3), 0, 1) * m
            cols.append((lit * (.7 if not pixel else 1.0), sh.light(base, mat)))
        if sh.levels >= 4 and not pixel:
            # reflected light: a thin band inside the shadow along its far edge (lit by the ground)
            refl = np.clip(shadow_m - _shift(m, -sh.lx * dsh * .1, -sh.ly * dsh * .1), 0, 1) * shadow_m
            cols.append((refl * .35, mix(sc, base, .45)))
        M1 = Ly.down(m)
        for mm, cc in cols:
            mm1 = Ly.down(mm) if mm is not m else M1
            if pixel:
                mm1 = (mm1 > .5).astype(np.float32) * (M1 > .5)
            a = mm1[..., None]
            Ly.C = Ly.C * (1 - a) + np.asarray(cc, np.float32) * a
        if masks is not None and "leg_n" in masks and stature >= 90 and not lw_hi:
            # the near leg's inside contour against the far leg: a shadow line (overlap reads as depth, human-150)
            e = np.clip(masks["leg_n"] - _erode(masks["leg_n"], max(1, ss * .8)), 0, 1) * (masks.get("leg_f", 0) * 1.0)
            if "pelvis" in masks or "thighs" in masks:
                e = e * (1 - _dilate(np.maximum(masks.get("pelvis", 0 * m), masks.get("thighs", 0 * m)), ss))
            if not isinstance(e, float):
                e1 = Ly.down(e)
                if pixel:
                    e1 = (e1 > .5).astype(np.float32)
                Ly.C = Ly.C * (1 - e1[..., None] * .8) + np.asarray(scale(sc, .8), np.float32) * e1[..., None] * .8
        Ly.A = np.maximum(Ly.A, M1 if not pixel else (M1 > .5).astype(np.float32))
        Ly.P[M1 > .5] = PART_IDS.get(pid, 0)
        if lw_hi and (inner or name in ("head",)):
            # key line laid with each shape (later shapes hide earlier lines); inner lines thinner (line hierarchy)
            e = np.clip(m - _erode(m, lw_hi * .55), 0, 1)
            if masks is not None and "leg_n" in masks:
                en = np.clip(masks["leg_n"] - _erode(masks["leg_n"], lw_hi * .5), 0, 1)
                if "pelvis" in masks or "thighs" in masks:
                    en = en * (1 - _dilate(np.maximum(masks.get("pelvis", 0 * m), masks.get("thighs", 0 * m)), lw_hi))
                e = np.maximum(e, en)
            e1 = Ly.down(e)[..., None]
            Ly.C = Ly.C * (1 - e1) + np.asarray(line_col, np.float32) * e1
        Ly.U = np.maximum(Ly.U, m)
    if lw_hi:
        # silhouette line heavier than the inner lines (human line weight rules)
        e = np.clip(Ly.U - _erode(Ly.U, lw_hi * 1.15), 0, 1)
        e1 = Ly.down(e)[..., None]
        Ly.C = Ly.C * (1 - e1) + np.asarray(line_col, np.float32) * e1
    for sd in ("f", "n"):
        hand_marks(Ly, B, sd, sh.shadow(look.get("mittens") or look["skin"], "skin"), pixel)
    if not pixel and stature >= 200:
        fold_marks(Ly, B, look, sh, style)
    if head is not None:
        from .body_head import paste
        paste(Ly, head, B.J["crown"], B.J["chin"])
        # the near arm stays in front of the head when it is raised across it
        return Ly
    hair_and_face(Ly, B, look, sh, style, pixel, line_col)
    return Ly


def _paint(Ly, poly, col, pixel, pid=None, alpha=1.0, clip=None):
    if poly is None or len(poly) < 3:
        return None
    m = Ly.mask_hi(poly)
    m1 = Ly.down(m)
    if pixel:
        m1 = (m1 > .5).astype(np.float32)
    if clip is not None:
        m1 = m1 * clip
    a = (m1 * alpha)[..., None]
    Ly.C = Ly.C * (1 - a) + np.asarray(col, np.float32) * a
    Ly.A = np.maximum(Ly.A, m1 * alpha)
    if pid is not None:
        Ly.P[m1 > .5] = PART_IDS.get(pid, 0)
    return m


def hair_and_face(Ly, B, look, sh, style, pixel, line_col):
    """hair cap, then face features as symbols sized for the head's pixels (copy P10, human-396 ladder)"""
    cr, ch, ax, side = head_frame(B)
    hl = float(np.hypot(*(cr - ch)))
    f = B.facing
    st = abs(math.sin(B.yaw * math.pi / 180))
    ct = abs(math.cos(B.yaw * math.pi / 180))
    hair = look.get("hair", (60, 40, 30))
    if look.get("helm"):
        # a great helm: the head mass in steel, a dark visor slit at the eye line, a lit band on the light side
        hp = head_poly(B, look)
        hp = (hp - (ch + ax * hl * .5)) * 1.1 + (ch + ax * hl * .5)
        mc = look.get("top", (150, 155, 166))
        m = _paint(Ly, hp, mc, pixel, "metal")
        if m is not None:
            dsh = max(Ly.ss, .32 * hl * Ly.ss)
            shm = Ly.down(np.clip(m - _shift(m, sh.lx * dsh, sh.ly * dsh), 0, 1))
            if pixel:
                shm = (shm > .5).astype(np.float32)
            Ly.C = Ly.C * (1 - shm[..., None]) + np.asarray(sh.shadow(mc, "metal"), np.float32) * shm[..., None]
        eye = (ch + ax * hl * .5) + side * B.facing * hl * .2 * abs(math.sin(B.yaw * math.pi / 180))
        hw_ = hl * .42
        _paint(Ly, ribbon([eye - side * hw_ * .8, eye + side * hw_ * .9], [max(1.0, hl * .07), max(1.0, hl * .07)], cap=False),
               (24, 22, 28), pixel, "metal")
        return
    cap = hair_cap_poly(B, look)
    if cap is not None:
        m = _paint(Ly, cap, hair, pixel, "hair")
        if m is not None and hl >= 10:
            ys_, xs_ = np.nonzero(m > .5)
            dsh = max(Ly.ss, .3 * hl * Ly.ss)
            shm = np.clip(m - _shift(m, sh.lx * dsh, sh.ly * dsh), 0, 1)
            a = Ly.down(shm)
            if pixel:
                a = (a > .5).astype(np.float32)
            Ly.C = Ly.C * (1 - a[..., None]) + np.asarray(sh.shadow(hair, "hair"), np.float32) * a[..., None]
    if cap is not None and hl >= 24 and not pixel:
        # lock masses: a few tapered strokes from the parting toward the hairline in the hair's shadow tone, more
        # with size (human-396 detail ladder; hair as masses, not strands)
        n = 3 if hl < 48 else 5
        part_pt = cr - ax * hl * .04 + side * f * hl * .1
        hc = sh.shadow(hair, "hair")
        for i in range(n):
            t = (i + .5) / n
            ang = math.pi * (.15 + .7 * t)
            end = (ch + ax * hl * .52) + (side * math.cos(ang) * -f + ax * math.sin(ang) * .2) * hl * .5
            mid = (part_pt + end) / 2 + ax * hl * .06
            _stroke(Ly, [part_pt, mid, end], max(1.0, hl * .035), hc, .55, part=("hair",))
    if look.get("style") == "bun":
        c = cr - ax * hl * .02 + np.array([-f * st * hl * .3, 0])
        _paint(Ly, ellipse(c, hl * .22, hl * .2), hair, pixel, "hair")
    if look.get("beard") and hl >= 6:
        # the beard wraps the jaw from ear to ear and stays below the mouth (faces lane note: never across it)
        hp = head_poly(B, look)
        c0 = ch + ax * hl * .5
        rel = hp - c0
        low = hp[(rel @ ax) < -hl * .12]
        if len(low) >= 3:
            chin_pt = ch - ax * hl * (.07 if not look.get("beard_col") else .25)
            _paint(Ly, chaikin(np.vstack([low, chin_pt[None]]), 1, closed=True), look.get("beard_col") or hair, pixel, "hair")
    if hl < 5:
        return
    # face centre line: advances toward the facing with the turn (3/4: about a third of the half width)
    hw = (B.C["head_w"] * (1 - st) + .92 * st) * hl * .5
    cx = (ch + ax * hl * .5) + side * f * hw * .62 * st
    kid = B.C["age"] < 13
    eye_y = .44 if kid else .5                            # human-471: the eye line is lower in children
    eye_c = cx - ax * hl * (eye_y - .5)
    dark = (30, 24, 26) if not look.get("eye") else scale(look["eye"], .4)
    sep = hw * .42 * (ct * .85 + .15)
    eyes = [eye_c - side * f * sep, eye_c + side * f * sep] if B.yaw < 72 else [eye_c - side * f * sep * .3]
    if st > .45 and len(eyes) == 2:
        eyes[1] = eye_c + side * f * sep * .75                # the far eye foreshortens toward the profile edge
    r = max(.55, hl * (.05 if not kid else .062) * (1.25 if pixel else 1.0))   # pixel eyes read a size up
    if hl < 14:
        for e in eyes[:1 if B.yaw > 60 else 2]:
            _paint(Ly, ellipse(e, r * .9, r * 1.1), dark, pixel, "face")
        return
    # 14+ px heads: brows, eyes with a white at 30+, nose shadow, mouth stroke
    for i, e in enumerate(eyes):
        k = 1.0 if i == 0 else .8
        ang = math.atan2(side[1], side[0])
        if hl >= (12 if pixel else 56):   # pixel: a white + dark pupil from 12 grid px, so eyes read on any skin (critic13 12)
            # the eye opening (a softened white, never paper white), iris toward the gaze, upper lid line (human-054/122)
            _paint(Ly, ellipse(e, r * 1.6 * k, r * .78, ang), mix(look["skin"], (246, 242, 236), .6), pixel, "face")
            _paint(Ly, ellipse(e + side * f * r * .3, r * .62 * k, r * .74), dark, pixel, "face")
            _paint(Ly, ribbon([e - side * r * 1.6 * k - ax * r * .05, e + ax * r * .55, e + side * r * 1.6 * k - ax * r * .1],
                              [r * .3, r * .38, r * .22]), scale(line_col, 1.0), pixel, "face")
        else:
            _paint(Ly, ellipse(e, r * .7 * k, r * .95, ang), dark, pixel, "face")
        if hl >= 20:
            # brow: low at the inner end, arching to its peak two thirds out (a neutral brow; expressions are the
            # faces lane's), never slanting down at the outer end (read as sad at 400+ px, looked)
            inn = side * (1.0 if float((eye_c - e) @ side) >= 0 else -1.0)
            _paint(Ly, ribbon([e + ax * r * 2.0 + inn * r * 1.2 * k, e + ax * r * 2.45 - inn * r * .5 * k,
                               e + ax * r * 2.2 - inn * r * 1.45 * k], [r * .34, r * .3, r * .16]),
                   mix(look["skin"], scale(look.get("hair", dark), .7), .7), pixel, "face")
    skin = look["skin"]
    nose = cx - ax * hl * (.72 - .5) + side * f * hw * .08 * (1 + st)
    _paint(Ly, ellipse(nose, hl * .05, hl * .07), sh.shadow(skin, "skin"), pixel, "face")
    if B.yaw > 74:
        # profile: the nose breaks the face contour (a small wedge in the skin colour beyond the face edge)
        hp = head_poly(B, look)
        c0 = ch + ax * hl * .5
        band = hp[np.abs((hp - c0) @ ax + hl * .15) < hl * .14]
        if len(band):
            edge = band[np.argmax((band @ side) * f)]
            tip = edge + side * f * hl * (.06 if B.C["sex"] == "m" and B.C["age"] >= 13 else .04) * st - ax * hl * .1
            _paint(Ly, np.array([edge + ax * hl * .1, tip, edge - ax * hl * .12, edge - side * f * hl * .05]), skin, pixel, "face")
    mouth = cx - ax * hl * (.82 - .5) + side * f * hw * .05
    mw = hw * .34 * (ct * .7 + .3)
    _paint(Ly, ribbon([mouth - side * mw, mouth + side * mw], [max(.6, hl * .026), max(.6, hl * .02)]),
           mix(sh.shadow(skin, "skin"), (150, 70, 66), .3), pixel, "face")
    if st > .25 and hl >= 18:
        ear = (ch + ax * hl * .52) - side * f * hw * (.25 + .2 * st)
        _paint(Ly, ellipse(ear, hl * .07, hl * .12), sh.half(skin, "skin"), pixel, "face")
    if hl >= 56 and not pixel:
        # detail grows with size (WAVE20: 1024 must show more): lips as two masses (upper darker, lower lit), the
        # nostril, the lid crease, a catch light, the cheek plane lit, the ear's inner shadow (human-117/122/058)
        lipc = mix(skin, (170, 80, 76), .45)
        _paint(Ly, ribbon([mouth - side * mw * .85 + ax * hl * .012, mouth + ax * hl * .03, mouth + side * mw * .85 + ax * hl * .012],
                          [hl * .02, hl * .034, hl * .02]), scale(lipc, .82), pixel, "face")
        _paint(Ly, ribbon([mouth - side * mw * .6 - ax * hl * .03, mouth + side * mw * .6 - ax * hl * .03],
                          [hl * .028, hl * .024]), mix(lipc, skin, .35), pixel, "face")
        _paint(Ly, ellipse(nose - ax * hl * .02 + side * f * hl * .02, hl * .018, hl * .012), sh.shadow(sh.shadow(skin, "skin"), "skin"),
               pixel, "face")
        for i, e in enumerate(eyes):
            k = 1.0 if i == 0 else .8
            _paint(Ly, ribbon([e + ax * r * 1.25 - side * r * 1.4 * k, e + ax * r * 1.5, e + ax * r * 1.2 + side * r * 1.4 * k],
                              [r * .14, r * .18, r * .12]), sh.shadow(skin, "skin"), pixel, "face")
            _paint(Ly, ellipse(e + side * f * r * .1 + ax * r * .25, r * .16, r * .16), (250, 248, 244), pixel, "face")
        cheek = cx - ax * hl * .12 - side * f * hw * .3 * (1 if st > .2 else 0)
        _paint(Ly, ellipse(cheek, hl * .12, hl * .08), mix(skin, (235, 150, 140), .18), pixel, "face", .5)
        if st > .25:
            _paint(Ly, ellipse(ear + side * f * hl * .01, hl * .035, hl * .07), sh.shadow(skin, "skin"), pixel, "face")


def stamp(cv, Ly, cid, part_base=None, pixel=False):
    """write the layer into a pydraw Canvas (list-of-lists px, ids, parts) over the covered pixels"""
    H, W = cv.h, cv.w
    xa, ya = max(0, Ly.x0), max(0, Ly.y0)
    xb, yb = min(W, Ly.x0 + Ly.w), min(H, Ly.y0 + Ly.h)
    if xa >= xb or ya >= yb:
        return
    A = Ly.A[ya - Ly.y0:yb - Ly.y0, xa - Ly.x0:xb - Ly.x0]
    C = Ly.C[ya - Ly.y0:yb - Ly.y0, xa - Ly.x0:xb - Ly.x0]
    P = Ly.P[ya - Ly.y0:yb - Ly.y0, xa - Ly.x0:xb - Ly.x0]
    if getattr(cv, "part", None) is None and cid is not None:
        cv.set_part(1)
        cv.set_part(None)
    parts = getattr(cv, "part", None)
    ys, xs = np.nonzero(A > (.5 if pixel else .004))
    a_ = A[ys, xs].tolist()
    c_ = C[ys, xs].tolist()
    p_ = P[ys, xs].tolist()
    px, ids = cv.px, cv.ids
    lay = getattr(cv, "layer", None)
    for y, x, a, c, pp in zip((ys + ya).tolist(), (xs + xa).tolist(), a_, c_, p_):
        if pixel:
            a = 1.0
        q = px[y][x]
        q[0] += (c[0] - q[0]) * a
        q[1] += (c[1] - q[1]) * a
        q[2] += (c[2] - q[2]) * a
        if a >= .5 and cid is not None:
            ids[y][x] = cid
            if parts is not None:
                parts[y][x] = pp
            if lay is not None:
                lay[y, x] = 0
