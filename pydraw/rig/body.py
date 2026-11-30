"""The human body's FORM once posed (wave 16, form lane). Rules from docs/research16/figures.md, cited by number.

  canon(age, fem, px, build)  proportion tables by age / sex / build (rules 1-5, 23): heads tall, landmark heights,
                              half widths in head heights, per-region girth.
  bean(B, look, ...)          the torso as ribcage egg + pelvis egg melted by a smooth union (rules 6, 9): one SDF mass
                              (rig.core.sdfprim). Tilt pinches one side (a crease) and stretches the other (a straight run);
                              a belly sphere and glutes join it by build.
  arm / leg                   limbs as wedged, interlocking masses on BOWED bones (rules 6, 7) with STRAIGHT AGAINST CURVE
                              contours (rule 15): a slim straight core plus belly masses on one side only, staggered along the
                              length (biceps front / triceps back, quad high-front / calf high-back, the shin front straight);
                              at a bent joint the squash side bulges more, the stretch side stays a straight line with a bony
                              corner (knee cap, elbow point).
  foot                        feet as wedges (rule 20): a heel block, a straight instep sloping to the toes, a flat sole.

Knobs (PYDRAW_EXP name=0 turns one off): form16 (all of it), fprop (the wave-16 tables), fbean, fsvc (straight against
curve), fbow (bowed bones), ffoot (wedge feet). Rules only: no learned models, no image files."""
import math
import numpy as np
from .core import V, unit, ell, sdfprim
from .core import tube as _tube


def tube(*a, **kw):
    """a tube lit by its analytic normal (core Prim.sm) - no swept-sphere rings on the long limb masses"""
    p = _tube(*a, **kw)
    p.sm = knob("ftubenorm", "1")
    return p
from . import knob, knobf


def on():
    return knob("form16", "1")


# ------------------------------------------------------------------------------------------------ canon (rules 1-5, 23)
# heads tall + hip-joint height (fraction of standing height) by age. Rule 1: a normal adult is 7.5 H (Loomis); rule 4:
# age 1 is 4.5 H, age 8 6.25 H (body midpoint just above the hips), age 12 7 H (midpoint at the crotch), and Loomis draws
# under-10s "a little shorter and chubbier" -> the "child" row (our child words cover ~5-9) sits at 6.0 H; rule 5: the
# elderly shrink ~0.3-0.5 H (my estimate, research's).
HEADS = {"toddler": 4.5, "child": 6.0, "teen": 7.0, "adult": 7.5, "old": 7.1}
HEADS_F = {"adult": 7.4, "old": 7.0}
LEG = {"toddler": .405, "child": .47, "teen": .505, "adult": .52, "old": .505}
# half widths in head heights. Rule 2 (male): overall width 2 1/3 H (shoulder joints + deltoids), waist a little over
# 1 H, hips 1.5 H. Rule 3 (female): widest 2 H at the hips, waist 1 H, thighs wider than the armpits, the pelvis larger
# (hip joints wider -> the femur more oblique). Rule 4 (Loomis): keep children up to 6-8 "quite chubby".
WID = {
    "m": dict(sh=.78, rib=.70, ribd=.52, waist=.55, pel=.70, hipj=.37, ua=.23, fa=.19, th=.37, cf=.225, neck=.25, wr=.13, an=.12),
    "f": dict(sh=.66, rib=.60, ribd=.45, waist=.48, pel=.80, hipj=.42, ua=.19, fa=.155, th=.38, cf=.215, neck=.205, wr=.105, an=.11),
    "child": dict(sh=.60, rib=.57, ribd=.49, waist=.56, pel=.60, hipj=.30, ua=.19, fa=.16, th=.30, cf=.205, neck=.19, wr=.115,
                  an=.12),
    "toddler": dict(sh=.47, rib=.54, ribd=.54, waist=.6, pel=.57, hipj=.27, ua=.2, fa=.18, th=.34, cf=.25, neck=.17,
                    wr=.14, an=.145),
}
# rule 23 (Proko heavyset; Loomis plump children): per-region girth, never one global radius. The belly is a sphere
# (radius in H, 0 = none); pelvis and belly scale most, wrists / ankles least, the head down -> a mountain silhouette.
BUILD = {
    "normal": {},
    "slim": dict(rib=.92, ribd=.9, waist=.88, pel=.93, ua=.85, fa=.88, th=.86, cf=.88, neck=.92),
    "chubby": dict(rib=1.1, ribd=1.2, waist=1.32, pel=1.15, ua=1.22, fa=1.12, th=1.25, cf=1.12, neck=1.2, wr=1.08, belly=.5,
                   head=.97),
    "heavyset": dict(sh=1.0, rib=1.16, ribd=1.35, waist=1.6, pel=1.38, ua=1.25, fa=1.12, th=1.45, cf=1.22, neck=1.35, wr=1.0,
                     an=1.0, belly=.85, head=.93, leg=.965),
    "muscular": dict(sh=1.14, rib=1.12, ribd=1.1, waist=.98, ua=1.35, fa=1.25, th=1.2, cf=1.15, neck=1.25, mus=1.4),
}
# children's baby fat: a belly and softer muscle contours (rule 4 + 23: "babies and children are plump")
AGE_BUILD = {"toddler": dict(belly=.5, soft=.4, head=1.1), "child": dict(belly=.2, soft=.65, head=1.02)}
BUILD_WORDS = {"chubby": "chubby", "plump": "chubby", "pudgy": "chubby", "podgy": "chubby", "tubby": "chubby", "roly": "chubby",
               "fat": "heavyset", "heavyset": "heavyset", "heavy": "heavyset", "stout": "heavyset", "portly": "heavyset",
               "rotund": "heavyset", "obese": "heavyset", "overweight": "heavyset", "big-bellied": "heavyset", "potbellied": "heavyset",
               "burly": "muscular", "muscular": "muscular", "muscly": "muscular", "brawny": "muscular", "beefy": "muscular",
               "strongman": "muscular", "bodybuilder": "muscular", "stocky": "heavyset",
               "skinny": "slim", "slim": "slim", "slender": "slim", "thin": "slim", "lanky": "slim", "scrawny": "slim",
               "gaunt": "slim", "wiry": "slim"}


def build_of(words):
    for w in words:
        b = BUILD_WORDS.get(str(w).lower())
        if b:
            return b
    return "normal"


def canon(age="adult", fem=False, px=None, build="normal"):
    from . import human
    if not knob("fprop", "1"):
        C = human._canon15(age, fem, px)
        C["build"], C["girth"] = build, {}
        return C
    nh = (HEADS_F if fem else HEADS).get(age, HEADS.get(age, 7.5))
    G = dict(BUILD.get(build, {}))
    for k, v in AGE_BUILD.get(age, {}).items():
        G[k] = max(G.get(k, 0), v) if k == "belly" else G.get(k, v)
    leg = LEG.get(age, .52) * G.get("leg", 1.0)
    hh = 1.0 / nh
    C = dict(nh=nh, hh=hh, age=age, fem=fem, build=build, girth=G)
    small = age in ("child", "toddler")
    C["crown"] = 1.0
    C["chin"] = 1 - hh
    # the neck: short on toddlers (the chin nearly on the chest), longer on adults (rule 4, Loomis' children)
    C["neck_base"] = 1 - hh * {"toddler": 1.12, "child": 1.18}.get(age, 1.28)
    C["sh_y"] = C["neck_base"] - hh * (.2 if small else .26)
    C["hip_y"] = leg
    C["knee_y"] = leg * (.53 if age == "toddler" else .548)
    C["ankle_y"] = .045 * (1 if not small else 1.12)
    # rule 2: arms hanging, the wrist sits just below the crotch, fingertips at mid-thigh
    tip = leg - {"toddler": .045, "child": .095}.get(age, .14)   # a toddler's short arms end near the crotch
    arm = C["sh_y"] - tip
    C["upper"], C["fore"], C["hand"] = arm * .43, arm * .335, arm * .235
    C["thigh"] = leg - C["knee_y"]
    C["shin"] = C["knee_y"] - C["ankle_y"]
    C["foot"] = .148 if not small else (.13 if age == "child" else .12)
    key = age if small else ("f" if fem else "m")
    W = dict(WID[key])
    if age == "teen":
        W = {k: v * .94 for k, v in W.items()}
    if age == "old":
        W = dict(W, sh=W["sh"] * .95, waist=W["waist"] * 1.1, ua=W["ua"] * .9, th=W["th"] * .92, cf=W["cf"] * .92)
    for k in list(W):
        W[k] *= G.get(k, 1.0)
    bulk = human._bulk()
    if px is not None:
        # a pixel artist thickens limbs more the smaller the figure (wave 15 rule, kept)
        bulk *= 1.0 + max(0.0, min(.28, (170.0 - px) / 400.0))
    for k in ("ua", "fa", "th", "cf", "wr", "an"):
        W[k] *= bulk
    W["belly"] = G.get("belly", 0.0)
    C["W"] = {k: v * hh for k, v in W.items()}
    C["head_k"] = (1.0 if px is None else 1.0 + max(0.0, min(.3, (220.0 - px) / 300.0)) * knobf("prighead", 1.0)) * G.get("head", 1.0)
    C["soft"] = G.get("soft", 1.0) * G.get("mus", 1.0)
    return C


# ------------------------------------------------------------------------------------------------ SDF helpers
def _ell_sd(p, c, R, r, taper=0.0):
    """approximate ellipsoid SDF in frame R (columns = axes), radii r; taper widens x (and z) toward +y (an egg)"""
    q = (p - c) @ R
    if taper:
        k = 1.0 + taper * np.clip(q[:, 1] / r[1], -1, 1)
        q = np.stack([q[:, 0] / k, q[:, 1], q[:, 2] / (1 + (k - 1) * .5)], -1)
    k0 = np.sqrt(((q / r) ** 2).sum(-1))
    k1 = np.sqrt(((q / (r * r)) ** 2).sum(-1))
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)


def _smin(a, b, k):
    k = np.maximum(k, 1e-6)
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def _round_cone(p, a, b, r1, r2):
    from .sdfraster import round_cone
    return round_cone(p, a, b, r1, r2)


def _ortho(M):
    u, _, vt = np.linalg.svd(M)
    return u @ vt


# ------------------------------------------------------------------------------------------------ the bean (rules 6, 9)
def bean(B, look, top_part, top_col, bot_part, bot_col):
    """ribcage egg (chest frame) + abdomen + pelvis egg (pelvis frame) + belly sphere + glutes, one smooth union.
    Returns 1-2 sdf prims: the shirt piece above the waistline and the trouser piece below it (the same field, so the
    silhouette is one bean; the waistband is the cut)."""
    C, W, hh = B.C, B.C["W"], B.C["hh"]
    Rc, Rp = B.Rc, B.Rp
    Rm = _ortho(Rc + Rp)
    fem = C["fem"]
    rib_c = np.asarray(B.rib, float)
    rib_r = np.array([W["rib"], hh * .9, W["ribd"]])
    waist_c = (B.rib + B.root) * .5 + Rm @ V(0, -hh * .02, hh * .01)
    if C["age"] == "old":
        # rule 5: the elderly hunch as a reversed 3 - the belly pushed forward under a rounded upper back
        waist_c = waist_c + Rm @ V(0, 0, hh * .1)
    ab_r = np.array([W["waist"], hh * .72, W["ribd"] * .82])
    pel_c = B.root + Rp @ V(0, -hh * .03, -hh * .02)
    pel_r = np.array([W["pel"], hh * .55, W["ribd"] * .86])
    belly = W.get("belly", 0.0)
    bel_c = waist_c + Rm @ V(0, -hh * .22, W["ribd"] * .42)
    bel_r = np.array([max(W["waist"], belly) * .95, belly * .95, belly])
    # the shoulder girdle (fshoulder): trapezius slopes + deltoid caps melt into the rib cage, so the shoulder line flows
    # from the neck over the deltoid into the arm (Loomis' masses wedge together; no shoulder-pad balls)
    sh = []
    if knob("fshoulder", "1"):
        ua = W["ua"]
        for s in (1, -1):
            a_ = B.neck_base + Rc @ V(s * hh * .1, -hh * .03, -hh * .06)
            b_ = B.sho[s] + Rc @ V(-s * hh * .12, -hh * .02, -hh * .03)
            cap = B.sho[s] + Rc @ V(s * ua * .05, ua * .02, 0) + unit(B.elb[s] - B.sho[s]) * ua * .3
            sh.append((a_, b_, W["neck"] * .8, ua * .7, cap, ua * .92))
    gl = [(B.root + Rp @ V(s * W["pel"] * .4, -hh * .2, -W["ribd"] * .4), np.array([W["pel"] * .44, hh * .4, W["ribd"] * .42]))
          for s in (1, -1)]
    # tilt / bend of the chest against the pelvis (gesture's B.tilt if given): the side the chest top leans toward is
    # PINCHED (a crease, a tight join), the opposite side STRETCHED (a long straight run) - rule 9 + rule 15 on the torso
    yc, yp = Rc @ V(0, 1, 0), Rp @ V(0, 1, 0)
    v = yc - yp * float(yc @ yp)
    a = min(1.0, float(np.linalg.norm(v)) / math.sin(math.radians(14)))
    pd = unit(v) if a > 1e-3 else V(1, 0, 0)
    if not knob("fsvc", "1"):
        a = 0.0
    kb = hh * (.16 + .1 * min(1.0, belly / (hh * .6)))
    wz = .4 * W["waist"]
    egg = .1 if not fem else .06       # the chest egg is wider at the top (Loomis "egg-shaped")
    pel_taper = -.06 if fem else -.02  # the pelvis widens a little toward the hips
    y_m = Rm @ V(0, 1, 0)

    def fn(p, rib_c=rib_c, Rc=Rc, rib_r=rib_r, waist_c=waist_c, Rm=Rm, ab_r=ab_r, pel_c=pel_c, Rp=Rp, pel_r=pel_r,
           belly=belly, bel_c=bel_c, bel_r=bel_r, gl=gl, a=a, pd=pd, kb=kb, wz=wz, egg=egg, pel_taper=pel_taper, y_m=y_m, sh=sh):
        d_rib = _ell_sd(p, rib_c, Rc, rib_r, egg)
        d_ab = _ell_sd(p, waist_c, Rm, ab_r)
        d_pel = _ell_sd(p, pel_c, Rp, pel_r, pel_taper)
        rel = p - waist_c
        w = np.tanh((rel @ pd) / wz)
        k = kb * (1.0 - .6 * a * w)          # pinch side: a tight join; stretch side: a long straight bridge
        d = _smin(d_rib, d_ab, k)
        d = _smin(d, d_pel, k)
        for c_, r_ in gl:
            d = _smin(d, _ell_sd(p, c_, Rp, r_), kb * .35)
        if belly > 0:
            d = _smin(d, _ell_sd(p, bel_c, Rm, bel_r), kb * .6)
        for a_, b_, r1, r2, cap, rc in sh:
            ds = _round_cone(p, a_, b_, r1, r2)
            ds = _smin(ds, np.sqrt(((p - cap) ** 2).sum(-1)) - rc, rc * .5)
            d = _smin(d, ds, kb * .45)
        if a > 0:
            # the crease on the pinched side at the waist (Stanchfield: a bent / folded line is the squash)
            yl = rel @ y_m
            d = d + kb * .28 * a * np.maximum(w, 0) ** 2 * np.exp(-(yl / (kb * .7)) ** 2)
        return d
    cen = (rib_c + pel_c) * .5
    rad = float(np.linalg.norm(rib_c - pel_c)) * .5 + max(W["rib"], W["pel"], belly, hh * .9) * 1.25 + hh * .3
    for a_, b_, r1, r2, cap, rc in sh:
        rad = max(rad, float(np.linalg.norm(cap - cen)) + rc * 1.4, float(np.linalg.norm(a_ - cen)) + r1 * 1.4)
    out = []
    if bot_part is None:
        out.append(sdfprim(top_part, top_col, fn, cen, rad, tag="torso"))
        return out
    # the waistline: a plane in the pelvis frame just under the navel (rule 3: the male navel is at the waistline)
    wn = Rp @ V(0, 1, 0)
    wd = float(wn @ (B.root + Rp @ V(0, hh * .4, 0)))
    out.append(sdfprim(top_part, top_col, fn, cen, rad, tag="torso", clip=(wn, wd)))
    out.append(sdfprim(bot_part, bot_col, fn, cen, rad, tag="torso", clip=(-wn, -wd)))
    return out


# ------------------------------------------------------------------------------------------------ limbs (rules 6, 7, 15)
def _perp(v, ax):
    return v - ax * float(v @ ax)


def _frame(a, b, joint, other, fb, interior_front, ref):
    """segment a->b meeting its neighbour at `joint` (a or b; the neighbour's far end is `other`). Front = the bend's
    interior side when bent (elbow: interior_front True; knee: False -> front is away from it), else the fallback fb.
    Returns (axis, front, lateral (outward, ref[0] side), bend 0..1.2 for 0..108 deg)"""
    ax = unit(b - a)
    fbp = _perp(fb, ax)
    if np.linalg.norm(fbp) < .2:
        fbp = _perp(ref[1], ax)
    fbp = unit(fbp)
    od = unit(other - joint)
    ext = ax if joint is b else -ax
    th = math.degrees(math.acos(max(-1.0, min(1.0, float(od @ ext)))))
    inner = _perp(other - joint, ax)
    w = min(1.0, th / 25.0)
    front = fbp
    if w > 0 and np.linalg.norm(inner) > 1e-6:
        fr = unit(inner) * (1 if interior_front else -1)
        f2 = unit(fr * w + fbp * (1 - w))
        if np.linalg.norm(f2) > .1:
            front = f2
    lat = unit(np.cross(ax, front))
    if float(lat @ ref[0]) < 0:
        lat = -lat
    return ax, front, lat, min(1.2, th / 90.0)


# per segment: (front weight, lateral weight, t along the bone, protrusion p (x local radius), length fraction,
# squash sign: +1 grows on the squash side of a bend, -1 flattens on the stretch side, 0 neither, small: kept below 70 px)
# Loomis / Bridgman contours: curves are offset, never mirrored - the high point of one side sits opposite a straight
# run or a low point on the other.
BULGES = {
    "upper": [(1, .1, .56, .22, .55, 1, 1), (-1, .15, .34, .13, .5, -1, 0)],                      # biceps / triceps
    "fore": [(.45, 1, .22, .25, .5, 1, 1), (.6, -1, .32, .12, .45, 1, 0)],                          # extensors / flexors
    "thigh": [(1, .12, .38, .22, .68, -1, 1), (0, 1, .3, .1, .6, 0, 0), (.45, -1, .8, .12, .3, 0, 0),
              (0, -1, .14, .12, .38, 0, 0), (-1, 0, .62, .07, .5, 1, 0)],    # quad, outer sweep, teardrop, adductors, hamstring
    "shin": [(-1, 0, .26, .34, .55, 1, 1), (-.4, -1, .34, .15, .42, 1, 0), (-.4, 1, .24, .1, .4, 0, 0)],   # calf, inner, outer
}
# bone bows as fractions of the length (front, lateral): rule 7, 3-6% with the sign alternating down the limb
BOW = {"upper": (-.03, .02), "fore": (.0, .04), "thigh": (.045, .025), "shin": (-.03, .02)}


def _seg(prims, part, col, a, b, ra, rb, front, lat, name, bend, px, soft, tag, bias=0.0, core_k=.88, over=None):
    L = float(np.linalg.norm(b - a))
    ax = unit(b - a)
    svc = knob("fsvc", "1")
    bf, bl = BOW[name] if knob("fbow", "1") else (0, 0)
    m = (a + b) * .5 + (front * bf + lat * bl) * L
    rm = (ra + rb) * .5
    ck = core_k if svc else 1.0
    prims.append(tube(part, col, a, m, ra * ck, rm * ck, tag=tag, bias=bias))
    prims.append(tube(part, col, m, b, rm * ck, rb * ck, tag=tag, bias=bias))
    if not svc:
        return
    small = px is not None and px < 70
    # critic8 round 0: at pixel sizes a 1-sided belly is 0-1 px - amplify it so the wedge silhouette reads
    amp = 1.0 + (max(0.0, min(.8, (95.0 - px) / 60.0)) if px is not None else 0.0)
    for (fw, lw, t, pr, lf, sq, keep_small) in BULGES[name]:
        if small and not keep_small:
            continue
        k = 1.0 + (.9 * bend if sq > 0 else -.6 * bend if sq < 0 else 0.0)
        p_ = pr * k * soft * amp
        if p_ <= .01:
            continue
        d = unit(front * fw + lat * lw)
        tc = t
        c = a + (b - a) * tc + (front * bf + lat * bl) * L * 4 * tc * (1 - tc)
        r_loc = ra + (rb - ra) * tc
        q = .78
        rc = r_loc * q
        off = r_loc * ck * (1 + p_) - rc
        half = max(L * lf * .5, rc * 1.05)
        Rb = np.column_stack([unit(np.cross(ax, d)), ax, d])
        pp, cc = (over[0], over[1]) if over is not None and tc < over[2] else (part, col)
        prims.append(ell(pp, cc, c + d * off, (rc, half, rc), Rb, tag=tag, bias=bias))


def arm(B, s, prims, sleeve_part, sleeve_col, fa_part, fa_col, tag, px):
    """deltoid wedge + upper arm + forearm with straight-against-curve contours (rules 6, 7, 15)"""
    C, W = B.C, B.C["W"]
    sho, elb, wri = B.sho[s], B.elb[s], B.wri[s]
    out_s = B.Rc @ V(s, 0, 0)
    fwd = B.Rc @ V(0, 0, 1)
    ax, front, lat, bend = _frame(sho, elb, elb, wri, fwd, True, (out_s, B.Rc @ V(0, 1, 0)))
    ax2, front2, lat2, _ = _frame(elb, wri, elb, sho, front, True, (out_s, B.Rc @ V(0, 1, 0)))
    soft = C.get("soft", 1.0)
    ua, fa = W["ua"], W["fa"]
    wr = W.get("wr", fa * .66)
    # the deltoid: a wedge from the shoulder cap into the outer upper arm (Loomis: masses wedge, never ball joints)
    cap = sho + B.Rc @ V(s * ua * .08, ua * .08, 0)
    ins = sho + ax * C["upper"] * .46 + lat * ua * .3
    prims.append(tube(sleeve_part, sleeve_col, cap, ins, ua * .98, ua * .5, tag=tag))
    if not (knob("fshoulder", "1") and knob("fbean", "1")):
        prims.append(ell(sleeve_part, sleeve_col, cap + ax * ua * .25, (ua * .95, ua * .92, ua * .92), B.Rc, tag=tag))
    _seg(prims, sleeve_part, sleeve_col, sho, elb, ua * 1.0, ua * .76, front, lat, "upper", bend, px, soft, tag)
    # the elbow point on the stretch side (an angle, not a round joint)
    if bend > .25 and knob("fsvc", "1"):
        prims.append(ell(fa_part, fa_col, elb - front * ua * .32, (ua * .5, ua * .55, ua * .5), None, tag=tag))
    _seg(prims, fa_part, fa_col, elb, wri, ua * .8, wr, front2, lat2, "fore", bend, px, soft, tag)
    crease(prims, elb, unit(unit(sho - elb) + unit(wri - elb)), lat, ax, ua * .82, fa_col, bend, px, tag)


def leg(B, s, prims, th_part, th_col, sh_part, sh_col, tag, px, shorts_col=None):
    """thigh + knee + shin, the calf wedged up into the back of the knee (Loomis: "calf wedges into the thigh")"""
    C, W = B.C, B.C["W"]
    hip, knee, ank = B.hip[s], B.knee[s], B.ankle[s]
    out_s = B.Rp @ V(s, 0, 0)
    fwd = B.Rp @ V(0, 0, 1)
    ax, front, lat, bend = _frame(hip, knee, knee, ank, fwd, False, (out_s, B.Rp @ V(0, 1, 0)))
    fwd_foot = unit(V(fwd[0], 0, fwd[2])) if abs(fwd[1]) < .95 else fwd
    ax2, front2, lat2, _ = _frame(knee, ank, knee, hip, front, False, (out_s, B.Rp @ V(0, 1, 0)))
    soft = C.get("soft", 1.0)
    th, cf = W["th"], W["cf"]
    an = W.get("an", cf * .6)
    _seg(prims, th_part, th_col, hip, knee, th * 1.06, th * .66, front, lat, "thigh", bend, px, soft, tag,
         over=None if shorts_col is None else ("bottom", shorts_col, .55))
    if shorts_col is not None:
        mk = hip + (knee - hip) * .55
        prims.append(tube("bottom", shorts_col, hip, mk, th * 1.1, th * .98, tag=tag, bias=.002))
    if bend > .2 and knob("fsvc", "1"):
        # the knee cap on the stretch side: two straight runs meet at a corner
        prims.append(ell(sh_part, sh_col, knee + front * th * .38, (th * .42, th * .46, th * .36), None, tag=tag))
    _seg(prims, sh_part, sh_col, knee, ank, th * .64, an, front2, lat2, "shin", bend, px, soft, tag)
    crease(prims, knee, unit(unit(hip - knee) + unit(ank - knee)), lat, ax, th * .66, th_col, bend, px, tag)
    # the hip fold: a flexed thigh creases the cloth where it meets the pelvis (sitting, kneeling, running)
    fl = float(-(B.Rp @ V(0, 1, 0)) @ ax)          # 1 = the thigh hangs, 0 = level forward
    if fl < .55:
        crease(prims, hip + ax * th * .2, unit(front + B.Rp @ V(0, 1, 0)), lat, ax, th * 1.0, th_col, 1.0 - fl, px, tag, n=1)


def crease(prims, joint, inner, lat, ax, r, col, bend, px, tag, n=2):
    """rule 15: the squash side of a bend is creased - short dark fold arcs across the limb on the inside of the joint
    (cloth bunches there; the stretch side stays a clean straight run). Hero sizes only (>= 60 px), knob fcrease (OFF: round 2 sheets read as stitches)."""
    if bend < .3 or (px is not None and px < 60) or not knob("fcrease", "0"):
        return
    dark = tuple(c * .55 for c in col)
    for i in range(n):
        o = (i - (n - 1) * .5) * r * .45
        c = joint + inner * r * 1.0 + ax * o
        w = unit(lat * (1 if i % 2 == 0 else .92) + ax * (.18 if i % 2 == 0 else -.14))
        R = np.column_stack([w, unit(np.cross(inner, w)), inner])
        prims.append(ell("mark", dark, c, (r * (.6 - .1 * i), r * .08, r * .16), R, tag=tag, bias=.03))


# ------------------------------------------------------------------------------------------------ feet (rule 20)
def foot(B, s, col):
    """a foot as a wedge: heel block under the ankle, a straight instep sloping down to the toes, a flat sole"""
    from . import human
    C, W = B.C, B.C["W"]
    ank = B.ankle[s]
    fl = C["foot"]
    base = human._foot15(B, s, col)
    if not knob("ffoot", "1"):
        return base
    # reuse the wave-15 foot direction (mode: flat / heel / toe / hang ...) from its heel -> ball tube
    heel, ball = base[0].a, base[0].b
    fwd = unit(ball - heel)
    r0 = W["cf"] * .6
    an = W.get("an", W["cf"] * .6)
    up = unit(np.cross(np.cross(fwd, V(0, 1, 0)), fwd)) if abs(fwd[1]) < .95 else B.Rp @ V(0, 0, 1)
    if float(up[1]) < 0:
        up = -up
    tag = "leg%d" % s
    toe = ball + fwd * fl * .18
    pr = [tube("shoes", col, heel, ball, r0 * 1.0, r0 * .55, tag=tag),                      # sole: heel round -> thin toe
          tube("shoes", col, ank + up * r0 * .1, ball + up * r0 * .15, an * 1.05, r0 * .62, tag=tag),   # instep: straight
          tube("shoes", col, ball, toe, r0 * .62, r0 * .48, tag=tag)]
    return pr
