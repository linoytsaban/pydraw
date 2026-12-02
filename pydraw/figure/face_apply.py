"""figure.face_apply: put a face.Spec onto the kit Layout (wave 20, faces lane; knobs fx_face > fx_expr / fx_age).

Moves the kit's own feature geometry so every style that reads the layout (ink reads L.eyes / L.brows / L.mouth,
paint reads L.brows and the eye boxes) gets the expression without new code, and adds what is new:
  L.fx          the face.Spec (None when the lane is off)
  L.fx_ew       eye width in px (the expression table's unit)
  L.fx_frame    (xv, yv) unit vectors: toward the subject's left eye, and the face's down
  L.mouth['fx'] face.mouth_px(...) result: kind 'closed'|'open', slit / top / bot / open_poly / teeth_up /
                teeth_lo / tongue / lip_up / lip_lo (px polygons), corners, chin_dy (ew)
  L.eyes[s]     + 'lid' dict(up, lo, closure, kind) in ew; upper / lower / outline moved; 'h' unchanged so a
                style's iris keeps its size and white shows above it when the lid lifts (anger 3+, fear, surprise)
  L.creases     face.creases(...) list of dict(kind, pts px, s 0..1, w ew, side)
The chin drops with an open jaw (surprise, shouting; NOT for a laugh: Hamm's triangle, human-270).
"""
import math
import numpy as np
from . import face as F


def _lm(L, ew, xv, yv):
    pt = L.pt
    lm = {}
    for s in ("L", "R"):
        e = L.eyes[s]
        U = np.asarray(e["upper"], np.float64)
        D = np.asarray(e["lower"], np.float64)
        lm["eye_" + s] = np.asarray(e["c"], np.float64)
        lm["eye_in_" + s] = U[0]
        lm["eye_out_" + s] = U[-1]
        b = np.asarray(L.brows[s], np.float64)
        lm["brow_in_" + s], lm["brow_out_" + s] = b[0], b[-1]
        lm["nose_wing_" + s] = np.asarray(pt["nose_wing_" + s], np.float64)
        lm["vis_" + s] = float(np.clip((e.get("fs", 1.0) - 0.35) / 0.45, 0, 1))
    mo = L.mouth.get("fx")
    if mo is not None:
        cL, cR = mo["corners"][1], mo["corners"][0]       # corners are image-ordered (x right = subject's left)
    else:
        cL, cR = np.asarray(pt["mouth_L"]), np.asarray(pt["mouth_R"])
    lm["mouth_L"], lm["mouth_R"] = np.asarray(cL, np.float64), np.asarray(cR, np.float64)
    lm["mouth_c"] = np.asarray(pt["mouth_c"], np.float64)
    lm["nose_root"] = np.asarray(pt["nose_root"], np.float64)
    lm["chin"] = np.asarray(pt["chin"], np.float64)
    lm["top"] = np.asarray(pt["hairline"], np.float64)
    return lm


def apply(L, person, spec, cn, Hpx):
    L.fx = spec
    L.creases = []
    ew = float(cn["eye_w"]) * float(Hpx)
    xv, yv = F.frame_from_eyes(L.pt["eye_L"], L.pt["eye_R"])
    L.fx_ew, L.fx_frame = ew, (xv, yv)
    p = spec.p
    do_expr = F.active("fx_expr") and not spec.neutral
    ap = spec.age_p if F.active("fx_age") else None
    # ---- brows (human-315: inner end, outer end, squeeze, arch)
    if do_expr or ap:
        for s in ("L", "R"):
            b = np.asarray(L.brows[s], np.float64)
            ind = xv * (-1.0 if s == "L" else 1.0)              # toward the midline
            fs = float(L.eyes[s].get("fs", 1.0))
            L.brows[s] = F.apply_brow(b, ew * max(0.45, fs), p if do_expr else F._N, ind, up=-yv, age_p=ap).astype(np.float32)
    # ---- lids
    for s in ("L", "R"):
        e = L.eyes[s]
        lid = F.lid_offsets(p if do_expr else F._N, ap)
        e["lid"] = lid
        if not (do_expr or ap):
            continue
        U = np.asarray(e["upper"], np.float64)
        D = np.asarray(e["lower"], np.float64)
        n = len(U)
        t = np.linspace(0, 1, n)
        prof = np.sin(np.pi * t) ** 0.8
        U = U + yv[None, :] * (lid["up"] * ew * prof)[:, None]
        D = D + yv[None, :] * (lid["lo"] * ew * np.sin(np.pi * t) ** 0.9)[:, None]
        if ap is not None and ap.get("eye_open", 1.0) < 1.0:            # human-330: eye opening -15% at 80
            mid = (U + D) / 2
            U = mid + (U - mid) * ap["eye_open"]
            D = mid + (D - mid) * ap["eye_open"]
        if lid["closure"] > 0:
            o_t = float(p["opening"] or 0.0) * ew
            h = ((D - U) @ yv)
            if lid["kind"] == "smile":       # laugh: the lower lid rides up into an arch under the lid (^ ^)
                newU = U + yv[None, :] * ((h - o_t) * 0.35 * prof)[:, None]
                newD = newU + yv[None, :] * (o_t * prof)[:, None] - yv[None, :] * (0.10 * ew * prof)[:, None]
            else:                            # crying: squeezed shut from both lids, the upper lid lowered more
                newU = U + yv[None, :] * ((h - o_t) * 0.6 * prof)[:, None]
                newD = newU + yv[None, :] * (o_t * prof)[:, None]
            U, D = newU, newD
        e["upper"], e["lower"] = U.astype(np.float32), D.astype(np.float32)
        e["outline"] = np.vstack([U, D[::-1][1:-1]]).astype(np.float32)
        e["inner"], e["outer"] = e["upper"][0], e["upper"][-1]
    # ---- mouth
    mL, mR = np.asarray(L.pt["mouth_L"], np.float64), np.asarray(L.pt["mouth_R"], np.float64)
    hw0 = max(0.35, float(cn["mouth_w"]) / 2 / float(cn["eye_w"]))
    exv = (mL - mR) / 2.0 / hw0
    eyv = yv * ew
    c = np.asarray(L.pt["mouth_c"], np.float64)
    lip_up = 0.035 / float(cn["eye_w"]) * 0.9
    g = F.mouth_px(p if do_expr else F._N, c, exv, eyv, hw0=hw0, lip_up=lip_up, lip_lo=lip_up * 1.3, age_p=ap)
    if do_expr or ap:
        M = L.mouth
        M["fx"] = g
        # aliases the styles lane's design.py reads (board 15:54): the lip gap and the upper-teeth band, px polygons
        M["open"] = None if g["open_poly"] is None else g["open_poly"].astype(np.float32)
        M["teeth"] = None if g["teeth_up"] is None else g["teeth_up"].astype(np.float32)
        if g["kind"] == "closed":
            M["line"] = g["slit"].astype(np.float32)
        else:
            M["line"] = g["top"].astype(np.float32)
        M["upper"] = g["lip_up"].astype(np.float32)
        M["lower"] = g["lip_lo"].astype(np.float32)
        M["top"] = g["lip_up"][int(np.argmin(g["lip_up"] @ yv))].astype(np.float32)
        M["bot"] = g["lip_lo"][int(np.argmax(g["lip_lo"] @ yv))].astype(np.float32)
        M["w"] = float(np.linalg.norm(g["corners"][1] - g["corners"][0]))
        M["smile"] = float(np.clip(-p["corner"] / 0.2, 0, 1)) if do_expr else 0.0
        # the jaw drops with the open mouth: everything below the mouth line slides down, ramped to the chin
        cd = float(g.get("chin_dy", 0.0)) * ew
        if cd > 0.5:
            _drop_chin(L, c, yv, cd)
    if do_expr or ap:
        L.creases = F.creases(spec, _lm(L, ew, xv, yv), ew, F.marks_for(spec if do_expr else _age_only(spec), ew))
    return L


def _age_only(spec):
    s = F.Spec("neutral", 1, dict(F._N), spec.age, spec.sex)
    return s


def _drop_chin(L, mc, yv, d):
    """slide points below the mouth line down by up to d px (0 at the mouth, d at the chin)"""
    chin = np.asarray(L.pt["chin"], np.float64)
    span = max(1.0, float((chin - mc) @ yv))

    def mv(P):
        P = np.asarray(P, np.float64)
        h = (P - mc[None, :]) @ yv
        k = np.clip(h / span, 0, 1.0) ** 0.9
        k = np.where(h > span, 1.0, k)
        return (P + yv[None, :] * (d * k)[:, None]).astype(np.float32)
    L.face = mv(L.face)
    for k in ("chin", "chin_front", "chin_L", "chin_R"):
        if k in L.pt:
            L.pt[k] = mv(L.pt[k][None])[0]
    L.jaw = {s: mv(v) for s, v in L.jaw.items()}
    L.midline = mv(L.midline)
    if getattr(L, "beard", None) is not None:
        L.beard["outline"] = mv(L.beard["outline"])
