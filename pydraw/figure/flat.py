"""figure.flat: the kit's DEMO drawer - a plain flat figure from a layout + hair layout + value plan, in z order (C9).

It exists so the style lanes can see the kit work, and as the fallback when a style module is missing. It is NOT a
style: flat fills, one designed shadow per material (A2 far-contour band, bang cast), simple feature marks, one
outline weight. render(fig, size, seed, trace) -> HxWx3 uint8 (the style-module contract, see figure/__init__.py).
pixel=True draws the same figure on a PixCanvas (no AA, X10) at the figure's size.
"""
import numpy as np
from . import kit as K
from .value import shadow, with_luma, luma

F32 = np.float32


def render(fig, size=None, seed=0, trace=None, pixel=False):
    L, HL, V = fig.layout, fig.hair, fig.plan
    S = L.size
    m = V.materials
    sh = V.shadows
    if pixel:
        return _render_px(fig)
    cv = K.Canvas(S, S, m["bg"])
    ink = m["ink"]
    lw = max(1.0, 0.0076 * L.H)           # A5 outline weight
    hair_c, hair_s = m["hair"], sh["hair"]
    # 1 back hair (behind everything)
    if HL.back is not None:
        cv.fill(HL.back, hair_s)
        cv.stroke(HL.back, lw, ink, kind=None, closed=True)
    for lk in HL.locks:
        if lk.z < -1 and lk.group in ("tail", "back"):
            cv.fill(lk.poly(), hair_s if lk.group == "back" else hair_c)
            cv.stroke(lk.poly(), lw * .7, ink, kind=None, closed=True)
    if HL.bun is not None and HL.bun["z"] < 0:
        cv.fill(HL.bun["outline"], hair_c)
        cv.stroke(HL.bun["outline"], lw, ink, kind=None, closed=True)
    # 2 torso / clothes, chest skin, neck (neck in shadow: A2d)
    torso = K.crv(L.torso, closed=True, n=8, sharp=L.torso_sharp)
    tc = cv.fill(torso, m["cloth"])
    cv.fill(K.crv(L.chest_skin, closed=True, n=6), m["skin"], clip=tc)
    cv.fill(L.neck, sh["skin"])
    cv.stroke(torso, lw, ink, kind=None, closed=True)
    for s, a in L.arms.items():          # half body: arms over the torso, the far arm first
        ap = K.crv(a["outline"], closed=True, n=6, sharp=a["sharp"])
        cv.fill(ap, sh["cloth"] if s == L.far else m["cloth"])
        cv.stroke(ap, lw, ink, kind=None, closed=True)
    # 3 ears behind the face
    for s, e in L.ears.items():
        if e["visible"] and not e["over_face"]:
            cv.fill(K.crv(e["outline"]), m["skin"])
            cv.stroke(K.crv(e["outline"]), lw * .8, ink, kind=None, closed=True)
    # 4 face plate + designed far-contour shadow (A2a: face minus face shifted toward the light)
    face = L.face
    fc = cv.fill(face, m["skin"])
    dx = -L.light_side * 0.05 * L.H
    lit = cv.cover(K.shift(face, -dx, -0.02 * L.H))
    cv.paint(K.sub(fc, lit), sh["skin"])
    cv.stroke(face, lw, ink, kind=None, closed=True)
    for s, e in L.ears.items():
        if e["visible"] and e["over_face"]:
            cv.fill(K.crv(e["outline"]), m["skin"])
            cv.stroke(K.crv(e["outline"]), lw * .8, ink, kind=None, closed=True)
    # 5 features: simple marks at the landmarks
    for s, e in L.eyes.items():
        cv.fill(K.crv(e["outline"], n=6), (0.97, 0.97, 0.95))
        ic = cv.cover(K.ellipse(e["c"], e["w"] * 0.22, e["h"] * 0.42))
        cv.paint(ic * cv.cover(K.crv(e["outline"], n=6)), m["eyes"])
        cv.stroke(e["upper"], max(1.0, lw * 1.6), ink, kind="swell")
    for s, b in L.brows.items():
        cv.stroke(K.crv(b, closed=False), max(1.0, lw * 1.3), hair_s * 0.6, kind="flick" if s == "L" else "rflick")
    cv.stroke(np.array([L.nose["base"] + np.array([-0.02 * L.H, 0]), L.nose["base"] + np.array([0.02 * L.H, 0])]),
              lw * .8, sh["skin"] * .7, kind="swell")
    cv.stroke(K.crv(L.mouth["line"], closed=False), lw, m["lips"] * .6, kind="ends")
    if L.beard is not None:
        cv.fill(K.crv(L.beard["outline"]), hair_s)
        cv.stroke(K.crv(L.mouth["line"], closed=False), lw, ink, kind="ends")
    if L.glasses is not None:
        for s, lp in L.glasses["lens"].items():
            cv.stroke(lp, lw * 1.2, ink, kind=None, closed=True)
        cv.stroke(L.glasses["bridge"], lw * 1.2, ink, kind=None)
        for s, a in L.glasses["arms"].items():
            if L.ears[s]["visible"]:
                cv.stroke(a, lw * 1.2, ink, kind=None)
    # 6 front hair: side locks, cap, top locks, bangs; bang cast shadow on the face (A2c)
    if HL.cap is not None:
        bangs = [lk for lk in HL.locks if lk.group == "bang"]
        for lk in bangs:
            cast = K.shift(lk.poly(), -L.light_side * 0.02 * L.H, 0.02 * L.H)
            cv.fill(cast, sh["skin"], clip=fc)
        cv.fill(HL.cap, hair_c)
        cv.stroke(HL.cap_outer, lw, ink, kind=None)
    for lk in sorted([k for k in HL.locks if k.z >= -1], key=lambda k: k.z):
        p = lk.poly()
        cv.fill(p, hair_c)
        cv.stroke(p, lw * .7, ink, kind=None, closed=True)
    if HL.bun is not None and HL.bun["z"] >= 0:
        cv.fill(HL.bun["outline"], hair_c)
    if HL.highlight is not None:
        cv.stroke(HL.highlight, 0.02 * L.H, with_luma(hair_c, min(0.95, luma(hair_c) + 0.25)), kind="swell", alpha=.7)
    return cv.u8()


def _render_px(fig):
    """the same figure on the no-AA palette grid: flat masses, a near-black outline (X1, X10)"""
    L, HL, V = fig.layout, fig.hair, fig.plan
    m, sh = V.materials, V.shadows
    pc = K.PixCanvas(L.size, L.size)
    k = {n: pc.key(c) for n, c in (("K", (0.04, 0.045, 0.07)), ("skin", m["skin"]), ("skin_s", sh["skin"]),
                                     ("hair", m["hair"]), ("hair_s", sh["hair"]), ("cloth", m["cloth"]),
                                     ("W", (0.97, 0.96, 0.93)), ("eye", m["eyes"]))}
    if HL.back is not None:
        pc.poly(HL.back, k["hair_s"])
    pc.poly(K.crv(L.torso, closed=True, n=8, sharp=L.torso_sharp), k["cloth"])
    pc.poly(L.neck, k["skin_s"])
    for e in L.ears.values():
        if e["visible"]:
            pc.poly(e["outline"], k["skin"])
    face = pc.poly(L.face, k["skin"])
    if HL.cap is not None:
        pc.poly(HL.cap, k["hair"])
    for lk in HL.locks:
        if lk.z >= -1:
            pc.poly(lk.poly(), k["hair"])
    fig_m = pc.a >= 0
    pc.outline_outside(fig_m, k["K"])
    for e in L.eyes.values():
        pc.line(e["upper"], k["K"])
        c = e["c"]
        pc.px([(c[0], c[1]), (c[0], c[1] + 1)], k["K"])
    pc.line(L.mouth["line"], k["K"])
    return pc.rgb(bg=m["bg"])
