"""critic9 (wave 17, the atelier): the MEASURABLE items of bench/units/<part>_checklist.md.

Each test is skipped until its part module exists (pydraw/anatomy/<part>.py). Once a module exists, a missing landmark or
parameter is a FAILURE that names it: the names below were agreed on the board in round 0 (head 08:43, features 08:40,
hands 08:40/08:42, body 08:41). Aliases cover the spellings lanes proposed; tell critic9 before renaming.

Protocol assumed (see bench/units/UNITS.md):
  * builder(**params) -> Part (or a dict); Part.landmarks {name: (3,)}, Part.params {name: float}, Part.sdf(p (N,3)) -> d or (d, mat)
  * the head lane: head.landmarks(head.HeadParams(...)) -> dict (+ '_eye_w' etc.), head.head_sdf(p, L=...) -> (d, mat)
Item ids in the test names are the checklist ids (M = eye, N = nose, L = mouth, E = ear, H = head, K = hand, F = foot,
B = torso/limbs, A = person, D = depict). CPU only, tiny probes: the whole file runs in seconds.
"""
import importlib
import math

import numpy as np
import pytest


# ----------------------------------------------------------------------------------------------- helpers
def _mod(name):
    try:
        return importlib.import_module(f"pydraw.anatomy.{name}")
    except ModuleNotFoundError as e:
        if f"pydraw.anatomy.{name}" in str(e) or "pydraw.anatomy" in str(e):
            pytest.skip(f"pydraw/anatomy/{name}.py not there yet")
        raise


def _builder(m, names):
    for n in names:
        f = getattr(m, n, None)
        if callable(f):
            return f
    pytest.fail(f"{m.__name__}: no builder among {names} (UNITS.md protocol)")


def _call(f, **kw):
    """Call a builder with the keyword args it accepts (lanes differ in optional args)."""
    import inspect
    try:
        sig = inspect.signature(f)
        if not any(p.kind == p.VAR_KEYWORD for p in sig.parameters.values()):
            kw = {k: v for k, v in kw.items() if k in sig.parameters}
    except (TypeError, ValueError):
        pass
    return f(**kw)


def _lm(part):
    if isinstance(part, dict):
        return part.get("landmarks", part)
    L = getattr(part, "landmarks", None)
    if callable(L):
        L = L()
    if L is None:
        pytest.fail(f"{type(part).__name__} has no .landmarks")
    return L


def _params(part):
    P = part.get("params", {}) if isinstance(part, dict) else getattr(part, "params", None)
    if callable(P):
        P = P()
    if P is None:
        pytest.fail(f"{type(part).__name__} has no .params")
    return P


def _get(D, *names, what="landmark"):
    for n in names:
        if n in D and D[n] is not None:
            v = D[n]
            return np.asarray(v, np.float64) if what == "landmark" else float(v)
    pytest.fail(f"missing {what} {names[0]!r} (aliases tried: {names[1:]})")


def _sdf_fn(part):
    if isinstance(part, dict):
        f = part.get("sdf") or part.get("eval")
    else:   # depict core.Part: eval(p, want_mat=False) -> d
        f = getattr(part, "eval", None) or getattr(part, "sdf", None)
    if f is None:
        pytest.fail("part has no .eval / .sdf")

    def d(p):
        r = f(np.asarray(p, np.float32).reshape(-1, 3))
        if isinstance(r, tuple):
            r = r[0]
        return np.asarray(r, np.float64).reshape(-1)
    return d


def _extent(d, o, u, maxd, steps=200):
    """Distance from inside point o along unit u to the surface (sdf = 0), by sampling + bisection."""
    o = np.asarray(o, np.float64); u = np.asarray(u, np.float64); u = u / np.linalg.norm(u)
    t = np.linspace(0, maxd, steps)
    v = d(o[None] + t[:, None] * u[None])
    if v[0] >= 0:
        return None
    k = np.argmax(v >= 0)
    if v[k] < 0:
        return maxd
    a, b = t[k - 1], t[k]
    for _ in range(30):
        c = 0.5 * (a + b)
        if d((o + c * u)[None])[0] < 0:
            a = c
        else:
            b = c
    return 0.5 * (a + b)


def _ang(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float)
    c = np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))
    return math.degrees(math.acos(max(-1.0, min(1.0, c))))


# ----------------------------------------------------------------------------------------------- depict core
def test_D_core_smin_smax():
    core = _mod("core")
    smin = getattr(core, "smin", None) or getattr(core, "smooth_min", None)
    smax = getattr(core, "smax", None) or getattr(core, "smooth_max", None)
    assert smin is not None and smax is not None, "core.py must offer smin and smax"
    a = np.linspace(-1, 1, 101).astype(np.float32); b = a[::-1].copy()
    k = 0.2
    s = np.asarray(smin(a, b, k)); x = np.asarray(smax(a, b, k))
    assert np.all(s <= np.minimum(a, b) + 1e-5), "smin must never exceed min"
    assert np.all(x >= np.maximum(a, b) - 1e-5), "smax must never go below max"
    far = np.abs(a - b) > k
    assert np.allclose(s[far], np.minimum(a, b)[far], atol=1e-5), "smin = min outside the blend band"


# ----------------------------------------------------------------------------------------------- eye (features)
EYE_B = ["build", "build_eye", "eye"]


def _eye():
    m = _mod("eye"); part = _call(_builder(m, EYE_B))
    L = _lm(part); P = _params(part)
    W = _get(P, "W", "w", what="param")
    return part, L, P, W


def _eye_pts(L):
    I = _get(L, "inner_canthus", "canthus_in", "inner")
    O = _get(L, "outer_canthus", "canthus_out", "outer")
    return I, O


def test_M1_lid_apex_and_nadir_offset():
    part, L, P, W = _eye(); I, O = _eye_pts(L)
    ax = (O - I) / np.linalg.norm(O - I)
    ua = np.dot(_get(L, "upper_apex", "lid_up_apex") - I, ax) / W
    ln = np.dot(_get(L, "lower_nadir", "lid_lo_nadir") - I, ax) / W
    assert 0.25 <= ua <= 0.45, f"upper apex at {ua:.2f} W from the inner corner (want 0.25-0.45)"
    assert 0.55 <= ln <= 0.72, f"lower nadir at {ln:.2f} W (want 0.55-0.72)"


def test_M2_iris_clipped_by_upper_lid():
    part, L, P, W = _eye()
    hid = _get(P, "iris_r", what="param") - _get(P, "mrd1", what="param")
    assert hid >= 0.05 * W, f"upper lid hides {hid / W:.3f} W of the iris (want >= 0.05)"


def test_M6_iris_size():
    part, L, P, W = _eye()
    f = 2 * _get(P, "iris_r", what="param") / W
    assert 0.40 <= f <= 0.50, f"iris diameter {f:.2f} W (want 0.40-0.50)"


def test_M7_lid_thickness():
    part, L, P, W = _eye()
    assert _get(P, "lid_t_up", "lid_t", what="param") >= 0.06 * W


def test_M9_outer_corner_higher():
    part, L, P, W = _eye(); I, O = _eye_pts(L)
    r = (O[1] - I[1]) / W
    assert 0.0 <= r <= 0.10, f"outer corner {r:+.3f} W above the inner (want 0-0.10)"


def test_M17_brow_gap():
    part, L, P, W = _eye()
    g = (_get(L, "brow_peak", "brow") [1] - _get(L, "upper_apex", "lid_up_apex")[1]) / W
    assert 0.30 <= g <= 0.55, f"brow gap {g:.2f} W (want 0.30-0.55)"


def test_M18_crease():
    part, L, P, W = _eye()
    c = _get(P, "crease", what="param") / W
    assert 0.04 <= c <= 0.20


def test_M_eye_sdf_solid():
    part, L, P, W = _eye(); d = _sdf_fn(part)
    c = _get(L, "ball_centre", "ball_center", "centre", "center")
    assert d(c[None])[0] < 0, "eyeball centre must be inside the sculpt"
    assert d((c + np.array([0, 0, 10 * W]))[None])[0] > 0


# ----------------------------------------------------------------------------------------------- nose / mouth / ear
def _feat(name, builders):
    m = _mod(name); part = _call(_builder(m, builders))
    L = _lm(part); P = _params(part)
    return part, L, P, _get(P, "U", "u", what="param")


def test_N5_N6_N10_N11_nose_landmarks():
    part, L, P, U = _feat("nose", ["build", "build_nose", "nose"])
    root = _get(L, "root", "nose_root"); tip = _get(L, "tip", "nose_tip"); base = _get(L, "base", "nose_base", "subnasale")
    for n, v in (("root", root), ("tip", tip), ("base", base)):
        assert abs(v[0]) <= 0.02 * U, f"N6 {n} off the midline by {v[0] / U:.3f} U"
    aL = _get(L, "ala_L"); aR = _get(L, "ala_R")
    assert abs(aL[0] + aR[0]) <= 0.02 * U and abs(aL[1] - aR[1]) <= 0.02 * U, "N6 wings not mirrored"
    ln = (root[1] - base[1]) / U
    assert 0.9 <= ln <= 1.1, f"N10 length {ln:.2f} U (want 0.9-1.1)"
    th = (tip[1] - base[1]) / U
    assert -0.05 <= th <= 0.15, f"N5 tip {th:+.2f} U above the base (want -0.05..0.15)"
    pr = (tip[2] - root[2]) / U
    assert 0.25 <= pr <= 0.45, f"N11 projection {pr:.2f} U (want 0.25-0.45)"
    assert max(aL[2], aR[2]) < tip[2] - 0.10 * U, "N12 wings not set back from the tip"


def test_N2_nostrils_carved():
    part, L, P, U = _feat("nose", ["build", "build_nose", "nose"]); d = _sdf_fn(part)
    for s in ("L", "R"):
        n = _get(L, f"nostril_{s}")
        assert d(n[None])[0] > -0.01 * U, f"nostril_{s} is inside flesh: not carved"


def test_N4_bridge_not_pinched():
    part, L, P, U = _feat("nose", ["build", "build_nose", "nose"]); d = _sdf_fn(part)
    br = _get(L, "break", "break_", "bridge_break")
    o = br - np.array([0, 0, 0.05 * U])
    r = _extent(d, o, [1, 0, 0], U); l = _extent(d, o, [-1, 0, 0], U)
    assert r is not None and l is not None, "probe 0.05 U behind the break is not inside the nose"
    alar = abs(_get(L, "ala_L")[0] - _get(L, "ala_R")[0])
    assert (r + l) >= 0.35 * alar, f"bridge width {(r + l) / alar:.2f} x alar width (want >= 0.35)"


def test_L2_L3_mouth():
    part, L, P, U = _feat("mouth", ["build", "build_mouth", "mouth"])
    slit = _get(L, "slit_mid", "slit", "mouth_c", "centre")
    cL = _get(L, "corner_L", "mouth_L"); cR = _get(L, "corner_R", "mouth_R")
    for c in (cL, cR):
        z = (slit[2] - c[2]) / U
        assert 0.10 <= z <= 0.25, f"L2 corner set back {z:.2f} U (want 0.10-0.25)"
    up = _get(L, "upper_top", "vermilion_top", "tubercle_top")[1] - slit[1]
    lo = slit[1] - _get(L, "lower_bottom", "vermilion_bottom")[1]
    assert up > 0 and 1.3 <= lo / up <= 2.0, f"L3 lower:upper vermilion {lo / max(up, 1e-9):.2f} (want 1.3-2.0)"


def test_E3_E6_E8_ear():
    part, L, P, U = _feat("ear", ["build", "build_ear", "ear"])
    top = _get(L, "top", "ear_top"); bot = _get(L, "bottom", "bot", "ear_bot")
    ln = np.linalg.norm(top - bot) / U
    assert 0.8 <= ln <= 1.2, f"E3 ear length {ln:.2f} U"
    _get(L, "tragus")
    wr = _get(P, "width_frac", "width", what="param")
    wr = wr if wr < 1.5 else wr / (ln * U)
    assert 0.45 <= wr <= 0.70, f"E8 width/length {wr:.2f}"


# ----------------------------------------------------------------------------------------------- head
def _head(**kw):
    m = _mod("head")
    HP = getattr(m, "HeadParams", None)
    if HP is None or not hasattr(m, "landmarks"):
        pytest.fail("head.py must offer HeadParams and landmarks() (head 08:43)")
    return m, m.landmarks(_call(HP, **kw))


def test_H1_eye_line_adult_and_child():
    m, L = _head(sex=0.5, age=30)
    crown = _get(L, "crown"); chin = _get(L, "chin"); H = crown[1] - chin[1]
    e = 0.5 * (_get(L, "eye_L")[1] + _get(L, "eye_R")[1])
    f = (crown[1] - e) / H
    assert 0.47 <= f <= 0.53, f"adult eye line at {f:.3f} H from the crown"
    m, C = _head(sex=0.5, age=6)
    Hc = _get(C, "crown")[1] - _get(C, "chin")[1]
    fc = (_get(C, "crown")[1] - 0.5 * (_get(C, "eye_L")[1] + _get(C, "eye_R")[1])) / Hc
    assert fc > max(0.53, f + 0.02), f"H19 child eye line {fc:.3f} H (adult {f:.3f}): must be lower"


def test_H2_H3_cranium():
    m, L = _head(sex=0.5, age=30)
    crown = _get(L, "crown"); H = crown[1] - _get(L, "chin")[1]
    brow = 0.5 * (_get(L, "brow_L")[1] + _get(L, "brow_R")[1])
    assert (crown[1] - brow) / H >= 0.40, "H2 crown -> brow < 0.40 H"
    depth = (_get(L, "nose_tip")[2] - _get(L, "occiput")[2]) / H
    assert depth >= 0.90, f"H3 profile depth {depth:.2f} H"


def test_H6_H7_jaw_and_cheekbones():
    m, L = _head(sex=0.5, age=30)
    H = _get(L, "crown")[1] - _get(L, "chin")[1]
    ja = _get(L, "jaw_angle_L"); cb = _get(L, "cheekbone_L"); e = _get(L, "eye_L")
    assert ja[1] < _get(L, "ear_bot_L")[1], "H6 jaw corner not below the ear"
    assert abs(ja[0]) >= 0.70 * abs(cb[0]), f"H6 U-jaw: gonion width {abs(ja[0] / cb[0]):.2f} x zygion"
    assert cb[1] < e[1], "H7 cheekbone level with / above the eye"
    assert cb[2] <= e[2] - 0.05 * H, "H7 cheekbone on the face front, not set back"


def test_H8_E2_E4_E5_ear_placement():
    m, L = _head(sex=0.5, age=30)
    U = 0.5 * (_get(L, "brow_L")[1] + _get(L, "brow_R")[1]) - _get(L, "nose_base")[1]
    t = _get(L, "ear_top_L"); b = _get(L, "ear_bot_L")
    assert abs(t[1] - _get(L, "brow_L")[1]) <= 0.12 * U, "E2 ear top not at the brow line"
    assert abs(b[1] - _get(L, "nose_base")[1]) <= 0.12 * U, "E2 ear bottom not at the nose base"
    ja = _get(L, "jaw_angle_L")
    assert t[2] < ja[2] and b[2] < ja[2] + 0.05 * U, "E4 ear in front of the jaw line"
    tilt = math.degrees(math.atan2(b[2] - t[2], t[1] - b[1]))
    assert 5 <= tilt <= 30, f"E5 ear tilt {tilt:.1f} deg back from vertical (want 5-30)"


def test_H9_H10_neck():
    m, L = _head(sex=0.5, age=30)
    H = _get(L, "crown")[1] - _get(L, "chin")[1]
    a = _get(L, "neck_top") - _get(L, "neck_base")
    tilt = math.degrees(math.atan2(a[2], a[1]))
    assert 8 <= tilt <= 30, f"H9 neck tilts {tilt:.1f} deg forward (want 8-30)"
    assert _get(L, "neck_top")[2] <= _get(L, "chin")[2] - 0.15 * H, "H10 neck centred under the face"
    nr = L.get("_neck_r")
    if nr is not None:
        assert 2 * float(nr) >= 0.40 * H, f"H10 lollipop neck: width {2 * float(nr) / H:.2f} H"


def test_H21_L7_L11_M16_face_fifths_and_mouth():
    m, L = _head(sex=0.5, age=30)
    ipd = abs(_get(L, "eye_L")[0] - _get(L, "eye_R")[0])
    fw = abs(_get(L, "zygion_L", "cheekbone_L")[0] - _get(L, "zygion_R", "cheekbone_R")[0])   # bizygomatic width (head 09:09)
    assert 0.40 <= ipd / fw <= 0.50, f"H21 inter-pupil {ipd / fw:.2f} x face width (want 0.40-0.50)"
    W = L.get("_eye_w")
    if W is not None:
        assert 1.8 <= ipd / float(W) <= 2.2, f"M16 eye spacing {ipd / float(W):.2f} W between centres (want ~2: gap = 1 W)"
    mw = abs(_get(L, "mouth_L")[0] - _get(L, "mouth_R")[0])
    assert mw <= 1.05 * ipd, f"L7 mouth {mw / ipd:.2f} x inter-pupil"
    U = 0.5 * (_get(L, "brow_L")[1] + _get(L, "brow_R")[1]) - _get(L, "nose_base")[1]
    s = (_get(L, "nose_base")[1] - _get(L, "mouth_c", "mouth")[1]) / U
    assert 0.28 <= s <= 0.55, f"L11 slit {s:.2f} U below the nose base"


def test_H_head_sdf_solid():
    m, L = _head(sex=0.5, age=30)
    f = getattr(m, "head_sdf", None)
    assert f is not None, "head.head_sdf missing"
    p = np.stack([0.5 * (_get(L, "crown") + _get(L, "chin")), _get(L, "crown") + [0, 0.5, 0]]).astype(np.float32)
    r = f(p, L=L)
    d = np.asarray(r[0] if isinstance(r, tuple) else r).reshape(-1)
    assert d[0] < 0 < d[1]


def test_H13_H14_hair_shell_and_part():
    m = _mod("hair")
    b = None
    for n in ("build", "build_hair", "hair_landmarks", "landmarks"):
        if callable(getattr(m, n, None)):
            b = getattr(m, n); break
    if b is None:
        pytest.skip("hair API not posted yet (critic9 needs hair_top + parting landmarks)")
    hm, HL = _head(sex=0.5, age=30)
    try:
        part = _call(b, L=HL, style="short")
    except TypeError:
        part = _call(b, HL)
    Lh = _lm(part)
    H = _get(HL, "crown")[1] - _get(HL, "chin")[1]
    assert _get(Lh, "hair_top")[1] - _get(HL, "crown")[1] >= 0.04 * H, "H13 helmet hair: shell < 0.04 H at the crown"
    assert abs(_get(Lh, "parting", "part")[0]) >= 0.03 * H, "H14 centred parting"


# ----------------------------------------------------------------------------------------------- hand
FING = ("index", "middle", "ring", "little")
ALT = {"index": ("1", "2", "i"), "middle": ("2", "3", "m"), "ring": ("3", "4", "r"), "little": ("4", "5", "l", "pinky")}


def _hand(state="flat"):
    m = _mod("hand")
    b = _builder(m, ["build_hand", "build", "hand"])
    try:
        part = _call(b, L=1.0, side=-1, state=state)
    except (ValueError, KeyError):
        part = _call(b, L=1.0, side=-1, state="open", curl=0.0)
    L = _lm(part)
    def j(kind, f):
        return _get(L, f"{kind}_{f}", *[f"{kind}_{a}" for a in ALT[f]], f"{kind}{ALT[f][0]}")
    return part, L, j


def test_K1_K16_K17_finger_lengths():
    part, L, j = _hand()
    lens = {}
    for f in FING:
        lens[f] = (np.linalg.norm(j("pip", f) - j("mcp", f)) + np.linalg.norm(j("dip", f) - j("pip", f))
                   + np.linalg.norm(j("tip", f) - j("dip", f)))
    v = np.array(list(lens.values()))
    assert v.std() / v.mean() >= 0.05, "K1 equal sausage fingers"
    dirs = [j("tip", f) - j("mcp", f) for f in FING]
    assert max(_ang(a, b) for a in dirs for b in dirs) >= 2.0, "K1 parallel fingers (no convergence)"
    palm = np.linalg.norm(j("mcp", "middle") - _get(L, "wrist"))
    r = lens["middle"] / palm
    assert 0.85 <= r <= 1.15, f"K16 middle finger / palm = {r:.2f}"
    p, m_, d = (np.linalg.norm(j("pip", "middle") - j("mcp", "middle")), np.linalg.norm(j("dip", "middle") - j("pip", "middle")),
                np.linalg.norm(j("tip", "middle") - j("dip", "middle")))
    assert 1.3 <= p / m_ <= 2.1 and 1.3 <= m_ / d <= 2.1, f"K17 segments {p:.3f}:{m_:.3f}:{d:.3f}"


def test_K2_knuckle_arc():
    part, L, j = _hand()
    a, b = j("mcp", "index"), j("mcp", "little")
    u = (b - a) / np.linalg.norm(b - a)
    sag = max(np.linalg.norm((j("mcp", f) - a) - np.dot(j("mcp", f) - a, u) * u) for f in ("middle", "ring"))
    assert sag >= 0.03 * np.linalg.norm(b - a), f"K2 knuckles in a line (sagitta {sag / np.linalg.norm(b - a):.3f} palm w)"


def test_K3_tip_landmarks():
    part, L, j = _hand()
    y = j("tip", "middle") - _get(L, "wrist"); y = y / np.linalg.norm(y)
    def h(v):
        return float(np.dot(v - _get(L, "wrist"), y))
    md = np.linalg.norm(j("tip", "middle") - j("dip", "middle"))
    nail_bed = h(j("dip", "middle")) + 0.5 * md
    for f in ("index", "ring"):
        e = (h(j("tip", f)) - nail_bed) / md
        assert abs(e) <= 0.5, f"K3 {f} tip {e:+.2f} distal lengths from the middle nail bed"
    rd = np.linalg.norm(j("tip", "ring") - j("dip", "ring"))
    e = (h(j("tip", "little")) - h(j("dip", "ring"))) / rd
    assert abs(e) <= 0.35, f"K3 little tip {e:+.2f} ring distal lengths from the ring DIP"


def test_K4_K5_thumb():
    part, L, j = _hand()
    w = _get(L, "wrist"); cmc = _get(L, "thumb_cmc"); tip = _get(L, "thumb_tip")
    palm = np.linalg.norm(j("mcp", "middle") - w)
    assert np.linalg.norm(cmc - w) <= 0.35 * palm, "K4 thumb base does not reach the wrist"
    a = _ang(tip - cmc, j("tip", "middle") - j("mcp", "middle"))
    assert 25 <= a <= 90, f"K5 thumb axis {a:.0f} deg off the fingers (want 25-90)"
    y = (j("mcp", "middle") - w) / palm
    for f in FING:
        assert np.dot(j("mcp", f) - cmc, y) >= 0.3 * palm, f"K5 thumb root level with the {f} MCP"


def test_K7_K11_K18_hand_params():
    part, L, j = _hand(); P = _params(part)
    assert _get(P, "joint_bulge", what="param") >= 1.05, "K7 no joint bulge"
    ww = _get(P, "wrist_w", what="param"); wt = _get(P, "wrist_t", what="param")
    assert 1.6 <= ww / wt <= 2.4, f"K11 wrist w:t = {ww / wt:.2f}"
    pw = np.linalg.norm(j("mcp", "index") - j("mcp", "little"))
    hl = np.linalg.norm(j("tip", "middle") - _get(L, "wrist"))
    assert ww < pw * 1.15, "K11 wrist wider than the palm"
    pw2 = _get(P, "palm_w", what="param") if "palm_w" in P else pw
    assert 0.40 <= pw2 / hl <= 0.56, f"K18 palm width {pw2 / hl:.2f} hand_L"


# ----------------------------------------------------------------------------------------------- foot
def _foot():
    m = _mod("foot")
    part = _call(_builder(m, ["build_foot", "build", "foot"]), L=1.0, side=-1)
    return part, _lm(part)


def test_F2_malleoli():
    part, L = _foot()
    P = _params(part) if not isinstance(part, dict) else part.get("params", {})
    fl = float(P.get("foot_L", P.get("L", 1.0))) if P else 1.0
    mi = _get(L, "malleolus_med", "mall_in"); mo = _get(L, "malleolus_lat", "mall_out")
    dz = (mi[1] - mo[1]) / fl   # body ANKLE frame (hands 09:02): x lateral, y up, z forward
    assert 0.02 <= dz <= 0.08, f"F2 inner ankle {dz:.3f} foot_L higher (want 0.02-0.08)"
    assert mo[2] < mi[2], "F2 outer ankle not further back"


def test_F4_toe_line_slants():
    part, L = _foot()
    ys = [_get(L, f"toe_tip_{i}", f"toe_{i}", f"tip_toe{i}")[2] for i in range(1, 6)]   # z = forward
    assert all(a > b for a, b in zip(ys, ys[1:])), f"F4 toe tips not stepped back big->little: {np.round(ys, 3)}"
    assert ys[0] - ys[4] >= 0.08, "F4 toe line nearly straight"


def test_F1_inner_arch_high():
    part, L = _foot()
    am = _get(L, "arch_med"); al = _get(L, "arch_lat")
    assert am[1] - al[1] >= 0.02, f"F1 flat slab: inner arch only {am[1] - al[1]:.3f} above the outer"   # y = up


# ----------------------------------------------------------------------------------------------- body / person
def _person(**kw):
    m = _mod("person")
    part = _call(_builder(m, ["build", "build_person", "person", "sculpt"]), **kw)
    return part, _lm(part), _params(part)


def _H(L, P):
    if "H" in P:
        return float(P["H"])
    return _get(L, "crown")[1] - _get(L, "chin")[1]


def test_A1_A2_A3_proportions():
    part, L, P = _person(sex="m", age="adult")
    H = _H(L, P)
    floor = min(_get(L, "heel_L", "ankle_L")[1], _get(L, "heel_R", "ankle_R")[1])
    if "floor_y" in P:
        floor = float(P["floor_y"])
    hc = (_get(L, "crown")[1] - floor) / H
    assert 7.0 <= hc <= 8.0, f"A1 adult is {hc:.2f} heads tall"
    face = _get(L, "hairline")[1] - _get(L, "chin")[1]
    hand = _get(P, "hand_L", "hand_len", what="param")
    assert 0.9 <= hand / face <= 1.2, f"A2 hand_L / face_L = {hand / face:.2f}"
    foot = _get(P, "foot_L", "foot_len", what="param")
    assert 0.9 <= foot / H <= 1.2, f"A3 foot_L = {foot / H:.2f} H"


def test_A5_B23_limb_lengths():
    part, L, P = _person(sex="m", age="adult")
    H = _H(L, P)
    def seg(a, b):
        return np.linalg.norm(_get(L, a) - _get(L, b)) / H
    for (a, b, lo, hi, n) in (("shoulder_L", "elbow_L", 1.3, 1.7, "upper arm"), ("elbow_L", "wrist_L", 0.85, 1.2, "forearm"),
                              ("hip_L", "knee_L", 1.7, 2.3, "thigh"), ("knee_L", "ankle_L", 1.3, 1.8, "shin")):
        v = seg(a, b)
        assert lo <= v <= hi, f"B23 {n} {v:.2f} H (want {lo}-{hi})"
    assert abs(_get(L, "elbow_L")[1] - _get(L, "navel")[1]) <= 0.3 * H, "A5 elbow not at the navel"


def test_B12_thighs_converge():
    part, L, P = _person(sex="m", age="adult")
    hip = abs(_get(L, "hip_L")[0] - _get(L, "hip_R")[0]); knee = abs(_get(L, "knee_L")[0] - _get(L, "knee_R")[0])
    assert knee < hip, "B12 vertical thighs"


def test_B17_front_thirds():
    part, L, P = _person(sex="m", age="adult")
    ys = [_get(L, n)[1] for n in ("pit", "epigastric", "navel", "pubis")]
    d = -np.diff(ys)
    assert np.all(d > 0) and d.max() / d.min() <= 1.45, f"B17 thirds {np.round(d, 3)}"


def test_B1_B15_limbs_taper():
    part, L, P = _person(sex="m", age="adult"); d = _sdf_fn(part)
    H = _H(L, P)
    def widths(a, b):
        A, B = _get(L, a), _get(L, b); ax = (B - A) / np.linalg.norm(B - A)
        u = np.cross(ax, [0, 0, 1.0])
        if np.linalg.norm(u) < 1e-6:
            u = np.cross(ax, [1.0, 0, 0])
        u /= np.linalg.norm(u)
        out = []
        for t in np.linspace(0.1, 0.9, 9):
            o = A + t * (B - A)
            r, l = _extent(d, o, u, H), _extent(d, o, -u, H)
            assert r is not None and l is not None, f"probe on the {a}->{b} axis is outside the body"
            out.append(r + l)
        return np.array(out)
    for a, b in (("shoulder_L", "elbow_L"), ("elbow_L", "wrist_L"), ("hip_L", "knee_L"), ("knee_L", "ankle_L")):
        w = widths(a, b)
        assert w.max() >= 1.25 * w.min(), f"B1 {a}->{b} is a constant-width tube ({w.max() / w.min():.2f})"
    fa = widths("elbow_L", "wrist_L")
    assert fa[2] >= 1.25 * fa[-1], f"B15 forearm not top-heavy ({fa[2] / fa[-1]:.2f})"
