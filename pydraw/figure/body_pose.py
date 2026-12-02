"""Verb -> pose library and the 2D-first pose solver for full figures (wave 20, body lane). Pure code.

A pose is a set of joint-angle RANGES chosen from the VERB (sampled by the seed), not a typed figure. Angles are
world-frame sagittal angles, the way an illustrator states a gesture ("the arm hangs plumb", "the thigh is level"):
  lean   torso tilt from vertical, + forward (copy P1: standing 0-5, bending 60-120, wind 10-30)
  bend   extra chest tilt over the pelvis (spine bend, copy P1 30-80 for bending)
  pel / chs   pelvis and shoulder roll (+ = the near side up); contrapposto = opposite signs (human-189, human-457)
  hp / hr     head pitch (+ = looks down) and roll
  h* k* a* f* thigh angle from plumb (+ forward), knee flexion (>= 0: knees only bend one way), hip abduction, ankle
  s* e* b* w* upper-arm angle from plumb (+ forward, 180 = straight up), elbow flexion (>= 0), arm abduction, wrist
  suffix n = near limb (toward the viewer), f = far limb. Near and far always differ (copy P6).
3D is only a helper: the figure turns by `yaw` (0 = front, 90 = profile) and is projected orthographically.
Balance: the centre of mass (head 1, chest 3, pelvis 2, limbs) is pushed over the support feet by moving the
pelvis back or forward (copy P12, human-012), and planted feet are solved onto the ground by 2-bone IK.
"""
import math
from .body_canon import srng

D2R = math.pi / 180.0


def _R(lo, hi=None):
    return (lo, lo if hi is None else hi)


# --------------------------------------------------------------------------------------------- pose library
# Every value is a (lo, hi) range in degrees. Missing keys take the NEUTRAL range. `support` names the weight carriers
# (human-012), `ground` how the figure sits on the ground, `plant` the feet solved onto the ground.
NEUTRAL = dict(yaw=(30, 55), lean=(0, 3), bend=(0, 3), pel=(0, 0), chs=(0, 0), hp=(-2, 6), hr=(-4, 4), ht=(0, 0),
               hn=(2, 6), kn=(2, 6), an=(3, 6), fn=(0, 0), hf=(-2, 2), kf=(0, 4), af=(3, 6), ff=(0, 0),
               sn=(2, 10), en=(10, 22), bn=(5, 10), wn=(0, 10), sf=(-4, 6), ef=(12, 28), bf=(5, 10), wf=(0, 10))

POSES = {
    # contrapposto: weight on the far leg, pelvis tilts up on that side, shoulders the other way, free knee bent
    # (human-031, human-189, human-457: no part plumb, one knee bent, pelvis shift 0.1-0.25 H, feet differ 10-30 deg)
    "stand": dict(yaw=(28, 58), lean=(-1, 3), bend=(1, 5), pel=(-9, -4), chs=(3, 7), hp=(-3, 7), hr=(-7, 7),
                  hn=(4, 12), kn=(12, 26), an=(5, 11), fn=(6, 16), hf=(-3, 2), kf=(0, 4), af=(1, 4),
                  sn=(-6, 8), en=(8, 26), bn=(6, 12), sf=(-2, 10), ef=(8, 24), bf=(5, 10),
                  support="far", ground="feet", plant=("f", "n")),
    # walk, contact phase (front leg straight heel down, back leg toe-off), arms counter-swing (human-039)
    "walk": dict(yaw=(62, 86), lean=(3, 8), bend=(0, 4), pel=(-3, 3), chs=(-3, 3), hp=(-2, 8),
                 hn=(16, 25), kn=(2, 8), fn=(-10, -4), hf=(-24, -16), kf=(14, 30), ff=(18, 34),
                 sn=(-24, -12), en=(12, 28), sf=(14, 28), ef=(18, 40), bn=(4, 8), bf=(4, 8),
                 support="both", ground="feet", plant=("n", "f"), swap=True),
    # run: lean 12-22, knee drive, arms bent near 90 (scale.md P1 stride)
    "run": dict(yaw=(70, 88), lean=(12, 22), bend=(2, 8), hp=(-6, 4),
                hn=(42, 62), kn=(62, 96), fn=(-5, 15), hf=(-38, -24), kf=(24, 52), ff=(20, 45),
                sn=(-44, -26), en=(70, 95), sf=(38, 60), ef=(78, 100), bn=(4, 10), bf=(4, 10),
                support="air", ground="feet", plant=(), swap=True, lift=(.03, .06)),
    # chair / bench: thighs near level, shins near plumb, >= 2 asymmetries (human-045, phys-015 trunk back 5-20)
    "sit": dict(yaw=(24, 60), lean=(-12, 2), bend=(2, 8), pel=(-3, 3), chs=(-4, 4), hp=(0, 12), hr=(-6, 6),
                hn=(78, 92), kn=(78, 96), an=(4, 10), fn=(-5, 5), hf=(70, 86), kf=(92, 118), af=(2, 6), ff=(-5, 10),
                sn=(14, 32), en=(48, 80), bn=(4, 10), sf=(4, 22), ef=(40, 70), bf=(6, 12),
                support="seat", ground="seat", plant=("n", "f")),
    "sit_ground": dict(yaw=(40, 72), lean=(-14, 4), bend=(4, 12), hp=(0, 12),
                       hn=(58, 76), kn=(80, 115), an=(6, 12), fn=(-10, 5), hf=(72, 86), kf=(25, 55), af=(4, 8),
                       sn=(-40, -26), en=(0, 10), bn=(8, 14), sf=(30, 50), ef=(40, 70), bf=(4, 8),
                       support="pelvis", ground="pelvis", plant=()),
    "cross_legged": dict(yaw=(10, 35), lean=(-2, 6), bend=(2, 8), hp=(2, 12),
                         hn=(68, 80), kn=(130, 148), an=(24, 34), hf=(68, 80), kf=(132, 150), af=(24, 34),
                         sn=(10, 22), en=(30, 50), bn=(14, 22), sf=(10, 22), ef=(30, 50), bf=(14, 22),
                         support="pelvis", ground="pelvis", plant=()),
    # one knee down: support thigh near plumb, shin along the ground; the other foot flat, knee up (human-012)
    "kneel": dict(yaw=(55, 82), lean=(2, 12), bend=(2, 8), hp=(6, 18),
                  hn=(70, 88), kn=(78, 96), fn=(-4, 4), hf=(-4, 6), kf=(86, 96), ff=(70, 90),
                  sn=(22, 38), en=(4, 24), sf=(-6, 6), ef=(6, 22),
                  support="knee", ground="knee", plant=()),
    "kneel2": dict(yaw=(55, 80), lean=(-4, 8), bend=(0, 6), hp=(14, 30),
                   hn=(-4, 6), kn=(86, 96), fn=(70, 90), hf=(-4, 6), kf=(86, 96), ff=(70, 90),
                   sn=(36, 56), en=(96, 120), sf=(36, 56), ef=(96, 120), bn=(0, 4), bf=(0, 4),
                   support="knees", ground="knee", plant=()),
    # bend over / glean / pick up: torso tilt 60-120, spine bend 30-80, head 1-2 H ahead, hips back (copy P1, P12)
    "bend": dict(yaw=(66, 88), lean=(62, 96), bend=(12, 34), hp=(-30, -6), hr=(-6, 6),
                 hn=(4, 14), kn=(12, 32), hf=(-6, 6), kf=(6, 22), ff=(0, 8),
                 sn=(-4, 10), en=(4, 20), sf=(18, 42), ef=(30, 64), bn=(2, 6), bf=(4, 8),
                 support="both", ground="feet", plant=("n", "f"), balance=True),
    # wind: walk bent into the wind, head down (copy P1 ejiri)
    "wind": dict(yaw=(66, 86), lean=(12, 26), bend=(4, 12), hp=(14, 28),
                 hn=(14, 22), kn=(6, 14), hf=(-22, -14), kf=(14, 34), ff=(18, 34),
                 sn=(30, 56), en=(70, 110), sf=(-10, 6), ef=(20, 40),
                 support="both", ground="feet", plant=("n", "f"), swap=True),
    "lie": dict(yaw=(60, 80), lean=(0, 4), bend=(0, 4), hp=(-6, 4),
                hn=(34, 60), kn=(60, 95), hf=(0, 8), kf=(2, 12),
                sn=(150, 175), en=(40, 80), bn=(20, 40), sf=(-10, 10), ef=(10, 30),
                support="lie", ground="lie", plant=()),
    "sleep": dict(yaw=(55, 75), lean=(0, 6), bend=(2, 8), hp=(-4, 6), hr=(10, 20),
                  hn=(20, 40), kn=(30, 60), hf=(4, 12), kf=(6, 16),
                  sn=(160, 178), en=(110, 140), bn=(20, 30), sf=(10, 30), ef=(20, 50),
                  support="lie", ground="lie", plant=()),
    "jump": dict(yaw=(40, 70), lean=(-6, 4), bend=(0, 6), hp=(-18, -6),
                 hn=(40, 70), kn=(70, 110), hf=(30, 55), kf=(80, 120), ff=(30, 50), fn=(20, 40),
                 sn=(140, 170), en=(10, 30), bn=(20, 40), sf=(130, 165), ef=(10, 30), bf=(20, 40),
                 support="air", ground="feet", plant=(), lift=(.14, .22)),
}

# arm actions laid over a body pose: (near arm, far arm) ranges; None keeps the body pose's arm
ACTS = {
    "wave": dict(yaw=(18, 45), sn=(118, 148), en=(36, 70), bn=(28, 52), wn=(-10, 10), hp=(-8, 2)),
    "point": dict(yaw=(62, 84), sn=(76, 94), en=(0, 8), bn=(4, 10), hp=(-6, 0)),
    "cheer": dict(yaw=(10, 35), sn=(150, 172), en=(4, 22), bn=(22, 40), sf=(148, 172), ef=(4, 22), bf=(22, 40), hp=(-18, -8)),
    "reach_up": dict(sn=(152, 174), en=(0, 14), bn=(6, 14), hp=(-34, -18), lean=(-6, -1), fn=(30, 45)),
    "hold": dict(sn=(22, 44), en=(56, 86)),
    "hold_up": dict(sn=(110, 140), en=(20, 50), bn=(8, 16)),
    "hands": dict(sn=(16, 30), en=(66, 86), sf=(16, 30), ef=(66, 86), hp=(18, 34), bn=(0, 4), bf=(0, 4)),   # reading
    "carry": dict(sn=(16, 30), en=(44, 66), sf=(16, 30), ef=(44, 66), lean=(-8, -3), bn=(4, 8), bf=(4, 8)),
    "carry_side": dict(sn=(-3, 3), en=(0, 6), bn=(10, 16), chs=(-8, -4), lean=(0, 3)),
    "carry_back": dict(sn=(150, 172), en=(120, 150), sf=(140, 166), ef=(120, 150), lean=(18, 32), hp=(4, 14)),
    "carry_hip": dict(sn=(-10, 6), en=(80, 100), bn=(16, 26), pel=(-12, -7), sf=(-4, 10), ef=(10, 25), bf=(12, 20)),
    "paint": dict(sn=(62, 92), en=(18, 48), sf=(8, 24), ef=(70, 95), lean=(2, 8), hp=(0, 8)),
    "rod": dict(sn=(36, 56), en=(36, 64), sf=(26, 44), ef=(54, 80)),
    "staff": dict(sn=(6, 16), en=(20, 40), bn=(18, 26), sf=(-4, 8), ef=(10, 24)),
    "cane": dict(sn=(10, 22), en=(20, 40), lean=(6, 14), hp=(8, 18)),
    "lead": dict(sn=(24, 44), en=(8, 30), bn=(6, 12)),
    "leash": dict(sn=(24, 44), en=(8, 30), bn=(6, 12)),
    "reins": dict(sn=(28, 46), en=(46, 76), sf=(28, 46), ef=(46, 76)),
    "push": dict(sn=(70, 90), en=(6, 22), sf=(68, 88), ef=(6, 22), lean=(26, 42)),
    "pull": dict(sn=(52, 70), en=(0, 14), sf=(50, 68), ef=(0, 14), lean=(-30, -18)),
    "pray": dict(sn=(36, 56), en=(100, 124), sf=(36, 56), ef=(100, 124), bn=(0, 3), bf=(0, 3), hp=(14, 30)),
    "akimbo": dict(sn=(-30, -16), en=(90, 115), bn=(30, 45), sf=(-30, -16), ef=(90, 115), bf=(30, 45)),
    "pockets": dict(sn=(-12, -4), en=(20, 34), bn=(10, 16), sf=(-12, -4), ef=(20, 34), bf=(10, 16)),
    "hip": dict(sn=(-24, -12), en=(84, 104), bn=(28, 40)),
    "sad": dict(hp=(22, 36), lean=(4, 10), bend=(6, 14), sn=(-2, 4), en=(4, 12), sf=(-2, 4), ef=(4, 12)),
    "scared": dict(lean=(-10, -4), hp=(-6, 4), sn=(56, 80), en=(90, 120), sf=(60, 84), ef=(90, 120)),
    "surprised": dict(sn=(60, 80), en=(100, 130), bn=(20, 30), sf=(60, 80), ef=(100, 130), bf=(20, 30), hp=(-8, 0)),
    "drink": dict(sn=(40, 60), en=(120, 140), bn=(8, 16), hp=(-14, -4)),
    "feed": dict(sn=(40, 62), en=(10, 30), lean=(6, 16), hp=(6, 16)),
    "chop": dict(sn=(150, 175), en=(30, 60), sf=(150, 175), ef=(30, 60), lean=(-8, -2), hp=(0, 8)),
    "throw": dict(sn=(140, 170), en=(40, 70), bn=(10, 20), sf=(50, 70), ef=(10, 30), lean=(-8, 0)),
    "knit": dict(sn=(16, 30), en=(96, 120), sf=(16, 30), ef=(96, 120), hp=(18, 30)),
    "garden": dict(sn=(40, 64), en=(10, 30), sf=(30, 50), ef=(20, 40), lean=(30, 50), hp=(10, 24)),
    "dance": dict(sn=(130, 160), en=(20, 50), bn=(30, 50), sf=(50, 80), ef=(20, 50), bf=(30, 60), lean=(-8, 6),
                  chs=(6, 12), pel=(-12, -6), hn=(30, 52), kn=(40, 80), fn=(30, 50)),
    "hug": dict(sn=(60, 80), en=(60, 90), sf=(60, 80), ef=(60, 90)),
    "handlebar": dict(sn=(50, 66), en=(14, 30), sf=(50, 66), ef=(14, 30), lean=(18, 30)),
    "work_at": dict(sn=(46, 66), en=(30, 60), sf=(30, 50), ef=(50, 80), lean=(4, 10)),
    "violin": dict(sn=(60, 80), en=(100, 130), bn=(20, 30), sf=(30, 50), ef=(60, 90), hp=(6, 14), hr=(8, 14)),
}

VERB_WORDS = [   # prompt words -> (body pose, act); longest first in use
    ("gleaning", "bend", None), ("picking up", "bend", None), ("bending over", "bend", None), ("bending down", "bend", None),
    ("bending", "bend", None), ("stooping", "bend", None), ("gathering", "bend", None), ("weeding", "bend", None),
    ("harvesting", "bend", None), ("digging", "bend", "staff"), ("tying", "bend", None), ("planting", "bend", None),
    ("against the wind", "wind", None), ("in the wind", "wind", None), ("windy", "wind", None),
    ("leading", "walk", "lead"), ("walking", "walk", None), ("strolling", "walk", None), ("hiking", "walk", None),
    ("running", "run", None), ("jogging", "run", None), ("sprinting", "run", None), ("jumping", "jump", None),
    ("reading", None, "hands"), ("painting", None, "paint"), ("fishing", None, "rod"), ("waving", None, "wave"),
    ("pointing", None, "point"), ("cheering", None, "cheer"), ("dancing", None, "dance"), ("carrying", None, "carry"),
    ("pushing", None, "push"), ("pulling", None, "pull"), ("praying", "kneel2", "pray"), ("kneeling", "kneel", None),
    ("riding", "sit", "reins"), ("sitting", "sit", None), ("seated", "sit", None), ("lying", "lie", None),
    ("sleeping", "sleep", None), ("reaching", None, "reach_up"), ("holding", None, "hold"), ("drinking", None, "drink"),
    ("feeding", None, "feed"), ("chopping", None, "chop"), ("throwing", None, "throw"), ("knitting", None, "knit"),
]


def verb_from_text(text):
    """(body pose, act) for the first verb phrase in a prompt (None, None if none)"""
    import re
    t = " " + (text or "").lower() + " "
    # style phrases are not verbs: "oil painting of a woman sitting" paints nothing (only "painting at / a ..." does)
    t = re.sub(r"\b(oil|watercolou?r|gouache|acrylic|digital|ink|impressionist|realistic|tempera|fresco)\s+painting", " ", t)
    t = re.sub(r"\b(a|an|the)\s+painting\s+of\b|\bpainting\s+of\b|,\s*painting\b|\bpainting\s*$", " ", t)
    best = None
    for w, p, a in sorted(VERB_WORDS, key=lambda x: -len(x[0])):
        i = t.find(" " + w)
        if i >= 0 and (best is None or i < best[0]):
            best = (i, p, a)
    return (best[1], best[2]) if best else (None, None)


class Pose:
    """sampled joint angles for one figure (degrees) + its support / grounding meta"""

    def __init__(self, name, act, P, meta, seed):
        self.name, self.act, self.P, self.meta, self.seed = name, act, P, meta, seed

    def __repr__(self):
        return "Pose(%s%s)" % (self.name, "+" + self.act if self.act else "")


def pose_for(name="stand", act=None, seed=0, **over):
    """sample a pose: the body verb `name` (POSES) with an arm action `act` (ACTS) laid over it. Keyword overrides
    are fixed values or (lo, hi) ranges for any angle (e.g. yaw=70)."""
    r = srng(seed, "pose", name, act)
    spec = dict(NEUTRAL)
    base = POSES.get(name, POSES["stand"])
    spec.update({k: v for k, v in base.items() if isinstance(v, tuple) and len(v) == 2 and not isinstance(v[0], str)})
    meta = {k: v for k, v in base.items() if k in ("support", "ground", "plant", "swap", "lift", "balance", "side")}
    meta.setdefault("support", "both")
    meta.setdefault("ground", "feet")
    meta.setdefault("plant", ("n", "f"))
    if act in ACTS:
        a = ACTS[act]
        for k, v in a.items():
            if name in ("sit", "sit_ground", "cross_legged", "kneel", "kneel2", "lie", "sleep") and k in (
                    "lean",) and act not in ("garden", "handlebar", "reins"):
                continue   # seated readers keep the seat's trunk
            if k[0] in "hkfa" and k not in ("hp", "hr") and name not in ("stand",):
                continue   # leg angles of an act only replace the idle stance
            spec[k] = v
        if act == "dance" and name == "stand":
            meta["support"], meta["plant"] = "far", ("f",)
    for k, v in over.items():
        spec[k] = v if isinstance(v, tuple) else (v, v)
    P = {k: lo + (hi - lo) * r.random() for k, (lo, hi) in spec.items()}
    if meta.get("swap") and r.random() < .5:
        # which leg leads in the stride is the seed's choice; the arms counter-swing with it
        for a_, b_ in (("hn", "hf"), ("kn", "kf"), ("fn", "ff")):
            P[a_], P[b_] = P[b_], P[a_]
        if act is None:
            for a_, b_ in (("sn", "sf"), ("en", "ef")):
                P[a_], P[b_] = P[b_], P[a_]
    if meta.get("lift"):
        meta["lift_v"] = meta["lift"][0] + (meta["lift"][1] - meta["lift"][0]) * r.random()
    # knees and elbows bend one way only (WAVE20 brief, human-153)
    for k in ("kn", "kf", "en", "ef"):
        P[k] = max(0.0, P[k])
    return Pose(name, act, P, meta, seed)


# --------------------------------------------------------------------------------------------- solver
def _d(a, b=0.0):
    """unit 3D vector (fwd, up, lat) for a sagittal angle a from plumb-down (+ forward) and lateral abduction b"""
    a, b = a * D2R, b * D2R
    return (math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b))


def _up(a, roll=0.0):
    """unit vector for a torso direction: angle a from plumb-UP, + forward"""
    a = a * D2R
    return (math.sin(a), math.cos(a), 0.0)


def _add(p, v, s=1.0):
    return (p[0] + v[0] * s, p[1] + v[1] * s, p[2] + v[2] * s)


def _mid(a, b, t=.5):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


class Body:
    """a posed figure: J3 (H units, fwd/up/lat, ground at u=0), J (canvas px), Z (depth toward the viewer, px),
    plus C (canon), pose, facing, yaw, scale s (px per H), H (head px), support, com"""

    def __init__(self, C, pose, J3, facing, yaw):
        self.C, self.pose, self.J3, self.facing, self.yaw = C, pose, J3, facing, yaw
        self.J, self.Z, self.s = {}, {}, 1.0
        self.support, self.com = pose.meta.get("support"), None

    def project(self, x0, y0, s):
        th = self.yaw * D2R
        st, ct = math.sin(th), math.cos(th)
        f = self.facing
        self.s = s
        self.J, self.Z = {}, {}
        for k, (a, u, l) in self.J3.items():
            self.J[k] = (x0 + f * s * (a * st - l * ct), y0 - s * u)
            self.Z[k] = s * (a * ct + l * st)
        self.H = s
        return self

    def landmarks(self):
        return {k: (round(v[0], 2), round(v[1], 2)) for k, v in self.J.items()}

    def claim(self):
        """the record critic13 / contact read (inst.body2d_claim)"""
        P = self.pose.P
        return dict(verb=self.pose.name, act=self.pose.act, J=self.landmarks(), H=round(self.s, 2),
                    heads_tall=round(self.C["N"], 2), support=self.support, facing=self.facing, yaw=round(self.yaw, 1),
                    knee=[round(P["kn"], 1), round(P["kf"], 1)], elbow=[round(P["en"], 1), round(P["ef"], 1)],
                    lean=round(P["lean"], 1), bend=round(P["bend"], 1),
                    com=None if self.com is None else [round(self.com[0], 2), round(self.com[1], 2)])


def build3d(C, pose):
    """forward kinematics in H units from the hip centre; returns J3 (not grounded)"""
    P = pose.P
    J = {}
    pel = (0.0, C["hip_h"], 0.0)
    J["pelvis"] = pel
    hw = C["hip_w"] * .30          # hip joints sit inside the pelvis mass (copy P9)
    pr = P["pel"] * D2R
    J["hip_n"] = (0.0, pel[1] + math.sin(pr) * hw, hw * math.cos(pr))
    J["hip_f"] = (0.0, pel[1] - math.sin(pr) * hw, -hw * math.cos(pr))
    lean, bend = P["lean"], P["bend"]
    lp = lean * .55                 # the pelvis takes about half the trunk tilt; the chest takes the rest + bend
    tl = C["torso"]
    J["waist"] = _add(pel, _up(lp), tl * .38)
    J["chest"] = _add(J["waist"], _up(lean + bend * .6), tl * .30)
    J["neck"] = _add(J["chest"], _up(lean + bend), tl * .32)
    # back point (spine curve, for the swept torso): pushed behind the chord in a bend (copy P11)
    cd = (lean + bend) * D2R
    J["back"] = _add(J["chest"], (-math.cos(cd), math.sin(cd), 0.0), C["chest_d"] * .45)
    cr = P["chs"] * D2R
    shw = C["sh_w"] * .40
    nb = J["neck"]
    dn = _up(lean + bend)
    shc = _add(nb, dn, -C["sh_drop"])
    J["sh_n"] = (shc[0], shc[1] + math.sin(cr) * shw, shw * math.cos(cr))
    J["sh_f"] = (shc[0], shc[1] - math.sin(cr) * shw, -shw * math.cos(cr))
    # neck and head: the head continues the spine (P11) then pitches by hp; roll is drawn by the head
    na = lean + bend + 15                  # the neck tilts forward of the chest (human-174, 15-25 deg)
    J["neck_top"] = _add(nb, _up(na), max(C["neck"], .08))
    ha = lean + bend + P["hp"] * 1.0
    ha = lean + bend + P["hp"] - (lean + bend) * .35 if lean + bend > 40 else ha   # a bent figure lifts its head a bit
    hu = _up(ha)
    J["chin"] = _add(J["neck_top"], (math.cos(ha * D2R) * .18, -math.sin(ha * D2R) * .18 * 0, 0.0), 1.0)
    J["chin"] = _add(J["neck_top"], hu, .05)
    J["chin"] = (J["chin"][0] + .16 * math.cos(ha * D2R), J["chin"][1] - .16 * math.sin(ha * D2R), 0.0)
    J["head"] = _add(J["chin"], hu, .5)
    J["head"] = (J["head"][0] - .06 * math.cos(ha * D2R), J["head"][1] + .06 * math.sin(ha * D2R), 0.0)
    J["crown"] = _add(J["chin"], hu, 1.0)
    J["crown"] = (J["crown"][0] - .1 * math.cos(ha * D2R), J["crown"][1] + .1 * math.sin(ha * D2R), 0.0)
    # legs
    for s in ("n", "f"):
        hip = J["hip_" + s]
        h, k, a = P["h" + s], P["k" + s], P["a" + s]
        lat = 1 if s == "n" else -1
        th = _d(h, a * lat)
        kn = _add(hip, th, C["thigh"])
        sh = _d(h - k, a * lat * .5)
        an = _add(kn, sh, C["shin"])
        fa = (h - k) + 90 - P["f" + s]          # the foot points forward, toes down by f*
        fd = _d(fa, a * lat * .6)
        J["kn_" + s], J["an_" + s] = kn, an
        J["heel_" + s] = _add(an, fd, -C["foot"] * .18)
        J["toe_" + s] = _add(an, fd, C["foot"] * .80)
    # arms
    for s in ("n", "f"):
        sh = J["sh_" + s]
        lat = 1 if s == "n" else -1
        a, e, b = P["s" + s], P["e" + s], P["b" + s]
        ud = _d(a, b * lat)
        el = _add(sh, ud, C["upper"])
        fd = _d(a + e, b * lat * .6)
        wr = _add(el, fd, C["fore"])
        hd = _d(a + e + P["w" + s] * .5, b * lat * .4)
        J["el_" + s], J["wr_" + s] = el, wr
        J["hand_" + s] = _add(wr, hd, C["hand"] * .5)
        J["tip_" + s] = _add(wr, hd, C["hand"])
    return J


def _shift(J, df=0.0, du=0.0, dl=0.0, keys=None):
    for k in (keys or list(J)):
        a, u, l = J[k]
        J[k] = (a + df, u + du, l + dl)


def _com(J):
    W = dict(head=1.0, chest=3.0, waist=1.5, pelvis=2.0, kn_n=.8, kn_f=.8, an_n=.3, an_f=.3, el_n=.3, el_f=.3,
             hand_n=.2, hand_f=.2)
    sw = sum(W.values())
    return (sum(J[k][0] * w for k, w in W.items()) / sw, sum(J[k][1] * w for k, w in W.items()) / sw)


def _ik2(root, target, l1, l2, bend_sign):
    """2-bone IK in a (fwd, up) plane; bend_sign +1 puts the joint forward (knee), -1 back (elbow)"""
    dx, dy = target[0] - root[0], target[1] - root[1]
    d = math.hypot(dx, dy)
    d = min(max(d, abs(l1 - l2) + 1e-4), l1 + l2 - 1e-4)
    a = math.atan2(dy, dx)
    c = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
    c = max(-1.0, min(1.0, c))
    b = math.acos(c)
    j1 = (root[0] + l1 * math.cos(a + b), root[1] + l1 * math.sin(a + b))
    j2 = (root[0] + l1 * math.cos(a - b), root[1] + l1 * math.sin(a - b))
    return j1 if (j1[0] - j2[0]) * bend_sign > 0 else j2


def solve(C, pose):
    """pose + canon -> Body (3D-lite joints in H units, grounded and balanced; not yet projected)"""
    P, M = pose.P, pose.meta
    J = build3d(C, pose)
    g = M.get("ground", "feet")
    if g == "feet":
        lows = [J[k][1] for k in ("an_n", "an_f", "toe_n", "toe_f", "heel_n", "heel_f")]
        _shift(J, du=C["ankle_h"] * .35 - min(lows))
        # plant the feet that carry weight: ankle on the ground (2-bone IK in the sagittal plane, knee forward)
        plant = M.get("plant", ())
        if pose.name in ("walk", "wind"):
            # contact phase: only the leading heel is planted; the trailing leg pushes off on its toes with the knee
            # bent (planting both straightened the back knee: R1 measured walk knee 0.8 deg)
            plant = ("n",) if P["hn"] >= P["hf"] else ("f",)
        for s in plant:
            an = J["an_" + s]
            tgt_u = C["ankle_h"] * (1.0 if P["f" + s] < 12 else 1.0 + P["f" + s] / 40.0)
            if abs(an[1] - tgt_u) > .02:
                hip = J["hip_" + s]
                kn2 = _ik2((hip[0], hip[1]), (an[0], tgt_u), C["thigh"], C["shin"], +1)
                dk = (kn2[0] - J["kn_" + s][0], kn2[1] - J["kn_" + s][1])
                J["kn_" + s] = (kn2[0], kn2[1], J["kn_" + s][2])
                d = (0.0, tgt_u - an[1])
                for k in ("an_", "heel_", "toe_"):
                    p = J[k + s]
                    J[k + s] = (p[0] + d[0], p[1] + d[1], p[2])
        if M.get("balance") or pose.name in ("stand", "bend") or pose.act in ("carry", "carry_back", "reach_up", "push", "pull"):
            # centre of mass over the support feet: move everything above the ankles fore/aft (pelvis back as the
            # counterweight in a bend, copy P12; human-012 margin)
            sup = [J["an_n"][0], J["an_f"][0], J["toe_n"][0], J["toe_f"][0]]
            if M.get("support") == "far":
                sup = [J["an_f"][0], J["toe_f"][0]]
            lo, hi = min(sup), max(sup)
            if pose.act == "push":
                lo, hi = lo, hi + 2.0     # leans on the thing pushed
            elif pose.act == "pull":
                lo, hi = lo - 2.0, hi
            for _ in range(6):
                cx = _com(J)[0]
                tgt = min(max(cx, lo + .08), hi - .08) if hi - lo > .2 else (lo + hi) / 2
                err = tgt - cx
                if abs(err) < .02:
                    break
                upper = [k for k in J if not k.startswith(("an_", "toe_", "heel_", "kn_"))]
                _shift(J, df=err, keys=upper)
                for s in ("n", "f"):
                    hip, an = J["hip_" + s], J["an_" + s]
                    kn2 = _ik2((hip[0], hip[1]), (an[0], an[1]), C["thigh"], C["shin"], +1)
                    J["kn_" + s] = (kn2[0], kn2[1], J["kn_" + s][2])
        if M.get("lift_v"):
            _shift(J, du=M["lift_v"] * C["N"])
    elif g == "seat":
        _shift(J, du=-(J["pelvis"][1] - C["hip_h"]))          # pelvis stays at its own height; caller moves to the seat
    elif g == "pelvis":
        _shift(J, du=C["hip_d"] * .32 - J["pelvis"][1])
    elif g == "knee":
        lows = [J[k][1] for k in ("kn_n", "kn_f", "toe_n", "toe_f", "an_n", "an_f")]
        _shift(J, du=C["leg_w"][2] * .4 - min(lows))
    elif g == "lie":
        # lying: the standing-built figure turned 90 deg onto its back (face up) or side (sleep), on the ground
        piv = J["pelvis"]
        rot = 90.0                     # face up: the head goes back, the front turns to the sky
        cr, sr = math.cos(rot * D2R), math.sin(rot * D2R)
        for k, (a, u, l) in list(J.items()):
            da, du = a - piv[0], u - piv[1]
            J[k] = (piv[0] + da * cr - du * sr, piv[1] + da * sr + du * cr, l)
        # the back of the trunk and the head rest on the ground (not the lowest hand or heel)
        lows = min(J["pelvis"][1] - C["hip_d"] * .5, J["chest"][1] - C["chest_d"] * .5, J["head"][1] - .42)
        _shift(J, du=-lows)
        for k in list(J):                 # nothing sinks under the ground
            a, u, l = J[k]
            if u < .04:
                J[k] = (a, .04, l)
    B = Body(C, pose, J, 1, P["yaw"])
    B.com = _com(J)
    return B


def screen_ik(B, limb, target):
    """move a hand ('n'/'f') or foot ('fn'/'ff') to a canvas-px target by 2-bone IK in screen space after
    projection: elbows bend down / back, knees forward (bend signs kept). Updates B.J in place."""
    if limb in ("n", "f"):
        r, m, e, l1, l2 = "sh_" + limb, "el_" + limb, "wr_" + limb, B.C["upper"], B.C["fore"]
        sign = -B.facing
    else:
        s = limb[1]
        r, m, e, l1, l2 = "hip_" + s, "kn_" + s, "an_" + s, B.C["thigh"], B.C["shin"]
        sign = B.facing
    S = B.s
    root = B.J[r]
    # screen y grows down: flip to a y-up frame for _ik2
    j = _ik2((root[0], -root[1]), (target[0], -target[1]), l1 * S, l2 * S, sign)
    jm = (j[0], -j[1])
    d = math.hypot(target[0] - jm[0], target[1] - jm[1]) or 1.0
    end = (jm[0] + (target[0] - jm[0]) * min(1.0, l2 * S / d), jm[1] + (target[1] - jm[1]) * min(1.0, l2 * S / d))
    old_e = B.J[e]
    B.J[m], B.J[e] = jm, end
    dx, dy = end[0] - old_e[0], end[1] - old_e[1]
    for k in (("hand_", "tip_") if limb in ("n", "f") else ("heel_", "toe_")):
        kk = k + (limb if limb in ("n", "f") else limb[1])
        if kk in B.J:
            B.J[kk] = (B.J[kk][0] + dx, B.J[kk][1] + dy)
    return B
