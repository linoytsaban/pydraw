"""wave 16 (gesture lane): a potter's wheel, so "a potter at the wheel" has a thing to sit at and put both hands on
(it parsed as a car wheel and a cooking pot). Rule: a potter's wheel = a low round splash pan on a squat base, a flat
turning wheel head inside it and a wet clay lump (a dome, or a pot being raised) centred on the head; seen from a little
above so the pan's rim reads as an ellipse."""
from ..kit import *
from .objects2 import cyl_shade, arc_pts, chain, lw


def draw_potters_wheel(cv, ctx, inst):
    L, x, y, w, h = ctx.L, inst.x, inst.y, inst.w, inst.h
    base = (70, 74, 80) if inst.color is None else color_of(inst)
    clay = (166, 104, 72)
    rx, ry = w * .5, w * .13
    pan_top = y - h * .55
    # squat base / legs under the pan
    side = cyl_shade(L, scale(base, .8), x, rx * .55)
    cv.poly([(x - rx * .55, pan_top + ry), (x + rx * .55, pan_top + ry), (x + rx * .45, y - ry * .3), (x - rx * .45, y - ry * .3)], side)
    cv.ellipse(x, y - ry * .3, rx * .45, ry * .45, side)
    # the splash pan: a wide shallow bowl, its inside darker
    pside = cyl_shade(L, base, x, rx)
    cv.poly([(x - rx, pan_top), (x + rx, pan_top), (x + rx * .86, pan_top + ry * 1.6), (x - rx * .86, pan_top + ry * 1.6)], pside)
    cv.ellipse(x, pan_top + ry * 1.6, rx * .86, ry * .7, pside)
    cv.ellipse(x, pan_top, rx, ry, scale(base, 1.15))
    cv.ellipse(x, pan_top + ry * .08, rx * .9, ry * .82, scale(base, .55))
    # wheel head (a flat disc a little above the pan floor) and the wet clay on it
    cv.ellipse(x, pan_top - ry * .1, rx * .55, ry * .5, (120, 118, 116))
    cv.ellipse(x, pan_top - ry * .25, rx * .5, ry * .42, (150, 148, 144))
    ch = h * .3
    pts = [(x - rx * .3, pan_top - ry * .2), (x - rx * .26, pan_top - ch * .55), (x - rx * .18, pan_top - ch),
           (x + rx * .18, pan_top - ch), (x + rx * .26, pan_top - ch * .55), (x + rx * .3, pan_top - ry * .2)]
    cv.poly(pts, lambda px, py: L.shade(clay, (px - x) / (rx * .35), -.2, .8))
    cv.ellipse(x, pan_top - ch, rx * .18, ry * .3, scale(clay, .7))
    # throwing rings: the wet spiral lines on the clay
    for t in (.3, .55, .8):
        yy = pan_top - ch * t
        hw = rx * (.29 - .1 * t)
        chain(cv, arc_pts(x, yy, hw, ry * .2, 0, math.pi, 8), lw(cv, h * .01, .4), scale(clay, .78))


concept("potter's wheel", height=.55, aspect=1.3, row="front", setting="room", default_color=None,
        synonyms=["potters wheel", "pottery wheel", "potter wheel", "throwing wheel"])(draw_potters_wheel)
