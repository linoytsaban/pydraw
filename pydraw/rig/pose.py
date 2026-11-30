"""The gesture engine (wave 16, gesture lane): decide the pose first, the way figure drawing is taught, then let the
skeleton follow it. docs/research16/figures.md rules cited as F<n>.

  line of action  (F10) each verb has one main curve from the support to the head (or the lead hand): a C or an S cubic
                  Bezier in the side (sagittal) plane and one in the front plane. The pelvis, chest and neck angles are
                  read off the curve's tangents at their heights, and the support foot sits under the curve's base.
  contrapposto    (F13) a standing figure picks a weight leg: the pelvis rides up on it, the shoulders tip the other way,
                  the free knee drops (heel up), the head tilts and turns. Never a face set squarely on level shoulders.
  counter-move    (F16) "never draw one appendage without planning a counter move with its opposite": an arm a verb sets
                  gets its opposite as a counter (forward -> back, up -> down and out), elbows at different levels.
  extremes        (F21, F22) each action at its extreme: chop at the top of the backswing, reach at full extension with
                  the counter-arm back and the heel up, carry with the knees bent and the trunk leaning away from the load,
                  throw wound up, run / dance on a tipped curved line.
  balance         (F11, F12) a mass-weighted centre of mass (segment fractions, Dempster 1955 via Winter's table): static
                  verbs slide the trunk over the support hull; moving verbs put it ahead of the support (top ahead of the
                  base, the pushing heel behind the head).

Every rule has a knob (PYDRAW_EXP name=0 turns it off): gloa, gcontra, gcounter, gextreme, gbal. The master switch
gesture=0 turns the whole engine off (the wave-15 poses come back byte-identical)."""
import math
import numpy as np
from . import knob
from .core import V, unit

# segment mass fractions of the whole body (Winter, Biomechanics and Motor Control of Human Movement, after Dempster)
MASS = dict(head=.081, trunk=.497, upper=.028, fore=.016, hand=.006, thigh=.100, shank=.0465, foot=.0145)


def on():
    return knob("gesture", "1")


# ------------------------------------------------------------------------------------------------ the curve
def loa_curve(lean=0.0, c=0.0, s=0.0, n=24):
    """a line of action from the base (0, 0) to the top at height ~1: the chord tips `lean` deg forward, c bows the
    middle forward (C), s bends it into an S (low part forward, high part back). Returns n points (u, v)."""
    a = math.radians(lean)
    top = np.array([math.sin(a), math.cos(a)])
    nrm = np.array([math.cos(a), -math.sin(a)])
    p0, p3 = np.zeros(2), top
    p1 = top / 3 + nrm * (c + s)
    p2 = top * 2 / 3 + nrm * (c - s)
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t * t * p2 + t ** 3 * p3


def _tangent_at(pts, y):
    """the curve's lean (deg, + = toward +u) at height y"""
    v = pts[:, 1]
    i = int(np.clip(np.searchsorted(v, y), 1, len(v) - 1))
    d = pts[i] - pts[i - 1]
    return math.degrees(math.atan2(d[0], d[1]))


def _u_at(pts, y):
    return float(np.interp(y, pts[:, 1], pts[:, 0]))


# ------------------------------------------------------------------------------------------------ the gestures
# Per verb / action: sag = side-plane line of action (lean deg, c, s), front = front-plane one (lean toward the LEAD side,
# c, s), plus extreme-pose limb overrides (same spec language as human.POSES) and flags:
#   moving (speed 0..1: run 1, walk .3), load (extra mass at the hands, fraction of body), support ("both" | "weight")
G_POSE = {
    # F13: standing = an S in the front plane (pelvis up on the weight side, shoulders the other way) and a slight S in
    # the side plane (the chest sits back over the pelvis, the head forward)
    "stand": dict(sag=(0, 0, .02)),
    # F12: the walk's extreme is the contact pose (both feet down at the ends of the stride); a slight forward tip
    "walk": dict(sag=(4, .02, 0), moving=.3),
    # F12: the run's tipped line of balance - top well ahead of the base, the pushing leg straight behind, the front knee
    # high, the back arched slightly forward (a C); arms opposite the legs
    "run": dict(sag=(20, .06, 0), moving=1.0,
                over=dict(near_leg=("fk", 75, 4, 98), far_leg=("fk", -24, 4, 12),
                          near_arm=("fk", -62, 10, 100), far_arm=("fk", 62, 8, 95))),
    # F12 dance: a curved line; the weight on one leg, the free leg extended, pointed
    "jump": dict(sag=(-4, .12, 0), moving=.5,
                 over=dict(near_leg=("fk", 20, 6, 70), far_leg=("fk", -18, 6, 85))),
    # F14: a seated spine is a C (slump), the legs not at a right angle, one foot forward one back
    "sit": dict(sag=(4, -.06, 0), over=dict(near_leg=("fk", 78, 4, 70), far_leg=("fk", 92, 3, 104))),
    "sit_ground": dict(sag=(8, -.08, 0)),
    "kneel": dict(sag=(10, -.04, 0)),
}

G_ACT = {
    # F21: chop at the top of the backswing - the back arched (C convex to the front), both hands joined over and
    # behind the head, the head forward watching the log, feet wide, knees soft (anticipation = squash, F21 Stanchfield)
    "chop": dict(sag=(-12, .12, 0), view=74, support="both",
                 over=dict(near_arm=("at", (.07, .2, -.1), (1, .5, .6)), far_arm=("at", (.0, .21, -.1), (1, .5, .6)),
                           near_leg=("ground", (.05, .12), 0, (0, 0, 1)), far_leg=("ground", (.04, -.1), 0, (0, 0, 1)),
                           neck=(14, 0, 0))),
    # F21: reach at full extension - one line from the support foot through the hip to the fingertips (the body leans
    # into the reach), heel up, the counter-arm back and down, the free leg trailing (F11: a limb extends opposite)
    "reach_up": dict(sag=(-4, .05, 0), front=(10, .05, 0), support="weight",
                     over=dict(near_arm=("dir", (.25, 1, .12), 1.0, (0, 0, -1)), far_arm=("dir", (.55, -.7, -.45), .9, (0, 0, -1)),
                               tiptoe=True, free_leg=("dir", (.3, -1, -.55), .97, (0, 0, 1)))),
    # F22: carry - the load hangs plumb / sits on the belly, the trunk leans back away from it, the knees bend, feet apart
    "carry": dict(sag=(-9, -.02, .02), load=.12, bend_knees=.06, support="both", view=36,
                  over=dict(near_leg=("ground", (.05, .05), 0, (0, 0, 1)), far_leg=("ground", (.03, -.05), 0, (0, 0, 1)))),
    # one hand carrying a pail / bag at the side: the arm plumb, the trunk leans the other way, the free arm out (F11, F22)
    "carry_side": dict(sag=(0, 0, 0), front=(-8, -.05, 0), load=.1, bend_knees=.03, support="both",
                       over=dict(near_arm=("dir", (.12, -1, .0), 1.0, (0, 0, -1)), far_arm=("dir", (.9, -.55, .05), .95, (0, 0, -1)),
                                 hands=("grip", "open"))),
    # F21 pitcher "all wound up": weight on the back foot, the throwing arm far back and high, the other arm pointing at
    # the target, the trunk turned back, the front leg stepping out
    "throw": dict(sag=(-6, .04, 0), support="both", view=70,
                  over=dict(near_arm=("dir", (.35, .55, -1), .97, (0, 1, 0)), far_arm=("dir", (.2, .25, 1), .95, (0, 0, -1)),
                            near_leg=("ground", (.04, .17), 0, (0, 0, 1)), far_leg=("ground", (.03, -.1), 0, (0, 0, 1)),
                            spine=(-4, -24, 0))),
    # F12 dance: a curved line in the front plane, arms up on the convex side, the free leg out and pointed
    "dance": dict(front=(8, .1, 0), sag=(-3, .04, 0), support="weight",
                  over=dict(free_leg=("dir", (.45, -1, .2), .99, (0, 0, 1)), tiptoe=True)),
    # pushing hard bends the line forward (F12: pushing ... the line), the back leg straight behind
    "push": dict(sag=(20, .04, 0), support="both",
                 over=dict(near_leg=("ground", (.03, .1), 0, (0, 0, 1)), far_leg=("ground", (.02, -.2), .02, (0, 0, 1), "toe"))),
    "garden": dict(sag=(22, -.05, 0)),
    # F11 / F22: a basket on the hip - the hip pushes out under it (the pelvis rides up on that side), the trunk leans away,
    # the free arm out for balance
    "carry_hip": dict(front=(-9, -.06, 0), load=.08, support="both",
                      over=dict(far_arm=("dir", (.8, -.6, .1), .95, (0, 0, -1)))),
    "work_at": dict(sag=(9, -.03, 0), support="both"),
    # F14 / F20: the potter on a low stool hunches over the wheel (a C), both hands down on the clay, the elbows braced
    "potter": dict(sag=(18, -.07, 0), over=dict(near_leg=("fk", 70, 14, 80), far_leg=("fk", 74, 10, 92))),
    # F22: a child on the shoulders - the load sits high on the carrier, the knees soften, the hands hold the shins
    "shoulders": dict(sag=(-2, .02, 0), load=.12, bend_knees=.02, support="both"),
    # F20 hands explain the pose: the cup at the lips, the other hand low with the saucer (a counter, not a dangling arm);
    # the head tips back a little to drink
    "drink": dict(sag=(-3, .02, 0), view=62, over=dict(near_arm=("at", (.03, .05, .2), (.2, -.3, -1)),far_arm=("at", (.12, -.36, .17), (.1, 0, -1)), hands=("grip", "open"))),
    # the fiddle under the chin: the head bows onto it, the left hand out along the neck, the bow arm's elbow up and out
    "violin": dict(sag=(2, .03, 0), front=(4, .03, 0)),
    "feed": dict(sag=(10, -.03, 0)),
    "point": dict(sag=(3, 0, 0), front=(4, .03, 0)),
    "wave": dict(front=(5, .04, 0)),
    "cheer": dict(sag=(-6, .05, 0), front=(0, 0, 0)),
    "sad": dict(sag=(8, -.08, 0)),
    "scared": dict(sag=(-8, -.04, 0)),
}

# acts whose arms are both set by the verb (no counter-move needed; the hands work together)
TWO_HAND = {"carry_hip", "work_at", "potter", "shoulders", "violin", "drink", "hands", "carry", "knit", "rod", "reins", "handlebar", "push", "hug", "pray", "chop", "akimbo", "pockets", "scared",
            "surprised", "cheer", "dance", "throw", "carry_side", "sad"}
STATIC = {"stand", "sit", "sit_ground", "cross_legged", "kneel"}


def _is_rest(spec):
    return spec is not None and spec[0] == "dir" and spec[1][1] <= -.85 and abs(spec[1][2]) < .2


def plan(P, name, act, C):
    """F10 / F13 / F16 / F21: rewrite the merged pose dict P (human.solve's) before the skeleton is built. Returns the
    gesture record (the line-of-action points, flags) that solve hands on to balance() and to the Body."""
    g = dict(G_POSE.get(name, {}))
    ga = G_ACT.get(act, {}) if act else {}
    ext = knob("gextreme")
    pitch0 = P.get("pelvis", (0, 0, 0))[0]
    mine = set()
    rec = dict(name=name, act=act, moving=g.get("moving", 0.0), load=0.0, support=ga.get("support", "both"))
    if ext:
        over = dict(g.get("over", {}))
        if ga:
            over.update(ga.get("over", {}))
            # an act's own line of action replaces the body pose's (the verb decides the gesture)
            for k in ("sag", "front"):
                if k in ga:
                    g[k] = ga[k]
            if "view" in ga:
                P["view"] = ga["view"]
            rec["load"] = ga.get("load", 0.0)
            if ga.get("bend_knees"):
                rec["bend_knees"] = ga["bend_knees"]
        free = over.pop("free_leg", None)
        if over.pop("tiptoe", False):
            P["tiptoe_weight"] = True
        for k, v in over.items():
            mine.add(k)
            if k in ("spine", "neck") and k in P:
                a = P[k]
                P[k] = (a[0] + v[0], a[1] + v[1], a[2] + v[2])
            else:
                P[k] = v
        if free is not None:
            P["near_leg"] = free      # the free leg is the non-weight (near) one
            mine.add("near_leg")
    # ---- F10: the line of action -> pelvis / chest / neck pitch (side plane) and roll (front plane)
    if knob("gloa"):
        hip = C["hip_y"]
        chest, neck = (hip + C["neck_base"]) * .5 + .04, C["neck_base"]
        sag, front = g.get("sag"), g.get("front")
        if sag is not None and not P.get("lie"):
            pts = loa_curve(*sag)
            # seated / kneeling figures: the trunk's line starts at the seat, so read the curve from the pelvis up
            lo = 0.0 if not (P.get("seat") or P.get("ground_seat") or P.get("kneel")) else hip
            sc = lambda y: lo + (y - lo) / (1 - lo) if lo else y
            tp, tc, tn = _tangent_at(pts, sc(hip)), _tangent_at(pts, sc(chest)), _tangent_at(pts, sc(neck))
            pe, sp, nk = P.get("pelvis", (0, 0, 0)), P.get("spine", (0, 0, 0)), P.get("neck", (0, 0, 0))
            P["pelvis"] = (pe[0] * .35 + tp, pe[1], pe[2])
            P["spine"] = (sp[0] * .35 + (tc - tp) + (tn - tc) * .5, sp[1], sp[2])
            P["neck"] = (nk[0] + (tn - tc) * .5, nk[1], nk[2])
            rec["sag"] = pts
            # an FK leg hangs in the pelvis frame: keep its angle to the vertical when the curve re-tips the pelvis (the
            # wave-15 specs were relative to their own pitch; this lane's extremes are absolute)
            for k in ("near_leg", "far_leg"):
                sp_ = P.get(k)
                if sp_ is not None and sp_[0] == "fk":
                    dp = P["pelvis"][0] - (0.0 if k in mine else pitch0)
                    P[k] = (sp_[0], sp_[1] + dp) + tuple(sp_[2:])
            if not lo:
                # the support foot sits under the curve's base: feet offset from the hip by the curve's u at the hip
                rec["foot_fwd"] = -_u_at(pts, hip)
        if front is not None and not P.get("lie"):
            pts = loa_curve(*front)
            tp, tc, tn = _tangent_at(pts, C["hip_y"]), _tangent_at(pts, chest), _tangent_at(pts, neck)
            rec["front"] = (tp, tc - tp, tn - tc)   # roll toward the lead side (signed by lead_s in solve)
            rec["front_pts"] = pts
    # ---- F13: contrapposto for every standing figure the verb leaves level
    if knob("gcontra") and name == "stand" and not (act and act in G_ACT and G_ACT[act].get("support") == "both"):
        rec["contra"] = True
        rec["support"] = "weight"
        if "near_leg" not in mine:
            # the free leg: the knee drops and bends, the foot steps out and a little forward, heel up (F13)
            P["near_leg"] = ("ground", (.06, .085), .02, (0, 0, 1))
    # ---- F16: the counter-move - an arm the verb sets gets its opposite working against it
    if knob("gcounter") and act and act not in TWO_HAND:
        lead, other = P.get("near_arm"), P.get("far_arm")
        if lead is not None and _is_rest(other):
            P["far_arm"] = _counter(lead)
            rec["counter"] = True
    return rec


def _counter(spec):
    """the opposite arm's counter to a lead arm spec (F16): forward -> back, raised -> down and out, the elbow bent"""
    if spec[0] == "dir":
        d = spec[1]
        fwd = -.45 if d[2] > -.1 else .35
        up = -.85 if d[1] > -.3 else -.6
        return ("dir", (.32, up, fwd), .9, (.1, 0, -1) if fwd > 0 else (.1, 0, 1))
    if spec[0] == "at":
        d = spec[1]
        return ("dir", (.3, -.85, -.35 if d[2] > 0 else .3), .9, (.1, 0, 1))
    if spec[0] == "fk":
        return ("dir", (.2, -.9, -.3), .92, (.1, 0, 1))
    return ("dir", (.3, -.85, -.3), .9, (.1, 0, 1))


# ------------------------------------------------------------------------------------------------ mass + support
def mass_points(B):
    """(point, mass fraction) for every body segment (F11: the mass-weighted centre, from the segment table)"""
    C = B.C
    pts = [(B.head_c, MASS["head"]), ((B.rib + B.root) * .5, MASS["trunk"])]
    for s in (1, -1):
        pts += [((B.sho[s] + B.elb[s]) * .5, MASS["upper"]), ((B.elb[s] + B.wri[s]) * .5, MASS["fore"]),
                (B.wri[s] + B.hand_dir[s] * C["hand"] * .4, MASS["hand"]),
                ((B.hip[s] + B.knee[s]) * .5, MASS["thigh"]), ((B.knee[s] + B.ankle[s]) * .5, MASS["shank"]),
                (B.ankle[s], MASS["foot"])]
    load = getattr(B, "load", 0.0)
    if load:
        hands = (B.wri[1] + B.wri[-1]) * .5 if getattr(B, "load_both", True) else B.wri[B.lead_s]
        pts.append((hands, load))
    return pts


def com(B):
    pts = mass_points(B)
    m = sum(w for _, w in pts)
    return sum(p * w for p, w in pts) / m


def support_points(B, only=None):
    """ground contacts (x, z): planted feet (heel + ball), knees down. only = one side's foot (the weight foot)"""
    out = []
    C = B.C
    fwd = B.Rp @ V(0, 0, 1)
    fwd = unit(V(fwd[0], 0, fwd[2]))
    for s in (1, -1):
        if only is not None and s != only:
            continue
        a = B.ankle[s]
        if a[1] > C["ankle_y"] + .05 and B.foot_mode.get(s) not in ("toe_back",):
            continue
        heel, ball = a - fwd * C["foot"] * .18, a + fwd * C["foot"] * .62
        if B.foot_mode.get(s) in ("heel_up", "toe"):
            heel = a + fwd * C["foot"] * .45
        if B.foot_mode.get(s) == "toe_back":
            k = B.knee[s]
            out.append(V(k[0], 0, k[2]))
            heel = ball = V(a[0], 0, a[2])
        side = unit(np.cross(V(0, 1, 0), fwd)) * C["W"]["cf"] * .5
        out += [V(heel[0], 0, heel[2]) + side, V(heel[0], 0, heel[2]) - side, V(ball[0], 0, ball[2]) + side,
                V(ball[0], 0, ball[2]) - side]
    return out


def _hull2(pts):
    """convex hull of 2D points (monotone chain), counter-clockwise"""
    P = sorted(set((round(float(p[0]), 6), round(float(p[1]), 6)) for p in pts))
    if len(P) <= 2:
        return P
    cr = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in P:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(P):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def hull_offset(hull, q, shrink=0.0):
    """vector from q to the nearest point of the hull shrunk toward its centroid (0 if q is inside)"""
    if not hull:
        return np.zeros(2)
    H = np.array(hull, float)
    cen = H.mean(0)
    H = cen + (H - cen) * (1 - shrink)
    q = np.asarray(q, float)
    if len(H) < 3:
        return (H.mean(0) - q) if np.linalg.norm(H.mean(0) - q) > 1e-9 else np.zeros(2)
    inside = True
    n = len(H)
    for i in range(n):
        a, b = H[i], H[(i + 1) % n]
        if (b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0]) < 0:
            inside = False
            break
    if inside:
        return np.zeros(2)
    best, bd = None, 1e9
    for i in range(n):
        a, b = H[i], H[(i + 1) % n]
        ab = b - a
        t = float(np.clip(np.dot(q - a, ab) / (np.dot(ab, ab) + 1e-12), 0, 1))
        p = a + ab * t
        d = float(np.linalg.norm(p - q))
        if d < bd:
            best, bd = p, d
    return best - q


def balance_shift(B, rec):
    """F11 / F12: the horizontal (x, z) shift of the upper body that puts the centre of mass where the gesture wants it:
    static -> inside the support hull (shrunk 25%); moving -> ahead of the support (top ahead of the base), never
    behind it. Returns a model-space vector (y = 0)."""
    sup = support_points(B)
    if not sup:
        return V(0, 0, 0)
    c = com(B)
    hull = _hull2([(p[0], p[2]) for p in sup])
    if rec.get("moving", 0) <= .35:
        if rec.get("support") == "weight":
            # F13 / F11: in contrapposto the plumb line from the pit of the neck falls on the WEIGHT foot
            ws = support_points(B, only=-B.near_s)
            if ws:
                hull = _hull2([(p[0], p[2]) for p in ws])
        d = hull_offset(hull, (c[0], c[2]), shrink=.25)
        return V(d[0], 0, d[1])
    # moving: the COM ahead of the front edge of the support by ~ speed (the lean does the rest)
    fwd = B.Rp @ V(0, 0, 1)
    fwd = unit(V(fwd[0], 0, fwd[2]))
    front = max(float(np.dot(p, fwd)) for p in sup)
    want = front + .02 * rec["moving"]
    have = float(np.dot(c, fwd))
    return fwd * max(0.0, want - have)


# ------------------------------------------------------------------------------------------------ solve hooks
def frame_rolls(G, P, roll, sroll, nk, root, near_s, lead_s, hh):
    """front-plane angles: F13 contrapposto (pelvis up on the weight leg, shoulders the other way, the head tilted) and
    the front line of action (a lean toward the lead side). The weight leg is the far one (human.POSES['stand'])."""
    if G.get("contra") and P.get("weight") == "far":
        roll = 9.0 * near_s                 # the free (near) hip drops (F13: pelvis +5..10 deg, up on the weight side)
        sroll = -15.0 * near_s              # shoulders tip the other way: -5 deg absolute
        nk = (nk[0], nk[1], nk[2] + 7.0 * near_s)   # the head tilts back across (never square on the shoulders)
        root = root + V(-near_s * hh * .3, 0, 0)    # the pelvis slides over the weight foot
    fr = G.get("front")
    if fr is not None:
        roll += fr[0] * lead_s
        sroll += fr[1] * lead_s
        nk = (nk[0], nk[1], nk[2] + fr[2] * lead_s)
    return roll, sroll, nk, root


def foot_fit(G, P, near, lift):
    """a planted foot's extra forward offset from its hip (the curve's base, F10) and lift (a tiptoe weight foot)"""
    ff = float(np.clip(G.get("foot_fwd", 0.0), -.1, .1))
    if P.get("tiptoe_weight") and not near:
        lift = max(lift, .03)
    if G.get("contra") and near and lift < .02:
        lift = .02                          # F13: the free knee drops, its heel comes up
    return ff, lift


UPPER = ("root", "lumbar", "neck_base", "rib", "belly", "head_c", "head_pivot")


def _shift_upper(B, d, planted_s):
    for k in UPPER:
        setattr(B, k, getattr(B, k) + d)
    for dd in (B.sho, B.elb, B.wri, B.hip):
        for s in dd:
            dd[s] = dd[s] + d
    for s in (1, -1):
        if s not in planted_s:
            B.knee[s] = B.knee[s] + d
            B.ankle[s] = B.ankle[s] + d


def _reik(B, planted, l1, l2):
    from .core import ik2
    fwd = B.Rp @ V(0, 0, 1)
    fwd = unit(V(fwd[0], 0, fwd[2]))
    for s, tgt in planted:
        B.knee[s], B.ankle[s] = ik2(B.hip[s], tgt, l1, l2, fwd)


def settle(B, G, planted, l1, l2):
    P = B.P
    B.load = G.get("load", 0.0)
    B.load_both = G.get("act") != "carry_side"
    if P.get("air") or P.get("lie") or P.get("seat") or P.get("ground_seat") or P.get("kneel"):
        return
    ps = set(s for s, _ in planted)
    bk = G.get("bend_knees", 0.0)
    if bk and planted and knob("gextreme"):
        _shift_upper(B, V(0, -bk, 0), ps)          # F22: the knees bend under a load
        _reik(B, planted, l1, l2)
    if knob("gbal") and planted and G.get("moving", 0) <= .35:
        budget = .12
        for _ in range(3):                         # the legs re-solve after each slide, so settle in a few steps
            d = balance_shift(B, G)
            n = float(np.linalg.norm(d))
            if n < 1e-4 or budget <= 0:
                break
            d = d * min(1.0, budget / n)
            budget -= min(n, budget)
            if G.get("support") == "weight":
                # one foot carries the figure: the artist puts that foot under the plumb line (move the foot most,
                # the trunk a little) rather than dragging the gesture over it
                ws = -B.near_s
                planted = [(s_, t_ - d * .65 if s_ == ws else t_) for s_, t_ in planted]
                d = d * .35
            _shift_upper(B, d, ps)                 # F11: slide the trunk over the support hull
            _reik(B, planted, l1, l2)
            G["slid"] = G.get("slid", 0.0) + min(n, .12)


def _rotate_about(B, o, R):
    for k in UPPER:
        setattr(B, k, o + R @ (getattr(B, k) - o))
    for dd in (B.sho, B.elb, B.wri, B.hip, B.knee, B.ankle):
        for s in dd:
            dd[s] = o + R @ (dd[s] - o)
    for s in B.hand_dir:
        B.hand_dir[s] = R @ B.hand_dir[s]
    B.Rp, B.Rc, B.Rh = R @ B.Rp, R @ B.Rc, R @ B.Rh


def tip(B, G):
    """F12: a moving figure's centre of mass ahead of its support foot - the whole figure tips forward about the ball of
    the lowest foot until it is (<= 12 deg)"""
    if not knob("gbal") or G.get("moving", 0) <= .35 or B.P.get("air"):
        return
    d = balance_shift(B, G)
    n = float(np.linalg.norm(d))
    if n < 1e-4:
        return
    c = com(B)
    h = max(.2, float(c[1]))
    ang = min(math.radians(12), math.atan2(n, h))
    s = min((1, -1), key=lambda s_: float(B.ankle[s_][1]))
    fwd = unit(d)
    o = V(B.ankle[s][0], 0, B.ankle[s][2]) + fwd * B.C["foot"] * .5
    axis = unit(np.cross(V(0, 1, 0), fwd))       # tip the top toward fwd
    from .core import rx
    # rotation about `axis` by ang (Rodrigues)
    K = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    R = np.eye(3) + math.sin(ang) * K + (1 - math.cos(ang)) * K @ K
    _rotate_about(B, o, R)
    low = min(float(B.ankle[s_][1]) for s_ in (1, -1))
    dy = B.C["ankle_y"] - low
    if abs(dy) > 1e-6:
        for k in UPPER:
            setattr(B, k, getattr(B, k) + V(0, dy, 0))
        for dd in (B.sho, B.elb, B.wri, B.hip, B.knee, B.ankle):
            for s_ in dd:
                dd[s_] = dd[s_] + V(0, dy, 0)
    G["tipped"] = math.degrees(ang)


def _bend(a, b, c):
    u, v = b - a, c - b
    ang = math.degrees(math.acos(float(np.clip(np.dot(unit(u), unit(v)), -1, 1))))
    return ang, unit(np.cross(u, v))


def record(B, G):
    """what the form lane reads off the posed body (round-0 interface): the line of action in model space, the bend at
    each elbow / knee (angle, plane normal: the stretch side is the convex one), the trunk's tilt / twist (rib vs
    pelvis roll and yaw: the bean's C and S), the ground support and the centre of mass"""
    B.gesture = G
    pts = G.get("sag")
    if pts is not None:
        fwd = B.Rp @ V(0, 0, 1)
        fwd = unit(V(fwd[0], 0, fwd[2]))
        base = (B.ankle[1] + B.ankle[-1]) * .5
        base = V(base[0], 0, base[2])
        B.loa = [base + fwd * float(u) + V(0, float(v), 0) for u, v in pts]
    else:
        B.loa = None
    B.bend = {}
    for s in (1, -1):
        B.bend[("elbow", s)] = _bend(B.sho[s], B.elb[s], B.wri[s])
        B.bend[("knee", s)] = _bend(B.hip[s], B.knee[s], B.ankle[s])
    Rrel = B.Rp.T @ B.Rc
    B.tilt = math.degrees(math.atan2(Rrel[0, 1], Rrel[1, 1]))     # rib cage roll vs the pelvis (+ toward the body's left)
    B.twist = math.degrees(math.atan2(Rrel[0, 2], Rrel[2, 2]))    # rib cage yaw vs the pelvis
    B.support = support_points(B)
    B.com = com(B)
    B.spine_pts = [B.root, B.lumbar, B.rib, B.neck_base]    # pelvis -> neck (form bends the bean along it)
