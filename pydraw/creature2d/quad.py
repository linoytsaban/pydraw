"""Four-legged animals drawn 2D-first, in the animal artist's order (wave 20, quad lane; knob c2d / c2d_quad).

Method (research 20 copy_animals.md: hand-placed 2D copies built this way matched Stubbs, Steinlen and Potter at
silhouette IoU 0.76-0.93, against 0.12-0.32 for the tube rig):
  1 CANON     canon.py: species ranges in withers heights / heads (animal-006..012), one value per instance
  2 POSE      a pose silhouette per VERB (stand with the walk-phase stagger, walk with one fore lifted and folded,
              trot, run, graze with the muzzle AHEAD of the hooves, sit, howl, lie sphinx / sternal, side, curl, rear,
              upright, leap): trunk pitch + leg plans + neck / head angles (animal-019, 020, 029-040)
  3 LAYOUT    named 2D landmarks: withers, croup, chest, buttock, brisket, the leg chains root -> elbow / stifle ->
              carpus / hock -> fetlock -> toe built joint to joint so the zig-zag survives into the drawing (animal-024),
              planted legs solved by 2-bone IK with the bend side fixed (elbow back, stifle forward)
  4 VALUE     the scene light as three families (lit / local / shadow) from ctx.L; designed shadow shapes per mass
              (shape minus itself shifted toward the light), the far pair one value step darker (animal-029, 074)
  5 MASSES    in overlap order: far legs, tail, body (chest oval + hip oval + barrel), neck, mane, head, near legs
  6 FEATURES  eyes, nostrils, hooves, paws, horns, antlers sized by the pixel size (animal-076..080)
  7 MARKS     identity marks (key shapes animal-051..058, 098), fur as masses (wool, manes, ruffs), strands last
Every distance below is in WITHERS HEIGHTS (W) in a local frame: u forward (the facing), v up, ground v = 0."""
import math
import numpy as np
from . import kit as K
from . import canon

_PXL = [False]        # pixel style lit by formlight (knob c2d_pxlight)
_CRISP = [False]      # pixel style: colour boundaries inside the coat are hard steps, never quantised ramps


def _q(t):
    return (t > .5).astype(np.float32) if _CRISP[0] else t


PART = {"body": 200, "head": 201, "muzzle": 202, "nose": 203, "ear": 204, "leg": 205, "hoof": 206, "tail": 207,
        "mane": 208, "horn": 209, "eye": 210, "belly": 211}


def V(u, v):
    return np.array([u, v], float)


def dirv(a):
    """unit vector of a segment at angle a (deg) from straight DOWN, + = forward"""
    r = math.radians(a)
    return np.array([math.sin(r), -math.cos(r)])


def ang_of(d):
    return math.degrees(math.atan2(d[0], -d[1]))


def rot(p, c, deg):
    """rotate p about c, counter-clockwise in (u, v) (v up): + lifts the front"""
    a = math.radians(deg)
    q = np.asarray(p, float) - c
    return c + np.array([q[0] * math.cos(a) - q[1] * math.sin(a), q[0] * math.sin(a) + q[1] * math.cos(a)])


def ik2(root, tgt, L0, L1, side):
    """2-bone IK: the middle joint on the forward (side=+1) or backward (side=-1) side of the root->target line.
    returns (mid, end, shortfall)"""
    d = tgt - root
    D = float(np.linalg.norm(d)) + 1e-9
    u = d / D
    if D >= L0 + L1 - 1e-6:
        return root + u * L0, root + u * (L0 + L1), D - (L0 + L1)
    D = max(D, abs(L0 - L1) + 1e-4)
    a = (L0 * L0 - L1 * L1 + D * D) / (2 * D)
    h = math.sqrt(max(L0 * L0 - a * a, 0.0))
    nrm = np.array([-u[1], u[0]])
    if nrm[0] * side < 0:
        nrm = -nrm
    return root + u * a + nrm * h, tgt, 0.0


# ================================================================================================ poses
def pose_of(inst, C, text=""):
    """the pose name from the parsed verb (animal-020, 030-040)"""
    p = getattr(inst, "pose", None)
    at = getattr(inst, "attrs", None) or {}
    g = (at.get("gait") or "") + " " + " ".join(at.get("verbs") or []) + " " + (at.get("action") or "")
    legs = C["legs"]
    low = " %s " % text.lower()
    if p == "flying":
        p = None          # a quadruped never flies: the layout's 'flying' on a sill / shelf animal is a lost verb (research 20)
    if p in (None, "standing") and at.get("char") == "sit" and (" sit" in low or " seated" in low):
        p = "sitting"
    if p in ("running", "chasing"):
        if "trot" in g:
            return "trot"
        return "run"
    if p == "walking":
        return "trot" if "trot" in g else "walk"
    if p == "jumping":
        return "leap"
    if p == "sitting":
        if C["name"] == "rabbit":
            return "crouch"
        return "sit" if legs != "ungul" else "lie"
    if p in ("lying", "resting"):
        if at.get("lie") == "side":
            return "side"
        return "lie"
    if p == "sleeping":
        return "lie_sleep" if legs in ("ungul", "planti") else "curl"
    if p == "grazing":
        return "graze"
    if p == "rearing":
        return "rear" if legs == "ungul" else "upright"
    if p == "upright":
        return "upright" if legs != "ungul" else "rear"
    if p == "howling":
        return "howl" if legs != "ungul" else "stand"
    if C["name"] == "rabbit" and p in (None, "standing"):
        return "crouch"
    return "stand"


# per pose: trunk pitch (deg, + = front up), and per leg either ("plant", du, (a2, a3) or None) = toe on the ground
# du W ahead of its rest place, lower segment angles from down (None = rest), or ("fk", (a0, a1, a2, a3)) = the leg
# hangs free at those angles. Muybridge walk frame: one fore lifted and folded (carpus 80-105 deg), hinds split
# (copy_animals A1b, animal-024, 029); stand = the walk-phase stagger, never four parallel posts (animal-029, L5)
LEGPLAN = {
    "stand": dict(pitch=0, fn=("plant", .05, None), ff=("plant", -.06, None), hn=("plant", .07, None),
                  hf=("plant", -.1, None)),
    "stand_b": dict(pitch=0, fn=("plant", -.05, None), ff=("plant", .07, None), hn=("plant", -.1, None),
                    hf=("plant", .06, None)),
    "walk": dict(pitch=0, fn=("fk", (-28, 28, -62, -35)), ff=("plant", -.08, None), hn=("plant", .14, None),
                 hf=("plant", -.2, (-22, -10))),
    "trot": dict(pitch=2, fn=("fk", (-15, 45, -60, -30)), ff=("plant", -.1, None), hn=("plant", .12, None),
                 hf=("fk", (25, -70, -25, 5)), lift=.02),
    "graze": dict(pitch=-2, fn=("plant", .2, None), ff=("plant", -.04, None), hn=("plant", .06, None),
                  hf=("plant", -.14, None)),
    "gallop": dict(pitch=5, fn=("fk", (40, 62, 66, 72)), ff=("fk", (5, 62, -75, -55)), hn=("fk", (72, -20, 40, 72)),
                   hf=("plant", -.3, (-38, -28)), lift=0),
    "rotary": dict(pitch=3, fn=("fk", (30, 55, 48, 30)), ff=("fk", (15, 38, 30, 10)), hn=("fk", (-25, -62, -72, -95)),
                   hf=("fk", (-10, -45, -55, -80)), lift=.08),
    "leap": dict(pitch=12, fn=("fk", (-10, 40, -100, -70)), ff=("fk", (-20, 30, -110, -80)),
                 hn=("fk", (-40, -75, -85, -90)), hf=("fk", (-30, -65, -78, -86)), lift=.35),
}


# ================================================================================================ the plan
class Plan:
    pass


def _rest_legs(C, T):
    """rest leg chains (standing frame) from the canon: joint heights from animal-011 / research 20 A7"""
    d = T["d"]
    typ = C["legs"]
    fet = {"ungul": .12, "digi": .055, "planti": .035, "pillar": .06}[typ]
    tdx = {"ungul": .055, "digi": .075, "planti": .11, "pillar": .03}[typ]
    uc, ub, cr = T["uc"], T["ub"], T["cr"]
    el = V(uc - .25, 1 - d + .03)
    car = V(el[0] + .015, C["carpus"])
    fore = [V(uc - .12, 1 - .55 * d), el, car, V(car[0] - .005, fet), V(car[0] - .005 + tdx, 0)]
    st = V(ub + .33 + .05 * d, 1 - d + .02)
    if typ == "planti":
        hk = V(ub + .14, C["hock"])
        hind = [V(ub + .27, cr - .45 * d), st, hk, V(hk[0] + .12, .035), V(hk[0] + .2, 0)]
    else:
        hk = V(ub + .06, C["hock"])
        hind = [V(ub + .27, cr - .45 * d), st, hk, V(hk[0] + .025, fet), V(hk[0] + .025 + tdx, 0)]
    if typ == "pillar":
        # elephant: legs are columns, the joints stacked (animal-098)
        fore = [V(uc - .14, 1 - .5 * d), V(uc - .17, 1 - d + .02), V(uc - .17, C["carpus"]), V(uc - .17, .06),
                V(uc - .15, 0)]
        hind = [V(ub + .2, cr - .45 * d), V(ub + .25, 1 - d + .02), V(ub + .19, C["hock"]), V(ub + .19, .06),
                V(ub + .21, 0)]
    if C["name"] == "rabbit":
        hk = V(ub + .02, .06)
        hind = [V(ub + .3, cr - .45 * d), V(ub + .5, .35), hk, V(hk[0] + .22, .03), V(hk[0] + .32, 0)]
    return {"f": fore, "h": hind}


def _trunk(C):
    d = 1 - C["clear"]
    B = C["body"]
    cr = C["croup"]
    tk = C["tuck"]
    uc = .42 * d + .05      # point of shoulder ahead of the withers (horse ~0.23 W)
    ub = uc - B
    T = dict(d=d, B=B, cr=cr, uc=uc, ub=ub)
    T["withers"] = V(0, 1)
    T["chest"] = V(uc, 1 - .48 * d)
    T["brisket"] = V(uc - .22, 1 - d)
    T["belly"] = V(ub + .55 * B, 1 - d - max(0, -tk))
    T["flank"] = V(ub + .3, 1 - d + max(tk, 0) + .12 * d)
    T["buttock"] = V(ub, cr - .38 * d)
    T["croup"] = V(ub + .2, cr)
    T["tailroot"] = V(ub + .05, cr - .08 * d / .45 * .45 - .02)
    T["loin"] = V(ub + .42 * min(B, 1.4), (1 + cr) * .5 + .005)
    T["back"] = V(-.3 * min(B, 1.3), 1 - .035)
    T["chest_o"] = (V(uc - .25, 1 - .52 * d), .27, .52 * d)
    tkp = max(tk, 0)
    T["hip_o"] = (V(ub + .25, cr - (.5 - tkp * .6) * d), .26, (.5 - tkp * 1.1) * d)   # a tucked loin: a higher,
    # shallower haunch (greyhound, dog, cat) than the barrel
    T["neck_front"] = V(uc - .02, 1 - .42 * d)
    return T


def _xf(p, piv, pitch, off):
    """trunk frame -> pose. pitch = deg, or (rear deg, front deg, hinge point): a spine that bends at the loin
    (sitting: the pelvis steep, the thorax flatter; one long S from ear to haunch, copy_animals A9)"""
    if not isinstance(pitch, tuple):
        return rot(p, piv, pitch) + off
    ph, pf, Hn = pitch
    p = np.asarray(p, float)
    rear = rot(p, piv, ph) + off
    front = rot(p - Hn, np.zeros(2), pf) + rot(Hn, piv, ph) + off
    t = float(np.clip((p[0] - (Hn[0] - .14)) / .28, 0, 1))
    t = t * t * (3 - 2 * t)
    return rear * (1 - t) + front * t


def _pf(pitch):
    return pitch[1] if isinstance(pitch, tuple) else pitch


def _ph(pitch):
    return pitch[0] if isinstance(pitch, tuple) else pitch


def build_plan(C, pose):
    """landmarks of the animal in its pose (local W units)"""
    P = Plan()
    P.C, P.pose = C, pose
    if pose in ("lie", "lie_sleep") and 1 - C["clear"] > .55:
        # a heavy body lying on its sternum spreads: a lower, longer mass (pig, cow, bear)
        C = dict(C)
        C["clear"] = 1 - (1 - C["clear"]) * .82
        C["body"] = C["body"] * 1.06
    if pose in ("sit", "howl") and C["body"] > 1.1:
        # a sitting cat / fox curls its spine: the trunk reads shorter than standing (copy_animals A9)
        C = dict(C)
        C["body"] = 1.1 + (C["body"] - 1.1) * .4
    T = _trunk(C)
    P.T = T
    rest = _rest_legs(C, T)
    Hd = C["head"]
    P.Hd = Hd
    d = T["d"]
    lp = LEGPLAN.get(pose)
    gait = pose
    if pose == "run":
        gait = "gallop" if C["legs"] == "ungul" else "rotary"
        lp = LEGPLAN[gait]
    if pose == "stand" and C["rng"].random() < .5:
        lp = LEGPLAN["stand_b"]
    if pose == "graze":
        # the advanced foreleg only as far as the neck can reach past it (short-necked sheep, pigs: barely)
        reach = C["neck"] * C["head"] + C["head"] * .5
        k_ = float(np.clip((reach - .45) / .3, 0, 1))
        lp = dict(lp)
        lp["fn"] = ("plant", -.04 + .24 * k_, None)
        lp["ff"] = ("plant", -.04 - .08 * (1 - k_), None)
    P.gait = gait
    piv = rest["h"][0].copy()
    pitch, off = 0.0, V(0, 0)
    legs = {}
    lift = 0.0
    if lp is not None:
        pitch = lp["pitch"]
        lift = lp.get("lift", 0) or 0
        off = V(0, 0)
        for it in range(6):
            short = 0.0
            legs = {}
            for k in ("fn", "ff", "hn", "hf"):
                legs[k] = _leg(C, rest[k[0]], k, lp[k], piv, pitch, off, lift)
                short = max(short, legs[k]["short"])
            if short <= 1e-4:
                break
            off = off - V(0, short + .002)
        if lift:
            off = off + V(0, lift)
            for k in legs:
                legs[k] = _leg(C, rest[k[0]], k, lp[k], piv, pitch, off, lift)
        if gait in ("rotary", "leap"):
            # the flying frame: the lowest foot just clear of the ground (rotary: extended flight)
            lo = min(min(p[1] for p in L["j"]) for L in legs.values())
            off = off + V(0, (lift * .5 if gait == "rotary" else lift) - lo)
            for k in legs:
                legs[k] = _leg(C, rest[k[0]], k, lp[k], piv, pitch, off, lift)
    else:
        pitch, off, legs = _rest_pose(C, rest, T, pose, piv)
    for k, L in legs.items():
        # a free (fk) leg never goes through the ground: fold it at the carpus / hock until its foot clears
        if L.get("planted") or pose in ("lie", "side", "lie_sleep", "sit", "howl", "crouch", "curl"):
            continue
        for it in range(12):
            if min(p[1] for p in L["j"]) >= .03:
                break
            j = L["j"]
            sgn = -1 if L["fore"] else 1
            for i in (2, 3):
                j[i + 1] = j[i] + dirv(ang_of(j[i + 1] - j[i]) + sgn * 12) * L["L"][i]
                if i == 2:
                    j[4] = j[3] + dirv(ang_of(j[4] - j[3]) + sgn * 12) * L["L"][3]
    P.pitch_full = pitch
    P.pitch_r, P.pitch_f = _ph(pitch), _pf(pitch)
    P.pitch, P.off, P.piv = _pf(pitch), off, piv
    X = lambda p: _xf(p, piv, pitch, off)
    P.X = X
    for k in ("withers", "chest", "brisket", "belly", "flank", "buttock", "croup", "tailroot", "loin", "back",
              "neck_front"):
        setattr(P, k, X(T[k]))
    P.chest_o = (X(T["chest_o"][0]), T["chest_o"][1], T["chest_o"][2])
    P.pitch_full = pitch
    P.hip_o = (X(T["hip_o"][0]), T["hip_o"][1], T["hip_o"][2])
    if pose in ("sit", "howl", "crouch"):
        # copy_animals A11: in a sitting pose the haunch is the biggest mass (1.5-1.8x the chest)
        P.hip_o = (X(T["hip_o"][0] + V(.04, -.04)), T["hip_o"][1] * 1.35, T["hip_o"][2] * 1.3)
    P.legs = legs
    _neck_head(P, C, T, pose)
    _tail(P, C, T, pose)
    return P


def _leg(C, rest, key, spec, piv, pitch, off, lift):
    """one leg chain in the pose. spec = ("plant", du, lower angles or None) | ("fk", (a0, a1, a2, a3))"""
    fore = key[0] == "f"
    far = key[1] == "f"
    R = [np.asarray(p, float) for p in rest]
    Ls = [float(np.linalg.norm(R[i + 1] - R[i])) for i in range(4)]
    ra = [ang_of(R[i + 1] - R[i]) for i in range(4)]
    root = _xf(R[0], piv, pitch, off)
    if far:
        root = root + V(.035 if fore else .03, .0)     # the far pair hangs from the far side of the spine (animal-003)
    out = dict(near=not far, fore=fore, L=Ls, short=0.0, planted=False)
    if spec[0] == "fk":
        a = spec[1]
        j = [root]
        for i in range(4):
            j.append(j[-1] + dirv(a[i]) * Ls[i])
        out["j"] = j
        return out
    du = spec[1]
    a2, a3 = (spec[2] if spec[2] else (ra[2], ra[3]))
    gy = .018 if far else 0.0           # far feet sit a little higher on the ground plane (animal-004)
    toe = V(root[0] + (R[4][0] - R[0][0]) + du, gy)
    kpt = toe - dirv(a3) * Ls[3] - dirv(a2) * Ls[2]
    mid, end, short = ik2(root, kpt, Ls[0], Ls[1], -1 if fore else 1)
    shift = end - kpt
    out["j"] = [root, mid, end, end + dirv(a2) * Ls[2], end + dirv(a2) * Ls[2] + dirv(a3) * Ls[3]]
    out["short"] = short
    out["planted"] = short <= 1e-3
    return out


def _rest_pose(C, rest, T, pose, piv):
    """sit / howl / lie / side / curl / rear / upright / crouch: trunk pitch from the pose, legs folded by FK, the
    whole figure set down on the ground (animal-036..039)"""
    d = T["d"]
    legs = {}
    typ = C["legs"]
    if pose in ("sit", "howl"):
        # animal-036: the pelvis pitched 45-60 deg; the thorax is flatter (the spine curves), so the trunk pitch is
        # the steepest one at which the straight forelegs still reach the ground from the shoulder
        Lf = sum(float(np.linalg.norm(rest["f"][i + 1] - rest["f"][i])) for i in range(4)) * .97
        hip_r = T["hip_o"][2] * 1.3
        Hn = V(T["ub"] + .45 * min(T["B"], 1.3), 1.0)
        ph = 58 if typ != "planti" else 62
        pitch = (ph, 10, Hn)
        for pt in range(ph - 4, -6, -2):
            q = (ph, pt, Hn)
            sh = _xf(rest["f"][0], piv, q, V(0, 0))[1] - _xf(T["hip_o"][0], piv, q, V(0, 0))[1] + hip_r * .9
            if sh <= Lf:
                pitch = q
                break
        hind = (82, -62, 88, 90) if typ != "planti" else (70, 20, 85, 90)
        hindf = (78, -58, 86, 90) if typ != "planti" else (65, 25, 85, 90)
        pl = dict(hn=("fk", hind), hf=("fk", hindf))
    elif pose in ("lie", "lie_sleep"):
        pitch = 2
        if typ == "ungul":
            pl = dict(fn=("fk", (-20, 75, -95, -90)), ff=("fk", (-15, 85, -92, -90)), hn=("fk", (80, -78, 90, 90)),
                      hf=("fk", (85, -70, 92, 92)))
        else:
            pl = dict(fn=("fk", (-25, 86, 90, 90)), ff=("fk", (-20, 88, 90, 90)), hn=("fk", (80, -75, 90, 90)),
                      hf=("fk", (84, -70, 90, 90)))
    elif pose == "side":
        pitch = 0
        pl = dict(fn=("fk", (40, 78, 85, 88)), ff=("fk", (30, 70, 80, 86)), hn=("fk", (60, -60, -80, -86)),
                  hf=("fk", (50, -55, -75, -82)))
    elif pose == "crouch":     # rabbit loaf (research 16: a rabbit rests as a loaf)
        pitch = 8
        pl = dict(fn=("fk", (-10, 5, 30, 85)), ff=("fk", (-5, 10, 35, 85)), hn=("fk", (75, -70, 88, 90)),
                  hf=("fk", (78, -66, 88, 90)))
    elif pose in ("rear", "upright"):
        pitch = 50 if pose == "rear" else 72
        pl = dict(fn=("fk", (-10, 40, -95, -60)) if typ == "ungul" else ("fk", (10, 40, 30, 70)),
                  ff=("fk", (-20, 30, -105, -70)) if typ == "ungul" else ("fk", (0, 30, 20, 60)),
                  hn=("plant", .15, None), hf=("plant", -.05, None))
    else:    # curl handled in its own builder; a safe fallback
        pitch = 0
        pl = dict(fn=("fk", (-25, 86, 90, 90)), ff=("fk", (-20, 88, 90, 90)), hn=("fk", (80, -75, 90, 90)),
                  hf=("fk", (84, -70, 90, 90)))
    off = V(0, 0)
    for k in ("hn", "hf"):
        if pl[k][0] == "plant":
            continue
        legs[k] = _leg(C, rest["h"], k, pl[k], piv, pitch, off, 0)
    if pose in ("rear", "upright"):
        for it in range(6):
            sh = 0
            for k in ("hn", "hf"):
                legs[k] = _leg(C, rest["h"], k, pl[k], piv, pitch, off, 0)
                sh = max(sh, legs[k]["short"])
            if sh <= 1e-4:
                break
            off = off - V(0, sh + .002)
        for k in ("fn", "ff"):
            legs[k] = _leg(C, rest["f"], k, pl[k], piv, pitch, off, 0)
        return pitch, off, legs
    # set the figure down: the lowest point of the hind legs and the haunch / belly on the ground
    lo = min(min(p[1] for p in L["j"]) for L in legs.values())
    hip = _xf(T["hip_o"][0], piv, pitch, off)
    hip_lo = hip[1] - T["hip_o"][2] * .9
    bel = _xf(T["belly"], piv, pitch, off)[1]
    if pose in ("sit", "howl"):
        lo = min(lo, hip_lo)
    elif pose in ("lie", "lie_sleep", "side", "crouch"):
        lo = min(lo, bel - (.02 if pose != "crouch" else -.02))
    off = off + V(0, -lo)
    for k in ("hn", "hf"):
        legs[k] = _leg(C, rest["h"], k, pl[k], piv, pitch, off, 0)
    if pose in ("sit", "howl"):
        # forelegs: straight vertical columns from the shoulder to the ground, the chest held high (animal-100)
        for k in ("fn", "ff"):
            R0 = _xf(rest["f"][0], piv, pitch, off) + (V(.035, 0) if k == "ff" else V(0, 0))
            Ls = [float(np.linalg.norm(rest["f"][i + 1] - rest["f"][i])) for i in range(4)]
            du = (.03 if k == "fn" else -.02)
            legs[k] = _leg(C, rest["f"], k, ("plant", du + .04, (2, 70 if typ == "digi" else 80)), piv, pitch, off, 0)
            if legs[k]["short"] > 1e-3:
                # too short to reach: let the leg stand straight down from the root and lift the chest
                pass
    else:
        for k in ("fn", "ff"):
            legs[k] = _leg(C, rest["f"], k, pl[k], piv, pitch, off, 0)
    return pitch, off, legs


def _neck_head(P, C, T, pose):
    Hd = P.Hd
    hs = C["head_shape"]
    nang, hang = C["nang"], C["hang"]
    if pose == "walk":
        nang, hang = nang - 6, min(max(hang, 30), 42)      # animal-020: walking head 35-45 deg down (as measured)
    elif pose in ("trot",):
        nang, hang = nang - 2, max(25, hang - 8)
    elif pose == "run":
        nang, hang = min(nang, 25) - 5, 28                  # galloping: neck stretched forward, head 20-35 down
    elif pose in ("sit",):
        nang, hang = nang + 18, hang + 5
    elif pose == "howl":
        nang, hang = 75, -45                                # nose to the sky
    elif pose in ("lie",):
        nang, hang = max(nang, 25) + 5, hang
    elif pose in ("lie_sleep",):
        nang, hang = -10, 70
    elif pose in ("rear",):
        nang, hang = 70, 30
    elif pose == "upright":
        nang, hang = 95, 20
    elif pose == "leap":
        nang, hang = nang + 5, hang - 5
    elif pose == "crouch":
        nang, hang = 62, 22
    elif pose == "upright_rabbit":
        nang, hang = 80, 10
    Ln = C["neck"] * Hd
    W0 = P.withers + V(-.03, 0)
    world_n = nang + P.pitch * (.6 if pose not in ("sit", "howl", "rear", "upright") else 0)
    if pose == "graze":
        # animal-035: neck 45-60 deg below level, head 60-75 deg, the muzzle ON the ground 0.5-1 head AHEAD of the
        # fore hooves; the withers stay the highest point. Solve the neck angle for ground contact.
        toe_u = max(P.legs["fn"]["j"][-1][0], P.legs["ff"]["j"][-1][0])
        best = None
        for stretch in (1.0, 1.12, 1.25, 1.4):
            for hg in (70, 66, 62, 74):
                for a in np.linspace(-25, -78, 54):
                    poll = W0 + np.array([math.cos(math.radians(a)), math.sin(math.radians(a))]) * Ln * stretch
                    low = _head_low(poll, hg, Hd, hs)
                    if -.015 <= low[1] <= .015:
                        reach = (low[0] - toe_u) / Hd
                        sc_ = -abs(reach - .75) - abs(hg - 68) * .01 - (stretch - 1) * 1.2 - (3 if reach < .3 else 0)
                        if best is None or sc_ > best[0]:
                            best = (sc_, a, stretch, hg)
            if best is not None and best[0] > -.3:
                break
        if best is None:
            best = (0, -70, 1.4, 70)
        world_n, Ln, hang = best[1], Ln * best[2], best[3]
    poll = W0 + np.array([math.cos(math.radians(world_n)), math.sin(math.radians(world_n))]) * Ln
    P.poll, P.hang, P.nang = poll, hang, world_n
    h = math.radians(hang)
    e = np.array([math.cos(h), -math.sin(h)])
    n = np.array([math.sin(h), math.cos(h)])
    P.e, P.n = e, n
    rs, rm, rj = hs["skull"] * Hd, hs["muzzle"] * Hd, hs["jaw"] * Hd
    P.skull = (poll + e * rs * .95 - n * rs * .92, rs)
    P.muzzle = (poll + e * (Hd - rm) - n * (hs["stop"] * Hd + rm + hs["muz_drop"] * Hd), rm)
    P.jaw = (poll + e * hs["jaw_at"] * Hd - n * (2 * rs + .015 * Hd - rj), rj)
    P.nose = poll + e * Hd - n * (hs["stop"] * Hd + rm * .9)
    ea = {"horse": .34, "donkey": .34, "zebra": .34, "cow": .36, "pig": .4}.get(C["name"], .38)
    if C["legs"] == "digi" and C["name"] not in ("rabbit",):
        ea = .42 if C["name"] in ("cat", "kitten", "lion", "lioness", "tiger", "leopard", "cheetah", "panther") else .4
    P.eye = poll + e * ea * Hd - n * rs * .72
    P.throat = poll + e * .3 * Hd - n * (2 * rs + .01 * Hd)
    P.ear_base = poll + e * .08 * Hd - n * .02 * Hd


def _head_low(poll, hang, Hd, hs):
    h = math.radians(hang)
    e = np.array([math.cos(h), -math.sin(h)])
    n = np.array([math.sin(h), math.cos(h)])
    rm = hs["muzzle"] * Hd
    M = poll + e * (Hd - rm) - n * (hs["stop"] * Hd + rm + hs["muz_drop"] * Hd)
    return M - np.array([0, rm])


def _tail(P, C, T, pose):
    kind, frac, carry = C["tail"]
    if kind == "none":       # a bear's tail is hidden in the fur (animal-057)
        P.tail_pts, P.tail_w, P.tail_kind = [], [], kind
        return
    Lt = frac * T["B"]
    TR = P.tailroot
    pts, wid = [TR], []
    # (start angle below level pointing back, curvature deg over the length, width profile in W)
    prof = {"hair": (15, 75, [.035, .06, .075, .07, .045]), "tuft": (carry, 6, [.02, .018, .016, .016, .015]),
            "tuftc": (35, 55, [.03, .026, .022, .02, .018]),
            "brush": (carry, 12, [.045, .1, .13, .12, .06]), "sabre": (-15, -35, [.035, .035, .03, .022, .012]),
            "plume": (5, -30, [.04, .06, .065, .055, .03]), "otter": (25, 10, [.06, .05, .04, .03, .018]),
            "cat": (carry + 25, -95, [.035, .032, .03, .028, .024]), "flag": (-35, 0, [.04, .045, .04, .03, .02]),
            "stub": (carry, 0, [.05, .045, .035, .025, .02]), "pom": (0, 0, [.07, .07, .07, .07, .07]),
            "curl": (-30, -320, [.022, .02, .018, .016, .014]), "up": (-65, 0, [.03, .03, .025, .02, .012]),
            "curl_up": (-75, -230, [.06, .07, .07, .06, .04]), "whip": (carry, -60, [.025, .02, .016, .012, .008])}
    a0, curv, w = prof.get(kind, (carry, 0, [.03, .03, .025, .02, .015]))
    if pose == "run" and kind not in ("pom", "stub", "curl", "curl_up"):
        a0, curv = 5, 5 if kind != "cat" else -20                  # streams back
    elif pose in ("sit", "howl") and kind in ("cat", "brush", "sabre", "whip", "otter", "plume", "tuft"):
        a0, curv = 70, 120 if kind == "cat" else 70                # lies on the ground round the feet
    elif pose in ("lie", "side", "lie_sleep") and kind not in ("pom", "stub", "curl", "curl_up", "flag", "up"):
        a0, curv = (35, -30) if kind in ("brush", "cat", "whip", "sabre") else (65, 50)
    a0 = a0 - P.pitch_r * .7
    n = 8
    a = a0
    step = Lt / n
    for i in range(n):
        a += curv / n
        r = math.radians(a)
        pts.append(pts[-1] + np.array([-math.cos(r), -math.sin(r)]) * step)
    if pose in ("sit", "howl", "lie", "side", "lie_sleep"):
        # a tail that would go into the ground lies along it
        pts = [np.array([p[0], max(p[1], .02)]) for p in pts]
    xs = np.linspace(0, 1, len(w))
    P.tail_pts = pts
    P.tail_w = [float(np.interp(i / n, xs, w)) for i in range(n + 1)]
    P.tail_kind = kind


# ================================================================================================ curled sleep
def build_curl(C):
    """cat / fox / dog asleep: curled into a bean, seen from a little above: the body an oval 1.6-1.9x as long as
    high, the head tucked at the front end resting on the paws and flank, the tail wrapped along the front to the nose
    (animal-038)"""
    P = Plan()
    P.C, P.pose, P.gait = C, "curl", "curl"
    T = _trunk(C)
    P.T = T
    d = T["d"]
    Hd = C["head"]
    P.Hd = Hd
    rx = (T["B"] + .35) * .42
    ry = rx * .56
    c = V(0, ry * .98)
    P.ring = (c, rx, ry)
    P.legs = {}
    P.withers = c + V(rx * .2, ry * .9)
    P.croup = c + V(-rx * .75, ry * .5)
    P.buttock = c + V(-rx, 0)
    P.pitch, P.off, P.piv = 0, V(0, 0), V(0, 0)
    P.pitch_r = P.pitch_f = 0
    P.pitch_full = 0
    hs = C["head_shape"]
    rs = hs["skull"] * Hd
    # the head lies on the front of the curl, chin down on the paws, face toward the viewer's side
    P.poll = c + V(rx * .32, ry * .28 + rs)
    P.hang, P.nang = 55, 0
    h = math.radians(P.hang)
    P.e = np.array([math.cos(h), -math.sin(h)])
    P.n = np.array([math.sin(h), math.cos(h)])
    e, n = P.e, P.n
    rm, rj = hs["muzzle"] * Hd, hs["jaw"] * Hd
    P.skull = (P.poll + e * rs * .95 - n * rs * .92, rs)
    P.muzzle = (P.poll + e * (Hd - rm) - n * (hs["stop"] * Hd + rm + hs["muz_drop"] * Hd), rm)
    P.jaw = (P.poll + e * hs["jaw_at"] * Hd - n * (2 * rs + .015 * Hd - rj), rj)
    P.nose = P.poll + e * Hd - n * (hs["stop"] * Hd + rm * .9)
    P.eye = P.poll + e * .4 * Hd - n * rs * .72
    P.throat = P.poll + e * .3 * Hd - n * 2 * rs
    P.ear_base = P.poll + e * .08 * Hd - n * .02 * Hd
    # paws peeking out under the chin
    P.paws = [P.muzzle[0] + V(-.02, -rm * 1.2), P.muzzle[0] + V(-.12, -rm * 1.3)]
    kind, frac, carry = C["tail"]
    pts = []
    for i in range(9):
        t = math.radians(-175 + i * (150 / 8))
        pts.append(c + V(rx * 1.0 * math.cos(t), ry * .95 * math.sin(t)))
    pts = pts + [P.muzzle[0] + V(-.05, -rm * 1.6)]
    P.tail_pts = pts
    prof = {"brush": [.05, .09, .11, .11, .08], "cat": [.035, .033, .03, .03, .028]}.get(kind, [.04, .045, .045, .04,
                                                                                               .03])
    P.tail_w = [float(np.interp(i / (len(pts) - 1), np.linspace(0, 1, 5), prof)) for i in range(len(pts))]
    P.tail_kind = kind
    P.tailroot = pts[0]
    P.X = lambda p: p
    return P


def build_loaf(C, pose="crouch"):
    """a rabbit / hare at rest: the loaf - a compact egg, the haunch round at the back over the long flat hind foot,
    short straight forelegs, the head up on a short neck, the long ears up (research 16 / animal-098: a rabbit rests
    as a loaf). pose "upright" = alert, sitting up on the haunches"""
    P = Plan()
    P.C, P.pose, P.gait = C, "crouch", "crouch"
    T = _trunk(C)
    up = pose == "upright"
    a = 35 if up else 0
    c0 = V(-.2, .1)

    def Q(u, v):
        return rot(V(u, v), c0, a)
    T.update(dict(d=.7, B=1.0, cr=.9, uc=.42, ub=-.78))
    P.T = T
    P.Hd = C["head"]
    P.chest_o = (Q(.12, .52), .34, .42)
    P.hip_o = (V(-.35, .44), .43, .45)
    for k, (u, v) in dict(withers=(.15, .9), back=(-.1, .97), loin=(-.35, .95), croup=(-.58, .82),
                          tailroot=(-.76, .5), buttock=(-.78, .32), flank=(-.4, .06), belly=(-.05, .05),
                          brisket=(.2, .14), chest=(.42, .45), neck_front=(.38, .62)).items():
        setattr(P, k, Q(u, v) if k in ("withers", "back", "chest", "neck_front", "brisket") else V(u, v))
    P.pitch = P.pitch_r = P.pitch_f = 0
    P.pitch_full = 0
    P.off, P.piv = V(0, 0), V(0, 0)
    P.X = lambda p: p
    legs = {}
    fr = Q(.3, .45)
    for k, du in (("fn", 0.0), ("ff", .05)):
        j = [fr + V(du, 0), V(fr[0] + du + .02, .24), V(fr[0] + du + .03, .1), V(fr[0] + du + .04, .04),
             V(fr[0] + du + .12, 0)]
        legs[k] = dict(j=j, near=k == "fn", fore=True, L=[.2, .14, .06, .08], short=0.0, planted=True)
    for k, du in (("hn", 0.0), ("hf", .04)):
        j = [V(-.35 + du, .4), V(-.12 + du, .24), V(-.6 + du, .05), V(-.22 + du, .025), V(-.05 + du, 0)]
        legs[k] = dict(j=j, near=k == "hn", fore=False, L=[.3, .5, .38, .17], short=0.0, planted=True)
    P.legs = legs
    _neck_head(P, C, T, "crouch" if not up else "upright_rabbit")
    P.tail_pts = [P.tailroot]
    P.tail_w = [C["tail"][1] * .9]
    P.tail_kind = "pom"
    return P


# ================================================================================================ coat
def coat_of(C, inst):
    """the coat with the prompt colour (a named colour owns the coat: markings that would fight it go)"""
    coat = dict(C["coat"])
    col = getattr(inst, "color", None)
    if not col and getattr(inst, "hair", None):
        col = {"red": "orange", "blonde": "golden", "brown": "brown", "black": "black", "white": "white",
               "gray": "gray", "orange": "orange"}.get(inst.hair)
        inst.color = col
    if col:
        from ..kit import color_of
        c = tuple(float(v) for v in color_of(inst))
        lc = .3 * c[0] + .59 * c[1] + .11 * c[2]
        if not getattr(inst, "color_explicit", True):
            coat["base"] = c
            return coat
        coat["base"] = c
        for k in ("patches", "spots", "saddle", "stripes_off"):
            if k in coat and k != "stripes":
                coat[k] = None
        if coat.get("stripes") is not None and C["name"] not in ("tiger", "zebra"):
            coat["stripes"] = None if lc < 70 else tuple(v * .62 for v in c)
        if coat.get("belly"):
            coat["belly"] = tuple(c[i] * .55 + coat["belly"][i] * .45 for i in range(3)) if lc > 60 else \
                tuple(c[i] * .8 + coat["belly"][i] * .2 for i in range(3))
        if lc < 60 and coat.get("mane"):
            coat["mane"] = (20, 18, 20)
        if lc > 200 and coat.get("points"):
            coat["points"] = None
        if lc > 185 and coat.get("mane"):
            # a white / grey horse: mane and tail a little darker than the coat, never black
            coat["mane"] = tuple(c[i] * .78 + (150, 150, 156)[i] * .22 for i in range(3))
            coat["hoof"] = (90, 84, 80)
        if lc < 70 and coat.get("points"):
            coat["points"] = None
    return coat


# ================================================================================================ drawing
def draw(cv, ctx, inst):
    """draw the animal into the canvas. False = not ours (the old drawer takes over)"""
    name = canon.lookup(inst.concept, getattr(inst, "word", ""))
    if name is None or name not in canon.R:
        return False
    if not K.on("c2d_" + name.replace(" ", "_")):
        return False
    style = K.style_of(ctx, cv)
    sc = getattr(ctx, "scene", None) or {}
    if name == "calf" and isinstance(sc, dict):
        # "an elephant with her calf": the young of the animal it goes with, not a cow calf
        others = [e.get("concept") for e in sc.get("entities", []) if isinstance(e, dict)]
        if "elephant" in others:
            name = "calf elephant"
    text = sc.get("text", "") if isinstance(sc, dict) else ""
    seed = (getattr(inst, "k", 0) or 0) * 131 + int(((sc.get("_director") or {}).get("seed", 0)) if isinstance(sc, dict) else 0)
    C = canon.resolve(name, seed, cute=(style == "cartoon"))
    pose = pose_of(inst, C, text)
    # scale from the STANDING animal (a lying animal keeps its body size); detail tier from it
    Ps = build_loaf(C) if name == "rabbit" else build_plan(C, "stand")
    top = max(Ps.poll[1] + C["head_shape"]["skull"] * C["head"] * .2, 1.0) + .05
    u0s, u1s = _uext(Ps)
    s = inst.h / max(top, 1e-3)
    bw = getattr(inst, "w", None) or inst.h * inst.info.get("aspect", 1.3)
    s = min(s, bw * .98 / max(u1s - u0s, 1e-3))
    if s < 6:
        return False
    tr = K.tier(s)
    if tr <= 1 and style != "cartoon":
        # animal-079: small animals carry a bigger head (+0.05-0.1 W), bigger ears and tail
        C["head"] *= 1.12 if tr == 1 else 1.22
        C["tail"] = (C["tail"][0], C["tail"][1] * 1.1, C["tail"][2])
    elif s < 64 and style != "cartoon" and C["legs"] == "digi":
        # research 20 A6: under ~64 px withers the head is pushed up a little (+0.03-0.05 W) so the face reads
        C["head"] *= 1.08
    if s < 100:
        # animal-078: at 80-200 px the ears and tail are exaggerated 1.1-1.2x (they carry the species read)
        k_, ln_, an_ = C["ears"]
        C["ears"] = (k_, ln_ * 1.15, an_)
    if name == "rabbit" and pose in ("crouch", "stand", "sit", "lie", "upright", "curl", "lie_sleep"):
        P = build_loaf(C, "upright" if pose == "upright" else "crouch")
        pose = P.pose
    else:
        P = build_curl(C) if pose == "curl" else build_plan(C, pose)
    import os as _os
    if _os.environ.get("C2D_DEBUG"):
        print("c2d", name, pose, getattr(inst, "pose", None), (getattr(inst, "attrs", None) or {}), "box", inst.x, inst.y, inst.w, inst.h, "cv", cv.w, cv.h, "s", s, "ext", _uext(Ps))
    f = -1 if getattr(inst, "facing", "right") == "left" else 1
    ground = float(inst.y)
    clip = getattr(cv, "clip_y", None)
    if clip is not None and pose in ("lie", "lie_sleep", "side", "curl", "sit", "howl", "crouch"):
        ground = float(clip)
    u0, u1 = _uext(P)
    if (u1 - u0) * s > bw * 1.15:
        # a stretched pose (gallop, side lying) still fits its box (and so the frame)
        s = bw * 1.15 / (u1 - u0)
    cx = (u0 + u1) * .5
    ox = float(inst.x) - f * cx * s

    def S(p):
        return (ox + f * p[0] * s, ground - p[1] * s)
    coat = coat_of(C, inst)
    render(cv, ctx, inst, C, P, S, s, f, style, coat, tr, ground)
    # landmarks for critic13 (canvas px)
    try:
        lm = {"kind": "quad", "species": name, "pose": pose, "facing": int(f), "wh_px": float(s), "ground": float(ground),
              "res": [int(cv.w), int(cv.h)],
              "pts": {k: list(map(float, S(getattr(P, k)))) for k in ("nose", "eye", "poll", "withers", "croup",
                                                                     "tailroot") if hasattr(P, k)},
              "legs": {k: [list(map(float, S(q))) for q in L["j"]] for k, L in P.legs.items()}}
        for k in ("chest", "buttock", "brisket", "belly"):
            if hasattr(P, k):
                lm["pts"][k] = list(map(float, S(getattr(P, k))))
        inst.c2d = lm
    except Exception:
        pass
    inst.form_skip = not (style == "pixel" and K.on("c2d_pxlight", "0"))
    return True


def _uext(P):
    us = [P.poll[0], P.nose[0], P.croup[0]] + [p[0] for p in P.tail_pts]
    for L in P.legs.values():
        us += [p[0] for p in L["j"]]
    if hasattr(P, "buttock"):
        us.append(P.buttock[0])
    if hasattr(P, "ring"):
        c, rx, ry = P.ring
        us += [c[0] - rx, c[0] + rx]
    return min(us) - .05, max(us) + .05


def _shade_fields(L2, A, groups, kpx, style, far=False, under=None):
    """designed value families for one layer: A albedo HxWx3; groups = mask whose shape makes the bands (the whole
    form, not the occluded piece); kpx = band width px. Returns rgb, normal"""
    l = L2.l2
    m = groups
    sh = K.shadow_band(m, l, kpx)
    sh = np.maximum(sh, K.shadow_band(m, (0.0, -1.0), kpx * .55) * .85)    # the under planes face the ground
    lt = K.lit_band(m, l, kpx * .45)
    if under is not None:
        sh = np.maximum(sh, under)
        under = None
    if style != "pixel":
        sh = K.blur(sh, max(.5, kpx * .12))
        lt = K.blur(lt, max(.5, kpx * .12))
    else:
        sh = (sh > .45).astype(np.float32)
        lt = (lt > .5).astype(np.float32)
    if under is not None:
        sh = np.maximum(sh, under)
    if far:
        sh = np.clip(sh * .6 + .45, 0, 1)
    lit, loc, shd = L2.families(A)
    if style == "pixel" and _PXL[0]:
        # pixel art: the one-light pass (formlight cel bands, contact) lights the drawn albedo from the designed
        # normals below, so the colour stays the local colour (far parts one value step down)
        lit, loc, shd = A * 1.0, A * 1.0, A * .78
        # line media hatch the darks themselves: keep the shadow family a step lighter and the coat a step higher
        # in value so a mid-value coat does not fill in solid black (the line renderers threshold value)
        lit, loc, shd = lit * .8 + 51, loc * .8 + 51, (loc * .55 + shd * .45) * .8 + 51
    t_l = (lt * (1 - sh))[..., None]
    t_s = sh[..., None]
    rgb = loc * (1 - t_s - t_l) + lit * t_l + shd * t_s
    if far:
        rgb = rgb * .86
    nrm = (L2.n_loc[None, None, :] * (1 - t_s - t_l) + L2.n_lit * t_l + L2.n_sh * t_s)
    return rgb, nrm


def render(cv, ctx, inst, C, P, S, s, f, style, coat, tr, ground):
    _CRISP[0] = style == "pixel"
    _PXL[0] = style == "pixel" and K.on("c2d_pxlight", "0")
    # ---- the box (canvas px) holding every landmark, padded
    pts = [S(p) for p in (P.poll, P.nose, P.withers, P.croup)] + [S(p) for p in P.tail_pts]
    for L in P.legs.values():
        pts += [S(q) for q in L["j"]]
    if hasattr(P, "ring"):
        c, rx, ry = P.ring
        pts += [S(c + V(dx, dy)) for dx in (-rx, rx) for dy in (-ry, ry)]
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    pad = int(s * .9) + 4
    x0, y0 = int(math.floor(min(xs))) - pad, int(math.floor(min(ys))) - pad
    x1, y1 = int(math.ceil(max(xs))) + pad, int(math.ceil(max(ys))) + int(s * .2) + 4
    x0, y0 = max(x0, -cv.w), max(y0, -cv.h)
    x1, y1 = min(x1, 2 * cv.w), min(y1, 2 * cv.h)
    w, h = x1 - x0, y1 - y0
    if w <= 2 or h <= 2:
        return
    ss = 1 if style == "pixel" and s > 40 else 3 if s < 60 else 2
    if style == "pixel":
        ss = 2
    L2 = K.Light2D(ctx)
    Hd = P.Hd
    d = P.T["d"]
    gy, gx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    # local coordinates of every pixel (W units), for marks that move with the animal
    U = (gx - (S(V(0, 0))[0])) * f / s
    Vv = (ground - gy) / s

    def R_():
        return K.Raster(x0, y0, w, h, ss)

    def SP(p):
        return S(p)
    acc = np.zeros((h, w, 3), np.float32)
    alpha = np.zeros((h, w), np.float32)
    part = np.zeros((h, w), np.int16)
    zb = np.zeros((h, w), np.float32)
    nb = np.zeros((h, w, 3), np.float32)
    fd = np.zeros((h, w, 2), np.float32)
    base = np.array(coat["base"], np.float32)
    haze = float(getattr(inst, "haze", 0) or 0)
    hzc = np.array(getattr(ctx, "haze_color", (200, 220, 240)), np.float32)

    body_rgb = [None, None, None]

    def put(m, rgb, nrm, pid, z, fdir=None, line=None, noline=None):
        nonlocal acc, alpha
        if line is not None:
            # an overlap line where this near form lies over a far one (the illustrator's overlap line), not where
            # it grows out of its own body mass
            ol = K.edge_in(m, 1) * (alpha > .5) * line
            if noline is not None:
                ol = ol * (noline < .5)
        a = m[..., None]
        acc = acc * (1 - a) + rgb * a
        if line is not None:
            acc = acc * (1 - ol[..., None] * .45)
        top = m >= .5
        part[top] = pid
        zb[top] = z
        nb[top] = nrm[top] if nrm.ndim == 3 else nrm
        if fdir is not None:
            fd[top] = fdir
        alpha = alpha + m * (1 - alpha)

    def leg_mask(L, fore):
        """the leg as an illustrator draws it: a FRONT edge and a BACK edge offset from the joint chain by per-joint
        widths (elbow point and forearm, flat knee, thin cannon with the tendon behind, fetlock knob; the hind leg's
        gaskin wedge from the stifle and the hamstring line down to the point of the hock) - the zig-zag of the
        chain shows in both edges (animal-024, copy_animals A1)"""
        r = R_()
        whole = not L["near"] or P.pose in ("lie", "side", "lie_sleep", "sit", "howl", "crouch")
        poly, foot_poly, paw = _leg_outline(C, L, fore, whole, P, tr)
        r.poly([SP(q) for q in poly])
        if paw is not None:
            c_, rx_, ry_, an_ = paw
            r.ellipse(SP(c_), max(.8, rx_ * s), max(.7, ry_ * s), -f * an_)
        foot = None
        if foot_poly is not None:
            r.poly([SP(q) for q in foot_poly])
            rf = R_()
            rf.poly([SP(q) for q in foot_poly])
            foot = rf.get()
        m = r.get()
        mn = .9 if style == "pixel" else .7
        if C["cannon"] * s < mn:
            # animal-079: a leg is never thinner than ~2 px: thicken a too-thin drawing with its own chain
            r2 = R_()
            j = [SP(q) for q in L["j"]]
            for i in range(0 if whole else 1, 4):
                r2.capsule(j[i], j[i + 1], mn, mn)
            m = np.maximum(m, r2.get())
        return m, foot

    def paint_leg(k, far):
        L = P.legs[k]
        fore = k[0] == "f"
        m, foot = leg_mask(L, fore)
        A = np.broadcast_to(base, (h, w, 3)).copy()
        lc = coat.get("legs")
        if lc is not None:
            A[:] = lc
        j = [SP(q) for q in L["j"]]
        # points / stockings: the lower leg from just above the carpus / hock (animal-075)
        ptc = coat.get("points")
        if ptc is not None and ("points" in C["marks"] or "stockings" in C["marks"]):
            yb = j[2][1] - (2.5 if "points" in C["marks"] else 6) * s / 60
            if "stockings" in C["marks"]:
                yb = j[1][1] + (j[2][1] - j[1][1]) * .35
            t = _q(np.clip((gy - yb) / max(1.0, s * .04), 0, 1))
            A = A * (1 - t[..., None]) + np.array(ptc, np.float32) * t[..., None]
        if foot is not None:
            hc = np.array(coat.get("hoof", (50, 44, 40)), np.float32)
            A = A * (1 - foot[..., None]) + hc * foot[..., None]
        if "toenails" in C["marks"] and tr >= 2 and L["j"][-1][1] < .05:
            tp = SP(L["j"][-1])
            for dx in (-.06, 0, .06):
                q = (tp[0] + f * (dx + .07) * s, tp[1] - .025 * s)
                tn = np.clip(1 - np.hypot((gx - q[0]) / max(.8, .025 * s), (gy - q[1]) / max(.6, .018 * s)), 0, 1) * 3
                tn = np.clip(tn, 0, 1)
                A = A * (1 - tn[..., None]) + np.array(coat.get("hoof", (170, 160, 150)), np.float32) * tn[..., None]
        if "claws" in C["marks"] and tr >= 2 and L["j"][-1][1] < .05 and fore:
            tp = SP(L["j"][-1])
            for dx in (-.04, 0, .04):
                q = (tp[0] + f * (dx + .1) * s, tp[1] - .01 * s)
                cl = np.clip(1 - np.hypot((gx - q[0]) / max(.6, .012 * s), (gy - q[1]) / max(.6, .03 * s)), 0, 1) * 3
                cl = np.clip(cl, 0, 1)
                A = A * (1 - cl[..., None]) + np.array(coat.get("claw", (210, 200, 180)), np.float32) * cl[..., None]
        if "panda" in C["marks"]:
            A[:] = coat.get("patch", (30, 28, 30))
        kpx = max(1.0, _leg_radii(C, fore, s, tr, style)[2] * 1.3)
        # under the body the top of the leg sits in the body's cast shadow
        bel = SP(P.belly)[1] if hasattr(P, "belly") else 0
        under = np.clip(1 - (gy - bel) / max(2.0, s * .14), 0, 1) * .75 if P.pose not in ("lie", "side", "sit") else None
        rgb, nrm = _shade_fields(L2, A, m, kpx, style, far=far, under=under)
        if not far and body_rgb[0] is not None:
            # where the near leg comes out of the body it takes the body's value field (no 'trousers' seam)
            bel = SP(P.belly)[1] if hasattr(P, "belly") else 0
            wb = (np.clip((bel - gy) / max(2.0, s * .1), 0, 1) * (body_rgb[2] > .5))[..., None]
            rgb = rgb * (1 - wb) + body_rgb[0] * wb
            nrm = nrm * (1 - wb) + body_rgb[1] * wb
        z = 2.0 if far else 30.0
        put(m, rgb, nrm, PART["leg"], z, fdir=np.array([0, 1.0]), line=None if far else 1.0,
            noline=body_rgb[2] if (not far and body_rgb[2] is not None) else None)

    # ---- contact shadows: every planted foot + a soft body shadow (animal-085), on the ground, not the animal
    _contact(cv, ctx, P, S, s, f, style, ground)
    # ---- far legs
    for k in ("hf", "ff"):
        if k in P.legs:
            paint_leg(k, True)
    # far ear / horn / antler behind the head
    hm_far = _ears(C, P, SP, s, R_, far=True)
    # ---- tail
    def paint_tail(line=None):
        tm = _tail_mask(P, SP, s, R_, C)
        if tm is not None:
            A = np.broadcast_to(base, (h, w, 3)).copy()
            if coat.get("mane") is not None and C["tail"][0] in ("hair",):
                A[:] = coat["mane"]
            if "tail_tip" in C["marks"] and coat.get("tip") is not None:
                tip = _tail_tip_mask(P, SP, s, R_, .7)
                A = A * (1 - tip[..., None]) + np.array(coat["tip"], np.float32) * tip[..., None]
            if C["tail"][0] in ("tuft", "tuftc"):
                tc = np.array(coat.get("tuft", coat.get("mane") or tuple(v * .45 for v in coat["base"])), np.float32)
                tip = _tail_tip_mask(P, SP, s, R_, .78)
                A = A * (1 - tip[..., None]) + tc * tip[..., None]
            if C["tail"][0] == "flag" or "tail_white" in C["marks"]:
                A[:] = coat.get("tail", coat.get("rump", (240, 236, 228)))
            if coat.get("stripes") is not None and C["name"] in ("tiger", "cat", "kitten", "zebra"):
                bands = (np.sin((gx + gy) / max(1.5, s * .05)) > .45).astype(np.float32) * tm
                A = A * (1 - bands[..., None]) + np.array(coat["stripes"], np.float32) * bands[..., None]
            rgb, nrm = _shade_fields(L2, A, tm, max(1.0, s * .03), style)
            put(tm, rgb, nrm, PART["tail"], 10.0, fdir=np.array([-f * 1.0, 0]), line=line)

    if P.pose != "curl":
        paint_tail()
    # ---- body: trunk + neck as ONE form (chest oval, hip oval, barrel; neck crest arc + throat)
    bm, nm = _body_masks(P, C, SP, s, f, R_)
    body = np.maximum(bm, nm)
    A = _body_albedo(C, P, coat, gx, gy, U, Vv, s, f, SP, R_, body, tr, style)
    kb = max(1.2, d * s * (.42 if style == "pixel" else .32))     # pixel art: a bolder 3-tone split
    rgb, nrm = _shade_fields(L2, A, body, kb, style)
    if C["fur"] == "wool":
        wm = _wool_mask(P, C, SP, s, f, R_, tr)
        body = np.maximum(body, wm)
        Aw = np.broadcast_to(np.array(coat["base"], np.float32), (h, w, 3)).copy()
        if tr >= 2:
            curl = K.vnoise(gx, gy, max(1.5, s * .04), 3)
            Aw = Aw * (.9 + .16 * curl[..., None])
        rgb2, nrm2 = _shade_fields(L2, Aw, wm, max(1.2, d * s * .3), style)
        rgb = rgb * (1 - wm[..., None]) + rgb2 * wm[..., None]
        nrm = nrm * (1 - wm[..., None]) + nrm2 * wm[..., None]
    if "udder" in C["marks"] and P.pose in ("stand", "walk", "graze", "trot"):
        um = _udder(P, SP, s, R_)
        uc = np.array(coat.get("udder", (230, 170, 168)), np.float32)
        urgb, unrm = _shade_fields(L2, np.broadcast_to(uc, (h, w, 3)).copy(), um, max(1, s * .03), style)
        put(um, urgb, unrm, PART["belly"], 12.0)
    body_rgb[0], body_rgb[1], body_rgb[2] = rgb, nrm, body
    put(body, rgb, nrm, PART["body"], 15.0, fdir=np.array([-f * 1.0, 0]))
    if P.pose == "curl":
        # the curl reads by its overlaps: the haunch over the flank, the tail round the front, the head on top
        c_, rx_, ry_ = P.ring
        r = R_()
        r.ellipse(SP(c_ + V(-rx_ * .38, ry_ * .05)), rx_ * .55 * s, ry_ * .85 * s)
        hmk = r.get()
        rgb2, nrm2 = _shade_fields(L2, A, hmk, kb * .8, style)
        put(hmk, rgb2, nrm2, PART["body"], 16.0, line=.7)
        paint_tail(line=.8)
    # ---- mane (horse crest, lion mane), over the neck under the head
    mm = _mane_mask(P, C, SP, s, f, R_, tr)
    if mm is not None:
        mc = np.array(coat.get("mane") or tuple(v * .5 for v in coat["base"]), np.float32)
        A = np.broadcast_to(mc, (h, w, 3)).copy()
        if "lion_mane" in C["marks"]:
            # the mane lighter (coat colour) round the face, darker toward its edge and down the chest
            sc_ = SP(P.skull[0])
            dd = np.hypot(gx - sc_[0], gy - sc_[1]) / max(1.0, P.skull[1] * s * 2.2)
            t_ = np.clip(1.2 - dd, 0, 1)[..., None] * .7
            A = A * (1 - t_) + np.array(coat["base"], np.float32) * t_
        if tr >= 3:
            st = K.vnoise(gx * .5, gy * 2.0, max(1.5, s * .025), 5)
            A = A * (.85 + .3 * st[..., None])
        rgb, nrm = _shade_fields(L2, A, mm, max(1.0, s * .06), style)
        put(mm, rgb, nrm, PART["mane"], 18.0, fdir=np.array([0, 1.0]))
    # ---- head (skull + muzzle + jaw hull) and the near ear
    if hm_far is not None:
        # the far ear shows beside the near one (two ears always show unless the head is in pure profile,
        # animal-018), a value step darker
        eb = coat.get("ear_back") if "ear_backs" in C["marks"] else (coat.get("face") or coat["base"])
        if "panda" in C["marks"]:
            eb = coat["patch"]
        A = np.broadcast_to(np.array(eb, np.float32), (h, w, 3)).copy()
        rgb, nrm = _shade_fields(L2, A, hm_far, max(1.0, s * .03), style, far=True)
        put(hm_far, rgb, nrm, PART["ear"], 19.0)
    hm = _head_mask(P, SP, s, R_, C)
    A = _head_albedo(C, P, coat, gx, gy, SP, s, f, R_, hm)
    rgb, nrm = _shade_fields(L2, A, hm, max(1.0, P.skull[1] * s * .5), style)
    put(hm, rgb, nrm, PART["head"], 20.0, fdir=np.array([-f * 1.0, 0]), line=.6)
    _ears(C, P, SP, s, R_, far=False, put=put, L2=L2, coat=coat, style=style, shape=(h, w), gx=gx, gy=gy)
    _horns(C, P, SP, s, f, R_, put, L2, coat, style, (h, w), tr)
    if "collar" in C["marks"] and P.pose not in ("curl",) and s >= 14:
        # a pet dog's collar: a band round the neck behind the jaw (the old drawers' strongest 'dog' cue)
        r = R_()
        a = P.poll * .62 + P.withers * .38 + V(0, .02)
        b = P.throat * .62 + P.neck_front * .38 - V(0, .02)
        r.capsule(SP(a), SP(b), max(.7, .028 * s), max(.7, .028 * s))
        cm = r.get() * np.clip(body_rgb[2] if body_rgb[2] is not None else 1, 0, 1)
        cc = np.array(coat.get("collar", (200, 40, 40)), np.float32)
        crgb, cnrm = _shade_fields(L2, np.broadcast_to(cc, (h, w, 3)).copy(), cm, max(.8, s * .02), style)
        put(cm, crgb, cnrm, 219, 21.0)
    # ---- near legs over the body
    for k in ("hn", "fn"):
        if k in P.legs:
            paint_leg(k, False)
    # ---- features: eye, nostril, mouth (sized for the pixel size)
    acc = _features(acc, alpha, C, P, SP, s, f, style, coat, tr, x0, y0, gx, gy)
    # ---- fur strands, last (animal-072/076): only where the pixels can carry them
    if tr >= 3 and style in ("paint", "plain") and C["fur"] in ("medium", "shaggy"):
        acc = _strands(acc, alpha, part, gx, gy, s, f, C)
    if haze > 0:
        acc = acc * (1 - haze) + hzc * haze
    K.composite(cv, inst, acc, alpha, x0, y0, part=part, z=zb, nrm=nb, fdir=fd, crisp=(style == "pixel"))


# per-joint (front, back) half-widths of the leg in W, before the species scale: root, elbow / stifle, mid upper,
# carpus / hock, mid cannon, fetlock, pastern (research 20 copy_animals leg widths: forearm 15-20, cannon 7-9 per
# 100 px W; joints 1.2-1.4x the cannon; Cuyer: the elbow point and the point of the hock stand out behind)
LEGW = {
    ("ungul", "f"): [(.1, .1), (.075, .1), (.055, .045), (.04, .038), (.026, .03), (.03, .042), (.026, .03)],
    ("ungul", "h"): [(.12, .16), (.05, .2), (.05, .09), (.04, .07), (.026, .034), (.03, .042), (.026, .03)],
    ("digi", "f"): [(.09, .09), (.07, .085), (.05, .04), (.036, .032), (.03, .028), (.03, .03), (.028, .028)],
    ("digi", "h"): [(.11, .14), (.05, .17), (.05, .08), (.035, .05), (.028, .03), (.028, .03), (.026, .026)],
    ("planti", "f"): [(.13, .13), (.11, .12), (.1, .09), (.09, .08), (.085, .08), (.08, .08), (.08, .08)],
    ("planti", "h"): [(.14, .16), (.1, .17), (.1, .12), (.09, .09), (.08, .08), (.07, .07), (.07, .07)],
    ("pillar", "f"): [(.13, .13), (.12, .12), (.11, .1), (.1, .095), (.1, .095), (.105, .1), (.11, .105)],
    ("pillar", "h"): [(.14, .15), (.12, .14), (.11, .11), (.1, .1), (.1, .095), (.105, .1), (.11, .105)],
}
_REF = {"ungul": (.085, .036), "digi": (.07, .042), "planti": (.135, .105), "pillar": (.115, .1)}


def _leg_outline(C, L, fore, whole, P, tr):
    """(outline polygon, hoof polygon or None, paw ellipse or None) of one leg in local W units"""
    typ = C["legs"]
    j = [np.asarray(q, float) for q in L["j"]]
    W_ = LEGW[(typ, "f" if fore else "h")]
    fa0, cn0 = _REF[typ]
    ku, kl = C["fore"] / fa0, C["cannon"] / cn0
    # the chain with two shaping points: mid upper (elbow -> carpus) and mid cannon (carpus -> fetlock)
    pts = [j[0], j[1], j[1] * .5 + j[2] * .5, j[2], j[2] * .5 + j[3] * .5, j[3], j[3] * .45 + j[4] * .55]
    ks = [ku, ku, (ku + kl) * .5, kl, kl, kl, kl]
    n = len(pts)
    fronts, backs = [], []
    for i in range(n):
        a = pts[max(i - 1, 0)]
        b = pts[min(i + 1, n - 1)]
        d = b - a
        dn = np.linalg.norm(d) + 1e-9
        nf = np.array([-d[1], d[0]]) / dn          # down -> (+1, 0): the anatomical front
        wf, wb = W_[i]
        fronts.append(pts[i] + nf * wf * ks[i])
        backs.append(pts[i] - nf * wb * ks[i])
    if not fore and typ != "planti" and hasattr(P, "buttock") and P.pose not in ("sit", "howl", "lie", "side",
                                                                                 "lie_sleep", "crouch", "curl"):
        # the gaskin wedge: the back edge runs from the hamstring under the point of buttock down to the hock
        T = P.T
        ham = P.X(V(T["ub"] + .05, T["cr"] - .38 * T["d"] - .16))
        backs[1] = ham + (V(.03, 0) if not L["near"] else 0)
        backs[2] = backs[2] * .5 + (ham * .45 + backs[3] * .55) * .5
    i0 = 0 if whole else 1
    if not fore and P.pose in ("sit", "howl") and typ != "planti":
        # sitting: thigh and shank are inside the haunch mass; only the hock, the long foot and the paw show on the
        # ground in front of it (animal-036)
        i0 = 3
    if not whole and i0 == 1:
        # start just inside the body: the leg grows out from under the belly
        fronts[1] = fronts[1] + (j[0] - j[1]) * .25
        backs[1] = backs[1] + (j[0] - j[1]) * .25
    poly = K.spline(fronts[i0:], 4) + K.spline(backs[i0:][::-1], 4)
    foot, paw = None, None
    t, fl = j[4], j[3]
    ax = t - fl
    an = np.linalg.norm(ax) + 1e-9
    if typ == "pillar":
        # an elephant's foot: the pillar ends flat on the ground with toenails (drawn as marks)
        return poly, None, None
    if typ == "ungul":
        # animal-089: the hoof wall at 50-55 deg to the ground, a darker band; flat on the ground when planted
        up = -ax / an
        nf = np.array([up[1], -up[0]])
        if nf[0] < 0 and L.get("planted"):
            nf = -nf
        hw = .036 * kl * (1.15 if C["name"] in ("cow", "bull", "bison", "pig") else 1.0)
        hh = .055 * kl
        top = t + up * hh
        if L.get("planted") or t[1] < .02:
            foot = [t + V(hw * 1.25, 0), t + V(-hw * .95, 0), top - nf * hw * .75, top + nf * hw * .55]
        else:
            foot = [t + nf * hw * 1.1, t - nf * hw * .9, top - nf * hw * .75, top + nf * hw * .55]
    else:
        # a paw: short and flat on the ground, toes forward (animal-025); bigger and clawed on a bear
        ln = max(an * .7, .07 if typ == "digi" else .12)
        c = fl * .35 + t * .65
        ang = math.degrees(math.atan2(ax[1], ax[0]))
        if L.get("planted") or t[1] < .02:
            c = V(t[0] - ln * .25, max(t[1], 0) + .03 * kl)
            ang = 0
        paw = (c, ln * .62, .033 * kl * (1.25 if typ == "planti" else 1.0), ang)
    return poly, foot, paw


def _leg_radii(C, fore, s, tr, style):
    fa, cn = C["fore"], C["cannon"]
    if fore:
        r = [fa * 1.45, fa, cn * 1.25, cn * 1.05, cn * .95]
    else:
        r = [fa * 2.1, fa * 1.25, cn * 1.3, cn * 1.05, cn * .95]
    if C["legs"] == "planti":
        r = [fa * 1.35, fa, cn * 1.05, cn, cn] if fore else [fa * 1.8, fa * 1.15, cn * 1.05, cn, cn]
    out = [v * s for v in r]
    mn = .9 if style == "pixel" else .7          # animal-079: legs at least 2 px wide
    return [max(mn, v) for v in out]


def _contact(cv, ctx, P, S, s, f, style, ground):
    col = (30, 32, 40)
    L = getattr(ctx, "L", None)
    if L is not None:
        col = (L.sky[0] * .2 + 10, L.sky[1] * .2 + 10, L.sky[2] * .24 + 14)
    a0 = .35 if getattr(ctx, "time", "day") != "night" else .2
    old = cv.cur_id
    cv.cur_id = None
    try:
        for k, L_ in P.legs.items():
            t = L_["j"][-1]
            if t[1] < .04:
                X, Y = S(t)
                rw = max(1.2, P.C["cannon"] * s * 2.6)
                cv.ellipse(X + f * rw * .2, ground + .5, rw, max(.8, rw * .3), col, alpha=a0)
        if P.pose in ("lie", "side", "sit", "howl", "curl", "lie_sleep", "crouch"):
            u0, u1 = _uext(P)
            X0, _ = S(V(u0, 0))
            X1, _ = S(V(u1, 0))
            cv.ellipse((X0 + X1) * .5, ground + .5, abs(X1 - X0) * .45, max(1.0, s * .05), col, alpha=a0 * .8)
        elif hasattr(P, "buttock") and min(L_["j"][-1][1] for L_ in P.legs.values()) < .05:
            # the body's own shadow on the ground under the barrel (animal-085: 0.6-0.8 body length wide)
            Xa, _ = S(P.buttock)
            Xb, _ = S(P.chest)
            cv.ellipse((Xa + Xb) * .5, ground + .5, abs(Xb - Xa) * .38, max(1.0, s * .045), col, alpha=a0 * .55)
    finally:
        cv.cur_id = old


def _body_masks(P, C, SP, s, f, R_):
    if P.pose == "curl":
        r = R_()
        c, rx, ry = P.ring
        r.ellipse(SP(c), rx * s, ry * s)
        r.ellipse(SP(c + V(-rx * .35, ry * .1)), rx * .62 * s, ry * 1.02 * s)     # the haunch, a little higher
        nr = R_()
        for q in P.paws:
            nr.ellipse(SP(q), .07 * s, .035 * s)
        return r.get(), nr.get()
    T = P.T
    r = R_()
    (cc, crx, cry), (hc, hrx, hry) = P.chest_o, P.hip_o
    rot_ = -f * P.pitch
    r.ellipse(SP(cc), crx * s, cry * s, -f * P.pitch_f)
    r.ellipse(SP(hc), hrx * s * (C.get("haunch", 1) or 1), hry * s, -f * P.pitch_r)
    top = [P.withers, P.back, P.loin, P.croup, P.tailroot]
    if "hump" in C["marks"]:
        top = [P.X(V(.04, 1.0)), P.X(V(-.08, 1.06)), P.X(V(-.3, 1.0)), P.loin, P.croup, P.tailroot]
    if "hips" in C["marks"]:
        hook = P.X(P.T["croup"] + V(.12, .015))
        top = [P.withers, P.back, P.loin, hook, P.croup, P.tailroot]
    under = [P.buttock, P.flank, P.belly, P.brisket, P.chest]
    poly = K.spline([SP(p) for p in top], 6) + K.spline([SP(p) for p in under], 6)
    r.poly(poly)
    if C["fur"] == "shaggy" and s >= 40:
        # a shaggy coat breaks the silhouette on the underside (animal-072): small tufts hanging from the belly line
        ul = K.spline([SP(p) for p in under[1:4]], 10)
        tl = max(1.2, s * .035)
        rr = C["rng"]
        for i in range(1, len(ul) - 1, 2):
            a, b = np.asarray(ul[i - 1]), np.asarray(ul[i + 1])
            m_ = (a + b) * .5 + np.array([-f * tl * .5, tl * (.4 + .8 * rr.random())])
            r.poly([a, b, m_])
    if P.pose not in ("lie", "side", "lie_sleep", "sit", "howl", "crouch"):
        for k, L in P.legs.items():
            if L["near"]:
                rad = _leg_radii(C, k[0] == "f", s, 3, "plain")
                r.capsule(SP(L["j"][0]), SP(L["j"][1]), rad[0], rad[1])
    bm = r.get()
    # neck: crest arc from the withers to the poll, throat line from the throat to the chest front
    nr = R_()
    W0 = P.withers + (P.X(V(-.06, 1.0)) - P.X(V(0, 1.0)))
    Pl = P.poll
    v = Pl - W0
    Ln = np.linalg.norm(v) + 1e-6
    nrm = np.array([-v[1], v[0]]) / Ln
    if nrm[1] < 0:
        nrm = -nrm
    arch = {"horse": .1, "donkey": .05, "zebra": .08}.get(C["name"], .04)
    crest = [W0 + v * t + nrm * arch * Ln * math.sin(math.pi * t) for t in np.linspace(0, 1, 9)]
    thr = P.throat
    cf = P.neck_front
    mid = (thr + cf) * .5
    vv = cf - thr
    out_ = np.array([vv[1], -vv[0]]) / (np.linalg.norm(vv) + 1e-6)
    if out_[0] < 0:
        out_ = -out_
    sag = .06 if "dewlap" in C["marks"] else .0
    front = [thr, mid + out_ * .05 - np.array([0, sag]), cf]
    inner = [P.X(V(P.T["uc"] - .25, 1 - P.T["d"] * .4)), P.X(V(-.1, .97))]
    poly = [SP(p) for p in crest] + [SP(P.skull[0])] + [SP(p) for p in K.spline(front, 4)] + [SP(p) for p in inner]
    nr.poly(poly)
    # a neck thick enough to carry the head: a tube from the withers region to the head
    nb0 = (W0 + cf) * .5
    nr.capsule(SP(nb0), SP(P.skull[0]), np.linalg.norm(W0 - cf) * .45 * s, P.skull[1] * s * .95)
    return bm, nr.get()


def _body_albedo(C, P, coat, gx, gy, U, Vv, s, f, SP, R_, body, tr, style):
    h, w = body.shape
    base = np.array(coat["base"], np.float32)
    A = np.broadcast_to(base, (h, w, 3)).copy()
    d = P.T["d"]
    # body frame coordinates (undo the trunk pitch and the offset) so marks wrap with the body
    a = math.radians(-(P.pitch_r + P.pitch_f) * .5)
    qu, qv = U - P.off[0] - P.piv[0], Vv - P.off[1] - P.piv[1]
    bu = qu * math.cos(a) - qv * math.sin(a) + P.piv[0]
    bv = qu * math.sin(a) + qv * math.cos(a) + P.piv[1]
    if coat.get("belly") is not None and ("belly_pale" in C["marks"] or C["legs"] != "ungul") and P.pose != "curl":
        # countershading: the belly and the inside of the chest lighter (animal-074)
        t = _q(np.clip((1 - d * .62 - bv) / (d * .18), 0, 1))
        A = A * (1 - t[..., None]) + np.array(coat["belly"], np.float32) * t[..., None]
    if coat.get("saddle") is not None and "saddle" in C["marks"]:
        n = K.vnoise(gx, gy, max(2.0, s * .12), 11) * .12
        t = np.clip((bv - (1 - d * .42) + n) / (d * .08), 0, 1) * np.clip((P.T["uc"] - .02 - bu) / .12, 0, 1) \
            * np.clip((bu - P.T["ub"] - .02) / .1, 0, 1)
        t = _q(t)
        A = A * (1 - t[..., None]) + np.array(coat["saddle"], np.float32) * t[..., None]
    if coat.get("patches") is not None and "patches" in C["marks"]:
        # cow patches: big blobs that wrap the barrel (animal-073 markings follow the form)
        n = K.vnoise(bu * 3.1, bv * 3.1, 1.0, 17 + int(C["rng"].random() * 50))
        n2 = K.vnoise(bu * 7, bv * 7, 1.0, 23)
        t = ((n * .8 + n2 * .2) > .56).astype(np.float32)
        A = A * (1 - t[..., None]) + np.array(coat["patches"], np.float32) * t[..., None]
    if coat.get("spots") is not None and ("spots" in C["marks"] or "rosettes" in C["marks"]):
        if "rosettes" in C["marks"]:
            n = K.vnoise(bu / .07, bv / .07, 1.0, 31)
            t = ((n > .72) & (n < .8)).astype(np.float32)
        else:
            # round spots on a jittered grid (dalmatian, cheetah): dots, not blobs
            cs = .075
            gu, gv = np.floor(bu / cs), np.floor(bv / cs)
            ju = K.hashn(gu, gv, 3) * .6 + .2
            jv = K.hashn(gu, gv, 4) * .6 + .2
            rr = (.18 + .16 * K.hashn(gu, gv, 5)) * cs
            dd = np.hypot(bu - (gu + ju) * cs, bv - (gv + jv) * cs)
            t = ((dd < rr) & (K.hashn(gu, gv, 6) > .25)).astype(np.float32)
        A = A * (1 - t[..., None]) + np.array(coat["spots"], np.float32) * t[..., None]
    if coat.get("stripes") is not None and ("stripes" in C["marks"] or "stripes_tiger" in C["marks"]
                                            or "stripes_tabby" in C["marks"]):
        # stripes: roughly vertical bands that bend with the body, bigger on the rear (animal-073, Hultgren)
        warp = K.vnoise(bu * 4, bv * 4, 1.0, 41) * .5
        per = .11 if "stripes_tiger" in C["marks"] else .085 if "stripes" in C["marks"] else .075
        ph = (bu + warp * .25 + (bv - .5) * .15) / per
        band = np.abs(((ph % 1.0) - .5)) * 2
        thick = .3 if "stripes_tiger" in C["marks"] else .45 if "stripes" in C["marks"] else .22
        if "stripes_tabby" in C["marks"]:
            band = band + (K.vnoise(bu / .05, bv / .05, 1.0, 9) > .62) * 1.0     # broken mackerel stripes
        top_only = (bv > 1 - d * .75) if "stripes_tiger" in C["marks"] else (bv > 0)
        t = ((band < thick) & top_only).astype(np.float32)
        A = A * (1 - t[..., None]) + np.array(coat["stripes"], np.float32) * t[..., None]
    if "rump" in C["marks"] and coat.get("rump") is not None and P.pose != "curl":
        rr = np.hypot((bu - (P.T["ub"] + .06)) / .1, (bv - (P.T["cr"] - .15)) / .14)
        t = np.clip((1 - rr) * 3, 0, 1)
        A = A * (1 - t[..., None]) + np.array(coat["rump"], np.float32) * t[..., None]
    if ("bib" in C["marks"] or "throat_pale" in C["marks"]) and coat.get("mask", coat.get("belly")) is not None \
            and P.pose != "curl":
        bc = np.array(coat.get("mask") or coat.get("belly"), np.float32)
        # the bib: the throat and the front of the chest (fox, animal-055; deer throat patch)
        r = R_()
        a, b = P.throat - P.n * .02, P.chest + V(-.04, -.12)
        if "throat_pale" in C["marks"]:
            b = a * .6 + b * .4
        if "bib" in C["marks"]:
            r.capsule(SP(a), SP(b), .1 * s, .13 * s)
        else:
            r.capsule(SP(a), SP(a * .6 + b * .4), .045 * s, .035 * s)
        t = r.get()
        A = A * (1 - t[..., None]) + bc * t[..., None]
    if "panda" in C["marks"]:
        t = ((bu > P.T["uc"] - .42) & (bu < P.T["uc"] - .12)).astype(np.float32)
        A = A * (1 - t[..., None]) + np.array(coat["patch"], np.float32) * t[..., None]
    if "fawn_spots" in C["marks"]:
        n = K.vnoise(bu / .05, bv / .05, 1.0, 7)
        t = ((n > .8) & (bv > 1 - d * .6)).astype(np.float32)
        A = A * (1 - t[..., None]) + np.array((244, 238, 226), np.float32) * t[..., None]
    if "shag_front" in C["marks"] and coat.get("front") is not None:
        t = np.clip((bu - (P.T["uc"] - .55)) / .1, 0, 1)
        A = A * (1 - t[..., None]) + np.array(coat["front"], np.float32) * t[..., None]
    return A


def _wool_mask(P, C, SP, s, f, R_, tr):
    """sheep / poodle wool: an oval mass 1.4-1.6x as long as deep with a scalloped edge (6-10 bumps at 128 px),
    hanging to 0.45-0.5 W above the ground (animal-053)"""
    r = R_()
    T = P.T
    d = T["d"]
    c0 = P.X(V((T["uc"] + T["ub"]) * .5 - .02, 1 - d * .45))
    rx = (T["uc"] - T["ub"]) * .55 + .06
    ry = d * .62 + .02
    nb = 10 if tr >= 3 else 8 if tr >= 2 else 0
    r.ellipse(SP(c0), rx * s, ry * s, -f * P.pitch)
    if nb:
        for i in range(nb * 2):
            t = 2 * math.pi * i / (nb * 2)
            p = c0 + V(rx * math.cos(t), ry * math.sin(t))
            r.circle(SP(p), max(1.0, (ry * .28) * s))
    # the wool runs up the neck to behind the head
    r.capsule(SP(c0 + V(rx * .55, ry * .3)), SP(P.skull[0] - P.e * P.skull[1] * .6), ry * s * .6, P.skull[1] * s * 1.1)
    return r.get()


def _udder(P, SP, s, R_):
    r = R_()
    T = P.T
    c = P.X(V(T["ub"] + .36, 1 - T["d"] - .05))
    r.ellipse(SP(c), .08 * s, .06 * s)
    for dx in (-.04, .03):
        r.capsule(SP(c + V(dx, -.03)), SP(c + V(dx, -.08)), max(.6, .012 * s), max(.5, .01 * s))
    return r.get()


def _mane_mask(P, C, SP, s, f, R_, tr):
    if P.pose == "curl":
        return None
    W0 = P.withers + V(-.04, .0)
    Pl = P.poll
    if "lion_mane" in C["marks"]:
        # the mane is a shaggy mass framing the face, down the neck to the chest and tapering back over the withers
        # (animal-098): a ring of overlapping locks round the head + the neck mass
        r = R_()
        sk, rs = P.skull
        c = sk - P.e * rs * .45 - P.n * rs * .15
        R0 = rs * 1.9
        rng = C["rng"]
        nb = 18
        for i in range(nb):
            t = 2 * math.pi * i / nb
            rr = R0 * (.78 + .12 * rng.random())
            r.circle(SP(c + V(math.cos(t) * rr, math.sin(t) * rr)), R0 * s * (.36 + .1 * rng.random()))
        r.circle(SP(c), R0 * s * .9)
        r.capsule(SP(c), SP(P.neck_front + V(-.04, -.06)), R0 * s * .85, R0 * s * .5)
        r.capsule(SP(c), SP(W0 + V(-.12, -.04)), R0 * s * .8, R0 * s * .25)
        return r.get()
    if not any(k in C["marks"] for k in ("mane", "mane_short", "mane_throat")):
        return None
    r = R_()
    v = Pl - W0
    Ln = np.linalg.norm(v) + 1e-6
    nrm = np.array([-v[1], v[0]]) / Ln
    if nrm[1] < 0:
        nrm = -nrm
    if "mane_throat" in C["marks"]:
        th = P.throat
        r.capsule(SP(th), SP(P.neck_front), .08 * s, .1 * s)
        return r.get()
    short = "mane_short" in C["marks"]
    wd = (.05 if short else .075)
    arch = .1 if C["name"] == "horse" else .05
    outer, inner = [], []
    n = 10
    for i in range(n + 1):
        t = i / n
        base = W0 + v * t + nrm * arch * Ln * math.sin(math.pi * t)
        jag = (.35 if (i % 2 and tr >= 2 and not short) else 0) * wd
        outer.append(base + nrm * (wd + jag) * (1 - .4 * t) - (np.array([0, wd * .4]) if not short else 0))
        inner.append(base - nrm * wd * .45)
    if not short:
        # the horse mane falls on the near side of the crest: hanging strands
        for i in range(n + 1):
            outer[i] = outer[i] - np.array([0, .0])
    r.poly([SP(p) for p in outer] + [SP(p) for p in inner[::-1]])
    if not short:
        # forelock between the ears
        fl = P.poll + P.e * .12 * P.Hd
        r.capsule(SP(P.poll), SP(fl - P.n * .1 * P.Hd), .035 * s, .02 * s)
    return r.get()


def _head_mask(P, SP, s, R_, C):
    r = R_()
    (sc, rs), (mc, rm), (jc, rj) = P.skull, P.muzzle, P.jaw
    r.circle(SP(sc), rs * s)
    r.capsule(SP(sc), SP(mc), rs * s * .92, rm * s)
    r.capsule(SP(jc), SP(mc), rj * s, rm * s * .95)
    r.circle(SP(jc), rj * s)
    r.capsule(SP(sc), SP(jc), rs * s * .9, rj * s)
    if "snout" in C["marks"]:
        tip = P.nose + P.e * rm * .3
        r.capsule(SP(mc), SP(tip), rm * s, rm * s * 1.05)
    if "trunk" in C["marks"]:
        # the trunk hangs from the muzzle almost to the ground, tapering, the tip curling forward
        M = P.muzzle[0]
        rm = P.muzzle[1]
        lo = max(.08, M[1] - P.Hd * 1.5)
        pts = [M, M + V(.03, -(M[1] - lo) * .35), M + V(.05, -(M[1] - lo) * .7), V(M[0] + .08, lo + .02),
               V(M[0] + .13, lo + .05)]
        if P.pose in ("lie", "lie_sleep", "sit"):
            pts = [M, M + V(.08, -.08), M + V(.18, -.12), M + V(.26, -.1)]
        r.tube([SP(q) for q in pts], [rm * s * 1.05, rm * s * .8, rm * s * .62, rm * s * .48, rm * s * .4])
    if "beard" in C["marks"]:
        b0 = P.jaw[0] + P.e * P.Hd * .35 - P.n * rj * .7
        r.poly([SP(b0), SP(b0 + P.e * .12 * P.Hd), SP(b0 - P.n * .28 * P.Hd + P.e * .02 * P.Hd)])
    return r.get()


def _head_albedo(C, P, coat, gx, gy, SP, s, f, R_, hm):
    h, w = hm.shape
    base = coat.get("face") or coat["base"]
    A = np.broadcast_to(np.array(base, np.float32), (h, w, 3)).copy()
    mz = coat.get("muzzle")
    if mz is not None and any(k in C["marks"] for k in ("muzzle_pale", "muzzle_pink", "mask_pale", "panda")) \
            or (mz is not None and C["legs"] == "planti"):
        r = R_()
        mc, rm = P.muzzle
        r.circle(SP(mc), rm * s * 1.1)
        r.capsule(SP(mc), SP(P.nose), rm * s, rm * s * .8)
        m = r.get()
        A = A * (1 - m[..., None]) + np.array(mz, np.float32) * m[..., None]
    if ("mask_pale" in C["marks"] or "bib" in C["marks"]) and coat.get("mask") is not None:
        # cheeks and the lower jaw pale: the fox / wolf / husky mask
        r = R_()
        jc, rj = P.jaw
        # the pale cheek: the lower half of the jowl running into the throat, the lower lip of the muzzle
        r.capsule(SP(jc - P.n * rj * .35), SP(P.throat), rj * s * .8, rj * s * .8)
        m = r.get()
        A = A * (1 - m[..., None]) + np.array(coat["mask"], np.float32) * m[..., None]
    if "stripes_tiger" in C["marks"] and coat.get("stripes") is not None:
        sc, rs = P.skull
        c = SP(sc)
        band = (np.abs(np.sin((gx - c[0]) / max(1.0, rs * s * .35))) > .85) & (gy < c[1])
        A = A * (1 - band[..., None]) + np.array(coat["stripes"], np.float32) * band[..., None]
    if "panda" in C["marks"]:
        r = R_()
        r.ellipse(SP(P.eye), P.Hd * .13 * s, P.Hd * .09 * s, -f * 30)
        m = r.get()
        A = A * (1 - m[..., None]) + np.array(coat["patch"], np.float32) * m[..., None]
    if "mask_bandit" in C["marks"]:
        r = R_()
        r.capsule(SP(P.eye - P.e * .1 * P.Hd), SP(P.eye + P.e * .12 * P.Hd), P.Hd * .1 * s, P.Hd * .07 * s)
        m = r.get()
        A = A * (1 - m[..., None]) + np.array(coat["mask"], np.float32) * m[..., None]
    if "snout" in C["marks"]:
        r = R_()
        tip = P.nose + P.e * P.muzzle[1] * .3
        ang_ = math.degrees(math.atan2(P.e[1], P.e[0]))
        r.ellipse(SP(tip), P.muzzle[1] * s * .32, P.muzzle[1] * s * 1.05, -f * ang_)
        m = r.get()
        A = A * (1 - m[..., None]) + np.array(coat.get("nose", (220, 140, 140)), np.float32) * .78 * m[..., None]
        for dn in (.35, -.35):
            q = SP(tip + P.n * P.muzzle[1] * dn)
            nm = np.clip((1 - np.hypot(gx - q[0], gy - q[1]) / max(.6, P.muzzle[1] * s * .2)) * 3, 0, 1) * m
            A = A * (1 - nm[..., None] * .8) + np.array((110, 60, 60), np.float32) * nm[..., None] * .8
    return A


def _ear_polys(C, P, far):
    kind, ln, back = C["ears"]
    Hd = P.Hd
    L = ln * Hd
    n, e = P.n, P.e
    b = P.ear_base + (e * .14 * Hd if far else 0)
    if kind == "elephant":
        if far:
            return [("poly", [b + n * .08 * Hd, b - e * .25 * L + n * .1 * Hd, b - e * .2 * L - n * .3 * L])]
        q = [b + e * .05 * L + n * .06 * Hd, b - e * .45 * L + n * .1 * Hd, b - e * .75 * L - n * .25 * L,
             b - e * .7 * L - n * .75 * L, b - e * .4 * L - n * 1.05 * L, b - e * .05 * L - n * .85 * L,
             b + e * .1 * L - n * .4 * L]
        return [("poly", K.spline(q, 4, closed=True))]
    if kind in ("horse", "prick", "cat", "deer", "long", "rabbit", "round"):
        tilt = math.radians(back + ((22 if kind in ("rabbit", "long", "deer") else 8) if far else 0))
        dirn = n * math.cos(tilt) - e * math.sin(tilt)
        wd = {"horse": .13, "prick": .17, "cat": .2, "deer": .2, "long": .15, "rabbit": .16, "round": .13}[kind] * Hd
        side = e * math.cos(tilt) + n * math.sin(tilt)
        tip = b + dirn * L
        if kind == "round":
            return [("circle", b + dirn * L * .4, L * .55)]
        if kind in ("deer", "long", "rabbit"):
            return [("poly", [b - side * wd * .5, b + dirn * L * .5 - side * wd * .62, tip, b + dirn * L * .55 + side * wd * .6,
                              b + side * wd * .5])]
        return [("poly", [b - side * wd * .55, tip, b + side * wd * .55])]
    if kind in ("side", "cow"):
        # horizontal ears out to the side; in profile they point back-out from below the horn line
        dirn = -e * .9 - n * .25
        dirn /= np.linalg.norm(dirn)
        wd = .13 * Hd
        sidev = np.array([-dirn[1], dirn[0]])
        bb = b - n * .08 * Hd
        return [("poly", [bb - sidev * wd * .4, bb + dirn * L * .55 - sidev * wd * .65, bb + dirn * L, bb + dirn * L * .55 + sidev * wd * .6,
                          bb + sidev * wd * .4])]
    if kind in ("drop", "fold", "rose"):
        # a flap hanging beside the skull (dog)
        bb = b - e * .02 * Hd
        if kind == "rose":
            return [("poly", [bb, bb - e * L * .8 + n * .05 * Hd, bb - e * L * .4 - n * .1 * Hd])]
        if kind == "fold":
            return [("poly", [bb, bb + n * L * .35 + e * L * .2, bb + e * L * .55 - n * .05 * Hd])]
        dn = -n * .95 - e * .1
        wd = .2 * Hd
        return [("poly", [bb - e * wd * .4, bb + e * wd * .5, bb + dn * L + e * wd * .35, bb + dn * L * 1.02 - e * wd * .2])]
    if kind == "flop_fwd":
        bb = b - e * .04 * Hd
        return [("poly", [bb - e * .1 * Hd + n * .02 * Hd, bb + n * .22 * Hd + e * .12 * Hd, bb + e * .5 * Hd - n * .14 * Hd,
                          bb + e * .18 * Hd - n * .1 * Hd])]
    return []


def _ears(C, P, SP, s, R_, far, put=None, L2=None, coat=None, style=None, shape=None, gx=None, gy=None):
    if P.pose == "curl" and far:
        return None
    polys = _ear_polys(C, P, far)
    if not polys:
        return None
    r = R_()
    for kind, *a in polys:
        if kind == "poly":
            r.poly([SP(p) for p in a[0]])
        else:
            r.circle(SP(a[0]), a[1] * s)
    m = r.get()
    if put is None:
        # far ear: stored, painted with the head layer below it (darker)
        return m
    h, w = shape
    base = coat.get("face") or coat["base"]
    if "ear_backs" in C["marks"] and coat.get("ear_back") is not None:
        base = coat["ear_back"]
    elif coat.get("ear") is not None:
        base = coat["ear"]
    if "panda" in C["marks"]:
        base = coat["patch"]
    A = np.broadcast_to(np.array(base, np.float32), (h, w, 3)).copy()
    rgb, nrm = _shade_fields(L2, A, m, max(1.0, s * .03), style)
    put(m, rgb, nrm, PART["ear"], 22.0)
    return m


def _horns(C, P, SP, s, f, R_, put, L2, coat, style, shape, tr):
    h, w = shape
    mk = C["marks"]
    Hd = P.Hd
    e, n = P.e, P.n
    top = P.poll + e * .05 * Hd
    hc = np.array(coat.get("horn", (220, 210, 186)), np.float32)
    r = R_()
    any_ = False
    if "horns" in mk and P.pose != "curl":
        # cow horns: out-forward-up from the poll, short (animal-090)
        L = .32 * Hd * (1.4 if C["name"] == "bull" else 1.0)
        a = top + n * .02 * Hd
        b = a + n * L * .55 + e * L * .5
        c = b + n * L * .45 - e * L * .05
        r.tube([SP(a), SP(b), SP(c)], [.055 * Hd * s, .04 * Hd * s, max(.5, .015 * Hd * s)])
        any_ = True
    if "horns_short" in mk:
        a = top
        r.tube([SP(a), SP(a + n * .12 * Hd + e * .08 * Hd)], [.05 * Hd * s, .02 * Hd * s])
        any_ = True
    if "horns_back" in mk:
        a = top + e * .05 * Hd
        pts = [a]
        for i in range(1, 6):
            t = i / 5
            pts.append(a + n * .35 * Hd * math.sin(t * 1.4) - e * .35 * Hd * (1 - math.cos(t * 1.6)))
        r.tube([SP(p) for p in pts], [max(.5, (.06 - .045 * i / 5) * Hd * s) for i in range(6)])
        any_ = True
    if ("antlers" in mk or "antlers_big" in mk or "palmate" in mk) and P.pose != "curl":
        # stag antlers 0.8-1.4 head high, a main beam up and back with tines forward (animal-054, 090)
        big = 1.25 if "antlers_big" in mk else 1.0
        H = (1.1 if "palmate" not in mk else .7) * Hd * big
        a = top - e * .02 * Hd
        beam = [a]
        for i in range(1, 7):
            t = i / 6
            beam.append(a + n * H * t - e * H * .32 * math.sin(t * 2.2) + e * H * .18 * t * t)
        wd = [max(.6, (.045 - .03 * i / 6) * Hd * s) for i in range(7)]
        if "palmate" in mk:
            # moose: a broad palm spreading back and up from a short beam, tines along its upper rim
            Hm = Hd * 1.0
            n, e = V(0, 1.0), V(float(np.sign(e[0]) or 1), 0)     # the palm spreads back and out, not up the face
            pal = [a + n * .12 * Hm, a + n * .25 * Hm - e * .3 * Hm, a + n * .3 * Hm - e * .85 * Hm]
            for i in range(6):
                t = i / 5
                base_ = a + n * (.42 + .2 * math.sin(t * math.pi)) * Hm - e * (.85 - 1.05 * t) * Hm
                pal.append(base_)
                pal.append(base_ + n * .14 * Hm - e * .03 * Hm)
                pal.append(base_ - e * .07 * Hm)
            pal += [a + n * .3 * Hm + e * .3 * Hm, a + n * .1 * Hm + e * .1 * Hm]
            r.poly([SP(q) for q in pal])
            hc = np.array(coat.get("antler", (196, 172, 136)), np.float32)
            m = r.get()
            A = np.broadcast_to(hc, (h, w, 3)).copy()
            rgb, nrm = _shade_fields(L2, A, m, max(.8, s * .02), style)
            put(m, rgb, nrm, PART["horn"], 24.0, line=.6)
            return
        r.tube([SP(p) for p in beam], wd)
        for i, frac in ((1, .55), (3, .45), (5, .35)):
            q = beam[i]
            tip = q + e * H * frac * .55 + n * H * frac * .45
            r.capsule(SP(q), SP(tip), wd[i] * .9, max(.5, wd[i] * .45))
        # the far antler a little forward
        beam2 = [p + e * .1 * Hd for p in beam]
        r.tube([SP(p) for p in beam2], [v * .85 for v in wd])
        any_ = True
        hc = np.array(coat.get("antler", (196, 172, 136)), np.float32)
    if "tusks" in mk and P.pose != "curl":
        M = P.muzzle[0]
        a = M - n * P.muzzle[1] * .2 - e * P.muzzle[1] * .6
        pts = [a, a + V(.06, -.1), a + V(.15, -.14), a + V(.22, -.1)]
        r.tube([SP(p) for p in pts], [.035 * Hd * s * 1.2, .03 * Hd * s, .022 * Hd * s, max(.5, .01 * Hd * s)])
        hc = np.array(coat.get("tusk", (236, 228, 206)), np.float32)
        any_ = True
    if not any_:
        return
    m = r.get()
    A = np.broadcast_to(hc, (h, w, 3)).copy()
    rgb, nrm = _shade_fields(L2, A, m, max(.8, s * .015), style)
    put(m, rgb, nrm, PART["horn"], 24.0)


def _tail_mask(P, SP, s, R_, C):
    pts = P.tail_pts
    if not pts:
        return None
    r = R_()
    sp = [SP(p) for p in pts]
    rad = [max(.6, wv * s) for wv in P.tail_w]
    if C["tail"][0] == "pom":
        r.circle(sp[0], rad[0])
        return r.get()
    if C["tail"][0] in ("tuft", "tuftc"):
        r.tube(sp, rad)
        r.ellipse(sp[-1], max(1.0, .035 * s), max(1.2, .06 * s))
        return r.get()
    r.tube(sp, rad)
    return r.get()


def _tail_tip_mask(P, SP, s, R_, frac):
    pts = P.tail_pts
    n = len(pts)
    i0 = int(n * frac)
    r = R_()
    r.tube([SP(p) for p in pts[i0:]], [max(.7, wv * s * 1.05) for wv in P.tail_w[i0:]])
    if P.tail_kind in ("tuft", "tuftc"):
        r.ellipse(SP(pts[-1]), max(1.0, .04 * s), max(1.3, .065 * s))
    return r.get()


def _features(acc, alpha, C, P, SP, s, f, style, coat, tr, x0, y0, gx, gy):
    """eye, nostril, mouth: clean symbols sized for the pixel size (animal-077..080, 095)"""
    Hd = P.Hd
    ex, ey = SP(P.eye)
    er = {"cat": .085, "kitten": .1, "lion": .06, "tiger": .06, "leopard": .065, "bear": .045, "polar bear": .045,
          "rabbit": .09, "deer": .075, "fawn": .085, "horse": .06, "cow": .065, "sheep": .055, "pig": .045,
          "fox": .065, "wolf": .06}.get(C["name"], .065) * Hd * s
    dark = np.array((22, 18, 18), np.float32)
    closed = P.pose in ("curl", "lie_sleep")
    if er < .7:
        # tiny: one dark pixel on the head's mid line (animal-079)
        X, Y = int(round(ex - x0)), int(round(ey - y0))
        if 0 <= Y < acc.shape[0] and 0 <= X < acc.shape[1] and not closed:
            acc[Y, X] = acc[Y, X] * .3 + dark * .7
        return acc
    if closed:
        m = ((np.abs(gy - ey - er * .3) < max(.5, er * .25)) & (np.abs(gx - ex) < er * 1.1)).astype(np.float32)
        acc = acc * (1 - m[..., None] * .8) + dark * m[..., None] * .8
        return acc
    rr = np.hypot((gx - ex) / max(er, .6), (gy - ey) / max(er * .85, .6))
    iris = coat.get("eye")
    m = np.clip((1 - rr) * er * 1.5, 0, 1)
    if iris is not None and er >= 2.0:
        acc = acc * (1 - m[..., None]) + np.array(iris, np.float32) * m[..., None]
        pr = np.hypot((gx - ex) / max(er * (.35 if C["name"] in ("cat", "kitten", "panther") else .55), .6),
                      (gy - ey) / max(er * .8, .6))
        pm = np.clip((1 - pr) * er, 0, 1)
        acc = acc * (1 - pm[..., None]) + dark * pm[..., None]
    else:
        acc = acc * (1 - m[..., None]) + dark * m[..., None]
    if er >= 2.5:
        # big eyes get the lid: a dark arc over the top, the brow shadow (animal-076: lid + highlight at 600 px+)
        ring = np.abs(np.hypot((gx - ex) / (er * 1.25), (gy - ey + er * .15) / (er * 1.05)) - 1) < (.6 / er + .08)
        lid = (ring & (gy < ey - er * .1)).astype(np.float32)
        acc = acc * (1 - lid[..., None] * .55) + dark * lid[..., None] * .55
    if er >= 1.6 and style != "pixel" or er >= 2.5:
        hx, hy = ex + f * er * .3, ey - er * .35
        hm = np.clip((1 - np.hypot(gx - hx, gy - hy) / max(.6, er * .3)) * 2, 0, 1)
        acc = acc * (1 - hm[..., None] * .85) + np.array((250, 250, 245), np.float32) * hm[..., None] * .85
    # nostril and mouth line at mid sizes and up
    if tr >= 2 and "snout" not in C["marks"]:
        nx, ny = SP(P.nose - P.e * P.muzzle[1] * .35 + P.n * P.muzzle[1] * .25)
        nr_ = max(.6, P.muzzle[1] * s * .28)
        nm = np.clip((1 - np.hypot((gx - nx) / nr_, (gy - ny) / (nr_ * .7))) * 2, 0, 1)
        nc = np.array(coat.get("nose", (40, 30, 30)), np.float32)
        if C["legs"] != "ungul" or C["name"] in ("pig",):
            nc = np.array(coat.get("nose", (30, 24, 24)), np.float32)
            nm = np.clip((1 - np.hypot((gx - nx) / (nr_ * 1.3), (gy - ny) / (nr_ * 1.0))) * 2, 0, 1)
        acc = acc * (1 - nm[..., None] * .8) + nc * nm[..., None] * .8
    if tr >= 3 and P.pose == "howl":
        pass
    return acc


def _strands(acc, alpha, part, gx, gy, s, f, C):
    """short hair strokes along the fur direction (animal-072, 076: 2-6 px at the biggest sizes), darker in the
    shadow, as value breaks - never before the shapes read"""
    sc = max(1.5, s * .012)
    nb = K.vnoise(gx * .35, gy * 2.2, sc, 77)          # body, mane, tail: hair lies back along the body
    nl = K.vnoise(gx * 2.2, gy * .35, sc, 78)          # legs: hair runs down the leg (animal-073)
    amp = .1 if C["fur"] == "shaggy" else .06
    body = np.isin(part, [PART["body"], PART["mane"], PART["tail"], PART["head"]]) & (alpha > .5)
    legs = (part == PART["leg"]) & (alpha > .5)
    k = 1 + (nb - .5) * 2 * amp * body + (nl - .5) * 2 * amp * .7 * legs
    return acc * k[..., None]
