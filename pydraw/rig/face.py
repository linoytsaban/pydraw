"""Faces on the Loomis head (wave 15, people lane). The features sit on the head's own frame - the centre line, the
brow line, the eye line half-way down the head, the nose base, the mouth a third of the way to the chin - and are
projected by the same camera as the body, so a turned head puts the features toward its facing side, a far eye
foreshortens, a bowed head (reading, sleeping) slides them down. Marks keep the three readable detail levels of the
pixel figures (dots / ovals + brows + mouth / portrait eyes with iris, lid, nose shading, lips)."""
import math
import numpy as np
from ..shading import mix, scale
from .core import V

DARK = (38, 26, 24)


def _eexpr():
    from . import knob
    return knob("glyph", "1") and knob("glyph_eexpr")


def _p(cam, hc, Rh, hh, x, y, z):
    return cam.to_screen(hc + Rh @ V(x * hh, y * hh, z * hh))


def _vis(cam, Rh, x, y, z):
    """how much a point of the head surface (direction from the ball centre) faces the viewer (0..1)"""
    n = Rh @ V(x, y, z)
    n = n / (np.linalg.norm(n) + 1e-9)
    return float(cam.R[2] @ n)


def draw(cv, cam, B, look, expr=None, L=None):
    hc, Rh, hh = B.head_frame
    s = cam.scale
    ry = .5 * hh * s                 # half the head height in px (the pixel figures' head radius)
    rx = .43 * hh * s
    skin, hair = look["skin"], look.get("hair") or (60, 45, 35)
    eye_c = look.get("eye") or (70, 45, 30)
    fem, old = look.get("fem"), look.get("old")
    darkskin = .3 * skin[0] + .59 * skin[1] + .11 * skin[2] < 120
    browc = scale(hair, .62) if sum(hair) < 560 else (150, 145, 145)
    asleep = expr in ("asleep", "sleepy") or B.name == "sleep"
    # head turned away (back of the head to the camera): no face
    if _vis(cam, Rh, 0, -.1, 1) < -.05:
        return
    eyes = []
    for e in (1, -1):
        ex, ey, ez = e * .16, -.08, .4
        v = _vis(cam, Rh, ex * 1.4, ey, ez)
        if v < .08:
            continue
        sx, sy, sz = _p(cam, hc, Rh, hh, ex, ey, ez)
        eyes.append((sx, sy, max(.35, min(1.0, v * 1.25)), e))
    mx, my, _ = _p(cam, hc, Rh, hh, 0, -.37, .4)
    if len(eyes) == 2 and not B.P.get("lie"):
        # wave 16 (glyphs): below the portrait row the face is a grid-fitted symbol (rig/glyphs.py), restamped after the finish
        from . import glyphs
        hx_, hy_, _ = cam.to_screen(hc)
        cl = _p(cam, hc, Rh, hh, 0, -.08, .4)
        # the old marks below are still drawn (the restamp erases them; the finish's palette stays as without glyphs)
        glyphs.face(cv, hx_, hy_, rx, ry, cam.f, s, expr=expr, cx=cl[0], skin=skin, hair=hair, eye_c=eye_c, old=old,
                    fem=fem, ey=(eyes[0][1] + eyes[1][1]) * .5, my=my,
                    near_only=max(eyes, key=lambda e: e[2])[0] if min(e[2] for e in eyes) < .62 else False)
    if ry < 4.6:
        for sx, sy, v, e in eyes:
            if asleep:
                cv.capsule(sx - .5, sy, sx + .5, sy, .45, scale(skin, .6))
                continue
            if darkskin and ry >= 3:
                cv.ellipse(sx - cam.f * .7, sy, .55, .6, (225, 220, 214))
            cv.ellipse(sx, sy, .55, .7, DARK)
        if ry >= 2.4:
            mc = (112, 44, 42)
            w_ = max(.9, rx * .28)
            if expr in ("happy", "laughing"):
                cv.capsule(mx - w_, my - .5, mx, my + .1, .5, mc)
                cv.capsule(mx, my + .1, mx + w_, my - .5, .5, mc)
            elif expr in ("sad", "crying"):
                cv.capsule(mx - w_, my + .4, mx, my - .2, .5, mc)
                cv.capsule(mx, my - .2, mx + w_, my + .4, .5, mc)
            elif expr in ("surprised", "shouting", "scared"):
                cv.ellipse(mx, my, .6, .75, (60, 24, 24))
            elif ry >= 3.2:
                cv.capsule(mx - w_ * .7, my, mx + w_ * .7, my, .5, scale(skin, .7), alpha=.85)
        return
    if ry < 9.5:
        er = max(.6, rx * .1)
        for sx, sy, v, e in eyes:
            if asleep:
                cv.capsule(sx - er * 1.4 * v, sy + er * .2, sx + er * 1.4 * v, sy + er * .2, max(.45, ry * .05), scale(skin, .55))
            else:
                if darkskin:
                    cv.ellipse(sx - cam.f * er * .9, sy, er * 1.1 * v, max(.7, ry * .12), (225, 220, 214))
                cv.ellipse(sx, sy, er * max(.7, v), max(.8, ry * .15), DARK)
            if ry >= 6:
                bx, by, _ = _p(cam, hc, Rh, hh, e * .17, .06, .4)
                tilt = {"angry": .12, "sad": -.1, "crying": -.1, "surprised": 0}.get(expr, 0) * ry * e * cam.f
                lift = -ry * .12 if expr == "surprised" else 0
                cv.capsule(bx - rx * .12 * v, by + lift + tilt, bx + rx * .12 * v, by + lift - tilt, max(.45, ry * .05), browc)
        _mouth(cv, mx, my, rx, ry, skin, expr, small=True)
        for e in (1, -1):
            cx_, cy_, _ = _p(cam, hc, Rh, hh, e * .25, -.26, .36)
            if _vis(cam, Rh, e * .6, -.25, .8) > .2:
                cv.ellipse(cx_, cy_, rx * .17, ry * .09, (235, 120, 115), alpha=.28)
        return
    # ---- portrait detail
    lx = L.d[0] if L is not None else .5
    for sx, sy, v, e in eyes:
        ew, eh = rx * .17 * v, ry * .12
        if asleep:
            cv.capsule(sx - ew * 1.1, sy + eh * .2, sx + ew * 1.1, sy + eh * .2, max(.5, ry * .03), DARK)
            cv.capsule(sx - ew * .9, sy + eh * .6, sx + ew * .9, sy + eh * .6, max(.4, ry * .02), scale(skin, .85), alpha=.6)
        else:
            cv.ellipse(sx, sy, ew, eh, (246, 244, 240))
            ix = sx + cam.f * ew * .18
            cv.ellipse(ix, sy + eh * .05, ew * .62, eh * .98, eye_c)
            cv.ellipse(ix, sy + eh * .05, ew * .32, eh * .55, (20, 14, 14))
            cv.ellipse(ix + ew * .25 * (1 if lx >= 0 else -1), sy - eh * .35, max(.5, ew * .17), max(.5, eh * .2), (255, 255, 255))
            cv.poly([(sx - ew * 1.1, sy + eh * .05), (sx - ew * .6, sy - eh * 1.05), (sx + ew * .6, sy - eh * 1.05),
                     (sx + ew * 1.12, sy - eh * .1), (sx + ew * .7, sy - eh * .7), (sx - ew * .7, sy - eh * .7)], DARK)
            if fem:
                oc = sx + cam.f * e * ew * 1.05
                cv.capsule(oc, sy - eh * .4, oc + cam.f * e * ew * .35, sy - eh * 1.0, max(.45, ry * .025), DARK)
        if old:
            oc = sx + cam.f * e * ew * 1.2
            for d in (-1, 0, 1):
                cv.capsule(oc, sy + d * eh * .5, oc + cam.f * e * ew * .45, sy + d * eh * .8, max(.4, ry * .018), scale(skin, .82),
                           alpha=.45)
        bx0, bx1 = sx - ew * 1.05, sx + ew * 1.1
        by = sy - eh * 2.1 - (eh * .6 if expr == "surprised" else 0)
        bw = max(.6, ry * (.045 if fem else .06))
        inner = {"angry": eh * .7, "sad": -eh * .6, "crying": -eh * .6, **({"scared": -eh * .6} if _eexpr() else {})}.get(expr, 0)
        ib, ob = (bx1, bx0) if e * cam.f > 0 else (bx0, bx1)
        cv.capsule(ob, by + eh * .3, (bx0 + bx1) / 2, by - eh * .2, bw, browc)
        cv.capsule((bx0 + bx1) / 2, by - eh * .2, ib, by + eh * .25 + inner, bw * .85, browc)
    # nose: shading only - a shadow on the side away from the light, a nostril, a lit tip
    nx_, ny_, _ = _p(cam, hc, Rh, hh, 0, -.25, .5)
    rx2, ry2, _ = _p(cam, hc, Rh, hh, 0, -.06, .44)
    away = -1 if lx >= 0 else 1
    cv.capsule(rx2, ry2, nx_ + away * rx * .06, ny_ - ry * .02, max(.5, rx * .045), scale(skin, .84), alpha=.7)
    cv.ellipse(nx_ - cam.f * rx * .05, ny_ + ry * .02, rx * .1, ry * .05, scale(skin, .8), alpha=.8)
    cv.ellipse(nx_ + cam.f * rx * .02, ny_ - ry * .04, rx * .05, ry * .035, mix(skin, (255, 255, 255), .35), alpha=.7)
    _mouth(cv, mx, my, rx, ry, skin, expr, small=False, fem=fem)
    if expr == "laughing" and eyes:
        # wave 16 (glyphs; CMU: happy = eyes as downward curves ^ ^): a laughing portrait squints - stamped by the restamp
        from . import glyphs
        hx_, hy_, _ = cam.to_screen(hc)
        glyphs.face_e(cv, hx_, hy_, rx, ry, cam.f, skin, hair, expr,
                      eyes=[(sx, sy, rx * .17 * v, ry * .12, 0) for sx, sy, v, e in eyes])
    for e in (1, -1):
        cx_, cy_, _ = _p(cam, hc, Rh, hh, e * .25, -.26, .36)
        if _vis(cam, Rh, e * .6, -.25, .8) > .2:
            cv.ellipse(cx_, cy_, rx * .16, ry * .09, (235, 115, 110), alpha=.22)


def _mouth(cv, mx, my, rx, ry, skin, expr, small, fem=False):
    mw = rx * (.2 if small else .26)
    lw = max(.45, ry * (.045 if small else .028))
    lip = (150, 70, 66) if small else ((155, 70, 70) if not fem else (185, 70, 85))
    if small and ry < 9.5:
        lip = (120, 50, 48)
    if expr in ("laughing", "shouting"):
        cv.ellipse(mx, my + ry * .02, rx * .22, ry * .12, (70, 26, 26))
        cv.ellipse(mx, my - ry * .04, rx * .18, ry * .04, (250, 248, 240))
    elif expr in ("surprised", "scared"):
        cv.ellipse(mx, my + ry * .03, max(.6, rx * .11), max(.7, ry * .12), (70, 26, 26))
    elif expr in ("sad", "crying"):
        cv.capsule(mx - mw, my + ry * .07, mx, my, lw, lip)
        cv.capsule(mx, my, mx + mw, my + ry * .07, lw, lip)
    elif expr == "angry":
        cv.capsule(mx - mw, my + ry * .04, mx + mw, my + ry * .01, lw, (90, 40, 38))
    elif expr in ("asleep", "sleepy"):
        cv.capsule(mx - mw * .5, my, mx + mw * .5, my, lw * .8, scale(skin, .7))
    elif small and expr not in ("happy",):
        # a small neutral mouth is a short soft line (a curve at 1-2 px reads as an "o" or a frown)
        cv.capsule(mx - mw * .75, my, mx + mw * .75, my, lw, lip)
    else:
        k = .07 if expr in ("happy",) else .035
        pts = [(mx - mw, my - ry * k), (mx - mw * .5, my + ry * .01), (mx, my + ry * .025), (mx + mw * .5, my + ry * .01),
               (mx + mw, my - ry * k)]
        for a, b in zip(pts, pts[1:]):
            cv.capsule(a[0], a[1], b[0], b[1], lw, lip)
        if not small:
            cv.ellipse(mx, my + ry * .09, mw * .55, ry * .05, mix(skin, lip, .45 if fem else .25), alpha=.8)
