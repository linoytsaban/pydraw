"""Characters in the pixel renderer (wave 12): animals drawn as CHARACTERS that face the viewer, with a face that
carries an expression, clothes that fit on body anchors, standing on hind legs with hands when anthropomorphic,
and chibi proportions when cute. Also the wearables overlay for people drawn by people.py.

Hooks (small on purpose): compose.draw calls draw(cv, ctx, inst) instead of the concept's own drawer when
inst.attrs["char"] is set, and wear_person(cv, ctx, inst) after a person is drawn (people.py reports inst.head).

Body plans: "sit" (a sitting animal, front view: haunches, front legs, tail curling round), "biped" (an
anthropomorphic animal: legs, torso, arms, paws that hold things), each for four head kinds read from the species
look (pydraw/characters.look): mammal (ears / snout / markings from the 3D taxon parameters), primate, bird, frog.
Anchors (head top, eyes, neck, chest, back, paw) are where the drawer put them, so every wearable fits any body.
Everything scales with the head, so a face still reads at 12 px. Rules only.
"""
import math
from .shading import lit_ellipse, lit_capsule, mix, scale, clamp
from .characters import look as species_look

INK = (34, 26, 30)
WHITE = (250, 250, 246)
BLUSH = (240, 140, 150)
TEAR = (120, 190, 245)
MOUTH = (110, 34, 44)
TONGUE = (235, 110, 120)
GOLD2 = (225, 180, 60)


def _on(name):
    """night-wave knobs (PYDRAW_EXP name=0 turns a rule off), read at call time"""
    import os
    ev = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
    return ev.get(name, "1") != "0"


def _dk(c, k=.62):
    return (c[0] * k, c[1] * k, c[2] * k * 1.05 + 3)


def _lt(c, k=.5):
    return mix(c, (255, 250, 240), k)


def _lum(c):
    return .3 * c[0] + .59 * c[1] + .11 * c[2]


def _arc(cv, cx, cy, rx, ry, a0, a1, w, col, n=7):
    """a stroked arc (angles in radians, y down)"""
    pts = [(cx + math.cos(a0 + (a1 - a0) * i / n) * rx, cy + math.sin(a0 + (a1 - a0) * i / n) * ry) for i in range(n + 1)]
    for a, b in zip(pts, pts[1:]):
        cv.capsule(a[0], a[1], b[0], b[1], w, col)


def _rot(px, py, cx, cy, a):
    c, s = math.cos(a), math.sin(a)
    return cx + (px - cx) * c - (py - cy) * s, cy + (px - cx) * s + (py - cy) * c


class Rig:
    """what a character drawer reports: head centre / radii, facing, eye line, neck, chest, back, paws"""
    base = None
    cv = None

    def layer(self, k=0.0):
        """rule: face, clothes and each accessory get their own pixel id (base + k): the clean pixel finish clusters
        colours per id, so a pink party hat keeps its own colours instead of merging into the fur bands"""
        if self.cv is not None and self.base is not None:
            self.cv.cur_id = self.base + k


SUB = {"face": .1, "clothes": .2, "back": .15, "hat": .3, "headphones": .35, "neck": .4, "glasses": .5}


# ---------------------------------------------------------------- faces
def face(cv, L, R, lk, expr, chibi, fur):
    """eyes, brows, mouth, cheeks, tears for an expression on a front-facing head (R.hx, R.hy, R.rx, R.ry)"""
    hx, hy, rx, ry, f = R.hx, R.hy, R.rx, R.ry, R.f
    kind = lk["kind"]
    w = max(.55, ry * .075)
    er = ry * (.2 if chibi else .16) * (1.15 if kind == "bird" and lk.get("face_disc") else 1.0)
    fx = hx + f * rx * .1
    sep = rx * (.4 if kind != "frog" else .55)
    ey = hy - ry * (.02 if kind != "frog" else .62)
    if kind == "bird" and lk.get("face_disc"):
        sep, ey = rx * .42, hy - ry * .08
    eyes = [(fx - sep, ey), (fx + sep, ey)]
    R.eyes = eyes
    R.er = er
    R.layer(SUB["face"])
    lid = _dk(fur, .8) if kind != "frog" else fur
    if _lum(fur) < 75 and not lk.get("eye_patch"):
        lid = _lt(fur, .32)
    dark = INK if _lum(fur) > 70 else (235, 230, 225)
    ink = INK if _lum(fur) > 75 else (238, 232, 225)   # rule: strokes on dark fur are light, or the face disappears
    if _lum(fur) < 75 and not lk.get("eye_patch"):
        for ex_, ey_ in eyes:   # rule: dark fur gets a lighter eye socket so the eye reads
            cv.ellipse(ex_, ey_, er * 1.35, er * 1.45, _lt(fur, .32))
    if kind == "frog":
        for ex_, ey_ in eyes:   # rule: a frog's eyes sit on bumps on top of its head
            lit_ellipse(cv, L, ex_, ey_ + er * .1, er * 1.55, er * 1.45, fur)
    if lk.get("eye_patch") and kind != "frog":
        for s, (ex_, ey_) in zip((-1, 1), eyes):   # panda / raccoon patches, tilted down-outward
            cv.ellipse(ex_ + s * er * .2, ey_ + er * .25, er * 1.7, er * 1.35, lk["eye_patch"], rot=s * .5)
    near = 1 if f > 0 else 0   # the eye on the facing side winks

    bg = lk["eye_patch"] if lk.get("eye_patch") else fur
    dark_bg = _lum(bg) < 75
    ink2 = (238, 232, 225) if (lk.get("eye_patch") and dark_bg) else INK

    def open_eye(ex_, ey_, big=1.0, pupil=1.0, white=False):
        if white or kind == "frog" or (dark_bg and lk.get("eye_patch")):
            cv.ellipse(ex_, ey_, er * 1.1 * big, er * 1.25 * big, WHITE)
            cv.ellipse(ex_ + f * er * .15, ey_ + er * .1, er * .62 * pupil, er * .8 * pupil, INK)
        else:
            iris = lk.get("iris") or INK
            cv.ellipse(ex_, ey_, er * .82 * big, er * big, INK)
            if er * big > 2.6 and iris != INK:
                cv.ellipse(ex_, ey_ + er * .12, er * .55 * big, er * .68 * big, mix(iris, INK, .25))
                cv.ellipse(ex_, ey_ + er * .12, er * .3 * big, er * .42 * big, INK)
        hl = max(.55, er * .32 * big)
        cv.ellipse(ex_ - er * .28 * big, ey_ - er * .38 * big, hl, hl, WHITE)
        if er * big > 3.5:
            cv.ellipse(ex_ + er * .3 * big, ey_ + er * .35 * big, hl * .5, hl * .5, WHITE)

    def closed_happy(ex_, ey_):   # ^ arc
        _arc(cv, ex_, ey_ + er * .55, er * 1.0, er * 1.0, math.pi * 1.12, math.pi * 1.88, max(w, er * .28), ink2)

    def closed_flat(ex_, ey_, sag=.25):
        _arc(cv, ex_, ey_ - er * .2, er * 1.0, er * .7 * sag * 4, math.pi * .12, math.pi * .88, max(w, er * .26), ink2)
    if lk.get("eye_patch") and not lk.get("mask"):
        pass

    ex = expr or "neutral"
    if ex in ("happy",):
        for ex_, ey_ in eyes:
            if er >= 1.6:
                closed_happy(ex_, ey_)
            else:
                open_eye(ex_, ey_)
    elif ex == "laughing":
        for ex_, ey_ in eyes:
            closed_happy(ex_, ey_)
    elif ex == "winking":
        for i, (ex_, ey_) in enumerate(eyes):
            if i == near:
                closed_happy(ex_, ey_)
            else:
                open_eye(ex_, ey_)
    elif ex == "asleep":
        for ex_, ey_ in eyes:   # rule (night): asleep = eyes shut, a soft downward arc
            _arc(cv, ex_, ey_ - er * .35, er * 1.0, er * .75, math.pi * .12, math.pi * .88, max(w, er * .26), ink2)
        zzz2d(cv, hx + f * rx * 1.05, hy - ry * 1.05, ry * .22, _lum(fur) < 70)
    elif ex == "sleepy":
        for ex_, ey_ in eyes:   # rule: sleepy = heavy half-closed lids (lid colour over the top half + lash line)
            open_eye(ex_, ey_)
            cv.ellipse(ex_, ey_ - er * .55, er * 1.15, er * .75, lid)
            cv.capsule(ex_ - er * 1.0, ey_ - er * .05, ex_ + er * 1.0, ey_ - er * .05, max(w, er * .22), INK)
    elif ex == "crying":
        for ex_, ey_ in eyes:   # squeezed shut + tear streams
            closed_flat(ex_, ey_, .35)
        for s, (ex_, ey_) in zip((-1, 1), eyes):
            cv.capsule(ex_ + s * er * .3, ey_ + er * .5, ex_ + s * er * .55, hy + ry * .75, max(.6, er * .38), TEAR)
            cv.ellipse(ex_ + s * er * .55, hy + ry * .78, max(.7, er * .5), max(.7, er * .45), TEAR)
    elif ex in ("surprised", "scared"):
        for ex_, ey_ in eyes:
            open_eye(ex_, ey_, big=1.25, pupil=.55 if ex == "surprised" else .4, white=True)
    elif ex == "angry":
        for ex_, ey_ in eyes:
            open_eye(ex_, ey_, big=1.0)
        for s, (ex_, ey_) in zip((-1, 1), eyes):   # rule: angry = lids cut the top of the eyes, slanting down to the nose
            inner = -s
            pts = [(ex_ - er * 1.3, ey_ - er * 1.6), (ex_ + er * 1.3, ey_ - er * 1.6),
                   (ex_ + er * 1.3, ey_ - er * (.1 if inner > 0 else .9)), (ex_ - er * 1.3, ey_ - er * (.1 if inner < 0 else .9))]
            cv.poly(pts, fur if not lk.get("eye_patch") else lk["eye_patch"])
    else:
        for ex_, ey_ in eyes:
            open_eye(ex_, ey_, big=1.12 if ex == "sad" else 1.0)
    # brows (only when the expression needs them): angry V, sad / scared / crying inverted, surprised high
    bw = max(w * 1.1, er * .3)
    for s, (ex_, ey_) in zip((-1, 1), eyes):
        ix, ox = ex_ - s * er * 1.0, ex_ + s * er * 1.05
        if ex == "angry":
            cv.capsule(ix, ey_ - er * .95, ox, ey_ - er * 1.85, bw * 1.15, dark)
        elif ex in ("sad", "crying", "scared"):
            cv.capsule(ix, ey_ - er * 1.9, ox, ey_ - er * 1.35, bw, dark)
        elif ex == "surprised":
            _arc(cv, ex_, ey_ - er * 1.6, er * 1.0, er * .5, math.pi * 1.15, math.pi * 1.85, bw, dark, 5)
    # cheeks
    if ex in ("happy", "laughing", "winking") or (chibi and ex in ("neutral", "sleepy")):
        for s in (-1, 1):
            cv.ellipse(fx + s * rx * .62, hy + ry * .3, max(.7, er * .75), max(.6, er * .42), BLUSH, alpha=.75)
    # mouth (under the nose / beak)
    mx, my = R.mx, R.my
    mw = rx * (.26 if kind != "frog" else .55)
    lw = max(w, ry * .055)
    if kind == "bird":
        if ex in ("laughing", "surprised", "scared", "crying", "happy", "winking"):
            k = {"laughing": 1.0, "surprised": .8, "scared": .6, "crying": .9, "happy": .55, "winking": .55}[ex]
            cv.ellipse(mx, my + ry * .05, rx * .14, ry * .14 * k, MOUTH)
        return
    if ex in ("happy", "winking"):
        cv.poly([(mx - mw, my), (mx + mw, my)] + [(mx + math.cos(a) * mw, my + math.sin(a) * mw * .9)
                                                for a in [i * math.pi / 8 for i in range(1, 8)]], MOUTH)
        if mw > 2.2:
            cv.ellipse(mx, my + mw * .6, mw * .5, mw * .3, TONGUE)
    elif ex == "laughing":
        mw2 = mw * 1.3
        cv.poly([(mx - mw2, my - mw2 * .1), (mx + mw2, my - mw2 * .1)] + [(mx + math.cos(a) * mw2, my + math.sin(a) * mw2 * 1.1)
                                                                      for a in [i * math.pi / 8 for i in range(1, 8)]], MOUTH)
        cv.ellipse(mx, my + mw2 * .7, mw2 * .55, mw2 * .35, TONGUE)
    elif ex in ("sad",):
        _arc(cv, mx, my + mw * .7, mw * .8, mw * .55, math.pi * 1.15, math.pi * 1.85, lw, INK, 6)
    elif ex == "crying":
        cv.poly([(mx - mw * .9, my + mw * .9), (mx - mw * .5, my), (mx + mw * .5, my), (mx + mw * .9, my + mw * .9)], MOUTH)
    elif ex == "angry":
        # rule: angry mouth = a flat-topped frown with a row of teeth
        cv.poly([(mx - mw, my + mw * .55), (mx - mw * .6, my), (mx + mw * .6, my), (mx + mw, my + mw * .55)], MOUTH)
        cv.capsule(mx - mw * .55, my + mw * .12, mx + mw * .55, my + mw * .12, max(.5, mw * .16), WHITE)
    elif ex == "surprised":
        cv.ellipse(mx, my + mw * .45, max(.8, mw * .42), max(.9, mw * .55), MOUTH)
    elif ex == "scared":
        n = 5   # wavy line
        pts = [(mx - mw + 2 * mw * i / n, my + mw * .35 + (mw * .18 if i % 2 else -mw * .05)) for i in range(n + 1)]
        for a, b in zip(pts, pts[1:]):
            cv.capsule(a[0], a[1], b[0], b[1], lw, INK)
    elif ex == "sleepy":
        cv.ellipse(mx, my + mw * .35, max(.7, mw * .3), max(.7, mw * .34), MOUTH)
    elif ex == "asleep":
        cv.ellipse(mx, my + mw * .3, max(.6, mw * .2), max(.6, mw * .14), MOUTH)
    else:
        if kind == "frog":
            _arc(cv, mx, my - mw * .6, mw, mw * .7, math.pi * .2, math.pi * .8, lw, INK, 6)
        elif mw < 3.6 and _on("smallmouth"):
            # rule (night): at small sizes the "w" closes into a dark blob that reads as bared teeth - draw one small
            # upturned smile instead
            _arc(cv, mx, my - mw * .15, mw * .55, mw * .42, math.pi * .15, math.pi * .85, max(.5, lw * .8), _dk(INK, 1.0), 5)
        else:   # the friendly "w" mouth of a cartoon animal
            for s in (-1, 1):
                _arc(cv, mx + s * mw * .38, my, mw * .4, mw * .4, math.pi * .1, math.pi * .9, lw, INK, 4)
    # symbols that read at any size: an anger mark, a sweat drop
    if ex == "angry" and ry > 5:
        ax_, ay_ = hx - f * rx * .55, hy - ry * .62
        r_ = max(1.2, ry * .16)
        for a in range(4):
            t = a * math.pi / 2 + math.pi / 4
            cv.capsule(ax_ + math.cos(t) * r_ * .35, ay_ + math.sin(t) * r_ * .35, ax_ + math.cos(t) * r_, ay_ + math.sin(t) * r_,
                       max(.5, r_ * .28), (225, 40, 45))
    if ex == "scared" and ry > 5:
        sx_, sy_ = hx - f * rx * .85, hy - ry * .35
        cv.poly([(sx_, sy_ - ry * .25), (sx_ - ry * .1, sy_), (sx_ + ry * .1, sy_)], TEAR)
        cv.ellipse(sx_, sy_ + ry * .02, ry * .11, ry * .11, TEAR)


# ---------------------------------------------------------------- heads
def _ear_angle(expr, base):
    return base + {"angry": 38, "scared": 48, "sad": 62, "crying": 55, "surprised": -8, "sleepy": 22, "asleep": 30}.get(expr, 0)


def ears(cv, L, R, lk, expr, back=True):
    """ears drawn behind (back=True) or over (floppy, side) the head"""
    hx, hy, rx, ry = R.hx, R.hy, R.rx, R.ry
    kind = lk["ears"]
    es = lk["ear_size"]
    ec, ic = lk["ear_col"] or lk["fur"], lk["inner_ear"]
    if kind in ("pointed", "round", "long") and back:
        for s in (-1, 1):
            th = math.radians(38 if kind != "long" else 20)
            bx, by = hx + s * math.sin(th) * rx * .78, hy - math.cos(th) * ry * .8
            ang = math.radians(_ear_angle(expr, 18 if kind == "pointed" else 12 if kind == "long" else 30))
            if kind == "long" and expr in ("sad", "crying"):
                ang = math.radians(105)   # rule: a sad rabbit's ears flop down at the sides
            elif kind == "long" and expr in ("scared", "angry"):
                ang = math.radians(48)    # a scared rabbit lays its ears back
            dx, dy = s * math.sin(ang), -math.cos(ang)
            if kind == "pointed":
                le, wb = ry * .78 * es, ry * .36 * max(.8, es)
                tip = (bx + dx * le, by + dy * le)
                px, py = -dy, dx
                cv.poly([(bx + px * wb, by + py * wb), tip, (bx - px * wb, by - py * wb)], L.shade(ec, s * .3, -.6, .8))
                cv.poly([(bx + px * wb * .5 + dx * le * .12, by + py * wb * .5 + dy * le * .12),
                         (bx + dx * le * .75, by + dy * le * .75),
                         (bx - px * wb * .5 + dx * le * .12, by - py * wb * .5 + dy * le * .12)], ic)
            elif kind == "round":
                r_ = ry * .34 * max(.75, es)
                cx_, cy_ = bx + dx * r_ * .55, by + dy * r_ * .55
                lit_ellipse(cv, L, cx_, cy_, r_, r_, ec)
                cv.ellipse(cx_ - dx * r_ * .1, cy_ - dy * r_ * .1, r_ * .55, r_ * .55, ic if ec == lk["fur"] else _dk(ec, .8))
            else:
                le = ry * 1.25 * es
                cx_, cy_ = bx + dx * le * .5, by + dy * le * .5
                rot = math.atan2(dy, dx) + math.pi / 2
                lit_ellipse(cv, L, cx_, cy_, ry * .27, le * .55, ec, rot=rot)
                cv.ellipse(cx_, cy_, ry * .13, le * .4, ic, rot=rot)
    elif kind == "fan" and back:
        for s in (-1, 1):
            lit_ellipse(cv, L, hx + s * rx * 1.05, hy + ry * .05, rx * .75, ry * .85, ec)
            cv.ellipse(hx + s * rx * 1.1, hy + ry * .05, rx * .5, ry * .6, _dk(ec, .85))
    elif kind == "floppy" and not back:
        for s in (-1, 1):
            rot = s * (.22 + (.35 if expr in ("sad", "crying", "scared") else -.2 if expr in ("happy", "laughing", "surprised") else 0))
            lit_ellipse(cv, L, hx + s * rx * .9, hy - ry * .05, ry * .3 * es, ry * .62 * es, ec, rot=rot)
    elif kind == "side" and not back:
        for s in (-1, 1):
            rot = s * (.35 + (.4 if expr in ("sad", "crying", "scared", "angry") else 0))
            lit_ellipse(cv, L, hx + s * rx * 1.02, hy - ry * .22, ry * .42 * es, ry * .17 * es, ec, rot=rot)
            cv.ellipse(hx + s * rx * 1.05, hy - ry * .22, ry * .26 * es, ry * .08 * es, ic, rot=rot)


def head(cv, L, R, lk, expr, chibi):
    """a front-facing head for the look's kind; fills R.mx / R.my (mouth) and R.top (crown y)"""
    hx, hy, rx, ry, f = R.hx, R.hy, R.rx, R.ry, R.f
    fur = lk["fur"]
    kind = lk["kind"]
    R.top = hy - ry
    crest = bool(lk.get("mane") and lk.get("hooves") and _on("hoofmane"))
    if lk.get("mane") and not crest:
        for k in range(12):   # rule: a lion's mane = a ring of lobes behind the head
            a = k * math.pi / 6
            lit_ellipse(cv, L, hx + math.cos(a) * rx * 1.08, hy + math.sin(a) * ry * 1.0, rx * .42, ry * .42, lk["mane"])
        lit_ellipse(cv, L, hx, hy, rx * 1.3, ry * 1.25, lk["mane"])
    if lk.get("spikes"):
        for k in range(9):
            a = math.pi * (1.0 + k / 8.0)
            tx, ty = hx + math.cos(a) * rx * 1.45, hy + math.sin(a) * ry * 1.35
            px, py = -math.sin(a), math.cos(a)
            cv.poly([(hx + math.cos(a) * rx * .7 + px * rx * .3, hy + math.sin(a) * ry * .7 + py * ry * .3), (tx, ty),
                     (hx + math.cos(a) * rx * .7 - px * rx * .3, hy + math.sin(a) * ry * .7 - py * ry * .3)], lk["spikes"])
    longface = bool(lk.get("hooves") and kind == "mammal" and _on("longface"))
    if longface and (lk.get("neck", 0) > .5 or lk.get("horn_kind") in ("antlers", "palmate", "ossicones")):
        # giraffe / deer ears stick out sideways under the ossicones / antlers (upright ears made a cat with antlers)
        lk = dict(lk, ears="side", ear_size=max(lk.get("ear_size", 1.0), 1.1))
    if kind == "mammal" or kind == "primate":
        ears(cv, L, R, lk, expr, back=True)
    if kind == "bird" and lk.get("comb"):
        for k_, dx in enumerate((-.25, 0, .25)):   # rule: a chicken's red comb on top of the head
            lit_ellipse(cv, L, hx + dx * rx + f * rx * .05, hy - ry * (1.0 + (.12 if k_ == 1 else 0)), rx * .17, ry * .24, lk["comb"])
    if kind == "bird" and lk.get("crest") == "ears":
        for s in (-1, 1):
            cv.poly([(hx + s * rx * .35, hy - ry * .7), (hx + s * rx * .95, hy - ry * 1.35), (hx + s * rx * .8, hy - ry * .45)],
                    L.shade(_dk(fur, .8), s * .3, -.6, .8))
    # skull
    if kind == "frog":
        lit_ellipse(cv, L, hx, hy, rx, ry, fur)
    else:
        lit_ellipse(cv, L, hx, hy, rx, ry, fur)
        if lk.get("fluffy"):
            for k in range(8):
                a = math.pi * (1.1 + k * .11)
                lit_ellipse(cv, L, hx + math.cos(a) * rx * .7, hy + math.sin(a) * ry * .75, rx * .32, ry * .3, _lt(fur, .2))
    if longface and lk.get("spots") and lk.get("neck", 0) > .5:
        for dx, dy in ((-.45, -.25), (.42, -.3), (-.3, .1), (.35, .12)):   # a few patches on the giraffe's face
            cv.ellipse(hx + dx * rx, hy + dy * ry, rx * .14, ry * .1, lk["spots"])
    if crest:
        # rule (night): a hoofed animal's mane (horse, giraffe, zebra) is a forelock on the brow and a crest on top,
        # not a lion's ring (a giraffe character read as a poodle / lion)
        mc = lk["mane"]
        for k, dx in enumerate((-.22, .0, .22)):
            lit_ellipse(cv, L, hx + dx * rx + R.f * rx * .05, hy - ry * (.86 + (.08 if k == 1 else 0)), rx * .2, ry * .26, mc)
        cv.poly([(hx - rx * .18, hy - ry * .78), (hx + rx * .18, hy - ry * .78), (hx + R.f * rx * .06, hy - ry * .35)], mc)
    # markings
    if lk.get("stripes") and kind == "mammal":
        sc = lk["stripes"]
        sw = max(.55, ry * .07)
        for k in (-1, 0, 1):
            cv.capsule(hx + k * rx * .22, hy - ry * .95, hx + k * rx * .16, hy - ry * (.6 if k else .5), sw, sc)
        for s in (-1, 1):
            for k in range(2):
                yy = hy + ry * (.05 + k * .22)
                cv.capsule(hx + s * rx * .98, yy, hx + s * rx * .7, yy + ry * .05, sw, sc)
    if lk.get("mask") and lk.get("eye_patch"):
        # rule: a bandit mask = a dark band across the eyes, light brows above it and a light muzzle below
        for s in (-1, 1):
            cv.ellipse(hx + s * rx * .38, hy - ry * .3, rx * .3, ry * .13, lk["mask"], rot=s * .25)
        cv.ellipse(hx, hy + ry * .02, rx * .92, ry * .24, lk["eye_patch"])
        lk = dict(lk, eye_patch=None, muzzle=lk["mask"])
    elif lk.get("mask"):
        cv.ellipse(hx, hy + ry * .25, rx * .7, ry * .4, lk["mask"])
    if kind == "primate":
        mz = lk.get("muzzle") or _lt(fur, .45)
        for s in (-1, 1):
            cv.ellipse(hx + s * rx * .3 + f * rx * .08, hy - ry * .1, rx * .38, ry * .42, mz)
        cv.ellipse(hx + f * rx * .08, hy + ry * .35, rx * .55, ry * .45, mz)
    if kind == "bird" and lk.get("face_disc"):
        for s in (-1, 1):
            cv.ellipse(hx + s * rx * .42 + f * rx * .08, hy - ry * .08, rx * .48, ry * .55, lk["face_disc"])
    if kind == "bird" and lk.get("belly") == (246, 244, 238) and not lk.get("face_disc"):
        # penguin face: white cheeks around the eyes
        for s in (-1, 1):
            cv.ellipse(hx + s * rx * .4 + f * rx * .08, hy + ry * .05, rx * .42, ry * .5, lk["belly"])
    # muzzle + nose
    fx = hx + f * rx * .1
    if kind == "mammal":
        sn = lk["snout"]
        mz = lk.get("muzzle") or (_lt(fur, .5) if sn >= .05 else None)
        mw, mh = rx * (.48 + min(sn, .15) * 1.2), ry * (.34 + min(sn, .15) * 1.0)
        my_ = hy + ry * .42
        if longface:   # the long muzzle sits low and wide at the bottom of the long face
            mw, mh, my_ = rx * .78, ry * .4, hy + ry * .55
        if lk.get("pig"):
            cv.ellipse(fx, my_ - ry * .02, rx * .36, ry * .26, _dk(lk["nose_col"], .92))
            cv.ellipse(fx, my_ - ry * .05, rx * .32, ry * .22, lk["nose_col"])
            for s in (-1, 1):
                cv.ellipse(fx + s * rx * .12, my_ - ry * .04, max(.6, rx * .06), max(.7, ry * .09), _dk(lk["nose_col"], .55))
            R.mx, R.my = fx, my_ + ry * .3
        else:
            if mz:
                for s in (-1, 1):
                    lit_ellipse(cv, L, fx + s * mw * .42, my_, mw * .62, mh * .85, mz)
                lit_ellipse(cv, L, fx, my_ + mh * .15, mw * .6, mh * .8, mz)
            if lk.get("trunk"):
                lit_capsule(cv, L, fx, my_ - mh * .4, fx + f * rx * .25, hy + ry * 1.45, rx * .2, _dk(fur, .95))
                lit_capsule(cv, L, fx + f * rx * .25, hy + ry * 1.45, fx + f * rx * .55, hy + ry * 1.35, rx * .17, _dk(fur, .95))
            nr = max(.8, rx * (.13 + (.04 if sn > .1 else 0)))
            ny = my_ - mh * .45
            cv.poly([(fx - nr * 1.2, ny - nr * .5), (fx + nr * 1.2, ny - nr * .5), (fx, ny + nr * .9)], lk["nose_col"])
            cv.ellipse(fx, ny - nr * .35, nr * 1.2, nr * .55, lk["nose_col"])
            if nr > 1.6:
                cv.ellipse(fx - nr * .4, ny - nr * .55, nr * .35, nr * .22, _lt(lk["nose_col"], .6))
            R.mx, R.my = fx, ny + nr * 1.25 + mh * .1
            if lk.get("whiskers") and ry > 7:
                for s in (-1, 1):
                    for k in (-1, 0, 1):
                        cv.capsule(fx + s * mw * .65, my_ + k * mh * .18, fx + s * (mw * .65 + rx * .5), my_ + k * mh * .32 - mh * .1,
                                   .5, _dk(mz or fur, .5), alpha=.8)
        hk = lk.get("horn_kind") if _on("longface") else None
        if lk.get("horns") and hk in ("antlers", "palmate"):
            ac = (196, 172, 130)
            for s in (-1, 1):   # rule (night): antlers = a branching beam sweeping up and out, tines pointing up
                bx0, by0 = hx + s * rx * .32, hy - ry * .78
                bx1, by1 = hx + s * rx * 1.05, hy - ry * 1.75
                aw = max(.6, rx * .08)
                cv.capsule(bx0, by0, (bx0 + bx1) / 2 + s * rx * .1, (by0 + by1) / 2, aw, ac)
                cv.capsule((bx0 + bx1) / 2 + s * rx * .1, (by0 + by1) / 2, bx1, by1, aw * .9, ac)
                for t_ in (.35, .7):
                    tx_, ty_ = bx0 + (bx1 - bx0) * t_ + s * rx * .1, by0 + (by1 - by0) * t_
                    cv.capsule(tx_, ty_, tx_ - s * rx * .12, ty_ - ry * .35, aw * .8, ac)
        elif lk.get("horns") and hk == "ram":
            for s in (-1, 1):   # rule (night): ram horns curl round beside the ears
                _arc(cv, hx + s * rx * .75, hy - ry * .35, rx * .38, ry * .36, (math.pi * 1.6 if s > 0 else math.pi * 1.4),
                     (math.pi * 3.3 if s > 0 else -math.pi * .3), max(.8, rx * .14), (215, 200, 170), 9)
        elif lk.get("horns") and longface and (lk.get("neck", 0) > .5 or hk == "ossicones"):
            for s in (-1, 1):   # rule (night): giraffe ossicones = two short furry stalks with dark knobbed tips
                cv.capsule(hx + s * rx * .28, hy - ry * .78, hx + s * rx * .36, hy - ry * 1.25, max(.6, rx * .1), _dk(fur, .9))
                cv.ellipse(hx + s * rx * .36, hy - ry * 1.28, max(.7, rx * .13), max(.7, rx * .12), (95, 60, 40))
        elif lk.get("horns"):
            for s in (-1, 1):
                cv.poly([(hx + s * rx * .35, hy - ry * .8), (hx + s * rx * .65, hy - ry * .75), (hx + s * rx * .75, hy - ry * 1.35)],
                        L.shade((235, 222, 190), s * .4, -.5, .8))
        if lk.get("tusks"):
            for s in (-1, 1):
                cv.capsule(fx + s * rx * .28, my_ + mh * .3, fx + s * rx * .36, my_ + mh * 1.2, max(.6, rx * .07), (245, 240, 225))
    elif kind == "primate":
        nr = max(.6, rx * .07)
        for s in (-1, 1):
            cv.ellipse(fx + s * nr * 1.3, hy + ry * .2, nr, nr * .8, lk["nose_col"])
        R.mx, R.my = fx, hy + ry * .5
    elif kind == "bird":
        bc = lk.get("beak") or (240, 170, 50)
        if lk.get("beak_shape") == "flat":
            cv.ellipse(fx, hy + ry * .38, rx * .42, ry * .2, L.shade(bc, 0, -.4, .9))
            cv.capsule(fx - rx * .38, hy + ry * .42, fx + rx * .38, hy + ry * .42, max(.5, ry * .04), _dk(bc, .6))
            R.mx, R.my = fx, hy + ry * .5
        else:
            by_ = hy + ry * (.12 if lk.get("face_disc") else .2)
            bl = ry * (.38 if lk.get("beak_shape") != "hook" else .32)
            cv.poly([(fx - rx * .17, by_), (fx + rx * .17, by_), (fx + f * rx * .04, by_ + bl)], L.shade(bc, 0, -.3, .9))
            cv.capsule(fx - rx * .17, by_, fx + rx * .17, by_, max(.5, ry * .05), _dk(bc, .75))
            R.mx, R.my = fx, by_ + bl * .55
    elif kind == "frog":
        R.mx, R.my = fx, hy + ry * .3
        for s in (-1, 1):
            cv.ellipse(fx + s * rx * .1, hy - ry * .1, max(.5, rx * .03), max(.5, ry * .04), _dk(fur, .45))
    else:   # reptile
        mz = _lt(fur, .3)
        lit_ellipse(cv, L, fx, hy + ry * .35, rx * .62, ry * .42, mz)
        for s in (-1, 1):
            cv.ellipse(fx + s * rx * .14, hy + ry * .18, max(.5, rx * .04), max(.5, ry * .05), _dk(fur, .45))
        R.mx, R.my = fx, hy + ry * .55
    face(cv, L, R, lk, expr, chibi, fur if not lk.get("face_disc") else lk["face_disc"])
    R.layer(0)
    if kind in ("mammal", "primate"):
        ears(cv, L, R, lk, expr, back=False)
    if lk.get("ears") == "round" and kind == "primate":
        pass


# ---------------------------------------------------------------- tails
def tail(cv, L, R, lk, expr, x0, y0, U):
    """tail from its root (x0, y0) on the far side (-f), curling up; mood moves it (happy up, sad / scared down)"""
    kind, f = lk["tail"], R.f
    tc = lk.get("tail_col") or lk["fur"]
    ln = max(.2, lk.get("tail_len") or .3)
    up = {"happy": 1.0, "laughing": 1.0, "winking": .8, "sad": -.6, "crying": -.6, "scared": -.9, "angry": .4, "surprised": .7}.get(expr, .5)
    s = -f
    if kind in ("none", None) or ln <= .02:
        return
    if kind == "stub":
        lit_ellipse(cv, L, x0 + s * U * .02, y0 - U * .01, U * .07, U * .065, tc if not lk.get("belly") else _lt(tc, .5))
        return
    if kind == "curly":
        _arc(cv, x0 + s * U * .06, y0 - U * .05, U * .045, U * .045, 0, math.pi * 1.6, max(.6, U * .016), _dk(tc, .9), 8)
        return
    n = 6
    L_ = U * (.18 + ln * .55)
    pts = []
    for i in range(n + 1):
        t = i / n
        ang = (-.2 + t * (1.3 + .9 * up)) * (1 if up >= 0 else .6)
        ang = ang if up >= 0 else -t * .9
        x = x0 + s * (U * .05 + math.cos(ang) * L_ * t * .75)
        y = y0 - math.sin(ang) * L_ * t * .9 - (U * .02 if up >= 0 else 0)
        if up < 0:
            y = y0 + t * L_ * .05
            x = x0 + s * L_ * t * .7
        pts.append((x, y))
    if kind == "bushy":
        for i, (x, y) in enumerate(pts[1:], 1):
            r = U * (.045 + .05 * math.sin(math.pi * min(1, i / n * 1.1)))
            c = lk.get("tail_tip") if (lk.get("tail_tip") and i >= n - 1) else tc
            if lk.get("tail_rings") and i % 2 == 0:
                c = lk["tail_rings"]
            lit_ellipse(cv, L, x, y, r, r, c)
        return
    r0 = U * (.022 if kind != "thick" else .05)
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        r = r0 * (1 - .5 * i / n) if kind == "thick" else r0
        c = lk["tail_rings"] if (lk.get("tail_rings") and i % 2) else tc
        lit_capsule(cv, L, a[0], a[1], b[0], b[1], max(.6, r), c)
    if kind == "tufted":
        lit_ellipse(cv, L, pts[-1][0], pts[-1][1], U * .035, U * .045, _dk(tc, .6))


# ---------------------------------------------------------------- wearables
def hat(cv, L, R, style, col, f):
    """a hat of `style` on a head (centre R.hx, R.hy, radii R.rx, R.ry); colour col or the style's own"""
    from .concepts.people import _draw_hat
    hx, hy, rx, ry = R.hx, R.hy, R.rx * .92, R.ry
    top = hy - ry
    w = max(.6, ry * .08)
    DEF = {"top": (32, 30, 36), "party": (235, 70, 120), "cap": (210, 50, 45), "beanie": (60, 120, 200), "santa": (210, 35, 40),
           "bowler": (40, 36, 34), "fedora": (110, 85, 65), "grad": (30, 30, 36), "beret": (180, 40, 50), "sombrero": (220, 190, 110),
           "sailor": (250, 250, 250), "helmet": (210, 40, 35), "wizard": (60, 60, 170), "witch": (40, 34, 50), "crown": (240, 195, 60),
           "tiara": (240, 195, 60), "chef": (250, 250, 248), "pirate": (35, 30, 34), "cowboy": (140, 90, 50), "straw": (232, 200, 115),
           "nurse": (250, 250, 250), "headband": (220, 40, 45)}
    c = tuple(col) if col else DEF.get(style, (110, 85, 65))
    sh = lambda base: (lambda px, py: L.shade(base, (px - hx) / (rx * 2.4), -.35, .9))
    if style == "top":
        by_ = top + ry * .32
        cv.poly([(hx - rx * .72, by_), (hx + rx * .72, by_), (hx + rx * .78, top - ry * 1.15), (hx - rx * .78, top - ry * 1.15)], sh(c))
        cv.ellipse(hx, top - ry * 1.15, rx * .78, ry * .16, L.shade(_lt(c, .15), 0, -1, .5))
        cv.poly([(hx - rx * .73, by_ - ry * .02), (hx + rx * .73, by_ - ry * .02), (hx + rx * .74, by_ - ry * .3), (hx - rx * .74, by_ - ry * .3)],
                (200, 40, 50) if _lum(c) < 90 else _dk(c, .5))
        cv.ellipse(hx, by_, rx * 1.3, ry * .17, L.shade(_dk(c, .9), 0, -.6, .8))
    elif style == "party":
        tip = (hx + f * rx * .15, top - ry * 1.5)
        b0, b1 = (hx - rx * .55, top + ry * .2), (hx + rx * .55, top + ry * .2)
        cv.poly([b0, tip, b1], sh(c))
        stripe = (250, 225, 80) if _lum(c) < 200 else (80, 150, 230)
        for t in (.3, .62):
            a = (b0[0] + (tip[0] - b0[0]) * t, b0[1] + (tip[1] - b0[1]) * t)
            b = (b1[0] + (tip[0] - b1[0]) * t, b1[1] + (tip[1] - b1[1]) * t)
            cv.capsule(a[0], a[1], b[0], b[1], max(.6, ry * .08), stripe)
        for k in range(5):
            a = k * 2 * math.pi / 5
            cv.ellipse(tip[0] + math.cos(a) * ry * .12, tip[1] + math.sin(a) * ry * .12, max(.7, ry * .12), max(.7, ry * .12), stripe)
    elif style == "cap":
        cv.poly([(hx + math.cos(a) * rx * 1.02, top + ry * .55 + math.sin(a) * ry * .95) for a in [math.pi + i * math.pi / 10 for i in range(11)]], sh(c))
        cv.capsule(hx - rx * .98, top + ry * .5, hx + rx * .98, top + ry * .5, max(.6, ry * .08), _dk(c, .75))
        cv.poly([(hx + f * rx * .1, top + ry * .42), (hx + f * rx * 1.45, top + ry * .5), (hx + f * rx * 1.4, top + ry * .68),
                 (hx + f * rx * .1, top + ry * .62)], _dk(c, .7))
        cv.ellipse(hx, top - ry * .38, max(.6, rx * .1), max(.6, ry * .08), _dk(c, .7))
    elif style in ("beanie", "santa"):
        cv.poly([(hx + math.cos(a) * rx * 1.0, top + ry * .5 + math.sin(a) * ry * 1.0) for a in [math.pi + i * math.pi / 10 for i in range(11)]], sh(c))
        if style == "santa":
            tip = (hx - f * rx * 1.2, top + ry * .1)
            cv.poly([(hx - rx * .6, top - ry * .3), (hx + rx * .4, top - ry * .45), tip], sh(c))
            cv.ellipse(tip[0], tip[1], ry * .22, ry * .22, WHITE)
            cv.capsule(hx - rx * 1.02, top + ry * .5, hx + rx * 1.02, top + ry * .5, max(.8, ry * .2), WHITE)
        else:
            cv.capsule(hx - rx * 1.0, top + ry * .45, hx + rx * 1.0, top + ry * .45, max(.8, ry * .16), _dk(c, .8))
            cv.ellipse(hx, top - ry * .52, ry * .2, ry * .2, _lt(c, .5))
    elif style in ("bowler", "fedora"):
        by_ = top + ry * .35
        cv.ellipse(hx, by_, rx * (1.35 if style == "fedora" else 1.15), ry * .18, L.shade(_dk(c, .85), 0, -.6, .8))
        cv.poly([(hx + math.cos(a) * rx * .8, by_ - ry * .05 + math.sin(a) * ry * .85) for a in [math.pi + i * math.pi / 10 for i in range(11)]], sh(c))
        cv.capsule(hx - rx * .78, by_ - ry * .12, hx + rx * .78, by_ - ry * .12, max(.6, ry * .1), _dk(c, .45))
        if style == "fedora":
            cv.capsule(hx - rx * .2, top - ry * .5, hx + rx * .2, top - ry * .38, max(.5, ry * .06), _dk(c, .7))
    elif style == "grad":
        cv.poly([(hx - rx * .7, top + ry * .4), (hx + rx * .7, top + ry * .4), (hx + rx * .7, top - ry * .1), (hx - rx * .7, top - ry * .1)], sh(c))
        cv.poly([(hx - rx * 1.3, top - ry * .12), (hx, top - ry * .42), (hx + rx * 1.3, top - ry * .12), (hx, top + ry * .15)], L.shade(c, 0, -1, .5))
        cv.capsule(hx, top - ry * .14, hx + f * rx * .9, top + ry * .5, max(.5, ry * .05), (240, 200, 60))
    elif style == "beret":
        cv.ellipse(hx - f * rx * .15, top + ry * .15, rx * 1.05, ry * .42, sh(c), rot=-f * .15)
        cv.ellipse(hx, top - ry * .25, max(.5, rx * .08), max(.6, ry * .1), _dk(c, .7))
    elif style == "sombrero":
        cv.ellipse(hx, top + ry * .3, rx * 2.0, ry * .3, L.shade(c, 0, -.6, .8))
        cv.poly([(hx + math.cos(a) * rx * .7, top + ry * .25 + math.sin(a) * ry * 1.2) for a in [math.pi + i * math.pi / 10 for i in range(11)]], sh(c))
        cv.capsule(hx - rx * 1.8, top + ry * .32, hx + rx * 1.8, top + ry * .32, max(.6, ry * .06), (200, 50, 50))
    elif style == "sailor":
        cv.ellipse(hx, top + ry * .25, rx * .95, ry * .45, sh(c))
        cv.capsule(hx - rx * .95, top + ry * .5, hx + rx * .95, top + ry * .5, max(.6, ry * .1), (40, 50, 110))
    else:
        kind = {"pirate": "tricorn", "helmet": "fire", "crown": "crown", "tiara": "tiara", "chef": "chef", "wizard": "wizard",
                "witch": "witch", "cowboy": "cowboy", "straw": "straw", "nurse": "nurse", "headband": "headband"}.get(style, "crown")
        import random
        _draw_hat(cv, L, kind, hx, hy, rx, ry, f, c, random.Random(0))


def glasses(cv, L, R, style, col):
    if not getattr(R, "eyes", None):
        return
    er = max(1.2, R.er * 1.45)
    fr = tuple(col) if col else ((30, 28, 32) if style == "sun" else (60, 50, 50))
    w = max(.55, er * .2)
    (ax, ay), (bx, by) = R.eyes
    if style == "monocle":   # one ring on the near eye and a little chain
        ex_, ey_ = R.eyes[1] if R.f > 0 else R.eyes[0]
        cv.ellipse(ex_, ey_, er * .95, er * .95, (225, 235, 245), alpha=.35)
        _arc(cv, ex_, ey_, er * 1.0, er * 1.0, 0, 2 * math.pi, w * 1.2, GOLD2, 12)
        _arc(cv, ex_ + R.f * er * .2, ey_ + er * 2.2, er * .6, er * 1.2, -math.pi * .5, math.pi * .3, w * .8, GOLD2, 5)
        return
    for ex_, ey_ in R.eyes:
        if style == "sun":
            cv.ellipse(ex_, ey_, er * 1.05, er * .85, (30, 30, 38))
            cv.capsule(ex_ - er * .5, ey_ - er * .35, ex_ - er * .1, ey_ - er * .45, max(.5, er * .15), (120, 130, 160))
        _arc(cv, ex_, ey_, er * 1.05, er * .85, 0, 2 * math.pi, w, fr, 12)
    cv.capsule(ax + er * .95, ay - er * .2, bx - er * .95, by - er * .2, w, fr)
    for (ex_, ey_), s in zip(R.eyes, (-1, 1)):
        cv.capsule(ex_ + s * er * 1.0, ey_ - er * .2, ex_ + s * er * 1.0 + s * R.rx * .25, ey_ - er * .4, w, fr)


def neckwear(cv, L, R, item, col):
    nx, ny, nw = R.neck
    f = R.f
    if item == "bowtie":
        c = tuple(col) if col else (200, 35, 45)
        s_ = nw * .45
        for s in (-1, 1):
            cv.poly([(nx, ny), (nx + s * s_ * 1.3, ny - s_ * .75), (nx + s * s_ * 1.3, ny + s_ * .75)], L.shade(c, s * .3, 0, .9))
        cv.ellipse(nx, ny, s_ * .35, s_ * .35, _dk(c, .8))
    elif item == "tie":
        c = tuple(col) if col else (190, 35, 45)
        tl = R.chest_h * .75
        cv.poly([(nx - nw * .14, ny), (nx + nw * .14, ny), (nx + nw * .2, ny + tl * .85), (nx, ny + tl), (nx - nw * .2, ny + tl * .85)],
                L.shade(c, 0, 0, 1))
        cv.ellipse(nx, ny + nw * .05, nw * .16, nw * .12, _dk(c, .8))
    elif item == "scarf":
        c = tuple(col) if col else (200, 45, 45)
        cv.ellipse(nx, ny, nw * .95, nw * .3, lambda px, py: L.shade(c, (px - nx) / (nw * 2), -.2, .9))
        cv.capsule(nx - nw * .55, ny - nw * .08, nx + nw * .55, ny - nw * .08, max(.5, nw * .06), _dk(c, .8))
        tx = nx + f * nw * .45
        cv.poly([(tx - nw * .17, ny), (tx + nw * .17, ny), (tx + nw * .22 + f * nw * .08, ny + R.chest_h * .7),
                 (tx - nw * .12 + f * nw * .08, ny + R.chest_h * .7)], L.shade(_dk(c, .92), f * .3, 0, .9))
        for k in range(3):
            xx = tx - nw * .1 + k * nw * .12 + f * nw * .08
            cv.capsule(xx, ny + R.chest_h * .7, xx, ny + R.chest_h * .8, max(.5, nw * .03), c)


def headphones(cv, L, R, col):
    c = tuple(col) if col else (40, 40, 48)
    _arc(cv, R.hx, R.hy, R.rx * 1.05, R.ry * 1.05, math.pi * 1.05, math.pi * 1.95, max(.7, R.ry * .1), c, 10)
    for s in (-1, 1):
        lit_ellipse(cv, L, R.hx + s * R.rx * 1.0, R.hy + R.ry * .05, R.rx * .22, R.ry * .32, c)


def _cape_col(wi, R):
    if wi.get("color"):
        return tuple(wi["color"])
    from .characters import cape_default
    return cape_default(getattr(R, "fur", None))


def _qcurve(a, m, b, n=8):
    """quadratic curve through a, m (passed at t=.5), b"""
    cx, cy = 2 * m[0] - (a[0] + b[0]) / 2, 2 * m[1] - (a[1] + b[1]) / 2
    return [((1 - t) ** 2 * a[0] + 2 * (1 - t) * t * cx + t * t * b[0], (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * cy + t * t * b[1])
            for t in [i / n for i in range(n + 1)]]


def cape_back(cv, L, R, c, U):
    """rule (night, cape2): a full cape seen from the front - it hangs from the shoulders BEHIND the body, reaches
    past the silhouette on both sides, and flows: the trailing side (away from the facing) lifts and billows out,
    the hem is scalloped, folds run from the shoulders to the hem crests, and where the hem lifts the darker lining
    shows. Stays saturated (lit from the key side like a cylinder) so it reads as cloth, not shadow."""
    f = R.f
    sx, sy = R.shoulders
    sw = R.sh_w
    bx, by, bw, bh = R.body
    W = max(sw * 1.05, bw)
    top = sy - U * .01
    bot = R.ground - U * .025
    H = bot - top
    lead_t, trail_t = (sx + f * sw * .95, top), (sx - f * sw * .95, top)
    lead_b = (sx + f * (W * 1.5 + U * .03), bot)
    trail_b = (sx - f * (W * 1.65 + U * .2), bot - H * .2)
    lead = _qcurve(lead_t, (sx + f * (W * 1.2 + U * .015), top + H * .5), lead_b)
    trail = _qcurve(trail_b, (sx - f * (W * 1.45 + U * .13), top + H * .5), trail_t)
    n = 18
    hem = []
    for i in range(1, n):
        t = i / n
        x_ = lead_b[0] + (trail_b[0] - lead_b[0]) * t
        y_ = lead_b[1] + (trail_b[1] - lead_b[1]) * t ** 1.6
        y_ -= abs(math.sin(t * math.pi * 3)) * U * .03   # scallops: the hem rises between the fold crests
        hem.append((x_, y_))
    pts = [trail_t] + lead[:] + hem + trail
    lining = mix(_dk(c, .55), (40, 20, 60), .25)
    cv.poly(pts, lambda px, py: L.shade(c, max(-1, min(1, (px - sx) / (W * 2.6))), -.1, .92))
    # lining: the inside of the lifted trailing hem (a band along the hem's far third)
    lin = [(x_, y_) for (x_, y_) in hem if (x_ - sx) * -f > W * .55]
    if len(lin) >= 2:
        up = [(x_ + f * U * .015, y_ - U * .045 - (abs(x_ - sx) - W * .55) * .12) for (x_, y_) in lin]
        cv.poly(lin + [trail_b] + [(trail_b[0] + f * U * .03, trail_b[1] - U * .06)] + up[::-1], lining)
    # folds: from under the shoulders to the hem crests (where the scallops hang lowest)
    for k in (1, 2, 3):
        t = k / 3.0 - 1 / 6.0
        hx_ = lead_b[0] + (trail_b[0] - lead_b[0]) * t
        hy_ = lead_b[1] + (trail_b[1] - lead_b[1]) * t ** 1.6
        x0_ = sx + f * sw * (.6 - 1.2 * t)
        cv.capsule(x0_, top + H * .18, hx_, hy_ - U * .02, max(.5, U * .007), _dk(c, .7), alpha=.85)
    R.cape_col = c


def cape_front(cv, L, R, wear, U):
    """rule (night, cape2): the cape's front edges drape over the shoulders and fall down both sides of the chest,
    so a front-facing character shows cloth inside its silhouette too (drawn before the head)"""
    if not _on("cape2") or not getattr(R, "body", None):
        return
    for wi in wear:
        if wi["item"] != "cape":
            continue
        c = getattr(R, "cape_col", None) or _cape_col(wi, R)
        nx, ny, nw = R.neck
        sx, sy = R.shoulders
        sw = R.sh_w
        bx, by, bw, bh = R.body
        R.layer(SUB["back"])
        for s in (-1, 1):
            pts = [(nx + s * nw * .28, ny - nw * .08), (sx + s * sw * 1.12, sy - U * .005), (bx + s * bw * 1.08, by + bh * .3),
                   (bx + s * bw * .94, by + bh * .55), (bx + s * bw * .72, by + bh * .15), (nx + s * nw * .32, ny + nw * .35)]
            cv.poly(pts, L.shade(c, s * .3, -.2, .92))
            cv.capsule(nx + s * nw * .32, ny + nw * .3, bx + s * bw * .68, by + bh * .12, max(.5, U * .007), _dk(c, .72))
        R.layer(0)


def back_items(cv, L, R, wear, U):
    """things worn behind the body: cape, backpack (drawn before the body)"""
    f = R.f
    R.layer(SUB["back"])
    for wi in wear:
        if wi["item"] == "cape":
            c = _cape_col(wi, R)
            if _on("cape2") and getattr(R, "body", None):
                cape_back(cv, L, R, c, U)
                continue
            sx, sy = R.shoulders
            sw = R.sh_w
            bot = R.ground - U * .04
            # rule (combos): the cape flares well past the body, so seen from the front it still shows on both sides
            pts = [(sx - sw * 1.1, sy), (sx + sw * 1.1, sy), (sx + sw * 1.9 - f * U * .12, bot), (sx - sw * 2.0 - f * U * .18, bot + U * .01)]
            cv.poly(pts, lambda px, py: L.shade(_dk(c, .85), -f * .4, 0, .85))
            for k in range(1, 4):   # fold lines
                t = k / 4
                xa = sx - sw + 2 * sw * t
                xb = sx - sw * 1.5 - f * U * .18 + (2.9 * sw) * t
                cv.capsule(xa, sy + U * .05, xb, bot - U * .01, max(.5, U * .006), _dk(c, .62))
        elif wi["item"] == "satchel":
            pass   # drawn in front (front_items)
        elif wi["item"] == "backpack":
            c = tuple(wi["color"]) if wi.get("color") else (200, 80, 50)
            bx_ = R.cx - f * R.sh_w * 1.05
            by_ = R.shoulders[1] + R.chest_h * .55
            bw_, bh_ = R.sh_w * .75, R.chest_h * .7
            lit_ellipse(cv, L, bx_, by_, bw_, bh_, c)
            cv.ellipse(bx_ - f * bw_ * .15, by_ + bh_ * .35, bw_ * .6, bh_ * .35, _dk(c, .85))
    R.layer(0)


def front_items(cv, L, R, wear, U):
    """backpack straps, neckwear, glasses, headphones, hats, in drawing order"""
    order = {"backpack": 0, "cape": 0.5, "satchel": .7, "scarf": 1, "tie": 1, "bowtie": 2, "glasses": 3, "headphones": 4, "hat": 5}
    for wi in sorted(wear, key=lambda w: order.get(w["item"], 9)):
        it = wi["item"]
        R.layer(SUB.get({"backpack": "back", "scarf": "neck", "tie": "neck", "bowtie": "neck", "cape": "neck"}.get(it, it), .45))
        if it == "backpack":
            c = tuple(wi["color"]) if wi.get("color") else (200, 80, 50)
            sx, sy = R.shoulders
            for s in (-1, 1):
                x = sx + s * R.sh_w * .55
                cv.capsule(x, sy, x - s * R.sh_w * .1, sy + R.chest_h * .7, max(.6, U * .012), _dk(c, .8))
        elif it == "satchel" and getattr(R, "body", None):
            # rule (night): a satchel = a strap across the chest and a flap bag at the hip, an envelope peeking out
            c = tuple(wi["color"]) if wi.get("color") else (125, 82, 45)
            sx, sy = R.shoulders
            bx, by, bw, bh = R.body
            hx_, hy_ = bx + R.f * bw * .95, by + bh * .55
            cv.capsule(sx - R.f * R.sh_w * .85, sy, hx_, hy_ - bh * .2, max(.6, U * .012), _dk(c, .8))
            cv.poly([(hx_ - bw * .42, hy_ - bh * .32), (hx_ + bw * .42, hy_ - bh * .32), (hx_ + bw * .38, hy_ + bh * .3),
                     (hx_ - bw * .38, hy_ + bh * .3)], L.shade(c, R.f * .3, 0, .9))
            cv.poly([(hx_ - bw * .3, hy_ - bh * .42), (hx_ + bw * .3, hy_ - bh * .42), (hx_ + bw * .26, hy_ - bh * .3), (hx_ - bw * .26, hy_ - bh * .3)],
                    (246, 244, 236))
            cv.poly([(hx_ - bw * .42, hy_ - bh * .32), (hx_ + bw * .42, hy_ - bh * .32), (hx_ + bw * .4, hy_), (hx_ - bw * .4, hy_)], _dk(c, .85))
        elif it in ("bowtie", "tie", "scarf"):
            neckwear(cv, L, R, it, wi.get("color"))
        elif it == "cape":
            # rule (combos): a cape reads from the front by its collar over the shoulders and the clasp at the throat
            c = getattr(R, "cape_col", None) or _cape_col(wi, R)
            nx, ny, nw = R.neck
            for s_ in ((-1, 1) if not (_on("cape2") and getattr(R, "body", None)) else ()):
                cv.poly([(nx + s_ * nw * .15, ny - nw * .05), (nx + s_ * nw * 1.15, ny - nw * .1), (nx + s_ * nw * 1.05, ny + nw * .35),
                         (nx + s_ * nw * .2, ny + nw * .25)], L.shade(c, s_ * .4, -.2, .9))
            cv.ellipse(nx, ny + nw * .1, max(.8, nw * .16), max(.8, nw * .16), (235, 195, 70))
        elif it == "glasses":
            glasses(cv, L, R, wi.get("style"), wi.get("color"))
        elif it == "headphones":
            headphones(cv, L, R, wi.get("color"))
        elif it == "hat":
            hat(cv, L, R, wi.get("style") or "fedora", wi.get("color"), R.f)
    R.layer(0)


# ---------------------------------------------------------------- body plans
def _garments(wear):
    g = {}
    for wi in wear:
        if wi["item"] in ("jacket", "shirt", "vest", "apron", "dress", "robe", "overalls"):
            g[wi["item"]] = wi
    return g


def draw(cv, ctx, inst):
    """an animal as a character (inst.attrs['char'] = 'sit' | 'biped')"""
    L = ctx.L
    at = getattr(inst, "attrs", None) or {}
    mode = at.get("char")
    from .kit import color_of
    col = color_of(inst, None) if inst.color else None
    lk = species_look(inst.concept, col, getattr(inst, "word", ""))
    if inst.color and getattr(inst, "color_explicit", True):
        lk["fur"] = col
        lk["ear_col"] = col if lk.get("ear_col") in (None,) or lk["kind"] != "mammal" else lk["ear_col"]
        lk["tail_col"] = col
    expr = getattr(inst, "expression", None) or None
    chibi = bool(at.get("chibi"))
    wear = list(at.get("wear") or [])
    R = Rig()
    R.cv, R.base = cv, cv.cur_id
    R.f = -1 if inst.facing == "left" else 1
    R.fur = lk["fur"]
    if mode == "biped":
        _biped(cv, L, inst, R, lk, expr, chibi, wear)
    else:
        _sit(cv, L, inst, R, lk, expr, chibi, wear)
    inst.head = (R.hx, R.hy, R.rx, R.ry, R.f)
    inst.rig = R
    cv.cur_id = R.base
    run_after(inst)


def run_after(inst):
    """rule (night): what a partner drawn earlier puts OVER this one (hugging arms, a paw on the far shoulder)"""
    for fn in inst.__dict__.pop("after_draw", []) or []:
        fn()


def _note(cv, x, y, r, fur):
    """a music note (dancing): head, stem, flag - dark, or light on a dark character"""
    c = (60, 40, 90) if _lum(fur) > 70 else (240, 230, 250)
    r = max(1.0, r)
    cv.ellipse(x, y, r * 1.1, r * .8, c, rot=-.4)
    cv.capsule(x + r * .9, y - r * .1, x + r * .9, y - r * 3.0, max(.5, r * .22), c)
    cv.capsule(x + r * .9, y - r * 3.0, x + r * 2.0, y - r * 2.2, max(.5, r * .22), c)


def _fit(inst, top_frac, half_w_frac):
    """unit U so the character (height top_frac * U, half-width half_w_frac * U) fits its layout box"""
    return min(inst.h / top_frac, inst.w / (2 * half_w_frac))


def _sit(cv, L, inst, R, lk, expr, chibi, wear):
    kind = lk["kind"]
    fur = lk["fur"]
    f = R.f
    hr = .27 if chibi else .21                        # head radius (y) in units of the character height
    ears_h = {"pointed": .14, "long": .3, "round": .05, "none": 0}.get(lk["ears"], .03) * lk["ear_size"] if kind == "mammal" else (.1 if lk.get("crest") else 0)
    body_h = .5 if not chibi else .42
    top = body_h + hr * 1.75 + ears_h
    U = _fit(inst, top, .44)
    x, g = inst.x, inst.y
    R.ground, R.cx = g, x
    if kind == "frog":
        body_h = .34
    neck = min(.55, lk.get("neck", 0) * .8) if (kind == "mammal" and lk.get("neck", 0) > .3) else 0.0
    if neck:
        top += neck
        U = _fit(inst, top, .44)
    hy = g - U * (body_h + hr * .78 + neck)
    if expr in ("sad", "crying", "sleepy"):
        hy += U * .03   # rule: a sad / sleepy head hangs a little
    R.hx, R.hy, R.ry = x + f * U * .02, hy, U * hr
    R.rx = R.ry * (1.08 if kind not in ("frog",) else 1.45)
    if lk.get("hooves") and kind == "mammal" and _on("longface"):
        # rule (night): a hoofed animal's face is long (horse, giraffe, deer): taller than wide; a giraffe's head is
        # also bigger on its long neck (it read as a tiny poodle head)
        R.ry *= 1.3 if neck else 1.08
        R.rx = R.ry * .8
        R.hy -= R.ry * .1
    belly = lk.get("belly") or lk.get("bib") or (_lt(fur, .45) if kind == "mammal" else None)
    bcx, bcy = x, g - U * body_h * .5
    bw, bh = U * (.27 if kind != "frog" else .36), U * body_h * .55
    R.shoulders = (x, g - U * body_h * .9)
    R.sh_w = bw * .8
    R.chest_h = U * body_h * .5
    R.neck = (R.hx, R.hy + R.ry * .95, R.rx * .95)
    R.body = (bcx, bcy, bw, bh)
    if kind == "bird":
        R.shoulders, R.sh_w, R.body = (x, g - U * .62), U * .2, (bcx, g - U * .42, U * .3, U * .42)
    elif kind == "frog":
        R.shoulders, R.body = (x, g - U * .3), (bcx, g - U * .17, U * .3, U * .17)
    back_items(cv, L, R, wear, U)
    if kind in ("mammal", "primate", "reptile"):
        tail(cv, L, R, lk, expr, x - f * bw * .55, g - U * .06, U)
    if kind == "bird":
        wc = lk.get("wing_col") or _dk(fur, .85)
        if _lum(lk.get("belly") or fur) - _lum(wc) > 60 or lk.get("belly") == (246, 244, 238):
            wc = _dk(fur, .9)
        up = expr in ("happy", "laughing", "surprised")
        for s in (-1, 1):   # wings behind the body edge, flapping up when excited
            rot = s * (.3 + (.5 if up else 0))
            lit_ellipse(cv, L, bcx + s * U * .25, g - U * .38, U * .075, U * .19, wc, rot=rot)
        lit_ellipse(cv, L, bcx, g - U * .42, U * .3, U * .42, fur)                # egg body
        if lk.get("belly"):
            lit_ellipse(cv, L, bcx + f * U * .02, g - U * .3, U * .19, U * .26, lk["belly"])
        bc_ = _wear_col(wear, "boots", _boot_default(fur)) if _on("outfit2") else None
        for s in (-1, 1):
            fc = (240, 160, 50)
            if bc_ is not None:
                R.layer(SUB["clothes"])
                boot(cv, L, bcx + s * U * .1, g, U, U * .05, bc_, s, .12)
                R.layer(0)
            else:
                cv.ellipse(bcx + s * U * .1, g - U * .015, U * .07, U * .03, fc)
        R.hy = g - U * (.74 + (.03 if chibi else 0))
        R.ry = U * hr * .95
        R.rx = R.ry * 1.05
        R.neck = (R.hx, R.hy + R.ry * .9, R.rx * .9)
        R.shoulders = (x, g - U * .62)
        if not lk.get("face_disc") and not lk.get("belly"):
            lit_ellipse(cv, L, R.hx, R.hy, R.rx, R.ry, fur)
    elif kind == "frog":
        for s in (-1, 1):   # folded back legs
            lit_ellipse(cv, L, bcx + s * U * .3, g - U * .1, U * .17, U * .1, fur)
            cv.ellipse(bcx + s * U * .42, g - U * .015, U * .1, U * .03, _dk(fur, .85))
        lit_ellipse(cv, L, bcx, g - U * .17, U * .3, U * .17, fur)
        cv.ellipse(bcx, g - U * .13, U * .2, U * .11, belly)
        for s in (-1, 1):
            lit_capsule(cv, L, bcx + s * U * .12, g - U * .2, bcx + s * U * .14, g - U * .03, U * .04, fur)
        R.hy = g - U * .38
        R.rx, R.ry = U * hr * 1.5, U * hr * .9
        R.neck = (R.hx, R.hy + R.ry * .9, R.rx * .7)
        R.shoulders = (x, g - U * .3)
    else:
        if lk.get("spikes"):
            for k_ in range(11):   # rule: a hedgehog's spines fan out behind its whole body
                a_ = math.pi * (.95 + k_ * .11)
                bx_, by_ = bcx + math.cos(a_) * bw * .7, bcy + math.sin(a_) * bh * .8
                cv.poly([(bx_ - U * .05, by_), (bcx + math.cos(a_) * bw * 1.45, bcy + math.sin(a_) * bh * 1.35), (bx_ + U * .05, by_)], lk["spikes"])
        if neck:   # rule: a long-necked animal (giraffe, llama) keeps its neck when it sits as a character
            lit_capsule(cv, L, x, bcy - bh * .6, R.hx, hy + R.ry * .4, U * .085, fur,
                        pattern=(lambda px, py, b: lk["spots"] if lk.get("spots") and (int(px / max(1, U * .06)) + int(py / max(1, U * .07))) % 3 == 0 else b))
        for s in (-1, 1):   # haunches
            lit_ellipse(cv, L, bcx + s * bw * .75, g - U * .1, U * .14, U * .11, fur)
            if _on("outfit2") and any(w_["item"] == "boots" for w_ in wear):
                R.layer(SUB["clothes"])   # boots on the hind feet too
                bcol = _wear_col(wear, "boots", _boot_default(fur))
                lit_ellipse(cv, L, bcx + s * bw * 1.0, g - U * .03, U * .1, U * .045, _dk(bcol, .9))
                cv.capsule(bcx + s * bw * 1.0 - U * .08, g - U * .004, bcx + s * bw * 1.0 + U * .08, g - U * .004, max(.5, U * .01), _dk(bcol, .55))
                R.layer(0)
            else:
                cv.ellipse(bcx + s * bw * 1.0, g - U * .02, U * .09, U * .035, _dk(fur, .85) if not lk.get("hooves") else lk["hooves"])
        lit_ellipse(cv, L, bcx, bcy, bw, bh, fur, pattern=_stripes(lk, bcx, bcy, bw) if lk.get("stripes") else None)
        if belly:
            lit_ellipse(cv, L, bcx + f * bw * .05, bcy + bh * .1, bw * .55, bh * .75, belly)
        if lk.get("spots"):
            for k, (dx, dy) in enumerate(((-.5, -.3), (.45, -.1), (-.2, .35), (.55, .4), (-.6, .25))):
                cv.ellipse(bcx + dx * bw, bcy + dy * bh, bw * .16, bh * .12, lk["spots"])
        bc_ = _wear_col(wear, "boots", _boot_default(fur)) if _on("outfit2") else None
        mit = _wear_col(wear, "mittens", (200, 50, 55)) if _on("outfit2") else None
        for s in (-1, 1):   # front legs
            lx = bcx + s * bw * .38
            lc = fur if not lk.get("eye_patch") or lk.get("mask") else lk["eye_patch"]   # panda: black legs
            lit_capsule(cv, L, lx, bcy - bh * .2, lx, g - U * .05, U * .055, lc)
            pc = lk["hooves"] if lk.get("hooves") else _lt(lc, .15)
            if bc_ is not None:
                R.layer(SUB["clothes"])
                boot(cv, L, lx, g, U, U * .055, bc_, s, .14)
                R.layer(0)
            elif mit is not None:
                R.layer(SUB["clothes"])
                lit_ellipse(cv, L, lx + s * U * .005, g - U * .035, U * .08, U * .05, mit)
                R.layer(0)
            else:
                lit_ellipse(cv, L, lx + s * U * .005, g - U * .03, U * .07, U * .04, pc)
    _clothes_sit(cv, L, R, wear, U, bcx, bcy, bw, bh, kind)
    cape_front(cv, L, R, wear, U)
    R.layer(0)
    head(cv, L, R, lk, expr, chibi)
    front_items(cv, L, R, wear, U)
    inst.hand = (x + f * bw * .5, g - U * .1)


def _stripes(lk, cx, cy, w):
    sc = lk["stripes"]

    def pat(px, py, base):
        u = (px - cx) / max(w, 1)
        t = (py - cy) / max(w, 1) * 2.2 + abs(u) * .9
        return sc if (math.sin(t * 4.5) > .55 and abs(u) > .25) else base
    return pat


def _clothes_sit(cv, L, R, wear, U, bcx, bcy, bw, bh, kind):
    g = _garments(wear)
    R.layer(SUB["clothes"])
    for k, wi in g.items():
        c = tuple(wi["color"]) if wi.get("color") else (90, 120, 190)
        if k in ("shirt", "jacket", "vest", "robe", "dress"):
            # rule: on a sitting animal a top is a coat over the chest and back (the legs stay free)
            cv.ellipse(bcx, bcy - bh * .25, bw * 1.02, bh * .62, lambda px, py: L.shade(c, (px - bcx) / (bw * 2), 0, .9))
            if k == "jacket" and wi.get("style") in ("suit", None):
                cv.poly([(bcx - bw * .2, bcy - bh * .85), (bcx + bw * .2, bcy - bh * .85), (bcx, bcy - bh * .2)], WHITE)
        elif k == "apron":
            cv.poly([(bcx - bw * .45, bcy - bh * .7), (bcx + bw * .45, bcy - bh * .7), (bcx + bw * .55, bcy + bh * .7),
                     (bcx - bw * .55, bcy + bh * .7)], L.shade(c, 0, 0, 1))


def _biped(cv, L, inst, R, lk, expr, chibi, wear):
    kind = lk["kind"]
    fur = lk["fur"]
    f = R.f
    at = getattr(inst, "attrs", None) or {}
    hr = .25 if chibi else .17
    ears_h = ({"pointed": .12, "long": .26, "round": .04}.get(lk["ears"], .02) * lk["ear_size"]) if kind == "mammal" else 0
    leg = .16 if chibi else .25
    torso = .27 if chibi else .3
    top = leg + torso + hr * 1.85 + ears_h
    U = _fit(inst, top, .3)
    x, g = inst.x, inst.y
    R.ground, R.cx = g, x
    hip_y = g - U * leg
    sh_y = hip_y - U * torso
    tw = U * (.15 if kind != "frog" else .16) * (1.1 if chibi else 1.0)    # torso half width at the belly
    sw = tw * .85
    R.shoulders = (x, sh_y + U * .02)
    R.sh_w = sw
    R.chest_h = U * torso
    R.hx, R.hy = x + f * U * .015, sh_y - U * hr * .82
    if expr in ("sad", "crying", "sleepy"):
        R.hy += U * .02
    R.ry = U * hr
    R.rx = R.ry * (1.08 if kind != "frog" else 1.4)
    R.neck = (R.hx, sh_y + U * .01, sw * 1.05)
    R.body = (x, (sh_y + hip_y) / 2 + U * .01, U * (.15 if kind != "frog" else .16) * (1.1 if chibi else 1.0), U * torso * .6)
    gw = _garments(wear)
    act = at.get("action")
    holding = getattr(inst, "holding", None)
    pc = _lt(fur, .1)                                  # paw colour
    mit = _wear_col(wear, "mittens", (200, 50, 55)) if _on("outfit2") else None
    leg_c = fur
    if "overalls" in gw or "robe" in gw:
        leg_c = tuple(gw.get("overalls", gw.get("robe"))["color"] or (60, 95, 160))
    back_items(cv, L, R, wear, U)
    if kind in ("mammal", "primate", "reptile"):
        tail(cv, L, R, lk, expr, x - f * tw * .6, hip_y + U * .03, U)
    # ---- arms: (shoulder, hand) per side; the near arm (s = f) is in front
    arm_r = U * .045 * (1.1 if chibi else 1)
    hands = {}
    for s in (-1, 1):
        sx_, sy_ = x + s * sw, sh_y + U * .045
        hx_, hy_ = sx_ + s * U * .06, sh_y + U * (torso * .82)      # arms down
        hands[s] = (hx_, hy_)
    two = False
    if holding or act in ("read", "play", "carry", "hold", "drink", "eat"):
        hc = holding or ""
        if act == "read" or hc in ("book", "newspaper", "map", "box", "laptop", "cake", "pizza", "present", "basket"):
            two = True
            for s in (-1, 1):
                hands[s] = (x + s * tw * .55 + f * U * .02, sh_y + U * torso * .5)
        elif act == "play" and hc in ("guitar", "ukulele", "banjo", "violin", "cello", "bass"):
            hands[f] = (x + f * tw * .2, sh_y + U * torso * .62)
            hands[-f] = (x - f * tw * 1.4, sh_y + U * torso * .3)
        elif hc in ("balloon", "kite", "umbrella", "flag", "torch", "sign"):
            hands[f] = (x + f * (sw + U * .1), sh_y - U * .02)
        elif act in ("drink", "eat") or hc in ("ice cream", "donut", "microphone"):
            hands[f] = (x + f * tw * .4, R.hy + R.ry * .9)
        elif hc in ("cup", "mug"):
            # rule (combos): holding a mug (not drinking) holds it at the chest - at the mouth it hides the face,
            # and a mug with writing on it is turned to the viewer
            hands[f] = (x + f * tw * .55, sh_y + U * torso * .5)
        else:
            hands[f] = (x + f * (tw + U * .06), sh_y + U * torso * .45)
    elif act in ("wave", "cheer"):
        hands[f] = (x + f * (sw + U * .12), sh_y - U * .1)
        if act == "cheer":
            hands[-f] = (x - f * (sw + U * .12), sh_y - U * .1)
    # ---- night: interactions (hug / dance / hand over), staged by characters.stage
    inter_on = _on("inter")
    hug = getattr(inst, "hug", None) if inter_on else None
    role = getattr(inst, "hug_role", None)
    dance = getattr(inst, "dance", None) if inter_on else None
    rch = (getattr(inst, "reach", None) or {}).get("front") if inter_on else None
    defer = False
    kick = None
    if hug is not None:
        side = 1 if hug.x > x else -1 if hug.x < x else f
        p_sh = g - (g - sh_y) * hug.h / max(1e-6, inst.h)       # partner's shoulder line (same ground)
        if role in ("first", "second"):
            # rule: side-by-side hug = cheek to cheek (heads lean in), the arm toward the partner goes round its
            # shoulders: the one drawn first reaches BEHIND (only its paw shows on the far shoulder), the second over
            R.hx += side * U * .045
            R.hy += U * .015
            pr = getattr(hug, "rig", None)
            if role == "second" and pr is not None:
                hands[side] = (pr.cx + side * pr.sh_w * .95, pr.shoulders[1] + U * .03)
            else:
                tgt = (hug.x + side * hug.h * .1, p_sh + U * .04)
                hands[side] = (x + side * (sw + U * .1), sh_y + U * .07)
                pc_ = _lt(fur, .12) if not lk.get("eye_patch") or lk.get("mask") else lk["eye_patch"]
                ar_ = U * .045 * (1.1 if chibi else 1)

                def _paw(tgt=tgt, pc_=pc_, ar_=ar_, base=R.base):
                    old = cv.cur_id
                    cv.cur_id = base
                    lit_ellipse(cv, L, tgt[0], tgt[1], ar_ * 1.3, ar_ * 1.2, pc_)
                    cv.cur_id = old
                hug.__dict__.setdefault("after_draw", []).append(_paw)
            hands[-side] = (x - side * (sw + U * .02), sh_y + U * torso * .8)
        elif role == "back":
            # rule: a big one hugs a small one from behind: both arms come round the small one's chest, drawn
            # after it; the big head bows a little over the small one's head
            cy_ = hug.y - hug.h * .42
            for s_ in (-1, 1):
                hands[s_] = (hug.x + s_ * hug.h * .07, cy_)
            R.hy += U * .02
            defer = True
        elif role == "front":
            # the hugged one holds the arms around it (paws up at the chest)
            for s_ in (-1, 1):
                hands[s_] = (x + s_ * tw * .45, sh_y + U * torso * .38)
    elif dance is not None or (inter_on and act == "dance"):
        partner = dance[0] if dance is not None else None
        side = (1 if partner.x > x else -1) if partner is not None else f
        if partner is not None:
            # rule: dancing together = the inner paws held between them at shoulder height, the outer arm flung up
            hands[side] = ((x + partner.x) / 2, sh_y + U * .02)
        else:
            hands[side] = (x + side * (sw + U * .14), sh_y - U * .02)
        hands[-side] = (x - side * (sw + U * .1), sh_y - U * .2)
        kick = -side   # the outer foot kicks out
        if getattr(inst, "hands_only", False):
            hands[side] = ((x + partner.x) / 2, sh_y + U * torso * .55) if partner is not None else hands[side]
            hands[-side] = (x - side * (sw + U * .05), sh_y + U * torso * .8)
            kick = None
            if getattr(inst, "high_five", False) and partner is not None and _on("highfive"):
                # night characters 2: a high five = the inner paws meet up above the heads
                hands[side] = ((x + partner.x) / 2, sh_y - U * .42)
    if rch is not None and hug is None:
        hands[f] = rch   # rule: handing something over = the near paw reaches out to the meeting point
    letter = at.get("prop") == "letter" and _on("props")
    if letter and not holding:
        hands[f] = (x + f * (sw + U * .1), sh_y - U * .04)
    sleeve = None
    for k_ in ("jacket", "shirt", "robe", "dress"):
        if k_ in gw and not (k_ == "shirt" and (gw[k_].get("style") == "sweater" and False)):
            sleeve = tuple(gw[k_]["color"] or (90, 120, 190))
            break

    def arm(s, front):
        sx_, sy_ = x + s * sw, sh_y + U * .045
        hx_, hy_ = hands[s]
        c = sleeve or fur
        if not front:
            c = _dk(c, .8)
        ex_, ey_ = (sx_ + hx_) / 2 + s * U * .03, (sy_ + hy_) / 2 + U * .01
        R.layer(SUB["clothes"] if sleeve else 0)
        if kind == "bird":
            lit_capsule(cv, L, sx_, sy_, hx_, hy_, arm_r * 1.3, lk.get("wing_col") or _dk(fur, .85) if not sleeve else c)
        else:
            lit_capsule(cv, L, sx_, sy_, ex_, ey_, arm_r, c)
            lit_capsule(cv, L, ex_, ey_, hx_, hy_, arm_r * .92, c)
        R.layer(0)
        if kind != "bird" and mit is not None:
            R.layer(SUB["clothes"])
            lit_ellipse(cv, L, hx_, hy_, arm_r * 1.4, arm_r * 1.3, mit if front else _dk(mit, .85))
            cv.capsule(hx_ - arm_r * 1.1, hy_ - arm_r * 1.0, hx_ + arm_r * 1.1, hy_ - arm_r * 1.0, max(.5, arm_r * .35), _lt(mit, .5))
            R.layer(0)
        elif kind != "bird":
            lit_ellipse(cv, L, hx_, hy_, arm_r * 1.25, arm_r * 1.2, pc if not front else _lt(fur, .12) if not lk.get("eye_patch") or lk.get("mask") else lk["eye_patch"])
    if not defer:
        arm(-f, False)
    # ---- legs and feet
    lr = U * .062 * (1.15 if chibi else 1)
    for s in (-1, 1):
        lx = x + s * tw * .45
        c = leg_c if s == f else _dk(leg_c, .85)
        if kick == s and kind not in ("frog", "bird"):
            # rule (night): a dance kick - the outer leg swings out and up, the foot pointed
            fx_, fy_ = lx + s * U * .16, g - U * .13
            lc = c if not (lk.get("eye_patch") and not lk.get("mask")) or "overalls" in gw else lk["eye_patch"]
            R.layer(SUB["clothes"] if leg_c != fur else 0)
            lit_capsule(cv, L, lx, hip_y - U * .02, fx_, fy_, lr, lc)
            R.layer(0)
            fc = lk["hooves"] if lk.get("hooves") else _lt(fur, .1) if not (lk.get("eye_patch") and not lk.get("mask")) else lk["eye_patch"]
            lit_ellipse(cv, L, fx_ + s * U * .03, fy_ + U * .01, U * .075, U * .04, fc, rot=s * .5)
            continue
        if kind == "frog":
            lit_capsule(cv, L, lx, hip_y, lx + s * U * .03, g - U * .03, lr, c)
            cv.ellipse(lx + s * U * .06, g - U * .015, U * .09, U * .03, _dk(fur, .85))
        elif kind == "bird":
            fc = (240, 160, 50)
            cv.capsule(lx, hip_y, lx, g - U * .02, max(.6, U * .018), fc)
            cv.ellipse(lx + f * U * .03, g - U * .012, U * .07, U * .025, fc)
        else:
            lc = c if not (lk.get("eye_patch") and not lk.get("mask")) or "overalls" in gw else lk["eye_patch"]
            R.layer(SUB["clothes"] if leg_c != fur else 0)
            lit_capsule(cv, L, lx, hip_y - U * .02, lx, g - U * .04, lr, lc)
            R.layer(0)
            fc = lk["hooves"] if lk.get("hooves") else _lt(fur, .1) if not (lk.get("eye_patch") and not lk.get("mask")) else lk["eye_patch"]
            lit_ellipse(cv, L, lx + f * U * .025, g - U * .03, U * .075, U * .04, fc)
        bc_ = _wear_col(wear, "boots", _boot_default(fur)) if _on("outfit2") else None
        if bc_ is not None:
            R.layer(SUB["clothes"])
            boot(cv, L, lx, g, U, lr, bc_ if s == f else _dk(bc_, .85), f, .15)
            R.layer(0)
    # ---- torso
    tcx, tcy = x, (sh_y + hip_y) / 2 + U * .01
    tc = fur
    if kind == "bird":
        lit_ellipse(cv, L, tcx, tcy - U * .02, tw * 1.15, U * torso * .68, fur)
    else:
        lit_ellipse(cv, L, tcx, tcy, tw, U * torso * .6, tc, pattern=_stripes(lk, tcx, tcy, tw) if lk.get("stripes") else None)
    belly = lk.get("belly") or lk.get("bib") or (_lt(fur, .45) if kind in ("mammal", "frog") else None)
    if belly and kind != "primate":
        lit_ellipse(cv, L, tcx + f * tw * .05, tcy + U * .02, tw * .62, U * torso * .45, belly)
    # garments over the torso
    _clothes_biped(cv, L, R, gw, U, tcx, tcy, tw, torso, hip_y, g, f)
    cape_front(cv, L, R, wear, U)
    R.layer(0)
    # head and the near arm
    head(cv, L, R, lk, expr, chibi)
    front_items(cv, L, R, [w for w in wear if w["item"] not in ("hat",)], U)
    if defer:
        def _arms():
            old = cv.cur_id
            cv.cur_id = R.base
            arm(-f, True)
            arm(f, True)
            cv.cur_id = old
        hug.__dict__.setdefault("after_draw", []).append(_arms)
    else:
        arm(f, True)
        if two or (role == "front") or (dance is not None or (inter_on and act == "dance")):
            arm(-f, True)
    front_items(cv, L, R, [w for w in wear if w["item"] == "hat"], U)
    if letter and not holding:
        ex_, ey_ = hands[f]
        ew_ = U * .07
        cv.poly([(ex_ - ew_, ey_ - ew_ * 1.2), (ex_ + ew_, ey_ - ew_ * 1.2), (ex_ + ew_, ey_ - ew_ * .05), (ex_ - ew_, ey_ - ew_ * .05)], (246, 244, 236))
        cv.capsule(ex_ - ew_ * .9, ey_ - ew_ * 1.1, ex_, ey_ - ew_ * .55, max(.4, U * .005), (180, 175, 165))
        cv.capsule(ex_, ey_ - ew_ * .55, ex_ + ew_ * .9, ey_ - ew_ * 1.1, max(.4, U * .005), (180, 175, 165))
        cv.ellipse(ex_ + f * ew_ * .6, ey_ - ew_ * .9, max(.6, ew_ * .2), max(.6, ew_ * .2), (210, 50, 50))
        lit_ellipse(cv, L, ex_, ey_, U * .05, U * .045, _lt(fur, .12))
    if ((dance is not None and dance[1] > 0) or (inter_on and act == "dance" and dance is None)) and not getattr(inst, "hands_only", False):
        _note(cv, R.hx - (dance[1] if dance is not None else f) * R.rx * 1.9, R.hy - R.ry * 1.3, R.ry * .5, fur)
    hx_, hy_ = hands[f]
    if two:
        hx_, hy_ = (hands[-1][0] + hands[1][0]) / 2, (hands[-1][1] + hands[1][1]) / 2
    inst.hand = (hx_, hy_)


def _clothes_biped(cv, L, R, gw, U, tcx, tcy, tw, torso, hip_y, g, f):
    th = U * torso * .6
    R.layer(SUB["clothes"])
    for k in ("shirt", "dress", "robe", "overalls", "jacket", "vest", "apron"):
        if k not in gw:
            continue
        wi = gw[k]
        c = tuple(wi["color"]) if wi.get("color") else {"shirt": (90, 120, 190), "jacket": (60, 70, 90), "dress": (230, 120, 170),
                                                          "robe": (70, 60, 170), "overalls": (60, 95, 160), "vest": (120, 80, 45),
                                                          "apron": (250, 250, 248)}[k]
        sh = lambda px, py, c=c: L.shade(c, (px - tcx) / (tw * 2.2), (py - tcy) / (th * 3), .9)
        if k in ("shirt", "jacket", "vest"):
            long_ = k == "jacket" and wi.get("style") in ("coat", "labcoat")
            bot = hip_y + (U * .14 if long_ else U * .01)
            pts = [(tcx - tw * .85, tcy - th * .92), (tcx + tw * .85, tcy - th * .92), (tcx + tw * 1.06, tcy - th * .2),
                   (tcx + tw * 1.02, bot), (tcx - tw * 1.02, bot), (tcx - tw * 1.06, tcy - th * .2)]
            cv.poly(pts, sh)
            if k == "jacket":
                # rule: a jacket opens in a V over a white shirt, with darker lapels and two buttons
                vb = tcy + th * .25
                cv.poly([(tcx - tw * .32, tcy - th * .95), (tcx + tw * .32, tcy - th * .95), (tcx, vb)], WHITE)
                for s in (-1, 1):
                    cv.poly([(tcx + s * tw * .32, tcy - th * .95), (tcx + s * tw * .5, tcy - th * .9), (tcx + s * tw * .1, vb - th * .05),
                             (tcx, vb)], _dk(c, .7))
                for yy in (vb + th * .2, vb + th * .45):
                    cv.ellipse(tcx + f * tw * .06, yy, max(.6, tw * .06), max(.6, tw * .06), _dk(c, .5))
            elif k == "vest":
                cv.poly([(tcx - tw * .25, tcy - th * .95), (tcx + tw * .25, tcy - th * .95), (tcx, tcy + th * .3)], _dk(c, .5))
        elif k == "dress":
            pts = [(tcx - tw * .8, tcy - th * .92), (tcx + tw * .8, tcy - th * .92), (tcx + tw * .7, hip_y - U * .02),
                   (tcx + tw * 1.7, hip_y + U * (.12 if wi.get("style") != "tutu" else .06)),
                   (tcx - tw * 1.7, hip_y + U * (.12 if wi.get("style") != "tutu" else .06)), (tcx - tw * .7, hip_y - U * .02)]
            cv.poly(pts, sh)
        elif k == "robe":
            pts = [(tcx - tw * .85, tcy - th * .92), (tcx + tw * .85, tcy - th * .92), (tcx + tw * 1.25, g - U * .04), (tcx - tw * 1.25, g - U * .04)]
            cv.poly(pts, sh)
            cv.capsule(tcx - tw * .9, hip_y - U * .03, tcx + tw * .9, hip_y - U * .03, max(.6, U * .012), (240, 200, 70))
        elif k == "overalls":
            cv.poly([(tcx - tw * .55, tcy - th * .2), (tcx + tw * .55, tcy - th * .2), (tcx + tw * 1.0, hip_y + U * .02),
                     (tcx - tw * 1.0, hip_y + U * .02)], sh)
            for s in (-1, 1):
                cv.capsule(tcx + s * tw * .45, tcy - th * .2, tcx + s * tw * .6, tcy - th * .95, max(.6, tw * .08), c)
                cv.ellipse(tcx + s * tw * .45, tcy - th * .15, max(.6, tw * .07), max(.6, tw * .07), (240, 200, 70))
        elif k == "apron":
            pts = [(tcx - tw * .5, tcy - th * .55), (tcx + tw * .5, tcy - th * .55), (tcx + tw * .7, hip_y + U * .1), (tcx - tw * .7, hip_y + U * .1)]
            cv.poly(pts, lambda px, py, c=c: L.shade(c, (px - tcx) / (tw * 3), 0, .95))
            cv.capsule(tcx - tw * .95, tcy + th * .05, tcx + tw * .95, tcy + th * .05, max(.6, U * .01), _dk(c, .8))
            cv.capsule(tcx - tw * .45, tcy - th * .55, tcx - tw * .35, tcy - th * 1.05, max(.5, U * .008), _dk(c, .85))
            cv.capsule(tcx + tw * .45, tcy - th * .55, tcx + tw * .35, tcy - th * 1.05, max(.5, U * .008), _dk(c, .85))
            cv.poly([(tcx - tw * .3, tcy + th * .3), (tcx + tw * .3, tcy + th * .3), (tcx + tw * .28, tcy + th * .6), (tcx - tw * .28, tcy + th * .6)],
                    _dk(c, .9))


# ---------------------------------------------------------------- people (people.py draws them; we add what they wear)
def wear_person(cv, ctx, inst):
    """absorbed wearables on a person drawn by people.py (it reports inst.head = (hx, hy, rx, ry, f))"""
    at = getattr(inst, "attrs", None) or {}
    wear = [w for w in (at.get("wear") or []) if w["item"] in ("hat", "glasses", "bowtie", "tie", "scarf", "headphones") and not w.get("role")]
    hd = getattr(inst, "head", None)
    if not wear or not hd:
        return
    R = Rig()
    R.cv, R.base = cv, cv.cur_id
    R.hx, R.hy, R.rx, R.ry, R.f = hd
    er = R.ry * .16
    fx = R.hx + R.f * R.rx * .2
    R.eyes = [(fx - R.rx * .34, R.hy + R.ry * .05), (fx + R.rx * .34, R.hy + R.ry * .05)]
    R.er = er
    R.neck = (R.hx - R.f * R.rx * .05, R.hy + R.ry * 1.25, R.rx * .9)
    R.chest_h = R.ry * 2.2
    front_items(cv, ctx.L, R, [w for w in wear if w["item"] != "hat"], R.ry * 6)
    R.hy -= R.ry * .14   # rule: a person's hair lifts a hat a little above the skull
    front_items(cv, ctx.L, R, [w for w in wear if w["item"] == "hat"], R.ry * 6)
    cv.cur_id = R.base


def expression_extra(cv, hx, hy, rx, ry, f, skin, expr):
    """people.py hook: the expressions its own overlay lacks (sleepy, winking)"""
    fx = hx + f * rx * .2
    ey = hy + ry * .08
    if expr == "sleepy":
        for e in (-1, 1):
            ex_ = fx + e * rx * .34
            cv.ellipse(ex_, ey - ry * .06, rx * .2, ry * .12, scale(skin, .92))
            cv.capsule(ex_ - rx * .16, ey + ry * .02, ex_ + rx * .16, ey + ry * .02, max(.5, ry * .05), INK)
    elif expr == "asleep" and _on("asleep"):
        for e in (-1, 1):   # rule (night): asleep = lids fully shut (a soft arc) + z's rising from the head
            ex_ = fx + e * rx * .34
            cv.ellipse(ex_, ey - ry * .02, rx * .2, ry * .13, scale(skin, .95))
            _arc(cv, ex_, ey - ry * .06, rx * .15, ry * .09, math.pi * .1, math.pi * .9, max(.5, ry * .05), INK, 5)
        zzz2d(cv, hx + f * rx * 1.2, hy - ry * 1.1, max(1.0, ry * .25))
    elif expr == "winking":
        ex_ = fx + f * rx * .34
        cv.ellipse(ex_, ey, rx * .17, ry * .13, skin)
        _arc(cv, ex_, ey + ry * .1, rx * .14, ry * .12, math.pi * 1.15, math.pi * 1.85, max(.5, ry * .05), INK, 5)
        mx, my = fx + f * rx * .08, hy + ry * .64
        cv.ellipse(mx, my + ry * .02, rx * .22, ry * .1, MOUTH)


def person_expr(cv, hx, hy, rx, ry, f, skin, hair, expr):
    """rule (night, pexpr): surprised / scared on a person's face read from the EYES first - the friendly default
    brows and smile are painted out, the eyes become whites with small pupils, the brows jump up (surprised: high
    arcs; scared: tilted up in the middle) and the mouth opens (surprised: a big O; scared: a tight grimace with
    teeth), plus a sweat drop when scared. Same anchors as people._face (3/4 head facing f)."""
    fx = hx + f * rx * .2
    ey = hy + ry * .14
    big = ry >= 9.5
    dark = (38, 26, 24)
    browc = scale(hair, .62) if sum(hair) < 560 else (150, 145, 145)
    sk = scale(skin, .97)
    my, mx = hy + ry * (.64 if big else .6), fx + f * rx * (.08 if big else .05)
    # paint out the default brows and smile
    for e, k in ((1, .34), (-1, .36)):
        ex = fx + f * e * rx * k
        cv.ellipse(ex, ey - ry * .3, rx * .2, ry * .1, sk)
    cv.ellipse(mx, my + ry * .02, rx * .3, ry * .1, sk)
    for e, k, sz in ((1, .34, 1.0), (-1, .36, .86)):
        ex = fx + f * e * rx * k
        ew, eh = rx * .15 * sz * (1.15 if big else 1.25), ry * .15 * (1.2 if big else 1.3)
        cv.ellipse(ex, ey, ew, eh, (248, 246, 242))
        pr = max(.55, ew * (.36 if expr == "surprised" else .28))
        cv.ellipse(ex + f * ew * .1, ey + eh * .05, pr, pr * 1.1, dark)
        if big:
            _arc(cv, ex, ey, ew, eh, math.pi * 1.0, math.pi * 2.0, max(.5, ry * .03), dark, 6)
        bw = max(.5, ry * .05)
        if expr == "surprised":
            _arc(cv, ex, ey - eh * 1.6, ew * 1.15, eh * .7, math.pi * 1.1, math.pi * 1.9, bw, browc, 5)
        else:   # worried: the inner end (toward the nose, -f*e side) is raised
            inner, outer = ex - f * e * ew * 1.1, ex + f * e * ew * 1.15
            cv.capsule(inner, ey - eh * 2.3, outer, ey - eh * 1.5, bw, browc)
    if expr == "surprised":
        cv.ellipse(mx, my + ry * .06, rx * .13, ry * .16, dark)
        if big:
            cv.ellipse(mx, my + ry * .13, rx * .08, ry * .06, (200, 90, 100))
    else:
        mw = rx * .22
        cv.ellipse(mx, my + ry * .04, mw, ry * .075, dark)
        cv.capsule(mx - mw * .75, my + ry * .04, mx + mw * .75, my + ry * .04, max(.5, ry * .035), (245, 243, 238))
        if ry >= 6:
            sx, sy = hx - f * rx * .7, hy - ry * .35
            cv.poly([(sx, sy - ry * .2), (sx - ry * .08, sy), (sx + ry * .08, sy)], TEAR)
            cv.ellipse(sx, sy + ry * .02, ry * .09, ry * .09, TEAR)


def _boot_default(fur):
    """boots are brown, unless the wearer is brownish itself - then near-black, so they read as boots"""
    b = (120, 70, 40)
    if fur and sum((a - c) ** 2 for a, c in zip(fur, b)) ** .5 < 110:
        return (50, 45, 55)
    return b


def _wear_col(wear, item, default):
    for wi in wear:
        if wi["item"] == item:
            return tuple(wi["color"]) if wi.get("color") else default
    return None


def boot(cv, L, x, g, U, r, col, f, h=.13):
    """rule (night, outfit2): a boot over a paw - shaft up the lower leg, a rounded toe forward, a darker sole and a
    turned-down cuff, so it reads as footwear even at 2-3 px wide"""
    top = g - U * h
    lit_capsule(cv, L, x, top, x, g - U * .035, r * 1.12, col)
    lit_ellipse(cv, L, x + f * r * .45, g - U * .03, r * 1.55, U * .042, col)
    cv.capsule(x - f * r * .8, g - U * .006, x + f * r * 1.7, g - U * .006, max(.5, U * .01), _dk(col, .55))
    cv.capsule(x - r * 1.2, top + U * .01, x + r * 1.2, top + U * .01, max(.6, U * .016), _lt(col, .25))


def zzz2d(cv, x, y, r, light=False):
    """rule (night): a z z Z trail rising up and out from a sleeping head (screen space; r = the small z's half size)"""
    c = (70, 60, 120) if not light else (225, 225, 245)
    r = max(1.0, r)
    for i, (dx, dy, k) in enumerate(((0, 0, 1.0), (r * 1.6, -r * 2.4, 1.4), (r * 3.6, -r * 5.2, 1.9))):
        rr = r * k
        cx, cy = x + dx, y + dy
        w = max(.5, rr * .3)
        cv.capsule(cx - rr, cy - rr, cx + rr, cy - rr, w, c)
        cv.capsule(cx + rr, cy - rr, cx - rr, cy + rr, w, c)
        cv.capsule(cx - rr, cy + rr, cx + rr, cy + rr, w, c)
