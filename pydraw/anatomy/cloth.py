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
from .core import Part, Line, round_cone, ellipsoid, capsule, smin, smax, _v, CLOTH, CLOTH2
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
    hull_c = T.C.w(*tab["rib_c"]) + T.C.R[1] * .04 * H
    hull_r = (_v(tab["rib_r"]) + _v((.06, .02, .11 + .08 * fem))) * H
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

    arm_cut = [(A, A.U.at(.5, 0, 0), (A.U.a - A.U.b) / np.linalg.norm(A.U.a - A.U.b)) for A in arms]

    def outer(p):
        d = T.eval(p) - ease
        for A, o_, u_ in arm_cut:
            # only the arm above the sleeve end bridges the armpit (R26); below it the arm is bare
            d = smin(d, np.maximum(A.eval(p) - ease, -((p - o_) @ u_)), .22 * H)
        if drape:
            dr = profile_tube(p, a, b, ts, rs, asp, (0, 0, 1), folds)
            d = smin(d, dr, .08 * H)
            # the chest hull: the shirt spans the pec / sternum groove from peak to peak (it touches the high points
            # and bridges the hollows, R26)
            d = smin(d, ellipsoid(p, hull_c, hull_r, T.C.R), .06 * H)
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
        rxz = np.sqrt((p[:, 0] - ncx[0]) ** 2 + ((p[:, 2] - ncx[2]) * .9) ** 2) - .42 * H
        return -np.maximum(above, rxz)
    clips.append(neck_clip)
    clips.append(_plane(_v((0, hem_y, 0)), (0, -1, 0)))         # the hem
    # the armholes: the body of the shirt stops at a plane through each shoulder; the sleeves take over outside
    for A in arms:
        sx = A.s
        sd_ = "l" if sx > 0 else "r"
        ax_ = abs(lm["acromion_" + sd_][0])
        ay_ = lm["armpit_f_" + sd_][1] - .05 * H
        # open = beyond the armhole plane AND above the armpit (below it the shirt body hangs freely)
        clips.append(lambda p, sx=sx, ax_=ax_, ay_=ay_: -np.maximum((ax_ - .02 * H) - sx * p[:, 0], ay_ - p[:, 1]))
    lo, hi = _bounds_of([T] + list(arms), .3 * H)
    lo[1] = hem_y - .3 * H
    out = [Garment("tshirt", CLOTH, outer, clips, .028 * H, lo, hi)]
    for A in arms:
        sx = A.s
        sd = "l" if sx > 0 else "r"
        ax_ = abs(lm["acromion_" + sd][0])
        s0 = A.U.at(.08, .05, 0)
        s1 = A.U.at(.50, 0, 0)
        r0, r1 = .26 * H * lerp(1, .84, fem), .215 * H * lerp(1, .84, fem)

        def souter(p, A=A, s0=s0, s1=s1, r0=r0, r1=r1):
            d = A.eval(p) - ease
            if drape:
                # the sleeve: a hull of the deltoid and the sleeve end, a little bell at the opening
                d = smin(d, round_cone(p, s0, s1, r0, r1), .06 * H)
            return d
        u = (A.U.a - A.U.b) / np.linalg.norm(A.U.a - A.U.b)
        o = A.U.at(.52, 0, 0)
        sclips = [lambda p, o=o, u=u: -((p - o) @ u),                      # the sleeve end (toward the shoulder solid)
                  lambda p, sx=sx, ax_=ax_: -(sx * p[:, 0] - (ax_ - .14 * H))]   # overlaps the body at the armhole
        slo, shi = _bounds_of([A], .3 * H)
        out.append(Garment("sleeve_" + sd, CLOTH, souter, sclips, .028 * H, slo, shi))
    return out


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
                rs = _v([.40 * (1 + .08 * fem), .33, .265, .27]) * H * gq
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
            d = smin(d, profile_tube(p, a, b, ts, rs, .80, (0, 0, 1), (7, .05 * H, .45)), .06 * H)
        return d
    under = lm["armpit_f_l"][1] + .06 * H
    clips = [_plane(_v((0, hem_y, 0)), (0, -1, 0))]
    # the neckline / armholes: keep the bodice below the armpit line in front and back, except the straps
    straps = []
    for sd, s in (("l", 1), ("r", -1)):
        straps.append((lm["clav_" + sd] + _v((s * .18, 0, 0)) * H, lm["acromion_" + sd]))

    def top_clip(p, under=under):
        c = p[:, 1] - under
        # a soft scoop neck: lower in the middle
        c = c + .25 * H * np.exp(-(p[:, 0] / (.3 * H)) ** 2) * (p[:, 2] > nb[2])
        for a_, b_ in straps:
            sx = np.sign(a_[0])
            mid = _v((a_[0] * .75 + b_[0] * .25 - sx * .05 * H, 0, 0))
            band = np.abs(p[:, 0] - mid[0]) - .07 * H
            c = np.minimum(c, band)
        return c
    clips.append(top_clip)
    clips.append(_plane(nb + _v((0, -.02, 0)) * H, (0, 1, 0)))      # nothing above the neck base (straps end there)
    parts = [T] + list(legs)
    lo, hi = _bounds_of([T], .4 * H)
    lo[1] = hem_y - .1 * H
    lo[0], hi[0] = lo[0] - .3 * H, hi[0] + .3 * H
    lo[2], hi[2] = lo[2] - .3 * H, hi[2] + .3 * H
    return Garment("dress", CLOTH, outer, clips, .028 * H, lo, hi)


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
            out.append(dress(J, T, arms, legs, fem, child, fat))
    return out
