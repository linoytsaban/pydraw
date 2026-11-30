"""The creature rig (wave 15, animals lane): quadrupeds built the way wildlife artists and animators build them.

1. a SKELETON from the species table (rig/species.py, units = withers height): a spine chain croup -> withers that
   can arch / flex (gallop) and bend sideways (curled sleep), a neck chain, a head frame, a tail chain, four legs
   with the joint directions of their leg type: the elbow points back, the knee (carpus) folds back, the stifle points
   forward, the hock points back; unguligrade legs stand on the hoof tip with a long cannon and high hock,
   digitigrade on the toes, plantigrade on the whole sole.
2. a POSE: gaits as footfall keyframes (walk = 4-beat lateral sequence, trot = diagonal pairs, canter = 3-beat,
   gallop = transverse for horses / rotary with spine flexion for dogs and cats), stance legs planted by IK; resting
   poses (sit, sphinx, side lying, curled sleep with the tail over the nose, grazing / drinking, rearing, upright on the
   hind legs, howling).
3. MASSES on the bones as simple 3D volumes (rib cage barrel, belly, haunch, shoulder blade, brisket, neck, cranium +
   muzzle + jaw, ears, legs as tapered tubes, hooves, paws) that melt into each other (rig.sdfraster), coat painted ON
   the body (countershading, points / socks, masks, stripes, patches, tail tip).
4. a CAMERA: orthographic, three-quarter view by default (the near legs overlap the far ones, the head turns toward
   us), side view for gaits, looking down on curled sleepers.

draw(cv, ctx, inst) -> True when drawn (False = the old drawer takes over). Rules only, pure numpy."""
import math
import os
import numpy as np
from . import core
from .core import V, unit, ik2, ell, tube
from . import species as SP
from .sdfraster import raster_sdf

PART_IDS = {"body": 200, "head": 201, "muzzle": 202, "nose": 203, "ear": 204, "leg": 205, "hoof": 206, "paw": 206,
            "tail": 207, "mane": 208, "horn": 209, "eye": 210, "belly": 211, "inner_ear": 212, "feather": 213,
            "primary": 214, "secondary": 215, "covert": 216, "beak": 217, "face": 218, "collar": 219}


def on(name, default="1"):
    ev = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
    return ev.get(name, default) != "0"


def rot_pitch(a):
    """rotation about the side axis: + tips the forward (+z) axis UP (degrees)"""
    return core.rx(-math.radians(a))


def rot_yaw(a):
    """+ turns forward (+z) toward the body's left (+x, away from the viewer); - toward the near side"""
    return core.ry(math.radians(a))


def rot_roll(a):
    return core.rz(math.radians(a))


def _sm(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------------------------------------ legs
# rest leg shapes: (dz, h) of each joint as fractions of the root's standing height; root, mid, wrist/hock, fetlock, toe
LEG = {
    ("ungul", "f"): [(0, 1), (-.17, .84), (-.06, .45), (-.05, .11), (.06, 0)],
    ("ungul", "h"): [(0, 1), (.15, .72), (-.17, .41), (-.11, .09), (-.01, 0)],
    ("digi", "f"): [(0, 1), (-.17, .74), (-.04, .22), (.03, .06), (.1, 0)],
    ("digi", "h"): [(0, 1), (.19, .66), (-.19, .3), (-.09, .06), (.02, 0)],
    ("planti", "f"): [(0, 1), (-.1, .66), (0, .13), (.1, .03), (.22, 0)],
    ("planti", "h"): [(0, 1), (.15, .6), (-.05, .12), (.12, .03), (.3, 0)],
}
LEG_R = {
    ("ungul", "f"): [.1, .085, .046, .045, .036], ("ungul", "h"): [.14, .1, .052, .045, .036],
    ("digi", "f"): [.095, .074, .044, .04, .044], ("digi", "h"): [.13, .095, .046, .039, .044],
    ("planti", "f"): [.1, .09, .075, .065, .06], ("planti", "h"): [.14, .11, .08, .065, .06],
}


class Leg:
    def __init__(self, key, S, root, hr, side):
        self.key, self.side = key, side
        typ = S["legs"]
        fh = key[0]
        shape = list(LEG[(typ, fh)])
        if fh == "h" and S.get("hindfoot"):
            shape = [(0, 1), (.2, .7), (-.2, .2), (.12, .04), (.36, 0)]   # rule: a rabbit's long hind foot
        if fh == "h" and typ == "ungul" and S.get("t16") and on("tprop"):
            # rule (animals.md rule 7): the hock sits level with the chestnuts, just ABOVE the front knee (carpus)
            shape[2] = (-.17, .46)
        self.shape = shape
        self.hr = hr
        self.rad = [r * S["bone"] for r in LEG_R[(typ, fh)]]
        pts = [V(0, h * hr, dz * hr) for dz, h in shape]
        self.len = [float(np.linalg.norm(pts[i + 1] - pts[i])) for i in range(4)]
        # rest directions of the two lowest segments (angle from straight down toward forward, degrees)
        self.rest = [math.degrees(math.atan2(pts[i + 1][2] - pts[i][2], -(pts[i + 1][1] - pts[i][1]))) for i in (2, 3)]
        self.root = root
        self.toe_dz = shape[-1][0] * hr

    def solve(self, toe, fold=0.0, fwd=V(0, 0, 1), up=V(0, 1, 0), ang=None):
        """joints for a toe target: the two lowest segments take their rest angle (+ the fold of a swinging leg,
        or explicit angles), the top two bones reach them by IK with the elbow back / the stifle forward"""
        fore = self.key[0] == "f"
        if ang is None:
            a2, a3 = self.rest
            if fore:
                a2, a3 = a2 - fold * 118, a3 - fold * 150
            else:
                a2, a3 = a2 + fold * 30, a3 - fold * 75
        else:
            a2, a3 = ang

        def d(a):
            r = math.radians(a)
            return unit(-up * math.cos(r) + fwd * math.sin(r))
        F = toe - d(a3) * self.len[3]
        K = F - d(a2) * self.len[2]
        pole = -fwd if fore else fwd
        mid, end = ik2(self.root, K, self.len[0], self.len[1], pole + up * .05)
        sh = end - K
        self.j = [self.root, mid, end, F + sh, toe + sh]
        return self.j


# ------------------------------------------------------------------------------------------------ wave 16: head units
def measure(B):
    """the proportions an animal artist checks, measured on a built skeleton (withers units): withers height, body
    length (brisket -> buttock), girth depth, neck (base -> poll), hock / stifle / elbow / carpus heights, the point of
    the buttock and the shoulder joint"""
    body = [p for p in B.prims if p.tag == "trunk" and p.kind == "ell" and p.mark == ("body",)]
    zs, ys = [], []
    for p in body:
        ext = np.sqrt(((p.axes * p.r[:, None]) ** 2).sum(0))
        zs += [p.c[2] - ext[2], p.c[2] + ext[2]]
        ys.append(p.c[1] - ext[1])
    w = float(B.withers[1])
    h, f = B.legs["hn"].j, B.legs["fn"].j
    return dict(withers=w, body=max(zs) - min(zs), girth=w - min(ys), neck=float(np.linalg.norm(B.poll - B.nb)),
                hock=float(h[2][1]), stifle=float(h[1][1]), elbow=float(f[1][1]), carpus=float(f[2][1]),
                shoulder=float(f[0][1]), buttock=float(body[0].c[1]), head=B.S["head_len"])


_FIT = {}


def fit_heads(S):
    """rule (animals.md rule 7): set the row's head length, girth depth, body length and neck from its HEAD-unit table
    (species.HEADS) by measuring the built standing skeleton (a few secant steps; cached per row)"""
    T = SP.heads_row(S["name"])
    if not T:
        return S
    key = (S["name"], S["L"], S["depth"], S["head_len"], S["neck_len"])
    if key in _FIT:
        S.update(_FIT[key])
        return S
    u = 1.0 / T["withers"]
    sc = u / S["head_len"]
    S["head_len"] = u
    S["skull"] = S["skull"] * sc ** .5          # the cranium follows the face only halfway (a long face, not a big head)
    for k, par in (("girth", "depth"), ("body", "L"), ("neck", "neck_len")):
        if k not in T:
            continue
        tgt = T[k] * u
        x0 = S[par]
        m0 = measure(build(S, "stand"))[k]
        x1 = x0 * tgt / max(m0, 1e-6)
        for _ in range(4):
            S[par] = x1
            m1 = measure(build(S, "stand"))[k]
            if abs(m1 - tgt) < 2e-3 or abs(m1 - m0) < 1e-9:
                break
            x0, m0, x1 = x1, m1, x1 + (tgt - m1) * (x1 - x0) / (m1 - m0)
            x1 = min(max(x1, .3 * S[par]), 3 * S[par])
    _FIT[key] = {k: S[k] for k in ("head_len", "skull", "depth", "L", "neck_len")}
    return S


T16_POSES = {"stand", "walk", "trot", "canter", "gallop", "rotary"}


def species_row(name, pose=None):
    """the species row the rig builds from. Wave 16 (knob t16): the horse / dog / cat families in the poses their old
    drawers still own by default (stand + gaits) are built with the wave-16 rules (head-unit proportions, trunk,
    limbs, scapula, gaits, silhouette frame); their rig verbs (sit, lie, curl ...) keep the wave-15 build critic7
    judged until critic8 sees the new one. pose=None = the wave-16 build (dev / tests)."""
    S = SP.get(name)
    S["t16"] = bool(SP.heads_row(name)) and on("t16") and (pose is None or pose in T16_POSES)
    if S["t16"] and on("tprop"):
        fit_heads(S)
    if S["t16"] and S["ears"] == "horse" and on("tears"):
        # critic8 17:49: one forward-pointing ear read as a unicorn horn - a horse's ears sit apart and turn up / back
        # the ear direction is in the HEAD frame, which hangs `hang` deg nose-down: compensate so the ears stand up / back
        # in the world (critic8 18:19: the near ear still pointed forward like a horn)
        S["ear_ang"], S["ear_splay"] = S["hang"] * .8 + 12, .75
    S["flex"] = SP.FLEX.get(name, .5)
    return S


# ------------------------------------------------------------------------------------------------ gaits
# rule: footfall sequences (Muybridge): phase of each foot's touchdown in the stride, duty factor = stance fraction
GAITS = {
    "walk": dict(ph=dict(hn=0, fn=.25, hf=.5, ff=.75), duty=.64, stride=.55, lift=.09, fold=.55, bob=0),
    "trot": dict(ph=dict(fn=0, hf=0, ff=.5, hn=.5), duty=.42, stride=.8, lift=.14, fold=.85, bob=.04),
    "canter": dict(ph=dict(hf=0, hn=.3, ff=.3, fn=.6), duty=.42, stride=1.0, lift=.18, fold=.9, bob=.05),
    "gallop": dict(ph=dict(hf=0, hn=.1, ff=.4, fn=.5), duty=.3, stride=1.35, lift=.22, fold=1.0, bob=.1),
    "rotary": dict(ph=dict(hf=0, hn=.1, fn=.42, ff=.52), duty=.28, stride=1.4, lift=.2, fold=1.0, bob=.12, flex=1),
}
# rule: the frame of the stride an illustrator draws (the most legible phase of each gait)
GAIT_T = {"walk": .12, "trot": .14, "canter": .5, "gallop": .36, "rotary": .46}


def gait_leg(g, leg, t):
    G = GAITS[g]
    s = (t - G["ph"][leg]) % 1.0
    b = G["duty"]
    S = G["stride"]
    if s < b:
        q = s / b
        return S * (.5 - q), 0.0, 0.0
    q = (s - b) / (1 - b)
    x = -S * .5 + S * (q * q * (3 - 2 * q))
    lift = G["lift"] * math.sin(math.pi * q)
    fold = G["fold"] * math.sin(math.pi * min(1.0, q * 1.15)) ** .8
    return x, lift, fold


# wave 16 (tetrapod): the gait tables from the research (docs/research16/animals.md rules 8-14). Per gait: the touchdown
# phase of each foot (near = the lead side), the duty factor D (fraction of the stride a foot is on the ground), the
# spine flex amplitude (deg at species flex 1) and the bounce of the three masses (amplitude in withers, bounces per
# stride, phase of the hips' high point).
#   walk   rule 8 + 9: lateral sequence LH .LF .RH .RF at 0 / .25 / .5 / .75, D = .75 (two or three feet down, never
#          airborne); the body rises as one leg passes the other (two bounces a stride, high at the passing pose)
#   trot   rule 8 + 10: diagonal pairs at 0 and .5, D = .5 less a short airborne moment (.45); dips when a pair lands
#   canter rule 11 + 12: trailing hind, then the other hind with the diagonal fore, then the leading fore; hind D = .30
#   gallop rule 12: transverse (horse): RH LH RF LF, one suspension after the leading fore lifts (legs GATHERED)
#   rotary rule 12: dog / cat: RH LH, extended flight, LF RF, gathered flight; D = .20-.22 (fast gallop)
GAITS16 = {
    "walk": dict(ph=dict(hn=0, fn=.25, hf=.5, ff=.75), duty=.75, stride=.62, lift=.1, fold=.6, flex=4, bob=.012, nb=2, hi=.875,
                 neck=-6),
    "trot": dict(ph=dict(hn=0, ff=0, hf=.5, fn=.5), duty=.45, stride=.85, lift=.15, fold=.85, flex=5, bob=.025, nb=2,
                 hi=.475, neck=-4),
    "canter": dict(ph=dict(hf=0, hn=.3, ff=.3, fn=.6), duty=.32, stride=1.05, lift=.18, fold=.9, flex=14, bob=.04, nb=1,
                   hi=.95, neck=-8),
    "gallop": dict(ph=dict(hf=0, hn=.1, ff=.4, fn=.5), duty=.25, stride=1.3, lift=.2, fold=1.0, flex=18, bob=.05, nb=1,
                   hi=.75, neck=-14),
    "rotary": dict(ph=dict(hf=0, hn=.1, fn=.42, ff=.52), duty=.21, stride=1.45, lift=.2, fold=1.0, flex=34, bob=.06, nb=1,
                   hi=.74, neck=-16),
}


def gait_leg16(G, leg, t):
    """(dz, lift, fold, stance) of one foot at stride phase t: in stance the foot slides back under the body at a
    constant rate; in swing it lifts, folds and swings forward along an eased arc (rule 14: paths are arcs, not lines)"""
    s = (t - G["ph"][leg]) % 1.0
    b, S = G["duty"], G["stride"]
    if s < b:
        return S * (.5 - s / b), 0.0, 0.0, True
    q = (s - b) / (1 - b)
    x = -S * .5 + S * (q * q * (3 - 2 * q))
    # a leg folds as soon as it leaves the ground and opens again to reach for the next footfall (the fold peaks
    # early in the swing, not in its middle: a dangling half-folded leg reads as limp)
    qf = q ** (.6 if G["duty"] < .4 else 1.0)
    return x, G["lift"] * math.sin(math.pi * qf), G["fold"] * math.sin(math.pi * min(1.0, qf * 1.1)) ** .8, False


def _gait16(S, P, g, t):
    G = GAITS16[g]
    t = GAIT_T[g] if t is None else t
    st = set()
    for leg in ("fn", "ff", "hn", "hf"):
        x, lift, fold, on_ground = gait_leg16(G, leg, t)
        P["legs"][leg] = dict(dz=x, y=lift, fold=fold)
        if on_ground:
            st.add(leg)
    P["stance"], P["t"], P["gait"] = st, t, g
    # rule 12 (spine by phase x species flexibility): gathered (hind feet forward under the belly, fore feet back) =
    # the back flexed / rounded; extended (hind feet pushed back, fore feet reaching) = the back extended / hollow
    L_ = P["legs"]
    c = ((L_["hn"]["dz"] + L_["hf"]["dz"]) - (L_["fn"]["dz"] + L_["ff"]["dz"])) * .5 / G["stride"]
    P["gather"] = c
    P["flex"] = G["flex"] * S.get("flex", .5) * max(-1.0, min(1.0, c))
    # rule 14: hips, chest and head are three bouncing balls at one frequency, the chest a quarter cycle behind the hips
    # and the head a quarter behind the chest (offsets my choice; the article gives none)
    A, nb, hi = G["bob"], G["nb"], G["hi"]
    w = 2 * math.pi * nb

    def ball(lag):
        return A * math.cos(w * (t - hi - lag / nb))
    hips, chest, head = ball(0), ball(.25), ball(.5)
    P["lift"] = hips + (G["bob"] if g in ("gallop", "rotary") else 0.0)
    if g == "gallop" and on("tpush"):
        P["pitch"] -= 5      # critic8 17:49: a galloping horse leans slightly nose-down (forward motion is a controlled fall, rule 14)
    if not st:
        # in a flight phase nothing holds the body up: it rides high above the gathered / stretched legs
        P["lift"] += G["lift"] * .6
        if g == "gallop" and c > 0 and on("tgather"):
            # rule 13 (Muybridge): the transverse gallop's one flight is GATHERED - forelegs folded tight under the
            # chest, hind legs swung forward under the belly, every hoof clearly off the ground (critic8 17:09: the
            # shadow must detach for the frame to read as speed)
            for i_, k_ in enumerate(("fn", "ff")):
                # the hoof tucked up toward the elbow (the toe target, not only the fold: IK reaches the target)
                P["legs"][k_].update(fold=1.0, y=.3 - .05 * i_, dz=-.02 - .12 * i_)
            for i_, k_ in enumerate(("hn", "hf")):
                P["legs"][k_].update(fold=.5, y=.12 + .05 * i_, dz=G["stride"] * (.28 - .2 * i_))
            P["lift"] = hips + G["lift"] * .45       # a level body just above the reaching hind hooves (not a buck)
    # the flex bends the back about its middle (the chord croup -> withers stays where the balls put it), it does not
    # tip the whole body up or down
    P["pitch"] = math.degrees(math.atan2(chest - hips, max(S["L"], .3))) + P["flex"] * .5
    P["neck"] = G["neck"] + math.degrees(math.atan2(head - chest, max(S["neck_len"], .15))) - P["pitch"]
    if g in ("gallop", "rotary"):
        # rule (wave 15): a galloping tail streams out behind but its hair droops in a soft curve
        P["tail"] = (22 if S["tail"] == "hair" else 8) if S["tail"] not in ("curl", "stub", "pom") else None
        P["tcurl"] = -25 if S["tail"] == "hair" else None


def frame_ok(S, g, P, B):
    """the drawable frames of a gait (rule 13 + the readable frame an illustrator picks): (allowed, preference)"""
    st = P.get("stance", set())
    hind = {k for k in st if k[0] == "h"}
    if g == "gallop":
        # rule 13: never the "flying gallop" (all four legs stretched fore and aft): a horse is drawn in the gathered
        # suspension (hooves under the belly) or pushing off from a single hind foot
        fj = [B.legs[k].j for k in ("fn", "ff")]
        hj = [B.legs[k].j for k in ("hn", "hf")]
        hr = B.legs["fn"].hr
        fore_out = all(j[-1][2] - j[0][2] > .22 * hr for j in fj)
        hind_out = all(j[-1][2] - j[0][2] < -.32 * hr for j in hj)
        if fore_out and hind_out and (not st or not on("tpush")):
            return False, 0.0
        if on("tpush") and st == hind and len(hind) == 1:
            # critic8 17:49 + rule 13 (the single-hind push-off frame): the stance hind leg extended BACK (pushing off),
            # the forelegs reaching / folding in the air - reads as speed where the gathered flight read as a buck
            k_ = next(iter(hind))
            back = B.legs[k_].j[-1][2] - B.legs[k_].j[0][2]
            return True, (2.8 if back < -.18 * hr else 1.0)
        if not st and P.get("gather", 0) > 0 and on("tgather"):
            # critic8 17:09: the gathered flight reads as speed when all four hooves are clearly up
            lo = min(B.legs[k].j[-1][1] for k in ("fn", "ff", "hn", "hf"))
            return True, (2.4 if lo > .06 else .6)
        if st == hind and len(hind) == 1:
            return True, 1.0
        if not st and P.get("gather", 0) > 0:
            return True, .6
        return True, -1.0
    if g == "rotary":
        # rule 12/13: both flights are valid for a rotary galloper; a flight reads as running
        return True, ((1.2 if P.get("gather", 0) < 0 else .3) if not st else 0.0)
    if g == "trot":
        # rule 10: one diagonal pair down, the other swinging
        return True, (.6 if st in ({"hn", "ff"}, {"hf", "fn"}) else 0.0)
    if g == "canter":
        return True, (.5 if len(st) == 1 else 0.0)
    if g == "walk":
        return True, (.3 if len(st) == 3 else 0.0)
    return True, 0.0


def choose_view(S, g, f=1, yaws=(70, 78), pitch=9.0, n=16):
    """rule 15 (the silhouette test) + rule 13: try n phases of the stride and a few three-quarter yaws, black in each
    candidate as a flat silhouette and keep the one whose legs, head and tail read best (pydraw/rig/silhouette.py),
    preferring three-quarter over profile on ties. Returns (t, yaw, score)"""
    from . import silhouette as SI
    best = None
    cands = []
    ts = [i / n for i in range(n)] if g in GAITS16 else [0.0, .05, .1, .15]
    for t in ts:
        B = build(S, g, t)
        ok, pref = frame_ok(S, g, B.P, B)
        if not ok:
            continue
        for k, yaw in enumerate(yaws):
            cam = _cam(yaw, f, pitch, 1.0, (0, 0))
            M, Lb, info = SI.mask(B.prims, cam)
            sc = SI.score(M, Lb, info, cam)
            tot = sc["total"] + pref - .15 * k
            cands.append((tot, t, yaw, B, cam))
            if best is None or tot > best[2]:
                best = (t, yaw, tot)
    if on("tcheck") and cands:
        # the shared in-renderer critic (gesture lane, pydraw/rig/check.py: figures.md F17 / F19 = animals.md rule 15):
        # re-rank the best few by limb protrusion minus TANGENTS (a leg running along the belly line, a tail along the
        # rump), at ~72 px like the figure we ship
        from . import check as CK
        cands.sort(key=lambda c: -c[0])
        limbs = ("leg_fn", "leg_ff", "leg_hn", "leg_hf", "head", "tail")
        best = None
        for tot, t, yaw, B, cam in cands[:4]:
            sil = CK.silhouette(B.prims, cam, ("trunk", "collar", "mane"), limbs, px=72)
            v = tot + .5 * CK.score(sil)
            if best is None or v > best[2]:
                best = (t, yaw, v)
    return best


# ------------------------------------------------------------------------------------------------ poses
def pose_of(inst, S):
    """the rig pose name from the parsed instance (+ the gait word kept by actions.py)"""
    p = getattr(inst, "pose", None)
    at = getattr(inst, "attrs", None) or {}
    g = at.get("gait") or ""
    verbs = " ".join(at.get("verbs") or [])
    name = S["name"]
    if p in ("running", "chasing"):
        if "trot" in g or "trot" in verbs or "jog" in g:
            return "trot"
        if "canter" in g or "canter" in verbs or "lope" in verbs:
            return "canter"
        return "gallop" if S["legs"] == "ungul" else "rotary"
    if p == "walking":
        if "trot" in verbs or "trot" in g:
            return "trot"
        if "canter" in verbs:
            return "canter"
        return "walk"
    if p == "jumping":
        return "leap"
    if S.get("hindfoot") and p in (None, "standing", "sitting", "sleeping", "lying", "resting"):
        return "crouch" if p != "sleeping" else "crouch_sleep"   # rule: a rabbit rests (and sleeps) as a loaf
    if p == "sitting":
        return "sit" if S["legs"] != "ungul" else "lie"
    if p in ("lying", "resting"):
        return "side" if at.get("lie") == "side" else "lie"
    if p == "sleeping":
        if S["legs"] in ("ungul", "planti"):     # rule: horses, deer, cows and bears sleep lying down, not curled
            return "lie_sleep"
        return "curl"
    if p == "grazing":
        return "graze"
    if p == "rearing":
        return "rear" if S["legs"] == "ungul" else "upright"
    if p == "upright":
        return "upright"
    if p == "howling":
        return "howl" if S["legs"] != "ungul" else "stand"
    return "stand"


# ------------------------------------------------------------------------------------------------ the build
class Built:
    pass


def build(S, pose, t=None):
    """skeleton + masses for species row S in pose `pose`. Returns Built(prims, blend, attach, eyes, info)."""
    d = S["depth"]
    w = S["wid"] * d
    L = S["L"]
    P = dict(pitch=0.0, roll=0.0, lift=0.0, flex=0.0, lat=0.0, neck=0.0, head=None, hyaw=0.0, tail=None,
             tcurl=None, tlat=0.0, legs={}, closed=False, mode="stand", mouth=0.0)
    gname = pose if pose in GAITS else None
    if gname and _gait_on(S):
        _gait16(S, P, gname, t)
    elif gname:
        tt = GAIT_T[gname] if t is None else t
        G = GAITS[gname]
        for leg in ("fn", "ff", "hn", "hf"):
            x, lift, fold = gait_leg(gname, leg, tt)
            P["legs"][leg] = dict(dz=x, y=lift, fold=fold)
        if G.get("flex"):
            # rule: the rotary gallop of dogs / cats flexes the spine: arched when the hind feet reach under the
            # chest (gathered), straight / hollow when they push off (extended)
            hx = P["legs"]["hn"]["dz"]
            P["flex"] = 24 * (hx / G["stride"]) * 2
        P["lift"] = G["bob"] * (1 if gname in ("gallop", "rotary") else .5)
        P["neck"] = {"walk": -6, "trot": -4, "canter": -8, "gallop": -16, "rotary": -18}[gname]
        if gname in ("gallop", "rotary"):
            # rule: a galloping tail streams out behind but its hair droops in a soft curve (a straight bar reads as a plank)
            P["tail"] = (22 if S["tail"] == "hair" else 8) if S["tail"] not in ("curl", "stub", "pom") else None
            P["tcurl"] = -25 if S["tail"] == "hair" else None
    elif pose in ("crouch", "crouch_sleep"):
        # rule: a rabbit at rest crouches - the long hind feet flat on the ground under the high haunch, short
        # forelegs straight, the back a rounded hump
        P["mode"] = "crouch"
        P["pitch"], P["flex"], P["hyaw"] = 6, 14, -16
        P["closed"] = pose == "crouch_sleep"
    elif pose == "stand":
        P["legs"] = dict(fn=dict(dz=.05), ff=dict(dz=-.01), hn=dict(dz=.02), hf=dict(dz=-.06))
        P["hyaw"] = -14
        if t is not None and _t16(S) and on("tframe"):
            # rule 15: the legs are splayed in depth (near pair and far pair staggered) so the far legs show in the
            # silhouette; t = the stagger chosen by the silhouette test
            P["legs"] = dict(fn=dict(dz=.04 + t), ff=dict(dz=-.02 - t * .4), hn=dict(dz=.02 - t * .3), hf=dict(dz=-.05 - t))
    elif pose == "leap":
        P["pitch"], P["lift"], P["neck"] = 12, .45, -6
        P["legs"] = dict(fn=dict(dz=.55, y=.25, fold=.75), ff=dict(dz=.45, y=.2, fold=.9),
                         hn=dict(dz=-.65, y=.15, fold=.0), hf=dict(dz=-.75, y=.2, fold=.05))
        P["tail"] = 0
    elif pose == "graze":
        P["mode"] = "graze"
        P["legs"] = dict(fn=dict(dz=.12), ff=dict(dz=-.04), hn=dict(dz=.0), hf=dict(dz=-.05))
        P["hyaw"] = -6
    elif pose in ("sit", "howl"):
        P["mode"] = "sit"
        P["hyaw"] = -18 if pose == "sit" else -6
        if pose == "howl":
            P["neck"], P["head"] = 30, 55
            P["mouth"] = 1
    elif pose in ("lie", "lie_sleep"):
        P["mode"] = "lie"
        P["hyaw"] = -22
        if pose == "lie_sleep":
            P["neck"], P["head"], P["closed"], P["hyaw"] = -20, -30, True, -8
    elif pose == "side":
        # rule: lying flat on its far side: the near flank and belly face the sky, legs stretched toward us
        P["mode"] = "side"
        P["roll"] = -84
        P["hyaw"] = 0
    elif pose == "curl":
        # rule: a curled sleeper bends its whole spine sideways into a ring (back, neck and tail), nose on the tail
        P["mode"] = "curl"
        P["closed"] = True
        P["lat"] = 130
        if on("tbean", "0"):
            # rule 18 (animals.md; easydrawingguides / chriswilsonstudio cats): a tightly curled sleeper is a kidney bean
            # bending to a near-circle - curl 1 = ~300 deg of arc over back + neck (my estimate), the head laid on the
            # hind flank, the tail one curve from above the rump wrapping round the outside to the nose
            P["lat"], P["bean"] = 165, True
    elif pose == "rear":
        P["mode"] = "rear"
        P["pitch"], P["neck"] = 42, -18
        P["tail"] = 70
    elif pose == "upright":
        P["mode"] = "upright"
        P["pitch"], P["neck"] = 72, -60
        P["hyaw"] = -16
    return _settle(S, P, pose)


def _trunk_bottom(B):
    lo = 1e9
    for p in B.prims:
        if p.tag != "trunk" or p.kind != "ell":
            continue
        ext = math.sqrt(float(((p.axes[:, 1] * p.r) ** 2).sum()))
        lo = min(lo, float(p.c[1]) - ext)
    return lo


def _settle(S, P, pose):
    """rule: resting poses rest ON the ground - the trunk is lowered until the belly / haunch touches the ground line
    (sitting: the chest is raised about the hips until the straight forelegs reach the ground)"""
    mode = P["mode"]
    if mode == "sit":
        best = None
        for pit in range(18, 76, 4):
            P["pitch"] = pit
            P["lift"] = 0.0
            B = _assemble(S, P, pose)
            P["lift"] = -_trunk_bottom(B) - .01
            B = _assemble(S, P, pose)
            leg = B.legs["fn"]
            err = abs(float(leg.root[1]) - leg.hr * 1.0)
            if best is None or err < best[0]:
                best = (err, pit, P["lift"])
        P["pitch"], P["lift"] = best[1], best[2]
        P["neck"] = P["neck"] - best[1] * .55
        return _assemble(S, P, pose)
    if mode in ("rear", "upright"):
        # rule: rearing / standing up, the weight is on the hind feet: the body sinks until the hips are just within
        # the hind legs' reach (knees a little bent)
        B = _assemble(S, P, pose)
        h = B.legs["hn"]
        P["lift"] = P["lift"] - (float(h.root[1]) - h.hr * (.86 if mode == "rear" else .6 if S.get("hindfoot") else .92))
        return _assemble(S, P, pose)
    if mode == "crouch":
        B = _assemble(S, P, pose)
        h = B.legs["hn"]
        P["lift"] = -(float(h.root[1]) - h.hr * .42)
        return _assemble(S, P, pose)
    if mode in ("lie", "curl", "side"):
        B = _assemble(S, P, pose)
        for _ in range(2):
            P["lift"] = P["lift"] - _trunk_bottom(B) + (.0 if mode != "side" else .0)
            B = _assemble(S, P, pose)
        return B
    return _assemble(S, P, pose)


def _spine(S, P, origin, Rb):
    """the back from the croup to the withers: K segments with sagittal flex and lateral bend spread along it"""
    d = S["depth"]
    L = S["L"]
    K = 5
    seg = L * .92 / K
    slope = math.degrees(math.atan2(1.0 - S["croup"], L * .92))
    R = Rb @ rot_pitch(slope)
    pts, frames = [origin], [R]
    p = origin
    for i in range(K):
        # rule: flex bends the middle of the back most (a bow, not a hinge)
        wgt = math.sin(math.pi * (i + .5) / K) * 1.57 / K
        R = R @ rot_pitch(-P["flex"] * wgt) @ rot_yaw(-P["lat"] * (1.0 / K))
        p = p + R[:, 2] * seg
        pts.append(p)
        frames.append(R)
    return pts, frames


def _frame_at(pts, frames, u):
    n = len(pts) - 1
    x = min(max(u, 0.0), 1.0) * n
    i = min(int(x), n - 1)
    f = x - i
    return pts[i] * (1 - f) + pts[i + 1] * f, frames[i + 1]


def _ell_f(part, col, c, R, r, tag, mark=None):
    return ell(part, col, c, r, R=R, tag=tag, mark=mark)


def _assemble(S, P, pose):
    d = S["depth"]
    w = S["wid"] * d
    L = S["L"]
    coat = S["coat"]
    base = coat.get("base", (150, 110, 70))
    prims = []
    blend = {"trunk": .07 * d / .48, "head": .035 * d / .48}
    attach = {"head": (.06 * d / .48, "trunk"), "tail": (.04, "trunk"), "mane": (.03, "trunk")}
    # rule: the upper arm and the thigh are inside the body's skin - legs melt into the trunk down to the elbow /
    # stifle instead of hanging from it like trouser legs
    for k_ in ("fn", "ff", "hn", "hf"):
        attach["leg_" + k_] = ((.07 if k_[0] == "f" else .1) * d / .48 * S["bone"] ** .5, "trunk")
    mode = P["mode"]
    # ---- body orientation
    Rb = rot_roll(P["roll"]) @ rot_pitch(P["pitch"])
    croup = V(0, S["croup"] + P["lift"], 0)
    pts, frames = _spine(S, P, croup, Rb)
    W = pts[-1]
    Rw = frames[-1]

    def at(u, off):
        p, R = _frame_at(pts, frames, u)
        return p + R @ V(*off), R
    hs = S["haunch"]
    ch = S["chest"]
    bl = S["belly"]
    # ---- trunk masses (rule: rib cage barrel forward, a waist, the haunch behind; the underline tucks up to the
    # flank unless the species is barrel-bellied)
    if on("ttrunk") and _t16(S):
        _trunk16(S, P, at, prims, base, d, w, L)
    else:
        c, R = at(.1, (0, -.4 * d * hs, -.02))
        prims.append(_ell_f("body", base, c, R, (w * .92 * hs, d * .47 * hs, d * .55 * hs), "trunk", ("body",)))
        c, R = at(.45, (0, -.46 * d - .08 * d * bl, 0))
        prims.append(_ell_f("body", base, c, R, (w * (.78 + .2 * bl), d * (.33 + .14 * bl), L * .3), "trunk", ("body",)))
        c, R = at(.72, (0, -.5 * d, 0))
        prims.append(_ell_f("body", base, c, R, (w * ch, d * .5 * ch, L * .27 + .05), "trunk", ("body",)))
    # shoulder blade: slopes back from the point of the shoulder up to the withers
    if on("tscap") and _t16(S):
        # rule 6 (vanat plate3, sandyscottblog): no collarbone - each scapula lies flat on the side of the narrow
        # thorax and swings with its own foreleg (+-12 deg, my number), which lengthens the stride
        for key, sd in (("fn", -1), ("ff", 1)):
            c, R = at(.92, (sd * w * .5, -.38 * d, -.02))
            prims.append(_ell_f("body", base, c, R @ rot_pitch(-55 + _scap(S, P, key)), (w * .4, d * .18, d * .36), "trunk",
                                ("body", "scapula")))
    else:
        c, R = at(.92, (0, -.32 * d, -.02))
        prims.append(_ell_f("body", base, c, R @ rot_pitch(-55), (w * .78, d * .22, d * .42), "trunk", ("body",)))
    # brisket / breast
    c, R = at(1.0, (0, -.6 * d, .06 * d))
    prims.append(_ell_f("body", base, c, R, (w * .72 * ch, d * .34 * ch, d * .3), "trunk", ("body",)))
    if S.get("hump"):
        c, R = at(.95, (0, -.02 * d, -.02))
        prims.append(_ell_f("body", base, c, R, (w * .6, d * .3, d * .4), "trunk", ("body",)))
    # ---- neck chain
    nb, Rn = at(1.0, (0, -.22 * d, .1 * d))
    nlen = S["neck_len"]
    nang = S["neck_ang"] + P["neck"]
    head_abs = P["head"]
    if mode == "graze":
        nang = -70 if S["neck_len"] > .4 else -58
        head_abs = -88
    if mode == "curl":
        nang, head_abs = (25, -14) if not P.get("bean") else (6, -20)
    if mode in ("lie",) and pose != "lie_sleep":
        nang = S["neck_ang"] + 4
    if mode == "upright" or mode == "rear":
        nang = S["neck_ang"] + P["neck"]
    R = Rn @ rot_pitch(nang)
    neck_pts = [nb]
    nK = 3
    for i in range(nK):
        R = R @ rot_pitch(-S["arch"] / nK * (1 if i else 0)) @ rot_yaw(-P["lat"] * ((.5 if not P.get("bean") else .75) if P["mode"] == "curl" else .35) / nK)
        neck_pts.append(neck_pts[-1] + R[:, 2] * nlen / nK)
    Rnk = R
    r0 = S["neck_r"] * d * .62
    r1 = S["skull"] * .85
    for i in range(nK):
        a, b = neck_pts[i], neck_pts[i + 1]
        ri = r0 + (r1 - r0) * (i + .5) / nK
        Rs = _look(b - a, Rnk[:, 0])
        prims.append(_ell_f("body", base, (a + b) * .5, Rs, (ri * .78, ri, float(np.linalg.norm(b - a)) * .75 + ri * .3),
                            "trunk", ("neck",)))
    poll = neck_pts[-1]
    # ---- head frame: the head axis hangs `hang` degrees below the body's level (a horse ~55, a dog ~20),
    # turned toward the viewer (hyaw < 0) in 3/4 views
    hang = S["hang"] if head_abs is None else -head_abs
    # rule: an animal keeps its head level with the WORLD (the eyes stay level whatever the spine does: sitting,
    # rearing, a hunched rabbit), only a body lying on its side takes the head along
    fh = rot_yaw(-P["lat"]) @ V(0, 0, 1)      # the body's heading (a reared-up spine has no horizontal forward)
    Rlev = _look(unit(fh), np.cross(V(0, 1, 0), unit(fh)))
    Rh = (Rw if mode == "side" else Rlev) @ rot_yaw(P["hyaw"] - P["lat"] * .45) @ rot_pitch(-hang)
    if mode in ("graze",):
        Rh = Rb @ rot_yaw(P["hyaw"]) @ rot_pitch(head_abs)
    if mode == "curl":
        Rh = Rnk @ rot_yaw(60 if not P.get("bean") else 45) @ rot_pitch(5 if not P.get("bean") else -8) @ rot_roll(-20)
    eyes = []
    _head(S, P, prims, poll, Rh, eyes)
    P["_Rh"] = Rh
    # ---- mane (horse): a crest ridge along the top of the neck + forelock
    if "mane" in coat and S["ears"] == "horse":
        mc = coat["mane"]
        for i in range(nK):
            a, b = neck_pts[i], neck_pts[i + 1]
            up = Rnk[:, 1]
            ri = (r0 + (r1 - r0) * (i + .5) / nK)
            prims.append(tube("mane", mc, a + up * ri * 1.0 - Rnk[:, 2] * .02, b + up * ri * .95, .045, .04, tag="mane",
                              mark=("mane",)))
        prims.append(tube("mane", mc, poll + Rh @ V(0, .02, .02), poll + Rh @ V(0, -.03, .12), .02, .014, tag="mane",
                          mark=("mane",)))
        if P.get("gait") in ("gallop", "canter") and _t16(S) and on("tgather"):
            # critic8 17:09: at speed the mane streams back off the crest (locks lifted by the wind)
            for i in range(4):
                a = neck_pts[0] + (neck_pts[-1] - neck_pts[0]) * (.2 + .22 * i) + Rnk[:, 1] * r0 * .8
                b = a - Rb[:, 2] * (.09 + .02 * (i % 2)) + V(0, .035 + .01 * i, 0)
                prims.append(tube("mane", mc, a, b, .03, .008, tag="mane", mark=("mane",)))
    # ---- collar (rule kept from the old dogs: a pet dog wears a red collar; a red dog gets a blue one)
    if S.get("collar"):
        cc = (205, 40, 50) if _lum(base) > 60 and not (base[0] > 150 and base[1] < 110) else (40, 90, 200)
        if base[0] > 170 and base[1] < 120:
            cc = (40, 90, 200)
        a, b = neck_pts[0], neck_pts[1]
        c0 = a + (b - a) * .55
        ax_ = unit(b - a)
        side = unit(np.cross(ax_, Rnk[:, 0]))
        lat = unit(np.cross(side, ax_))
        ri = r0 * .97
        ring = [c0 + lat * math.cos(t) * ri * .8 + side * math.sin(t) * ri for t in np.linspace(0, 2 * math.pi, 11)]
        for q0, q1 in zip(ring, ring[1:]):
            prims.append(tube("collar", cc, q0, q1, ri * .16, ri * .16, tag="collar", mark=("collar",)))
    # ---- tail
    _tail(S, P, prims, pts, frames, mode)
    # ---- legs
    legs = _legs(S, P, prims, pts, frames, Rb, mode)
    B = Built()
    B.prims, B.blend, B.attach, B.eyes = prims, blend, attach, eyes
    B.toes = S.pop("_toes", [])
    B.Rb, B.mode, B.legs, B.closed = Rb, mode, legs, P["closed"]
    B.croup, B.withers = pts[0], W
    B.nb = nb
    B.poll = poll
    B.S = S
    B.mouth = P["mouth"]
    B.Rh = P.get("_Rh", Rb)
    B.P = P
    return B


def _gait_on(S):
    """wave-16 gaits (knob tgait): on for the horse / dog / cat families; tgait_all=1 also for every other species"""
    return on("tgait") and (_t16(S) or on("tgait_all", "0"))


def _scap(S, P, key):
    """rule 6: the scapula's swing (deg, + = its lower end forward) in phase with its foreleg's reach in a gait"""
    if not P.get("gait"):
        return 0.0
    G = GAITS16[P["gait"]]
    dz = P["legs"].get(key, {}).get("dz", 0.0)
    return 12.0 * max(-1.0, min(1.0, dz / (G["stride"] * .5)))


def _t16(S):
    """the wave-16 construction applies to the species with a head-unit table (horse, dog, cat families) - the rest
    keep the wave-15 rig their defaults were judged on"""
    return bool(S.get("t16"))


def _trunk16(S, P, at, prims, base, d, w, L):
    """rule 1 (animals.md; Clip Studio quadruped tutorial): the body is two masses, the PELVIS behind and the RIB CAGE
    in front, joined by a lofted belly that hangs a few percent of the torso length below the line between their
    centres; rule 16 (straight against curve): the back is ONE long gentle curve (the spine itself is the top line,
    no bumps of separate balls on it), the underline is the straighter, tucked side"""
    hs, ch, bl = S["haunch"], S["chest"], S["belly"]
    # pelvis: an egg tipped forward-down into the hindquarters (rule 1: the pelvis tilts downward)
    pc, R0 = at(.08, (0, -.4 * d * hs, -.03))
    pr = (w * .9 * hs, d * .42 * hs, d * .56 * hs)
    prims.append(_ell_f("body", base, pc, R0 @ rot_pitch(-12), pr, "trunk", ("body",)))
    # rib cage: deeper than it is wide (rule 6: the thorax is flattened side to side), its top on the spine
    rc, R1 = at(.74, (0, -.5 * d * ch, 0))
    rr = (w * ch * .95, d * .5 * ch, L * .27 + .05)
    prims.append(_ell_f("body", base, rc, R1, rr, "trunk", ("body",)))
    # the loft between them: cross-sections interpolated along the spine; the top follows the back line, the bottom
    # sags (rule 1) by .04 of the torso length - more for a barrel belly, tucked up for a lean one
    n = 5
    for i in range(1, n + 1):
        u = .08 + (.74 - .08) * i / (n + 1)
        f = i / (n + 1)
        sp_, Ru = at(u, (0, 0, 0))
        hd = (pr[1] * (1 - f) + rr[1] * f) * (.92 + .14 * bl - .1 * (1 - bl) * math.sin(math.pi * f))
        sag = (.04 * L) * math.sin(math.pi * f) * (.4 + bl)
        c = sp_ + Ru @ V(0, -hd - sag * .5, 0)
        wd = (pr[0] * (1 - f) + rr[0] * f) * (.92 + .12 * bl)
        prims.append(_ell_f("body", base, c, Ru, (wd, hd + sag * .5, L * .66 / (n + 1) * 1.6), "trunk", ("body",)))


def _look(fwd, side_hint):
    """a rotation whose z axis is fwd, x axis as close as possible to side_hint"""
    z = unit(fwd)
    x = side_hint - z * float(side_hint @ z)
    if np.linalg.norm(x) < 1e-6:
        x = V(1, 0, 0)
    x = unit(x)
    y = np.cross(z, x)
    return np.stack([x, y, z], 1)


def _head(S, P, prims, poll, Rh, eyes):
    coat = S["coat"]
    base = coat.get("base")
    s = S["skull"]
    HL = S["head_len"]
    tag = "head"
    # cranium: the skull ball, set just in front of the poll
    C = poll + Rh @ V(0, -.1 * s, .78 * s)
    prims.append(ell("head", base, C, (s * .86, s * .9, s * 1.0), R=Rh, tag=tag, mark=("head",)))
    # muzzle: a tapered tube from the stop to the nose, below the skull axis by `stop`
    mr0, mr1 = S["mr0"] * s, S["mr1"] * s
    M1 = poll + Rh @ V(0, -S["stop"] * s - .25 * mr1, HL - mr1)
    M0 = poll + Rh @ V(0, -S["stop"] * s * .55, max(HL * (1 - S["muz"]), 1.1 * s))
    mcol = coat.get("muzzle", base)
    prims.append(tube("muzzle", mcol, M0, M1, mr0, mr1, tag=tag, mark=("muzzle",)))
    # cheek / jowl + lower jaw
    J = poll + Rh @ V(0, -.62 * s, .72 * s)
    jk = S["jaw"]
    prims.append(ell("head", base, J, (s * .62 * (.6 + .4 * jk), s * .5 * jk + .01, s * .62 * jk + .01), R=Rh, tag=tag,
                     mark=("head",)))
    jo = math.radians(18 * P.get("mouth", 0))
    tip = M1 + Rh @ V(0, -mr1 * .55 - math.sin(jo) * mr1 * 1.5, -mr1 * .3)
    prims.append(tube("muzzle", mcol, J + Rh @ V(0, -.15 * s, .1 * s), tip, s * .3 * jk + .006, mr1 * .52, tag=tag,
                      mark=("muzzle",)))
    # nose pad (dogs, cats, foxes, bears, rabbits) or a soft muzzle with nostrils (horses, cows, deer)
    nc = coat.get("nose", (40, 30, 28))
    if S["ears"] in ("horse", "cow") or S["legs"] == "ungul":
        # rule: a grazer's head ends in a soft bulb of muzzle a little wider than the face above it, with the
        # nostrils on its front corners and the mouth line under them
        prims.append(ell("nose", nc, M1 + Rh @ V(0, -mr1 * .1, mr1 * .3), (mr1 * 1.05, mr1 * 1.0, mr1 * .8), R=Rh,
                         tag=tag, mark=("nose",)))
        for sd in (-1, 1):
            eyes.append((M1 + Rh @ V(sd * mr1 * .62, mr1 * .25, mr1 * .7), unit(Rh @ V(sd * .7, .2, .7)), mr1 * .2, "nostril"))
    else:
        prims.append(ell("nose", nc, M1 + Rh @ V(0, mr1 * .3, mr1 * .82), (mr1 * .5, mr1 * .38, mr1 * .32), R=Rh,
                         tag="nose", mark=("nose",)))
    if S.get("ruff") and on("tportrait"):
        # a lion's mane (critic8 18:19: a disc reads as an otter in a plate): tufted LOCKS radiating from behind the face,
        # longer below and behind, alternating two tones, over a core mass behind the skull
        mc = coat.get("mane", base)
        mc2 = _mixc(mc, (60, 36, 20), .35)
        prims.append(ell("mane", mc, C + Rh @ V(0, -.5 * s, -1.05 * s), (s * 1.2, s * 1.35, s * .9), R=Rh, tag="mane",
                         mark=("mane",)))
        nt = 22
        for i in range(nt):
            a = 2 * math.pi * (i + .5) / nt
            ca, sa = math.cos(a), math.sin(a)
            ln = s * (.7 + .4 * max(0.0, -sa) + .12 * (i % 2))          # longer under the chin / down the neck
            root = C + Rh @ V(ca * s * .75, sa * s * .8 - .25 * s, -.55 * s)
            tip = root + Rh @ V(ca * ln, sa * ln - .25 * ln * max(0.0, -sa), -.45 * ln)
            prims.append(tube("mane", mc if i % 2 else mc2, root, tip, s * .5, s * .22, tag="mane", mark=("mane",)))
    if S.get("ruff") is not None and on("tportrait"):
        # big-cat face cues (critic8 18:19): a heavy brow over wide-set eyes, a broad flat nose pad, the muzzle split
        prims.append(ell("head", base, C + Rh @ V(0, .42 * s, .62 * s), (s * .78, s * .22, s * .3), R=Rh, tag="head",
                         mark=("head",)))
        nc_ = coat.get("nose", (90, 60, 56))
        M1_ = poll + Rh @ V(0, -S["stop"] * s - .25 * S["mr1"] * s, HL - S["mr1"] * s)
        r1_ = S["mr1"] * s
        prims.append(ell("nose", nc_, M1_ + Rh @ V(0, r1_ * .32, r1_ * .78), (r1_ * .62, r1_ * .34, r1_ * .3), R=Rh, tag="nose",
                         mark=("nose",)))
        prims.append(tube("nose", (60, 40, 36), M1_ + Rh @ V(0, r1_ * .05, r1_ * .95), M1_ + Rh @ V(0, -r1_ * .55, r1_ * .85),
                          r1_ * .07, r1_ * .06, tag="nose", mark=("nose",)))
    # ears
    _ears(S, prims, C, Rh, s)
    # horns / antlers
    if S.get("horns"):
        hc = (228, 216, 190)
        for sd in (-1, 1):
            a = C + Rh @ V(sd * s * .55, s * .7, -s * .1)
            b = a + Rh @ V(sd * s * .9 * S["horns"], s * .35 * S["horns"], s * .2)
            c2 = b + Rh @ V(sd * s * .15 * S["horns"], s * .45 * S["horns"], s * .25)     # the horn curves up at the tip
            prims.append(tube("horn", hc, a, b, s * .22, s * .13, tag="horn", mark=("horn",)))
            prims.append(tube("horn", hc, b, c2, s * .13, s * .04, tag="horn", mark=("horn",)))
    if S.get("antlers"):
        ac = (196, 172, 136)
        for sd in (-1, 1):
            a = C + Rh @ V(sd * s * .4, s * .8, -s * .2)
            Ra = Rh
            b = a + Ra @ V(sd * s * .8, s * 2.2, -s * 1.3)
            c2 = b + Ra @ V(sd * s * .3, s * 1.6, s * .9)
            prims.append(tube("horn", ac, a, b, s * .11, s * .08, tag="horn", mark=("horn",)))
            prims.append(tube("horn", ac, b, c2, s * .08, s * .04, tag="horn", mark=("horn",)))
            for k, f in enumerate((.35, .75)):
                q = a + (b - a) * f
                prims.append(tube("horn", ac, q, q + Ra @ V(sd * s * .2, s * .9, s * .8), s * .065, s * .03, tag="horn",
                                  mark=("horn",)))
            prims.append(tube("horn", ac, b, b + Ra @ V(sd * s * .5, s * .7, -s * .6), s * .06, s * .03, tag="horn",
                              mark=("horn",)))
    # eyes (drawn after the raster, hidden when the skull is in front): on the cranium's front-side surface;
    # prey animals have them on the side, predators toward the front
    ef = S["eye_fwd"]
    for sd in (-1, 1):
        n = unit(Rh @ V(sd * (1.0 - ef * .7), .22, .35 + ef * .9))
        q = C + n * s * .92
        eyes.append((q, n, s * S["eye"], sd))


def _ears(S, prims, C, Rh, s):
    k = S["ears"]
    coat = S["coat"]
    base = coat.get("base")
    ec = base
    L = S["ear_len"] * s
    Wd = S["ear_w"] * s
    a = math.radians(S["ear_ang"])
    for sd in (-1, 1):
        if k in ("point", "horse", "long"):
            # rule: an ear is a cone split down its length - the back half is the furry shell, the cut face is the
            # opening that faces forward (painted pale / pink); a round cone reads as a horn
            b = C + Rh @ V(sd * s * .48, s * .62, -s * .12)
            dirv = unit(Rh @ V(sd * S.get("ear_splay", .32 if k != "long" else .18), math.cos(a), -math.sin(a)))
            n = unit(-(Rh[:, 2] - dirv * float(Rh[:, 2] @ dirv)) + Rh[:, 0] * sd * .25)
            prims.append(tube("ear", ec, b, b + dirv * L, Wd * .5, Wd * .07, tag="ear%d" % sd, mark=("ear", 0, 1),
                              clip=(n, float(n @ b) - Wd * .14)))
        elif k in ("flop", "hang"):
            # rule: a drop ear hangs from the top-back corner of the skull down beside the cheek (with gravity, not
            # with the head), flat against the head
            b = C + Rh @ V(sd * s * .72, s * .55, -s * .25)
            down = unit(V(0, -1, 0) * .8 + Rh @ V(sd * .25, -.3, .15))
            Re = _look(down, Rh[:, 0] * sd)
            prims.append(ell("ear", ec, b + down * L * .5, (Wd * .16, Wd * .78, L * .6), R=Re, tag="ear%d" % sd,
                             mark=("ear",)))
        elif k == "fold":
            b = C + Rh @ V(sd * s * .5, s * .7, -s * .05)
            prims.append(tube("ear", ec, b, b + Rh @ V(sd * s * .2, s * .2, s * .45), Wd * .45, Wd * .12, tag="ear%d" % sd,
                              mark=("ear",)))
        elif k == "round":
            b = C + Rh @ V(sd * s * .62, s * .72, -s * .15)
            prims.append(ell("ear", ec, b, (Wd * .35, Wd * .45, Wd * .3), R=Rh, tag="ear%d" % sd, mark=("ear",)))
        elif k == "cow":
            b = C + Rh @ V(sd * s * .8, s * .3, -s * .3)
            prims.append(tube("ear", ec, b, b + Rh @ V(sd * L, -L * .1, -L * .2), Wd * .35, Wd * .25, tag="ear%d" % sd,
                              mark=("ear",)))


def _tail(S, P, prims, pts, frames, mode):
    k = S["tail"]
    coat = S["coat"]
    col = coat.get("tail_col", coat.get("mane", coat.get("base")) if k in ("hair",) else coat.get("base"))
    R0 = frames[1]
    root = pts[0] + R0 @ V(0, -.06 * S["depth"], -.04)
    L = S["tail_len"]
    r = S["tail_r"]
    ang = S["tail_ang"] if P["tail"] is None else P["tail"]
    curl = S["tail_curl"] if P["tcurl"] is None else P["tcurl"]
    lat = P["tlat"]
    if k == "hair" and P["tail"] is None and _t16(S) and on("tlimb"):
        # rule 15 (head and tail clear of the body): a horse's tail leaves the croup in an arc and then falls - hung
        # straight down beside the hind legs it reads as a fifth leg
        ang, curl, r = 24, -72, r * .7
    if mode == "curl":
        ang, curl, lat = (12, 0, 230) if not P.get("bean") else (4, 0, 270)
    if mode in ("sit",):
        ang = max(ang, 70) if k not in ("curl", "stub", "pom") else ang
        lat = -60 if k not in ("curl", "stub", "pom") else 0
    if mode in ("lie",) and k not in ("curl", "stub", "pom"):
        ang, lat = 80, -50
    if k in ("stub", "pom"):
        c = root + R0 @ V(0, r * .3, -r * .5)
        prims.append(ell("tail", col, c, (r, r, r * (1.2 if k == "stub" else 1.0)), R=R0, tag="tail", mark=("tail", 0, 1)))
        return
    n = 7
    R = R0 @ rot_yaw(180) @ rot_pitch(-ang)
    p = root
    prof = {"hair": [.7, 1.0, 1.15, 1.2, 1.15, 1.0, .8, .6], "brush": [.45, .7, .95, 1.1, 1.15, 1.05, .85, .45],
            "thin": [1.0, .95, .9, .85, .8, .75, .7, .6], "whip": [1.0, .8, .65, .5, .4, .3, .25, .2],
            "flag": [1.0, 1.1, 1.0, .8, .6, .5, .4, .3], "curl": [.8, 1.0, 1.1, 1.1, 1.0, .9, .7, .5],
            "plume": [.6, .9, 1.1, 1.2, 1.15, 1.0, .8, .5], "tuft": [1.0, .8, .7, .6, .55, .5, .5, .5]}.get(k)
    if prof is None:
        prof = [1.0] * 8
    chain = [p]
    for i in range(n):
        R = R @ rot_pitch(curl / n) @ rot_yaw(lat / n)
        p = p + R[:, 2] * L / n
        rr = r * prof[i + 1]
        if p[1] < rr:
            # rule: a tail never goes through the ground - it lies along it (sitting, lying, curled)
            p = V(p[0], rr, p[2])
        chain.append(p)
    for i in range(n):
        prims.append(tube("tail", col, chain[i], chain[i + 1], r * prof[i], r * prof[i + 1], tag="tail",
                          mark=("tail", i / n, (i + 1) / n)))
    if k == "tuft":
        tc = coat.get("patches") or coat.get("mane") or (50, 40, 36)
        prims.append(ell("tail", tc, chain[-1], (r * 2.2, r * 3.2, r * 2.2), R=R, tag="tail", mark=("tail", .95, 1)))


def _legs(S, P, prims, pts, frames, Rb, mode):
    d = S["depth"]
    w = S["wid"] * d
    coat = S["coat"]
    base = coat.get("base")
    legs = {}
    fwd_w = unit(V(Rb[0, 2], 0, Rb[2, 2])) if abs(Rb[1, 2]) < .99 else V(0, 0, 1)
    up_w = V(0, 1, 0)
    for key in ("ff", "hf", "fn", "hn"):
        fore = key[0] == "f"
        sd = -1 if key[1] == "n" else 1          # near side = -x (the body's right, toward the viewer)
        u = .93 if fore else .1
        p, R = _frame_at(pts, frames, u)
        root = p + R @ V(sd * w * (.62 if fore else .66), -(.56 if fore else .4) * d, (.03 if fore else 0))
        # standing root height decides the leg's size (rule: legs fill the space under the body)
        if fore:
            hr = 1.0 - .56 * d
        else:
            hr = S["croup"] - .4 * d
        if fore and on("tscap") and _t16(S):
            # rule 6: the shoulder joint rides on the sliding scapula - it moves forward with a reaching foreleg and
            # back with a pushing one (the scapula pivots near the withers, ~.35 of the chest depth above the joint)
            a_ = math.radians(_scap(S, P, key))
            root = root + R @ V(0, 0, math.sin(a_) * .35 * d)
        leg = Leg(key, S, root, hr, sd)
        spec = dict(P["legs"].get(key, {}))
        # rule: a leg steps along ITS part of the spine (a curled sleeper's forelegs follow the bent front half)
        lf = V(R[0, 2], 0, R[2, 2])
        fwd = unit(lf) if np.linalg.norm(lf) > .2 else fwd_w
        up = up_w
        ang = None
        fold = spec.get("fold", 0.0)
        rest_toe = V(root[0], 0.0, root[2]) + fwd * leg.toe_dz
        toe = rest_toe + fwd * spec.get("dz", 0.0) + up * spec.get("y", 0.0)
        if mode in ("stand", "graze") or mode is None:
            pass
        if mode == "graze":
            pass
        if mode == "sit":
            if fore:
                toe = V(root[0], 0, root[2]) + fwd * (.08 if sd < 0 else .02)
            else:
                toe = V(root[0], 0, root[2]) + fwd * (leg.hr * .42)
                ang = (88, 92)
        elif mode == "lie":
            if S["legs"] == "ungul":
                if fore:
                    # rule: a lying horse / deer / cow folds the forelegs under the chest (knees bent back)
                    toe = V(root[0] * 1.1, .03, root[2]) + fwd * (-.05 if sd > 0 else .08)
                    fold = 1.0
                else:
                    toe = V(root[0] * 1.35, .03, root[2]) + fwd * (leg.hr * .55)
                    ang = (95, 95)
            else:
                if fore:
                    toe = V(root[0], 0, root[2]) + fwd * (leg.hr * (.95 if sd < 0 else .8))
                    ang = (85, 92)
                else:
                    toe = V(root[0] * 1.25, 0, root[2]) + fwd * (leg.hr * .58)
                    ang = (95, 95)
        elif mode == "side":
            bf, bu = Rb[:, 2], Rb[:, 1]
            toe = root - bu * leg.hr * .9 + bf * (leg.hr * (.25 if fore else -.15) + (.08 if sd < 0 else -.05))
            fwd, up = bf, bu
            fold = .15
        elif mode == "curl":
            # rule: curled up, the paws tuck under the chin and along the flank (they hardly show)
            inward = unit(np.cross(V(0, 1, 0), fwd)) * -1.0
            if fore:
                toe = V(root[0], 0, root[2]) + fwd * (leg.hr * .3) + inward * .06
                ang = (85, 92)
            else:
                toe = V(root[0], 0, root[2]) + fwd * (leg.hr * .3) + inward * .1
                ang = (95, 95)
        elif mode == "crouch":
            if fore:
                toe = V(root[0], 0, root[2]) + fwd * .03
            else:
                toe = V(root[0], 0, root[2]) + fwd * (leg.hr * .45)
                ang = (90, 92)
        elif mode == "rear":
            if fore:
                toe = root + fwd * (.3 if sd < 0 else .22) - up * leg.hr * .55
                fold = .95 if sd < 0 else .8
            else:
                toe = V(root[0], 0, root[2]) + fwd * (.25 if sd < 0 else .15)
        elif mode == "upright":
            if fore:
                toe = root + fwd * .2 - up * leg.hr * .6
                fold = .55
            else:
                toe = V(root[0], 0, root[2]) + fwd * (.18 if sd < 0 else .1)
                if S["legs"] == "planti" or S.get("hindfoot"):
                    ang = (90, 90)
        J = leg.solve(toe, fold, fwd, up, ang)
        legs[key] = leg
        _leg_prims(S, leg, J, prims, fore, key)
    return legs


def _leg_prims(S, leg, J, prims, fore, key):
    coat = S["coat"]
    base = coat.get("base")
    rr = leg.rad
    tag = "leg_" + key
    total = sum(leg.len)
    cum = [total]
    for l in leg.len:
        cum.append(cum[-1] - l)
    tf = [c / total for c in cum]      # 1 at the root, 0 at the toe
    typ = S["legs"]
    # rule: the forearm / gaskin carries the muscle: the tube swells just below the elbow / stifle then thins to the
    # bony lower leg (a stick of one width reads as a table leg)
    segs = [(0, 1, rr[0], rr[1] * 1.05), (1, 2, rr[1] * 1.1, rr[2]), (2, 3, rr[2] * .9, rr[3]), (3, 4, rr[3], rr[4] * .9)]
    if on("tlimb") and _t16(S):
        # rule 2 (animals.md; 3D World / vet pages): the upper arm and the thigh are INSIDE the body outline - drawn as
        # masses of the trunk (they melt into it), so the visible leg starts at the elbow / stifle; rule 17 (big shapes
        # first): the forearm / gaskin is a muscle mass that stays full for its upper half and then tapers to the bony
        # knee / hock, not a straight cone
        A, Bk = J[0], J[1]
        ax = Bk - A
        ln = float(np.linalg.norm(ax))
        if ln > 1e-6:
            Rl = _look(ax, V(1, 0, 0))
            k = 2.1 if not fore else 1.75
            prims.append(ell("body", base, A + ax * .42, (rr[0] * k * .8, rr[0] * k, ln * .62), R=Rl, tag="trunk",
                             mark=("body", "limb")))
        M = J[1] + (J[2] - J[1]) * .45
        segs = [(0, 1, rr[0], rr[1] * 1.05), (1, None, rr[1] * 1.15, rr[1] * .95), (None, 2, rr[1] * .95, rr[2]),
                (2, 3, rr[2] * .9, rr[3]), (3, 4, rr[3], rr[4] * .9)]
        tfm = tf[1] + (tf[2] - tf[1]) * .45
        for a, b, ra, rb in segs:
            pa = M if a is None else J[a]
            pb = M if b is None else J[b]
            fa = tfm if a is None else tf[a]
            fb = tfm if b is None else tf[b]
            prims.append(tube("leg", base, pa, pb, ra, rb, tag=tag, mark=("leg", fa, fb)))
        segs = []
    for a, b, ra, rb in segs:
        part = "leg"
        prims.append(tube(part, base, J[a], J[b], ra, rb, tag=tag, mark=("leg", tf[a], tf[b])))
    if typ == "ungul":
        # hoof: a short wedge, wider at the ground
        F, T = J[3], J[4]
        dv = unit(T - F)
        hc = coat.get("hoof", (48, 40, 36))
        prims.append(tube("hoof", hc, T - dv * rr[4] * 1.6, T + dv * rr[4] * .2, rr[4] * .95, rr[4] * 1.22, tag=tag,
                          mark=("hoof",)))
    else:
        T = J[4]
        F = J[3]
        fwd = unit(V(T[0] - F[0], 0, T[2] - F[2]) + V(0, 0, 1e-3))
        pr = rr[4]
        pc = coat.get("paw", base)
        Rp = _look(fwd if np.linalg.norm(fwd) > .1 else V(0, 0, 1), V(1, 0, 0))
        pk = (pr * 1.05, pr * .72, pr * 1.5) if typ != "planti" else (pr * 1.1, pr * .85, pr * 1.2)
        pcen = T + V(0, pr * .55, 0) + fwd * pr * .3
        prims.append(ell("paw", pc, pcen, pk, R=Rp, tag=tag, mark=("leg", 0, 0)))
        # toe grooves: the front of a paw splits into toes (drawn as features when the paw is big enough)
        S.setdefault("_toes", []).append((pcen + fwd * pk[2] * .82 + V(0, pk[1] * .1, 0), Rp, pk))


# ------------------------------------------------------------------------------------------------ paint
def _noise(p, sc, seed=0):
    from pydraw3d.sdf import fbm
    return fbm(np.asarray(p, float) * sc, 3, seed)


def paint(B, S, Pm, idx, Nm):
    """base colour per sample: each prim's colour, then the coat rules painted ON the body (model space)"""
    prims = B.prims
    coat = S["coat"]
    base = np.array(coat.get("base"), float)
    cols = np.array([p.col for p in prims], float)[idx]
    marks = [p.mark or ("",) for p in prims]
    kind = np.array([m[0] for m in marks])[idx]
    up_b = B.Rb[:, 1]
    fwd_b = B.Rb[:, 2]
    nup = Nm @ up_b
    is_body = (kind == "body") | (kind == "neck") | (kind == "head") | (kind == "muzzle")
    # rule: countershading - the belly, throat, chin and the inside of the legs are lighter (light from the sky
    # never reaches them, so animals evolved pale undersides); a soft border, wider on the barrel
    if "belly" in coat:
        bc = np.array(coat["belly"], float)
        wgt = _sm(.02, -.5, nup) * is_body
        if coat.get("mask") is not None:
            wgt = np.maximum(wgt, _sm(-.05, -.35, nup) * ((kind == "muzzle") | (kind == "head")))
        cols = cols * (1 - wgt[:, None]) + bc * wgt[:, None]
    if coat.get("mask") is not None:
        mc = np.array(coat["mask"], float)
        # rule: a pale mask on the muzzle and cheeks below the eye line (fox, husky, corgi)
        wgt = (kind == "muzzle") * _sm(.35, -.1, nup)
        cols = cols * (1 - wgt[:, None]) + mc * wgt[:, None]
    # leg param (1 at the root, 0 at the toe) for the leg tubes
    tl = np.ones(len(idx))
    tt = np.zeros(len(idx))
    te = np.zeros(len(idx))
    for i, p in enumerate(prims):
        m = p.mark or ("",)
        if m[0] in ("leg", "tail", "ear") and p.kind == "tube" and len(m) > 2:
            sel = idx == i
            if not sel.any():
                continue
            ab = p.b - p.a
            f = np.clip(((Pm[sel] - p.a) @ ab) / max(float(ab @ ab), 1e-9), 0, 1)
            v = m[1] + (m[2] - m[1]) * f
            if m[0] == "leg":
                tl[sel] = v
            elif m[0] == "tail":
                tt[sel] = v
            else:
                te[sel] = v
        elif m[0] == "leg":
            tl[idx == i] = 0.0
    legm = kind == "leg"
    if legm.any() and "belly" in coat and S["legs"] != "ungul":
        # inside / back of the legs pale too
        wgt = legm * _sm(.6, .9, tl) * .0
    if coat.get("points"):
        pc = np.array(coat.get("pts_col", (46, 34, 30)), float)
        wgt = legm * _sm(coat["points"] + .04, coat["points"] - .04, tl)
        cols = cols * (1 - wgt[:, None]) + pc * wgt[:, None]
    tailm = kind == "tail"
    if coat.get("tip") is not None and tailm.any():
        tc = np.array(coat["tip"], float)
        wgt = tailm * _sm(.78, .86, tt)
        cols = cols * (1 - wgt[:, None]) + tc * wgt[:, None]
    earm = kind == "ear"
    if earm.any():
        # rule: the ear opening (facing forward) is pale / pink inside, the back keeps the coat (a fox: black backs)
        inner = np.array(coat.get("inner_ear", (232, 170, 160) if S["name"] in ("cat", "kitten", "rabbit", "pig") else
                                  (236, 224, 206)), float)
        fwd_h = B.Rh[:, 2]
        wgt = earm * _sm(.15, .55, Nm @ fwd_h) * .85
        cols = cols * (1 - wgt[:, None]) + inner * wgt[:, None]
        if coat.get("ear_back") is not None:
            # (a fox's ears: black backs and black tips)
            wb = earm * np.maximum(_sm(.5, .62, te), _sm(-.1, -.4, Nm @ fwd_h))
            cols = cols * (1 - wb[:, None]) + np.array(coat["ear_back"], float) * wb[:, None]
    if coat.get("rump") is not None:
        # rule: a deer's white rump patch around the tail
        rc = np.array(coat["rump"], float)
        rel = Pm - B.croup
        zb = rel @ fwd_b
        wgt = ((kind == "body") | tailm) * _sm(-.02, -.1, zb) * _sm(-.32, -.18, rel @ up_b)
        cols = cols * (1 - wgt[:, None]) + rc * wgt[:, None]
    if coat.get("saddle") and coat.get("saddle_col") is not None:
        # rule: a dark saddle / blanket over the back (beagle, husky, German-shepherd-like coats), fading down the flank
        sc = np.array(coat["saddle_col"], float)
        wgt = ((kind == "body") | (kind == "neck") | (tailm & (tt < .8))) * _sm(.05, .45, nup)
        cols = cols * (1 - wgt[:, None]) + sc * wgt[:, None]
    if coat.get("spots") is not None:
        spc = np.array(coat["spots"], float)
        nz = _noise(Pm, 16, 5)
        wgt = _sm(.52, .55, nz) * ((kind == "body") | (kind == "neck") | (kind == "head") | legm | tailm)
        cols = cols * (1 - wgt[:, None]) + spc * wgt[:, None]
    if coat.get("face") is not None:
        # rule: siamese points - the mask over the muzzle, darker ears, legs and tail
        fc = np.array(coat["face"], float)
        wgt = (kind == "muzzle") * .9 + earm * .8 + tailm * _sm(.2, .6, tt) * .9
        cols = cols * (1 - wgt[:, None]) + fc * wgt[:, None]
    if coat.get("patches") is not None:
        # rule: Holstein patches - big irregular blots, bigger on the barrel, also on the head and legs
        pc = np.array(coat["patches"], float)
        nz = _noise(Pm, 3.2, 7)
        wgt = _sm(.46, .5, nz) * (kind != "nose") * (kind != "hoof") * (kind != "horn") * (kind != "ear")
        cols = cols * (1 - wgt[:, None]) + pc * wgt[:, None]
    if coat.get("stripes") is not None:
        # rule: tabby - mackerel stripes run DOWN the flank from the spine (rings on legs and tail), only on the top
        # and sides, warped by noise so they are not barcodes
        sc = np.array(coat["stripes"], float)
        rel = Pm - B.croup
        z = rel @ fwd_b + _noise(Pm, 6, 3) * .12
        band = np.sin(z * 2 * math.pi * 6.5)
        wb = (is_body & (kind != "muzzle")) * _sm(.45, .8, band) * _sm(-.35, .0, nup)
        wl = (legm | tailm) * _sm(.5, .85, np.sin((tl + tt) * 2 * math.pi * 5))
        wgt = np.maximum(wb, wl) * .85
        cols = cols * (1 - wgt[:, None]) + sc * wgt[:, None]
    # rule: the far-side legs (and far ear) are a value darker than the near ones - illustrators separate the four legs
    # by value, so two overlapping legs never read as one stick
    if on("crig_farleg"):
        far = np.array([p.tag in ("leg_ff", "leg_hf", "ear1") for p in prims])[idx]
        cols = cols * (1 - .2 * far[:, None])
    # rule: low-frequency coat mottling so a big flank is not flat plastic
    m = (_noise(Pm, 9, 11) - .5) * .12
    cols = cols * (1 + m[:, None] * is_body[:, None])
    return np.clip(cols, 0, 255)


# ------------------------------------------------------------------------------------------------ camera + draw
def _camera(B, S, pose, inst):
    """three-quarter view by default: the head turned toward us; gaits nearly in profile so the legs read; curled
    sleepers seen from above"""
    yaw = {"walk": 78, "trot": 82, "canter": 84, "gallop": 86, "rotary": 86, "leap": 84, "stand": 66, "graze": 72,
           "sit": 52, "howl": 62, "lie": 58, "lie_sleep": 64, "side": 72, "curl": 40, "rear": 80, "upright": 50}.get(pose, 70)
    pitch = {"curl": 38 if not on("tbean", "0") else 50, "lie": 16, "side": 30, "sit": 10}.get(pose, 9)
    if S["name"] in ("horse", "pony", "cow", "bull", "stag", "deer", "donkey"):
        pitch *= .6
    if S.get("hindfoot") and pose in ("upright", "crouch", "crouch_sleep"):
        yaw = 74      # rule: a rabbit reads in profile - the long ears and the long hind foot are its silhouette
    if pose == "curl" and B.eyes:
        # rule: a curled sleeper is drawn from the side its face is on (the face resting on the tail toward us),
        # otherwise the ring hides it
        trunk = [p.c for p in B.prims if p.tag == "trunk" and p.kind == "ell"]
        cen = np.mean(trunk, 0)
        hd = (B.eyes[0][0] + B.eyes[1][0]) * .5
        d = hd - cen
        yaw = math.degrees(math.atan2(-d[0], d[2])) + 25
    return yaw, pitch


def _cam(yaw, f, pitch, s, origin):
    """rig.core.Camera, looking DOWN for pitch > 0 whatever the core's sign convention (checked, not assumed)"""
    probe = core.Camera(0, 1, 30, 1.0, (0, 0)).view(V(0, 1, 0))[2]
    return core.Camera(yaw, f, pitch if probe > 0 else -pitch, s, origin)


def _bbox2(B, cam):
    xs, ys = [], []
    for p in B.prims:
        if p.kind == "ell":
            A = (cam.R @ p.axes.T).T
            ext = np.sqrt(((A * p.r[:, None]) ** 2).sum(0))
            c = cam.R @ p.c
            xs += [c[0] - ext[0], c[0] + ext[0]]
            ys += [c[1] - ext[1], c[1] + ext[1]]
        else:
            for q, r in ((p.a, p.ra), (p.b, p.rb)):
                c = cam.R @ q
                xs += [c[0] - r, c[0] + r]
                ys += [c[1] - r, c[1] + r]
    return min(xs), min(ys), max(xs), max(ys)


SUPPORTED = set(SP.H)


def _lum(c):
    return .3 * c[0] + .59 * c[1] + .11 * c[2]


def _mixc(a, b, t):
    return tuple(a[i] * (1 - t) + b[i] * t for i in range(3))


def _prompt_colour(S, inst):
    """rule: a colour named in the prompt owns the coat ("a black horse", "a white cat"): markings that would fight
    it go (patches, stripes on a black cat, pale points on a white horse), the belly keeps only a faint countershade,
    manes / stockings / masks stay where they still contrast"""
    if not getattr(inst, "color", None) and getattr(inst, "hair", None) and on("qcoat"):
        # (wave 14 qcoat, kept): the parser reads "ginger" / "blonde" as a hair colour; on an animal it is the coat
        inst.color = {"red": "orange", "blonde": "golden", "brown": "brown", "black": "black", "white": "white",
                      "gray": "gray", "orange": "orange"}.get(inst.hair)
    if not getattr(inst, "color", None):
        return
    from ..kit import color_of
    c = tuple(float(v) for v in color_of(inst))
    coat = dict(S["coat"])
    if not getattr(inst, "color_explicit", True):
        # an implied colour ("tabby" -> orange, "dalmatian" -> white) tints the coat but keeps the breed's markings
        coat["base"] = c
        if coat.get("stripes") is not None:
            coat["stripes"] = tuple(v * .62 for v in c)
        S["coat"] = coat
        return
    coat["base"] = c
    lc = _lum(c)
    if "belly" in coat:
        coat["belly"] = _mixc(c, coat["belly"], .3 if lc < 70 else .45)
    for k in ("patches", "spots", "saddle", "saddle_col"):
        coat.pop(k, None)
    if coat.get("stripes") is not None:
        coat["stripes"] = None if lc < 60 else tuple(v * .62 for v in c)
    if "mask" in coat:
        coat["mask"] = coat["belly"] if "belly" in coat else c
    if lc > 200:
        coat.pop("points", None)
        if "mane" in coat:
            coat["mane"] = _mixc(c, (150, 150, 156), .35)
    if lc < 60:
        if "mane" in coat:
            coat["mane"] = (22, 20, 22)
        if coat.get("pts_col") and _lum(coat["pts_col"]) < 80:
            coat.pop("points", None)
    if "muzzle" in coat and S["legs"] != "planti":
        coat["muzzle"] = _mixc(c, coat["muzzle"], .4)
    S["coat"] = coat


def draw(cv, ctx, inst, only_poses=None):
    """draw a quadruped on the pixel canvas from the rig. Returns False when this rig does not cover it (or the pose
    is not in only_poses)."""
    name = SP.lookup(inst.concept, getattr(inst, "word", ""))
    if name is None or name not in SP.H:
        return False
    pose = pose_of(inst, SP.get(name))
    parts = (getattr(inst, "attrs", None) or {}).get("parts") or {}
    # wave 16 (critic8 16:26): "a horse's head", "a fox face close up" is a HEAD close-up - the old drawers drew the
    # whole animal small; the rig frames the head (knob tportrait)
    headshot = on("tportrait") and ("head" in parts or "face" in parts) and pose in ("stand", "sit", "lie", "walk")
    if headshot:
        pose = "stand"
    S = species_row(name, pose)
    if only_poses is not None and pose not in only_poses and not headshot:
        return False
    _prompt_colour(S, inst)
    B = build(S, pose)
    f = -1 if getattr(inst, "facing", "right") == "left" else 1
    yaw, pitch = _camera(B, S, pose, inst)
    if (pose in GAITS16 and _gait_on(S) or pose == "stand" and _t16(S)) and on("tframe"):
        # wave 16 (rules 13 + 15): the stride phase (or the stance stagger) and the three-quarter view chosen by the
        # silhouette test
        t_, yaw, _ = choose_view(S, pose, f, pitch=pitch, yaws=(70, 78) if pose != "stand" else (58, 66, 74))
        B = build(S, pose, t_)
    # scale: the STANDING animal fills the layout box height (a lying animal keeps its body size)
    Bs = build(S, "stand") if pose != "stand" else B
    cam0 = _cam(90, 1, 0, 1.0, (0, 0))
    sx0, sy0, sx1, sy1 = _bbox2(Bs, cam0)
    s = inst.h / max(sy1 - min(sy0, 0), 1e-3)
    bw = getattr(inst, "w", None) or inst.h * inst.info.get("aspect", 1.3)
    s = min(s, bw * 1.08 / max(sx1 - sx0, 1e-3))
    cam = _cam(yaw, f, pitch, s, (0, 0))
    x0, y0, x1, y1 = _bbox2(B, cam)
    ground = inst.y
    clip = getattr(cv, "clip_y", None)
    if clip is not None and pose in ("lie", "lie_sleep", "side", "curl", "sit", "howl", "crouch", "crouch_sleep"):
        ground = clip     # compose sank the old sprite into the ground; the rig lies ON the ground line
    if (y1 - y0) * s > inst.h * 1.25:
        # a rearing / upright animal is taller than its box: keep it inside (slightly bigger than the box)
        s *= inst.h * 1.25 / ((y1 - y0) * s)
        cam = _cam(yaw, f, pitch, s, (0, 0))
        x0, y0, x1, y1 = _bbox2(B, cam)
    if (x1 - x0) * s > bw * 1.3:
        s *= bw * 1.3 / ((x1 - x0) * s)
        cam = _cam(yaw, f, pitch, s, (0, 0))
        x0, y0, x1, y1 = _bbox2(B, cam)
    # rule: the ground under the body's middle sits on the layout's ground line; the body is centred on the box
    gref = cam.R @ V(0, 0, float(B.croup[2] + B.withers[2]) * .5)
    oy = ground + gref[1] * s
    cam = _cam(yaw, f, pitch, s, (inst.x - ((x0 + x1) * .5) * s, oy))
    Hc = getattr(ctx, "H", None) or cv.h
    Wc = getattr(ctx, "W", None) or cv.w
    if headshot:
        cam = _portrait(B, f, inst, cv, tight=True)
        # a head close-up never shows the legs (a near foreleg rose into the bottom of the frame as a column)
        B.prims = [p for p in B.prims if not str(p.tag).startswith("leg_")]
    elif on("crig_portrait") and (inst.h >= .8 * Hc or inst.w >= .92 * Wc) and S["head_len"] <= .45 and pose in ("stand", "sit", "lie", "howl", "crouch"):
        # rule: an animal close-up is a head-and-shoulders portrait, like a pet portrait painter's: the face in 3/4
        # view filling the upper frame, the neck and chest running off the bottom edge
        cam = _portrait(B, f, inst, cv)
    rect = (0, 0, cv.w, cv.h)
    global _last
    _last = (B, cam)
    old_clip = cv.clip_y
    cv.clip_y = None
    try:
        R = raster_sdf(B.prims, cam, SS=2, blend=B.blend, attach=B.attach, rect=rect)
        if R is None:
            return False
        composite(cv, ctx, inst, R, B, S, cam, pose)
        if pose in ("gallop", "rotary", "canter") and _t16(S) and on("tspeed"):
            _speed_marks(cv, B, cam, f)
        if _t16(S) and on("tpaw") and not headshot:
            _paw_glyphs(cv, B, S, cam)
    finally:
        cv.clip_y = old_clip
    inst.form_skip = False
    return True


def _paw_glyphs(cv, B, S, cam):
    """the glyphs lane's paw / hoof symbol (pydraw/rig/glyphs.py paw(), hands_faces_pixel.md rules 1 + 6) at each foot: a
    hoof gets its dark cap at every size, a paw its toe splits once it is 4+ px wide; recorded now, restamped after the
    pixel finish where the foot is still the visible owner"""
    try:
        from . import glyphs as GL
    except Exception:
        return
    kind = "hoof" if S["legs"] == "ungul" else "paw"
    for k, leg in B.legs.items():
        toe = leg.j[-1]
        X, Y, _ = cam.to_screen(toe)
        w = 2 * leg.rad[4] * cam.scale * (1.2 if kind == "hoof" else 1.05)
        try:
            GL.paw(cv, X, Y, w, kind=kind)
        except Exception:
            return


def _speed_marks(cv, B, cam, f):
    """(night run2 rule, kept from the old drawers; critic8 17:09) speed lines streak behind a running animal and dust
    kicks up behind the hind feet: pale strokes at three heights of the body, beyond the tail; puffs on the ground"""
    sl = (236, 236, 230)
    cx, cy, _ = cam.to_screen(B.croup)
    wx, wy, _ = cam.to_screen(B.withers)
    L = abs(wx - cx) + 1e-3
    xs = []
    for p in B.prims:
        for q in ([p.c] if p.kind == "ell" else [p.a, p.b]):
            xs.append(cam.to_screen(q)[0])
    rear = min(xs) if f > 0 else max(xs)
    bot = cam.to_screen(B.croup - V(0, B.S["depth"], 0))[1]
    for k, v in enumerate((.35, .65, .95)):
        y = cy + (bot - cy) * v
        x0 = rear - f * L * (.08 + .06 * k)
        cv.capsule(x0, y, x0 - f * L * (.36 - .08 * (k % 2)), y, max(.6, L * .012), sl, .75)
    hz = min(float(B.legs[k].j[-1][2]) for k in ("hn", "hf"))
    g = cam.to_screen(V(float(B.croup[0]), 0.0, hz - .12))
    for du, r in ((0, .07), (-.2, .055), (-.38, .04)):
        cv.ellipse(g[0] + f * du * L, g[1] - r * L * .4, r * L * 1.2, r * L * .8, (214, 200, 172), 0, .8)


def _portrait(B, f, inst, cv, tight=False):
    long_head = B.S["head_len"] > .45 or (tight and B.S["legs"] == "ungul")
    yaw, pitch = (60 if long_head else 38), 6     # a horse / deer portrait is nearly in profile (its long face)
    if tight and on("tears"):
        # critic8 17:49: a head close-up turns further toward us so BOTH ears show (in near profile the far ear hides
        # behind the near one and that one reads as a horn)
        yaw = 46 if long_head else 30
    cam = _cam(yaw, f, pitch, 1.0, (0, 0))
    xs, ys = [], []
    for p in B.prims:
        if p.tag in ("head", "nose", "horn", "mane") or str(p.tag).startswith("ear"):
            pts = [p.c] if p.kind == "ell" else [p.a, p.b]
            for q in pts:
                v = cam.R @ q
                r = float(np.max(p.r)) if p.kind == "ell" else max(p.ra, p.rb)
                xs += [v[0] - r, v[0] + r]
                ys += [v[1] - r, v[1] + r]
    nb = cam.R @ B.nb
    top, bot = max(ys), min(min(ys), nb[1])
    cx = (min(xs) + max(xs)) * .5
    if tight:
        # a head close-up: the head (ears to chin) fills ~2/3 of the frame height and its width fits, the throat
        # running off the bottom edge
        hb = min(ys)
        s = min(cv.h * .66 / max(top - hb, 1e-3), cv.w * .86 / max(max(xs) - min(xs), 1e-3))
        return _cam(yaw, f, pitch, s, (cv.w * .5 - cx * s, cv.h * .14 + top * s))
    s = cv.h * (.64 if B.S["neck_len"] >= .3 else .5) / max(top - bot, 1e-3)
    return _cam(yaw, f, pitch, s, (cv.w * .5 - cx * s * 1.0 + f * cv.w * .06, cv.h * .1 + top * s))


def composite(cv, ctx, inst, R, B, S, cam, pose):
    SS, h, w = R.SS, R.H, R.W
    P = R.P
    hit = P >= 0
    if not hit.any():
        return
    Nm_all = np.zeros(R.N.shape, np.float32)
    # model-space normals (screen -> view -> model)
    Nv = R.N.copy()
    Nv[..., 1] *= -1
    Nm_all = Nv @ cam.R
    idx = np.nonzero(hit.ravel())[0]
    Pm = R.Pm.reshape(-1, 3)[idx]
    pid = P.ravel()[idx]
    Nm = Nm_all.reshape(-1, 3)[idx]
    cols = B.paintfn(Pm, pid, Nm) if hasattr(B, "paintfn") else paint(B, S, Pm, pid, Nm)
    # rule: crease / cavity shadow - probe a little way out along the normal: concave places (armpit, under the
    # belly, where the near leg meets the body, behind the ear) darken like an artist's core shadow
    fig = R.fig
    dl = 2.2 / cam.scale
    ao = np.clip(fig.eval(Pm + Nm * dl) / dl, 0, 1) * .5 + np.clip(fig.eval(Pm + Nm * dl * 2.5) / (dl * 2.5), 0, 1) * .5
    # resolve to canvas pixels: majority prim, mean colour of its samples, mean normal
    Hs, Ws = P.shape
    colf = np.zeros((Hs * Ws, 3), np.float32)
    colf[idx] = cols * (.62 + .38 * ao[:, None])
    best, n, cov, z = core.resolve(R, B.prims, cam)
    C = colf.reshape(h, SS, w, SS, 3).transpose(0, 2, 1, 3, 4).reshape(h, w, SS * SS, 3)
    Pp = P.reshape(h, SS, w, SS).transpose(0, 2, 1, 3).reshape(h, w, SS * SS)
    sel = (Pp >= 0)
    col = (C * sel[..., None]).sum(2) / np.maximum(1, sel.sum(-1))[..., None]
    L = ctx.L
    try:
        from ..concepts.animals import _DarkSheen
        if on("qsheen"):
            L = _DarkSheen(ctx.L)
    except Exception:
        pass
    edges = core.inner_edges(best, z, B.prims, max(1.2, cam.scale * .03))
    amp = {"shaggy": .13, "medium": .08}.get(S.get("fur"), 0.0)
    if amp and on("crig_furtex"):
        # rule: fur is drawn as strands, not airbrushed: a streak texture combed along the fur direction (the bone
        # axes: back along the body, down the legs, out along the tail), stronger on shaggy coats
        hh, ww = best.shape
        gy, gx = np.mgrid[0:hh, 0:ww]
        Y0, X0 = gy + R.y0, gx + R.x0
        rnd = ((np.sin(X0 * 12.9898 + Y0 * 78.233) * 43758.5453) % 1.0).astype(np.float32)
        axs = np.array([unit(p.b - p.a) if p.kind == "tube" else -p.axes[2] for p in B.prims] + [V(0, 0, 1)])
        av = axs[best] @ cam.R.T
        fdx, fdy = av[..., 0], -av[..., 1]
        nrm_ = np.sqrt(fdx * fdx + fdy * fdy) + 1e-6
        fdx, fdy = fdx / nrm_, fdy / nrm_
        acc = np.zeros_like(rnd)
        for k_ in (-2, -1, 0, 1, 2):
            sy = np.clip(np.round(gy + fdy * k_).astype(int), 0, hh - 1)
            sx = np.clip(np.round(gx + fdx * k_).astype(int), 0, ww - 1)
            acc += rnd[sy, sx]
        st = acc / 5 - .5
        skin = np.isin(best, [i for i, p in enumerate(B.prims) if p.part in ("nose", "hoof", "horn", "collar", "eye")])
        col = col * (1 + (amp * 2.2 * st * ~skin)[..., None])
    pixel = cv.ss == 1
    x0, y0 = R.x0, R.y0
    part_of = np.array([PART_IDS.get(p.part, 200) for p in B.prims] + [0], np.int32)
    nb = getattr(cv, "nbuf", None)
    if nb is None:
        nb = np.zeros((cv.h, cv.w, 3), np.float32)
        cv.nbuf = nb
    zb = getattr(cv, "zbuf", None)
    if zb is None:
        zb = np.zeros((cv.h, cv.w), np.float32)    # height toward the viewer (px) inside the figure, for the G-buffer
        cv.zbuf = zb
    zfin = z[np.isfinite(z)]
    zmin = float(zfin.min()) if zfin.size else 0.0
    fd = getattr(cv, "fdir", None)
    if fd is None:
        fd = np.zeros((cv.h, cv.w, 2), np.float32)
        cv.fdir = fd
    # fur / feather direction per prim: along a tube from root to tip (legs down, tail out, ears up), backward along
    # an ellipsoid's long axis (the body and head: fur lies from the nose toward the tail; the neck: down)
    ax = np.array([unit(p.b - p.a) if p.kind == "tube" else -p.axes[2] for p in B.prims] + [V(0, 0, 1)])
    cid = cv.cur_id
    if cid is not None and getattr(cv, "part", None) is None:
        cv.part = [[0] * cv.w for _ in range(cv.h)]
    clip = cv.clip_y
    rows_y, cols_x = np.nonzero(cov > 0)
    for yy, xx in zip(rows_y, cols_x):
        Y, X = y0 + yy, x0 + xx
        if Y < 0 or Y >= cv.h or X < 0 or X >= cv.w:
            continue
        a = float(cov[yy, xx])
        if pixel:
            if a < .5:
                continue
            a = 1.0
        nx, ny, nz = (float(v) for v in n[yy, xx])
        c = L.shade(tuple(float(v) for v in col[yy, xx]), nx, ny, nz)
        if edges[yy, xx]:
            # rule: where a near form overlaps a far one (the near leg over the belly, the head over the shoulder)
            # its edge gets a soft dark line, like an illustrator's overlap line
            c = (c[0] * .62, c[1] * .6, c[2] * .64)
        p = cv.px[Y][X]
        p[0] += (c[0] - p[0]) * a
        p[1] += (c[1] - p[1]) * a
        p[2] += (c[2] - p[2]) * a
        if a >= .5:
            if cid is not None:
                cv.ids[Y][X] = cid
                cv.part[Y][X] = int(part_of[best[yy, xx]])
            nb[Y, X] = (nx, ny, nz)
            if np.isfinite(z[yy, xx]):
                zb[Y, X] = float(z[yy, xx]) - zmin + 1.0
            b = best[yy, xx]
            if b >= 0:
                av = cam.R @ ax[b]
                v = np.array([f_ * 1.0 for f_ in (av[0], -av[1])])
                fd[Y, X] = v / (np.linalg.norm(v) + 1e-9)
    _eyes(cv, ctx, inst, R, B, S, cam, z, pose)
    if B.closed and B.eyes and S.get("legs") not in ("bird", "fish"):
        # rule (kept from the old sleepers): z's rise from a sleeping animal's head
        try:
            from ..concepts.core import zzz
            X, Y, _ = cam.to_screen((B.eyes[0][0] + B.eyes[1][0]) * .5)

            class _F:
                pass
            F_ = _F()
            F_.cv, F_.s = cv, inst.h * .9
            F_.P = lambda u, v: (X + u * F_.s, Y - v * F_.s)
            zzz(F_, .12, .3, night=getattr(ctx, "time", "day") == "night")
        except Exception:
            pass


def _eyes(cv, ctx, inst, R, B, S, cam, z, pose):
    """eyes: drawn where the eye point is not hidden behind the skull / muzzle; at least one pixel; closed = a
    short downward arc; a catch-light when the eye is big enough"""
    s = cam.scale
    ec = S.get("eye_col")
    for q, Rp, pk in getattr(B, "toes", []):
        X, Y, Zs = cam.to_screen(q)
        xi, yi = int(X) - R.x0, int(Y) - R.y0
        w_px = pk[0] * s
        if w_px < 2.2 or not (0 <= yi < z.shape[0] and 0 <= xi < z.shape[1]) or Zs < z[yi, xi] - max(2.0, w_px * .9):
            continue
        for k_ in (-1, 1):
            a = q + Rp[:, 0] * pk[0] * .33 * k_
            b = a - Rp[:, 2] * pk[2] * .35 + V(0, pk[1] * .25, 0)
            Xa, Ya, _ = cam.to_screen(a)
            Xb, Yb, _ = cam.to_screen(b)
            cv.capsule(Xa, Ya, Xb, Yb, max(.35, w_px * .05), (40, 30, 28), .55)
    for q, nrm, r, sd in B.eyes:
        if sd == "nostril":
            X, Y, Zs = cam.to_screen(q)
            xi, yi = int(X) - R.x0, int(Y) - R.y0
            if 0 <= yi < z.shape[0] and 0 <= xi < z.shape[1] and Zs >= z[yi, xi] - 1.5 and (cam.R @ nrm)[2] > .1 \
                    and r * s > .45:
                rp = max(.5, r * s)
                cv.ellipse(X, Y, rp * .8, rp, (36, 26, 26), 0, .8)
            continue
        X, Y, Zs = cam.to_screen(q + nrm * r * .3)
        xi, yi = int(X) - R.x0, int(Y) - R.y0
        if not (0 <= yi < z.shape[0] and 0 <= xi < z.shape[1]):
            continue
        if Zs < z[yi, xi] - max(1.5, r * s * .8):
            continue      # hidden behind the head
        facing = (cam.R @ nrm)[2]
        if facing < -.15:
            continue
        rp = max(.55, r * s * (.55 + .45 * max(facing, 0)))
        if B.closed:
            w_ = max(.5, rp * .3)
            cv.capsule(X - rp, Y - rp * .1, X + rp, Y - rp * .1, w_, (30, 22, 24))
            continue
        if ec and rp > 1.2:
            cv.ellipse(X, Y, rp * 1.05, rp, ec)
            cv.ellipse(X, Y, rp * .45, rp * .9, (20, 16, 16))
        else:
            cv.ellipse(X, Y, rp * 1.05, rp, (22, 16, 16))
        if rp > 1.6:
            cv.ellipse(X - rp * .3, Y - rp * .35, max(.5, rp * .28), max(.5, rp * .28), (250, 248, 240))


# ------------------------------------------------------------------------------------------------ pydraw3d output
# lead (critic7 21:49): horse only by default - dog / bear cost ~7x render time in 3D for a small gain (crig3d=1 = every species)
# lead (critic8 17:09): dog breeds and bear too - tetrapod r1 cut the cost to ~2x (retriever 1.8 -> 4.3 s, bear 2.0 -> 4.0 s cold)
RIG3D = {"horse", "pony", "dog", "retriever", "labrador", "husky", "beagle", "dalmatian", "dachshund", "corgi", "greyhound", "terrier",
         "puppy", "bear"}


def rig3d_default(inst):
    """the species whose 3D the rig draws by default (critic7 21:23)"""
    return SP.lookup(getattr(inst, "concept", None), getattr(inst, "word", "")) in RIG3D


def to_parts(inst, col=None):
    """the same rig as pydraw3d Parts (knob crig3d): one SDF Part per volume (ellipsoid / round cone) in pydraw3d's
    quadruped frame (long axis +x, ground y=0, standing height 1), blended like the pixel figure (the trunk melts,
    legs / head melt into it, ears / feathers stay crisp), coloured per volume: coat, a pale belly shell below the
    countershading line, dark points on the lower legs, the tail tip, hooves, nose. Returns a pose Model or None."""
    from pydraw3d.models import Part
    from pydraw3d.pose import finish_posed
    from .sdfraster import prim_sdf
    name = SP.lookup(getattr(inst, "concept", None), getattr(inst, "word", ""))
    if name is None or name not in SP.H:
        return None
    # wave 16 rules in 3D only with t16_3d=1 until critic8 has seen them (the 3D horse default stays the wave-15 rig)
    S = species_row(name, pose_of(inst, SP.get(name)) if on("t16_3d", "0") else "-")
    if getattr(inst, "color", None) and col is not None:
        inst_c = inst.color
        _prompt_colour(S, inst)
    pose = pose_of(inst, S)
    t_ = None
    if (pose in GAITS16 and _gait_on(S) or pose == "stand" and _t16(S)) and on("tframe"):
        t_ = choose_view(S, pose, 1, yaws=(80,), pitch=6)[0]      # rules 13 + 15 (the 3D camera is near profile)
    B = build(S, pose, t_)
    Bs = build(S, "stand")
    coat = S["coat"]
    M = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], float)      # rig (x left, y up, z fwd) -> 3D (x fwd, y up, z)
    Mi = M.T
    order = ["trunk", "head", "nose", "mane", "tail", "horn"]
    tags = sorted(set(p.tag for p in B.prims), key=lambda t: order.index(t) if t in order else 10)
    parts = []
    base = coat.get("base")

    def mk(pr, k, colr, shell=None):
        def fn(q, pr=pr, shell=shell):
            p = q @ Mi.T          # (wave 16: no np.asarray - a traced array must stay traced so the scene compiler can take it)
            d = prim_sdf(pr, p)
            if shell is not None:
                n, d0 = shell
                d = np.maximum(d - .006, p @ n - d0)
            return d
        parts.append(Part(fn, colr, k=k, spec=.12, rough=.78, tex="fur" if S.get("fur") != "sleek" else None))
    first = True
    for t in tags:
        k_in = B.blend.get(t, 0.0)
        att = B.attach.get(t, (0.0, None))[0]
        for i, pr in enumerate([p for p in B.prims if p.tag == t]):
            m = pr.mark or ("",)
            c = pr.col
            if m[0] == "leg" and coat.get("points") and len(m) > 2 and max(m[1], m[2]) <= coat["points"] + .05:
                c = coat.get("pts_col", c)
            if m[0] == "tail" and coat.get("tip") is not None and len(m) > 2 and m[1] >= .78:
                c = coat["tip"]
            mk(pr, 0.0 if first else (k_in if i else att), c)
            first = False
            if t == "trunk" and pr.kind == "ell" and coat.get("belly") is not None:
                up = B.Rb[:, 1]
                ext = math.sqrt(float(((pr.axes[:, 1] * pr.r) ** 2).sum()))
                mk(pr, 0.0, coat["belly"], shell=(up, float(up @ pr.c) - ext * .35))
    lo = np.full(3, 1e9)
    hi = np.full(3, -1e9)
    from .sdfraster import prim_bound
    for pr in Bs.prims:
        c, r = prim_bound(pr)
        lo, hi = np.minimum(lo, c - r * .6), np.maximum(hi, c + r * .6)
    href = float(_bbox2(Bs, _cam(90, 1, 0, 1.0, (0, 0)))[3])
    head = M @ (B.eyes[0][0] if B.eyes else B.withers)
    out = finish_posed(parts, href, {"head": head, "mouth": head, "saddle": M @ ((B.croup + B.withers) * .5)})
    return out


def _register_part_names():
    """gbuf.PART_NAMES[id] = name for the creature parts (G.part / G.mat read them)"""
    try:
        from .. import gbuf
        gbuf._part_names()
        # names chosen so gbuf.part_material's keywords give the right material (feather groups -> feather, hooves /
        # horns / beaks -> horn, nose -> skin, eyes -> glass); body parts keep the object's material (fur / feather)
        rename = {"primary": "primary feather", "secondary": "secondary feather", "covert": "covert feather",
                  "face": "facial disc feather", "paw": "hoof"}
        for k, v in PART_IDS.items():
            if v not in gbuf.PART_NAMES or str(gbuf.PART_NAMES[v]) == k:
                gbuf.PART_NAMES[v] = rename.get(k, k)
    except Exception:
        pass


_register_part_names()
