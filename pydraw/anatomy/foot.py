"""The foot as one sculpt (wave 17, hands lane): a wedge with a high inner arch and a flat low outer edge, the heel,
the ball, stepped toes, the inner ankle bone higher than the outer; bare or in a simple shoe. Rules cite
docs/research17/units/hand_foot.md by number (r31..r35, r39); hands.md rN = docs/research17/hands.md.
Pure numpy, rules only.

FRAME (body's ANKLE frame, board round 0): origin = ankle joint (between the malleoli, top of the talus), +x = LATERAL
(outward), +y = up, +z = forward (toes); the floor is y = -ankle_h. That frame is right-handed for the LEFT foot, which
is the canonical model here; side="R" in a right-handed frame mirrors it (x then points medial). If an assembler passes
the anatomical (lateral, up, forward) axes for both feet, use side="L" for both (the improper R mirrors).
Canonical unit = foot_L (heel back -> big toe tip); the Part works in metres (foot_len).

  Foot(shoe=False, side="L", foot_len=.25)  core Part (eval / bounds / landmarks / lines / albedo)
  checks()                                    the measurable checklist items 16-19
Knob: PYDRAW_EXP foot=0 tells callers to ignore it (enabled()).
"""
import math
import os

import numpy as np

from pydraw.anatomy.core import smin, smax, round_cone, length as _len, Part, Line, SKIN, NAIL, SHOE
from pydraw.anatomy import core as _core
from pydraw.anatomy.hand import seg_box, poly2d, _flex, _unit, _sprofile, smooth_loop, F32

FOOT_LEN = 0.25      # metres, adult (hands.md r35: foot ~ head length)
ANKLE_H = .27        # floor -> ankle joint, foot_L units (my estimate from a 26 cm foot, joint ~7 cm up)


def enabled():
    for kv in os.environ.get("PYDRAW_EXP", "").replace(";", ",").split(","):
        if kv.strip() in ("foot=0", "foot=off"):
            return False
    return True


def ell(p, c, r, R=None):
    return _core.ellipsoid(p, c, r, R)


# ------------------------------------------------------------------ construction (canonical LEFT foot, foot_L = 1)
FLOOR = -ANKLE_H
HEEL_Z, TIP_Z = -.245, .755          # heel back and big-toe tip along z (the ankle sits ~1/4 back, r32 tarsus ~ half)

# r31 + r33: planform (x lateral +, z forward); the outer border is long and nearly straight (a slight indentation
# from the heel), the inner border swings in at the arch; the metatarsal-head line slants back to the little toe
PLAN = [(.000, HEEL_Z), (.085, -.215), (.112, -.12), (.118, .05), (.140, .26), (.158, .39), (.140, .425),
        (.060, .460), (-.040, .480), (-.125, .490), (-.158, .455), (-.150, .36), (-.120, .22), (-.110, .05),
        (-.100, -.12), (-.080, -.215)]

PLAN_S = None   # the smoothed planform (set below)

# toes: root (x, z), segment lengths, width, height, pitch per segment (deg; + = up). r35: big toe a box of 2
# segments sweeping up ("ski slope"), twice the size of the second; small toes 3 segments pitched DOWN ("can never
# curve up"), roots on a curve slanting back so the little-toe root is .28 L from the tip.
TOES = [
    dict(name="big", root=(-.105, .480), segs=(.150, .125), w=.128, h=.098, pitch=(2, 13), yaw=-3, rr=.30),
    dict(name="second", root=(-.030, .462), segs=(.120, .066, .056), w=.072, h=.070, pitch=(6, -26, -12), yaw=1),
    dict(name="third", root=(.030, .445), segs=(.106, .060, .050), w=.069, h=.067, pitch=(6, -28, -12), yaw=4),
    dict(name="fourth", root=(.083, .432), segs=(.092, .054, .046), w=.066, h=.064, pitch=(5, -30, -12), yaw=7),
    dict(name="little", root=(.130, .430), segs=(.072, .046, .042), w=.064, h=.060, pitch=(3, -30, -14), yaw=12),
]


PLAN_S = smooth_loop(PLAN, 5)


def _toe_chain(t):
    """segments (a, R, L, w, h) for one toe, built like a finger: R rows (u lateral, v along, w up)"""
    x, z = t["root"]
    a = math.radians(t["yaw"])
    v = _unit([math.sin(a), 0, math.cos(a)])
    up = np.array([0, 1, 0], F32)
    u = np.cross(v, up).astype(F32)
    R = np.stack([u, v, up]).astype(F32)
    y0 = FLOOR + .52 * t["h"] + .004
    p = np.array([x, y0, z], F32)
    out = []
    prev = 0.0
    for j, L in enumerate(t["segs"]):
        R = _flex(R, -(t["pitch"][j] - prev))       # _flex bends toward -w (down); a + pitch lifts
        prev = t["pitch"][j]
        ww = t["w"] * (1 - .08 * j)
        hh = t["h"] * (1 - .10 * j)
        out.append((p.copy(), R.copy(), L, ww, hh))
        p = p + R[1] * L
    return out, p


def _top_h(x, z):
    """r31-r32: height of the dorsal surface above the floor: high at the instep over the talus, falling as a
    'deck of cards' to the metatarsal heads; the top plane sits toward the inner (medial) side"""
    base = _sprofile(z, (-.25, -.05, .10, .47), (.150, .245, .220, .100))
    mx = np.clip((.06 - x) / .2, 0, 1)
    mz = np.clip(1 - np.abs(z - .15) / .35, 0, 1)
    med = .030 * (mx * mx * (3 - 2 * mx)) * (mz * mz * (3 - 2 * mz))      # smooth: no crease along the instep
    dome = .018 * np.exp(-((z - .33) / .14) ** 2) * np.clip(1 - np.abs(x + .01) / .17, 0, 1)   # metatarsal dome
    return base + med + dome


def _bot_h(x, z):
    """r31: the inner arch is high (a 'cave'), the outer edge flat on the ground with only a slight lift"""
    arch = .085 * np.exp(-((z - .16) / .16) ** 2) * np.clip((.02 - x) / .12, 0, 1)
    lat = .010 * np.exp(-((z - .12) / .14) ** 2) * np.clip((x - .04) / .08, 0, 1)
    return arch + lat


def foot_sdf(p, shoe=False):
    """signed distance (foot_L units) and a material code (0 skin, 1 nail, 2 shoe, 3 sole) for canonical points"""
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    # the body: planform extruded between the arched sole and the sloping top, edges rounded (r31, r32)
    d2 = poly2d(x, z, PLAN_S)
    yb = FLOOR + _bot_h(x, z)
    yt = FLOOR + _top_h(x, z)
    dy = np.maximum(yb - y, y - yt)
    r = .085                                   # well rounded edges: no line where the deck meets the planform
    m = np.stack([d2 + r, dy + r], -1)
    d = _len(np.maximum(m, 0)) + np.minimum(m.max(-1), 0) - r
    # heel: the fat pad wraps the calcaneus "like a donut", sticks out behind the line of the leg (r33, r34)
    d = smin(d, ell(p, np.array([.010, FLOOR + .085, -.165], F32), (.105, .085, .095)), .05)
    # ball of the foot: the pad under the metatarsal heads, along the slanting head line (r34)
    hl = _unit([.30, 0, -.11])
    Rb = np.stack([hl, [0, 1, 0], np.cross(hl, [0, 1, 0])]).astype(F32)
    d = smin(d, ell(p, np.array([-.02, FLOOR + .045, .485], F32), (.165, .045, .060), Rb), .04)
    # outer border pad (the lateral column carries the weight, flat on the floor)
    d = smin(d, ell(p, np.array([.10, FLOOR + .035, .18], F32), (.045, .035, .20)), .04)
    # the leg stub: narrowest a little above the ankle bones, the Achilles tendon behind (r33, Tuts+)
    yy = y
    hw = _sprofile(yy, (-.02, .10, .55), (.115, .100, .135))
    hd = _sprofile(yy, (-.02, .10, .55), (.115, .082, .125))
    zc = _sprofile(yy, (-.02, .10, .55), (-.010, -.002, -.020))     # the back curves IN above the heel (Achilles)
    leg = np.sqrt((x / hw) ** 2 + ((z - zc) / hd) ** 2) * np.minimum(hw, hd) - np.minimum(hw, hd)
    leg = np.maximum(leg, -(yy + .02))
    leg = np.maximum(leg, yy - .50)
    d = smin(d, leg * .9, .09)
    d = smin(d, round_cone(p, np.array([0, FLOOR + .10, -.17], F32), np.array([0, .25, -.080], F32), .036, .030),
             .05)                                                                 # the tendon into the heel
    # ankle bones (r33): inner one HIGHER, outer one LOWER and further back
    d = smin(d, ell(p, np.array([-.090, .005, .010], F32), (.040, .050, .045)), .03)
    d = smin(d, ell(p, np.array([.092, -.035, -.030], F32), (.038, .048, .042)), .03)
    d_body = d
    dn = np.full(len(p), 1e3, F32)
    for t in TOES:
        ch, tip = _toe_chain(t)
        dt = None
        for j, (a, R, L, w, h) in enumerate(ch):
            last = j == len(ch) - 1
            # r35 / Hampton: toes are boxes (flat on top, the big toe "closer to a box" and facing up), joints
            # overlapping so a bent toe shows a knuckle, not a gap; the tip is a wedge with the pad under it
            ov0 = .25 * w if j > 0 else 0.0
            s = seg_box(p, a - R[1] * ov0, R, L + ov0, w, w * (.94 if not last else .86), h, h * (.95 if not last else .62),
                        rr=t.get("rr", .34), jb=.06)
            pad = ell(p, a + R[1] * ((.5 if not last else .62) * L) - R[2] * (.20 * h),
                      (.44 * w, (.45 if not last else .36) * L, .30 * h), R)
            s = smin(s, pad, .15 * w)
            dt = s if dt is None else smin(dt, s, .16 * w)
        # toes are separate (small k): never one paddle; the big toe stands apart (r35 "separated by a gap")
        d = smin(d, dt, .035 if t["name"] != "big" else .04)
        a, R, L, w, h = ch[-1]
        q = (p - a) @ R.T
        nail = np.maximum(np.maximum(dt - (.002 + .004 * np.clip((.86 * L - q[:, 1]) / (.3 * L), 0, 1)),
                                     np.maximum(.34 * L - q[:, 1], q[:, 1] - .88 * L)),
                          np.maximum(np.abs(q[:, 0]) - .31 * w, .22 * h - q[:, 2]))
        dn = np.minimum(dn, nail)
    mat = np.where(dn < d + .001, 1, 0).astype(np.int16)
    d = np.minimum(d, dn)
    if shoe:
        # a simple shoe (hands.md r35: shoes add ~10%): an offset shell of the bare foot with one smooth toe box,
        # a flat sole slab under the whole footprint (it bridges the arch), and a collar below the ankle bones
        # the upper ignores the toes: one smooth toe box over them (a shoe never shows the toes)
        toebox = ell(p, np.array([-.010, FLOOR + .060, .575], F32), (.172, .100, .205))   # a domed toe box
        toebox = np.maximum(toebox, FLOOR - .01 - y)
        upper = smin(d_body - .024, toebox - .010, .08)
        collar = FLOOR + .225 + .045 * np.clip(-z * 3, 0, 1)            # the collar rises a little at the heel
        upper = smax(upper, y - collar, .02)
        # a rolled collar rim: a thin band a little proud of the upper along the opening
        rim = np.maximum(np.abs(y - collar + .012) - .012, d_body - .034)
        upper = smin(upper, np.maximum(rim, y - collar), .01)
        foot_in = d
        # the sole: a slab slightly WIDER than the upper (the welt edge shows all round), flat under the arch
        plan = np.minimum(poly2d(x, z, PLAN_S) - .012, poly2d(x, z, smooth_loop([(-.17, .48), (.15, .42), (.10, .76), (-.10, .81)], 5)) + .010)
        sole = np.maximum(plan, np.maximum(FLOOR - .035 - y, y - (FLOOR + .018)))
        heel_lift = np.maximum(poly2d(x, z, PLAN_S) - .02, np.maximum(FLOOR - .035 - y, y - (FLOOR + .03)))
        heel_lift = np.maximum(heel_lift, z - .05)
        sole = np.minimum(sole, heel_lift)
        dsh = np.minimum(upper, sole)
        # the leg (above the collar) stays bare skin
        d_leg = np.maximum(foot_in, -(y - (FLOOR + .19)))
        dd = np.minimum(dsh, d_leg)
        mat = np.where(d_leg <= dsh, 0, np.where(sole <= upper + .002, 3, 2)).astype(np.int16)
        return dd, mat
    return d, mat


def landmarks():
    L = dict(ankle=np.zeros(3, F32), heel=np.array([0, FLOOR + .07, HEEL_Z], F32),
             mall_in=np.array([-.12, .005, .010], F32), mall_out=np.array([.118, -.035, -.030], F32),
             ball_in=np.array([-.13, FLOOR + .03, .54], F32), ball_out=np.array([.15, FLOOR + .03, .44], F32),
             arch_in=np.array([-.12, FLOOR + _bot_h(np.array([-.12]), np.array([.16]))[0], .16], F32),
             arch_out=np.array([.13, FLOOR + _bot_h(np.array([.13]), np.array([.16]))[0], .16], F32))
    for i, t in enumerate(TOES):
        ch, tip = _toe_chain(t)
        L[f"toe_{t['name']}_root"] = ch[0][0]
        L[f"toe_{t['name']}_tip"] = tip
        L[f"toe_tip_{i + 1}"] = tip
    L.update(malleolus_med=L["mall_in"], malleolus_lat=L["mall_out"], arch_med=L["arch_in"], arch_lat=L["arch_out"])
    return L


def checks():
    """checklist items 16-19 (hand_foot.md) measured on the construction"""
    L = landmarks()
    out = {}
    ai, ao = float(L["arch_in"][1] - FLOOR), float(L["arch_out"][1] - FLOOR)
    out["16_foot_not_slab"] = (ai >= .06 and ao <= .02, dict(arch_in=round(ai, 3), arch_out=round(ao, 3)))
    mi, mo = L["mall_in"], L["mall_out"]
    out["17_ankle_knobs"] = (bool(mi[1] > mo[1] and mo[2] < mi[2]),
                             dict(in_y=round(float(mi[1]), 3), out_y=round(float(mo[1]), 3),
                                  out_back=round(float(mi[2] - mo[2]), 3)))
    small = [t for t in TOES if t["name"] != "big"]
    up = any(max(t["pitch"][1:]) > 0 for t in small)
    out["18_toes_not_sausages"] = (bool(TOES[0]["w"] >= 1.7 * small[0]["w"] and not up),
                                   dict(big_w=TOES[0]["w"], second_w=small[0]["w"], small_curl_up=up))
    tips = [float(L[f"toe_{t['name']}_tip"][2]) for t in TOES]
    root_l = TIP_Z - float(L["toe_little_root"][2])
    out["19_toe_line_slants"] = (bool(all(np.diff(tips[1:]) < 0) and .25 <= root_l <= .33),
                                 dict(tips_z=[round(v, 3) for v in tips], little_root_from_tip=round(root_l, 3)))
    return out


def attach(Fa, shoe=False):
    """the foot placed on body's ANKLE frame (person.frames: o = ankle joint, R rows x = y cross z, y = forward,
    z = up, side +1 = the subject's left; floor at ankle_h below o; unit foot_len). Body's x is lateral on the right
    foot and medial on the left; this Part's x is lateral on side "L" and medial on side "R", y up, z forward:
    (x, y, z)_foot = (-x, z, y)_body for both feet (a proper rotation). The foot is lifted or lowered so its sole
    sits on body's floor (the ankle height of the rig and of this construction differ a little)."""
    s = int(np.sign(Fa.get("side", 1)) or 1)
    L = float(Fa.get("foot_len", Fa.get("unit")))
    part = Foot(shoe=shoe, side="L" if s > 0 else "R", foot_len=1.0)
    R = np.asarray(Fa["R"], float)
    Rm = np.stack([-R[0], R[2], R[1]])
    o = np.asarray(Fa["o"], float)
    ah = float(Fa.get("ankle_h", ANKLE_H * L))
    t = o + R[2] * (ANKLE_H * L - ah)
    return _core.Placed(part, R=Rm, t=t, scale=L, name="foot_" + ("l" if s > 0 else "r"))


def build_foot(L=FOOT_LEN, side=-1, shoe=False):
    """builder: L = foot length; side -1 left (canonical, x lateral), +1 right (x medial in a right-handed frame)"""
    return Foot(shoe=shoe, side="L" if side < 0 else "R", foot_len=L)


class Foot(Part):
    """one foot as a core Part in body's ANKLE frame (metres). shoe=True: a simple closed shoe."""
    name = "foot"

    def __init__(self, shoe=False, side="L", foot_len=FOOT_LEN, leg=True):
        self.shoe, self.side, self.s = shoe, side, float(foot_len)
        self._sx = 1.0 if side == "L" else -1.0
        self.params = dict(foot_L=self.s, ankle_h=ANKLE_H * self.s, width=.33 * self.s,
                           arch_in=.085 * self.s, mall_drop=.04 * self.s, mall_back=.04 * self.s)

    def _q(self, p):
        q = np.asarray(p, F32) / self.s
        return np.stack([q[:, 0] * self._sx, q[:, 1], q[:, 2]], -1).astype(F32)

    def _out(self, q):
        q = np.asarray(q, float)
        q2 = q.reshape(-1, 3)
        return (np.stack([q2[:, 0] * self._sx, q2[:, 1], q2[:, 2]], -1) * self.s).reshape(q.shape)

    def eval(self, p, want_mat=False):
        d, m = foot_sdf(self._q(p), self.shoe)
        d = d.astype(float) * (self.s * .9)
        if want_mat:
            return d, np.select([m == 1, m >= 2], [NAIL, SHOE], SKIN).astype(np.int16)
        return d

    def bounds(self):
        lo = np.array([-.24, FLOOR - .05, HEEL_Z - .05])
        hi = np.array([.24, .52, TIP_Z + .05])
        P = self._out(np.array([lo, hi]))
        return P.min(0), P.max(0)

    def landmarks(self):
        return {k: self._out(v) for k, v in landmarks().items()}

    def lines(self):
        out = {}
        if not self.shoe:
            for t in TOES:
                ch, tip = _toe_chain(t)
                a, R, L, w, h = ch[-1]
                pts = []
                for th in np.linspace(0, 2 * math.pi, 13):
                    al = .58 + .28 * math.cos(th)
                    pts.append(a + R[1] * (al * L) + R[0] * (.36 * w * math.sin(th)) + R[2] * (.5 * h))
                out[f"nail_toe_{t['name']}"] = Line(self._out(np.array(pts)), "nail", .35, closed=True)
        else:   # the sole edge and the collar are the lines a shoe is drawn with
            pts = [(x, FLOOR + .018, z) for x, z in PLAN + PLAN[:1]]
            out["sole_edge"] = Line(self._out(np.array(pts)), "contour", 1.0, closed=True)
        return out

    def albedo(self, P, N, mat):
        if not self.shoe:
            return None
        q = self._q(P)
        c = np.tile(np.array([.30, .20, .14], F32), (len(P), 1))         # leather upper
        sole = (q[:, 1] < FLOOR + .02) & (mat == SHOE)
        c[sole] = (.16, .14, .13)
        skin = mat == SKIN
        c[skin] = (.93, .76, .64)
        nail = mat == NAIL
        c[nail] = (.93, .78, .74)
        return c
