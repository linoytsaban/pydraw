"""Characters in 3D (wave 12): the same character specs as the pixel renderer (pydraw/characters.py), as SDFs.

  model_for(it, e, entry, trace)   hook from interact.model_for: an anthropomorphic animal (attrs char="biped") is
                                   the posable person skeleton (models_person.m_person) dressed as the species - fur
                                   skin, paws, a tail, the species' head - so every person pose / hand action
                                   (play guitar, read, hold, wave) works for a fox or a frog; an animal shown as a
                                   character (char="sit") is a sitting, camera-facing body (or a bird / frog body).
  head3d(lk, c, r, expr, chibi)    a front-facing species head (ears, muzzle, nose, markings, beak, frog bulbs) with
                                   an expression: eyes (open / ^ closed / lids / wide), brows, mouth, blush, tears,
                                   ears and tail that follow the mood.
  hat_parts / glasses_parts        wearables on HEAD anchors (centre, radii, eye centres) in the head frame
  body_wear                        neckwear, cape, backpack, apron on BODY anchors (neck, chest front, back, shoulders)
Both the person model and the character models call the wearable builders with their own anchors, so a top hat
fits a man, a penguin and a chibi tiger alike. Model frame: base y=0, faces -z (the camera). Pure numpy SDFs.
"""
import math
import numpy as np
from .models import Part, V, darker
from . import sdf as S
from .models_animals import rcone, chain
from .pose import Rigid, rot_axis, about, posed, Model, finish_posed

INK = (30, 24, 26)
WHITE = (250, 250, 246)
MOUTH = (120, 36, 46)
TONGUE = (235, 110, 120)
BLUSH = (240, 140, 150)
TEAR = (130, 195, 245)
GOLD = (240, 195, 60)


def _U(fs):
    fs = [f for f in fs if f is not None]
    return (lambda p: np.minimum.reduce([f(p) for f in fs])) if len(fs) > 1 else fs[0]


def _lt(c, k=.5):
    return tuple(v + (250 - v) * k for v in c)


def _dk(c, k=.62):
    return tuple(v * k for v in c)


def _lum(c):
    return .3 * c[0] + .59 * c[1] + .11 * c[2]


def _unit(v):
    v = np.asarray(v, float)
    return v / max(np.linalg.norm(v), 1e-9)


def flat_rcone(a, b, r1, r2, flat=.45):
    """tapered capsule squashed in z about a (a flat ear / wing / tie blade)"""
    a, b = np.asarray(a, float), np.asarray(b, float)

    def fn(p):
        q = p.copy()
        q[:, 2] = a[2] + (p[:, 2] - a[2]) / flat
        return rcone(q, a, b, r1, r2) * flat
    return fn


def ring_xy(c, R, r):
    """a torus standing in the x-y plane (a ring facing the camera)"""
    c = np.asarray(c, float)

    def fn(p):
        q = p - c
        x = np.sqrt(q[:, 0] ** 2 + q[:, 1] ** 2) - R
        return np.sqrt(x * x + q[:, 2] ** 2) - r
    return fn


def disc(c, R, h, rr=0.0):
    c = np.asarray(c, float)
    return lambda p: S.cylinder(p, c, R, h, rr)


class Head:
    """head anchors in the head frame: centre c, radii a (x, y, z), eyes, eye radius, crown y"""
    pass


# ---------------------------------------------------------------- heads with expressions
def head3d(lk, c, r, expr, chibi, k=0):
    """front-facing species head centred at c (radius r, looking -z) -> (parts, Head anchors)"""
    if expr == "asleep":
        expr = "sleepy"   # night: a dozing character (pixel: shut eyes + z's) shuts its eyes in 3D too
    c = np.asarray(c, float)
    kind = lk["kind"]
    fur = tuple(lk["fur"])
    a = np.array([r * 1.08, r, r * .95]) if kind not in ("frog",) else np.array([r * 1.4, r * .82, r * 1.0])
    if kind == "bird":
        a = np.array([r, r, r])
    H = Head()
    H.c, H.a, H.r = c, a, r
    H.top = c[1] + a[1]

    def skull(p):
        return S.ellipsoid(p, c, a)

    def surf(d, out=0.0):
        d = _unit(d)
        t = 1.0 / math.sqrt(float(((d / a) ** 2).sum()))
        return c + d * (t + out)

    def on_face(x, y, out=0.0):
        """the head surface point in front of offset (x, y) from the centre"""
        z = -a[2] * math.sqrt(max(.04, 1 - (x / a[0]) ** 2 - (y / a[1]) ** 2))
        return surf((x, y, z), out)
    parts = []
    pat = ("stripes", lk["stripes"], 1.4) if lk.get("stripes") else None
    # mane / spikes behind the head
    if lk.get("mane"):
        mc = tuple(lk["mane"])
        parts.append(Part(lambda p: S.smin(S.ellipsoid(p, c + np.array([0, -r * .05, r * .25]), np.array([r * 1.55, r * 1.45, r * .7])),
                                           S.sphere(p, c + np.array([0, -r * .6, r * .1]), r * .9), r * .3)
                          + .05 * r * (S.noise3(p / r * 3.0) - .5), mc, spec=.1, rough=.85, tex="fur"))
    if lk.get("spikes"):
        sp = []
        for i in range(9):
            t = math.pi * (.15 + .7 * i / 8)
            base = c + np.array([math.cos(t) * a[0] * .75, math.sin(t) * a[1] * .8, a[2] * .35])
            tip = c + np.array([math.cos(t) * a[0] * 1.5, math.sin(t) * a[1] * 1.45, a[2] * .9])
            sp.append((base, tip))
        parts.append(Part(lambda p: np.minimum.reduce([rcone(p, b_, t_, r * .22, r * .02) for b_, t_ in sp]), tuple(lk["spikes"]),
                          spec=.2, rough=.6))
    # ears (expression moves them: angry / scared flatten, sad droops, surprised perks)
    ek = lk.get("ears") if kind in ("mammal", "primate") else "none"
    es = float(lk.get("ear_size") or 1.0)
    ec = tuple(lk.get("ear_col") or fur)
    ic = tuple(lk.get("inner_ear") or (236, 160, 160))
    tilt = {"angry": 40, "scared": 50, "sad": 62, "crying": 55, "surprised": -8, "sleepy": 22}.get(expr, 0)
    ear_fns, inner_fns = [], []
    if ek in ("pointed", "round", "long"):
        for s in (-1, 1):
            th = math.radians(36 if ek != "long" else 18)
            b = c + np.array([s * math.sin(th) * a[0] * .8, math.cos(th) * a[1] * .8, a[2] * .1])
            ang = math.radians((16 if ek == "pointed" else 12 if ek == "long" else 30) + tilt)
            if ek == "long" and expr in ("sad", "crying"):
                ang = math.radians(100)
            elif ek == "long" and expr in ("scared", "angry"):
                ang = math.radians(48)
            d = np.array([s * math.sin(ang), math.cos(ang), .12])
            if ek == "pointed":
                L_ = r * .8 * es
                ear_fns.append(flat_rcone(b, b + d * L_, r * .34 * max(.8, es), r * .05, .4))
                inner_fns.append(flat_rcone(b + d * L_ * .1 + np.array([0, 0, -r * .07]), b + d * L_ * .72 + np.array([0, 0, -r * .07]),
                                            r * .2 * max(.8, es), r * .03, .25))
            elif ek == "round":
                rr = r * .36 * max(.75, es)
                cc = b + d * rr * .5
                ear_fns.append(lambda p, cc=cc, rr=rr: S.ellipsoid(p, cc, np.array([rr, rr, rr * .45])))
                inner_fns.append(lambda p, cc=cc, rr=rr: S.ellipsoid(p, cc + np.array([0, 0, -rr * .25]), np.array([rr * .6, rr * .6, rr * .25])))
            else:
                L_ = r * 1.3 * es
                ear_fns.append(flat_rcone(b, b + d * L_, r * .24, r * .2, .45))
                inner_fns.append(flat_rcone(b + d * L_ * .15 + np.array([0, 0, -r * .06]), b + d * L_ * .85 + np.array([0, 0, -r * .06]),
                                            r * .12, r * .1, .3))
    elif ek == "floppy":
        for s in (-1, 1):
            down = .35 if expr in ("sad", "crying", "scared") else -.25 if expr in ("happy", "laughing", "surprised") else 0
            b = c + np.array([s * a[0] * .78, a[1] * .55, 0])
            t_ = b + np.array([s * r * (.32 + down * .6), -r * (1.0 - down * .4), -r * .05])
            ear_fns.append(flat_rcone(b, t_, r * .3 * es, r * .34 * es, .4))
    elif ek == "side":
        for s in (-1, 1):
            b = c + np.array([s * a[0] * .85, a[1] * .35, r * .05])
            drop = .45 if expr in ("sad", "crying", "scared", "angry") else 0
            ear_fns.append(flat_rcone(b, b + np.array([s * r * .65 * es, -r * (.1 + drop) * es, 0]), r * .14, r * .2, .45))
    elif ek == "fan":
        for s in (-1, 1):
            cc = c + np.array([s * a[0] * 1.05, 0, r * .15])
            ear_fns.append(lambda p, cc=cc: S.ellipsoid(p, cc, np.array([r * .7, r * .85, r * .12])))
    elif kind == "primate":
        for s in (-1, 1):
            cc = c + np.array([s * a[0] * 1.0, 0, 0])
            ear_fns.append(lambda p, cc=cc: S.ellipsoid(p, cc, np.array([r * .14, r * .3, r * .25])))
    if ear_fns:
        parts.append(Part(_U(ear_fns), ec, k=r * .06, spec=.12, rough=.8, tex="fur"))
    if inner_fns and ec == fur:
        parts.append(Part(_U(inner_fns), ic, spec=.2, rough=.7))
    # owl ear tufts
    if kind == "bird" and lk.get("comb"):
        cb = [c + np.array([0, a[1] * .9 + dy * r, dz * r]) for dy, dz in ((.05, -.25), (.2, 0), (.1, .25))]
        parts.append(Part(lambda p: np.minimum.reduce([S.ellipsoid(q, cb_, np.array([r * .08, r * .2, r * .16])) for cb_ in cb for q in [p]]),
                          tuple(lk["comb"]), spec=.3, rough=.5))
    if kind == "bird" and lk.get("crest") == "ears":
        tf = [flat_rcone(c + np.array([s * r * .45, r * .7, 0]), c + np.array([s * r * .85, r * 1.35, r * .1]), r * .2, r * .03, .4) for s in (-1, 1)]
        parts.append(Part(_U(tf), _dk(fur, .8), spec=.1, rough=.8))
    # skull
    parts.append(Part(skull, fur, spec=.15, rough=.7, tex="fur" if kind in ("mammal", "primate") else None, pat=pat))
    if lk.get("fluffy"):
        parts.append(Part(lambda p: S.ellipsoid(p, c + np.array([0, r * .45, r * .05]), np.array([r * .9, r * .55, r * .8]))
                          + .06 * r * (S.noise3(p / r * 4) - .5), _lt(fur, .15), spec=.1, rough=.9, tex="fur"))

    def paint(region, col, lift=.0015):
        parts.append(Part(lambda p: np.maximum(skull(p) - lift * r * 20, region(p)), tuple(col), spec=.15, rough=.7))
    # eyes (+ panda patches / raccoon band / owl disc / penguin cheeks behind them)
    er = r * (.2 if chibi else .16) * (1.15 if (kind == "bird" and lk.get("face_disc")) else 1.0)
    sep, ey = a[0] * .38, r * .02
    if kind == "frog":
        sep, ey = a[0] * .5, r * .78
    if kind == "bird" and lk.get("face_disc"):
        sep, ey = a[0] * .42, r * .0
    if lk.get("face_disc") and kind == "bird":
        for s in (-1, 1):
            paint(lambda p, s=s: S.sphere(p, on_face(s * sep, ey), r * .5), lk["face_disc"])
    if kind == "bird" and lk.get("belly") == (246, 244, 238) and not lk.get("face_disc"):
        for s in (-1, 1):
            paint(lambda p, s=s: S.sphere(p, on_face(s * sep * 1.05, ey - r * .05), r * .42), lk["belly"])
    mask_animal = bool(lk.get("mask")) and bool(lk.get("eye_patch"))
    if mask_animal:
        paint(lambda p: S.ellipsoid(p, on_face(0, ey), np.array([a[0] * 1.0, r * .24, r * .6])), lk["eye_patch"])
        for s in (-1, 1):
            paint(lambda p, s=s: S.sphere(p, on_face(s * sep, ey + r * .32), r * .2), lk["mask"])
    elif lk.get("eye_patch"):
        for s in (-1, 1):
            paint(lambda p, s=s: S.ellipsoid(p, on_face(s * sep * 1.05, ey - r * .06), np.array([er * 1.9, er * 1.5, r * .5])), lk["eye_patch"])
    if kind == "frog":
        bul = [c + np.array([s * sep, ey - r * .05, -r * .25]) for s in (-1, 1)]
        parts.append(Part(lambda p: np.minimum(S.sphere(p, bul[0], er * 1.6), S.sphere(p, bul[1], er * 1.6)), fur, spec=.3, rough=.4))
        eyes_c = [b_ + np.array([0, er * .1, -er * 1.2]) for b_ in bul]
    else:
        eyes_c = [on_face(s * sep, ey, -er * .3) for s in (-1, 1)]
    H.eyes, H.er = eyes_c, er
    dark_bg = _lum(lk["eye_patch"] if lk.get("eye_patch") and not mask_animal else fur) < 75 or mask_animal
    near = 1   # the eye that winks (screen right)
    ink, whites, hls, lids = [], [], [], []
    ex = expr or "neutral"

    def open_eye(e, big=1.0, pupil=1.0, white=False):
        if white or kind == "frog" or dark_bg:
            whites.append(lambda p, e=e: S.ellipsoid(p, e, np.array([er * 1.05, er * 1.2, er * .6]) * big))
            ink.append(lambda p, e=e: S.ellipsoid(p, e + np.array([0, -er * .05, -er * (.6 * big - .08)]), np.array([er * .6 * big * pupil, er * .75 * big * pupil, er * .25])))
        else:
            ink.append(lambda p, e=e: S.ellipsoid(p, e, np.array([er * .82, er, er * .6]) * big))
        hls.append(lambda p, e=e: S.sphere(p, e + np.array([-er * .3, er * .38, -er * .55]) * big, er * .26 * big))

    def arc_eye(e, up=True, sag=1.0):
        pts = []
        for i in range(5):
            t = math.pi * (.15 + .7 * i / 4)
            x, y = math.cos(t) * er, (math.sin(t) * er * .85 * sag - er * .3) * (1 if up else -1)
            pts.append(e + np.array([x, y, -er * .45]))
        ink.append(lambda p, pts=pts: chain(p, pts, [er * .22] * len(pts)))

    def lid(e, s, kind_):
        if kind_ == "sleepy":
            h = lambda p, e=e: p[:, 1] - (e[1] - er * .05)
        else:   # angry: slants down toward the nose
            h = lambda p, e=e, s=s: p[:, 1] - (e[1] + er * (.15 + .55 * (p[:, 0] - e[0]) * s / er))
        lids.append(lambda p, e=e, h=h: np.maximum(S.ellipsoid(p, e + np.array([0, 0, -er * .05]), np.array([er * 1.12, er * 1.25, er * .72])), -h(p)))
    for i, (s, e) in enumerate(zip((-1, 1), eyes_c)):
        if ex in ("happy", "laughing") or (ex == "winking" and i == near):
            arc_eye(e)
        elif ex == "crying":
            arc_eye(e, up=False, sag=.6)
        elif ex in ("surprised", "scared"):
            open_eye(e, 1.25, .55 if ex == "surprised" else .4, white=True)
        elif ex == "sleepy":
            open_eye(e)
            lid(e, s, "sleepy")
        elif ex == "angry":
            open_eye(e)
            lid(e, s, "angry")
        else:
            open_eye(e, 1.12 if ex == "sad" else 1.0)
    inkc = INK if not (dark_bg and ex in ("happy", "laughing", "winking", "crying")) else (236, 230, 222)
    if whites:
        parts.append(Part(_U(whites), WHITE, spec=.6, rough=.15))
    if ink:
        parts.append(Part(_U(ink), inkc, spec=1.0, rough=.06))
    if hls and ex not in ("happy", "laughing", "crying"):
        parts.append(Part(_U(hls), (255, 255, 255), spec=1.0, rough=.05, emit=.3))
    if lids:
        lc = _lt(fur, .32) if _lum(fur) < 75 and not lk.get("eye_patch") else (tuple(lk["eye_patch"]) if lk.get("eye_patch") and not mask_animal else fur)
        parts.append(Part(_U(lids), lc, spec=.15, rough=.7))
        lash = [lambda p, e=e: S.capsule(p, e + np.array([-er * 1.05, -er * .05 if ex == "sleepy" else er * .1, -er * .5]),
                                         e + np.array([er * 1.05, -er * .05 if ex == "sleepy" else er * .1, -er * .5]), er * .14)
                for e in eyes_c] if ex == "sleepy" else []
        if lash:
            parts.append(Part(_U(lash), INK, spec=.3, rough=.5))
    # brows
    bcol = INK if _lum(fur) > 70 else (236, 230, 222)
    brows = []
    for s, e in zip((-1, 1), eyes_c):
        inner, outer = e + np.array([-s * er * 1.0, 0, -er * .3]), e + np.array([s * er * 1.05, 0, -er * .1])
        if ex == "angry":
            brows.append((inner + np.array([0, er * 1.0, 0]), outer + np.array([0, er * 1.9, 0])))
        elif ex in ("sad", "crying", "scared"):
            hb = 2.25 if ex == "scared" else 1.95
            brows.append((inner + np.array([0, er * hb, 0]), outer + np.array([0, er * (hb - .6), 0])))
        elif ex == "surprised" and kind != "bird":
            brows.append((inner + np.array([0, er * 2.1, 0]), outer + np.array([0, er * 2.2, 0])))
    if brows:
        parts.append(Part(lambda p: np.minimum.reduce([S.capsule(p, b0, b1, er * .2) for b0, b1 in brows]), bcol, spec=.3, rough=.5))
    # muzzle, nose, beak
    mx_y = -r * .42
    mouth_at = on_face(0, -r * .55, 0)
    if kind == "mammal":
        sn = float(lk.get("snout") or .06)
        mz = tuple(lk.get("muzzle") or (_lt(fur, .5) if sn >= .05 or mask_animal else fur))
        if mask_animal:
            mz = tuple(lk["mask"])
        mc = on_face(0, mx_y + r * .05, -r * .12) + np.array([0, 0, -sn * r * 2.2])
        mrad = np.array([r * (.48 + min(sn, .15) * 1.2), r * (.33 + min(sn, .15) * .9), r * (.3 + sn * 2.0)])
        if lk.get("pig"):
            parts.append(Part(lambda p: S.cylinder(p[:, [0, 2, 1]], np.array([mc[0], mc[2] - r * .05, mc[1]]), r * .3, r * .14, r * .05),
                              tuple(lk["nose_col"]), spec=.3, rough=.5))
            nos = [mc + np.array([s * r * .11, 0, -r * .2]) for s in (-1, 1)]
            parts.append(Part(lambda p: np.minimum(S.ellipsoid(p, nos[0], np.array([r * .05, r * .08, r * .04])),
                                                   S.ellipsoid(p, nos[1], np.array([r * .05, r * .08, r * .04]))), _dk(lk["nose_col"], .5)))
            mouth_at = mc + np.array([0, -r * .32, -r * .05])
        else:
            if mz != fur or sn > .05:
                parts.append(Part(lambda p: S.ellipsoid(p, mc, mrad), mz, k=r * .12, spec=.15, rough=.7, tex="fur"))
            nc = mc + np.array([0, mrad[1] * .55, -mrad[2] * .82])
            nr = r * (.12 + (.04 if sn > .1 else 0))
            parts.append(Part(lambda p: S.ellipsoid(p, nc, np.array([nr * 1.25, nr * .8, nr * .8])), tuple(lk["nose_col"]), spec=.9, rough=.12))
            mouth_at = mc + np.array([0, -mrad[1] * .35, -mrad[2] * .72])
        if lk.get("trunk"):
            tp = [mc + np.array([0, 0, -mrad[2] * .6]), mc + np.array([0, -r * .7, -r * .55]), mc + np.array([0, -r * 1.35, -r * .5]),
                  mc + np.array([0, -r * 1.6, -r * .8])]
            parts.append(Part(lambda p: chain(p, tp, [r * .22, r * .18, r * .15, r * .13]), _dk(fur, .95), spec=.12, rough=.8))
        if lk.get("horns"):
            hn = [(c + np.array([s * a[0] * .45, a[1] * .75, 0]), c + np.array([s * a[0] * .8, a[1] * 1.35, r * .1])) for s in (-1, 1)]
            parts.append(Part(lambda p: np.minimum.reduce([rcone(p, b_, t_, r * .12, r * .03) for b_, t_ in hn]), (235, 222, 190), spec=.4, rough=.4))
    elif kind == "primate":
        mz = tuple(lk.get("muzzle") or _lt(fur, .45))
        for s in (-1, 1):
            paint(lambda p, s=s: S.sphere(p, on_face(s * sep, ey), r * .42), mz)
        mc = on_face(0, -r * .38, -r * .1)
        parts.append(Part(lambda p: S.ellipsoid(p, mc, np.array([r * .55, r * .42, r * .35])), mz, k=r * .1, spec=.15, rough=.7))
        nos = [mc + np.array([s * r * .08, r * .12, -r * .33]) for s in (-1, 1)]
        parts.append(Part(lambda p: np.minimum(S.sphere(p, nos[0], r * .05), S.sphere(p, nos[1], r * .05)), tuple(lk["nose_col"])))
        mouth_at = mc + np.array([0, -r * .1, -r * .34])
    elif kind == "bird":
        bc = tuple(lk.get("beak") or (240, 170, 50))
        b0 = on_face(0, -r * (.05 if lk.get("face_disc") else .12), -r * .1)
        if lk.get("beak_shape") == "flat":
            bt = b0 + np.array([0, -r * .1, -r * .55])
            parts.append(Part(flat_rcone(b0, bt, r * .3, r * .22, .5) if False else (lambda p: S.ellipsoid(p, (b0 + bt) / 2, np.array([r * .38, r * .14, r * .34]))),
                              bc, spec=.4, rough=.4))
            mouth_at = bt + np.array([0, -r * .05, 0])
        else:
            bt = b0 + np.array([0, -r * .3, -r * .35])
            parts.append(Part(lambda p: rcone(p, b0, bt, r * .2, r * .03), bc, spec=.4, rough=.4))
            mouth_at = b0 + np.array([0, -r * .18, -r * .2])
    elif kind == "frog":
        mouth_at = on_face(0, -r * .1, 0)
    else:
        mc = on_face(0, -r * .35, -r * .1)
        parts.append(Part(lambda p: S.ellipsoid(p, mc, np.array([r * .6, r * .4, r * .4])), _lt(fur, .3), k=r * .1, spec=.2, rough=.6))
        mouth_at = mc + np.array([0, -r * .15, -r * .38])
    H.mouth = mouth_at
    # mouth
    m = np.asarray(mouth_at, float)
    mw = r * (.26 if kind != "frog" else .6)
    mo, tongue, teeth = [], [], []
    if kind == "bird":
        if ex in ("laughing", "surprised", "scared", "crying", "happy", "winking"):
            mo.append(lambda p: S.ellipsoid(p, m, np.array([r * .14, r * .1, r * .08])))
    elif ex in ("happy", "winking", "laughing"):
        k_ = 1.3 if ex == "laughing" else 1.0
        mo.append(lambda p: np.maximum(S.ellipsoid(p, m + np.array([0, 0, 0]), np.array([mw * k_, mw * .8 * k_, r * .12])), p[:, 1] - m[1] - mw * .05))
        tongue.append(lambda p: S.ellipsoid(p, m + np.array([0, -mw * .5 * k_, -r * .03]), np.array([mw * .5 * k_, mw * .3 * k_, r * .08])))
    elif ex in ("surprised", "sleepy"):
        k_ = .45 if ex == "surprised" else .3
        mo.append(lambda p: S.ellipsoid(p, m + np.array([0, -mw * .3, 0]), np.array([mw * k_, mw * k_ * 1.25, r * .1])))
    elif ex == "crying":
        mo.append(lambda p: S.ellipsoid(p, m + np.array([0, -mw * .2, 0]), np.array([mw * .8, mw * .5, r * .1])))
    elif ex == "angry":
        mo.append(lambda p: S.ellipsoid(p, m + np.array([0, -mw * .1, 0]), np.array([mw * .9, mw * .38, r * .1])))
        teeth.append(lambda p: S.capsule(p, m + np.array([-mw * .6, 0, -r * .07]), m + np.array([mw * .6, 0, -r * .07]), mw * .14))
    elif ex == "sad":
        pts = [m + np.array([math.cos(t) * mw * .8, math.sin(t) * mw * .45 - mw * .2, -r * .06]) for t in np.linspace(.2, math.pi - .2, 5)]
        mo.append(lambda p, pts=pts: chain(p, pts, [r * .035] * 5))
    elif ex == "scared":
        pts = [m + np.array([-mw + 2 * mw * i / 5, (mw * .15 if i % 2 else -mw * .05) - mw * .2, -r * .06]) for i in range(6)]
        mo.append(lambda p, pts=pts: chain(p, pts, [r * .035] * 6))
    else:
        if kind == "frog":
            pts = [m + np.array([math.cos(t) * mw, -math.sin(t) * mw * .3, -r * .04]) for t in np.linspace(.15, math.pi - .15, 7)]
            mo.append(lambda p, pts=pts: chain(p, pts, [r * .04] * 7))
        else:
            for s in (-1, 1):
                pts = [m + np.array([s * mw * .38 + math.cos(t) * mw * .4, -math.sin(t) * mw * .35, -r * .05]) for t in np.linspace(.1, math.pi - .1, 4)]
                mo.append(lambda p, pts=pts: chain(p, pts, [r * .03] * 4))
    if mo:
        parts.append(Part(_U(mo), MOUTH if ex not in ("sad", "scared", "neutral") else INK, spec=.4, rough=.4))
    if tongue:
        parts.append(Part(_U(tongue), TONGUE, spec=.4, rough=.4))
    if teeth:
        parts.append(Part(_U(teeth), WHITE, spec=.6, rough=.3))
    # cheeks, tears, symbols
    if ex in ("happy", "laughing", "winking") or (chibi and ex in ("neutral", "sleepy")):
        bl = [on_face(s * a[0] * .6, -r * .3) for s in (-1, 1)]
        paint(lambda p: np.minimum(S.sphere(p, bl[0], r * .17), S.sphere(p, bl[1], r * .17)), BLUSH)
    if ex == "crying":
        tr = [(e + np.array([0, -er * .8, -er * .2]), on_face(s * sep * 1.15, -r * .75, r * .02)) for s, e in zip((-1, 1), eyes_c)]
        parts.append(Part(lambda p: np.minimum.reduce([S.capsule(p, t0, t1, er * .3) for t0, t1 in tr]), TEAR, spec=1, rough=.05))
    if ex == "angry":
        am = on_face(-a[0] * .55, a[1] * .55, r * .02)
        arms_ = [(am + np.array([math.cos(t) * r * .06, math.sin(t) * r * .06, 0]), am + np.array([math.cos(t) * r * .17, math.sin(t) * r * .17, 0]))
                 for t in (math.pi / 4, 3 * math.pi / 4, 5 * math.pi / 4, 7 * math.pi / 4)]
        parts.append(Part(lambda p: np.minimum.reduce([S.capsule(p, u0, u1, r * .045) for u0, u1 in arms_]), (225, 40, 45), spec=.3, rough=.5))
    if ex == "scared":
        sd = on_face(-a[0] * .8, a[1] * .3, r * .05)
        parts.append(Part(lambda p: S.smin(S.sphere(p, sd, r * .09), S.capsule(p, sd, sd + np.array([0, r * .2, 0]), r * .02), r * .05),
                          TEAR, spec=1, rough=.05))
    H.ear_top = H.top + (r * .7 * es if ek in ("pointed",) else r * 1.2 * es if ek == "long" else r * .2 if ek == "round" else 0)
    return parts, H


# ---------------------------------------------------------------- wearables on head anchors
def hat_parts(style, col, c, rx, ry, rz, top, f=1):
    """a hat in the head frame: head centre c, radii, crown y `top`; faces -z"""
    c = np.asarray(c, float)
    DEF = {"top": (32, 30, 36), "party": (235, 70, 120), "cap": (210, 50, 45), "beanie": (60, 120, 200), "santa": (210, 35, 40),
           "bowler": (40, 36, 34), "fedora": (110, 85, 65), "grad": (30, 30, 36), "beret": (180, 40, 50), "sombrero": (220, 190, 110),
           "sailor": (250, 250, 250), "helmet": (210, 40, 35), "wizard": (60, 60, 170), "witch": (40, 34, 50), "crown": GOLD,
           "tiara": GOLD, "chef": (250, 250, 248), "pirate": (35, 30, 34), "cowboy": (140, 90, 50), "straw": (232, 200, 115),
           "nurse": (250, 250, 250), "headband": (220, 40, 45)}
    col = tuple(col) if col else DEF.get(style, (110, 85, 65))
    x0, z0 = c[0], c[2]
    yb = top - ry * .2         # the hat's base sits down over the crown
    P = []
    hatp = lambda fn, cc=None, **kw: P.append(Part(fn, cc or col, spec=kw.get("spec", .25), rough=kw.get("rough", .6), tex=kw.get("tex"), pat=kw.get("pat")))
    band_c = (200, 40, 50) if _lum(col) < 120 else _dk(col, .55)
    if style == "top":
        hatp(_U([disc((x0, yb + ry * .6, z0), rx * .68, ry * .62, ry * .04), disc((x0, yb + ry * .02, z0), rx * 1.25, ry * .03, ry * .02)]), spec=.35, rough=.4)
        hatp(disc((x0, yb + ry * .16, z0), rx * .69, ry * .12), band_c)
    elif style == "party":
        tip = np.array([x0, yb + ry * 1.55, z0])
        hatp(lambda p: S.cone(p, np.array([x0, yb - ry * .05, z0]), rx * .58, ry * 1.6), pat=("bands", (250, 225, 80) if _lum(col) < 200 else (80, 150, 230), 1.0 / max(ry, .01) * .06))
        hatp(lambda p: S.sphere(p, tip, ry * .16), (250, 225, 80) if _lum(col) < 200 else (80, 150, 230))
    elif style == "cap":
        y0 = c[1] + ry * .42
        hatp(lambda p: np.maximum(S.ellipsoid(p, np.array([x0, y0, z0]), np.array([rx * 1.04, ry * .85, rz * 1.04])), y0 - p[:, 1]))
        hatp(lambda p: S.rbox(p, np.array([x0, y0 + ry * .02, z0 - rz * 1.1]), (rx * .58, ry * .035, rz * .5), ry * .03), _dk(col, .75))
        hatp(lambda p: S.sphere(p, np.array([x0, y0 + ry * .85, z0]), ry * .08), _dk(col, .7))
    elif style in ("beanie", "santa"):
        y0 = c[1] + ry * .3
        hatp(lambda p: np.maximum(S.ellipsoid(p, np.array([x0, y0, z0]), np.array([rx * 1.06, ry * 1.0, rz * 1.06])), y0 - p[:, 1]), tex="fur")
        rimc = WHITE if style == "santa" else _dk(col, .8)
        hatp(lambda p: S.torus(p, np.array([x0, y0 + ry * .05, z0]), rx * 1.02, ry * (.16 if style == "santa" else .12)), rimc, tex="fur")
        if style == "santa":
            tp = [np.array([x0, y0 + ry * .8, z0]), np.array([x0, y0 + ry * 1.3, z0 + rz * .4]), np.array([x0 - f * rx * .5, y0 + ry * 1.1, z0 + rz * 1.0])]
            hatp(lambda p: chain(p, tp, [rx * .55, ry * .3, ry * .08]))
            hatp(lambda p: S.sphere(p, tp[-1], ry * .2), WHITE, tex="fur")
        else:
            hatp(lambda p: S.sphere(p, np.array([x0, y0 + ry * 1.08, z0]), ry * .22), _lt(col, .5), tex="fur")
    elif style in ("bowler", "fedora"):
        y0 = yb + ry * .05
        hatp(lambda p: np.maximum(S.ellipsoid(p, np.array([x0, y0, z0]), np.array([rx * .85, ry * .85, rz * .85])), y0 - p[:, 1]))
        hatp(disc((x0, y0 + ry * .02, z0), rx * (1.4 if style == "fedora" else 1.15), ry * .03, ry * .02), _dk(col, .9))
        hatp(disc((x0, y0 + ry * .14, z0), rx * .86, ry * .1), _dk(col, .45))
    elif style == "grad":
        hatp(disc((x0, yb + ry * .2, z0), rx * .8, ry * .25))
        R45 = rot_axis("y", 45)
        hatp(lambda p: S.rbox((p - np.array([x0, yb + ry * .5, z0])) @ R45, np.zeros(3), (rx * .95, ry * .04, rx * .95), ry * .02))
        hatp(lambda p: S.capsule(p, np.array([x0, yb + ry * .55, z0]), np.array([x0 + f * rx * .9, yb + ry * .1, z0 - rz * .3]), ry * .03), GOLD)
    elif style == "beret":
        R_ = rot_axis("z", -f * 12)
        hatp(lambda p: S.ellipsoid((p - np.array([x0 - f * rx * .1, top + ry * .05, z0])) @ R_, np.zeros(3), np.array([rx * 1.1, ry * .32, rz * 1.05])))
    elif style == "sombrero":
        hatp(disc((x0, yb, z0), rx * 2.2, ry * .04, ry * .03))
        hatp(lambda p: np.maximum(S.ellipsoid(p, np.array([x0, yb, z0]), np.array([rx * .75, ry * 1.25, rz * .75])), yb - p[:, 1]))
        hatp(disc((x0, yb + ry * .15, z0), rx * .72, ry * .08), (200, 50, 50))
    elif style == "sailor":
        hatp(disc((x0, yb + ry * .2, z0), rx * .95, ry * .25, ry * .1))
        hatp(disc((x0, yb + ry * .03, z0), rx * .97, ry * .08), (40, 50, 110))
    elif style == "helmet":
        y0 = c[1] + ry * .1
        hatp(lambda p: np.maximum(S.ellipsoid(p, np.array([x0, y0, z0]), np.array([rx * 1.12, ry * 1.08, rz * 1.12])), y0 - p[:, 1]), spec=.6, rough=.25)
        hatp(disc((x0, y0, z0), rx * 1.3, ry * .04, ry * .03), _dk(col, .8), spec=.6, rough=.25)
    elif style in ("wizard", "witch"):
        hatp(disc((x0, yb, z0), rx * 1.6, ry * .035, ry * .03))
        tp = [np.array([x0, yb, z0]), np.array([x0, yb + ry * 1.0, z0 + rz * .1]), np.array([x0 - f * rx * .25, yb + ry * 1.7, z0 + rz * .45]),
              np.array([x0 - f * rx * .6, yb + ry * 2.1, z0 + rz * .7])]
        hatp(lambda p: chain(p, tp, [rx * .66, rx * .38, ry * .14, ry * .03]))
        if style == "wizard":
            hatp(lambda p: S.sphere(p, np.array([x0, yb + ry * .7, z0 - rz * .56]), ry * .12), (250, 225, 80), spec=.6, rough=.3)
        else:
            hatp(disc((x0, yb + ry * .12, z0), rx * .67, ry * .1), (140, 70, 170))
    elif style in ("crown", "tiara"):
        k = 1.0 if style == "crown" else .7
        rr = rx * .72
        hatp(lambda p: np.maximum(S.cylinder(p, np.array([x0, yb + ry * .18 * k, z0]), rr, ry * .18 * k), -S.cylinder(p, np.array([x0, yb + ry * .18 * k, z0]), rr * .85, ry)),
             spec=.9, rough=.18)
        pts = [(np.array([x0 + math.sin(t) * rr * .93, yb + ry * .3 * k, z0 - math.cos(t) * rr * .93]),
                np.array([x0 + math.sin(t) * rr * 1.0, yb + ry * (.95 if style == "crown" else .65) * k, z0 - math.cos(t) * rr * 1.0]))
               for t in np.linspace(-math.pi * .8, math.pi * .8, 5 if style == "crown" else 3)]
        hatp(lambda p: np.minimum.reduce([rcone(p, b_, t_, rx * .13 * k, rx * .03) for b_, t_ in pts]), spec=.9, rough=.18)
        hatp(lambda p: S.sphere(p, np.array([x0, yb + ry * .2 * k, z0 - rr * 1.02]), ry * .1 * k), (220, 30, 50), spec=1, rough=.05)
    elif style == "chef":
        hatp(disc((x0, yb + ry * .3, z0), rx * .78, ry * .32, ry * .05))
        puffs = [np.array([x0 + dx * rx, yb + ry * (.95 + dy), z0 + dz * rz]) for dx, dy, dz in ((-.45, 0, 0), (.45, 0, 0), (0, .12, -.3), (0, .15, .3), (0, .3, 0))]
        hatp(lambda p: np.minimum.reduce([S.sphere(p, q, rx * .55) for q in puffs]))
    elif style == "pirate":
        hatp(lambda p: np.maximum(S.ellipsoid(p, np.array([x0, yb, z0]), np.array([rx * .8, ry * .7, rz * .8])), yb - p[:, 1]))
        for s in (-1, 1):
            hatp(lambda p, s=s: S.ellipsoid(p, np.array([x0 + s * rx * .75, yb + ry * .25, z0]), np.array([rx * .45, ry * .45, rz * .8])))
        hatp(lambda p: S.sphere(p, np.array([x0, yb + ry * .35, z0 - rz * .8]), ry * .12), WHITE)
    elif style == "cowboy":
        hatp(lambda p: np.maximum(S.ellipsoid(p, np.array([x0, yb, z0]), np.array([rx * .8, ry * .95, rz * .75])), yb - p[:, 1]))
        for s in (-1, 1):
            hatp(lambda p, s=s: S.ellipsoid(p, np.array([x0 + s * rx * 1.3, yb + ry * .18, z0]), np.array([rx * .55, ry * .08, rz * .9])))
        hatp(disc((x0, yb, z0), rx * 1.3, ry * .035, ry * .03))
        hatp(disc((x0, yb + ry * .12, z0), rx * .8, ry * .09), _dk(col, .5))
    elif style == "straw":
        hatp(disc((x0, yb, z0), rx * 1.85, ry * .035, ry * .03))
        hatp(lambda p: np.maximum(S.ellipsoid(p, np.array([x0, yb, z0]), np.array([rx * .8, ry * .65, rz * .8])), yb - p[:, 1]))
        hatp(disc((x0, yb + ry * .1, z0), rx * .79, ry * .08), (190, 50, 45))
    elif style == "nurse":
        hatp(lambda p: S.rbox(p, np.array([x0, yb + ry * .2, z0 - rz * .3]), (rx * .55, ry * .22, rz * .35), ry * .05))
        hatp(lambda p: np.minimum(S.capsule(p, np.array([x0, yb + ry * .1, z0 - rz * .66]), np.array([x0, yb + ry * .32, z0 - rz * .66]), ry * .04),
                                  S.capsule(p, np.array([x0 - rx * .1, yb + ry * .21, z0 - rz * .66]), np.array([x0 + rx * .1, yb + ry * .21, z0 - rz * .66]), ry * .04)),
             (215, 35, 40))
    elif style == "headband":
        hatp(lambda p: S.torus(p, np.array([x0, c[1] + ry * .45, z0]), rx * .92, ry * .09))
    else:
        return hat_parts("fedora", col, c, rx, ry, rz, top, f)
    return P


def glasses_parts(style, col, eyes_c, er, rx, side_z):
    fr = tuple(col) if col else ((30, 28, 32) if style == "sun" else (60, 50, 50))
    R_ = er * 1.45
    e0, e1 = [np.asarray(e, float) + np.array([0, 0, -er * .55]) for e in eyes_c]
    if style == "monocle":
        return [Part(_U([ring_xy(e1, R_ * .85, er * .14), lambda p: S.capsule(p, e1 + np.array([R_ * .6, -R_ * .6, 0]),
                                                                              e1 + np.array([R_ * 1.0, -R_ * 2.6, er * 1.5]), er * .06)]),
                     GOLD, spec=.9, rough=.2),
                Part(lambda p: S.ellipsoid(p, e1, np.array([R_ * .8, R_ * .8, er * .06])), (210, 225, 240), spec=1.0, rough=.03, glass=1.0)]
    tk = er * .3
    # rule: glasses read as glasses (not as big eyes) by their frame: a thick top bar across both lenses, the bridge,
    # rims, and arms going back to the ears; sunglasses add dark lenses with a sky highlight
    rings = [ring_xy(e0, R_, tk), ring_xy(e1, R_, tk),
             lambda p: S.capsule(p, e0 + np.array([-R_ * 1.05, R_ * .55, -er * .05]), e1 + np.array([R_ * 1.05, R_ * .55, -er * .05]), tk * 1.25),
             lambda p: S.capsule(p, e0 + np.array([R_, er * .2, 0]), e1 + np.array([-R_, er * .2, 0]), tk)]
    for e, s in ((e0, -1), (e1, 1)):
        rings.append(lambda p, e=e, s=s: S.capsule(p, e + np.array([s * R_ * 1.05, R_ * .5, 0]), np.array([e[0] + s * (R_ + er * .5), e[1] + er * .5, side_z]), tk * .8))
    P = [Part(_U(rings), fr if style == "sun" or col else (35, 30, 34), spec=.7, rough=.25)]
    if style == "sun":
        P.append(Part(lambda p: np.minimum(S.ellipsoid(p, e0, np.array([R_ * 1.05, R_ * .85, er * .22])), S.ellipsoid(p, e1, np.array([R_ * 1.05, R_ * .85, er * .22]))),
                      (22, 24, 34), spec=.8, rough=.12))
    else:
        P.append(Part(lambda p: np.minimum(S.ellipsoid(p, e0, np.array([R_, R_, er * .08])), S.ellipsoid(p, e1, np.array([R_, R_, er * .08]))),
                      (215, 228, 240), spec=1.0, rough=.03, glass=1.0))
    return P


def headphones_parts(col, c, rx, ry):
    col = tuple(col) if col else (40, 40, 48)
    c = np.asarray(c, float)
    band = lambda p: np.maximum(ring_xy(c, rx * 1.08, ry * .07)(p[:, [0, 1, 2]] * np.array([1, 1, 1])), c[1] + ry * .1 - p[:, 1])
    cups = [np.array([c[0] + s * rx * 1.02, c[1] + ry * .05, c[2]]) for s in (-1, 1)]
    return [Part(lambda p: np.minimum(band(p), np.minimum(S.cylinder(p[:, [1, 0, 2]], cups[0][[1, 0, 2]], ry * .32, rx * .12, rx * .05),
                                                          S.cylinder(p[:, [1, 0, 2]], cups[1][[1, 0, 2]], ry * .32, rx * .12, rx * .05))),
                 col, spec=.6, rough=.3)]


def head_wear(wear, H, f=1, person=False):
    """hats / glasses / headphones for a head with anchors H (from head3d, or built for a person)"""
    P = []
    for wi in wear or []:
        it = wi["item"]
        if it == "hat":
            P += hat_parts(wi.get("style") or "fedora", wi.get("color"), H.c, H.a[0], H.a[1], H.a[2], H.top, f)
        elif it == "glasses" and getattr(H, "eyes", None):
            P += glasses_parts(wi.get("style"), wi.get("color"), H.eyes, H.er, H.a[0], H.c[2] + H.a[2] * .2)
        elif it == "headphones":
            P += headphones_parts(wi.get("color"), H.c, H.a[0], H.a[1])
    return P


# ---------------------------------------------------------------- wearables on body anchors
def _on(name):
    import os
    ev = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
    return ev.get(name, "1") != "0"


def _cape2():
    import os
    ev = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
    return ev.get("cape2", "1") != "0"


def body_wear(wear, B, f=1):
    """neckwear / cape / backpack / apron with body anchors B: neck (front point), neck_r, chest_z (front surface z
    at mid chest), back_z, sh_y (shoulder y), sw (shoulder half width), hip_y, ground (y), torso (SDF or None)"""
    P = []
    N = np.asarray(B["neck"], float)
    nr = B["neck_r"]
    for wi in wear or []:
        it = wi["item"]
        col = tuple(wi["color"]) if wi.get("color") else None
        if it == "bowtie":
            c = col or (200, 35, 45)
            k = N + np.array([0, 0, -nr * .15])
            s_ = nr * .75
            wings = [flat_rcone(k, k + np.array([sg * s_ * 1.2, 0, 0]), s_ * .25, s_ * .55, .4) for sg in (-1, 1)]
            P.append(Part(_U(wings + [lambda p: S.sphere(p, k + np.array([0, 0, -s_ * .1]), s_ * .28)]), c, spec=.4, rough=.4))
        elif it == "tie":
            c = col or (190, 35, 45)
            L_ = (B["sh_y"] - B["hip_y"]) * .72
            z = B["chest_z"] - nr * .12
            P.append(Part(lambda p: np.minimum(S.ellipsoid(p, N + np.array([0, -nr * .1, -nr * .2]), np.array([nr * .3, nr * .25, nr * .22])),
                                               rcone(p, N + np.array([0, -nr * .25, z - N[2]]), np.array([N[0], N[1] - L_, z]), nr * .2, nr * .32) * 1.0),
                          c, spec=.4, rough=.4))
        elif it == "scarf":
            c = col or (200, 45, 45)
            nc = np.array([N[0], N[1] - nr * .1, (N[2] + B["back_z"]) * .5 if "neck_c" not in B else B["neck_c"][2]])
            Rn = abs(N[2] - nc[2]) + nr * .1
            tail = [N + np.array([f * nr * .5, -nr * .2, -nr * .2]), N + np.array([f * nr * .7, -(B["sh_y"] - B["hip_y"]) * .55, -nr * .25])]
            P.append(Part(lambda p: np.minimum(S.torus(p, nc, Rn, nr * .38) if True else 0,
                                               flat_rcone(tail[0], tail[1], nr * .35, nr * .4, .35)(p)), c, k=nr * .2, spec=.15, rough=.8, tex="fur"))
        elif it == "cape":
            from pydraw.characters import cape_default
            c = col or cape_default(B.get("fur"))
            y1, y0 = B["sh_y"], B["ground"] + (B["sh_y"] - B["ground"]) * .06
            zb, sw = B["back_z"], B["sw"]

            def cape(p, y1=y1, y0=y0, zb=zb, sw=sw):
                t = np.clip((y1 - p[:, 1]) / max(y1 - y0, 1e-3), 0, 1)
                zc = zb + sw * .1 + t * sw * .55
                w = sw * (1.05 + t * .9)
                d = np.maximum(np.abs(p[:, 2] - zc) - sw * .05, np.abs(p[:, 0]) - w)
                d = np.maximum(d, np.maximum(p[:, 1] - y1, y0 - p[:, 1]))
                return d * .8

            if _cape2():
                # rule (night, cape2): the cape flares well past the body (seen from the front it frames both sides),
                # billows back, ripples in vertical folds and its hem is scalloped and lifts at the far corners
                H_ = max(y1 - y0, 1e-3)
                fw = max(sw, B.get("body_w", sw))

                def cape(p, y1=y1, y0=y0, zb=zb, sw=sw, H_=H_, fw=fw):
                    t = np.clip((y1 - p[:, 1]) / H_, 0, 1)
                    zc = zb + sw * .12 + t * t * fw * .9 + np.sin(p[:, 0] / max(fw, 1e-3) * 4.2) * fw * .09 * t
                    w = sw * 1.0 + t * (fw * 1.6 - sw * .3)
                    hem = y0 + H_ * (.04 * np.abs(np.sin(p[:, 0] / max(fw, 1e-3) * 2.4)) + .1 * (np.abs(p[:, 0]) / max(fw * 1.9, 1e-3)) ** 2)
                    d = np.maximum(np.abs(p[:, 2] - zc) - sw * .05, np.abs(p[:, 0]) - w)
                    d = np.maximum(d, np.maximum(p[:, 1] - y1, hem - p[:, 1]))
                    return d * .55
            P.append(Part(cape, c, spec=.25, rough=.55))
            P.append(Part(lambda p: S.torus(p, np.array([N[0], B["sh_y"] + nr * .1, (N[2] + zb) * .5]), abs(zb - N[2]) * .5 + nr * .2, nr * .2), _dk(c, .8),
                          spec=.25, rough=.55))
        elif it == "backpack":
            c = col or (200, 80, 50)
            hh = (B["sh_y"] - B["hip_y"]) * .42
            bc = np.array([0, B["sh_y"] - hh * 1.1, B["back_z"] + B["sw"] * .32])
            P.append(Part(lambda p: S.rbox(p, bc, (B["sw"] * .78, hh, B["sw"] * .34), B["sw"] * .18), c, spec=.3, rough=.6))
            P.append(Part(lambda p: S.rbox(p, bc + np.array([0, -hh * .45, B["sw"] * .3]), (B["sw"] * .55, hh * .38, B["sw"] * .12), B["sw"] * .08),
                          _dk(c, .85), spec=.3, rough=.6))
            straps = [(np.array([sg * B["sw"] * .55, B["sh_y"] + B["sw"] * .05, (B["chest_z"] + B["back_z"]) * .5]),
                       np.array([sg * B["sw"] * .5, B["sh_y"] - hh * 1.5, B["chest_z"] - B["sw"] * .05])) for sg in (-1, 1)]
            P.append(Part(lambda p: np.minimum.reduce([S.capsule(p, s0, s1, B["sw"] * .07) for s0, s1 in straps]), _dk(c, .7), spec=.3, rough=.6))
        elif it == "apron" and B.get("torso") is not None:
            c = col or (250, 250, 248)
            tor = B["torso"]
            yt, yb = B["sh_y"] - (B["sh_y"] - B["hip_y"]) * .25, B["hip_y"] - (B["sh_y"] - B["hip_y"]) * .45
            front = lambda p: np.maximum(np.maximum(p[:, 1] - yt, yb - p[:, 1]), np.maximum(np.abs(p[:, 0]) - B["sw"] * .62, p[:, 2] - (B["chest_z"] + B["sw"] * .25)))
            P.append(Part(lambda p: np.maximum(tor(p) - B["sw"] * .05, front(p)), c, spec=.2, rough=.7))
            skirt_z = B.get("skirt_z", B["chest_z"])
            P.append(Part(lambda p: S.rbox(p, np.array([0, (B["hip_y"] + yb) * .5, skirt_z - B["sw"] * .05]), (B["sw"] * .62, (B["hip_y"] - yb) * .5 + B["sw"] * .05, B["sw"] * .04), B["sw"] * .03),
                          c, spec=.2, rough=.7))
            P.append(Part(lambda p: S.torus(p, np.array([0, B["hip_y"] + (B["sh_y"] - B["hip_y"]) * .1, (B["chest_z"] + B["back_z"]) * .5]),
                                            abs(B["back_z"] - B["chest_z"]) * .5 + B["sw"] * .05, B["sw"] * .04), _dk(c, .85), spec=.2, rough=.7))
    return P


# ---------------------------------------------------------------- tails
def tail3d(lk, root, expr, U, f=1):
    """a tail from `root` (behind the body, +z) that follows the mood"""
    kind = lk.get("tail")
    ln = max(.2, float(lk.get("tail_len") or .3))
    tc = tuple(lk.get("tail_col") or lk["fur"])
    if kind in ("none", None) or ln <= .02:
        return []
    root = np.asarray(root, float)
    up = {"happy": 1.0, "laughing": 1.0, "winking": .8, "sad": -.7, "crying": -.7, "scared": -.9, "angry": .5, "surprised": .7}.get(expr, .4)
    if kind == "stub":
        return [Part(lambda p: S.sphere(p, root + np.array([0, 0, U * .05]), U * .07), tc if not lk.get("belly") else _lt(tc, .5), spec=.1, rough=.85, tex="fur")]
    if kind == "curly":
        pts = [root + np.array([U * .03 * math.cos(t), U * .03 * math.sin(t) + U * .03, U * .04 + t * U * .006]) for t in np.linspace(0, 5, 7)]
        return [Part(lambda p: chain(p, pts, [U * .014] * 7), _dk(tc, .92), spec=.2, rough=.6)]
    L_ = U * (.2 + ln * .5)
    s = -f
    pts = []
    for i in range(6):
        t = i / 5
        if up >= 0:
            ang = t * (1.0 + .6 * up)
            pts.append(root + np.array([s * L_ * .25 * t, math.sin(ang) * L_ * .8 * t + U * .01, U * .03 + math.cos(ang) * L_ * .55 * t]))
        else:
            pts.append(root + np.array([s * L_ * .7 * t, -root[1] * min(1, t * 2.5) + U * .02 * t, U * .05 + L_ * .3 * t * (1 - t)]))
    if kind == "bushy":
        rs = [U * (.04 + .05 * math.sin(math.pi * min(1, i / 5 * 1.1))) for i in range(6)]
        P = [Part(lambda p: chain(p, pts, rs) + .01 * U * (S.noise3(p / U * 18) - .5), tc, k=U * .02, spec=.1, rough=.85, tex="fur")]
        if lk.get("tail_tip"):
            P.append(Part(lambda p: np.maximum(chain(p, pts, rs) - U * .004, S.sphere(p, pts[-1], rs[-1] * 1.5)), tuple(lk["tail_tip"]), spec=.1, rough=.85))
        if lk.get("tail_rings"):
            P.append(Part(lambda p: np.maximum(chain(p, pts, rs) - U * .004, -(np.sin(np.linalg.norm(p - root, axis=1) / L_ * 18) - .2) * U * .01),
                          tuple(lk["tail_rings"]), spec=.1, rough=.85))
        return P
    r0 = U * (.024 if kind != "thick" else .06)
    rs = [r0 * (1 - .6 * i / 5) if kind == "thick" else r0 for i in range(6)]
    P = [Part(lambda p: chain(p, pts, rs), tc, spec=.12, rough=.8, tex="fur")]
    if kind == "tufted":
        P.append(Part(lambda p: S.sphere(p, pts[-1], U * .04), _dk(tc, .6), spec=.1, rough=.85, tex="fur"))
    return P


# ---------------------------------------------------------------- sitting character (front view)
def sit_model(lk, expr, chibi, wear, f=1, wing_up=False):
    """a sitting animal facing the camera (mammal), an upright egg-bodied bird, or a squatting frog; Model"""
    kind = lk["kind"]
    fur = tuple(lk["fur"])
    hr = .27 if chibi else .21
    P = []
    belly = lk.get("belly") or lk.get("bib") or (_lt(fur, .45) if kind == "mammal" else None)
    pat = ("stripes", lk["stripes"], 1.6) if lk.get("stripes") else ("spots", lk["spots"], 1.2) if lk.get("spots") else None
    if kind == "bird":
        bc = np.array([0, .42, .02])
        body = lambda p: S.ellipsoid(p, bc, np.array([.3, .42, .28]))
        P.append(Part(body, fur, spec=.2, rough=.6))
        if belly:
            P.append(Part(lambda p: np.maximum(body(p) - .004, S.ellipsoid(p, np.array([0, .34, -.22]), np.array([.2, .27, .2]))), tuple(belly), spec=.2, rough=.6))
        up = expr in ("happy", "laughing", "surprised")
        wc = fur if lk.get("belly") == (246, 244, 238) else tuple(lk.get("wing_col") or _dk(fur, .85))
        wings = [flat_rcone(np.array([s * .25, .55, .02]), np.array([s * (.36 if up else .3), (.7 if up else .22), .04]) if not (wing_up and s == f)
                            else np.array([s * .5, .95, -.02]), .09, .04, .5) for s in (-1, 1)]
        P.append(Part(_U(wings), wc, spec=.2, rough=.6))
        feet = [lambda p, s=s: S.ellipsoid(p, np.array([s * .1, .02, -.12]), np.array([.07, .025, .09])) for s in (-1, 1)]
        P.append(Part(_U(feet), (240, 160, 50), spec=.3, rough=.5))
        hc = np.array([0, .76 + (.03 if chibi else 0), -.03])
        hrr = hr * .95
        neck = np.array([0, .62, -.05])
        B = dict(neck=hc + np.array([0, -hrr * .85, -hrr * .45]), neck_r=hrr * .55, chest_z=-.27, back_z=.25, sh_y=.62, sw=.22, hip_y=.18,
                 ground=0.0, torso=body)
    elif kind == "frog":
        bc = np.array([0, .17, .02])
        body = lambda p: S.ellipsoid(p, bc, np.array([.3, .17, .28]))
        P.append(Part(body, fur, spec=.35, rough=.35))
        P.append(Part(lambda p: np.maximum(body(p) - .004, S.ellipsoid(p, np.array([0, .14, -.22]), np.array([.2, .12, .12]))), tuple(belly), spec=.3, rough=.4))
        legs = [lambda p, s=s: S.ellipsoid(p, np.array([s * .3, .1, .06]), np.array([.15, .1, .2])) for s in (-1, 1)]
        legs += [lambda p, s=s: S.capsule(p, np.array([s * .13, .2, -.16]), np.array([s * .15, .03, -.2]), .04) for s in (-1, 1)]
        legs += [lambda p, s=s: S.ellipsoid(p, np.array([s * .17, .015, -.25]), np.array([.08, .02, .06])) for s in (-1, 1)]
        P.append(Part(_U(legs), fur, k=.03, spec=.35, rough=.35))
        hc = np.array([0, .36, -.08])
        hrr = hr * .9
        B = dict(neck=np.array([0, .3, -.3]), neck_r=.1, chest_z=-.29, back_z=.25, sh_y=.32, sw=.2, hip_y=.08, ground=0.0, torso=body)
    else:
        bh = .5 if not chibi else .42
        neck = min(.55, float(lk.get("neck", 0) or 0) * .8) if float(lk.get("neck", 0) or 0) > .3 else 0.0
        bc = np.array([0, bh * .52, .03])
        brad = np.array([.27, bh * .56, .25])
        body = lambda p: S.smin(S.ellipsoid(p, bc, brad), S.ellipsoid(p, np.array([0, bh * .85, -.02]), np.array([.17, .14, .16])), .08)
        haunch = lambda p: np.minimum(S.ellipsoid(p, np.array([-.2, .11, .05]), np.array([.14, .11, .17])),
                                      S.ellipsoid(p, np.array([.2, .11, .05]), np.array([.14, .11, .17])))
        P.append(Part(lambda p: S.smin(body(p), haunch(p), .05), fur, spec=.12, rough=.8, tex="fur", pat=pat))
        if belly:
            P.append(Part(lambda p: np.maximum(body(p) - .004, S.ellipsoid(p, np.array([0, bh * .5, -.2]), np.array([.16, bh * .4, .14]))),
                          tuple(belly), spec=.12, rough=.8, tex="fur"))
        legc = tuple(lk["eye_patch"]) if (lk.get("eye_patch") and not lk.get("mask")) else fur
        legs = [lambda p, s=s: S.capsule(p, np.array([s * .1, bh * .6, -.13]), np.array([s * .1, .05, -.17]), .055) for s in (-1, 1)]
        P.append(Part(_U(legs), legc, k=.02, spec=.12, rough=.8, tex="fur"))
        pc = tuple(lk["hooves"]) if lk.get("hooves") else _lt(legc, .12)
        paws = [lambda p, s=s: S.ellipsoid(p, np.array([s * .1, .035, -.2]), np.array([.065, .036, .075])) for s in (-1, 1)]
        paws += [lambda p, s=s: S.ellipsoid(p, np.array([s * .25, .03, -.07]), np.array([.07, .032, .1])) for s in (-1, 1)]
        bw_ = next((w for w in wear if w.get("item") == "boots"), None)
        if bw_ is not None and _cape2() and _on("outfit2"):
            # rule (night, outfit2): boots on a sitting character = paws in the boot colour + shafts up the front legs
            from pydraw.character2d import _boot_default
            pc = tuple(bw_["color"]) if bw_.get("color") else _boot_default(fur)
            shafts = [lambda p, s=s: S.capsule(p, np.array([s * .1, .14, -.165]), np.array([s * .1, .04, -.18]), .065) for s in (-1, 1)]
            P.append(Part(_U(shafts), pc, spec=.4, rough=.45))
        P.append(Part(_U(paws), pc, spec=.15, rough=.7))
        P += tail3d(lk, np.array([-f * .12, .06, .22]), expr, 1.0, f)
        if lk.get("spikes"):
            sp = []
            for i in range(14):
                t = math.pi * (.05 + .9 * (i % 7) / 6)
                zz = .12 + .1 * (i // 7)
                b_ = np.array([math.cos(t) * .2, bh * .5 + math.sin(t) * bh * .42, zz])
                sp.append((b_, b_ + np.array([math.cos(t) * .16, math.sin(t) * .16, .12])))
            P.append(Part(lambda p: np.minimum.reduce([rcone(p, b_, t_, .05, .008) for b_, t_ in sp]), tuple(lk["spikes"]), spec=.2, rough=.6))
        if neck:
            n0, n1 = np.array([0, bh * .8, -.02]), np.array([0, bh + neck, -.06])
            P.append(Part(lambda p: rcone(p, n0, n1, .1, .075), fur, k=.04, spec=.12, rough=.8, tex="fur", pat=pat))
        hc = np.array([0, bh + hr * .78 + neck, -.04])
        hrr = hr
        if expr in ("sad", "crying", "sleepy"):
            hc = hc + np.array([0, -.03, -.01])
        B = dict(neck=hc + np.array([0, -hrr * .92, -hrr * .5]), neck_r=hrr * .5, chest_z=-.25, back_z=.25, sh_y=bh * .9, sw=.2, hip_y=.15,
                 ground=0.0, torso=body, body_w=.3, fur=fur)
    hp, H = head3d(lk, hc, hrr, expr, chibi)
    P += hp
    # clothes on a sitting body: a coat over the chest and back
    gw = {w["item"]: w for w in wear if w["item"] in ("jacket", "shirt", "vest", "robe", "dress")}
    for k_, wi in gw.items():
        c = tuple(wi["color"]) if wi.get("color") else (90, 120, 190)
        tor = B["torso"]
        P.append(Part(lambda p, tor=tor: np.maximum(tor(p) - .012, p[:, 1] - B["sh_y"] - .04) if True else 0, c, spec=.2, rough=.6))
        break
    P += head_wear(wear, H, f)
    P += body_wear(wear, B, f)
    top = max(H.ear_top, H.top + (hrr * 1.3 if any(w["item"] == "hat" for w in wear) else 0))
    anchors = {"head": (0, H.top, 0), "hand": (f * .12, .1, -.2), "held": (f * .12, .1, -.2), "seat": (0, 0, 0)}
    m = finish_posed(P, max(top, .5), anchors, floor=0.0, max_h=1.6)
    m.front = "-z"
    return m


# ---------------------------------------------------------------- hooks
def anthro_look(it, col):
    from pydraw.characters import look
    lk = look(it.concept, col, getattr(it, "word", ""))
    if col is not None and it.color and getattr(it, "color_explicit", True):
        lk["fur"] = tuple(col)
        lk["tail_col"] = tuple(col)
        if lk.get("kind") != "mammal" or lk.get("ear_col") in (None,):
            lk["ear_col"] = tuple(col)
    return lk


def model_for(it, e, entry, trace):
    """(fn, aspect) for a character instance, or None"""
    at = (e.get("attrs") if e else None) or getattr(it, "attrs", None) or {}
    mode = at.get("char")
    if not mode or it.concept == "person":
        return None
    from .models_person import m_person

    fam = (anthro_look(it, None) or {}).get("kind")
    if mode == "biped" and fam == "bird":
        # rule: a bird character keeps its egg body; its wings are its arms (a raised wing waves)
        def fnb(col, inst=None):
            lk = anthro_look(inst, col)
            f = -1 if getattr(inst, "facing", None) == "left" else 1
            act = at.get("action")
            return sit_model(lk, getattr(inst, "expression", None) or (e or {}).get("expression"), bool(at.get("chibi")),
                             list(at.get("wear") or []), f, wing_up=act in ("wave", "cheer", "point"))
        trace.append("3d: %s is a bird character (egg body, wings for arms)" % it.concept)
        return fnb, .7
    if mode == "biped":
        def fn(col, inst=None):
            inst.char_look = anthro_look(inst, col)
            return m_person(col, inst)
        trace.append("3d: %s is an anthropomorphic character (person skeleton, %s head)" % (it.concept, "chibi" if at.get("chibi") else "species"))
        return fn, .5

    def fn2(col, inst=None):
        lk = anthro_look(inst, col)
        f = -1 if getattr(inst, "facing", None) == "left" else 1
        return sit_model(lk, getattr(inst, "expression", None) or (e or {}).get("expression"), bool(at.get("chibi")), list(at.get("wear") or []), f)
    trace.append("3d: %s is a sitting character facing the camera" % it.concept)
    return fn2, .8


# ---------------------------------------------------------------- person hooks (models_person.m_person)
def person_outfit(lk, wear, default):
    """(top, sleeves, bottom, bkind, full) for an anthro character from its wear list (fur where nothing is worn)"""
    fur = tuple(lk["fur"])
    top, sleeves, bottom, bkind, full = fur, "long", fur, "pants", None
    gw = {w["item"]: w for w in wear or []}
    col = lambda k, d: tuple(gw[k]["color"]) if gw[k].get("color") else d
    if "shirt" in gw:
        top, sleeves = col("shirt", (90, 120, 190)), "short"
    if "vest" in gw:
        top, sleeves = col("vest", (120, 80, 45)), "short"
    if "jacket" in gw:
        top, sleeves = col("jacket", (60, 70, 90)), "long"
        if gw["jacket"].get("style") == "suit":
            full, bottom = "suit", darker(top, .9)
    if "dress" in gw:
        top, bottom, bkind, full = col("dress", (230, 120, 170)), col("dress", (230, 120, 170)), "dress", "dress"
        if gw["dress"].get("style") == "tutu":
            bkind = "tutu"
    if "robe" in gw:
        top, bottom, bkind, full, sleeves = col("robe", (70, 60, 170)), col("robe", (70, 60, 170)), "robe", "robe", "long"
    if "overalls" in gw:
        bottom = col("overalls", (60, 95, 160))
    return top, sleeves, bottom, bkind, full
