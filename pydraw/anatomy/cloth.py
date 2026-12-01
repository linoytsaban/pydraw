"""pydraw.anatomy.cloth (wave 17, body lane): clothes as OFFSET SHELLS of the body sculpt that sit on the high points
and bridge the hollows (docs/research17/units/torso_limbs.md R26, checklist ck22; Loomis ch. XII: "the fabric falls
away from the most prominent forms underneath: shoulders, breasts, hips, buttocks, and knees"; Medlej: "the garment
should never look painted on").

Each garment = a thin shell around an OUTER surface; the outer surface = smooth union of
  (a) the body offset by an ease (the cloth touches the high points: shoulders, chest peaks, buttocks, knees), and
  (b) DRAPE volumes hung from those high points (a shirt hangs straight from the chest peak to the hem and does not
      follow the waist pinch, R26; trousers hang from the knee front to the shoe so the calf vanishes; a skirt is a
      bell from the hips), with a large blend in the armpit and the crotch so those hollows are bridged,
then clipped at the openings (neckline, sleeve ends, hem, waistband) and hollowed to a shell (an opening shows the
inside, not a solid plug). Soft folds: a few low vertical folds below the chest / under the skirt, and the trouser
"half-lock" break over the shoe.

  outfit(J, torso, parts, spec, fem, child, fat) -> [Part]   spec: "tshirt", "trousers", "dress", joined by "+"
Materials: top / dress = CLOTH (12), trousers = CLOTH2 (13). Knob: PYDRAW_EXP bcloth=0 -> no drape (plain offsets)."""
import numpy as np
from .core import Part, Line, round_cone, ellipsoid, capsule, smin, smax, bezier_tube, _v, CLOTH, CLOTH2
from .torso import knob, smoothstep, lerp


def shell(d, th):
    """a thin shell of thickness th whose OUTER face is the surface d = 0"""
    return np.abs(d + th * .5) - th * .5


def ell_cone(p, a, b, ra, rb, aspect, fwd, fold=None):
    """a tapered tube a -> b with an elliptic cross-section (depth = aspect * width), front axis fwd; fold =
    (n, amp, t0) adds n soft vertical folds whose depth grows from t0 to b. Approximate SDF (Lipschitz < ~1.2)."""
    ax = b - a
    L = float(np.linalg.norm(ax))
    u = ax / L
    z = _v(fwd) - u * float(np.dot(fwd, u))
    z /= np.linalg.norm(z)
    x = np.cross(u, z)
    q = p - a
    t = q @ u
    qx, qz = q @ x, (q @ z) / aspect
    r = np.sqrt(qx * qx + qz * qz)
    tt = np.clip(t / L, 0, 1)
    rad = ra + (rb - ra) * tt
    if fold is not None:
        n, amp, t0 = fold
        ang = np.arctan2(qz, qx)
        rad = rad + amp * np.cos(n * ang) * smoothstep(t0, 1.0, tt)
    side = (r - rad) * min(1.0, aspect)
    cap = np.maximum(-t, t - L)
    return np.maximum(side, cap)


def profile_tube(p, a, b, ts, rs, aspect, fwd, fold=None):
    """a tube a -> b whose elliptic cross-section radius follows the profile (ts, rs) (ts in 0..1 along the axis):
    one continuous surface, no blend bulge where two cones would meet (a skirt over the hips, a shirt over the waist)"""
    ax = b - a
    L = float(np.linalg.norm(ax))
    u = ax / L
    z = _v(fwd) - u * float(np.dot(fwd, u))
    z /= np.linalg.norm(z)
    x = np.cross(u, z)
    q = p - a
    t = q @ u
    qx, qz = q @ x, (q @ z) / aspect
    r = np.sqrt(qx * qx + qz * qz)
    tt = np.clip(t / L, 0, 1)
    rad = np.interp(tt, ts, rs)
    if fold is not None:
        n, amp, t0 = fold
        ang = np.arctan2(qz, qx)
        rad = rad + amp * np.cos(n * ang + 1.3 * np.sin(2 * ang)) * smoothstep(t0, 1.0, tt)
    # the slope of the profile shrinks the true distance a little: scale by 1/sqrt(1 + slope^2)
    sl = np.abs(np.gradient(np.asarray(rs, float), np.asarray(ts, float) * L)).max() if len(ts) > 1 else 0
    side = (r - rad) * min(1.0, aspect) / np.sqrt(1 + sl * sl)
    cap = np.maximum(-t, t - L)
    return np.maximum(side, cap)


class Garment(Part):
    """outer(p) -> d of the outer surface, clips: list of fn(p) -> d (solid where < 0), th: shell thickness"""

    def __init__(self, name, mat, outer, clips, th, lo, hi):
        super().__init__()
        self.name, self.mat, self.outer, self.clips, self.th = name, mat, outer, clips, th
        self.lo, self.hi = _v(lo), _v(hi)

    def eval(self, p, want_mat=False):
        d = shell(self.outer(p), self.th)
        for c in self.clips:
            d = smax(d, c(p), self.th * .5)
        if want_mat:
            return d, np.full(len(p), self.mat, np.int16)
        return d

    def bounds(self):
        return self.lo, self.hi


class Solid(Part):
    """a solid cloth piece (a strap, a band) given by its SDF"""

    def __init__(self, name, mat, fn, lo, hi):
        super().__init__()
        self.name, self.mat, self.fn, self.lo, self.hi = name, mat, fn, _v(lo), _v(hi)

    def eval(self, p, want_mat=False):
        d = self.fn(p)
        return (d, np.full(len(p), self.mat, np.int16)) if want_mat else d

    def bounds(self):
        return self.lo, self.hi


def _probe(part, o, u, maxd, n=240):
    """the first surface point of `part` from o along u (a march + bisection)"""
    t = np.linspace(0, maxd, n)
    d = part.eval(o[None] + t[:, None] * u[None])
    k = int(np.argmax(d < 0))
    if d[k] >= 0:
        return o + u * maxd
    a, b = t[max(k - 1, 0)], t[k]
    for _ in range(20):
        c = (a + b) / 2
        if part.eval((o + c * u)[None])[0] < 0:
            b = c
        else:
            a = c
    return o + u * b


def bust_hull(T, H, fem=0.0):
    """an ellipsoid through the chest peaks (pecs / breasts): cloth spans from peak to peak, no under-breast fold and no
    two domes show through a shirt or a bodice (R26, critic9 r3)"""
    lm = T.landmarks()
    nb = T.J["neck_base"]
    pk = lm["nipple_l"]
    c = _v((0, pk[1] + .06 * H, nb[2] - .05 * H))
    # on a woman the hull is shorter and sits closer, so the profile falls from the peak instead of a round ball
    r = _v((abs(pk[0]) + .30 * H, lerp(.58, .44, fem) * H, pk[2] - c[2] + lerp(.07, .04, fem) * H))
    return c, r


def _bounds_of(parts, pad):
    lo = np.min([p.bounds()[0] for p in parts], 0) - pad
    hi = np.max([p.bounds()[1] for p in parts], 0) + pad
    return lo, hi


def _plane(o, n):
    n = _v(n) / np.linalg.norm(n)
    return lambda p, o=_v(o), n=n: (p - o) @ n


def tshirt(J, T, arms, fem, child, fat):
    H = J["H"]
    lm = T.landmarks()
    ease = .04 * H
    drape = knob("bcloth")
    nb = J["neck_base"]
    tab = T.T
    hip_y = J["hipc"][1]
    hem_y = hip_y + (.18 if not child else .22) * H      # a T-shirt ends over the hips
    # the chest peak level (pecs / breasts) and its half width / depth: the shirt hangs straight down from it (R26)
    pk = lm["nipple_l"]
    chest_y = pk[1]
    cw = max(tab["rib_r"][0] + .10, abs(pk[0]) / H + .18)
    cd_front = (pk[2] - nb[2]) / H + .05
    hipw = tab["troch"] * .92
    hem_w = max(cw * 1.02, hipw + .06) + .04 * fat
    zc = nb[2] + (cd_front - tab["rib_r"][2] * 1.05) * .5 * H - .03 * H
    depth_top = (cd_front + tab["rib_r"][2] * 1.05) * .5
    bh_c, bh_r = bust_hull(T, H, fem)
    hull_c = T.C.w(*tab["rib_c"]) + T.C.R[1] * .04 * H
    hull_r = (_v(tab["rib_r"]) + _v((.10, .06, .17 + .08 * fem))) * H
    nav = lm["navel"]
    zf, zb = nav[2] + .01 * H, nb[2] - tab["rib_r"][2] * H
    belly_c = _v((0, nav[1], (zf + zb) / 2))
    belly_r = _v(((tab["waist"] + .06) * H, .45 * H, (zf - zb) / 2))
    a = _v((0, chest_y, zc))
    b = _v((0, hem_y - .1 * H, zc - .02 * H))
    asp = depth_top / cw
    folds = (5, .025 * H, .35)
    # fit (0 = loose, hangs straight from the chest peak; 1 = follows the waist): R26 says a shirt must not follow the
    # pinch unless fit > .7; a woman's T-shirt is cut a little closer (est .45), a man's loose (.15)
    fit = lerp(.15, .45, fem)
    waist_y = J["neck_base"][1] + tab["waist_y"] * H
    straight = lerp(cw, hem_w, (chest_y - waist_y) / (chest_y - b[1]))
    tw = lerp(straight, tab["waist"] + .09, fit)
    ts = [0, (chest_y - waist_y) / (chest_y - b[1]), 1]
    rs = _v([cw, tw, hem_w]) * H

    # one garment (no armhole seam): the sleeve = the arm offset and a sleeve cone (a hull of the deltoid and the
    # sleeve end, a little bell at the opening), both kept only above the sleeve end plane
    sleeves = []
    for A in arms:
        u = (A.U.a - A.U.b) / np.linalg.norm(A.U.a - A.U.b)
        gq = lerp(1, .86, fem) * lerp(1, .74, child)
        sleeves.append((A, A.U.at(.52, 0, 0), u, A.U.at(.06, .04, 0), A.U.at(.52, 0, 0), .25 * H * gq, .225 * H * gq))

    def outer(p):
        d = T.eval(p) - ease
        for A, o_, u_, s0, s1, r0, r1 in sleeves:
            keep = -((p - o_) @ u_)                    # < 0 on the shoulder side of the sleeve end
            dA = A.eval(p) - ease
            if drape:
                dA = smin(dA, round_cone(p, s0, s1, r0, r1), .05 * H)
            d = smin(d, np.maximum(dA, keep), .16 * H)   # the armpit is bridged (R26)
        if drape:
            dr = profile_tube(p, a, b, ts, rs, asp, (0, 0, 1), folds)
            d = smin(d, dr, .08 * H)
            # the chest hull: the shirt spans the pec / sternum groove from peak to peak (it touches the high points
            # and bridges the hollows, R26)
            # the hulls melt in with a LARGE blend so the cloth is one convex surface over the chest (no relief)
            d = smin(d, ellipsoid(p, hull_c, hull_r, T.C.R), .16 * H)
            d = smin(d, ellipsoid(p, belly_c, belly_r, T.C.R), .14 * H)   # spans the navel / rectus hollows
            d = smin(d, ellipsoid(p, bh_c, bh_r, T.C.R), .2 * H)
        return d
    clips = []
    # neckline: a crew neck - everything above a plane from just above the pit (front) to above the nape (back),
    # near the neck, is open
    pit = lm["pit"]
    nape = lm["nape"]
    f0, b0 = pit + _v((0, .04, 0)) * H, nape + _v((0, .16, 0)) * H
    nrm = np.cross(_v((1, 0, 0)), f0 - b0)
    nrm = nrm / np.linalg.norm(nrm)
    nrm = nrm if nrm[1] > 0 else -nrm
    ncx = (pit + nape) / 2

    def neck_clip(p, f0=f0, nrm=nrm, ncx=ncx):
        above = -((p - f0) @ nrm)                    # < 0 above the neckline plane
        rxz = np.sqrt((p[:, 0] - ncx[0]) ** 2 + ((p[:, 2] - ncx[2]) * .9) ** 2) - .44 * H
        return -smax(above, rxz, .06 * H)
    clips.append(neck_clip)
    clips.append(_plane(_v((0, hem_y, 0)), (0, -1, 0)))         # the hem
    lo, hi = _bounds_of([T] + list(arms), .3 * H)
    lo[1] = hem_y - .3 * H
    return [Garment("tshirt", CLOTH, outer, clips, .05 * H, lo, hi)]


def trousers(J, T, legs, fem, child, fat):
    H = J["H"]
    lm = T.landmarks()
    ease = .03 * H
    drape = knob("bcloth")
    hip_y = J["hipc"][1]
    top_y = hip_y + (T.T["crest"] - .05) * H        # the waistband at the top of the hips
    floor = 0.0
    hem_y = J["ankle_y"] * .55                        # over the shoe, a half break
    hems = {}

    def outer(p):
        d = T.eval(p) - ease
        for Lg in legs:
            d = smin(d, Lg.eval(p) - ease, .10 * H)
        if drape:
            for Lg in legs:
                # the thigh: a cone hip -> knee that bridges the inner hollow; the shin: hangs from the knee front
                # to the shoe so the calf vanishes in the front view (R26, ck22)
                hip, knee, ank = Lg.T.a, Lg.T.b, Lg.Sh.b
                s = Lg.s
                # ONE profile hip -> knee -> hem: wide over the buttock / front thigh, touching the knee, then hanging
                # straight to the shoe wide enough to contain the calf (the calf vanishes, the hem breaks over the shoe)
                gq = (1 - .12 * fem) * (1 - .14 * child) * (1 + max(fat - .35, 0) * .3)
                top = hip + _v((s * .06, .05, -.02)) * H
                hem = _v((ank[0] + s * .02 * H, hem_y, ank[2] - .02 * H))
                Lt = float(np.linalg.norm(hem - top))
                tk = float(np.linalg.norm(knee - top)) / Lt
                ts = [0, tk * .5, tk, 1]
                rs = _v([.40 * (1 + .08 * fem), .35, .30, .29]) * H * gq   # wide over the knee: it drapes, no ball
                d = smin(d, profile_tube(p, top, hem, ts, rs, 1.08, (0, 0, 1), (3, .012 * H, .8)), .08 * H)
        return d
    clips = [_plane(_v((0, top_y, 0)), (0, 1, 0)), _plane(_v((0, hem_y, 0)), (0, -1, 0))]
    lo, hi = _bounds_of([T] + list(legs), .3 * H)
    hi[1] = top_y + .1 * H
    lo[1] = 0.0
    return Garment("trousers", CLOTH2, outer, clips, .028 * H, lo, hi)


def dress(J, T, arms, legs, fem, child, fat):
    """a sleeveless dress: fitted bodice over the bust (touching the breasts and bridging under them), a waist seam,
    and a bell skirt from the hips (the legs inside are hidden, R26) ending below the knee; two shoulder straps"""
    H = J["H"]
    lm = T.landmarks()
    ease = .03 * H
    drape = knob("bcloth")
    tab = T.T
    hip_y = J["hipc"][1]
    knee_y = (J["knee_l"][1] + J["knee_r"][1]) / 2
    hem_y = knee_y - .45 * H
    hipw = tab["troch"] + .06
    pk = lm["nipple_l"]
    waist_y = J["neck_base"][1] + tab["waist_y"] * H
    nb = J["neck_base"]
    z0 = nb[2] - .05 * H
    nav = lm["navel"]
    zf, zb = nav[2] + .01 * H, nb[2] - tab["rib_r"][2] * H
    belly_c = _v((0, nav[1], (zf + zb) / 2))
    belly_r = _v(((tab["waist"] + .05) * H, .40 * H, (zf - zb) / 2))
    bh_c, bh_r = bust_hull(T, H, fem)

    def outer(p):
        d = T.eval(p) - ease
        if drape:
            # ONE profile from the bust peaks to the hem: hanging straight under the bust (bridging the fold), in to
            # the waist seam, resting on the hips (the high point, R26), then a bell with folds deepening to the hem
            a = _v((0, pk[1], z0))
            b = _v((0, hem_y, z0 + .02 * H))
            Lt = pk[1] - hem_y

            def tt(y):
                return (pk[1] - y) / Lt
            cw = abs(pk[0]) / H + .16
            ts = [0, tt(waist_y + .05 * H), tt(waist_y), tt(hip_y + .05 * H), tt(hip_y - .3 * H), 1]
            rs = _v([cw, tab["waist"] + .07, tab["waist"] + .07, hipw - .02, hipw + .03, hipw + .30]) * H
            d = smin(d, profile_tube(p, a, b, ts, rs, .80, (0, 0, 1), (6, .085 * H, .35)), .06 * H)
            d = smin(d, ellipsoid(p, belly_c, belly_r, T.C.R), .12 * H)    # spans the navel hollow
            d = smin(d, ellipsoid(p, bh_c, bh_r, T.C.R), .18 * H)
        return d
    under = lm["armpit_f_l"][1] + .06 * H
    zc0 = z0

    def hem_clip(p, zc0=zc0):
        # the hem follows the folds: the crests (out) hang a little lower than the troughs (est .05 H)
        ang = np.arctan2((p[:, 2] - zc0) / .8, p[:, 0])
        yh = hem_y + .05 * H * np.cos(6 * ang + 1.3 * np.sin(2 * ang))
        return yh - p[:, 1]
    clips = [hem_clip]
    # the neckline: the bodice stops a little above the armpit line, with a soft scoop in front; the straps are round
    # tubes laid over the shoulder (they sit on the high point, the trapezius, and fall to the bodice front and back)

    def top_clip(p, under=under):
        c = p[:, 1] - under
        c = c + .10 * H * np.exp(-(p[:, 0] / (.45 * H)) ** 2) * (p[:, 2] > nb[2])   # a shallow straight neckline
        return c
    clips.append(top_clip)
    strap_parts = []
    for s_ in (1, -1):
        x = s_ * .34 * H
        f = _probe(T, _v((x, under - .04 * H, nb[2] + 1.0 * H)), _v((0, 0, -1)), 1.4 * H) + _v((0, 0, .02)) * H
        bk = _probe(T, _v((x, under - .04 * H, nb[2] - 1.0 * H)), _v((0, 0, 1)), 1.4 * H) - _v((0, 0, .02)) * H
        top = _probe(T, _v((x, nb[1] + .6 * H, nb[2] - .04 * H)), _v((0, -1, 0)), 1.2 * H) + _v((0, .035, 0)) * H
        for end, zdir in ((f, -1), (bk, 1)):
            ym = (end[1] + top[1]) / 2
            m = _probe(T, _v((x, ym, nb[2] - zdir * 1.0 * H)), _v((0, 0, zdir)), 1.4 * H) - _v((0, 0, zdir * .05)) * H
            m[1] += .03 * H
            strap_parts.append((end, 2 * m - (end + top) / 2, top))

    def outer_straps(p):
        d = np.full(len(p), 1e3)
        for e_, c_, t_ in strap_parts:
            d = np.minimum(d, bezier_tube(p, e_, c_, t_, .032 * H, .032 * H))
        return d
    parts = [T] + list(legs)
    lo, hi = _bounds_of([T], .4 * H)
    lo[1] = hem_y - .1 * H
    lo[0], hi[0] = lo[0] - .3 * H, hi[0] + .3 * H
    lo[2], hi[2] = lo[2] - .3 * H, hi[2] + .3 * H
    g = Garment("dress", CLOTH, outer, clips, .028 * H, lo, hi)
    st = Solid("dress_straps", CLOTH, outer_straps, lo, hi)
    return [g, st]


def outfit(J, T, parts, spec, fem, child, fat):
    names = [s.strip() for s in str(spec).split("+") if s.strip()]
    arms = [p for p in parts if p.name.startswith("arm_")]
    legs = [p for p in parts if p.name.startswith("leg_")]
    out = []
    for n in names:
        if n in ("tshirt", "t-shirt", "shirt"):
            out.extend(tshirt(J, T, arms, fem, child, fat))
        elif n in ("trousers", "pants", "jeans"):
            out.append(trousers(J, T, legs, fem, child, fat))
        elif n == "dress":
            out.extend(dress(J, T, arms, legs, fem, child, fat))
    return out
