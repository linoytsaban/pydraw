"""pydraw.anatomy.person (wave 17, body lane): one whole neutral person assembled from the atelier's parts on the
existing rig skeleton (pydraw.rig.human.solve "stand" with its tilts zeroed: no new poses).

  skeleton(sex, age, build)  -> J: joints in METRES in depict's frame (+x = the subject's left, +y up, +z forward,
                                the floor at y = 0), the chest / pelvis rotations and H (head height, metres)
  frames(J)                  -> the attachment frames the other lanes build on (posted on the board, round 0):
                                "neck"  o = pit of the neck, R rows = (left, neck axis tilted forward, forward)
                                "wrist_l/_r"  o = wrist joint, R rows = (thumb side t, distal d, palm normal n)
                                "ankle_l/_r"  o = ankle joint, R rows = (outward, up, toes forward)
                                each with H and named points (see frames()).
  Person(...)                -> the assembled Part: head + neck (head lane; stand-in until accepted), torso, limbs,
                                hands and feet (hands lane; stand-ins until accepted), cloth shells (cloth.py).
                                Parts melt into their parent only near their joint (a blend radius that fades with
                                distance from the joint), so a hanging arm never webs onto the hip and the knees
                                never melt together.

Rules only, pure numpy, CPU only."""
import numpy as np
from .core import Part, Placed, Sculpt, ellipsoid, rbox, round_cone, smin, _v, SKIN, SHOE, MAT
from .torso import Torso, axes_from, smoothstep

HEAD_M = {"adult": .23, "teen": .225, "child": .205, "toddler": .19, "old": .225}   # head height in metres (est)


def skeleton(fem=False, age="adult", build="normal", stance=.30):
    """the rig's neutral standing skeleton in metres. stance: half the distance between the ankles in head heights
    (est .30: the femurs converge to the knees, R18 ck12; hip socket, knee and ankle stay in one line)"""
    from pydraw.rig import human
    C = human.canon(age, bool(fem), None, build)
    over = dict(pelvis=(0, 0, 0), spine=(0, 0, 0), neck=(0, 0, 0), shift=0, weight=None, look=0,
                near_arm=("dir", (.07, -1, .0), .985, human.P_ELB), far_arm=("dir", (.07, -1, .0), .985, human.P_ELB),
                near_leg=("ground", (0, 0), 0, human.P_KNEE), far_leg=("ground", (0, 0), 0, human.P_KNEE))
    B = human.solve(C, "stand", None, f=1, opts=dict(over=over))
    hh = C["hh"]
    H = HEAD_M.get(age, .23)
    k = H / hh                                   # rig units (standing height 1) -> metres
    x0 = (B.sho[1][0] + B.sho[-1][0]) / 2        # centre the body on x = 0 (the rig's gesture shifts it a little)
    off = _v((x0, 0, 0))

    def m(v):
        return (_v(v) - off) * k
    J = dict(H=H, hh=hh, k=k, C=C, age=age, fem=bool(fem), build=build)
    J["neck_base"] = m(B.neck_base)
    J["head_pivot"] = m(B.head_pivot)
    J["chin_y"] = C["chin"] * k
    J["crown_y"] = C["crown"] * k
    J["Rc"], J["Rp"], J["Rh"] = np.eye(3), np.eye(3), np.eye(3)
    # symmetric arms (the far side mirrored onto the near side's solve: identical by construction)
    for s, sd in ((1, "l"), (-1, "r")):
        for key, src in (("sho", B.sho), ("elb", B.elb), ("wri", B.wri)):
            v = m(src[1])
            # the deltoid span reads ~2.5 head widths, not 3 (critic9 r4): the arm hangs .06 H closer in on a man
            v = v - _v((np.sign(v[0]) * (.06 if not fem else .02) * H, 0, 0))
            J[key + "_" + sd] = _v((s * abs(v[0]), v[1], v[2]))
    # legs: from the rig's hip joints toward ankles at +-stance, the leg nearly straight (a relaxed knee: the rig's
    # 2-bone IK at 99.6 % reach); the rig's canon lengths are kept and the whole figure is lifted so the floor is y = 0
    from pydraw.rig.core import ik2
    l1, l2 = C["thigh"] * k, C["shin"] * k
    for s, sd in ((1, "l"), (-1, "r")):
        hip = m(B.hip[1])
        hip = _v((s * abs(hip[0]), hip[1], 0.0))
        tgt = _v((s * stance * H, C["ankle_y"] * k, 0.0))
        dv = (tgt - hip) / np.linalg.norm(tgt - hip)
        knee, ank2 = ik2(hip, hip + dv * (l1 + l2) * .996, l1, l2, _v((0, 0, 1)))
        J["hip_" + sd], J["knee_" + sd], J["ankle_" + sd] = hip, knee, ank2
    lift = C["ankle_y"] * k - J["ankle_l"][1]
    for key in list(J):
        if isinstance(J[key], np.ndarray) and J[key].shape == (3,):
            J[key] = J[key] + _v((0, lift, 0))
    J["chin_y"] += lift
    J["crown_y"] += lift
    J["hipc"] = (J["hip_l"] + J["hip_r"]) / 2
    # the hand covers the face (hairline -> chin, ~.86 H; Loomis / hand_foot.md): the rig's hand (.73 H) is a little
    # short for a hand drawn at hero size, so the hand length is set from the face (.80 H adult), the wrist stays put
    J["hand_len"] = max(C["hand"] * k, (.80 if age not in ("child", "toddler") else .70) * H)
    J["foot_len"] = C["foot"] * k
    J["ankle_y"] = C["ankle_y"] * k
    return J


def frames(J, neck_tilt=17.0):
    """attachment frames (rows = local axes in world, depict's convention) for the head / hands / feet lanes"""
    H = J["H"]
    from .torso import table
    T = table(1.0 if J["fem"] else 0.0, 1.0 if J["age"] in ("child", "toddler") else 0.0)
    nb = J["neck_base"]
    a = np.radians(neck_tilt)
    ny = _v((0, np.cos(a), np.sin(a)))            # the neck axis tilted forward (head_neck_hair R9, 15-20 deg est)
    F = {}
    pit = nb + _v((0, -.10, T["neck_r"] * 1.25)) * H
    F["neck"] = dict(o=pit, R=np.stack([_v((1, 0, 0)), ny, np.cross(_v((1, 0, 0)), ny)]), H=H,
                     pit=pit, nape=nb + _v((0, .08, -T["neck_r"] * 1.2)) * H, neck_base=nb,
                     head_pivot=J["head_pivot"], chin_y=J["chin_y"], crown_y=J["crown_y"],
                     neck_rx=T["neck_r"] * H, neck_rz=T["neck_r"] * 1.15 * H)
    for s, sd in ((1, "l"), (-1, "r")):
        e, w = J["elb_" + sd], J["wri_" + sd]
        # WRIST (hands lane 08:40 / 08:42): origin = wrist joint centre, y = distal (elbow -> wrist), z = dorsal (the back
        # of the hand), x = y cross z (radial on the LEFT hand, ulnar on the right: a proper rotation for both).
        # Neutral stand: palm toward the thigh -> dorsal = outward (+s x), thumb forward.
        y = (w - e) / np.linalg.norm(w - e)
        z = _v((s, 0, 0)) - y * float(y[0] * s)
        z /= np.linalg.norm(z)
        x = np.cross(y, z)
        F["wrist_" + sd] = dict(o=w, R=np.stack([x, y, z]), cols=np.stack([x, y, z], 1), x=x, y=y, z=z, side=s, H=H,
                                unit=J["hand_len"], hand_L=J["hand_len"], hand_len=J["hand_len"],
                                w=.30 * H * (.85 if J["fem"] else 1.0))
        # ANKLE (hands lane): origin = ankle joint (talus top), y = forward (toes), z = up, x = y cross z (lateral on the
        # RIGHT foot, medial on the left); the sole plane is z_local = -ankle_h; unit foot_L
        ank = J["ankle_" + sd]
        y = _v((0, 0, 1))
        z = _v((0, 1, 0))
        x = np.cross(y, z)
        F["ankle_" + sd] = dict(o=ank, R=np.stack([x, y, z]), cols=np.stack([x, y, z], 1), x=x, y=y, z=z, side=s, H=H,
                                unit=J["foot_len"], foot_L=J["foot_len"], foot_len=J["foot_len"], ankle_h=float(ank[1]),
                                floor_y=0.0, mall_in=ank + _v((-s * .11, .06, 0)) * H,
                                mall_out=ank + _v((s * .11, 0, -.04)) * H)
    return F


# ------------------------------------------------------------------------------------------------ stand-ins
class StandInFoot(Part):
    """a plain foot wedge (until the hands lane's foot is accepted): heel block, instep sloping to the toes"""
    name = "foot_standin"

    def __init__(self, Fa, mat=SKIN):
        super().__init__()
        o, R, H, L = Fa["o"], Fa["R"], Fa["H"], Fa["foot_len"]
        fw, up = R[1], R[2]
        y0 = -o[1]
        heel = o + fw * (-.18 * L) + up * (y0 * .55)
        toe = o + fw * (.78 * L) + up * (y0 * .55)
        mid = o + fw * (.25 * L) + up * (y0 * .45)
        S = self.S
        S.add(lambda p: round_cone(p, heel, mid, .25 * L * .55, .26 * L * .55), mat=mat, bound=((heel + mid) / 2, .5 * L))
        S.add(lambda p: round_cone(p, mid, toe, .26 * L * .5, .14 * L * .55), k=.03 * L, mat=mat, bound=((mid + toe) / 2, .6 * L))
        S.inter(lambda p: -(p[:, 1] - 0.0) * 1.0, k=.005)   # flat sole on the floor


class StandInHand(Part):
    """a mitt: palm box + finger block + thumb cone (until the hands lane's hand is accepted)"""
    name = "hand_standin"

    def __init__(self, Fw):
        super().__init__()
        o, R, Lh, w = Fw["o"], Fw["R"], Fw["hand_len"], Fw["w"]
        t, d, n = R[0] * Fw["side"], R[1], -R[2]          # thumb side, distal, palm normal
        Rl = np.stack([t, d, n]) if np.linalg.det(np.stack([t, d, n])) > 0 else np.stack([-t, d, n])
        pc = o + d * (.25 * Lh)
        S = self.S
        S.add(lambda p: rbox(p, pc, _v((w * .55, .25 * Lh, w * .2)), w * .15, Rl), bound=(pc, .4 * Lh))
        fc = o + d * (.68 * Lh) + n * (w * .06)
        S.add(lambda p: rbox(p, fc, _v((w * .5, .22 * Lh, w * .14)), w * .12, Rl), k=.01, bound=(fc, .4 * Lh))
        a = o + d * (.12 * Lh) + t * (w * .4) + n * (w * .1)
        b = o + d * (.5 * Lh) + t * (w * .55) + n * (w * .35)
        S.add(lambda p: round_cone(p, a, b, w * .2, w * .1), k=.012, bound=((a + b) / 2, .4 * Lh))


class StandInHead(Part):
    """head + neck stand-in: depict's EggHead placed on the neck frame, with a tilted neck cylinder"""
    name = "head_standin"

    def __init__(self, J, Fn):
        super().__init__()
        from .core import EggHead
        H = J["H"]
        head_mid = _v((0, (J["chin_y"] + J["crown_y"]) / 2, J["head_pivot"][2] + .1 * H))
        self.head = Placed(EggHead(H), t=head_mid)
        nb, ny = Fn["neck_base"], Fn["R"][1]
        a = nb + _v((0, -.15, 0)) * H
        b = nb + ny * (.75 * H)
        r0, r1 = Fn["neck_rx"], Fn["neck_rx"] * .95
        self.S.add(lambda p: round_cone(p, a, b, r0, r1), bound=((a + b) / 2, .8 * H))

    def eval(self, p, want_mat=False):
        if want_mat:
            d0, m0 = self.S.eval(p, True)
            d1, m1 = self.head.eval(p, True)
            d = smin(d0, d1, .02)
            return d, np.where(d1 < d0 + .005, m1, m0)
        return smin(self.S.eval(p), self.head.eval(p), .02)

    def bounds(self):
        a, b = self.S.bounds(), self.head.bounds()
        return np.minimum(a[0], b[0]), np.maximum(a[1], b[1])

    def landmarks(self):
        return self.head.landmarks()

    def lines(self):
        return self.head.lines()

    def albedo(self, P, N, mat):
        return self.head.albedo(P, N, mat)


# ------------------------------------------------------------------------------------------------ assembly
def smin_var(a, b, k):
    """smooth-min with a per-point blend radius k (array): 0 -> a hard min"""
    kk = np.maximum(k, 1e-9)
    h = np.clip(.5 + .5 * (b - a) / kk, 0, 1)
    out = b + (a - b) * h - kk * h * (1 - h)
    return np.where(k > 1e-7, out, np.minimum(a, b))


class Assembly(Part):
    """skin parts melted into a parent only near a joint (k fades from k at the joint to 0 at radius rad), then the
    cloth shells hard-min'd on top (cloth owns its pixels where it is the nearer surface)"""
    name = "person"

    def __init__(self, root, attach=(), cloth=()):
        self.root = root
        self.attach = list(attach)          # (part, joint point, k, rad)
        self.cloth = list(cloth)            # parts (material = their own)
        self._b = [p.bounds() for p in [root] + [a[0] for a in self.attach] + self.cloth]

    def _lb(self, i, p):
        lo, hi = self._b[i]
        q = np.maximum(np.maximum(lo - p, p - hi), 0)
        return np.sqrt((q * q).sum(-1))

    def eval(self, p, want_mat=False):
        if want_mat:
            d, m = self.root.eval(p, True)
        else:
            d = self.root.eval(p)
        for i, (part, J0, k, rad) in enumerate(self.attach, 1):
            lb = self._lb(i, p)
            need = lb < d + k
            if not need.any():
                continue
            kk = k * (1 - smoothstep(rad * .35, rad, np.sqrt(((p[need] - J0) ** 2).sum(-1))))
            if want_mat:
                e, me = part.eval(p[need], True)
                take = e < d[need]
                dn = d.copy()
                dn[need] = smin_var(e, d[need], kk)
                mm = m.copy()
                mm[np.nonzero(need)[0][take]] = me[take]
                d, m = dn, mm
            else:
                d = d.copy()
                d[need] = smin_var(part.eval(p[need]), d[need], kk)
        n0 = 1 + len(self.attach)
        for j, part in enumerate(self.cloth):
            lb = self._lb(n0 + j, p)
            need = lb < d
            if not need.any():
                continue
            if want_mat:
                e, me = part.eval(p[need], True)
                take = e < d[need]
                idx = np.nonzero(need)[0][take]
                d = d.copy()
                d[idx] = e[take]
                m = m.copy()
                m[idx] = me[take]
            else:
                d = d.copy()
                d[need] = np.minimum(d[need], part.eval(p[need]))
        return (d, m) if want_mat else d

    def bounds(self):
        lo = np.min([b[0] for b in self._b], 0)
        hi = np.max([b[1] for b in self._b], 0)
        return lo, hi

    def _parts(self):
        return [self.root] + [a[0] for a in self.attach] + self.cloth

    def landmarks(self):
        out = {}
        for part in self._parts():
            for k, v in part.landmarks().items():
                out[k if k not in out else part.name + "." + k] = v
        return out

    def lines(self):
        out = {}
        covered = {g.name for g in self.cloth}
        for part in self._parts():
            if part is self.root and covered & {"tshirt", "dress"}:
                continue                       # the torso's drawn lines are under the shirt
            if part.name.startswith("leg_") and covered & {"trousers", "dress"}:
                continue
            for k, v in part.lines().items():
                out[k if k not in out else part.name + "." + k] = v
        return out

    def albedo(self, P, N, mat):
        out = None
        for part in self._parts():
            if part.name.startswith("head"):
                a = part.albedo(P, N, mat)
                if a is not None:
                    out = a
        cols = getattr(self, "colors", None)
        if cols:
            if out is None:
                out = np.full((len(P), 3), np.nan, np.float32)
            for m, c in cols.items():
                s_ = mat == m
                if s_.any():
                    out[s_] = c
        return out

    def face_frame(self):
        return None


def torso_study(fem=0.0, child=0.0, fat=.35, muscle=.4):
    """the torso alone with the neck stump (the atelier's first study sheet)"""
    age = "child" if child > .5 else "adult"
    J = skeleton(fem > .5, age)
    return Torso(J, fem, child, fat, muscle), J


SEX_FEM = {"m": 0.0, "f": 1.0}


# ------------------------------------------------------------------------------------------------ the other lanes' parts
def _lanes(lanes):
    """which lanes' parts replace the stand-ins: lanes=None reads PYDRAW_EXP blanes (default: none until critic9
    accepts them), a string 'head,hands,feet' or a set"""
    if lanes is None:
        import os
        ev = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
        lanes = ev.get("blanes", "")
    if isinstance(lanes, str):
        lanes = {x.strip() for x in lanes.replace("+", ",").split(",") if x.strip()}
    if "all" in lanes:
        lanes = {"head", "hands", "feet"}
    return set(lanes)


class Cut(Part):
    """a part kept only on one side of a plane (n.p <= n.o + off, soft edge k): the hand / foot stubs above the joint
    are cut away so no cylinder end shows as a ring on the forearm or the shin (B19)"""

    def __init__(self, part, o, n, k):
        self.part, self.o, self.n, self.k = part, _v(o), _v(n) / np.linalg.norm(n), float(k)
        self.name = part.name

    def eval(self, p, want_mat=False):
        r = self.part.eval(p, want_mat)
        d = r[0] if want_mat else r
        from .core import smax
        d = smax(d, (p - self.o) @ self.n, self.k)
        return (d, r[1]) if want_mat else d

    def bounds(self):
        return self.part.bounds()

    def landmarks(self):
        return self.part.landmarks()

    def lines(self):
        return self.part.lines()

    def albedo(self, P, N, mat):
        return self.part.albedo(P, N, mat)


def lane_head(J, F, sex, age, hair=None):
    """the head lane's head + neck with the features lane's eyes / nose / mouth / ears (features.Face), in head units,
    scaled to H metres and moved so its pit sits on the torso's pit (NECK frame, round 0)"""
    try:
        from . import features as _feat
    except Exception:
        return None
    child = age in ("child", "toddler")
    who = {("m", False): "man", ("f", False): "woman", ("m", True): "boy", ("f", True): "girl"}[(sex, child)]
    if hair is None:
        hair = {"man": "short", "woman": "shoulder", "boy": "short", "girl": "shoulder"}[who]
    hd = _feat.Face(who, hair=hair or None)
    L = hd.L
    H = J["H"]
    t = F["neck"]["pit"] - np.asarray(L["pit"], float) * H
    P = Placed(hd, t=t, scale=H, name="head")
    return P


def lane_hand(Fw, state="curl"):
    """the hands lane's hand in the WRIST frame: Hand(side='R') takes anatomical axes (radial, distal, palmar); the
    left hand's frame is the mirror (an improper map, which Placed handles)"""
    try:
        from . import hand as _hand
    except Exception:
        return None
    if hasattr(_hand, "attach"):                      # the hands lane's own frame mapping (hands r3, board 09:51)
        try:
            return _hand.attach(Fw, state=state, arm=False)
        except Exception:
            pass
    x, y, z = Fw["x"], Fw["y"], Fw["z"]
    radial = x * Fw["side"]
    R = np.stack([radial, y, -z])                     # rows: radial, distal, palmar in world
    hp = _hand.Hand(state, "R", hand_len=1.0, arm=False)
    return Placed(hp, R=R, t=Fw["o"], scale=Fw["hand_L"], name="hand")


def lane_foot(Fa, shoe=False):
    """the hands lane's foot in the ANKLE frame (x lateral, y up, z forward in its own canonical form), its sole on the
    floor"""
    try:
        from . import foot as _foot
    except Exception:
        return None
    if hasattr(_foot, "attach"):
        try:
            return _foot.attach(Fa, shoe=shoe)
        except Exception:
            pass
    side = "L" if Fa["side"] > 0 else "R"
    fp = _foot.Foot(shoe=shoe, side=side, foot_len=1.0, leg=False)
    s = Fa["foot_L"]
    t = Fa["o"].copy()
    t[1] = -_foot.FLOOR * s                           # the foot's floor on y = 0
    return Placed(fp, t=t, scale=s, name="foot")


class Person(Assembly):
    """the whole neutral person: sex 'm' / 'f', age 'adult' / 'child'; fat, muscle 0..1; cloth = None or a dict
    (see cloth.outfit); parts=(head, hands, feet) toggles for the study sheets"""
    name = "person"

    def __init__(self, sex="m", age="adult", fat=.35, muscle=.4, cloth=None, head=True, hands=True, feet=True,
                 arms=True, legs=True, lanes=None, hair=None, hand_state="curl", colors=None):
        from .limbs import Arm, Leg
        fem = SEX_FEM.get(sex, 0.0)
        child = 1.0 if age in ("child", "toddler") else 0.0
        if child:
            fem = fem * .3            # a child's body is near sexless at the construction level (est)
        J = skeleton(sex == "f", age)
        F = frames(J)
        self.J, self.F = J, F
        H = J["H"]
        T = Torso(J, fem, child, fat, muscle)
        lm = T.landmarks()
        att = []
        if arms:
            for s, sd in ((1, "l"), (-1, "r")):
                A = Arm(J, s, lm["acromion_" + sd], fem, child, fat, muscle)
                att.append((A, J["sho_" + sd] - _v((s * .05, .3, 0)) * H, .09 * H, 1.6 * H))
        if legs:
            for s, sd in ((1, "l"), (-1, "r")):
                Lg = Leg(J, s, fem, child, fat, muscle)
                att.append((Lg, J["hip_" + sd] + _v((s * .1, 0, 0)) * H, .12 * H, 1.7 * H))
        lanes = _lanes(lanes)
        self.lanes = lanes
        if head:
            hp = lane_head(J, F, sex, age, hair) if "head" in lanes else None
            att.append((hp or StandInHead(J, F["neck"]), J["neck_base"], .08 * H, .9 * H))
        if hands and arms:
            for s_, sd in ((1, "l"), (-1, "r")):
                hp = lane_hand(F["wrist_" + sd], hand_state) if "hands" in lanes else None
                if hp is not None:      # keep the hand distal of a plane just above the wrist (the forearm owns the rest)
                    Fw = F["wrist_" + sd]
                    hp = Cut(hp, Fw["o"] - Fw["y"] * .04 * H, -Fw["y"], .02 * H)
                att.append((hp or StandInHand(F["wrist_" + sd]), J["wri_" + sd], .03 * H, .35 * H))
        if feet and legs:
            for s_, sd in ((1, "l"), (-1, "r")):
                fp = lane_foot(F["ankle_" + sd], bool(cloth)) if "feet" in lanes else None
                if fp is not None:      # the foot below a plane just over the malleoli (the shin owns the rest)
                    fp = Cut(fp, F["ankle_" + sd]["o"] + _v((0, .05, 0)) * H, _v((0, 1, 0)), .06 * H)
                att.append((fp or StandInFoot(F["ankle_" + sd], SHOE if cloth else SKIN), J["ankle_" + sd], .05 * H, .45 * H))
        shells = []
        if cloth:
            from . import cloth as _cloth
            shells = _cloth.outfit(J, T, [a[0] for a in att], cloth, fem, child, fat)
        super().__init__(T, att, shells)
        self.fem, self.child = fem, child
        self.colors = colors          # {material id: rgb 0..1} - the garment colours a prompt asks for
        # the named joints critic9's tests read (UNITS.md), _L = the subject's left
        X = {}
        for sd, SD in (("l", "L"), ("r", "R")):
            for a, b in (("sho", "shoulder"), ("elb", "elbow"), ("wri", "wrist"), ("hip", "hip"), ("knee", "knee"),
                         ("ankle", "ankle")):
                X[b + "_" + SD] = J[a + "_" + sd]
            X["heel_" + SD] = J["ankle_" + sd] + _v((0, -J["ankle_y"], -.2 * J["foot_len"]))
        X["crown"] = _v((0, J["crown_y"], J["head_pivot"][2]))
        X["chin"] = _v((0, J["chin_y"], J["head_pivot"][2] + .35 * H))
        X["hairline"] = _v((0, J["chin_y"] + (J["crown_y"] - J["chin_y"]) * .857, J["head_pivot"][2] + .3 * H))
        self._joints = X
        self.params = dict(H=H, hand_L=J["hand_len"], foot_L=J["foot_len"], floor_y=0.0, fat=fat, muscle=muscle,
                           fem=fem, child=child, heads_tall=J["crown_y"] / H)

    def landmarks(self):
        out = super().landmarks()
        out.update(self._joints)
        return out


def build(sex="m", age="adult", fat=.35, muscle=.4, cloth=None, **kw):
    """critic9's builder protocol (bench/units/UNITS.md): -> Person with .params and the named landmarks"""
    return Person(sex=sex, age=age, fat=fat, muscle=muscle, cloth=cloth, **kw)

