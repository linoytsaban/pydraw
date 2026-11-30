"""The human rig (wave 15, people lane): proportion canon -> 3D skeleton -> pose (verb library + IK contacts) -> masses.

Model frame: standing height 1, ground y = 0, the body faces +z, +x is the body's LEFT side. A pose never knows the
camera; the camera (rig.core.Camera) turns the posed body toward screen side f, so overlap and foreshortening follow.

Canon (artists' landmark ratios, Loomis / Bridgman): heads-tall by age and sex - adult man 7.6, woman 7.4, teen 7.0,
child 5.4, elder 7.2 with a forward stoop; the crotch near half the height, the hip joint ~.52, knee ~.285, ankle ~.045,
shoulder joints ~1.33 heads below the crown; elbow at the waist, wrist at the crotch, fingertips at mid-thigh.
Widths in head-heights: shoulders (joint to joint) man 1.64 / woman 1.4, hips man 1.25 / woman 1.45, waist narrower
on women; children are stubby (bigger head, short legs, little waist). Masses: Loomis head (cranium ball + jaw + nose
+ ears), neck cylinder, rib-cage egg, abdomen, pelvis block, deltoid balls, tapered limb volumes with knee / elbow /
calf / forearm swell, foot wedges, hands = palm block + finger group (+ fingers and thumb when big).
"""
import math
import numpy as np
from .core import V, unit, euler, ik2, ell, tube, cone, rx, ry, rz
from . import knob

# ------------------------------------------------------------------------------------------------ canon
AGES = ("adult", "teen", "child", "old", "toddler")


def _knobf(n, d):
    from . import knobf
    return knobf(n, d)


def _folds(n=8):
    from . import knobf
    return n * (1 if knobf("prigfolds", 1.0) else 0)


def _bulk():
    from . import knobf
    return knobf("prigbulk", 1.12)


def canon(age="adult", fem=False, px=None, build="normal"):
    from . import body
    if body.on():
        return body.canon(age, fem, px, build)    # wave 16 form: proportion / build tables (figures.md 1-5, 23)
    return _canon15(age, fem, px)


def _canon15(age="adult", fem=False, px=None):
    nh = {"adult": 7.4 if fem else 7.6, "teen": 7.0, "child": 5.5, "toddler": 4.4, "old": 7.1 if fem else 7.2}.get(age, 7.5)
    hh = 1.0 / nh
    leg = {"adult": .52, "teen": .515, "child": .465, "toddler": .43, "old": .505}.get(age, .52)
    C = dict(nh=nh, hh=hh, age=age, fem=fem)
    C["crown"] = 1.0
    C["chin"] = 1 - hh
    C["neck_base"] = 1 - hh * (1.28 if age not in ("child", "toddler") else 1.17)
    C["sh_y"] = C["neck_base"] - hh * .26   # the shoulder points sit below the root of the neck (the trapezius slope)
    C["hip_y"] = leg
    C["knee_y"] = leg * .548
    C["ankle_y"] = .045 * (1 if age not in ("child", "toddler") else 1.1)
    tip = leg - (.14 if age not in ("child", "toddler") else .11)   # fingertips at mid-thigh
    arm = C["sh_y"] - tip
    C["upper"], C["fore"], C["hand"] = arm * .43, arm * .335, arm * .235
    C["thigh"] = leg - C["knee_y"]
    C["shin"] = C["knee_y"] - C["ankle_y"]
    C["foot"] = .148 if age not in ("child", "toddler") else .13
    # half widths in head-heights (by sex / age)
    if age in ("child", "toddler"):
        W = dict(sh=.58, rib=.55, ribd=.46, waist=.54, pel=.58, hipj=.3, ua=.18, fa=.15, th=.29, cf=.19, neck=.2)
    elif fem:
        W = dict(sh=.64, rib=.58, ribd=.44, waist=.46, pel=.7, hipj=.38, ua=.195, fa=.16, th=.35, cf=.21, neck=.21)
    else:
        W = dict(sh=.76, rib=.68, ribd=.5, waist=.56, pel=.62, hipj=.36, ua=.225, fa=.19, th=.36, cf=.22, neck=.25)
    if age == "teen":
        W = {k: v * .95 for k, v in W.items()}
    if age == "old":
        W = dict(W, sh=W["sh"] * .95, waist=W["waist"] * 1.12, ua=W["ua"] * .92, th=W["th"] * .94)
    bulk = _bulk()
    if px is not None:
        # a pixel artist thickens limbs more the smaller the figure: 1.12 at 200 px tall, ~1.4 at 60 px (critic7: skeletons)
        bulk *= 1.0 + max(0.0, min(.28, (170.0 - px) / 400.0))
    for k in ("ua", "fa", "th", "cf"):
        W[k] *= bulk                     # a pixel artist thickens limbs a little so they read at 40-120 px (knob prigbulk)
    C["W"] = {k: v * hh for k, v in W.items()}
    # pixel canon: an illustrator enlarges the head of a small figure so its face reads - x1.3 at ~60 px tall, x1.2 at
    # 130 px, x1 above ~220 px (the body keeps the canon; knob prighead scales the rule)
    C["head_k"] = 1.0 if px is None else 1.0 + max(0.0, min(.3, (220.0 - px) / 300.0)) * _knobf("prighead", 1.0)
    return C


# ------------------------------------------------------------------------------------------------ pose library
# Each verb = a body attitude (pelvis / spine / neck rotations, a line of action), arm + leg specs, contacts and the
# view that reads it best. Limb specs (side-relative: x = OUTWARD from the midline, y up, z forward):
#   ("dir", (out, up, fwd), reach, pole)  hand / foot goes along a direction from the shoulder / hip (chest / pelvis
#                                          frame), reach = fraction of the limb's length, IK bends toward pole
#   ("at", (out, up, fwd), pole)          the end goes to a point in the chest frame (relative to the neck base,
#                                          model units): both hands on a book, on reins, on a box
#   ("ground", (out, fwd), lift, pole)     a foot planted on the ground (contact), offset from under the hip joint
#   ("world", key)                         a point the layout gives (handlebar, a partner's hand) - see solve()
# near / far = the limb toward / away from the camera.
BACK, FWD = (0, 0, -1), (0, 0, 1)
P_ELB = (.1, 0, -1)     # elbows bend backward and a little out
P_KNEE = (0, 0, 1)

POSES = {
    "stand": dict(view=26, pelvis=(0, 0, 5), spine=(-2, 0, -8), neck=(2, 0, 4), shift=.02,
                  near_arm=("dir", (.07, -1, .05), .97, P_ELB), far_arm=("dir", (.06, -1, .06), .97, P_ELB),
                  near_leg=("ground", (.035, .07), .012, P_KNEE), far_leg=("ground", (.0, -.01), 0, P_KNEE),
                  weight="far", hands=("relax", "relax")),
    "walk": dict(view=62, pelvis=(3, 6, 0), spine=(3, -10, 0), neck=(-3, 4, 0), bob=-.012,
                 near_arm=("dir", (.08, -1, -.42), .96, P_ELB), far_arm=("dir", (.06, -1, .42), .9, P_ELB),
                 near_leg=("ground", (.01, .14), 0, P_KNEE, "heel"), far_leg=("ground", (.0, -.13), .035, P_KNEE, "toe"),
                 hands=("relax", "relax")),
    "run": dict(view=68, pelvis=(14, 10, 0), spine=(8, -16, 0), neck=(-14, 6, 0), lift=.03,
                near_arm=("fk", -55, 12, 95), far_arm=("fk", 55, 8, 85),
                near_leg=("fk", 62, 4, 85), far_leg=("fk", -30, 4, 95),
                hands=("fist", "fist")),
    "sit": dict(view=34, pelvis=(-6, 0, 0), spine=(8, 0, 0), neck=(4, 0, 0), seat=True,
                near_arm=("at", (.07, -.27, .14), P_ELB), far_arm=("at", (.06, -.27, .15), P_ELB),
                near_leg=("fk", 88, 4, 88), far_leg=("fk", 86, 3, 90), feet="ground",
                hands=("relax", "relax")),
    "sit_ground": dict(view=40, pelvis=(-18, 0, 0), spine=(16, 0, 0), neck=(4, 0, 0), ground_seat=True,
                       near_arm=("at", (.1, -.24, .2), P_ELB), far_arm=("at", (.09, -.25, .2), P_ELB),
                       near_leg=("ground", (.04, .27), 0, (0, 1, .5)), far_leg=("ground", (.02, .23), 0, (0, 1, .5)),
                       hands=("relax", "relax")),
    "cross_legged": dict(view=24, pelvis=(-8, 0, 0), spine=(6, 0, 0), neck=(3, 0, 0), ground_seat=True,
                         near_arm=("at", (.16, -.33, .12), P_ELB), far_arm=("at", (.16, -.33, .12), P_ELB),
                         near_leg=("fk", 80, 55, 150, "fold"), far_leg=("fk", 80, 50, 150, "fold"),
                         hands=("relax", "relax")),
    "kneel": dict(view=50, pelvis=(0, 0, 0), spine=(6, 0, 0), neck=(8, 0, 0), kneel=True,
                  near_arm=("at", (.1, -.3, .2), P_ELB), far_arm=("dir", (.12, -1, .05), .95, P_ELB),
                  near_leg=("ground", (.02, .25), 0, P_KNEE), far_leg=("knee_down",),
                  hands=("relax", "relax")),
    # lying = supine, seen from the side (the sagittal plane faces the camera, so a raised knee or a folded arm reads)
    "lie": dict(view=0, pitch=26, lie="back", pelvis=(0, 0, 0), spine=(0, 0, 0), neck=(-4, 0, 0),
                near_arm=("at", (.07, .1, -.05), (1, .6, 0)), far_arm=("at", (.07, .1, -.05), (1, .6, 0)),
                near_leg=("fk", 58, 2, 112), far_leg=("dir", (.03, -1, .02), .99, P_KNEE),
                hands=("relax", "relax")),
    "sleep": dict(view=0, pitch=24, lie="back", pelvis=(0, 0, 0), spine=(0, 0, 0), neck=(-2, 0, 0),
                  near_arm=("at", (.09, -.3, .1), (1, 0, 0)), far_arm=("at", (.09, -.27, .09), (1, 0, 0)),
                  near_leg=("fk", 34, 2, 62), far_leg=("dir", (.04, -1, .02), .99, P_KNEE),
                  hands=("relax", "relax")),
    "curl": dict(view=0, pitch=22, lie="side", pelvis=(0, 0, 0), spine=(18, 0, 0), neck=(18, 0, 0),
                 near_arm=("dir", (-.1, -.25, 1), .75, (0, -1, 0)), far_arm=("dir", (.3, .2, 1), .7, (0, -1, 0)),
                 near_leg=("fk", 62, 0, 85), far_leg=("fk", 48, 0, 70),
                 hands=("relax", "relax")),
    "jump": dict(view=40, pelvis=(-6, 0, 0), spine=(4, 0, 0), neck=(-8, 0, 0), air=.12,
                 near_arm=("dir", (.5, 1, .1), .97, (0, 0, -1)), far_arm=("dir", (.5, 1, .1), .97, (0, 0, -1)),
                 near_leg=("fk", 40, 6, 85), far_leg=("fk", 25, 6, 95),
                 hands=("open", "open")),
}

# arm overrides by action (the near / far hand), applied over the body pose
ARMS = {
    "wave": dict(near_arm=("fk", 15, 110, 70, "up"), hands=("open", None), neck=(-4, 0, 0)),
    "point": dict(view=60, near_arm=("dir", (.15, .1, 1), .99, P_ELB), hands=("point", None)),
    "reach_up": dict(near_arm=("dir", (.12, 1, .22), 1.0, BACK), far_arm=("dir", (.25, -.5, .2), .9, P_ELB),
                     hands=("open", None), neck=(-22, 0, 0), tiptoe=True),
    "cheer": dict(near_arm=("dir", (.55, 1, .1), .98, BACK), far_arm=("dir", (.55, 1, .1), .98, BACK), hands=("fist", "fist"),
                  neck=(-8, 0, 0)),
    "hold_up": dict(near_arm=("at", (.17, -.05, .24), P_ELB), hands=("grip", None)),            # umbrella / kite / flag
    "hold": dict(near_arm=("at", (.16, -.3, .28), P_ELB), hands=("grip", None)),              # a small thing at chest
    "hands": dict(near_arm=("at", (.07, -.26, .23), P_ELB), far_arm=("at", (.07, -.26, .23), P_ELB),
                  hands=("grip", "grip"), neck=(18, 0, 0)),                                      # a book in both hands
    "carry": dict(near_arm=("at", (.17, -.38, .2), P_ELB), far_arm=("at", (.17, -.38, .2), P_ELB),
                  hands=("open", "open")),                                                       # a box against the belly
    "knit": dict(near_arm=("at", (.05, -.33, .2), P_ELB), far_arm=("at", (.05, -.33, .2), P_ELB),
                 hands=("grip", "grip"), neck=(22, 0, 0)),
    "rod": dict(view=60, near_arm=("at", (.07, -.3, .22), P_ELB), far_arm=("at", (.06, -.22, .27), P_ELB), hands=("grip", "grip"),
                neck=(-2, 0, 0)),
    "feed": dict(view=60, near_arm=("dir", (.1, -.35, 1), .97, P_ELB), hands=("open", None), spine=(14, 0, 0), neck=(16, 0, 0)),
    "drink": dict(near_arm=("at", (.0, .08, .1), P_ELB), hands=("grip", None), neck=(-8, 0, 0)),
    "reins": dict(near_arm=("at", (.06, -.3, .26), P_ELB), far_arm=("at", (.06, -.3, .26), P_ELB), hands=("fist", "fist")),
    "handlebar": dict(near_arm=("at", (.1, -.12, .36), P_ELB), far_arm=("at", (.1, -.12, .36), P_ELB), hands=("fist", "fist"),
                      spine=(22, 0, 0), neck=(-18, 0, 0)),
    "dance": dict(near_arm=("dir", (.45, .9, .2), .97, BACK), far_arm=("dir", (1, .15, .05), .95, BACK),
                  hands=("open", "open")),
    "akimbo": dict(near_arm=("at", (.13, -.31, -.01), (1, 0, -.2)), far_arm=("at", (.13, -.31, -.01), (1, 0, -.2)),
                   hands=("fist", "fist")),
    "scared": dict(near_arm=("at", (.04, -.02, .2), P_ELB), far_arm=("at", (.06, -.04, .18), P_ELB), hands=("open", "open"),
                   spine=(-6, 0, 0), neck=(-6, 0, 0)),
    "surprised": dict(near_arm=("dir", (.8, .9, .1), .8, (1, -.5, 0)), far_arm=("dir", (.8, .9, .1), .8, (1, -.5, 0)),
                      hands=("open", "open")),
    "sad": dict(spine=(12, 0, 0), neck=(22, 0, 0), near_arm=("dir", (.05, -1, .1), .98, P_ELB),
                far_arm=("dir", (.05, -1, .1), .98, P_ELB)),
    "pockets": dict(near_arm=("at", (.15, -.42, .03), (1, 0, -.6)), far_arm=("at", (.15, -.42, .03), (1, 0, -.6)),
                    hands=("hidden", "hidden")),
    "hip": dict(near_arm=("at", (.13, -.31, -.01), (1, 0, -.2)), hands=("fist", None)),
    "garden": dict(near_arm=("dir", (.08, -.75, .65), .97, P_ELB), far_arm=("dir", (.12, -.8, .55), .95, P_ELB),
                   hands=("grip", "open"), spine=(24, 0, 0), neck=(14, 0, 0)),
    "pray": dict(near_arm=("at", (.02, -.17, .14), (1, -.4, -.4)), far_arm=("at", (.02, -.17, .14), (1, -.4, -.4)),
                 hands=("open", "open"), neck=(14, 0, 0)),
    "throw": dict(view=60, near_arm=("dir", (.75, .5, -.45), .92, (0, 1, 0)), far_arm=("dir", (.3, .1, 1), .9, P_ELB),
                  hands=("grip", "open"), spine=(-6, -14, 0)),
    "chop": dict(view=62, near_arm=("at", (.12, .1, -.13), (1, .3, .4)), far_arm=("at", (.0, .08, -.12), (1, .3, .4)),
                 hands=("grip", "grip"), spine=(-8, -10, 0), neck=(6, 0, 0)),
    "leash": dict(near_arm=("dir", (.25, -.8, .55), .96, P_ELB), hands=("fist", None)),
    "push": dict(view=55, near_arm=("at", (.13, -.32, .36), P_ELB), far_arm=("at", (.13, -.32, .36), P_ELB),
                 hands=("grip", "grip"), spine=(12, 0, 0)),
    "hug": dict(near_arm=("at", (.12, -.18, .3), P_ELB), far_arm=("at", (.12, -.2, .28), P_ELB), hands=("open", "open"),
                spine=(8, 0, 0), neck=(6, 0, 0)),
    "staff": dict(near_arm=("at", (.13, -.24, .2), P_ELB), hands=("grip", None)),
    "cane": dict(near_arm=("dir", (.18, -1, .35), .93, P_ELB), hands=("grip", None)),
    "prop_up": dict(near_arm=("at", (.2, -.22, .22), P_ELB), hands=("grip", None)),             # sword / sceptre / torch
    "violin": dict(view=48, near_arm=("at", (.07, -.03, .4), P_ELB), far_arm=("at", (.03, -.15, .22), (1, .2, -.3)),
                   hands=("grip", "grip"), neck=(14, 0, 0)),                                       # fiddle under the chin
    "shoulders": dict(view=34, near_arm=("at", (.11, -.06, .1), P_ELB), far_arm=("at", (.11, -.06, .1), P_ELB),
                      hands=("grip", "grip")),                                                    # a child on the shoulders
    "potter": dict(view=58, near_arm=("at", (.08, -.42, .36), P_ELB), far_arm=("at", (.06, -.42, .36), P_ELB),
                   hands=("grip", "grip"), neck=(4, 0, 0)),                                      # both hands on the clay
    "work_at": dict(view=56, near_arm=("at", (.1, -.3, .36), P_ELB), far_arm=("at", (.12, -.38, .2), P_ELB),
                    hands=("grip", "open"), neck=(10, 0, 0)),                                    # at a grill / easel
    "carry_hip": dict(view=30, near_arm=("at", (.27, -.47, .07), (1, 0, -.3)), hands=("grip", None)),  # a basket on the hip
    "carry_side": dict(near_arm=("dir", (.12, -1, 0), 1.0, P_ELB), hands=("grip", None)),         # a pail / bag at the side
}


LEAD_ACTS = {"leash", "wave", "point", "reach_up", "hold_up", "hold", "feed", "drink", "hip", "staff", "cane", "prop_up", "throw",
             "violin", "carry_hip"}


# ------------------------------------------------------------------------------------------------ skeleton + pose
class Body:
    """joint positions (model space) + frames after posing"""
    pass


def _side_vec(v, s):
    return V(v[0] * s, v[1], v[2])


def _fk_limb(root, Rf, s, flex, abd, bend, l1, l2, leg=False, bend_dir=None):
    """FK: flex (deg, forward +) and abduction (out +) of the upper bone from hanging, then the middle joint bends by
    `bend` deg - an elbow forward / up, a knee backward."""
    d = Rf @ (rx(-math.radians(flex)) @ rz(math.radians(abd) * s) @ V(0, -1, 0))
    mid = root + d * l1
    if bend_dir is not None:
        ref = Rf @ _side_vec(bend_dir, s)
    else:
        ref = Rf @ (V(0, 0, -1) if leg else V(0, 0, 1))
    w = ref - d * float(np.dot(ref, d))
    if np.linalg.norm(w) < 1e-6:
        w = Rf @ V(0, 1, 0) - d * float(np.dot(Rf @ V(0, 1, 0), d))
    w = unit(w)
    b = math.radians(bend)
    d2 = d * math.cos(b) + w * math.sin(b)
    return mid, mid + d2 * l2


def solve(C, name, act=None, f=1, opts=None):
    """pose the canon: returns Body with joints (model space) + frames + the per-pose view/pitch"""
    opts = opts or {}
    P = dict(POSES.get(name, POSES["stand"]))
    if act and act in ARMS:
        P.update({k: v for k, v in ARMS[act].items() if k not in ("spine", "neck")})
        for k in ("spine", "neck"):
            if k in ARMS[act]:
                a, b = P.get(k, (0, 0, 0)), ARMS[act][k]
                P[k] = (a[0] + b[0], a[1] + b[1], a[2] + b[2]) if k == "spine" else b
    from . import pose as _g
    GZ = _g.plan(P, name, act, C) if _g.on() else None    # wave 16 gesture: line of action, contrapposto, counters, extremes
    P.update(opts.get("over", {}))
    hh, W = C["hh"], C["W"]
    near_s = -f            # the body side toward the camera (see Camera: facing right shows the right side)
    B = Body()
    B.C, B.P, B.name, B.near_s = C, P, name, near_s
    # the LEAD arm: a one-handed action (hold up, point, wave, feed, a cane...) uses the arm on the facing side - the far
    # arm in 3D - so it reaches out in front of the figure instead of crossing the chest and the face (critic7 19:49);
    # whole-body poses keep near / far
    B.lead_s = f if (act in LEAD_ACTS and not opts.get("near_lead")) else near_s
    # ---- pelvis
    root = V(0, C["hip_y"] + hh * .08, 0)          # pelvis centre (between the hip joints, a little higher)
    weight = P.get("weight")
    pel = P.get("pelvis", (0, 0, 0))
    roll = pel[2]
    if weight == "far":
        roll = roll * near_s        # the weight (far) hip rides up: the pelvis tips down toward the free (near) side
        root = root + V(-near_s * P.get("shift", 0), 0, 0)   # the pelvis slides over the weight foot
    sp = P.get("spine", (0, 0, 0))
    sroll = sp[2] * (near_s if weight == "far" else 1)   # the shoulders counter-tilt (down toward the weight leg)
    nk = P.get("neck", (0, 0, 0))
    if GZ is not None:
        roll, sroll, nk, root = _g.frame_rolls(GZ, P, roll, sroll, nk, root, near_s, B.lead_s, hh)
    Rp = euler(pel[0], pel[1], roll)
    old = C["age"] == "old"
    Rc = Rp @ euler(sp[0] + (14 if old else 0), sp[1], sroll)
    # the head turns toward the viewer (critic7 19:49: profile / back-of-head figures lost their faces): an illustrator
    # keeps a 3/4 face unless the verb needs the head elsewhere - the more the body is turned, the more the head comes back
    look_ = P.get("look", min(30.0, max(12.0 if not P.get("lie") else 0.0, (P.get("view", 32) - 18) * .55)))
    Rh = Rc @ euler(nk[0] + (-10 if old else 0), nk[1] + near_s * look_, nk[2])
    if P.get("bob"):
        root = root + V(0, P["bob"], 0)
    if P.get("lift"):
        root = root + V(0, P["lift"], 0)
    if P.get("air"):
        root = root + V(0, P["air"], 0)
    # seats
    if P.get("seat"):
        root = V(0, opts.get("seat_y", C["knee_y"] + .02) + hh * .32, -.02)
    if P.get("ground_seat"):
        root = V(0, hh * .45, 0)
    if P.get("kneel"):
        root = V(0, C["knee_y"] + hh * .08, -.02)
    if opts.get("astride"):
        root = V(0, opts.get("seat_y", .3) + hh * .32, 0)
    B.Rp, B.Rc, B.Rh = Rp, Rc, Rh
    # ---- spine joints (rest offsets rotated by the pelvis / chest frames)
    lumbar = root + Rp @ V(0, hh * .55, -hh * .05)
    neck_base = lumbar + Rc @ V(0, C["neck_base"] - (C["hip_y"] + hh * .63), -hh * .02)
    B.root, B.lumbar, B.neck_base = root, lumbar, neck_base
    B.rib = neck_base + Rc @ V(0, -hh * .92, hh * .04)
    B.belly = lumbar + Rc @ V(0, hh * .02, hh * .04)
    head_pivot = neck_base + Rc @ V(0, hh * .27, hh * .06)
    hk = hh * C.get("head_k", 1.0)
    B.head_c = head_pivot + Rh @ V(0, hk * .45 * .92, hk * .08)   # Loomis ball centre
    B.head_pivot = head_pivot
    # ---- arms
    B.sho, B.elb, B.wri, B.hand_dir, B.hand_kind = {}, {}, {}, {}, {}
    hands = P.get("hands", ("relax", "relax"))
    for s in (1, -1):
        near = s == near_s
        sho = neck_base + Rc @ V(s * W["sh"], -C["neck_base"] + C["sh_y"], -hh * .05)
        lead = (s == B.lead_s)
        spec = P["near_arm" if lead else "far_arm"]
        l1, l2 = C["upper"], C["fore"]
        if spec[0] == "dir":
            sv = spec[1]
            if opts.get("arm_out") and sv[1] < -.7:
                sv = (sv[0] + opts["arm_out"], sv[1], sv[2])
            d = unit(Rc @ _side_vec(sv, s))
            tgt = sho + d * (l1 + l2) * spec[2]
            elb, wri = ik2(sho, tgt, l1, l2, Rc @ _side_vec(spec[3], s))
        elif spec[0] == "at":
            tgt = neck_base + Rc @ _side_vec(spec[1], s)
            elb, wri = ik2(sho, tgt, l1, l2, Rc @ _side_vec(spec[2], s))
        elif spec[0] == "world":
            tgt = opts.get(spec[1] + ("_near" if near else "_far"))
            if tgt is None:
                tgt = sho + Rc @ V(s * .03, -(l1 + l2) * .95, .05)
            elb, wri = ik2(sho, tgt, l1, l2, Rc @ _side_vec(P_ELB, s))
        else:   # fk
            bd = (0, 1, 0) if len(spec) > 4 and spec[4] == "up" else None
            elb, wri = _fk_limb(sho, Rc, s, spec[1], spec[2], spec[3], l1, l2, bend_dir=bd)
        tgt_key = "hand_near" if lead else "hand_far"
        if opts.get(tgt_key) is not None:
            elb, wri = ik2(sho, opts[tgt_key], l1, l2, Rc @ _side_vec(P_ELB, s))
        B.sho[s], B.elb[s], B.wri[s] = sho, elb, wri
        B.hand_dir[s] = unit(wri - elb)
        hk = hands[0] if lead else hands[1]
        B.hand_kind[s] = hk or "relax"
    # ---- legs
    B.hip, B.knee, B.ankle, B.foot_mode = {}, {}, {}, {}
    l1, l2 = C["thigh"], C["shin"]
    planted = []
    for s in (1, -1):
        near = s == near_s
        hip = root + Rp @ V(s * W["hipj"], -hh * .08, 0)
        spec = P["near_leg" if near else "far_leg"]
        mode = "flat"
        if spec[0] == "ground":
            fwd = Rp @ V(0, 0, 1)
            fwd = unit(V(fwd[0], 0, fwd[2]))
            side = unit(V(-fwd[2], 0, fwd[0])) * 0 + Rp @ V(s, 0, 0)
            side = unit(V(side[0], 0, side[2]))
            lift_ = spec[2]
            ff = 0.0
            if GZ is not None:
                ff, lift_ = _g.foot_fit(GZ, P, near, lift_)
            tgt = V(hip[0], 0, hip[2]) + side * spec[1][0] + fwd * (spec[1][1] + ff) + V(0, C["ankle_y"] + lift_, 0)
            mode = spec[4] if len(spec) > 4 else ("heel_up" if lift_ > .005 else "flat")
            planted.append((s, tgt))
            knee, ank = ik2(hip, tgt, l1, l2, Rp @ V(*spec[3]) if spec[3] != P_KNEE else fwd)
        elif spec[0] == "dir":
            d = unit(Rp @ _side_vec(spec[1], s))
            knee, ank = ik2(hip, hip + d * (l1 + l2) * spec[2], l1, l2, Rp @ _side_vec(spec[3], s))
        elif spec[0] == "knee_down":
            fwd = unit(V((Rp @ V(0, 0, 1))[0], 0, (Rp @ V(0, 0, 1))[2]))
            knee = V(hip[0], C["W"]["cf"] * .9, hip[2]) - fwd * .02
            d = knee - hip
            knee = hip + unit(d) * l1
            ank = knee - fwd * l2 * .96 + V(0, .02, 0)
            mode = "toe_back"
        elif spec[0] == "world":
            tgt = opts.get(spec[1] + ("_near" if near else "_far"))
            knee, ank = ik2(hip, tgt, l1, l2, Rp @ V(0, 0, 1))
        else:
            fold = len(spec) > 4 and spec[4] == "fold"
            knee, ank = _fk_limb(hip, Rp, s, spec[1], spec[2], spec[3], l1, l2, leg=True,
                                 bend_dir=(-1, 0, .2) if fold else None)
            mode = "fold" if fold else "hang"
        if P.get("feet") == "ground" and spec[0] == "fk" and not opts.get("astride"):
            # seated: the shin drops to the floor - keep the knee from FK, put the foot on the ground under it
            tgt = V(knee[0], C["ankle_y"], knee[2] + .01)
            knee, ank = ik2(hip, tgt, l1, l2, Rp @ V(0, .3, 1))
            mode = "flat"
        if opts.get("astride"):
            fwd = Rp @ V(0, 0, 1)
            knee = hip + unit(fwd * .62 + V(0, -.78, 0) + Rp @ V(s * .22, 0, 0)) * l1
            ank = knee + unit(V(0, -1, 0) - fwd * .12 + Rp @ V(s * .05, 0, 0)) * l2
            mode = "hang"
        if P.get("tiptoe"):
            mode = "heel_up"
        B.hip[s], B.knee[s], B.ankle[s], B.foot_mode[s] = hip, knee, ank, mode
    if GZ is not None:
        _g.settle(B, GZ, planted, l1, l2)     # F22 knees bent under a load, F11 the trunk over the support
    # ---- contacts: a planted foot out of reach pulls the pelvis down (walk / stride), never floats
    if planted and not P.get("air"):
        need = 0.0
        for s, tgt in planted:
            dd = float(np.linalg.norm(tgt - B.hip[s]))
            need = max(need, dd - (l1 + l2) * .985)
        if need > 1e-4:
            dlt = V(0, -need, 0)
            _shift(B, dlt)
            for s, tgt in planted:
                knee, ank = ik2(B.hip[s], tgt, l1, l2, unit(V((Rp @ V(0, 0, 1))[0], 0, (Rp @ V(0, 0, 1))[2])))
                B.knee[s], B.ankle[s] = knee, ank
    # ---- ground contact: the lowest foot rests on the ground (a run keeps one foot down; nobody floats or sinks)
    if not (P.get("air") or P.get("seat") or P.get("ground_seat") or P.get("kneel") or P.get("lie") or opts.get("astride")):
        low = min(float(B.ankle[s][1]) for s in (1, -1))
        _shift(B, V(0, C["ankle_y"] - low, 0))
    # ---- lying: turn the whole body onto the ground
    lie = P.get("lie")
    if lie:
        hs = -f   # the head toward the far screen side of the facing
        if lie == "back":
            G = np.column_stack([V(0, 0, -hs), V(-hs, 0, 0), V(0, 1, 0)])
        else:
            G = np.column_stack([V(0, hs, 0), V(-hs, 0, 0), V(0, 0, 1)])
        _transform(B, G)
        if lie == "back":
            B.near_s = -hs   # on the back the body's right / left side faces the camera
        low = min(float(p[1]) for p in _all_joints(B))
        _shift(B, V(0, -low + hh * .3, 0))
    if GZ is not None and not lie:
        _g.tip(B, GZ)                         # F12 moving figures: the top ahead of the base
    if GZ is not None:
        _g.record(B, GZ)
    B.view = P.get("view", 32)
    B.pitch = P.get("pitch", 6)
    return B


def _all_joints(B):
    js = [B.root, B.lumbar, B.neck_base, B.rib, B.belly, B.head_c, B.head_pivot]
    for d in (B.sho, B.elb, B.wri, B.hip, B.knee, B.ankle):
        js += list(d.values())
    return js


def _shift(B, d):
    for k in ("root", "lumbar", "neck_base", "rib", "belly", "head_c", "head_pivot"):
        setattr(B, k, getattr(B, k) + d)
    for dd in (B.sho, B.elb, B.wri, B.hip, B.knee, B.ankle):
        for s in dd:
            dd[s] = dd[s] + d


def _transform(B, G):
    o = B.root.copy()
    for k in ("root", "lumbar", "neck_base", "rib", "belly", "head_c", "head_pivot"):
        setattr(B, k, o + G @ (getattr(B, k) - o))
    for dd in (B.sho, B.elb, B.wri, B.hip, B.knee, B.ankle):
        for s in dd:
            dd[s] = o + G @ (dd[s] - o)
    for s in B.hand_dir:
        B.hand_dir[s] = G @ B.hand_dir[s]
    B.Rp, B.Rc, B.Rh = G @ B.Rp, G @ B.Rc, G @ B.Rh


# ------------------------------------------------------------------------------------------------ masses
def _far(c, k=.84):
    return (c[0] * k, c[1] * k, c[2] * k)


def masses(B, look):
    """hang the volumes (and the clothes over them) on the posed skeleton. look: colours + garments (see person_px)."""
    C, W, hh = B.C, B.C["W"], B.C["hh"]
    prims = []
    skin, top, bot, shoes = look["skin"], look["top"], look["bottom"], look["shoes"]
    sleeves, skirt, dress, coat = look.get("sleeves", True), look.get("skirt"), look.get("dress"), look.get("coat")
    shorts = look.get("shorts")
    fem = C["fem"]
    near_s = B.near_s
    Rc, Rp, Rh = B.Rc, B.Rp, B.Rh
    up_c = Rc @ V(0, 1, 0)
    torso_part = "coat" if coat else "top"
    torso_col = coat or top
    # ---- torso: rib-cage egg, abdomen, pelvis block (Bridgman's three masses)
    from . import body
    f16 = body.on() and knob("fbean")
    rib_r = (W["rib"], hh * .9, W["ribd"])
    if not f16:
        prims.append(ell(torso_part, torso_col, B.rib, rib_r, Rc, tag="torso"))
    # trapezius: the slope from the neck down to the shoulder points (wave 16 form, fshoulder: inside the bean's SDF)
    for s in ((1, -1) if not (f16 and knob("fshoulder")) else ()):
        prims.append(tube(torso_part, torso_col, B.neck_base + Rc @ V(s * hh * .12, -hh * .02, -hh * .08),
                          B.sho[s] + Rc @ V(-s * hh * .2, -hh * .05, -hh * .03), W["neck"] * .85, W["ua"] * .62, tag="torso"))
    if fem and C["age"] in ("adult", "teen", "old"):
        for s in (1, -1):   # the bust: two soft masses low on the rib cage, blended into it
            prims.append(ell(torso_part, torso_col, B.rib + Rc @ V(s * W["rib"] * .38, -hh * .12, W["ribd"] * .5),
                             (hh * .21, hh * .19, hh * .2), Rc, tag="torso"))
    waist_c = (B.rib + B.root) * .5 + Rc @ V(0, -hh * .02, hh * .01)
    bel_col, bel_part = (torso_col, torso_part)
    pel_col, pel_part = (bot, "bottom") if not dress else (top, "top")
    if f16:   # wave 16 form: the bean (figures.md 6, 9) - rib cage + pelvis eggs in one smooth union
        prims += body.bean(B, look, torso_part, torso_col, None if dress else pel_part, pel_col)
    else:
        prims.append(ell(bel_part, bel_col, waist_c, (W["waist"], hh * .72, W["ribd"] * .8), Rc, tag="torso"))
        prims.append(ell(pel_part, pel_col, B.root + Rp @ V(0, -hh * .02, -hh * .02), (W["pel"], hh * .5, W["ribd"] * .92), Rp, tag="torso"))
    if look.get("belt"):
        prims.append(ell("mark", look["belt"], B.root + Rp @ V(0, hh * .2, 0), (W["pel"] * 1.0, hh * .07, W["ribd"] * .95), Rp,
                         tag="torso", bias=.004))
    # ---- neck + head (Loomis: ball + jaw + nose + ears)
    hk = hh * C.get("head_k", 1.0)   # the pixel canon: a bigger head on small figures (see canon)
    neck_top = B.head_pivot + Rh @ V(0, hk * .05, -hk * .02)
    prims.append(tube("skin", skin, B.neck_base + Rc @ V(0, -hh * .05, -hh * .03), neck_top, W["neck"], W["neck"] * .92,
                      tag="neck"))
    hc = B.head_c
    hl = lambda x, y, z: hc + Rh @ V(x * hk, y * hk, z * hk)
    prims.append(ell("skin", skin, hl(0, 0, -.03), (.37 * hk, .42 * hk, .45 * hk), Rh, tag="head"))
    jaw_w = .29 if not fem else .27
    prims.append(ell("skin", skin, hl(0, -.3, .12), (jaw_w * hk, .3 * hk, .31 * hk), Rh, tag="head"))
    prims.append(ell("skin", skin, hl(0, -.2, .43), (.065 * hk, .1 * hk, .08 * hk), Rh, tag="head"))
    for s in (1, -1):
        prims.append(ell("skin", _far(skin, .95), hl(s * .36, -.1, -.04), (.06 * hk, .13 * hk, .09 * hk), Rh, tag="head"))
    B.head_frame = (hc, Rh, hk)
    # ---- hair as volumes over the skull
    hair, style = look.get("hair"), look.get("style", "short")
    if hair is not None and style not in ("bald",):
        n_ = unit(V(0, .9, -.62))
        d_ = -.083 * hk if style != "cap_hair" else .05 * hk
        if style in ("long", "pony", "bun"):
            n_ = unit(V(0, .85, -.75))   # women's hair frames the face lower on the sides
            d_ = -.1 * hk
        nw = Rh @ n_
        cap_c = hl(0, .02, -.05)
        clip = (nw, float(nw @ cap_c) + d_)
        big = 1.06 if style in ("long", "pony", "bun") else 1.0
        prims.append(ell("hair", hair, cap_c, (.42 * hk * big, .47 * hk * big, .5 * hk * big), Rh, clip=clip, tag="head", bias=.004))
        if style in ("long", "pony", "bun"):
            # the hair frames the face: a fuller mass over the temples and down past the ears
            for s_ in (1, -1):
                prims.append(ell("hair", hair, hl(s_ * .33, -.12 if style == "long" else -.02, .02),
                                 (.13 * hk, (.42 if style == "long" else .2) * hk, .3 * hk), Rh, tag="head", bias=.004))
        if style == "long":
            down = V(0, -1, 0)
            top_ = hl(0, -.05, -.22)
            ln = hk * 1.25
            ax_y = unit(down * 1.0 + Rh @ V(0, 0, -.12))
            ax_x = unit(Rh @ V(1, 0, 0) - ax_y * float(np.dot(Rh @ V(1, 0, 0), ax_y)))
            ax_z = np.cross(ax_x, ax_y)
            prims.append(ell("hair", hair, top_ + ax_y * ln * .45, (.44 * hk, ln * .6, .26 * hk),
                             np.column_stack([ax_x, ax_y, ax_z]), tag="hairback", bias=-.02))
        elif style == "pony":
            prims.append(tube("hair", hair, hl(0, .15, -.45), hl(0, -.9, -.62), .17 * hk, .08 * hk, tag="hairback"))
        elif style == "bun":
            prims.append(ell("hair", hair, hl(0, .3, -.42), (.22 * hk, .2 * hk, .2 * hk), Rh, tag="head"))
    if look.get("beard"):
        bc = look.get("beard_col") or hair or (60, 50, 45)
        nb = Rh @ unit(V(0, -1, .35))
        bcen = hl(0, -.32, .16)
        prims.append(ell("hair", bc, bcen, ((jaw_w + .03) * hk, .33 * hk, .32 * hk), Rh,
                         clip=(nb, float(nb @ hl(0, -.25, .3))), tag="head", bias=.003))
        if look.get("beard_long"):
            # a wizard's / sage's long beard: a tapering mass from the chin down over the chest, in front of the robe
            ch = hl(0, -.52, .26)
            tip = ch + V(0, -hk * 1.5, 0) + Rc @ V(0, 0, W["ribd"] * .6)
            ax_y = unit(ch - tip)
            ax_x = unit(Rh @ V(1, 0, 0) - ax_y * float(np.dot(Rh @ V(1, 0, 0), ax_y)))
            prims.append(ell("hair", bc, (ch + tip) * .5, (hk * .3, float(np.linalg.norm(ch - tip)) * .55, hk * .16),
                             np.column_stack([ax_x, ax_y, np.cross(ax_x, ax_y)]), tag="head", bias=.02))
    # ---- arms: deltoid ball, upper arm, elbow, forearm swell, hand
    for s in (1, -1):
        near = s == near_s
        k = 1.0 if near else .86
        sc = _far(skin, k)
        sl = _far(coat or top, k)
        sho, elb, wri = B.sho[s], B.elb[s], B.wri[s]
        tagu = "arm%d" % s
        ud = unit(elb - sho)
        up_part = "arm" if near else torso_part
        fa_col, fa_part = (sl, up_part) if sleeves else (sc, "skin")
        if body.on() and knob("flimb"):   # wave 16 form: wedged limbs, bowed bones, straight against curve (6, 7, 15)
            body.arm(B, s, prims, up_part, sl, fa_part, fa_col, tagu, look.get("px"))
        else:
            prims.append(ell(torso_part, sl, sho + ud * W["ua"] * .7, (W["ua"] * 1.0, W["ua"] * 1.1, W["ua"] * 1.0), Rc, tag=tagu))
            prims.append(tube(up_part if sleeves or True else "skin", sl, sho, elb, W["ua"] * 1.02, W["ua"] * .8, tag=tagu))
            mid = elb + (wri - elb) * .33
            prims.append(tube(fa_part, fa_col, elb, mid, W["ua"] * .8, W["fa"] * 1.02, tag=tagu))
            prims.append(tube(fa_part, fa_col, mid, wri, W["fa"] * 1.02, W["fa"] * .66, tag=tagu))
        if sleeves and look.get("cuff"):
            prims.append(tube(fa_part, _far(fa_col, .8), wri - (wri - elb) * .1, wri, W["fa"] * .78, tag=tagu, bias=.001))
        if B.hand_kind[s] != "hidden":
            prims += hand(B, s, wri, sc if not look.get("mittens") else _far(look["mittens"], k), near, look.get("px", 100.0))
    # ---- legs: thigh, knee, calf swell, ankle; trousers / skirt / dress over them
    for s in (1, -1):
        near = s == near_s
        k = 1.0 if near else .86
        hip, knee, ank = B.hip[s], B.knee[s], B.ankle[s]
        legc = _far(bot, k)
        skinl = _far(skin, k)
        tagl = "leg%d" % s
        cloth_ = _far(top if dress else bot, k)
        # under a skirt / gown the thighs (and under a gown the shins) take the cloth colour: where a knee pushes
        # through the cone of cloth it reads as a fold, not a bare patch of skin
        thigh_col, thigh_part = (legc, "bottom") if not (skirt or dress) else (cloth_, "top" if dress else "bottom")
        if shorts:
            thigh_col, thigh_part = skinl, "skin"
        shin_col, shin_part = (legc, "bottom") if not (skirt or dress or shorts) else (skinl, "skin")
        if dress in ("gown", "robe") and not (B.P.get("seat") or B.P.get("ground_seat")):
            shin_col, shin_part = cloth_, "top"
        if look.get("boots"):
            pass
        if body.on() and knob("flimb"):   # wave 16 form (figures.md 6, 7, 15)
            body.leg(B, s, prims, thigh_part, thigh_col, shin_part, shin_col, tagl, look.get("px"), legc if shorts else None)
        else:
            prims.append(tube(thigh_part, thigh_col, hip, knee, W["th"] * 1.08, W["th"] * .68, tag=tagl))
            if shorts:
                mk = hip + (knee - hip) * .55
                prims.append(tube("bottom", legc, hip, mk, W["th"] * 1.14, W["th"] * .95, tag=tagl, bias=.002))
            calf = knee + (ank - knee) * .3
            prims.append(tube(shin_part, shin_col, knee, calf, W["th"] * .66, W["cf"] * 1.05, tag=tagl))
            prims.append(tube(shin_part, shin_col, calf, ank, W["cf"] * 1.05, W["cf"] * .6, tag=tagl))
        if look.get("boots"):
            bk = knee + (ank - knee) * .38
            prims.append(tube("shoes", _far(shoes, k), bk, ank, W["cf"] * 1.1, W["cf"] * .82, tag=tagl, bias=.003))
        prims += foot(B, s, _far(shoes, k))
    # ---- skirts and dresses: a cone of cloth from the waist (a frustum swept as spheres), folds come from the light
    if skirt or dress:
        hem = .23 if dress in ("gown", "robe") else .58      # fraction down from the hip: gown to the ankles
        cloth = top if dress else bot
        part = "top" if dress else "bottom"
        top_c = B.root + Rp @ V(0, hh * .25, 0)
        knees = (B.knee[1] + B.knee[-1]) * .5
        ankles = (B.ankle[1] + B.ankle[-1]) * .5
        if dress in ("gown", "robe"):
            bot_c = ankles + V(0, .02, 0)
            spread = max(W["pel"] * 1.9, float(np.linalg.norm(B.ankle[1] - B.ankle[-1])) * .6 + W["cf"] * 2)
        else:
            bot_c = B.root + (knees - B.root) * 1.02
            spread = max(W["pel"] * 1.18, float(np.linalg.norm(B.knee[1] - B.knee[-1])) * .6 + W["th"] * .9)
        apart = float(np.linalg.norm(B.knee[1] - B.knee[-1]))
        if B.P.get("seat") or B.P.get("ground_seat") or B.P.get("kneel") or B.P.get("lie") or apart > W["pel"] * 2.6:
            # the cloth drapes over each thigh to the knee (a cone from the waist would balloon between the knees)
            thd = W["th"] / max(1.0, (C.get("girth") or {}).get("th", 1.0)) ** .6   # (wave 16 form) a heavy thigh does not balloon the drape
            for s_ in (1, -1):
                kn = B.knee[s_]
                hp = B.hip[s_]
                prims.append(tube(part, _far(cloth, 1.0 if s_ == near_s else .86), hp + (B.root - hp) * .5, kn + (kn - hp) * .08,
                                  max(W["th"] * 1.08, thd * 1.45), max(W["th"] * 1.04, thd * 1.25), tag="skirt", bias=.004))
                if dress in ("gown", "robe"):
                    an = B.ankle[s_]
                    prims.append(tube(part, _far(cloth, 1.0 if s_ == near_s else .86), kn, an + (an - kn) * .02, W["th"] * 1.25,
                                      W["cf"] * 1.6, tag="skirt", bias=.004))
            prims.append(ell(part, cloth, B.root + Rp @ V(0, -hh * .05, 0), (W["pel"] * 1.08, hh * .55, W["ribd"] * 1.0), Rp,
                             tag="skirt", bias=.004))
        elif False:
            # seated: the cloth drapes over the thighs to the knees, then hangs
            prims.append(tube(part, cloth, top_c, knees, W["pel"] * 1.0, W["th"] * 1.35, tag="skirt", bias=.004))
            if dress in ("gown", "robe"):
                prims.append(tube(part, _far(cloth, .92), knees, ankles + V(0, .02, 0), W["th"] * 1.3, W["th"] * 1.6, tag="skirt",
                                  bias=.004))
        else:
            # a cone of cloth from the waist: an A-line skirt to the knee, a bell gown / robe to the floor
            prims.append(cone(part, cloth, top_c, bot_c, W["pel"] * 1.04, spread, tag="skirt", bias=.004, mark=_folds(9)))
    if coat and not (B.P.get("seat") or B.P.get("ground_seat") or B.P.get("lie")):
        # an open coat: its skirt hangs to mid-thigh over the trousers; the shirt shows down the front
        knees = (B.knee[1] + B.knee[-1]) * .5
        prims.append(cone("coat", coat, B.root + Rp @ V(0, hh * .25, -hh * .02), B.root + (knees - B.root) * .95,
                          W["pel"] * 1.1, max(W["pel"] * 1.3, float(np.linalg.norm(B.knee[1] - B.knee[-1])) * .55 + W["th"]),
                          tag="torso", bias=.02, mark=_folds(7)))
    if coat:
        prims.append(ell("top", top, B.rib + Rc @ V(0, -hh * .1, W["ribd"] * .55), (W["rib"] * .32, hh * .85, W["ribd"] * .5), Rc,
                         tag="torso", bias=.006))
    if look.get("cape") and not B.P.get("lie"):
        # a cape: a cloth cone hanging from the shoulders behind the back, flaring to the calves (its inside darker)
        cc = look["cape"]
        top_ = B.neck_base + Rc @ V(0, -hh * .15, -W["ribd"] * .75)
        low = (B.knee[1] + B.knee[-1]) * .5 + V(0, -C["shin"] * .45, 0)
        low = V(low[0], max(float(low[1]), .12), low[2]) + Rp @ V(0, 0, -W["ribd"] * 1.6)
        if B.P.get("seat") or B.P.get("ground_seat") or B.P.get("kneel"):
            low = B.root + Rp @ V(0, -hh * .2, -W["ribd"] * 1.3)
        bk = Rc @ V(0, 0, -1)
        top_ = B.neck_base + Rc @ V(0, -hh * .2, -W["ribd"] * .2)
        prims.append(cone("cape", cc, top_, low + Rp @ V(0, 0, W["ribd"] * .6), W["sh"] * 1.12, W["sh"] * 2.1, tag="cape", bias=-.05,
                          mark=_folds(8),
                          clip=(bk, float(bk @ (B.neck_base + Rc @ V(0, 0, W["ribd"] * .1))))))
    if look.get("overalls"):
        # dungarees: a bib on the chest front in the trouser cloth, two straps over the shoulders
        oc = bot
        prims.append(ell("bottom", oc, B.rib + Rc @ V(0, -hh * .3, W["ribd"] * .45), (W["rib"] * .62, hh * .5, W["ribd"] * .62), Rc,
                         tag="torso", bias=.01))
        for s_ in (1, -1):
            prims.append(tube("bottom", oc, B.rib + Rc @ V(s_ * W["rib"] * .45, hh * .05, W["ribd"] * .85),
                              B.sho[s_] + Rc @ V(-s_ * hh * .12, hh * .02, 0), hh * .06, tag="torso", bias=.012))
    if look.get("backpack"):
        prims.append(ell("prop", look["backpack"], B.rib + Rc @ V(0, -hh * .1, -W["ribd"] * 1.25), (W["rib"] * .8, hh * .75, hh * .32), Rc,
                         tag="pack"))
    nk = look.get("neck")
    if nk:
        # neckwear on the chest front: a tie (knot + blade), a scarf / bandana round the neck, a collar ruff
        fr = lambda y_, z_=0: B.neck_base + Rc @ V(0, -y_ * hh, W["ribd"] * z_)
        if nk == "tie":
            prims.append(ell("mark", look.get("tie_col", (180, 30, 40)), fr(.12, .92), (hh * .07, hh * .07, hh * .05), Rc, tag="torso",
                             bias=.01))
            prims.append(ell("mark", look.get("tie_col", (180, 30, 40)), fr(.55, .98), (hh * .085, hh * .42, hh * .04), Rc, tag="torso",
                             bias=.01))
        elif nk in ("scarf_red", "bandana", "scarf"):
            prims.append(tube("prop", (210, 50, 45), B.neck_base + Rc @ V(0, hh * .02, 0), B.neck_base + Rc @ V(0, hh * .12, hh * .02),
                              W["neck"] * 1.35, W["neck"] * 1.25, tag="neck", bias=.01))
        elif nk == "ruff":
            prims.append(ell("prop", (245, 245, 240), B.neck_base + Rc @ V(0, hh * .06, 0), (W["neck"] * 2.2, hh * .12, W["neck"] * 2.2), Rc,
                             tag="neck", bias=.01))
    if look.get("vest"):
        prims.append(ell("vest", look["vest"], B.rib + Rc @ V(0, -hh * .05, 0), (W["rib"] * 1.03, hh * .9, W["ribd"] * 1.04), Rc,
                         tag="torso", bias=.003))
    if look.get("apron"):
        prims.append(ell("prop", look["apron"], B.root + Rp @ V(0, hh * .1, W["ribd"] * .55),
                         (W["pel"] * .85, hh * 1.1, hh * .2), Rp, tag="torso", bias=.006))
    return prims


def hand(B, s, wri, col, near, px=100.0):
    """palm block + finger mass + thumb (an illustrator's mitten construction); separate fingers once a hand is big
    enough to read them (>= ~22 px long). Relaxed / gripping hands turn the thumb forward, open hands show the palm."""
    C = B.C
    L = C["hand"]
    d = B.hand_dir[s]
    kind = B.hand_kind[s]
    ref = B.Rc @ (V(1, 0, 0) if kind in ("open", "point") else V(0, 0, 1))
    side = ref - d * float(np.dot(ref, d))
    if np.linalg.norm(side) < 1e-3:
        side = B.Rc @ V(0, 1, 0) - d * float(np.dot(B.Rc @ V(0, 1, 0), d))
    side = unit(side)
    thick = unit(np.cross(side, d)) * (1 if kind in ("open", "point") else s)   # toward the palm side
    tag = "arm%d" % s
    pr = []
    R = np.column_stack([side, d, thick])
    if kind in ("fist", "grip"):
        pr.append(ell("skin", col, wri + d * L * .36, (L * .26, L * .34, L * .19), R, tag=tag))
        pr.append(ell("skin", col, wri + d * L * .5 + thick * L * .08, (L * .25, L * .2, L * .2), R, tag=tag))
        pr.append(tube("skin", col, wri + d * L * .18 + side * L * .2, wri + d * L * .42 + side * L * .2 + thick * L * .12,
                       L * .085, L * .07, tag=tag))
        return pr
    big = L * px >= 22
    curl = {"relax": .45, "open": 0.0, "point": .0}.get(kind, .35)
    spread = .22 if kind == "open" else .03
    pr.append(ell("skin", col, wri + d * L * .3, (L * .24, L * .3, L * .1), R, tag=tag))
    if not big:
        # the finger mass: one paddle, slightly curled toward the palm; the thumb apart from it
        base = wri + d * L * .55
        fd = unit(d * math.cos(curl * .8) + thick * math.sin(curl * .8))
        Rf = np.column_stack([side, fd, unit(np.cross(side, fd))])
        if kind == "open":
            pr.append(ell("skin", col, base + fd * L * .26, (L * .3, L * .34, L * .09), Rf, tag=tag))
        else:
            pr.append(ell("skin", col, base + fd * L * .2, (L * .22, L * .25, L * .1), Rf, tag=tag))
    else:
        for i, u in enumerate((-.75, -.25, .25, .75)):
            if kind == "point" and i != 3:
                fl, cu = L * .3, .9
            else:
                fl, cu = L * (.48 - abs(u) * .08), curl
            b0 = wri + d * L * .56 + side * u * L * .16
            fd = unit(d + side * u * spread)
            mid = b0 + fd * fl * .55
            tipd = unit(fd * math.cos(cu * 1.3) + thick * math.sin(cu * 1.3))
            pr.append(tube("skin", col, b0, mid, L * .065, L * .058, tag=tag))
            pr.append(tube("skin", col, mid, mid + tipd * fl * .5, L * .058, L * .048, tag=tag))
    tb = wri + d * L * .12 + side * L * .17
    td = unit(d * .65 + side * .55 + thick * .4)
    pr.append(tube("skin", col, tb, tb + td * L * .4, L * .085, L * .06, tag=tag))
    return pr


def foot(B, s, col):
    from . import body
    if body.on():
        return body.foot(B, s, col)    # wave 16 form: feet as wedges (figures.md 20)
    return _foot15(B, s, col)


def _foot15(B, s, col):
    """a foot / shoe wedge: heel under the ankle, the ball forward, a toe cap"""
    C, W = B.C, B.C["W"]
    ank = B.ankle[s]
    fl = C["foot"]
    mode = B.foot_mode[s]
    fwd = B.Rp @ V(0, 0, 1)
    fwd = unit(V(fwd[0], 0, fwd[2])) if abs(fwd[1]) < .9 else fwd
    knee = B.knee[s]
    shin = unit(ank - knee)
    if mode in ("hang", "fold"):
        # a hanging foot points along the shin's forward side (plantar flexed ~ 30 deg)
        fwd = unit(fwd * .8 - shin * .45 + shin * float(np.dot(fwd, shin)) * 0)
    elif mode == "toe":
        fwd = unit(fwd * .7 + V(0, -.7, 0))
    elif mode == "heel":
        fwd = unit(fwd + V(0, .25, 0))
    elif mode == "toe_back":
        fwd = unit(-B.Rp @ V(0, 0, 1) * 0 + (ank - knee) * 0 + V(0, -1, 0) * .2 + unit(ank - knee))
    elif mode == "heel_up":
        fwd = unit(fwd + V(0, -.32, 0))
    if B.P.get("lie"):
        fwd = unit(B.Rp @ V(0, 0, 1) * .8 - B.Rp @ V(0, 1, 0) * .35)
    tag = "leg%d" % s
    heel = ank - fwd * fl * .18 + V(0, -C["ankle_y"] * .35, 0) * (0 if B.P.get("lie") else 1)
    ball = ank + fwd * fl * .62 + V(0, -C["ankle_y"] * .55, 0) * (0 if B.P.get("lie") else 1)
    r0 = W["cf"] * .62
    return [tube("shoes", col, heel, ball, r0, r0 * .82, tag=tag),
            tube("shoes", col, ank + V(0, .004, 0), heel + fwd * fl * .1, W["cf"] * .6, r0 * .9, tag=tag)]
