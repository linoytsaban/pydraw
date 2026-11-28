"""The human rig in pydraw3d (wave 15, people lane; knob p3rig, off by default): the same canon, verb pose, IK contacts
and masses as the pixel figure, exported as SDF Parts (rig.core.to_sdf, one smooth union per material) with a small
SDF face (eyes, brows, mouth on the Loomis head frame). models_person.m_person decides colours / garments / props as
before and hands over here; anchors (hand, hands, head, seat, held) come from the posed skeleton."""
import numpy as np
from .core import V, to_sdf
from . import human

# pydraw3d pose names (models_person.CANON_PERSON) -> the rig's verbs
NAME = {"stand": "stand", "walk": "walk", "run": "run", "jump": "jump", "dance": "stand", "sit": "sit", "sit_ground": "sit_ground",
        "ride": "sit", "cycle": "sit", "kneel": "kneel", "lie": "lie"}
# pydraw3d arm actions (ARM table keys) -> the rig's arm actions
ARM = {"wave": "wave", "hands": "hands", "hold": "hold", "mouth": "drink", "point": "point", "up": "cheer", "reins": "reins",
       "hips": "akimbo", "face": "sad", "fend": "scared", "cheeks": "surprised", "lap": None, "down": None, "swing_f": None,
       "swing_b": None, "run_f": None, "run_b": None}

FLIP = np.diag([-1.0, 1.0, -1.0])   # rig: faces +z, +x = the body's left; pydraw3d: faces -z


def model(name, ra, la, skin, hair, top, bottom, shoes, sleeves, bkind, child, female, old, hlen, bald, beard, expr, sleep,
          holding=None, sleeping=False):
    """-> (parts, anchors, aspect, height) or None when the rig does not build this pose / action yet"""
    from pydraw3d.models import Part
    from pydraw3d import sdf as S
    if name not in NAME:
        return None
    act = None
    for a in (ra, la):
        if a in ARM:
            act = act or ARM[a]
        elif a is not None:
            return None   # instruments, hugs, joined hands: the old 3D person
    if name == "dance":
        act = "dance"
    if name == "ride":
        act = "reins"
    if name == "cycle":
        act = "handlebar"
    verb = NAME[name]
    if verb == "lie" and (sleep or sleeping):
        verb = "sleep"
    age = "child" if child else "old" if old else "adult"
    C = human.canon(age, bool(female))
    opts = {}
    if name in ("ride", "cycle"):
        opts["astride"] = name == "ride"
        opts["seat_y"] = C["knee_y"] + .02 if name == "cycle" else .32
    B = human.solve(C, verb, act, 1, opts)
    B.near_s = 0   # no far-side darkening in 3D: the light does it
    style = "bald" if bald else ("long" if hlen == "long" else "short")
    look = dict(skin=skin, top=top, bottom=bottom, shoes=shoes, hair=hair, style=style, sleeves=sleeves != "short",
                skirt=bkind == "skirt", dress={"dress": "gown", "robe": "robe"}.get(bkind), beard=bool(beard), fem=female, px=400.0)
    prims = human.masses(B, look)
    groups = {}
    for p in prims:
        col = tuple(int(c) for c in (p.col if not callable(p.col) else p.col(p)))
        groups.setdefault((p.part, col), []).append(p)
    parts = []
    for (part, col), ps in groups.items():
        fns = [pt.fn for pt in to_sdf(ps)]

        def fn(q, fns=fns):
            d = fns[0](q)
            for g in fns[1:]:
                d = S.smin(d, g(q), .012)
            return d
        parts.append(Part(fn, col, spec=.3 if part == "skin" else .15, rough=.45 if part == "skin" else .75,
                          **({"sss": .3} if part == "skin" else {})))
    # the face on the Loomis head frame: eyes, brows, a mouth (closed eyes = lid lines when asleep)
    hc, Rh, hh = B.head_frame
    W = lambda x, y, z: FLIP @ (hc + Rh @ V(x * hh, y * hh, z * hh))
    dark = (30, 22, 22)
    eyes = [W(e * .16, -.08, .37) for e in (-1, 1)]
    if sleep or sleeping or expr == "asleep":
        parts.append(Part(lambda q, e=eyes: np.minimum(*[S.capsule(q, c + np.array([-.008, 0, 0]), c + np.array([.008, 0, 0]), .0025)
                                                        for c in e]), dark))
    else:
        parts.append(Part(lambda q, e=eyes: np.minimum(*[S.sphere(q, c, .0075) for c in e]), dark, spec=.8, rough=.1))
    bc = tuple(c * .6 for c in hair) if hair else dark
    brows = [(W(e * .23, .05, .36), W(e * .09, .06, .39)) for e in (-1, 1)]
    parts.append(Part(lambda q, b=brows: np.minimum(*[S.capsule(q, a, c, .003) for a, c in b]), bc))
    m0, m1, mm = W(-.1, -.37, .36), W(.1, -.37, .36), W(0, -.4 if expr in ("happy", "laughing") else -.36, .39)
    parts.append(Part(lambda q: np.minimum(S.capsule(q, m0, mm, .003), S.capsule(q, mm, m1, .003)), (150, 60, 60)))
    # anchors
    ns = 1 if act in ("wave", "point", "hold", "drink") else -1
    pc = {s: FLIP @ (B.wri[s] + B.hand_dir[s] * C["hand"] * .4) for s in (1, -1)}
    anchors = {"hand": pc[ns], "hands": (pc[1] + pc[-1]) * .5, "head": FLIP @ (hc + Rh @ V(0, .45 * hh, 0)),
               "seat": FLIP @ ((B.hip[1] + B.hip[-1]) * .5 - V(0, C["W"]["th"], 0))}
    anchors["hand_top"] = anchors["hand"]
    anchors["held"] = anchors["hands"] if act in ("hands", "carry") else anchors["hand"]
    ys = [float(j[1]) for j in human._all_joints(B)]
    height = max(ys) + .5 * hh if verb not in ("lie", "sleep") else max(ys) + .1
    aspect = .42 if verb not in ("lie", "sleep") else 1.05
    return parts, anchors, aspect, max(.3, min(1.1, height))
