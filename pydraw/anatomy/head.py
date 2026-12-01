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


# ---------------------------------------------------------------- SDF helpers (local until anatomy.core lands)
def _len(v):
    return np.sqrt(np.einsum("ij,ij->i", v, v))


def smin(a, b, k):
    """quadratic polynomial smooth union, k = blend thickness in head units"""
    if k <= 0:
        return np.minimum(a, b)
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b + (a - b) * h - k * h * (1.0 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def ellipsoid(p, c, r):
    q = (p - c) / r
    k0 = _len(q)
    k1 = _len(q / r)
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-6)


def sphere(p, c, r):
    return _len(p - c) - r


def round_cone(p, a, b, r1, r2):
    """tapered stick from a (radius r1) to b (radius r2); exact (iq's round cone, own implementation)"""
    a = np.asarray(a, F32)
    b = np.asarray(b, F32)
    ba = b - a
    l2 = float(ba @ ba)
    rr = r1 - r2
    a2 = l2 - rr * rr
    il2 = 1.0 / l2
    pa = p - a
    y = pa @ ba
    z = y - l2
    w = pa * l2 - y[:, None] * ba
    x2 = np.einsum("ij,ij->i", w, w)
    y2 = y * y * l2
    z2 = z * z * l2
    k = math.copysign(1.0, rr) * rr * rr * x2
    return np.where(np.sign(z) * a2 * z2 > k, np.sqrt(x2 + z2) * il2 - r2,
                    np.where(np.sign(y) * a2 * y2 < k, np.sqrt(x2 + y2) * il2 - r1,
                             (np.sqrt(np.maximum(x2 * a2 * il2, 0)) + y * rr) * il2 - r1))


def sabs(x, e=0.01):
    """soft |x| so mirrored parts meet the midline without a seam"""
    return np.sqrt(x * x + e * e) - e


def mirrored(p, e=0.01):
    q = p.copy()
    q[:, 0] = sabs(p[:, 0], e)
    return q


def lerp(a, b, t):
    return np.asarray(a, F32) * (1 - t) + np.asarray(b, F32) * t


# ---------------------------------------------------------------- materials
MAT = dict(skin=1, lip=2, sclera=3, iris=4, hair=5, brow=6, nail=7, cloth=8, eye=3)


# ---------------------------------------------------------------- proportions (R1, R2, R12)
# vertical fractions measured from the crown (0) to the chin (1), as in the research tables
# baby: Loomis Plates 51-52 (face small, eye line below the middle); child between; elder = adult construction
_AGE_KEYS = [  # (years, hairline, brow, eye, nose, mouth, width, face_depth, jaw_scale, neck_r)
    (0.5, 0.40, 0.56, 0.60, 0.76, 0.86, 0.80, 0.86, 0.62, 0.62),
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
    half_w = wid / 2.0 * (0.98 + 0.04 * s)      # skull half width at the temples / cheekbones (Bridgman 0.571..0.62)
    eye_w = (2 * half_w) / 5.0                  # Reilly fifths: eye width = gap = width / 5
    ez = 0.36 * dep                             # eyeball centre depth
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
        L["cheekbone_" + side] = (sx * half_w * 0.88, eye_y - 0.075, fz - (fz - 0.0) / 3.0 - 0.03)
        # jaw angle: halfway round the ball, under and a little in front of the ear, low (R6)
        jw = half_w * (0.70 + 0.10 * s) * (0.85 + 0.15 * jaws)
        L["jaw_angle_" + side] = (sx * jw, Y(0.80 + 0.03 * (1 - jaws)), 0.035 * dep)
        L["mouth_" + side] = (sx * eye_w * (0.82 + 0.04 * s) * (0.8 + 0.2 * jaws), Y(mouth_f), 0.40 * dep)
        # ear between brow and nose lines, on the side plane, behind the jaw hinge (R5)
        L["ear_top_" + side] = (sx * ear_x, Y(brow_f) + 0.01, -0.035)
        L["ear_bot_" + side] = (sx * ear_x * 0.97, Y(nose_f), 0.0)
        L["ear_canal_" + side] = (sx * ear_x * 0.93, (Y(brow_f) + Y(nose_f)) / 2 - 0.01, -0.005)
        L["mastoid_" + side] = (sx * half_w * 0.76, Y(nose_f) - 0.02, -0.075)
    L["nose_root"] = (0.0, eye_y + 0.02, fz - 0.025)
    L["nose_tip"] = (0.0, Y(nose_f) + 0.045, 0.56 * dep - 0.01 * (1 - jaws) * 4)
    L["nose_base"] = (0.0, Y(nose_f), 0.475 * dep)
    L["mouth_c"] = (0.0, Y(mouth_f), 0.465 * dep)
    L["chin_front"] = (0.0, Y(0.93), (0.445 - 0.05 * (1 - jaws) * 3) * dep)
    L["chin"] = (0.0, -0.5, (0.39 - 0.05 * (1 - jaws) * 2) * dep)
    L["occiput"] = (0.0, 0.04, -0.45 * dep)
    L["nape"] = (0.0, Y(nose_f) - 0.08, -0.29 * dep)
    L["hyoid"] = (0.0, -0.53, 0.20 * dep)
    tilt = math.radians(17.0) if knob("hd_tilt") > 0 else 0.0
    nr = (0.235 + 0.045 * s) * neckr * 0.5 / 0.5      # neck radius (front width 0.47 f .. 0.56 m H)
    nlen = 0.56 * (0.75 + 0.25 * neckr)
    top = np.array([0.0, -0.36, 0.0], F32)
    ax = np.array([0.0, math.cos(tilt), math.sin(tilt)], F32)   # leans forward going up (R9)
    base = top - ax * nlen
    L["neck_top"] = tuple(top)
    L["neck_base"] = tuple(base)
    L["pit"] = tuple(base + np.array([0.0, 0.0, nr * 0.95], F32) + ax * 0.0)
    L["c7"] = tuple(base + np.array([0.0, 0.09, -nr * 0.92], F32))
    out = {k: np.asarray(v, F32) for k, v in L.items()}
    out["_neck_axis"] = ax
    out["_neck_r"] = np.float32(nr)
    out["_eye_w"] = np.float32(eye_w)
    out["_eye_r"] = np.float32(0.052 * (1.0 if P.age > 12 else 0.052 / 0.052 * (0.95 + 0.0)))
    out["_half_w"] = np.float32(half_w)
    out["_sex"] = np.float32(s)
    out["_jaws"] = np.float32(jaws)
    return out


NAMES21 = ["crown", "hairline", "stoss", "brow_L", "brow_R", "eye_L", "eye_R", "socket_L", "socket_R", "nose_tip",
           "nose_base", "mouth_L", "mouth_R", "chin", "jaw_angle_L", "jaw_angle_R", "cheekbone_L", "cheekbone_R",
           "ear_top_L", "ear_top_R", "ear_bot_L", "ear_bot_R", "mastoid_L", "mastoid_R", "occiput", "nape", "hyoid", "pit"]


# ---------------------------------------------------------------- the sculpt
def skull_sdf(p, L):
    """cranium + face mass + jaw + cheekbones + brow, sockets carved. Returns distance (skin)."""
    s = float(L["_sex"])
    hw = float(L["_half_w"])
    jaws = float(L["_jaws"])
    q = mirrored(p, 0.004)
    crown, occ, stoss = L["crown"], L["occiput"], L["stoss"]
    # cranium: a ball fuller at the back, flattened at the sides (R8, R13)
    cy = 0.5 - 0.40
    cz = (stoss[2] - 0.03 + occ[2]) / 2.0
    rz = (stoss[2] - 0.03 - occ[2]) / 2.0
    cr = ellipsoid(p, np.array([0, cy, cz], F32), np.array([hw * 1.04, 0.40, rz], F32))
    if knob("hd_side") > 0:
        cr = smax(cr, np.abs(p[:, 0]) - hw * 0.985, 0.05)            # Loomis side slices
    # forehead slopes back: a front plate from the stoss up to the hairline
    fore = ellipsoid(p, np.array([0, stoss[1] + 0.12, stoss[2] - 0.17], F32), np.array([hw * 0.80, 0.25, 0.17], F32))
    d = smin(cr, fore, 0.06)
    # face mass under the brow: mid-face block (maxilla), narrower than the skull
    eye_y = float(L["eye_L"][1])
    nb = L["nose_base"]
    mid = ellipsoid(p, np.array([0, (eye_y + nb[1]) / 2 - 0.02, nb[2] - 0.17], F32),
                    np.array([hw * 0.74, 0.20, 0.17], F32))
    d = smin(d, mid, 0.06)
    # dental arch / muzzle: a barrel round the mouth (Reilly muzzle oval)
    mc = L["mouth_c"]
    muz = ellipsoid(p, np.array([0, mc[1] + 0.01, mc[2] - 0.12], F32), np.array([float(L["mouth_L"][0]) * 1.25, 0.12, 0.13], F32))
    d = smin(d, muz, 0.05)
    # jaw: tapered sticks from each jaw angle to the chin, plus the ramus up to the ear (R6); chin box
    ja = L["jaw_angle_L"]
    chin, chinf = L["chin"], L["chin_front"]
    cb = L["cheekbone_L"]
    rj = 0.045 + 0.02 * s
    rc = (0.045 + 0.03 * s) * (0.7 + 0.3 * jaws)
    chin_side = np.array([0.035 + 0.04 * s, chin[1] + 0.035, chin[2] + 0.01], F32)
    if knob("hd_jaw") > 0:
        body = round_cone(q, ja, chin_side, rj, rc)
        ramus = round_cone(q, ja, np.array([ja[0] * 1.0, L["ear_canal_L"][1] - 0.02, 0.06], F32), rj, rj * 0.8)
        jaw = smin(body, ramus, 0.03)
    else:
        jaw = ellipsoid(q, np.array([0, ja[1], 0.18], F32), np.array([ja[0], 0.2, 0.28], F32))
    chinb = ellipsoid(q, np.array([chin_side[0] * 0.4, (chin[1] + chinf[1]) / 2 + 0.01, chinf[2] - 0.055], F32),
                      np.array([0.06 + 0.03 * s, 0.06, 0.055], F32))
    jaw = smin(jaw, chinb, 0.035)
    # fill between jaw and face: cheek flesh hull from cheekbone down to jaw (masseter plane)
    fill = round_cone(q, np.array([cb[0] * 0.80, cb[1] - 0.02, cb[2] - 0.06], F32),
                      np.array([ja[0] * 0.82, ja[1] + 0.06, ja[2] + 0.10], F32), 0.075, 0.07 + 0.01 * s)
    fill2 = round_cone(q, np.array([cb[0] * 0.55, cb[1] - 0.05, cb[2] + 0.02], F32),
                       np.array([chin_side[0] + 0.03, chin[1] + 0.08, chin[2] - 0.0], F32), 0.08, 0.05)
    jaw = smin(jaw, smin(fill, fill2, 0.05), 0.05)
    d = smin(d, jaw, 0.05 - 0.015 * s)
    # cheekbone wedge: forward-down from the temple (R7)
    if knob("hd_cheek") > 0:
        ck = ellipsoid(q, cb, np.array([0.075, 0.042, 0.07], F32))
        ck2 = round_cone(q, cb + np.array([0.0, 0.0, -0.08], F32), cb + np.array([-0.06, -0.02, 0.06], F32), 0.035, 0.03)
        d = smin(d, smin(ck, ck2, 0.03), 0.04 - 0.01 * s)
    # brow ridge: from the stoss out to the brow corner where the front turns to the side (R20)
    br = L["brow_L"]
    if knob("hd_brow") > 0:
        ridge = round_cone(q, np.array([0.02, stoss[1] - 0.005, stoss[2] - 0.03], F32),
                           np.array([br[0] * 1.45, br[1] - 0.005, br[2] - 0.09], F32), 0.035 + 0.01 * s, 0.025)
        d = smin(d, ridge, 0.035)
    # eye sockets carved with smooth-max (the brow and cheek rims form as the carve's rim)
    if knob("hd_sock") > 0:
        so = L["socket_L"]
        ew = float(L["_eye_w"])
        sock = ellipsoid(q, so, np.array([ew * 0.62, ew * 0.42, 0.075], F32))
        d = smax(d, -sock, 0.035)
    return d


def neck_sdf(p, L):
    s = float(L["_sex"])
    q = mirrored(p, 0.004)
    top, base, ax, nr = L["neck_top"], L["neck_base"], L["_neck_axis"], float(L["_neck_r"])
    # the column: a little wider at the top from the side (Proko); throat in front of the spine
    col = round_cone(p, base - ax * 0.05, top + ax * 0.05, nr, nr * 0.98)
    col = smax(col, np.abs(p[:, 0]) - nr * 0.96, 0.05)       # neck is a bit flatter side to side at the back
    d = col
    if knob("hd_scm") > 0:
        # sternomastoid V: mastoid (behind the ear) to the pit, two muscles not meeting (gap ~ one eye width)
        ew = float(L["_eye_w"])
        pit = L["pit"]
        scm = round_cone(q, L["mastoid_L"] + np.array([-0.02, -0.02, 0.02], F32),
                         pit + np.array([ew * 0.45, 0.025, -0.02], F32), 0.035 + 0.01 * s, 0.025)
        d = smin(d, scm, 0.04)
    if knob("hd_trap") > 0:
        # trapezius: braces the back of the head, slopes out and down to the shoulders
        c7 = L["c7"]
        tr = round_cone(q, np.array([0.03, L["nape"][1] + 0.02, L["nape"][2] + 0.02], F32),
                        np.array([nr * 2.1, c7[1] - 0.10, c7[2] + 0.12], F32), 0.06, 0.07 + 0.02 * s)
        d = smin(d, tr, 0.06)
    # larynx: a wedge, sharper in men (90 vs 120 deg, Proko)
    hy = L["hyoid"]
    lar = ellipsoid(p, np.array([0, hy[1] - 0.10, hy[2] - 0.035 + 0.012 * s], F32), np.array([0.045, 0.05 + 0.02 * s, 0.04], F32))
    d = smin(d, lar, 0.04 - 0.02 * s)
    # cut the column below by a plane lower in front than at the back (R9)
    pit, c7 = L["pit"], L["c7"]
    n = np.array([0.0, (pit - c7)[2], -(pit - c7)[1]], F32)
    n = n / np.linalg.norm(n)
    if n[1] > 0:
        n = -n
    cut = (p - pit) @ n           # positive below the plane
    d = smax(d, cut, 0.02)
    return d


def proxy_features(p, L):
    """placeholder eye / nose / mouth / ear masses so the head sheet reads; the features lane replaces them.
    Returns (dist, mat) for the proxies only."""
    q = mirrored(p, 0.002)
    eye = sphere(q, L["eye_L"], float(L["_eye_r"]))
    nt, nb, nr_ = L["nose_tip"], L["nose_base"], L["nose_root"]
    nose = round_cone(p, nr_ + np.array([0, -0.02, 0], F32), nt, 0.022, 0.03)
    wing = sphere(q, np.array([0.035, nb[1] + 0.018, nb[2] + 0.02], F32), 0.026)
    nose = smin(nose, wing, 0.03)
    mc, ml = L["mouth_c"], L["mouth_L"]
    lipU = round_cone(q, np.array([0.0, mc[1] + 0.012, mc[2] + 0.002], F32), ml + np.array([0, 0.004, 0.0], F32), 0.017, 0.006)
    lipD = round_cone(q, np.array([0.0, mc[1] - 0.016, mc[2] - 0.006], F32), ml + np.array([-0.01, -0.002, 0.0], F32), 0.019, 0.006)
    lips = smin(lipU, lipD, 0.004)
    et, eb = L["ear_top_L"], L["ear_bot_L"]
    ear = round_cone(q, et + np.array([0.0, -0.03, -0.02], F32), eb + np.array([0.0, 0.02, 0.0], F32), 0.035, 0.025)
    ear = smax(ear, -(q[:, 0] - float(et[0]) + 0.012), 0.01)
    skin = smin(nose, ear, 0.0)
    return eye, skin, lips


def head_sdf(p, P=None, L=None, features=None, neck=True, proxies=True):
    """p (N,3) float32 in head units -> (dist, mat). features: optional dict name -> fn(p, L) -> (dist, mat) from the
    features lane (eye, nose, mouth, ear); a name present there replaces the proxy."""
    if L is None:
        L = landmarks(P)
    p = np.asarray(p, F32)
    d = skull_sdf(p, L)
    if neck:
        d = smin(d, neck_sdf(p, L), 0.06)
    mat = np.full(len(p), MAT["skin"], np.uint8)
    if proxies:
        eye, skin, lips = proxy_features(p, L)
        d = smin(d, skin, 0.015)
        lm = lips < d
        d = smin(d, lips, 0.008)
        mat[lm] = MAT["lip"]
        em = eye < d
        d = np.minimum(d, eye)
        mat[em] = MAT["sclera"]
    if features:
        for name, fn in features.items():
            fd, fm = fn(p, L)
            m = fd < d
            d = np.minimum(d, fd)
            mat[m] = np.asarray(fm)[m] if np.ndim(fm) else fm
    return d.astype(F32), mat


def bounds(L=None, neck=True):
    """axis-aligned bound (lo, hi) of the sculpt, for bounded evaluation"""
    lo = np.array([-0.48, -1.25 if neck else -0.56, -0.62], F32)
    hi = np.array([0.48, 0.56, 0.66], F32)
    return lo, hi


def interface():
    """what the features / body lanes read"""
    return dict(frame="H=1 crown->chin; y up (crown +0.5, chin -0.5, adult eye line 0); z face-forward, 0 = ear-canal "
                      "plane; x = subject's left (+x = viewer right in front view)",
                landmarks=NAMES21, materials=MAT)
