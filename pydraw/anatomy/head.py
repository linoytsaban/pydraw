"""The head as a whole and the neck, as one SDF sculpt built from construction rules (wave 17, head lane).

Research: docs/research17/units/head_neck_hair.md (rules R1-R36). Method (smooth union inside a part, smooth-max
carving, mirrored coordinates, tapered sticks) learned from procedural_humans.md; no code or constants copied.

FRAME (head units, H = 1 = crown to chin, hair excluded):
  y up, crown y=+0.5, chin y=-0.5, so the ADULT eye line is y=0 (R1: eyes at half the head).
  z = the direction the face points; z=0 is the ear-canal plane (Loomis side-plane axis), nose tip z ~ +0.56,
  back of skull z ~ -0.45 (R4: nose tip to occiput = 1.0 H).
  x = the subject's LEFT (+x is the viewer's right in a front view). Names ending _L are +x, _R are -x.

The landmark dict (landmarks()) is the single source of truth: every primitive below is placed from it, the features
lane sits the eye / nose / mouth / ear on it, the body lane hangs the head on `neck_base` / `neck_axis`.

Knobs (PYDRAW_EXP name=0 turns a rule off): hd_sock (carved eye sockets), hd_brow (brow ridge), hd_cheek (cheekbone
wedges), hd_jaw (jaw corner under the ear), hd_side (Loomis side-plane flattening), hd_scm (sternomastoid V),
hd_trap (trapezius buttress), hd_tilt (forward neck tilt), hd_sex (male square / female round construction),
hd_age (child / baby / elder proportions), hd_zone (Gurney colour zones).
"""
import os
import math
import numpy as np

F32 = np.float32


def knob(name, default=1.0):
    for kv in os.environ.get("PYDRAW_EXP", "").split(","):
        if "=" in kv:
            k, v = kv.split("=", 1)
            if k.strip() == name:
                try:
                    return float(v)
                except ValueError:
                    return default
    return default


# ---------------------------------------------------------------- SDF helpers: depict's core (anatomy/core.py)
from pydraw.anatomy.core import (smin, smax, ellipsoid, sphere, round_cone, sabs, Part, Line, bezier_pts,  # noqa: E402
                                 MAT, SKIN, LIP, SCLERA, IRIS, PUPIL, LID, HAIR, BROW)


def mirrored(p, e=0.004):
    """mirrored coordinates with a soft midline (model the +x = subject's-left side)"""
    q = np.array(p, F32, copy=True)
    q[:, 0] = sabs(p[:, 0], e)
    return q


# ---------------------------------------------------------------- proportions (R1, R2, R12)
# vertical fractions measured from the crown (0) to the chin (1), as in the research tables
# baby: Loomis Plates 51-52 (face small, eye line below the middle); child between; elder = adult construction
_AGE_KEYS = [  # (years, hairline, brow, eye, nose, mouth, width, face_depth, jaw_scale, neck_r)
    (0.5, 0.40, 0.56, 0.60, 0.755, 0.835, 0.80, 0.86, 0.62, 0.62),
    (6.0, 0.30, 0.49, 0.555, 0.735, 0.84, 0.72, 0.92, 0.78, 0.78),
    (13.0, 0.20, 0.45, 0.52, 0.72, 0.82, 0.66, 0.97, 0.92, 0.90),
    (25.0, 0.143, 0.429, 0.50, 0.714, 0.81, 0.64, 1.00, 1.00, 1.00),
    (80.0, 0.143, 0.429, 0.50, 0.714, 0.81, 0.64, 1.00, 1.00, 0.96),
]


def _age_row(age):
    if knob("hd_age") <= 0:
        age = 25.0
    ks = _AGE_KEYS
    if age <= ks[0][0]:
        return ks[0][1:]
    for (a0, *r0), (a1, *r1) in zip(ks, ks[1:]):
        if age <= a1:
            t = (age - a0) / (a1 - a0)
            return tuple(x0 + (x1 - x0) * t for x0, x1 in zip(r0, r1))
    return ks[-1][1:]


class HeadParams:
    """conformation only (Parke split): sex 0 = female .. 1 = male, age in years. Neutral expression always."""

    def __init__(self, sex=0.5, age=25.0, **kw):
        self.sex = float(sex)
        self.age = float(age)
        self.extra = kw

    @classmethod
    def of(cls, who):
        """who: 'man', 'woman', 'boy', 'girl', 'baby', 'old man', 'old woman' or a HeadParams"""
        if isinstance(who, HeadParams):
            return who
        w = str(who).lower()
        sex = 1.0 if any(t in w.split() for t in ("man", "boy", "male", "he", "father", "grandfather")) else 0.0
        age = 30.0
        if "baby" in w:
            age, sex = 0.8, 0.5
        elif any(t in w for t in ("boy", "girl", "child", "kid")):
            age = 7.0
        elif any(t in w for t in ("teen",)):
            age = 14.0
        elif any(t in w for t in ("old", "elder", "grand")):
            age = 75.0
        return cls(sex=sex, age=age)


def landmarks(P=None):
    """the 21 named landmarks (+ helpers) in head units, as float32 3-vectors. See the module docstring for the frame."""
    P = HeadParams() if P is None else HeadParams.of(P)
    s = P.sex if knob("hd_sex") > 0 else 0.5
    hair_f, brow_f, eye_f, nose_f, mouth_f, wid, dep, jaws, neckr = _age_row(P.age)
    Y = lambda f: 0.5 - f                       # from-crown fraction -> y
    eye_y = Y(eye_f)
    half_w = wid / 2.0 * (0.955 + 0.075 * s)      # skull half width at the temples / cheekbones (Bridgman 0.571..0.62)
    eye_w = (2 * half_w) / 5.0                  # Reilly fifths: eye width = gap = width / 5
    ez = 0.345 * dep                            # eyeball centre depth: set back under the brow
    fz = 0.47 * dep                             # face front plane (stoss)
    L = {}
    L["crown"] = (0.0, 0.5, -0.04)
    L["hairline"] = (0.0, Y(hair_f), 0.36 + 0.08 * (hair_f - 0.143) / 0.26)
    L["stoss"] = (0.0, Y(brow_f), fz)          # glabella: brow line x middle line (Loomis key point)
    for side, sx in (("L", 1.0), ("R", -1.0)):
        L["eye_" + side] = (sx * eye_w, eye_y, ez)
        L["socket_" + side] = (sx * eye_w * 1.02, eye_y + 0.012, ez + 0.055)
        L["brow_" + side] = (sx * eye_w * 1.05, Y(brow_f) + 0.012 - 0.01 * s, fz - 0.05 - 0.01 * (1 - s))
        # cheekbone: 1/3 back from the face front toward the ear, below the eye (Bridgman, R7)
        ear_x = half_w * 0.98
        L["cheekbone_" + side] = (sx * half_w * 0.76, eye_y - 0.075, fz - fz / 3.0 - 0.03)
        # jaw angle: halfway round the ball, under and a little in front of the ear, low (R6)
        jw = half_w * (0.66 + 0.21 * s) * (0.85 + 0.15 * jaws)
        L["jaw_angle_" + side] = (sx * jw, Y(mouth_f + 0.065 - 0.12 * (1 - jaws)), 0.015 * dep)
        # zygion: the widest point of the face, on the zygomatic arch in front of the ear (face width for the fifths)
        L["zygion_" + side] = (sx * half_w * 0.975, eye_y - 0.065, 0.11 * dep)
        L["mouth_" + side] = (sx * eye_w * (0.82 + 0.04 * s) * (0.55 + 0.45 * jaws), Y(mouth_f), 0.415 * dep)
        # ear between brow and nose lines, on the side plane, behind the jaw hinge (R5)
        L["ear_top_" + side] = (sx * ear_x, Y(brow_f) + 0.01, -0.035)
        L["ear_bot_" + side] = (sx * ear_x * 0.97, Y(nose_f), 0.0)
        L["ear_canal_" + side] = (sx * ear_x * 0.93, (Y(brow_f) + Y(nose_f)) / 2 - 0.01, -0.005)
        L["mastoid_" + side] = (sx * half_w * 0.76, Y(nose_f) - 0.02, -0.075)
    L["nose_root"] = (0.0, eye_y + 0.02, fz - 0.025)
    L["nose_tip"] = (0.0, Y(nose_f) + 0.045, 0.56 * dep - 0.01 * (1 - jaws) * 4)
    L["nose_base"] = (0.0, Y(nose_f), (0.485 - 0.06 * (1 - jaws)) * dep)
    L["mouth_c"] = (0.0, Y(mouth_f), (0.485 - 0.12 * (1 - jaws)) * dep)        # the muzzle pushes the mouth forward (Reilly)
    L["chin_front"] = (0.0, Y(mouth_f + 0.62 * (1 - mouth_f)), (0.462 - 0.05 * (1 - jaws) * 3) * dep)
    L["chin"] = (0.0, -0.5, (0.40 - 0.05 * (1 - jaws) * 2) * dep)
    L["occiput"] = (0.0, 0.04, -0.45 * dep)
    L["nape"] = (0.0, Y(nose_f) - 0.08, -0.33 * dep)
    L["hyoid"] = (0.0, -0.53, 0.235 * dep)          # the throat meets the under-jaw half way, not at the ear
    tilt = math.radians(17.0) if knob("hd_tilt") > 0 else 0.0
    nr = (0.215 + 0.065 * s) * neckr * 0.5 / 0.5      # neck radius (front width 0.47 f .. 0.56 m H)
    nlen = 0.50 * neckr ** 1.6                    # a baby has almost no neck
    top = np.array([0.0, -0.36, 0.0], F32)
    ax = np.array([0.0, math.cos(tilt), math.sin(tilt)], F32)   # leans forward going up (R9)
    base = top - ax * nlen
    L["neck_top"] = tuple(top)
    L["neck_base"] = tuple(base)
    L["pit"] = tuple(base + np.array([0.0, 0.0, nr * 0.95], F32) + ax * 0.0)
    L["c7"] = tuple(base + np.array([0.0, 0.09, -nr * 0.92], F32))
    out = {k: np.asarray(v, F32) for k, v in L.items()}
    er = 0.052 if P.age >= 12 else 0.052 * (1.0 + 0.012 * (12 - P.age))   # the eyeball is nearly adult size at birth
    for side in ("L", "R"):
        out["pupil_" + side] = out["eye_" + side] + np.array([0.0, 0.0, er], F32)
    out["_neck_axis"] = ax
    out["_neck_r"] = np.float32(nr)
    out["_eye_w"] = np.float32(eye_w)
    out["_eye_r"] = np.float32(er)
    out["_half_w"] = np.float32(half_w)
    out["_sex"] = np.float32(s)
    out["_jaws"] = np.float32(jaws)
    # baby fat (buccal pads: round full cheeks, soft jaw) and age (surface only: hollows, jowls; Loomis Plate 31)
    out["_fat"] = np.float32(np.clip((10.0 - P.age) / 9.0, 0, 1) if knob("hd_age") > 0 else 0.0)
    out["_old"] = np.float32(np.clip((P.age - 45.0) / 35.0, 0, 1) if knob("hd_age") > 0 else 0.0)
    return out


NAMES21 = ["crown", "hairline", "stoss", "brow_L", "brow_R", "eye_L", "eye_R", "socket_L", "socket_R", "nose_tip",
           "nose_base", "mouth_L", "mouth_R", "chin", "jaw_angle_L", "jaw_angle_R", "cheekbone_L", "cheekbone_R",
           "ear_top_L", "ear_top_R", "ear_bot_L", "ear_bot_R", "mastoid_L", "mastoid_R", "occiput", "nape", "hyoid", "pit"]


# ---------------------------------------------------------------- the sculpt
def pchip(xk, yk, x):
    """monotone cubic Hermite through (xk, yk) (xk increasing), evaluated at x; flat outside"""
    xk = np.asarray(xk, np.float64)
    yk = np.asarray(yk, np.float64)
    h = np.diff(xk)
    dl = np.diff(yk) / h
    m = np.zeros_like(yk)
    for i in range(1, len(yk) - 1):
        if dl[i - 1] * dl[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / dl[i - 1] + w2 / dl[i])
    m[0], m[-1] = dl[0], 0.0           # top knot: flat, so the vault closes without a seam
    xc = np.clip(x, xk[0], xk[-1])
    i = np.clip(np.searchsorted(xk, xc) - 1, 0, len(h) - 1)
    t = (xc - xk[i]) / h[i]
    t2, t3 = t * t, t * t * t
    return ((2 * t3 - 3 * t2 + 1) * yk[i] + (t3 - 2 * t2 + t) * h[i] * m[i] + (-2 * t3 + 3 * t2) * yk[i + 1]
            + (t3 - t2) * h[i] * m[i + 1]).astype(F32)


def contours(L):
    """the three construction contours of the head, as (y knots, values), all placed on landmark heights:
    half-width in the front view, the face-front profile on the midline, the back-of-skull profile (z=0 = ear plane)."""
    s = float(L["_sex"])
    jaws = float(L["_jaws"])
    hw = float(L["_half_w"])
    eye_y = float(L["eye_L"][1])
    brow_y = float(L["stoss"][1])
    nose_y = float(L["nose_base"][1])
    mouth_y = float(L["mouth_c"][1])
    chin = L["chin"]
    cf = L["chin_front"]
    ja = L["jaw_angle_L"]
    dome0 = brow_y + 0.15                         # the vault starts above the brow (Loomis ball above the equator)
    fat = float(L["_fat"])
    # the width contour stays wide under the jaw angle: the JAW LINE (chin -> angle) is cut by the under-jaw plane in
    # skull_sdf, so the face narrows to the chin along that diagonal, not along a horizontal crease
    yw = [-0.5, float(ja[1]), float(L["cheekbone_L"][1]), dome0]
    jw = float(ja[0]) + 0.01
    # no knot between the chin and the jaw angle: a width knot there reads as a horizontal seam across the face
    vw = [jw * (0.74 + 0.10 * s) * (1 - 0.05 * fat), jw + 0.045 * fat, hw * 0.965, hw * 1.03]
    cz = float(cf[2])
    yf = [-0.5, -0.475, float(cf[1]), mouth_y - 0.45 * (mouth_y - float(cf[1])), mouth_y, nose_y, eye_y, brow_y]
    vf = [float(chin[2]), cz - 0.012, cz, cz - (0.018 + 0.004 * s) * (1 - 0.6 * float(L["_fat"])), float(L["mouth_c"][2]) - 0.022,
          float(L["nose_base"][2]) - 0.025, float(L["nose_root"][2]) - 0.02, float(L["stoss"][2])]
    occ = L["occiput"]
    nape = L["nape"]
    yb = [-0.5, float(nape[1]) - 0.08, float(nape[1]), (float(nape[1]) + float(occ[1])) / 2, float(occ[1]), dome0]
    vb = [-0.12, float(nape[2]) * 0.75, float(nape[2]), float(occ[2]) * 0.94, float(occ[2]), float(occ[2]) * 0.985]
    yn = [-0.5, mouth_y, nose_y, eye_y, brow_y, dome0]
    vn = [1.78 + 0.1 * s, 1.84 + 0.1 * s, 2.05, 2.55 + 0.1 * s, 2.5, 2.1]   # monotone below the nose: no groove at the mouth line
    return dict(w=(yw, vw), f=(yf, vf), b=(yb, vb), n=(yn, vn), dome0=dome0, domef=brow_y)


def _loft(p, L, C):
    """lofted head: at each height a section whose half-width and front / back depth come from the contours; above
    dome0 the sections close as a vault (fuller at the back, Loomis). Distance is approximate (used with a safety
    factor by the tracer)."""
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    d0 = C["dome0"]
    yc = np.clip(y, -0.5, 0.5)
    yl = np.minimum(yc, d0)
    w = pchip(*C["w"], yl)
    df = C["domef"]
    zf = pchip(*C["f"], np.minimum(yc, df))
    zb = pchip(*C["b"], yl)
    t = np.clip((yc - d0) / (0.5 - d0), 0.0, 1.0)
    w = w * (1 - t ** 2.0) ** 0.5
    tf = np.clip((yc - df) / (0.5 - df), 0.0, 1.0)
    zf = zf * (1 - tf ** 2.0) ** 0.5          # forehead slopes up and back from the brow (Bridgman)
    zb = zb * (1 - t ** 2.7) ** (1 / 2.7)
    w = np.maximum(w, 1e-3)
    zf = np.maximum(zf, 1e-3)
    zb = np.minimum(zb, -1e-3)
    rz = np.where(z > 0, zf, -zb)
    u = np.abs(x) / w
    v = np.abs(z) / rz
    # section exponent: a narrow round BARREL at the muzzle (Reilly), a broad flat face plane at the eyes with a
    # sharp turn to the side at the brow corner, a slightly boxy vault behind (Loomis side planes)
    nf = pchip(*C["n"], yc)
    n = np.where(z > 0, nf, 2.2)
    r = (u ** n + v ** n) ** (1.0 / n)
    sc = np.minimum(w, rz)
    d = (r - 1.0) * sc
    ey = np.abs(y - yc)
    d = np.where(ey > 0, np.sqrt(np.maximum(d, 0) ** 2 + ey * ey), d)
    return 0.85 * d                        # the section distance is approximate: keep the tracer safe


def section(C, y):
    """(half width, front depth, back depth, exponent) of the loft at height y (scalars)"""
    y = float(np.clip(y, -0.5, 0.5))
    d0, df = C["dome0"], C["domef"]
    w = float(pchip(*C["w"], np.array([min(y, d0)]))[0])
    zf = float(pchip(*C["f"], np.array([min(y, df)]))[0])
    zb = float(pchip(*C["b"], np.array([min(y, d0)]))[0])
    t = max(0.0, (y - d0) / (0.5 - d0))
    tf = max(0.0, (y - df) / (0.5 - df))
    w *= (1 - t ** 2) ** 0.5
    zf *= (1 - tf ** 2) ** 0.5
    zb *= (1 - t ** 2.7) ** (1 / 2.7)
    n = float(pchip(*C["n"], np.array([y]))[0])
    return w, zf, zb, n


def surf_pt(C, x, y, side=False):
    """the point on the loft's front surface at (x, y); side=True: x is ignored and the point is on the side at
    the depth z where the section is widest (z = 0)"""
    w, zf, zb, n = section(C, y)
    if side:
        return np.array([w, y, 0.0], F32)
    u = min(abs(x) / w, 0.999)
    z = zf * (1 - u ** n) ** (1 / n)
    return np.array([x, y, z], F32)


def bump(p, a, b, r, h):
    """smooth raised ridge of height h along the segment a-b, falloff radius r (subtract from d to raise)"""
    a = np.asarray(a, F32)
    b = np.asarray(b, F32)
    ba = b - a
    t = np.clip(((p - a) @ ba) / max(float(ba @ ba), 1e-9), 0, 1)
    e = p - a - t[:, None] * ba
    r2 = np.einsum("ij,ij->i", e, e) / (r * r)
    w = np.clip(1 - r2, 0, 1)
    return h * w * w


def skull_sdf(p, L):
    """cranium + face + jaw as one lofted mass from the construction contours, then the planes: under-jaw cut,
    cheekbones, brow ridge, temples and carved eye sockets. Returns distance (skin)."""
    s = float(L["_sex"])
    q = mirrored(p, 0.004)
    C = contours(L)
    d = _loft(p, L, C)
    # under-jaw plane: chin -> both jaw angles; behind the jaw angle the skull base (R6, ck6, ck12)
    if knob("hd_jaw") > 0:
        ch, ja = L["chin"], L["jaw_angle_L"]
        dz = float(ch[2] - ja[2])
        dy = float(ch[1] - ja[1])
        nrm = np.array([0.0, -dz, dy], F32)
        nrm /= np.linalg.norm(nrm)
        if nrm[1] > 0:
            nrm = -nrm
        g1 = (p - ch) @ nrm                                # >0 below the jaw line
        g2 = (float(ja[1]) - 0.005) - p[:, 1]              # skull base behind the jaw
        g = smin(g1, g2, 0.03)                          # kept = above the jaw line OR above the skull base
        d = smax(d, g, 0.025 - 0.01 * s + 0.025 * float(L["_fat"]))   # a baby's jaw is soft and round
    # the planes are raised or sunk ON the surface (displacement along a curve laid on the loft), so they never
    # stick out as rods: cheekbone, zygomatic arch, brow ridge, temple, the masseter corner, the chin mound
    sp = lambda x, y, side=False: surf_pt(C, x, y, side)
    cb = L["cheekbone_L"]
    br = L["brow_L"]
    st = L["stoss"]
    hw = float(L["_half_w"])
    eye_y = float(L["eye_L"][1])
    if knob("hd_cheek") > 0:
        # cheekbone: widest point of the face below the eye, 1/3 back (R7); it sweeps forward-down toward the nose
        # wing and back along the zygomatic arch to the ear (Bridgman)
        c0 = sp(float(cb[0]), float(cb[1]))
        c1 = sp(float(cb[0]) * 0.62, float(cb[1]) - 0.035)
        c2 = sp(hw * 0.97, float(cb[1]) + 0.01, side=True)
        kf = 1 - 0.8 * float(L["_fat"])
        d = d - kf * (bump(q, c1, c0, 0.08, 0.009) + bump(q, c0, c2, 0.06, 0.002))
        # soft hollow under it (more on men and the old)
    # temple: the side plane turns in behind the brow corner (temporal fossa)
    t0 = sp(hw * 0.95, float(br[1]) + 0.04, side=True)
    d = d + bump(q, t0, t0 + np.array([0.0, 0.06, -0.06], F32), 0.12, 0.004)
    if knob("hd_brow") > 0:
        # brow ridge: the glabella and the bar over each eye to the brow corner where front turns to side (R20)
        g = sp(0.0, float(st[1]))
        b1 = sp(float(br[0]), float(br[1]) + 0.005)
        b2 = sp(float(br[0]) * 1.65, float(br[1]) + 0.0)
        hb = (0.004 + 0.010 * s) * (1 - float(L["_fat"]))     # no brow ridge on a baby
        d = d - bump(q, g, b1, 0.06, hb) - bump(q, b1, b2, 0.05, hb * 0.7)
    if knob("hd_jaw") > 0:
        # chin mound (two lateral lobes in men, Reilly chin oval) and the masseter corner at the jaw angle
        cf = L["chin_front"]
        c0 = sp(0.0, float(cf[1]))
        c1 = sp(0.025 + 0.025 * s, float(cf[1]) - 0.01)
        d = d - bump(q, c0, c1, 0.06, 0.005 + 0.008 * s)
        ja = L["jaw_angle_L"]
    fat, old = float(L["_fat"]), float(L["_old"])
    if fat > 0:
        # buccal fat: a full round cheek in front of the masseter, below the cheekbone
        f0 = sp(float(cb[0]) * 0.80, float(cb[1]) - 0.10)
        d = d - bump(q, f0, f0 + np.array([0.0, -0.06, -0.03], F32), 0.16, 0.03 * fat)
        # the fat under a baby's chin: a soft roll filling the under-jaw into the neck
        ch = L["chin"]
        u0 = np.array([0.0, float(ch[1]) + 0.01, float(ch[2]) - 0.09], F32)
        d = d - bump(q, u0, u0 + np.array([0.12, 0.03, -0.08], F32), 0.11, 0.035 * fat)
    if old > 0:
        # age: cheekbone and jaw corner more evident, temple and under-cheek hollows deeper, flesh sags at the jaw
        h0 = sp(float(cb[0]) * 0.80, float(cb[1]) - 0.11)
        d = d + bump(q, h0, h0 + np.array([0.0, -0.06, 0.0], F32), 0.07, 0.008 * old)
        d = d + bump(q, t0, t0 + np.array([0.0, 0.05, -0.04], F32), 0.07, 0.007 * old)
        ja = L["jaw_angle_L"]
        jl = sp(float(ja[0]) * 0.72, float(ja[1]) + 0.01)
        d = d - bump(q, jl, jl + np.array([0.0, -0.035, -0.02], F32), 0.055, 0.010 * old)
    # eye sockets carved with smooth-max (brow and cheek rims form as the carve's rim)
    if knob("hd_sock") > 0:
        so = L["socket_L"]
        ew = float(L["_eye_w"])
        sock = ellipsoid(q, so, np.array([ew * 0.62, ew * 0.44, 0.05], F32))
        d = smax(d, -(sock + 0.012 * float(L["_fat"])), 0.045)      # shallower sockets on a baby
    return d


def neck_sdf(p, L):
    s = float(L["_sex"])
    q = mirrored(p, 0.004)
    top, base, ax, nr = L["neck_top"], L["neck_base"], L["_neck_axis"], float(L["_neck_r"])
    # the column (spine + back muscles), a little wider at the top from the side (Proko), set back: the throat
    # sits in front of the spine and makes up about half the neck's width (Proko)
    back = np.array([0.0, 0.0, -0.035], F32)
    col = round_cone(p, base - ax * 0.05 + back, top + ax * 0.05 + back, nr * 0.92, nr * 0.94)
    d = col
    pit = L["pit"]
    ew = float(L["_eye_w"])
    # throat (larynx + trachea): a narrower tube in front, from under the jaw to the pit
    hy = L["hyoid"]
    thr = round_cone(p, np.array([0, hy[1] - 0.05, hy[2] - 0.085], F32), pit + np.array([0, 0.03, -0.05], F32), 0.26 * nr, 0.26 * nr)
    d = smin(d, thr, 0.09)
    if knob("hd_scm") > 0 and float(L["_fat"]) < 0.6:
        # sternomastoid V: mastoid (behind the ear) to the pit, two muscles not meeting (gap ~ one eye width, Proko)
        scm = round_cone(q, L["mastoid_L"] + np.array([-0.01, -0.01, 0.01], F32),
                         pit + np.array([ew * 0.42, 0.02, -0.025], F32), 0.040 + 0.012 * s, 0.026 + 0.006 * s)
        d = smin(d, scm, 0.07)
    if knob("hd_trap") > 0 and float(L["_fat"]) < 0.6:
        # trapezius: braces the back of the head, slopes out and down to the shoulders (the body lane continues it)
        c7 = L["c7"]
        tr = round_cone(q, np.array([0.035, L["nape"][1] - 0.01, L["nape"][2] + 0.03], F32),
                        np.array([nr * 0.95, c7[1] - 0.02, c7[2] + 0.09], F32), 0.045, 0.05 + 0.015 * s)
        d = smin(d, tr, 0.09)
    # larynx: a wedge, sharper in men (90 vs 120 deg, Proko)
    if knob("hd_larynx") > 0:
        lar = ellipsoid(p, np.array([0, hy[1] - 0.085, hy[2] - 0.035 + 0.012 * s], F32),
                        np.array([0.03 + 0.005 * s, 0.035 + 0.015 * s, 0.03], F32))
        d = smin(d, lar, 0.06 - 0.03 * s)
    # cut the column below by a plane lower in front than at the back (R9)
    c7 = L["c7"]
    n = np.array([0.0, (pit - c7)[2], -(pit - c7)[1]], F32)
    n = n / np.linalg.norm(n)
    if n[1] > 0:
        n = -n
    cut = (p - pit) @ n           # positive below the plane
    d = smax(d, cut, 0.02)
    return d


def proxy_features(p, L):
    """placeholder eye / nose / mouth / ear masses so the head sheet reads; the features lane replaces them.
    Returns (eye, skin, lips) distances for the proxies only."""
    q = mirrored(p, 0.002)
    er = float(L["_eye_r"])
    ec = L["eye_L"]
    eye = sphere(q, ec, er)
    lid = sphere(q, ec, er * 1.10)
    lid = smax(lid, -(np.abs(q[:, 1] - ec[1] + 0.006) - er * 0.36 + 0.0 * q[:, 2]), 0.004)   # the fissure
    lid = smax(lid, -(q[:, 2] - ec[2] + er * 0.2), 0.01) if False else lid
    nt, nb, nr_ = L["nose_tip"], L["nose_base"], L["nose_root"]
    bridge = round_cone(p, nr_ + np.array([0, -0.01, -0.03], F32), nt + np.array([0, 0.01, -0.02], F32), 0.02, 0.026)
    ball = sphere(p, nt + np.array([0, -0.006, -0.022], F32), 0.03)
    wing = ellipsoid(q, np.array([0.032, nb[1] + 0.024, nb[2] - 0.0], F32), np.array([0.024, 0.022, 0.03], F32))
    nose = smin(smin(bridge, ball, 0.03), wing, 0.025)
    mc, ml = L["mouth_c"], L["mouth_L"]
    lipU = round_cone(q, np.array([0.0, mc[1] + 0.01, mc[2] - 0.012], F32), ml + np.array([0, 0.003, -0.012], F32), 0.016, 0.005)
    lipD = round_cone(q, np.array([0.0, mc[1] - 0.016, mc[2] - 0.018], F32), ml + np.array([-0.01, -0.002, -0.014], F32), 0.018, 0.005)
    lips = smin(lipU, lipD, 0.004)
    et, eb = L["ear_top_L"], L["ear_bot_L"]
    ec2 = (et + eb) / 2
    ear = ellipsoid(q - ec2 + np.array([0, 0, 0], F32), np.array([0.0, 0.0, -0.01], F32), np.array([0.018, float(et[1] - eb[1]) / 2, 0.06], F32))
    skin = smin(smin(nose, ear, 0.0), lid, 0.0)
    return eye, skin, lips


def head_sdf(p, P=None, L=None, features=None, neck=True, proxies=True):
    """p (N,3) float32 in head units -> (dist, mat). features: optional dict name -> fn(p, L) -> (dist, mat) from the
    features lane (eye, nose, mouth, ear); a name present there replaces the proxy."""
    if L is None:
        L = landmarks(P)
    p = np.asarray(p, F32)
    d = skull_sdf(p, L)
    if neck:
        d = smin(d, neck_sdf(p, L), 0.09)            # a soft submandibular fill (no light leak under the jaw)
    mat = np.full(len(p), SKIN, np.int16)
    if proxies:
        eye, skin, lips = proxy_features(p, L)
        d = smin(d, skin, 0.012)
        lm = lips < d
        d = smin(d, lips, 0.008)
        mat[lm] = LIP
        em = eye < d
        d = np.minimum(d, eye)
        mat[em] = SCLERA
    if features:
        for name, fn in features.items():
            fd, fm = fn(p, L)
            m = fd < d
            d = np.minimum(d, fd)
            mat[m] = np.asarray(fm)[m] if np.ndim(fm) else fm
    return d.astype(F32), mat


def bounds(L=None, neck=True):
    """axis-aligned bound (lo, hi) of the sculpt, for bounded evaluation"""
    lo = np.array([-0.48, -1.06 if neck else -0.56, -0.60], F32)
    hi = np.array([0.48, 0.56, 0.66], F32)
    return lo, hi


def interface():
    """what the features / body lanes read"""
    return dict(frame="H=1 crown->chin; y up (crown +0.5, chin -0.5, adult eye line 0); z face-forward, 0 = ear-canal "
                      "plane; x = subject's left (+x = viewer right in front view)",
                landmarks=NAMES21, materials=MAT)


def neck_frame(L=None, H=1.0):
    """the NECK attachment frame agreed with the body lane: o = pit, R columns = [x left | neck axis | forward]"""
    if L is None:
        L = landmarks()
    ax = np.asarray(L["_neck_axis"], F32)
    x = np.array([1.0, 0.0, 0.0], F32)
    z = np.cross(x, ax)
    R = np.stack([x, ax, z], 1).astype(F32)
    nr = float(L["_neck_r"])
    out = dict(o=L["pit"], R=R, H=H, pit=L["pit"], nape=L["c7"], neck_rx=nr * 0.96, neck_rz=nr)
    for k in ("mastoid_L", "mastoid_R", "jaw_angle_L", "jaw_angle_R", "occiput", "neck_top", "neck_base", "c7", "hyoid"):
        out[k] = L[k]
    return out


class Head(Part):
    """the head (+ neck) as a Part for depict's renderer and the study sheet. who: 'woman', 'man', 'girl', 'boy',
    'baby', 'old woman', 'old man' or HeadParams; features: dict name -> fn(p, L) -> (d, mat) from the features lane;
    hair: a hair.Hair style name or None."""
    name = "head"

    def __init__(self, who="woman", features=None, neck=True, proxies=True, hair=None, sex=None, age=None,
                 hair_colour="brown"):
        P = HeadParams.of(who)
        if sex is not None:
            P.sex = float(sex)
        if age is not None:
            P.age = float(age)
        self.P = P
        self.L = landmarks(P)
        self.features, self.neck, self.proxies = features, neck, proxies
        self.hair = None
        if hair:
            from pydraw.anatomy import hair as _hair
            self.hair = _hair.Hair(self.L, hair, P, hair_colour)
        self._lm = {k: v for k, v in self.L.items() if not k.startswith("_")}
        if self.hair is not None:
            self._lm.update(self.hair.landmarks())
        self._lines = proxy_lines(self.L) if proxies and not features else {}

    def eval(self, p, want_mat=False):
        p = np.asarray(p, F32)
        d, m = head_sdf(p, L=self.L, features=self.features, neck=self.neck, proxies=self.proxies)
        if self.hair is not None:
            dh = self.hair.sdf(p)
            hm = dh < d
            d = np.minimum(d, dh)
            m = np.where(hm, np.int16(HAIR), m)
        return (d, m) if want_mat else d

    def bounds(self):
        lo, hi = bounds(self.L, self.neck)
        if self.hair is not None:
            hlo, hhi = self.hair.bounds()
            lo, hi = np.minimum(lo, hlo), np.maximum(hi, hhi)
        return lo, hi

    def albedo(self, P, N, mat):
        out = np.full((len(P), 3), np.nan, F32)
        if self.proxies:
            er = float(self.L["_eye_r"])
            for side in ("L", "R"):
                c = self.L["eye_" + side]
                s = mat == SCLERA
                q = P - c
                s &= np.einsum("ij,ij->i", q, q) < (er * 1.2) ** 2
                if s.any():
                    qq = q[s] / er
                    a = np.degrees(np.arccos(np.clip(qq[:, 2], -1, 1)))
                    out[s] = np.where((a < 12)[:, None], (.07, .05, .05),
                                      np.where((a < 27)[:, None], (.33, .24, .16), (.80, .76, .72)))
        if self.hair is not None:
            h = mat == HAIR
            if h.any():
                out[h] = self.hair.albedo(P[h], N[h])
        return out

    def face_frame(self):
        return dict(origin=np.zeros(3), x=np.array([1.0, 0, 0]), y=np.array([0, 1.0, 0]), z=np.array([0, 0, 1.0]), scale=1.0)


def proxy_lines(L):
    """drawn lines for the PROXY features only (the features lane supplies the real ones)"""
    out = {}
    er = float(L["_eye_r"])
    for sx, s in ((1, "L"), (-1, "R")):
        c = L["eye_" + s]
        ang = np.linspace(-1.15, 1.15, 9)
        up = np.stack([c[0] + np.sin(ang) * er * 1.05, c[1] + 0.006 + np.cos(ang) * er * 0.40,
                       c[2] + np.cos(ang) * er * 1.04], -1)
        out["lid_upper_" + s.lower()] = Line(up, "lid", 1.6, redraw=True)
        b = L["brow_" + s]
        out["brow_" + s.lower()] = Line(bezier_pts((sx * 0.06, b[1] - 0.005, b[2] + 0.03), (b[0], b[1] + 0.02, b[2] + 0.02),
                                                   (sx * 0.21, b[1] - 0.005, b[2] - 0.06), 8), "brow", 1.4, True)
        nb = L["nose_base"]
        out["nostril_" + s.lower()] = Line(bezier_pts((sx * 0.012, nb[1] + 0.006, nb[2] + 0.02), (sx * 0.03, nb[1] + 0.0, nb[2] + 0.015),
                                                      (sx * 0.045, nb[1] + 0.015, nb[2] - 0.005), 5), "nostril", 1.0, True)
    mc = L["mouth_c"]
    out["lip_line"] = Line(bezier_pts(L["mouth_R"] + np.array([0, 0, 0.0]), (0, mc[1] - 0.004, mc[2] + 0.002),
                                      L["mouth_L"], 12), "lip", 2.0, True)
    return out
